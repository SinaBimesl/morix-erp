from app.modules.users.permissions import define

MAINTENANCE_READ = define("maintenance.read", "View equipment and its maintenance history")
MAINTENANCE_MANAGE = define("maintenance.manage", "Manage equipment and record maintenance")
