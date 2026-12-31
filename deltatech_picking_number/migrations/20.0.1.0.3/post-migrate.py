# ©  2008-2021 Deltatech
# See README.rst file on addons root folder for license details

import logging

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    # Before 20.0.1.0.3 (19.0.1.0.3) the request number was copied to backorders, returns and duplicates.
    # A transfer numbered on demand gets the request number as its reference too, so a
    # transfer whose reference differs from its request number only inherited it.
    cr.execute(
        """
        UPDATE stock_picking
           SET request_number = NULL
         WHERE request_number IS NOT NULL
           AND name IS DISTINCT FROM request_number
        """
    )
    if cr.rowcount:
        _logger.info("Cleared the inherited request number on %s transfers", cr.rowcount)
