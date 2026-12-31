Give transfers a second, official number only when you decide to: an operation type can
carry an extra "request" sequence, and the **Allocate number** button on the transfer
takes the next number from it. Drafts, test transfers and transfers cancelled before being
numbered no longer consume numbers from the official series, so the numbered documents stay
consecutive (use a *No gap* sequence for the official series).

- **Second sequence per operation type**: the *Sequence on Request* field on the operation
  type, next to the standard reference sequence, sets the series used for allocated
  numbers.
- **Number on demand**: the **Allocate number** button on the transfer form takes the next
  number from that sequence and sets it as the transfer reference; the number is also
  kept in the *Request Number* field of the transfer.
- **Allocated only once**: the button is shown only on transfers that can still be
  numbered (no request number yet, not cancelled, operation type with a request sequence).
  Backorders, returns and duplicates start without a request number and get their own.
- **Protected numbering**: a transfer with an allocated number cannot be deleted, so no
  number disappears from the series.
