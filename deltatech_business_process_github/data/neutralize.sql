-- A copy of the customer database (Odoo.sh staging, odoo-bin neutralize) must never
-- write in the customer repository: drop the tokens and the pending writes.
UPDATE business_project SET github_token = NULL, github_sync_state = 'not_connected'
 WHERE github_token IS NOT NULL;
DELETE FROM business_github_outbox;
