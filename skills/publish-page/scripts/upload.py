#!/usr/bin/env python3
"""pagesend local byte transfer. Python 3.12+, macOS/Linux; no OAuth credentials."""
import argparse
from contextlib import contextmanager
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import signal
import stat
import struct
import sys
import time
import unicodedata
from urllib.parse import urlsplit
import uuid
import zipfile
import zlib
try:
    import fcntl
except ImportError:
    fcntl = None

RAW = 16 * 1024 * 1024
FILE = 4 * 1024 * 1024
EXPANDED = 32 * 1024 * 1024
MAX_FILES = 256
APP_ORIGIN = "https://pagesend.to"
EXTENSIONS = {"html", "css", "js", "mjs", "json", "txt", "png", "jpg", "jpeg", "gif", "webp", "avif", "ico", "woff2"}
SERVER_NAMES = {"package.json", "package-lock.json", "pnpm-lock.yaml", "yarn.lock", "bun.lock", "deno.json", "deno.jsonc", "composer.json", "requirements.txt", "pipfile", "dockerfile", "makefile", "wrangler.toml", "wrangler.json", "wrangler.jsonc", "tsconfig.json", "jsconfig.json", "credentials.json", "service-account.json", "id_rsa", "id_ed25519"}
RESERVED = {"node_modules", "__pagesend", "api", "__proto__", "constructor", "prototype"}
SECRET = re.compile(rb"-----BEGIN (?:[A-Z ]+ )?PRIVATE KEY-----|(?:AWS_SECRET_ACCESS_KEY|DATABASE_URL|RESEND_API_KEY|BETTER_AUTH_SECRET)\s*[=:]\s*[\"']?[^\s\"']{8,}", re.I)
EXTRAS = {0x0001, 0x000A, 0x5455, 0x5855, 0x7855, 0x7875, 0x7075, 0x6375}


class Failure(Exception):
    def __init__(self, code, message):
        self.code, self.message = code, message


def fail(code, message):
    raise Failure(code, message)


def identifier(value):
    try:
        if str(uuid.UUID(value)) != value:
            raise ValueError()
    except (ValueError, TypeError, AttributeError):
        fail("INVALID_ID", "Use the opaque ID returned by pagesend.")
    return value


def no_duplicates(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            fail("INVALID_JSON", "JSON contains duplicate properties.")
        result[key] = value
    return result


def parse_json(raw):
    try:
        value = json.loads(raw, object_pairs_hook=no_duplicates, parse_constant=lambda _: fail("INVALID_JSON", "JSON numbers must be finite."))
    except (ValueError, UnicodeError, RecursionError):
        fail("INVALID_JSON", "Input must be bounded UTF-8 JSON.")
    def check(item, depth=0):
        if depth > 20:
            fail("INVALID_JSON", "JSON exceeds the nesting limit.")
        if isinstance(item, dict):
            for key, child in item.items():
                if key in {"__proto__", "constructor", "prototype"}:
                    fail("INVALID_JSON", "JSON contains an unsafe property.")
                check(child, depth + 1)
        elif isinstance(item, list):
            for child in item:
                check(child, depth + 1)
    check(value)
    return value


def stdin_value():
    raw = sys.stdin.buffer.read(192 * 1024 + 1)
    if len(raw) > 192 * 1024:
        fail("INPUT_LIMIT", "Tool result exceeds the local input limit.")
    value = parse_json(raw)
    if isinstance(value, dict) and "ok" in value:
        if value.get("ok") is not True or "value" not in value:
            fail("TOOL_FAILED", "pagesend did not acknowledge this operation.")
        value = value["value"]
    if not isinstance(value, dict):
        fail("INVALID_JSON", "Provide the successful structured tool result.")
    return value


def path_name(value, directory=False):
    if directory:
        value = value.removesuffix("/")
    if not value or len(value) > 240 or len(value.encode("utf-16-le", errors="surrogatepass")) // 2 > 240 or value != unicodedata.normalize("NFC", value) or value != unicodedata.normalize("NFKC", value):
        fail("UNSUPPORTED_PATH", "Use short unambiguous static file paths.")
    if any(c in "%\\:?#" or unicodedata.category(c) in {"Cc", "Cf", "Cs"} for c in value):
        fail("UNSUPPORTED_PATH", "File paths contain unsupported characters.")
    segments = value.split("/")
    if len(segments) > 12 or any(not p or p in {".", ".."} or p.startswith(".") or p.endswith((".", " ")) for p in segments):
        fail("UNSUPPORTED_PATH", "Hidden, absolute and traversal paths are not uploaded.")
    if any(p.lower() in RESERVED or p.lower() in SERVER_NAMES for p in segments) or re.search(r"(?:^|/)(?:vite|webpack|next|nuxt|svelte|astro)\.config\.", value, re.I):
        fail("SOURCE_OR_SECRET", "Choose finished static output without secrets, dependencies or server configuration.")
    if not directory and value.rsplit(".", 1)[-1].lower() not in EXTENSIONS:
        fail("UNSUPPORTED_FILE", "Upload only supported finished static files, including WOFF2 and license TXT assets.")
    return value


class Budget:
    def __init__(self):
        self.total, self.count, self.names, self.files = 0, 0, set(), set()
        self.walked = 0
        self.deadline = time.monotonic() + 60

    def tick(self):
        if time.monotonic() > self.deadline:
            fail("LOCAL_TIMEOUT", "Snapshot exceeded its time budget.")

    def claim(self, name, directory=False):
        self.tick()
        name = path_name(name, directory)
        folded = unicodedata.normalize("NFC", name.upper().lower())
        if folded in self.names or any(folded.startswith(p + "/") for p in self.files) or (not directory and any(p.startswith(folded + "/") for p in self.names)):
            fail("AMBIGUOUS_PATH", "Duplicate or conflicting static file paths are unsupported.")
        self.names.add(folded)
        if not directory:
            self.files.add(folded)
        self.count += 1
        if self.count > MAX_FILES:
            fail("FILE_LIMIT", "A bundle may contain at most 256 entries.")
        return name

    def read(self, stream, name):
        chunks, size = [], 0
        while True:
            self.tick()
            chunk = stream.read(min(65536, FILE - size + 1))
            if not chunk:
                break
            size += len(chunk)
            self.total += len(chunk)
            if size > FILE or self.total > EXPANDED:
                fail("BYTE_LIMIT", "Files exceed 4 MiB each or 32 MiB expanded.")
            chunks.append(chunk)
        data = b"".join(chunks)
        if data.startswith((b"PK\x03\x04", b"PK\x05\x06", b"\x1f\x8b", b"7z\xbc\xaf\x27\x1c", b"Rar!")) or data[257:262] == b"ustar":
            fail("NESTED_ARCHIVE", "Nested archives are not uploaded.")
        if name.rsplit(".", 1)[-1].lower() in {"html", "css", "js", "mjs", "json", "txt"}:
            if SECRET.search(data):
                fail("SECRET_CONTENT", "Remove private keys and server credentials before uploading.")
            try:
                text = data.decode("utf-8")
            except UnicodeError:
                fail("UNSUPPORTED_TEXT", "Static text must use UTF-8.")
            if "\0" in text:
                fail("UNSUPPORTED_TEXT", "Static text contains binary data.")
        return data


def opened_directory(path):
    path = Path(path).absolute()
    current = os.open("/", os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        for segment in path.parts[1:]:
            child = os.open(segment, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=current)
            os.close(current)
            current = child
        return current
    except BaseException:
        os.close(current)
        raise


def opened_file(path):
    path = Path(path).absolute()
    parent = opened_directory(path.parent)
    try:
        fd = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW, dir_fd=parent)
    finally:
        os.close(parent)
    info = os.fstat(fd)
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        os.close(fd)
        fail("UNSUPPORTED_LINK", "Links and special files are not read.")
    return os.fdopen(fd, "rb")


def copy_bounded(source, target, maximum):
    total = 0
    with opened_file(source) as stream, open(target, "xb") as output:
        while chunk := stream.read(65536):
            total += len(chunk)
            if total > maximum:
                fail("BYTE_LIMIT", "The raw upload exceeds its byte limit.")
            output.write(chunk)
    return total


def preflight_zip(path):
    # Bound central-directory allocation before the maintained ZipFile reader is constructed.
    with open(path, "rb") as stream:
        stream.seek(0, 2)
        size = stream.tell()
        stream.seek(max(0, size - 65557))
        tail = stream.read(65557)
    offset = tail.rfind(b"PK\x05\x06")
    if offset < 0 or len(tail) - offset < 22:
        fail("INVALID_ZIP", "Use an ordinary single-disk ZIP archive.")
    _, disk, first_disk, disk_entries, entries, central_size, central_offset, comment = struct.unpack_from("<4s4H2LH", tail, offset)
    eocd = size - len(tail) + offset
    if disk or first_disk or entries != disk_entries or entries < 1 or entries > MAX_FILES or central_size > MAX_FILES * 4096 or central_offset + central_size != eocd or offset + 22 + comment != len(tail):
        fail("ZIP_LIMIT", "ZIP directory metadata exceeds supported bounds.")
    with open(path, "rb") as stream:
        stream.seek(central_offset)
        central = stream.read(central_size)
    cursor, actual_count = 0, 0
    while cursor < len(central):
        if central[cursor:cursor + 4] != b"PK\x01\x02" or len(central) - cursor < 46:
            fail("INVALID_ZIP", "ZIP directory metadata is malformed.")
        lengths = struct.unpack_from("<HHH", central, cursor + 28)
        cursor += 46 + sum(lengths)
        actual_count += 1
        if actual_count > MAX_FILES or cursor > len(central):
            fail("ZIP_LIMIT", "ZIP directory metadata exceeds supported bounds.")
    if actual_count != entries:
        fail("INVALID_ZIP", "ZIP directory entry counts disagree.")



def inspect_zip(path, budget):
    preflight_zip(path)
    names = []
    with zipfile.ZipFile(path) as archive:
        if len(archive.infolist()) > MAX_FILES:
            fail("FILE_LIMIT", "ZIP contains too many entries.")
        for entry in archive.infolist():
            name = budget.claim(entry.filename, entry.is_dir())
            mode = stat.S_IFMT(entry.external_attr >> 16)
            if entry.flag_bits & ~0x080E or entry.compress_type not in {zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED} or mode not in {0, stat.S_IFREG, stat.S_IFDIR} or (not entry.flag_bits & 0x0800 and not entry.filename.isascii()):
                fail("UNSUPPORTED_ZIP", "Encrypted, linked and unusual ZIP entries are unsupported.")
            extra = entry.extra
            while extra:
                if len(extra) < 4:
                    fail("INVALID_ZIP", "ZIP metadata is malformed.")
                kind, length = struct.unpack_from("<HH", extra)
                if kind not in EXTRAS or length + 4 > len(extra):
                    fail("UNSUPPORTED_ZIP", "ZIP metadata is unsupported.")
                extra = extra[length + 4:]
            if entry.is_dir():
                continue
            if entry.file_size > FILE or entry.file_size > max(1, entry.compress_size) * 100:
                fail("ZIP_LIMIT", "ZIP entry exceeds size or compression-ratio limits.")
            with archive.open(entry) as stream:
                data = budget.read(stream, name)
            if len(data) != entry.file_size:
                fail("INVALID_ZIP", "ZIP entry sizes disagree.")
            names.append(name)
    return names


def pack_folder(source, target, budget):
    names = []
    root = opened_directory(source)
    def walk(directory_fd, prefix, archive):
        leaves = []
        with os.scandir(directory_fd) as entries:
            for entry in entries:
                budget.tick()
                budget.walked += 1
                if budget.walked > 4096:
                    fail("FILE_LIMIT", "The output tree exceeds its bounded traversal limit.")
                leaves.append(entry.name)
        for leaf in sorted(leaves):
            name = f"{prefix}/{leaf}" if prefix else leaf
            before = os.stat(leaf, dir_fd=directory_fd, follow_symlinks=False)
            if stat.S_ISDIR(before.st_mode):
                path_name(name, True)
                child = os.open(leaf, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=directory_fd)
                try:
                    after = os.fstat(child)
                    if (after.st_ino, after.st_dev) != (before.st_ino, before.st_dev):
                        fail("SOURCE_CHANGED", "Source changed during the snapshot.")
                    walk(child, name, archive)
                finally:
                    os.close(child)
            elif stat.S_ISREG(before.st_mode) and before.st_nlink == 1:
                name = budget.claim(name)
                fd = os.open(leaf, os.O_RDONLY | os.O_NOFOLLOW, dir_fd=directory_fd)
                with os.fdopen(fd, "rb") as stream:
                    actual = os.fstat(stream.fileno())
                    if (actual.st_ino, actual.st_dev) != (before.st_ino, before.st_dev) or actual.st_nlink != 1 or not stat.S_ISREG(actual.st_mode):
                        fail("SOURCE_CHANGED", "Source changed during the snapshot.")
                    data = budget.read(stream, name)
                compressed = zlib.compress(data, 6)
                method = zipfile.ZIP_DEFLATED if len(compressed) < len(data) <= max(1, len(compressed) - 6) * 100 else zipfile.ZIP_STORED
                entry = zipfile.ZipInfo(name)
                entry.external_attr = 0o100644 << 16
                entry.compress_type = method
                archive.writestr(entry, data)
                if archive.fp.tell() > RAW:
                    fail("BYTE_LIMIT", "Packaged ZIP exceeds 16 MiB.")
                names.append(name)
            else:
                fail("UNSUPPORTED_LINK", "Links and special files are not uploaded.")
    try:
        with zipfile.ZipFile(target, "x", allowZip64=False) as archive:
            walk(root, "", archive)
    finally:
        os.close(root)
    return names


def private_directory(path):
    path = Path(path).absolute()
    path.mkdir(parents=True, exist_ok=True, mode=0o700)
    info = path.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_mode & 0o077:
        fail("UNSAFE_STATE", "Use a private state directory with mode 0700.")
    return path.resolve()


def write_json(path, value):
    directory = opened_directory(path.parent)
    temporary = path.name + "." + uuid.uuid4().hex + ".tmp"
    try:
        fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=directory)
        try:
            with os.fdopen(fd, "w") as output:
                json.dump(value, output, separators=(",", ":"))
                output.flush()
                os.fsync(output.fileno())
            os.replace(temporary, path.name, src_dir_fd=directory, dst_dir_fd=directory)
        finally:
            try:
                os.unlink(temporary, dir_fd=directory)
            except FileNotFoundError:
                pass
    finally:
        os.close(directory)


def read_json(path):
    with opened_file(path) as stream:
        raw = stream.read(192 * 1024 + 1)
    if len(raw) > 192 * 1024:
        fail("STATE_LIMIT", "Local metadata exceeds its limit.")
    return parse_json(raw)


def state_root(args):
    return private_directory(args.state_dir or (Path(os.environ["PLUGIN_DATA"]) / "pagesend" if os.environ.get("PLUGIN_DATA") else Path.home() / ".local" / "state" / "pagesend"))


def snapshot(args):
    source = Path(args.source).absolute()
    if source.is_symlink():
        fail("UNSUPPORTED_LINK", "Choose a real file or directory.")
    source = source.resolve(strict=True)
    root = state_root(args)
    if source.is_dir() and (root == source or source in root.parents):
        fail("UNSAFE_STATE", "Keep local metadata outside the uploaded folder.")
    snapshot_id = str(uuid.uuid4())
    folder = root / snapshot_id
    folder.mkdir(mode=0o700)
    budget = Budget()
    kind = "zip" if source.is_dir() or source.suffix.lower() == ".zip" else "html"
    target = folder / ("bundle.zip" if kind == "zip" else "bundle.html")
    try:
        if source.is_dir():
            names = pack_folder(source, target, budget)
        elif source.suffix.lower() == ".zip":
            copy_bounded(source, target, RAW)
            names = inspect_zip(target, budget)
        elif source.suffix.lower() == ".html":
            copy_bounded(source, target, FILE)
            budget.claim("index.html")
            with open(target, "rb") as stream:
                budget.read(stream, "index.html")
            names = ["index.html"]
        else:
            fail("UNSUPPORTED_SOURCE", "Choose HTML, a static ZIP, or finished static output folder.")
        if not names or budget.total < 1 or target.stat().st_size > RAW:
            fail("BYTE_LIMIT", "The snapshot is empty or exceeds 16 MiB.")
        entry = path_name(args.entry)
        if entry not in names or not entry.endswith(".html") or (kind == "html" and entry != "index.html"):
            fail("INVALID_ENTRY", "The selected HTML entry must exist in the snapshot.")
        routes = args.spa_route or []
        if len(routes) > 128 or (args.routing != "spa" and routes):
            fail("INVALID_ROUTES", "Declare bounded SPA routes only for SPA routing.")
        for route in routes:
            if not route.startswith("/") or len(route) > 240:
                fail("INVALID_ROUTES", "SPA routes must be bounded absolute page paths.")
            if route != "/":
                path_name(route[1:].removesuffix("/"), True)
        digest = hashlib.sha256()
        with open(target, "rb") as stream:
            while chunk := stream.read(65536):
                digest.update(chunk)
        target.chmod(0o400)
        metadata = {"version": 1, "snapshotId": snapshot_id, "source": str(source), "sourceDirectory": source.is_dir(), "format": kind, "declaredBytes": target.stat().st_size, "expandedBytes": budget.total, "sha256": digest.hexdigest(), "routing": {"mode": args.routing, "entry": entry, "spaRoutes": routes}, "keys": {name: str(uuid.uuid4()) for name in ["prepare", "finalize", "publish"]}}
        write_json(folder / "state.json", metadata)
        return {key: metadata[key] for key in ["snapshotId", "format", "declaredBytes", "expandedBytes", "sha256", "routing"]} | {"fileCount": len(names)}
    except BaseException:
        target.unlink(missing_ok=True)
        (folder / "state.json").unlink(missing_ok=True)
        folder.rmdir()
        raise


def stored(args):
    folder = state_root(args) / identifier(args.snapshot)
    metadata = read_json(folder / "state.json")
    if metadata.get("snapshotId") != args.snapshot:
        fail("STATE_MISMATCH", "Snapshot metadata does not match its ID.")
    return folder, metadata


def config(args, metadata=None):
    path = Path(args.config).absolute()
    if metadata:
        source = Path(metadata["source"])
        if path == source or (metadata["sourceDirectory"] and source in path.resolve().parents):
            fail("UNSAFE_STATE", "Keep artifact metadata outside uploaded files.")
    return path, read_json(path)


@contextmanager
def binding_lock(path):
    directory = opened_directory(path.parent)
    fd = None
    try:
        fd = os.open(path.name + ".lock", os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600, dir_fd=directory)
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_uid != os.getuid() or info.st_mode & 0o077:
            fail("UNSAFE_STATE", "Artifact metadata lock must be a private regular file.")
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        if fd is not None:
            os.close(fd)
        os.close(directory)


def capture(args):
    value = stdin_value()
    artifact_id = identifier(value.get("id", value.get("artifactId")))
    workspace = identifier(value.get("workspaceId"))
    policy = value.get("policyVersion")
    token = value.get("publicationToken")
    visibility = value.get("visibility")
    if type(policy) is not int or policy < 1 or visibility not in {"private", "team", "public"} or (token is not None and (not isinstance(token, str) or not 1 <= len(token) <= 128)):
        fail("INVALID_ARTIFACT", "Capture current get_artifact metadata, including its policy and publication token.")
    path = Path(args.config).absolute()
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    if path.parent.is_symlink() or path.is_symlink():
        fail("UNSAFE_STATE", "Artifact metadata cannot be a symlink.")
    path = path.parent.resolve() / path.name
    with binding_lock(path):
        write_json(path, {"version": 1, "artifactId": artifact_id, "workspaceId": workspace, "publicationToken": token, "policyVersion": policy, "visibility": visibility})
    return {"artifactId": artifact_id, "visibility": visibility, "status": "captured"}


def request(args):
    folder, metadata = stored(args)
    if args.stage == "prepare":
        _, binding = config(args, metadata)
        captured = {"artifactId": identifier(binding["artifactId"]), "expectedPublicationToken": binding["publicationToken"], "expectedPolicyVersion": binding["policyVersion"], "expectedVisibility": binding["visibility"]}
        if "captured" in metadata and metadata["captured"] != captured:
            fail("HEAD_CHANGED", "Start a new snapshot after explicitly resolving the changed publication head.")
        metadata["captured"] = captured
        write_json(folder / "state.json", metadata)
        return {"name": "prepare_upload", "arguments": {"artifactId": captured["artifactId"], **{key: metadata[key] for key in ["format", "declaredBytes", "expandedBytes", "sha256", "routing"]}, "idempotencyKey": metadata["keys"]["prepare"]}}
    if args.stage == "finalize":
        return {"name": "finalize_upload", "arguments": {"uploadId": identifier(metadata.get("uploadId")), "idempotencyKey": metadata["keys"]["finalize"]}}
    if args.stage == "publish":
        if "captured" not in metadata or "revisionId" not in metadata:
            fail("NOT_READY", "Transfer bytes and record the Ready revision first.")
        return {"name": "publish_artifact" if metadata["captured"]["expectedPublicationToken"] is None else "update_artifact", "arguments": {**metadata["captured"], "revisionId": identifier(metadata["revisionId"]), "idempotencyKey": metadata["keys"]["publish"]}}
    fail("INVALID_STAGE", "Unsupported request stage.")


def origin(value):
    parsed = urlsplit(value)
    if parsed.hostname and parsed.hostname.endswith(".example"):
        fail("ORIGIN_NOT_CONFIGURED", "Configure the pagesend deployment origin before remote transfer; use an explicit loopback origin for local tests.")
    if value != APP_ORIGIN and not (parsed.scheme == "http" and parsed.hostname in {"127.0.0.1", "localhost", "::1"} and parsed.port):
        fail("UNAPPROVED_ORIGIN", "Only pagesend or an explicit local test origin is supported.")
    if parsed.username or parsed.password or parsed.path not in {"", "/"} or parsed.query or parsed.fragment:
        fail("UNAPPROVED_ORIGIN", "Use the exact pagesend application origin.")
    return parsed


def transfer(args):
    folder, metadata = stored(args)
    value = stdin_value()
    upload, grant = value.get("upload", {}), value.get("transfer", {})
    upload_id = identifier(upload.get("id"))
    current = value.get("currentUpload", {})
    if not isinstance(current, dict) or current.get("id") != upload_id or current.get("artifactId") != upload.get("artifactId") or current.get("state") not in {"uploading", "uploaded", "validating", "ready", "failed", "cancelled"}:
        fail("INVALID_TRANSFER", "The current upload status does not match its preparation receipt.")
    expected = origin(args.app_origin)
    url = urlsplit(grant.get("url", ""))
    token = grant.get("token", "")
    if url.scheme != expected.scheme or url.netloc != expected.netloc or url.path != f"/api/v1/uploads/{upload_id}/content" or url.query or url.fragment or url.username or url.password or grant.get("method") != "PUT" or not re.fullmatch(r"[a-f0-9]{64}", token):
        fail("INVALID_TRANSFER", "The staging receipt does not match the approved pagesend upload endpoint.")
    if metadata.get("captured", {}).get("artifactId") != upload.get("artifactId") or not isinstance(grant.get("expiresAt"), (int, float)) or grant["expiresAt"] <= time.time() * 1000:
        fail("INVALID_TRANSFER", "The receipt expired or belongs to another artifact.")
    if current["state"] in {"failed", "cancelled"}:
        fail("UPLOAD_STATE", "This upload is no longer usable. Prepare a new upload.")
    if current["state"] in {"uploaded", "validating", "ready"}:
        metadata["uploadId"] = upload_id
        write_json(folder / "state.json", metadata)
        return {"uploadId": upload_id, "state": current["state"], "status": "already-transferred", "next": "finalize_upload"}
    target = folder / ("bundle.zip" if metadata["format"] == "zip" else "bundle.html")
    with opened_file(target) as stream:
        digest, size = hashlib.sha256(), 0
        while chunk := stream.read(65536):
            size += len(chunk)
            if size > RAW:
                fail("BYTE_LIMIT", "Snapshot exceeds the transfer limit.")
            digest.update(chunk)
        if size != metadata["declaredBytes"] or digest.hexdigest() != metadata["sha256"]:
            fail("SNAPSHOT_CHANGED", "Snapshot bytes changed. Create a new snapshot.")
        stream.seek(0)
        connection = (http.client.HTTPSConnection if expected.scheme == "https" else http.client.HTTPConnection)(expected.hostname, expected.port, timeout=10)
        deadline = time.monotonic() + 60
        try:
            connection.putrequest("PUT", url.path)
            connection.putheader("Content-Type", "application/octet-stream")
            connection.putheader("Content-Length", str(size))
            connection.putheader("Upload-Capability", token)
            connection.endheaders()
            sent = 0
            while chunk := stream.read(65536):
                remaining = deadline - time.monotonic()
                if remaining <= 0 or sent + len(chunk) > size:
                    fail("TRANSFER_TIMEOUT", "Transfer exceeded its budget.")
                if connection.sock is not None:
                    connection.sock.settimeout(min(10, remaining))
                connection.send(chunk)
                sent += len(chunk)
            response = connection.getresponse()
            chunks, received = [], 0
            while True:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    fail("TRANSFER_TIMEOUT", "Transfer exceeded its budget.")
                if connection.sock is not None:
                    connection.sock.settimeout(min(10, remaining))
                chunk = response.read1(min(4096, 32769 - received))
                if not chunk:
                    break
                received += len(chunk)
                if received > 32768:
                    fail("RESPONSE_LIMIT", "pagesend returned an oversized acknowledgment.")
                chunks.append(chunk)
            raw = b"".join(chunks)
            if response.status < 200 or response.status >= 300:
                fail("TRANSFER_FAILED", "pagesend did not accept the transfer. Refresh upload status before retrying.")
            acknowledgment = parse_json(raw)
            if acknowledgment.get("id") != upload_id or acknowledgment.get("artifactId") != upload["artifactId"] or acknowledgment.get("state") not in {"uploaded", "validating", "ready"}:
                fail("INVALID_ACKNOWLEDGMENT", "pagesend did not acknowledge these upload bytes.")
        finally:
            connection.close()
    metadata["uploadId"] = upload_id
    write_json(folder / "state.json", metadata)
    return {"uploadId": upload_id, "state": acknowledgment["state"], "status": "transferred", "next": "finalize_upload"}


def ready(args):
    folder, metadata = stored(args)
    value = stdin_value()
    upload, revision = value.get("upload", {}), value.get("revision", {})
    if upload.get("id") != metadata.get("uploadId") or upload.get("state") != "ready" or revision.get("state") != "ready" or revision.get("artifactId") != metadata.get("captured", {}).get("artifactId") or upload.get("artifactId") != revision.get("artifactId") or upload.get("revisionId") != revision.get("id"):
        fail("NOT_READY", "Record only the matching successful Ready revision.")
    metadata["revisionId"] = identifier(revision.get("id"))
    write_json(folder / "state.json", metadata)
    return {"revisionId": metadata["revisionId"], "status": "ready", "live": False}


def published(args):
    folder, metadata = stored(args)
    path, binding = config(args, metadata)
    value = stdin_value()
    captured = metadata.get("captured", {})
    url = urlsplit(value.get("canonicalUrl", ""))
    expected = origin(args.app_origin)
    if value.get("status") != "published" or value.get("artifactId") != captured.get("artifactId") or value.get("revisionId") != metadata.get("revisionId") or value.get("visibility") != captured.get("expectedVisibility") or url.scheme != expected.scheme or url.netloc != expected.netloc or not re.fullmatch(r"/@[a-z0-9-]+/[a-z0-9-]+/", url.path) or url.query or url.fragment:
        fail("INVALID_PUBLICATION", "pagesend did not acknowledge the matching stable publication.")
    token = value.get("publicationToken")
    if not isinstance(token, str) or not 1 <= len(token) <= 128:
        fail("INVALID_PUBLICATION", "The publication token is missing.")
    with binding_lock(path):
        binding = read_json(path)
        if binding.get("artifactId") != captured["artifactId"]:
            fail("STATE_MISMATCH", "Artifact binding changed during publication.")
        same_policy = binding.get("policyVersion") == captured["expectedPolicyVersion"] and binding.get("visibility") == captured["expectedVisibility"]
        original = same_policy and binding.get("publicationToken") == captured["expectedPublicationToken"]
        replay = same_policy and binding.get("publicationToken") == token and binding.get("canonicalUrl") == value["canonicalUrl"]
        if not original and not replay:
            fail("HEAD_CHANGED", "Artifact binding changed. Refresh the current publication before recording this acknowledgment.")
        if original:
            binding.update(publicationToken=token, policyVersion=captured["expectedPolicyVersion"], visibility=captured["expectedVisibility"], canonicalUrl=value["canonicalUrl"])
            write_json(path, binding)
    metadata["published"] = True
    write_json(folder / "state.json", metadata)
    return {"artifactId": binding["artifactId"], "canonicalUrl": value["canonicalUrl"], "visibility": binding["visibility"], "status": "published"}


class PrivateArgumentParser(argparse.ArgumentParser):
    def error(self, message):
        fail("INVALID_ARGUMENTS", "Check helper options. Credentials belong only in approved stdin.")


def main():
    parser = PrivateArgumentParser(description=__doc__)
    parser.add_argument("--state-dir", help="Private 0700 local metadata directory outside uploaded files")
    parser.add_argument("--app-origin", default=APP_ORIGIN, help="pagesend application origin; loopback permitted only for explicit local tests")
    subs = parser.add_subparsers(dest="command", required=True)
    inspect = subs.add_parser("snapshot")
    inspect.add_argument("source")
    inspect.add_argument("--routing", choices=["static", "spa"], default="static")
    inspect.add_argument("--entry", default="index.html")
    inspect.add_argument("--spa-route", action="append")
    capture_parser = subs.add_parser("capture")
    capture_parser.add_argument("--config", required=True)
    for command in ["request", "transfer", "ready", "published"]:
        child = subs.add_parser(command)
        child.add_argument("--snapshot", required=True)
        if command == "request":
            child.add_argument("stage", choices=["prepare", "finalize", "publish"])
            child.add_argument("--config")
        if command == "published":
            child.add_argument("--config", required=True)
    args = parser.parse_args()
    if sys.version_info < (3, 12) or os.name != "posix" or fcntl is None or not hasattr(os, "O_NOFOLLOW") or not hasattr(os, "O_DIRECTORY"):
        fail("UNSUPPORTED_PLATFORM", "Use supported Python 3.12+ on macOS/Linux with no-follow directory descriptors.")
    os.umask(0o077)
    signal.signal(signal.SIGALRM, lambda *_: fail("LOCAL_TIMEOUT", "The local operation exceeded 60 seconds."))
    signal.setitimer(signal.ITIMER_REAL, 60)
    result = {"snapshot": snapshot, "capture": capture, "request": request, "transfer": transfer, "ready": ready, "published": published}[args.command](args)
    signal.setitimer(signal.ITIMER_REAL, 0)
    print(json.dumps({"ok": True, "value": result}, separators=(",", ":")))


if __name__ == "__main__":
    try:
        main()
    except Failure as error:
        print(json.dumps({"ok": False, "error": {"code": error.code, "message": error.message}}, separators=(",", ":")))
        sys.exit(1)
    except (OSError, ValueError, TypeError, KeyError, zipfile.BadZipFile, zipfile.LargeZipFile, http.client.HTTPException, AttributeError, OverflowError, zlib.error):
        print(json.dumps({"ok": False, "error": {"code": "LOCAL_OPERATION_FAILED", "message": "The bounded local operation failed. Check the source, metadata, and upload status; no credential was printed."}}, separators=(",", ":")))
        sys.exit(1)
