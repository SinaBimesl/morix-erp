from app.modules.users.permissions import define

TASKS_READ = define("tasks.read", "View tasks created by or assigned to yourself")
TASKS_MANAGE = define("tasks.manage", "Create personal tasks and update your own tasks")
TASKS_OVERSEE = define("tasks.oversee", "View, assign and manage all workshop tasks")
