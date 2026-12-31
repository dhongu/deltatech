Long Odoo wizards show every field at once, and the user finds out what is missing only
when pressing the confirm button. This module turns a backend wizard (a `TransientModel`
form opened in a dialog) into a step-by-step assistant, without Python code in the wizard.

**Numbered steps**: each page of the wizard's notebook becomes a step. A progress bar shows
the numbered steps, highlights the current one and marks the steps already done.

**Checked before moving on**: *Next* checks the required fields of the current step in the
browser and, optionally, a Python method of the wizard for that step. *Back* returns to the
previous step and keeps the values. A step already reached can be opened from the progress
bar.

**Summary before confirming**: the last step lists, per step, every field and its value.
The wizard's own confirm button appears only there; *Cancel* stays available on every step.

**Mobile ready**: on small screens (the dialog opens full screen) the progress bar
collapses to "Step 2 of 3" with a progress line, and *Back* / *Next* stay in the footer.

**Declared in XML**: add `js_class="step_wizard"` on the form and put the fields in
notebook pages. Without the module the same view still works, as tabs.

The module also applies the steps to **Settings › Translations › Import / Export › Export Translation** (developer mode), as a
working example.

The behaviour follows the `sap.m.Wizard` control of OpenUI5; no OpenUI5 code is used.
