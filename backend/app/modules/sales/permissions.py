from app.modules.users.permissions import define

SALES_READ = define("sales.read", "View customer sales orders")
SALES_MANAGE = define("sales.manage", "Record and fulfill customer sales orders")
