# © 2026 Terrabit
# See README.rst file on addons root folder for license details

import io
from datetime import datetime, time
from zoneinfo import ZoneInfo

import babel.dates
import xlsxwriter

from odoo import fields, models
from odoo.exceptions import AccessError, UserError
from odoo.fields import Domain
from odoo.tools import format_date, format_datetime, formatLang, html2plaintext
from odoo.tools.misc import babel_locale_parse, get_lang

from . import schedule_tools

MAX_ROWS = 10000
# peste atâtea rânduri, clienții de e-mail taie mesajul: restul se văd în atașament
MAX_MAIL_ROWS = 500
NUMERIC_TYPES = ("integer", "float", "monetary")


class ScheduledReport(models.Model):
    """Content of the report. Everything here runs with the access rights of the user of the environment:
    the data is never read with sudo."""

    _inherit = "scheduled.report"  # pylint: disable=consider-merging-classes-inherited

    def _get_search_domain(self):
        self.ensure_one()
        definition = self.sudo()
        today = fields.Date.context_today(self)
        domain = self._eval_domain(today)
        if definition.period and definition.date_field:
            start, end = schedule_tools.period_range(definition.period, today, int(get_lang(self.env).week_start or 1))
            if self._get_field(definition.date_field).type == "datetime":
                tz = ZoneInfo(self.env.context.get("tz") or "UTC")
                start = start and schedule_tools.to_utc(start, time.min, tz)
                end = end and schedule_tools.to_utc(end, time.min, tz)
            if start:
                domain &= Domain(definition.date_field, ">=", start)
            if end:
                domain &= Domain(definition.date_field, "<", end)
        return domain

    def _get_search_order(self):
        """The groups first, so that they come in order, then the order of the report or of the model."""
        self.ensure_one()
        definition = self.sudo()
        order = [definition.group_field] if definition.group_field else []
        if definition.sort_field:
            order += [f"{definition.sort_field} {'desc' if definition.sort_desc else 'asc'}", "id"]
        else:
            order.append(self.env[definition.model]._order)
        return ", ".join(order)

    def _get_table(self, extra_domain=None):
        """The report as plain values, for the user of the environment."""
        self.ensure_one()
        if self.env.su:
            raise AccessError(self.env._("A scheduled report cannot be read with superuser rights."))
        # definiția raportului (titluri, coloane) nu conține date: destinatarul nu are drepturi pe ea
        definition = self.sudo()
        model = self.env[definition.model]
        model.check_access("read")
        records = model.search(
            self._get_search_domain() & Domain(extra_domain or Domain.TRUE),
            order=self._get_search_order(),
            limit=MAX_ROWS + 1,
        )
        if len(records) > MAX_ROWS:
            raise UserError(
                self.env._(
                    "The report has more than %s records. Restrict its filter or its period.",
                    formatLang(self.env, MAX_ROWS, digits=0),
                )
            )
        # fields_get întoarce doar câmpurile pe care utilizatorul le poate citi: celelalte coloane se omit
        names = {column.field_name for column in definition.column_ids} | {definition.group_field or "id"}
        infos = model.fields_get(names)
        if definition.group_field and definition.group_field not in infos:
            raise AccessError(self.env._("The field used for grouping cannot be read."))
        columns = []
        for column in definition.column_ids:
            info = infos.get(column.field_name)
            if info:
                columns.append(
                    {
                        "name": column.field_name,
                        "label": column.name or info["string"],
                        "type": info["type"],
                        "numeric": info["type"] in NUMERIC_TYPES,
                        "total": column.total and info["type"] in NUMERIC_TYPES,
                    }
                )
        if not columns:
            raise AccessError(self.env._("None of the columns can be read."))
        reader = _CellReader(records, infos)
        groups, by_key = [], {}
        for values in reader.rows:
            cells = [reader.get_cell(values, column["name"]) for column in columns]
            key, label = self._get_group(reader, values) if definition.group_field else (None, "")
            group = by_key.get(key)
            if group is None:
                group = by_key[key] = {"label": label, "rows": []}
                groups.append(group)
            group["rows"].append({"id": values["id"], "cells": cells})
        for group in groups:
            group["count"] = len(group["rows"])
            group["totals"] = self._get_totals(columns, group["rows"])
        return {
            "columns": columns,
            "groups": groups,
            "grouped": bool(definition.group_field),
            "has_totals": any(column["total"] for column in columns),
            "totals": self._get_totals(columns, [row for group in groups for row in group["rows"]]),
            "count": len(records),
            "model": definition.model,
        }

    def _get_group(self, reader, values):
        definition = self.sudo()
        cell = reader.get_cell(values, definition.group_field)
        value = cell["value"]
        if not value and cell["type"] not in ("integer", "boolean"):
            return False, self.env._("None")
        if cell["type"] not in ("date", "datetime"):
            return values[definition.group_field], cell["text"]
        day = value.date() if isinstance(value, datetime) else value
        locale = babel_locale_parse(get_lang(self.env).code)
        if definition.group_interval == "year":
            return day.year, str(day.year)
        if definition.group_interval == "month":
            return (day.year, day.month), babel.dates.format_date(day, "LLLL yyyy", locale=locale)
        if definition.group_interval == "week":
            day = schedule_tools.period_range("this_week", day, int(get_lang(self.env).week_start or 1))[0]
            return day, self.env._("Week of %s", format_date(self.env, day))
        return day, format_date(self.env, day)

    def _get_totals(self, columns, rows):
        """One cell per column: the sum per currency, for the columns with a total."""
        result = []
        for index, column in enumerate(columns):
            if not column["total"]:
                result.append(None)
                continue
            sums = {}
            for row in rows:
                cell = row["cells"][index]
                sums.setdefault(cell["currency"], [0.0, cell])[0] += cell["value"] or 0.0
            result.append(
                {
                    # sumele în monede diferite nu se adună între ele
                    "text": " + ".join(cell["format"](amount) for amount, cell in sums.values()),
                    "value": next(iter(sums.values()))[0] if len(sums) == 1 else None,
                }
            )
        return result

    # ------------------------------------------------------------------
    # formate
    # ------------------------------------------------------------------

    def _limit_table(self, table, limit=MAX_MAIL_ROWS):
        """The first rows of the table; the totals stay the ones of the whole report."""
        groups, left = [], limit
        for group in table["groups"]:
            if left <= 0:
                break
            groups.append({**group, "rows": group["rows"][:left]})
            left -= len(group["rows"])
        return {**table, "groups": groups, "shown": min(table["count"], limit)}

    def _render_table(self, table, links=True):
        self.ensure_one()
        limited = self._limit_table(table)
        # rutele web pun „m-” înaintea modelelor fără punct în nume
        path = table["model"] if "." in table["model"] else f"m-{table['model']}"
        return self.env["ir.qweb"]._render(
            "deltatech_scheduled_report.table",
            {
                "table": limited,
                "record_url": f"{self.get_base_url()}/odoo/{path}/" if links else False,
            },
        )

    def _render_xlsx(self, table):
        self.ensure_one()
        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {"in_memory": True})
        name = "".join(" " if char in "[]:*?/\\" else char for char in self.sudo().name).strip(" '")[:31]
        sheet = workbook.add_worksheet(name if name and name.lower() != "history" else None)
        formats = {
            (kind, bold): workbook.add_format({"bold": bold, **({"num_format": pattern} if pattern else {})})
            for bold in (False, True)
            for kind, pattern in {
                "text": "",
                "integer": "#,##0",
                "number": "#,##0.00##",
                "date": "yyyy-mm-dd",
                "datetime": "yyyy-mm-dd hh:mm",
            }.items()
        }
        header = workbook.add_format({"bold": True, "bottom": 1, "bg_color": "#E7E9ED"})

        def write(row, column, cell, kind_type, bold=False):
            value = cell["value"]
            if kind_type in NUMERIC_TYPES and value is not None:
                kind = "integer" if kind_type == "integer" else "number"
                sheet.write_number(row, column, value, formats[kind, bold])
            elif kind_type in ("date", "datetime") and value:
                sheet.write_datetime(row, column, value, formats[kind_type, bold])
            else:
                # write_string: un text care începe cu „=” rămâne text, nu devine formulă
                sheet.write_string(row, column, cell["text"][:32767], formats["text", bold])

        columns = table["columns"]
        # lățimea se calculează din textul formatat: Worksheet.autofit() nu ține cont de formatul numerelor
        widths = [
            max(
                [len(column["label"])]
                + [len(row["cells"][index]["text"]) for group in table["groups"] for row in group["rows"]]
            )
            for index, column in enumerate(columns)
        ]
        for index, column in enumerate(columns):
            sheet.write_string(0, index, column["label"], header)
        sheet.freeze_panes(1, 0)
        row = 1

        def write_totals(label, totals):
            sheet.write_string(row, 0, label, formats["text", True])
            for index, total in enumerate(totals):
                if total:
                    # eticheta ocupă prima coloană: totalul ei se scrie în aceeași celulă
                    if index == 0:
                        sheet.write_string(row, 0, f"{label}: {total['text']}", formats["text", True])
                    else:
                        write(row, index, total, columns[index]["type"], bold=True)

        for group in table["groups"]:
            if table["grouped"]:
                write_totals(f"{group['label']} ({group['count']})", group["totals"])
                row += 1
            for line in group["rows"]:
                for index, cell in enumerate(line["cells"]):
                    write(row, index, cell, columns[index]["type"])
                row += 1
        if table["has_totals"]:
            write_totals(self.env._("Total"), table["totals"])
        for index, width in enumerate(widths):
            sheet.set_column(index, index, min(width + 2, 60))
        workbook.close()
        return output.getvalue()

    def _render_pdf(self, table):
        self.ensure_one()
        # sudo doar pentru șablon și antetul companiei: tabelul e deja citit cu drepturile destinatarului
        content, _type = (
            self.env["ir.actions.report"]
            .sudo()
            ._render_qweb_pdf(
                "deltatech_scheduled_report.action_report_scheduled_report", self.ids, data={"table": table}
            )
        )
        return content


class _CellReader:
    """Values of the records as shown in a list: raw for the spreadsheet, formatted for the e-mail."""

    def __init__(self, records, infos):
        self.env = records.env
        self.model = records.browse()
        self.infos = infos
        self.currency_fields = {
            name: self.model._fields[name].get_currency_field(self.model)
            for name, info in infos.items()
            if info["type"] == "monetary"
        }
        extra = {name for name in self.currency_fields.values() if name}
        self.rows = records.read(list(set(infos) | set(self.model.fields_get(extra) if extra else ())))
        self.selections = {name: dict(info["selection"]) for name, info in infos.items() if info["type"] == "selection"}
        self.names = {}
        for name, info in infos.items():
            if info["type"] in ("many2many", "one2many"):
                related = self.env[info["relation"]].browse({rid for row in self.rows for rid in row[name]})
                self.names[name] = {record.id: record.display_name for record in related._filtered_access("read")}

    def get_cell(self, values, name):
        info, value = self.infos[name], values[name]
        kind = info["type"]
        cell = {"type": kind, "value": value, "currency": False}
        if kind == "monetary":
            currency = values.get(self.currency_fields[name]) or False
            cell["currency"] = currency and currency[0]
        if kind in NUMERIC_TYPES:
            cell["value"] = value or 0
            cell["format"] = self._get_number_format(name, kind, cell["currency"])
            cell["text"] = cell["format"](cell["value"])
        else:
            cell["text"] = self._get_text(name, kind, value)
            if kind == "datetime" and value:
                cell["value"] = fields.Datetime.context_timestamp(self.model, value).replace(tzinfo=None)
        return cell

    def _get_number_format(self, name, kind, currency_id):
        if kind == "integer":
            return lambda amount: formatLang(self.env, amount, digits=0)
        if currency_id:
            currency = self.env["res.currency"].browse(currency_id)
            return lambda amount: formatLang(self.env, amount, currency_obj=currency)
        digits = self.model._fields[name].get_digits(self.env) if kind == "float" else None
        return lambda amount: formatLang(self.env, amount, digits=digits[1] if digits else 2)

    def _get_text(self, name, kind, value):
        if kind == "boolean":
            return self.env._("Yes") if value else self.env._("No")
        if not value:
            return ""
        if kind == "many2one":
            return value[1] or ""
        if kind in ("many2many", "one2many"):
            return ", ".join(self.names[name][rid] or "" for rid in value if rid in self.names[name])
        if kind == "selection":
            return str(self.selections[name].get(value, value))
        if kind == "date":
            return format_date(self.env, value)
        if kind == "datetime":
            return format_datetime(self.env, value, tz=self.env.context.get("tz"), dt_format="short")
        if kind == "html":
            return html2plaintext(value)
        return str(value)
