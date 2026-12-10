The examples below use the contact form and list, with the widget put on demo fields by inherited
views (*Opening hours*, *Delivery window* with *Deliver until*, *Customer score*). The module itself
changes no view: use the fields of your own project (see *Configuration*).

1. Open a record whose view uses the **Range Slider** widget: each field shows a track with its
   handles on the values and the interval as text on the right. A field without `end_field` has a
   single handle.

   ![Contact form: Opening hours has handles at 7.0 and 20.0, Delivery window at 9.0 and 17.0, and Customer score has a single handle at 70; the intervals are shown as text on the right of each track](static/description/en/01_formular_interval.png)

2. Move a handle with the keyboard: press Tab until the handle has the focus, then ArrowRight /
   ArrowUp add one step, ArrowLeft / ArrowDown remove one, PageUp / PageDown move by ten steps,
   Home / End go to the lowest / highest value the handle may take. With the mouse or a finger,
   drag the handle; the value is written when you release it. A click on the track moves the
   nearer handle there.

   ![Delivery window after three presses on ArrowRight with a step of 0.5: the left handle is at 10.5 and the text reads 10.5 – 17.0](static/description/en/02_maner_tastatura.png)

3. Limits can come from other fields of the record (`min_field`, `max_field`). Here the delivery
   window is bounded by the opening hours: after PageDown on the closing hour (20.0 → 15.0), the
   delivery track ends at 15.0 and End on its right handle stops there.

   ![Opening hours shortened to 7.0 – 15.0 and Delivery window 9.0 – 15.0, its right handle at the end of the track, at the closing hour](static/description/en/03_limite_din_program.png)

4. The handles never cross. If "to" becomes smaller than "from" another way, for example typed in
   *Deliver until*, the widget turns red with "Delivery window must not be greater than Deliver
   until" and the record cannot be saved until it is fixed.

   ![Deliver until typed as 8.0: Delivery window is red with 9.0 – 8.0 and the error message, and a warning sign is shown next to the save button](static/description/en/04_validare_interval.png)

5. In an editable list, the rows that are not being edited show the interval as text; the edited
   row shows the track. The arrow keys stay on the slider instead of moving to another row.

   ![Editable contact list: the edited row has the track with handles at 8.0 and 14.0, the other rows show only their interval, such as 9.0 – 17.0](static/description/en/05_lista_editabila.png)

6. On a phone or a touch screen each handle has a 44 × 44 px touch area and a finger drag does
   not scroll the page.

   ![Contact form on a phone: Opening hours, Delivery window and Customer score with large handles, the intervals 7.0 – 20.0 and 9.0 – 17.0 and the score 70 on the right](static/description/en/06_mobil_formular.png)
