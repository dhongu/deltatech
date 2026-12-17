Steps are declared in the wizard's form view, in XML (a new view or an inherited one):

```xml
<form js_class="step_wizard">
    <notebook>
        <page string="Language" name="lang">
            <group><field name="lang"/></group>
        </page>
        <page string="Scope" name="scope" step_validate="_step_validate_scope">
            <group><field name="model_id" required="1"/></group>
        </page>
    </notebook>
    <footer>
        <button name="action_confirm" type="object" string="Confirm" class="btn-primary"/>
        <button special="cancel"/>
    </footer>
</form>
```

- `js_class="step_wizard"` on `<form>` turns the view into a step wizard.
- Every visible `<page>` of the first notebook is a step; `string` is the step title and
  `invisible` hides the step (useful for steps that depend on an earlier choice).
- `step_validate="<method>"` on a page (optional) calls that method of the wizard model when
  leaving the step. Its name must start with `_step_validate_`; it runs on a new record built
  from the values typed so far (nothing is saved) and blocks the step by raising
  `UserError` or `ValidationError`:

  ```python
  def _step_validate_scope(self):
      if self.model_id.transient:
          raise UserError(self.env._("Choose a regular model."))
  ```

- `step_summary="0"` on `<notebook>` removes the summary step; the confirm buttons then
  appear on the last page.
- Footer buttons with `special="cancel"` are shown on every step; the others only on the
  last step. When no page is visible (for example a result state of the wizard), the form
  and the footer are shown as usual.
