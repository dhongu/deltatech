A min–max pair (a temperature range, a tolerance, an accepted price band, an age interval)
is usually entered as two separate number fields: the user does not see the interval, and
nothing stops "from" being greater than "to". This module adds the **Range Slider** widget
for integer and float fields: one track with two handles, one for the "from" field and one
for the "to" field.

**Two fields, one interval**: the widget goes on the "from" field and names the "to" field
with the `end_field` option. The handles cannot cross, so from ≤ to always holds when the
values are set with the slider.

**Validation**: when "to" becomes smaller than "from" by another way (another input of the
form, an onchange), the widget shows a message and the record cannot be saved until it is fixed.

**Limits that follow the document**: a fixed minimum and maximum (0 and 100 by default), or
limits read from other fields of the record. The values snap to the step, rounded to the
field precision.

**Mouse, keyboard and touch**: drag a handle, click the track to move the nearer handle, or
use the arrow keys, PageUp / PageDown and Home / End on a focused handle. On phones and touch
screens each handle has a 44 px touch area and a drag with a finger does not scroll the page.

**Forms and editable lists**: read mode shows the interval as text ("20 – 60"); in an
editable list the arrow keys stay on the slider instead of moving to another row.

**Single handle**: without `end_field` the widget is a plain slider for one value, e.g. a
discount or a percentage.

**Tooltips you can type in**: the value can be shown above each handle while the slider is
hovered, focused or dragged. With the editable tooltip, the user types an exact value and
presses Enter; it is snapped to the step and kept within the limits and the other handle.

**Tick marks and labels**: marks under the track split it evenly when the number of steps
allows it; their labels are thinned out
when the field is narrow (on a phone, in a narrow column), or their number is fixed.

**Units**: a suffix such as `%` follows the values in the text, the tooltips and read mode.

The widget is declared in XML (`widget="range_slider"`); no standard view is changed by the
module.

The behaviour follows the `sap.m.RangeSlider` and `sap.m.Slider` controls of OpenUI5 (including
the advanced tooltips, inputs as tooltips and the responsive scale); no OpenUI5 code is used.
