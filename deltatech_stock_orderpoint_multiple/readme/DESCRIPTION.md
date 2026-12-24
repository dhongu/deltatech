Odoo a eliminat câmpul `qty_multiple` de pe `stock.warehouse.orderpoint` la trecerea
la versiunea 19.0 (commit `09d6c79f0e4`, "replace `qty_multiple` by replenishment
unit in orderpoints"), înlocuindu-l cu `replenishment_uom_id` - o unitate de măsură
alternativă legată explicit de produs sau de furnizor. Mecanismul nou rotunjește
mereu în sus și necesită UoM-uri configurate per produs/furnizor - infrastructură
care de regulă nu există deja pentru clienții care doar aveau un multiplu simplu
(ex. "100 buc/cutie") completat pe regula de aprovizionare.

Acest modul reintroduce `qty_multiple` ca în Odoo <= 18.0, fără nicio dependență de
unități de măsură suplimentare. Dacă `qty_multiple` e setat pe o regulă de
aprovizionare, cantitatea de comandat se rotunjește direct la un multiplu al acestei
valori; altfel comportamentul nativ (`replenishment_uom_id`) rămâne neschimbat.

Rotunjirea urmează Odoo <= 18.0 - în jos când există un plafon (`product_max_qty`),
ca să nu fie depășit, în sus în rest - cu o singură abatere deliberată: niciodată
până la zero. Când necesarul e mai mic decât multiplul, rotunjirea din Odoo <= 18.0
îl ducea la 0 și regula nu mai comanda niciodată, adică un plafon sub multiplu dezactiva
regula în tăcere. În acest caz se comandă un multiplu întreg.
