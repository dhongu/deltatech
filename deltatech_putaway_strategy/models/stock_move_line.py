import logging
import time

from odoo import models
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)


class StockMove(models.Model):
    _inherit = "stock.move"

    def _action_assign(self, force_qty=False):
        """Suprascrie atribuirea pentru a aplica automat splitarea liniilor de mișcare
        în funcție de capacitatea locațiilor de destinație.

        Suplimentar, pentru livrările al căror tip de operație are activ
        `avoid_root_location_on_reservation`, locația sursă (rădăcina depozitului,
        ex. `D1/S`) este exclusă din rezervare: marfa care nu a fost încă pusă la raft
        nu trebuie alocată automat pe vânzări. Excluderea se transmite prin cheia de
        context `exclude_location_ids`, consumată de `stock.quant._get_gather_domain` din acest
        modul. Filtrul este `not in` (potrivire exactă), deci
        sublocațiile (rafturile) rămân eligibile pentru rezervare.
        """
        start_time = time.time()

        # Excluderea se aplică per livrare, nu global pe recordset: `_action_assign` poate
        # primi într-un singur apel mișcări din mai multe tipuri de operație (rezervare în
        # masă, planificator). Contextul se pune doar pe mișcările livrărilor cu flag activ,
        # fiecare excluzându-și doar propria locație sursă; mișcările fără flag se rezervă
        # fără excludere (issue #3984).
        # Ordinea din recordset este ordinea de rezervare (planificatorul trimite mișcările
        # sortate după prioritate și dată), iar la stoc insuficient ea decide cine primește
        # marfa. De aceea recordset-ul se împarte în secvențe *consecutive* cu aceeași
        # excludere, nu în grupuri globale: ordinea se păstrează exact, iar cazul uzual
        # (o singură politică) rămâne un singur apel.
        res = None
        for moves, exclude_location_ids in self._split_by_root_exclusion():
            if exclude_location_ids:
                moves = moves.with_context(exclude_location_ids=exclude_location_ids)
            res = super(StockMove, moves)._action_assign(force_qty=force_qty)
        # Apelăm splitarea pe toate liniile de mișcare implicate
        # Facem o buclă până când nu mai sunt necesare splitări

        lines_to_process = self.move_line_ids

        while lines_to_process:
            # per-reservation tracing: useful when debugging a putaway split, but it runs on
            # every _action_assign - 8.150 lines in 16h of production, for nothing an operator
            # or a reader of the log ever acts on. DEBUG keeps it available with --log-level.
            _logger.debug("Processing %d move lines", len(lines_to_process))
            is_split, to_reprocess = lines_to_process._split_by_putaway_capacity()
            if is_split:
                # Dacă am făcut split, verificăm să nu fi intrat într-o buclă infinită
                if lines_to_process == to_reprocess:
                    raise UserError(self.env._("Cannot assign move lines to locations"))
                lines_to_process = to_reprocess
            else:
                lines_to_process = False

        # Curățăm liniile care au rămas cu cantitate zero în urma splitării
        lines_with_zero_qty = self.move_line_ids.filtered(lambda line: line.quantity == 0)
        if lines_with_zero_qty:
            lines_with_zero_qty.unlink()

        _logger.debug("_action_assign executed in %.3f seconds", time.time() - start_time)
        return res

    def _split_by_root_exclusion(self):
        """Împarte mișcările, în ordinea din recordset, în secvențe consecutive cu aceeași
        excludere de locație. Întoarce o listă de perechi `(mișcări, exclude_location_ids)`;
        lista de excludere e goală pentru mișcările al căror tip de operație nu are activ
        `avoid_root_location_on_reservation`. Un recordset gol dă o singură secvență goală,
        ca apelul părinte să se facă la fel ca în standard."""
        chunks = []
        current_key = None
        for move in self:
            picking = move.picking_id
            picking_type = picking.picking_type_id
            avoid_root = picking_type.code == "outgoing" and picking_type.avoid_root_location_on_reservation
            key = tuple(picking.location_id.ids) if avoid_root else ()
            if chunks and key == current_key:
                chunks[-1][0].append(move.id)
            else:
                chunks.append(([move.id], key))
                current_key = key
        if not chunks:
            return [(self, [])]
        return [(self.browse(ids), list(key)) for ids, key in chunks]

    def _action_done(self, cancel_backorder=False):
        """La finalizarea mișcării, verificăm încă o dată dacă nu s-a depășit capacitatea.
        Aceasta este o ultimă barieră de siguranță împotriva depășirii limitelor.
        """
        res = super()._action_done(cancel_backorder=cancel_backorder)
        # Destinațiile reale sunt pe linii: mișcarea poate avea ca destinație rădăcina (ex. `D1/S`),
        # iar liniile ajung pe rafturile alese de putaway. Le verificăm pe toate.
        for location_dest in res.location_dest_id | res.move_line_ids.location_dest_id:
            if location_dest.usage == "internal" and location_dest.max_products_leaf:
                # `current_products` / `max_products` sunt compute *nestocate*. Apelarea directă a
                # metodei de compute se face în afara mașinăriei ORM, deci atribuirile din ea nu
                # mai umplu doar cache-ul: devin `write()` real pe `stock.location`. Asta cere
                # drepturi de Inventory/Administrator și bloca validarea transferurilor pentru un
                # simplu utilizator de stoc (`stock.group_stock_user`). Pe deasupra, valoarea era
                # oricum recalculată la citirea de mai jos, care se făcea pe alt env.
                # Corect: invalidăm cache-ul și lăsăm ORM-ul să calculeze la citire, pe același
                # recordset. `sudo()` fiindcă sunt metrici derivate din quant-uri (deja citite cu
                # sudo în interiorul compute-ului), nu date de business.
                location_dest = location_dest.sudo()
                location_dest.invalidate_recordset(["current_products", "max_products", "occupancy_ratio"])
                if location_dest.current_products > location_dest.max_products_leaf:
                    raise UserError(
                        self.env._(
                            "Location %(location)s is over capacity (%(current)s > %(max)s)",
                            location=location_dest.display_name,
                            current=location_dest.current_products,
                            max=location_dest.max_products_leaf,
                        )
                    )
        return res


class StockMoveLine(models.Model):
    _inherit = "stock.move.line"

    def _apply_putaway_strategy(self):
        if self.env.context.get("avoid_putaway_rules") or not self:
            return super()._apply_putaway_strategy()
        if any(self.mapped("picking_type_id.avoid_putaway_rules")):
            return super(StockMoveLine, self.with_context(avoid_putaway_rules=True))._apply_putaway_strategy()

        # Raftul de pe care pleacă marfa nu poate fi propus ca destinație de
        # `prefer_existing_stock_location`, chiar dacă produsul mai are stoc acolo.
        return super(
            StockMoveLine, self.with_context(putaway_exclude_location_ids=self.location_id.ids)
        )._apply_putaway_strategy()

    def _split_by_putaway_capacity(self):
        # Logica de splitare a liniilor care depășesc capacitatea locației
        is_split = False
        exclude_location = self.env.context.get("exclude_location", self.env["stock.location"])
        to_reprocess = self.env["stock.move.line"]
        new_lines = self.env["stock.move.line"]
        for line in self:
            if line.location_dest_id.max_products_leaf:
                # Spațiul ocupat deja (fizic + planificat în DB). Vezi nota din `_action_done`:
                # compute-urile nestocate se citesc prin ORM, nu se apelează direct, altfel
                # atribuirile din ele devin `write()` pe stock.location și cer drepturi de
                # administrator de stoc. Citirea se face acum pe *același* recordset pe care se
                # aplică `exclude_move_line_id`, altfel contextul nu avea niciun efect.
                location_dest = line.location_dest_id.sudo().with_context(exclude_move_line_id=line.id)
                location_dest.invalidate_recordset(["current_products", "planned_products"])
                occupied = location_dest.current_products + location_dest.planned_products

                # Spațiul liber e în unitatea de bază a produsului (ca quant-urile); îl convertim
                # în unitatea liniei înainte de a-l compara cu `line.quantity`.
                qty_available = line.location_dest_id.max_products_leaf - occupied
                product_uom = line.product_id.uom_id
                if product_uom.compare(qty_available, 0) > 0 and line.uom_id != product_uom:
                    qty_available = product_uom._compute_quantity(qty_available, line.uom_id, rounding_method="DOWN")
                line_uom = line.uom_id or product_uom

                if line_uom.compare(qty_available, 0) <= 0:
                    # locatia aleasa nu mai este disponibila (plina sau depasita)
                    # un raft plin e un caz normal de rutare (linia merge pe alt raft), nu o anomalie
                    _logger.info("Location %s is not available anymore", line.location_dest_id.display_name)
                    exclude_location += line.location_dest_id
                    is_split = True
                    rest = line.quantity
                    line.write({"quantity": 0})

                    new_lines |= line.copy(
                        {
                            "quantity": rest,
                            "location_dest_id": line.move_id.location_dest_id.id,
                        }
                    )
                    continue

                if line_uom.compare(qty_available, line.quantity) < 0:
                    # Excludem locația curentă din următoarea căutare de locație
                    exclude_location += line.location_dest_id

                    is_split = True
                    rest = line.quantity - qty_available
                    # Ajustăm linia curentă la capacitatea maximă a locației
                    line.write({"quantity": qty_available})
                    # Pregătim o linie nouă pentru restul cantității
                    new_lines |= line.copy(
                        {
                            "quantity": rest,
                            "location_dest_id": line.move_id.location_dest_id.id,
                        }
                    )

        if new_lines:
            new_lines.with_context(exclude_location=exclude_location)._apply_putaway_strategy()
            # O linie pentru care strategia nu a găsit altă locație revine pe una deja exclusă
            # (plină); n-o mai reprocesăm, altfel bucla din `_action_assign` nu s-ar mai opri.
            # Rămâne acolo, iar verificarea de la validare blochează depășirea.
            to_reprocess |= new_lines.filtered(lambda ml: ml.location_dest_id not in exclude_location)
        return is_split, to_reprocess
