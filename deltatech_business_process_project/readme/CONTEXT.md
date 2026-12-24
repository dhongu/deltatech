- The bridge is a separate module because `deltatech_business_process` depends only on `base` and
  `mail`. Its existing users do not get the Project app installed.
- A process is a task and its steps are sub-tasks. One flat task per step would fill the kanban view
  with hundreds of cards on a large implementation.
- A second run does not update the existing tasks. The team owns a task after it is generated.
- The state of the process does not follow the tasks: the state has its own validations. The process
  shows only the progress.
- The generated project gets three simple stages. Without stages, Odoo hides all the tasks in a folded
  column of the kanban view.
- The project is visible to internal users only. The default visibility of Odoo would subscribe the
  customer to the internal work.
