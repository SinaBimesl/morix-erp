from app.modules.users.permissions import define

PURCHASING_READ = define("purchasing.read", "View supply requests and purchase orders")
PURCHASING_MANAGE = define("purchasing.manage", "Create and progress supply requests and orders")
