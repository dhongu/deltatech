## Export Attachments

1. Activate the developer mode, then go to **Settings > Technical > Database Structure > Export
   attachment**.
2. In the **Domain** field, set the rules that select the attachments to export. The default
   domain `[("mimetype","not in",["application/pdf"])]` exports every attachment that is not a
   PDF. Below the rules, the editor shows how many attachments match the domain.

   ![The Export attachment window with the Domain field set to Resource Model is equal to res.partner and Resource ID is equal to the ID of the partner Demo Client SRL, matching 4 records, and the Apply button](static/description/en/01_asistent_export_domeniu.png)

3. Click **Apply**. The wizard bundles the content of the matching attachments into a ZIP
   archive, whether it is stored in the filestore or in the database, and shows the result:
   - **Exported attachments**: the number of files in the archive;
   - **URL attachments skipped (no binary content)**: link attachments, which have no file to save;
   - **Attachments without readable content (not included in the archive)**: a warning listing,
     as `[ID] name`, the attachments that have a recorded size but whose file cannot be read
     (for example, lost from the filestore). Recover these files from another backup.

   ![The Export Complete screen: Exported attachments 2, URL attachments skipped 1, the warning listing certificat_conformitate.txt as an attachment without readable content, and the ExportOdooAttachment.zip download link](static/description/en/02_rezultat_export.png)

4. Click **ExportOdooAttachment.zip** to download the archive, then **Cancel** to close the
   wizard. In the archive, filestore files keep their internal storage path and
   database-stored files are placed under `db/<id>_<name>`.

   ![Content of the ExportOdooAttachment.zip archive: the database-stored file db/ID_fisa_client.txt and the filestore file with its internal storage path, each with its size in bytes](static/description/en/03_continut_arhiva.png)

**Note:** attachments linked to binary fields of records (for example product or contact images)
are not returned by default. Any condition on `res_field` or `id` removes this default filter:
to export them **together with** the regular attachments, add
`"|", ("res_field","=",False), ("res_field","!=",False)`; `("res_field","like","%")` alone exports
**only** the field attachments.
