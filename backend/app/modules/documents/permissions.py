from app.modules.users.permissions import define

DOCUMENTS_READ = define("documents.read", "View reusable invoice layouts")
DOCUMENTS_MANAGE = define("documents.manage", "Create, version and archive invoice layouts")
