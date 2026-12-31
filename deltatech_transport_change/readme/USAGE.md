Turn on developer mode first: the menus are under **Settings > Technical > Transport**
and only Settings administrators can open them. The Python package `GitPython` must be
installed on the server.

### 1. Register the Git repository

Go to **Settings > Technical > Transport > Repositories** and create a repository:

- **Module Code**: the folder of the target Odoo module inside the repository (letters,
  digits and underscores only); the folder must contain a `__manifest__.py`;
- **Git URL**: the HTTPS address of the repository;
- **Branch**: the branch the changes are pushed to (it is created on the first push if it
  does not exist);
- **Credential Type**: **HTTPS** (the default; **SSH Key** is not used), with **Git Username** and a token with write access in **Git Token / Password**.

![Repository form: Module Code, Git URL, Branch, Credential Type HTTPS and the masked token highlighted](static/description/en/01_depozit_git.png)

### 2. Define what to export

Go to **Settings > Technical > Transport > Configurations** and create a configuration:
pick the **Model**, the **Fields** to export (only fields of that model are offered), an
optional **Domain** to filter the records, and the **Git Repository**.

![Configuration form: Model Partner Tags, the Color, Name and Category fields, the domain Name contains Distribuitori with 3 records, the Git repository and the Generate File button highlighted](static/description/en/02_configurare_export.png)

### 3. Export

Click **Generate File**. The repository is cloned in a temporary folder, the CSV is
written to `<module>/data/<model>.csv` (`<model>-<id>.csv` for a second configuration of
the same model on the same repository; the name is kept in **Export File** after the
first export), added to the `data` list of the module's
`__manifest__.py`, the module version is increased, and the change is committed and
pushed to the branch. A notification confirms the result: **Exports completed**, or
**Exports failed** when the clone or the push did not succeed.

![The Exports completed notification after Generate File](static/description/en/03_rezultat_export.png)

### 4. Check the result

The form is reloaded after the export. **Last Export**
shows when the push reached the repository, **Export File** shows the name of the file
written in the repository (it appears after the first successful export and is reused by
the next exports), and the chatter holds the generated CSV and
the result of the push (**[Git] Commit & push succeeded on ...** or **[Git] Push failed
on ...** / **[Git] Repository clone failed: ...**).

![Configuration after the export: Last Export filled in, and in the chatter the attached CSV and the commit and push message](static/description/en/04_jurnal_export.png)

The CSV starts with the External ID column; relational fields are written as `field/id`
columns with the external IDs of the related records:

```text
id,color,name,parent_id/id
__export__.res_partner_category_43_8345ea89,1,Distribuitori,
__export__.res_partner_category_44_c2e8a9dc,4,Distribuitori zona Vest,__export__.res_partner_category_43_8345ea89
```

Update the configuration module on the target database to load the data: the records are
matched by their external IDs, so existing ones are updated instead of duplicated.

### 5. Export several configurations at once

In the list of configurations, select them and use **Actions > Export CSV**. The
configurations of one repository go into a single commit, with a single version bump.
The same notification is shown and the list is reloaded: check **Last Export** and the
chatter of each configuration. If a configuration has no records or no fields, nothing is
pushed and the error names the configuration. If one repository fails, the others are
still pushed and the failure is written in the chatter of its configurations. Use **Export CSV**, not the standard
**Export**, which only downloads a file.

![Configurations list with two rows selected and the Actions menu open on Export CSV](static/description/en/05_export_din_lista.png)
