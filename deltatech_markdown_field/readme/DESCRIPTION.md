**Markdown Field Widget** adds a new OWL field widget — **`markdown`** — for any
`Text` field in the Odoo backend.

It gives users a familiar **WYSIWYG** editing experience (bold, italic,
strikethrough, headings, lists, task lists, tables, quotes, code blocks, links), while keeping the
stored value as **raw Markdown**. The text in the database stays portable, easy to
version and perfectly readable outside of Odoo.

Conversions happen entirely in the browser, with no server-side dependency at
runtime:

- on **load**: Markdown → HTML (the [marked](https://marked.js.org/) library);
- on **save**: HTML → Markdown (the [turndown](https://github.com/mixmark-io/turndown) library).

Both libraries are bundled locally as UMD builds, so the module works offline and
needs no external CDN.

**✨ Key features**

- WYSIWYG toolbar: bold, italic, headings, lists, task lists, tables, quotes, code blocks and links.
- Any `Text` field can be switched to Markdown from **Settings > Technical > User Interface >
  Markdown Fields**, without changing the views.
- Source mode: edit the raw Markdown and go back to the formatted text.
- Stores raw Markdown — portable, diff-friendly and readable anywhere.
- Instant MD ↔ HTML round-trip, fully client-side.
- Honors `readonly`: in read-only mode it renders the Markdown as HTML, without the
  toolbar.
- Configurable minimum editor height via the `min_height` option.

**⚙️ Usage**

Choose the field from Settings, or set the widget in the view:

```xml
<field name="notes" widget="markdown"/>
<field name="notes" widget="markdown" options="{'min_height': 300}"/>
```

Odoo Online
===========

The module contains no Python code, only JavaScript, QWeb templates, a style sheet and XML data (the marked
and turndown libraries are bundled with it). Besides Odoo.sh and on-premise installations, it can be
used on Odoo Online (Custom plan): download the zip and load it from **Apps > Import Module**.
