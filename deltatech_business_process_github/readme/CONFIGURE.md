1. In GitHub, create a private repository for the implementation project.
2. Create a fine-grained personal access token. Limit it to this repository and give it
   read and write access to **Contents** and **Issues**.
3. In Odoo, open **Business process > Business process > Projects** and open the project.
4. On the **GitHub** tab, fill in the repository as `owner/name`, select the role and paste
   the token. Use *Publisher* in the Terrabit database and *Subscriber* in the customer
   database.
5. Click **Connect**. The status changes to *Synchronized* and the branch is filled in.
6. In the Terrabit database, click **Publish processes**. In the customer database, click
   **Sync now**. After that, the cron synchronizes the project every 15 minutes.

Only a user in the **Business Admin** group can see the token and change the connection.
