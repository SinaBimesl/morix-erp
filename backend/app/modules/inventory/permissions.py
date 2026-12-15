from app.modules.users.permissions import define

INVENTORY_READ = define("inventory.read", "View stock balances and movement history")
INVENTORY_MANAGE = define("inventory.manage", "Register stock items and post quantity movements")
