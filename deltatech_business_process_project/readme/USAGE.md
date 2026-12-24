Create an Odoo project from the business processes and the steps of an implementation project.

**Step 1 — Open the business project**

1. Open **Business process → Business process → Projects**.
2. Open the project.
3. Make sure that the processes have steps and responsible contacts.
4. Click **Generate Project Tasks**.

Only a user with the necessary access rights sees the button.

![Business project form with the Generate Project Tasks button in the header](static/description/en/01_proiect_generare.png)

**Step 2 — Select the processes**

1. Odoo shows all the processes that are not abandoned. Delete the lines that you do not need.
2. Click **Generate**.

![Generate Project Tasks window with the list of processes, the number of steps and the number of existing tasks](static/description/en/02_alegere_procese.png)

Odoo creates the project and opens its tasks. Each process is a task. The stages are To Do, In Progress
and Done.

![Kanban view of the generated project with one card for each open process, its assignee and its closed sub-tasks](static/description/en/03_sarcini_proiect.png)

Odoo hides the closed tasks with the **Open** filter in the search bar. To see them, remove the filter.

To open the tasks later, click the **Tasks** button on the business project. The number on the button includes
the sub-tasks.

**Step 3 — Work on the tasks**

1. Open the task of a process.
2. Open the **Sub-tasks** tab. Each step of the process is a sub-task.
3. When a step is complete, set its sub-task to **Done**.

![Task of a process with the link to the business process and the Sub-tasks tab with its steps](static/description/en/04_sarcina_proces.png)

**Step 4 — Follow the progress**

1. Open the business process. The **Tasks Closed** button shows the percentage of steps with a closed task.
2. Click the button to open the tasks of the process.

![Business process form with the Tasks Closed button that shows 67%](static/description/en/05_progres_proces.png)

The list of processes shows the same percentage in the **Task Progress** column.

![List of business processes with a progress bar for each process](static/description/en/06_progres_lista.png)

**Add the new processes and steps**

If you add processes or steps later, click **Generate Project Tasks** again. Odoo creates only the missing
tasks. Odoo does not change the existing tasks. An archived task also counts as an existing task.

If you delete a task, the next run creates the task again. To exclude a step, archive its task.
The progress of the process does not include the step. A canceled task counts as a closed task.
