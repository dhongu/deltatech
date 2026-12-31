1. Open **Settings › Translations › Import / Export › Export Translation** (the
   *Translations* menu needs developer mode), or any wizard declared with
   `js_class="step_wizard"`.

   ![Settings app with the Translations menu open and Export Translation highlighted under Import / Export](static/description/en/01_meniu_export_traducere.png)

2. The dialog shows the steps *Language & format*, *What to export* and *Summary*, and only
   the fields of the first step. The footer has **Next** and **Discard**; **Export** is not
   shown yet. Fill the first step and press **Next**.

   ![Step 1 of Export Translation: progress bar with three numbered steps, the Language and File Format fields, and the Next button](static/description/en/02_pas1_limba_format.png)

3. On *What to export*, choose **Model** and press **Next** without a model: the step does
   not change, the field is marked in red and a notification names it. The first step is
   now checked on the progress bar and **Back** returns to it, keeping the values.

   ![Step 2 refused: Model to Export is empty and red, the Invalid fields notification names it, step 1 is checked and Back is shown](static/description/en/03_pas2_model_obligatoriu.png)

4. Choose a model (for example **Country**) and, if needed, a domain. A domain the domain
   editor accepts but the model cannot use is refused by the Python check of the step.

   ![Step 2 with Country and the domain id = abc: the Invalid Operation dialog says The domain is not valid for Country](static/description/en/04_pas2_domeniu_invalid.png)

5. Check the values on **Summary**, then press **Export**. **Back**, or a click on a step
   already reached, returns to an earlier step; **Discard** closes the wizard at any time.

   ![Summary step listing Language, File Format, Export Type, Model to Export and Model Domain, with the Export button in the footer](static/description/en/05_rezumat.png)

6. The wizard shows its result as before, without steps: *Export Complete* and the file.

   ![Export Complete screen with the res_country.pot file and the Close button, without progress bar](static/description/en/06_export_terminat.png)

On a phone the progress bar collapses to "Step 2 of 3" with a progress line, and **Back** /
**Next** stay in the footer.

![Export Translation on a phone: Step 2 of 3 with a progress line, and Back and Next in the footer](static/description/en/07_mobil_pas2.png)
