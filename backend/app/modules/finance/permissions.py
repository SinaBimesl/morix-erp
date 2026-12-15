from app.modules.users.permissions import define

FINANCE_READ = define("finance.read", "View financial records and payments")
FINANCE_MANAGE = define("finance.manage", "Manage financial records, payments, and reversals")
