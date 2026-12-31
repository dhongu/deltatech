"""Builder for the structured log displayed by the ``log_view`` field widget.

The value stored on a ``fields.Json`` is ``{"version": 1, "entries": [...]}``.
An entry is ``{"level", "title": [segment, ...], "details", "group"}`` and a
segment is ``{"text", "style", "model", "res_id"}`` (the last three optional).

Usage::

    log = LogBuilder()
    log.info("Vendor: %s (%s)", bold(partner.name), code(partner.vat), group="Header")
    log.success("Receipt updated: %s", doc(picking))
    log.error("Bill not created: %s", str(e), details=traceback_text)
    record.log = log.to_json()
    record.message_post(body=log.to_html())
"""

import re

from markupsafe import Markup

from odoo.tools import html_escape

LEVELS = ("debug", "info", "success", "warning", "error")
LEVEL_ALIASES = {"danger": "error", "warn": "warning", "ok": "success"}
ICON_SETS = {
    "circles": {"debug": "⚪", "info": "🔵", "success": "🟢", "warning": "🟠", "error": "🔴"},
    "symbols": {"debug": "🐞", "info": "ℹ️", "success": "✅", "warning": "⚠️", "error": "❌"},
}
DEFAULT_ICON_SET = "circles"
LEVEL_ICONS = ICON_SETS[DEFAULT_ICON_SET]
STYLES = ("strong", "muted", "code", "doc") + LEVELS

_PLACEHOLDER = re.compile(r"(%[sd%])")


def _segment(text, style=None, record=None):
    seg = {"text": str(text)}
    if style:
        if style not in STYLES:
            raise ValueError(f"Unknown segment style: {style!r}")
        seg["style"] = style
    if record is not None and record:
        seg["model"] = record._name
        seg["res_id"] = record.id
    return seg


def bold(text):
    return _segment(text, "strong")


def muted(text):
    return _segment(text, "muted")


def code(text):
    return _segment(text, "code")


def color(text, level):
    """Text colored like a log level (``error``, ``warning``, ``success``, ``info``, ``debug``)."""
    return _segment(text, _level(level))


def doc(record_or_text, text=None):
    """Highlighted document number. Given a record, it becomes a link to its form view."""
    if hasattr(record_or_text, "_name"):
        record = record_or_text
        return _segment(text or record.display_name or "", "doc", record)
    return _segment(record_or_text, "doc")


def _icons(icon_set):
    """Emoji of an icon set. ``fa`` exists only in the widget (FontAwesome), so it uses the default."""
    if icon_set == "fa":
        icon_set = DEFAULT_ICON_SET
    if icon_set not in ICON_SETS:
        raise ValueError(f"Unknown icon set: {icon_set!r}")
    return ICON_SETS[icon_set]


def _level(level):
    level = LEVEL_ALIASES.get(level, level)
    if level not in LEVELS:
        raise ValueError(f"Unknown log level: {level!r}")
    return level


class LogBuilder:
    def __init__(self):
        self.entries = []

    def add(self, level, message, *args, details=None, group=None):
        """Append an entry. ``message`` uses ``%s``/``%d``; arguments may be plain values or segments."""
        self.entries.append(
            {
                "level": _level(level),
                "title": self._format(message, args),
                "details": details or None,
                "group": group or None,
            }
        )
        return self

    def debug(self, message, *args, **kw):
        return self.add("debug", message, *args, **kw)

    def info(self, message, *args, **kw):
        return self.add("info", message, *args, **kw)

    def success(self, message, *args, **kw):
        return self.add("success", message, *args, **kw)

    def warning(self, message, *args, **kw):
        return self.add("warning", message, *args, **kw)

    def error(self, message, *args, **kw):
        return self.add("error", message, *args, **kw)

    @staticmethod
    def _format(message, args):
        segments = []
        args = list(args)
        for part in _PLACEHOLDER.split(str(message)):
            if part == "%%":
                part = "%"
            elif part in ("%s", "%d"):
                if not args:
                    raise ValueError("Not enough arguments for the log message")
                arg = args.pop(0)
                segments.append(arg if isinstance(arg, dict) else _segment(arg))
                continue
            if part:
                segments.append({"text": part})
        if args:
            raise ValueError("Too many arguments for the log message")
        return segments

    def __bool__(self):
        return bool(self.entries)

    @property
    def has_problems(self):
        return any(e["level"] in ("warning", "error") for e in self.entries)

    def to_json(self):
        return {"version": 1, "entries": list(self.entries)}

    @staticmethod
    def _title_text(entry):
        return "".join(seg["text"] for seg in entry["title"])

    def to_text(self, icon_set=DEFAULT_ICON_SET):
        icons = _icons(icon_set)
        lines = []
        for e in self.entries:
            lines.append(f"{icons[e['level']]} {self._title_text(e)}")
            if e["details"]:
                lines.extend(f"    {line}" for line in e["details"].splitlines() if line.strip())
        return "\n".join(lines)

    def to_html(self, colored=False, icon_set=DEFAULT_ICON_SET):
        """Static HTML (chatter, mail): emoji, escaped text, bold and colored segments.

        Like the widget, only errors and warnings are colored; colored=True colors
        every message with the color of its level (the colored_text widget option)."""
        icons = _icons(icon_set)
        bs = {"error": "danger", "debug": "muted"}
        parts = ["<div>"]
        for e in self.entries:
            if colored or e["level"] in ("error", "warning"):
                cls = f"text-{bs.get(e['level'], e['level'])}"
            else:
                cls = ""
            spans = []
            for seg in e["title"]:
                text = html_escape(seg["text"])
                style = seg.get("style")
                if style in ("strong", "doc"):
                    text = f"<strong>{text}</strong>"
                elif style == "code":
                    text = f"<code>{text}</code>"
                elif style in LEVELS:
                    text = f'<span class="text-{bs.get(style, style)}">{text}</span>'
                elif style == "muted":
                    text = f'<span class="text-muted">{text}</span>'
                spans.append(text)
            parts.append(f'<p class="mb-1 {cls}"><span class="me-1">{icons[e["level"]]}</span>{"".join(spans)}</p>')
            if e["details"]:
                for line in e["details"].splitlines():
                    if line.strip():
                        parts.append(f'<p class="mb-0 ms-3 text-muted">{html_escape(line)}</p>')
        parts.append("</div>")
        return Markup("".join(parts))
