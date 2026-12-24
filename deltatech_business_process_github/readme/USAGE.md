Terrabit and the customer share one implementation project through a private GitHub repository.
Terrabit publishes the processes. The customer runs the user acceptance tests and reports issues.
Each database keeps its own copy, so both sides work in Odoo.

Set up the connection first, as `CONFIGURE.md` shows.

**Step 1 — Connect the project**

1. Open **Business process > Business process > Projects** and open the project.
2. On the **GitHub** tab, fill in **GitHub Repository**, **GitHub Role** and **GitHub Token**.
3. Click **Connect**.

![Project not connected: GitHub Repository, GitHub Role and the Connect button](static/description/en/01_proiect_neconectat.png)

Odoo checks the access to the repository. **GitHub Status** changes to **Synchronized** and
**GitHub Branch** shows the default branch. The **Sync now** button appears in the header.

![Connected project: GitHub Status Synchronized and the Sync now button](static/description/en/02_proiect_conectat.png)

If the repository does not exist or the token has no access, a red message shows the error.
**GitHub Status** stays **Not connected**, so nothing is synchronized. Correct the repository or the
token, then click **Connect** again.

![Connection failed: the red message No access to the repository, GitHub 404: Not Found](static/description/en/03_eroare_conectare.png)

**Step 2 — Publish the processes (Terrabit database)**

1. Open the project with the role **Publisher (Terrabit)**.
2. Click **Publish processes**.

Odoo writes one file `processes/<code>/process.json` for each process of the project. A process
that did not change since the last publication is not written again.

![Publisher project: the Publish processes button in the header](static/description/en/04_proiect_publisher.png)

**Step 3 — Synchronize the processes (customer database)**

1. Open the project and click **Sync now**.
2. Open **Business process > Business process > Business Process**.

The processes from the repository appear with the same codes and names. A process with the same
code that came earlier from the process library is not duplicated. A cron job synchronizes all
connected projects every 15 minutes.

![The processes in the customer database after the synchronization](static/description/en/05_procese_sincronizate.png)

**Step 4 — Read a synchronized process**

Open a synchronized process. A blue message tells you that the description and the steps are
read-only. **GitHub Path** shows the file in the repository. The other fields, for example the
responsible persons and the dates, stay editable.

If Terrabit adds a step, the step appears at the next synchronization. If Terrabit removes a step,
Odoo archives it. Old tests on that step stay.

![A synchronized process: the blue read-only message and the GitHub Path field](static/description/en/06_proces_doar_citire.png)

**Step 5 — Run a user acceptance test**

1. Open **Business process > Business process > Process Tests** and create a test for the process.
2. Set **Scope** to **User Acceptance**.
3. Click **Run**.
4. In **Process steps**, set the **Result** of each step.
5. Click **Done**.

![A user acceptance test in progress: the results of the steps and the Done button](static/description/en/07_test_uat.png)

Odoo writes the test to the repository as `tests/<project code>-<key>.json`. The file contains
the result, the observations and the tester of each step. **GitHub Path** shows the file. If you
set the test back to draft and close it again, Odoo updates the same file.

Odoo writes the test only on a **Subscriber (customer)** project, and only for the scope
**User Acceptance**. Other tests stay in their database.

![A closed test with the GitHub Path filled in](static/description/en/08_test_inchis.png)

**Step 6 — Report an issue**

1. Open **Business process > Business process > Issues** and click **New**.
2. Fill in the name, the process, the step test, **Severity**, **Category** and the description.
3. Click **Send**.

A draft issue stays in your database. When you click **Send**, Odoo creates the GitHub issue with
the labels of the issue. **GitHub issue #N** appears under the title. **Open in GitHub** opens the
issue in GitHub. In the **Issues** list, the optional **GitHub #** column shows the number.

After **Send**, a change of the name, **Severity**, **Category**, process or step test updates
the GitHub issue: its title and its `bp:` labels. The description is not sent again.

**Caution:** at each synchronization, the title, the labels and the description from GitHub
replace the values in Odoo. A description that you change in Odoo after **Send** is lost. Write
additions as chatter messages.

![A sent issue: GitHub issue #1 and the Open in GitHub link](static/description/en/09_problema_trimisa.png)

**Caution:** if GitHub does not answer, Odoo still saves the issue and shows the **Pending sync**
ribbon. The cron job sends the issue later, one time only.

![An issue sent while GitHub was unavailable: the Pending sync ribbon](static/description/en/10_problema_de_sincronizat.png)

**Step 7 — Discuss the issue**

1. In the chatter, click **Send message**.
2. Write the message and attach files if necessary.

The message becomes a comment on the GitHub issue, with your name in the text. Odoo saves the
attachments in the repository and adds a link to each file. Notes written with **Log note** stay
in your database. Messages written while the issue is a draft also stay in Odoo: only messages
written after **Send** go to GitHub.

The answers from Terrabit appear in the chatter at the next synchronization, with the name of the
consultant. When Terrabit sets the issue to **Solved**, the state changes in your database too.

![The chatter of the issue: the message of the customer and the answer from Terrabit](static/description/en/11_discutie.png)

**Step 8 — Close the issue**

1. Test the correction again. The issue is in the state **In Test Business**.
2. Fill in **Closed Date** and click **Done**.

Odoo closes the GitHub issue and sets the label `bp:state:closed`. Labels that Terrabit added in
GitHub, without the `bp:` prefix, stay on the issue.

If the issue is not solved, click **Reopen** in the same state. Odoo reopens the GitHub issue
with the label `bp:state:reopened`.

![A closed issue with the Closed Date filled in](static/description/en/12_problema_inchisa.png)

**Step 9 — Read the customer's test (Terrabit database)**

Open the project and click **Sync now**. The customer's user acceptance test appears in
**Process Tests**, with the results of the steps. The test is read-only and has no buttons in the
header.

![The customer's test in the Terrabit database: the blue read-only message](static/description/en/13_test_de_la_client.png)

**Step 10 — Work on the customer's issue (Terrabit database)**

The issues sent by the customer appear in **Issues** at the synchronization. Odoo links each issue
to its process with the `bp:process:` label.

Work on the issue as usual: **In progress**, **Solved**, **In test**. Each change of state updates
the labels of the GitHub issue. The customer sees the new state at the next synchronization.

![The customer's issue in the Terrabit database: the In progress button](static/description/en/14_problema_de_la_client.png)

## Synchronization errors

If a synchronization fails, **GitHub Status** changes to **Error** and a red message shows the
cause. **Last Sync** keeps the time of the last successful synchronization. The cron job tries
again every 15 minutes. An error in one project does not stop the other projects.

If the token expired or was revoked (**GitHub 401: Bad credentials**), create a new token, paste
it in **GitHub Token** and click **Connect**.

## Pending GitHub writes

If a write to GitHub fails, the project shows the **Pending sync** smart button with the number of
pending writes. The button opens the **GitHub Outbox** list, with the operation, the attempts and
the last error. Only the **Business Admin** group sees the button and the list.

1. Click **Retry** to send the write again.

After 10 failed attempts, the write changes to **Failed**. Odoo does not try it again
automatically.

![The pending GitHub writes: the operation, the last error and the Retry button](static/description/en/15_coada_trimitere.png)

## Access rights

- The customer cannot change the processes and the steps that come from GitHub.
- In the customer database, the customer can create, comment on, close and reopen issues. Only
  Terrabit changes the other states.
- Only a user in the **Business Admin** group can see the token and change the connection.
