The examples below use **Settings › Technical › User Interface › Sequences & Identifiers › Sequences** (developer
mode), with the widget put on *Sequence Size* (0 to 10) and *Step* by an inherited view. The
module itself changes no view: use the fields of your own project (see *Configuration*).

1. Open a record whose view uses the **Step Input** widget and click or tap the field: a
   **−** button appears before the value and a **+** button after it. Without the focus the
   field looks like a standard numeric field.

   ![Sequence form: Sequence Size has the focus, with the minus button before the value 4 and the plus button after it; Step, with the value 1, has no buttons](static/description/en/01_formular_butoane.png)

2. Press **+** or **−**: the value changes by one step and the field keeps the focus (on a
   phone, the keyboard does not open again). Keep the button pressed to repeat the step.

   ![Sequence Size after two presses on plus: the value went from 4 to 6](static/description/en/02_plus_apasat.png)

3. At the minimum or the maximum the matching button is disabled.

   ![Sequence Size at its maximum 10: the plus button is greyed out, the minus button is active](static/description/en/03_limita_maxima.png)

4. You can also type the value; a value outside the bounds is brought back to the nearest
   bound when you leave the field (25 becomes 10 here). PageUp / PageDown change the value by
   one step; ArrowUp / ArrowDown and the mouse wheel do not change it.

   ![Sequence Size after typing 25: the value shown is the maximum 10 and the plus button is disabled](static/description/en/04_valoare_tastata.png)

5. In an editable list the buttons appear in the edited row, in the focused cell; save the row
   as usual.

   ![Editable list of sequences: the edited row shows minus and plus around the value 4, aligned right; the other rows show only their values](static/description/en/05_lista_editabila.png)

6. On a phone or a touch screen the buttons are 44 × 44 px.

   ![Sequence form on a phone: Sequence Size has the focus, with large minus and plus buttons around the value 5](static/description/en/06_mobil_formular.png)
