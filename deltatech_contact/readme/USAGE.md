You can keep the personal data of an individual on the contact: the CNP (Romanian Personal Numeric
Code), the identity card, the birthdate and the gender. Odoo sets the birthdate and the gender from
the CNP.

In Odoo 20, **Contacts** opens a new contact as a company, and there is no person / company switch.
Odoo shows a contact as a company when it has no parent company and has a **Tax ID**. The tab
**Personal Data** is on each contact of the type *Contact*, except a company with a **Tax ID**.

**Step 1 — Create an individual without a company**

1. Open **Contacts → Contacts** and click **New**.
2. Enter the name of the person. Keep the field **Company Employer** empty.
3. Open the tab **Personal Data** and enter the CNP.
4. In **Card ID Number**, enter the series and the number of the identity card.
5. In **Card ID Issued**, enter the issuing authority and the date.
6. Save the contact.

When you leave the field **CNP**, Odoo sets **Birthdate** and **Gender** from the CNP. When you save
the contact, Odoo checks the control digit of the CNP.

![The contact Maria Ionescu, without a company and without a Tax ID: the tab Personal Data shows Card ID Number PH 123456, Card ID Issued SPCLEP Ploiești on Jun 1, 2020, and the marked fields CNP 2900315400018, Birthdate Mar 15, 1990 and Gender Female](static/description/en/01_persoana_date_personale.png)

**Step 2 — Make sure that a company has no personal data**

1. Open a company that has a **Tax ID**, for example Agro Prod SRL.

The form does not show the tab **Personal Data**, because the identity data is only for persons.

![The company Agro Prod SRL with the Tax ID RO14399840: the marked row of tabs shows only Contacts, Sales & Purchase and Notes, without Personal Data](static/description/en/02_firma_fara_date_personale.png)

**Step 3 — Enter the means of transport**

1. Open the person from step 1.
2. Open the tab **Sales & Purchase**.
3. In **Mean Transport**, enter the plate number of the car, for example B 123 ABC.

The field is under **Reference**. It is not on a company with a **Tax ID**.

![The tab Sales & Purchase of the contact Maria Ionescu: under Reference, the marked field Mean Transport has the value B 123 ABC](static/description/en/03_mijloc_transport.png)

**Step 4 — Show only the persons**

1. Open **Contacts → Contacts** and change to the list view.
2. In the search, select the filter **Persons**.

The list shows only the contacts without a parent company that are not companies. The users of Odoo
are persons too. The filter **Companies** shows the opposite list. The filters **Delivery** and
**Invoice** show the addresses of these types.

**Warning:** a company without a **Tax ID** is in the filter **Persons** and has the tab **Personal
Data**. Enter the **Tax ID** on all companies.

![The list of contacts with the marked filter Persons: three rows, Administrator, Maria Ionescu and Test User; the company Agro Prod SRL is not in the list](static/description/en/04_filtru_persoane.png)

## Special cases

**A contact of a company.** A person linked to a company in **Company Employer** also has the tab
**Personal Data**. The addresses of the types *Delivery* and *Invoice* do not have it.

**An invalid CNP.** If you save an existing contact with an invalid CNP, Odoo stops and shows the
message *CNP invalid*. If you save a new contact with an invalid CNP, Odoo clears the CNP and shows
no message.

**A change of the birthdate.** If you change **Birthdate**, Odoo changes the date digits of the CNP
and calculates its control digit again. Make sure that the CNP is the same as on the identity card.

**The quick-create form.** The form that opens when you create a contact from another document has
the same identity fields.
