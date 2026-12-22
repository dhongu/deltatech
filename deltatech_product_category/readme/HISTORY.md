## 19.0.1.0.4 (2026-12-08)

- Installation keeps the existing product categories without a company (shared), instead of giving them all the company of the installing user ([#4531](https://github.com/dhongu/deltatech/issues/4531)). Databases where the module is already installed are not changed: review the company of their categories before unticking the setting.

## 19.0.1.0.3 (2026-12-04)

- Description: the duplicated Romanian feature list is removed; default company on new products documented.
- Consultant sheet (RO), usage with screenshots and demo GIF for the Apps Store.

## 19.0.1.0.2 (2026-10-30)

- Own module icon in the flat style of the other modules.

## 19.0.1.0.1 (2026-10-22)

- Listed on Odoo Apps as *Product Category per Company* (was *Products Category*). The technical name `deltatech_product_category` does not change.

## 19.0.1.0.0 (2026-10-14)

- Migrated from 18.0.
- The settings checkbox uses the 19.0 `<setting>` layout in the Companies block.
- Saving the settings keeps the standard categories shared (no company): "All" in databases migrated from 18.0 and "Goods", "Expenses", "Services" added by Odoo 19.0.
