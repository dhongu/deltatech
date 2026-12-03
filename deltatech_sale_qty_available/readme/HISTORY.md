## 19.0.1.0.6 (2026-12-02)

- Fix the "Is ready" check on draft/sent quotations: the quantity of the line is now converted to the stock unit of measure of the product before comparing it with the available stock (Refs #3530).
- Fix the same stock being reused by several lines with the same product: the demand of the lines is cumulated per product (Refs #3531). For the "direct" policy the result is unchanged (one ready line is enough); for "one" every line must fit in what is left.

## 19.0.1.0.5 (2026-11-11)

- Apps Store page: a fuller description (what the module does, the problem it solves, its main functions, dependencies and limits). No change in behavior.

## 19.0.1.0.4 (2026-10-02)

- Fix the "Is ready" filter on sale orders: it returned exactly the orders that are not ready (the ORM sends the `in` operator, the search method only handled `=`). `=`, `!=`, `in` and `not in` are now handled; the tests check the result.

## 19.0.1.0.3 (2026-09-29)

- Own module icon, instead of the generic gears it had.
