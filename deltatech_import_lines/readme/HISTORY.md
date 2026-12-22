## 19.0.1.0.1 (2026-12-07)

- Fix: Next and Preview in the import wizard no longer raise an access
  error for users that are not the superuser; the file reader deletes its
  temporary standard import record with elevated rights.

## 19.0.1.0.0 (2026-10-26)

- New module: wizard to load document lines from XLSX, XLS, ODS, CSV and
  TXT files, with column mapping, product matching by reference, barcode
  or name, preview with the rows in error and mappings saved per document
  type and partner.
