from app.modules.users.permissions import define

WARRANTY_READ = define("warranty.read", "View internal warranty inquiries and claims")
WARRANTY_MANAGE = define("warranty.manage", "Manage inquiries and submit warranty claims")
WARRANTY_REVIEW = define("warranty.review", "Review and decide warranty claims")
WARRANTY_CONFIGURE = define("warranty.configure", "Configure manual warranty coverage and validity")
