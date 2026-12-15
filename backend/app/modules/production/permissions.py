from app.modules.users.permissions import define

PRODUCTION_READ = define("production.read", "View production orders")
PRODUCTION_MANAGE = define("production.manage", "Plan manufacturing and record production progress")
