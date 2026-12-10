Typing quantities on a tablet or a phone is slow: tap the field, wait for the keyboard,
delete the old value, type the new one. This module adds the **Step Input** widget for
integer and float fields: a large **−** button, the value and a large **+** button.

**One tap per step**: **+** and **−** change the value by the step set in the view
(1 by default), rounded to the field precision, so 0.1 + 0.1 + 0.1 shows 0.30.

**Bounds that follow the document**: a fixed minimum and maximum, or bounds read from
other fields of the record (for example the demand of a stock move). The buttons are
disabled at the bounds and a typed value outside them is brought back to the bound.

**Press and hold**: keeping a button pressed repeats the step until it is released or a
bound is reached.

**Forms and editable lists**: the widget works in both, for example on the quantity of
order lines. Typing stays possible; ArrowUp / ArrowDown keep moving between list rows and
the mouse wheel does not change the value by mistake. PageUp / PageDown step from the
keyboard.

**Unit of measure**: the unit of the record can be shown after the value.

**Touch ready**: on phones and touch screens the buttons are 44 px targets; on desktop
lists they stay compact.

The widget is declared in XML (`widget="step_input"`); no standard view is changed by the
module.

The behaviour follows the `sap.m.StepInput` control of OpenUI5; no OpenUI5 code is used.
