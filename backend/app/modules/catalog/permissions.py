from app.modules.users.permissions import define

CATALOG_READ = define("catalog.read", "View catalog reference lists")
CATALOG_MANAGE = define("catalog.manage", "Create, update and delete catalog reference lists")
