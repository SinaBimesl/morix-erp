from app.modules.users.permissions import define

CUSTOMERS_READ = define("customers.read", "View the internal customer directory")
CUSTOMERS_MANAGE = define("customers.manage", "Create and update internal customer records")
