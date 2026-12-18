from app.modules.users.permissions import define

COSTS_READ = define("workshop.costs_read", "View internal repair and production costs")
COSTS_MANAGE = define("workshop.costs_manage", "Append internal costs and reasoned adjustments")
