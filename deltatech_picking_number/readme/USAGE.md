## Setting the Official Series

1. Go to *Inventory > Configuration > Operations Types*, open an operation type (for example
   *Delivery Orders*) and set *Sequence on Request* to the sequence of the official series. The
   standard sequence of the operation type (*Sequence Prefix*) keeps giving the working reference
   of the transfers. Give the official sequence the *No gap* implementation: a *Standard*
   sequence takes its numbers from a database sequence that is not rolled back, so a failed
   operation after the allocation would leave a gap in the series. Creating or editing a
   sequence requires the *Administration / Settings* access right.

![Delivery Orders operation type, General tab: the highlighted Sequence on Request field holds the official series sequence, above Sequence Prefix WH/OUT/](static/description/en/01_tip_operatie_secventa_la_cerere.png)

## Numbering a Transfer

2. Create or open a transfer with that operation type; it has the usual working reference, for
   example `WH/OUT/00037`, and the **Allocate number** button in its header.

![Ready delivery with the working reference WH/OUT/… and the Allocate number button, both highlighted](static/description/en/02_livrare_inainte_de_numerotare.png)

3. When the document has to be numbered (usually before validating and printing it), click
   **Allocate number**: the transfer gets the next number of the request sequence as its
   reference. The state of the transfer does not change. A transfer is numbered only once: the
   button is shown only on transfers without an allocated number, not cancelled, whose operation
   type has a request sequence, so it disappears after the allocation.

![The same delivery after Allocate number: the highlighted reference is now AVZ-000004, the Allocate number button is gone and the state is still Ready](static/description/en/03_livrare_cu_numar_alocat.png)

4. In *Inventory > Operations > Transfers > Deliveries*, sorted by *Reference*, the numbered transfers show consecutive
   official numbers, while drafts keep their working reference and consume no official number.

![Deliveries list sorted by Reference: AVZ-000001 to AVZ-000004 in the Done, Cancelled and Ready states, then the backorder WH/OUT/00003 (Ready) and a draft WH/OUT/00004 that keep their working references](static/description/en/04_lista_livrari_numerotate.png)

## Numbered Transfers Cannot Be Deleted

5. A transfer with an allocated number can no longer be deleted, even when cancelled: cancel it
   instead, so it stays in the list with its number.

![Cancelled delivery AVZ-000003 with the Invalid Operation dialog: The document AVZ-000003 has been numbered](static/description/en/05_stergere_refuzata.png)

## Backorders, Returns and Duplicates

6. A backorder, a return or a duplicate of a numbered transfer starts without an allocated
   number, with a working reference; *Back Order of* links a backorder to the original transfer.
   The **Allocate number** button is shown on it.

![Backorder WH/OUT/00003 of AVZ-000002, Ready, with the working reference, the Back Order of field and the Allocate number button highlighted](static/description/en/06_restanta_fara_numar.png)

7. Click **Allocate number** when it ships: it gets the next number of the series (here
   AVZ-000005), not the number of the original transfer.

![The same backorder after Allocate number: the reference is now AVZ-000005, Back Order of still shows AVZ-000002](static/description/en/07_restanta_cu_numar_propriu.png)

Since version 20.0.1.0.3, the update clears the allocated number that such copies inherited from
the original transfer in earlier versions (transfers whose reference differs from their allocated
number).
