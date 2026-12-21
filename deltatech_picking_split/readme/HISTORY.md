## 20.0.1.0.7 (2026-12-21)

- Fixed: splitting a line that was already picked kept the whole picked
  quantity on the original transfer, while the backorder received the rest of
  the demand again, so validating both shipped more than ordered (#4208). The
  wizard now refuses the split when the picked quantity is above the kept
  quantity; reduce the picked quantity first. The consultant sheet, the usage
  steps and the Romanian translation describe the new refusal.

## 20.0.1.0.6 (2026-12-02)

- Fixed: when every line kept its whole demand, the wizard still created an
  empty backorder and posted its link on the transfer. It now refuses the split,
  as it does when every line keeps nothing (before, that case silently did nothing).
- Fixed: keeping less than the reserved quantity removed the whole reservation
  of the line, so a Ready transfer went back to Waiting. The kept quantity is now
  reserved again on the lines that were reserved before the split.
- The *Action* menu entry and the window title read *Manual Backorder* (was
  *Manual backorderr*); the window has no empty block and no "or" between the
  buttons, and the hidden move column no longer shows as an empty column.
- Fixed: the message posted on the original transfer showed its HTML as text,
  so the link to the backorder could not be opened. It is now a working link.
- Romanian translation refreshed from a new template: the chatter message and
  the Apply button are translated again, with the Odoo terms (Restanță,
  Necesar, Păstrat).
- Consultant sheet (FISA_CONSULTANT.md, in Romanian) with screenshots, usage
  steps with screenshots for the Apps Store page and a demo GIF.
- Screenshots and demo GIF taken again on the Odoo 20 interface; the sheet and
  the usage steps name its buttons (the ⋮ Action menu, Reserve, Mark as To Do).

## 20.0.1.0.5 (2026-12-02)

- Fixed PICKSPLIT-001: the manual backorder wizard proposed as kept quantity the
  forecast of the product in its stock unit, without converting it to the unit
  of the move. A move in dozens with 6 units available proposed 6 dozen kept,
  and a move with stock missing proposed a negative quantity. The proposed kept
  quantity is now converted to the move unit, at least the reserved quantity,
  and limited between 0 and the demand.

## 20.0.1.0.4 (2026-11-11)

- Apps Store page: a fuller description (what the module does, the problem it solves, its main functions, dependencies and limits). No change in behavior.

## 20.0.1.0.3 (2026-10-09)

- Apps Store banner (banner.json).

## 20.0.1.0.2 (2026-10-08)

- Fixed PICKSPLIT-002: the manual backorder wizard checked the kept quantity
  only in the form. Through RPC or a stale wizard, a kept quantity above the
  demand raised the demand of the original move and created a backorder with a
  negative quantity. The wizard now refuses, before changing anything, a kept
  quantity below zero or above the current demand of the move, a move that no
  longer belongs to the transfer, and a transfer already done or cancelled.

## 19.0.1.0.1 (2026-09-29)

- Own module icon, instead of the generic gears it had.
