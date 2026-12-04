Adds an **Import Components** button on draft and confirmed
manufacturing orders that adds component moves from a file with the
wizard of `deltatech_import_lines`.

- The file columns are imported as product, quantity and, optionally,
  unit of measure.
- Only goods are matched as components (services are not searched).
- Each row becomes a component move, prepared as a component added by
  hand (locations, operation, procurement method).
- On a confirmed order, the new components are confirmed.
- The product to produce cannot be imported as its own component.

Installed automatically when both Manufacturing and
`deltatech_import_lines` are installed.
