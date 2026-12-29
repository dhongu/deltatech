**From Settings, without code.** In developer mode, open **Settings > Technical > User Interface >
Markdown Fields** and add the multiline text field, for example *Description on Delivery Orders
(Product)*. Optionally set the minimum height of the editor. Reload the page: the field is edited as
Markdown in all the forms where it has no other widget. In lists it stays plain text. Archive or
delete the line to go back to the standard editor; the text itself is not changed.

![Markdown Fields list with the field, its model, its technical name, the minimum height and the active switch](static/description/en/04_campuri_configurate.png)

**In the view.** Declare the field as `Text` on your model:

```python
notes = fields.Text(string="Notes")
```

Then use the `markdown` widget in the form view:

```xml
<field name="notes" widget="markdown"/>
```

Supported options:

- `min_height` — minimum height of the editing area, in pixels (default `160`):

```xml
<field name="notes" widget="markdown" options="{'min_height': 300}"/>
```

The widget honors `readonly`: in read-only mode it renders the Markdown as HTML,
without the toolbar.

**Editing.** In edit mode the toolbar sits above the field; select text and press a
button to format it. The value is saved as Markdown when you leave the field and save
the record.

![Form in edit mode: the Markdown toolbar (bold, italic, strikethrough, H1-H3, paragraph, lists, task list, quote, code, table, link, clear formatting, Markdown source) above a text with a heading, a bulleted list, a link and a quote](static/description/en/01_editare_markdown.png)

**Tables and tasks.** The table button inserts a table with a header, three columns and two rows, under
the paragraph of the cursor. Enter goes to the row below and adds a new row after the last one. The
task button turns the lines of a list into tasks, or back; tick them directly in the editor. Enter
adds a task, Enter on an empty task ends the list.

![Form with a task list, one task ticked, and a table with a header and three rows in the Markdown editor](static/description/en/05_tabel_si_sarcini.png)

**Markdown source.** The last button of the toolbar shows the raw Markdown. What you write there is
saved exactly as typed; press the button again to see it formatted.

![The same text shown as raw Markdown in the source mode, with the formatting buttons disabled](static/description/en/06_sursa_markdown.png)

**Read-only.** The text is shown formatted, without the toolbar.

![Read-only Markdown field showing a heading, a numbered list with bold items, a paragraph and inline code, with no toolbar](static/description/en/02_afisare_doar_citire.png)

**Safe display.** Since 19.0.1.0.5 the HTML produced from the Markdown is sanitized
before it is displayed, in edit and read-only mode, including for values stored
earlier. Harmless inline HTML such as `<kbd>` or `<mark>` keeps its formatting;
scripts, inline event handlers, `javascript:` links and embedded content (`<iframe>`,
`<object>`, `<embed>`) are not displayed. Replace embedded videos or maps with a
regular link.

Strikethrough, tables and task lists are kept when the text is edited and saved. Inline HTML such as
`<kbd>` or `<mark>` is not, unless the text is edited in the source mode.

![Read-only Markdown field where the Ctrl and S keys are boxed and a word is highlighted, while the embedded frame placed between the two paragraphs is not displayed](static/description/en/03_html_filtrat.png)
