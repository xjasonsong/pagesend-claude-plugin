# Forms and task flows

Make the task and next action clear. Group fields, label them visibly and collect only the information the task needs. Explain constraints before errors occur. Use plain feedback tied to the affected field or operation.

For persistence, first inspect get_data_capabilities and existing definitions through the create-app workflow. Select private-response-form when anyone may submit and only the owner should read, or public-feedback-board when submissions should be visible to everyone. Explain public posts before submission. Receipt-only submission scope never provides a response list, including to the owner. Public and private fields need separate collections; hiding a field in the page does not protect returned data.

Preserve values on validation, network and permission failures. Prevent duplicate clicks while pending and show success only after an acknowledged operation. Keep the draft and the same submission retry key after an uncertain result; keep the draft on ETag conflicts. A write receipt never implies permission to read the saved record. Anonymous Add does not authorize anonymous Edit/Delete or persistent creator ownership; those actions require their own collection rules.

Use explicit type="button" handlers for pagesend saves/submissions and, where appropriate, an Enter-key handler calling the same function. Native form submission is unavailable in the isolated sandbox. Provide visible labels, keyboard focus and an accessible status message. Load the create-app skill and its runtime and data access references before implementing persistence.
