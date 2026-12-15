from app.modules.users.permissions import define

REPAIRS_READ = define("repairs.read", "View repair orders")
REPAIRS_MANAGE = define("repairs.manage", "Open and update repair orders")
