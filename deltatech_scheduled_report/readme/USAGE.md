1. Open *Scheduled Reports* and create a report. Choose the list, or import a favorite search.
2. Under *Columns*, keep, add, remove or rename the columns and mark the ones with a total. They start with
   the visible columns of the list.
3. Under *Filter*, set the records. For a period that moves with the date of the sending, choose a date field
   and a period instead of fixed dates.
4. Choose the schedule. *Next Sending* shows when the report leaves.
5. Under *Recipients*, choose the users, the responsible field, the contacts or other addresses.
6. *Preview* shows the report with your own access rights; *Send Now* sends it to all the recipients.

The sending log shows, for each recipient, whose access rights were used, how many records were found and
whether the e-mail was handed to the mail queue. A user sees only the lines read with their own rights: the
number of records found for somebody else is visible to the managers.

Good to know:

- only the *Run As* user or an administrator can change a report, and only an administrator can choose another
  *Run As* user;
- a report has at most 10,000 records; the e-mail shows the first 500 and the attachments all of them;
- amounts in different currencies are not added together: the total shows one amount per currency;
- if the server was stopped at the time of a sending, the report is sent once, when it starts again.
