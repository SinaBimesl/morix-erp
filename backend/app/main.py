from fastapi import FastAPI
from starlette.types import ASGIApp

from app.api import health
from app.core.request_log import RequestLogMiddleware, configure_logging
from app.modules.catalog.api import router as catalog_router
from app.modules.customers.api import router as customers_router
from app.modules.finance.api import router as finance_router
from app.modules.inventory.api import router as inventory_router
from app.modules.maintenance.api import router as maintenance_router
from app.modules.production.api import router as production_router
from app.modules.purchasing.api import router as purchasing_router
from app.modules.repairs.api import router as repairs_router
from app.modules.reporting.api import router as reporting_router
from app.modules.sales.api import router as sales_router
from app.modules.users.api import router as users_router
from app.modules.warranty.api import router as warranty_router
from app.modules.warranty.claims_api import router as warranty_claims_router
from app.modules.warranty.coverage_api import router as warranty_coverage_router


class _RequestLoggedFastAPI(FastAPI):
    def build_middleware_stack(self) -> ASGIApp:
        # Wrap the framework's entire stack, including its 500 response sender.
        # Keep FastAPI's error handlers, dependency cleanup and re-raising intact.
        return RequestLogMiddleware(super().build_middleware_stack())


def create_app() -> FastAPI:
    app = _RequestLoggedFastAPI(
        title="MorixERP",
        summary="Morix Guitar workshop management system API",
        description=(
            "Internal workshop API. Sign in with `POST /api/v1/auth/login` and send the returned "
            "opaque session token as `Authorization: Bearer <token>`. Health probes and login "
            "are public. The signed-in auth operations are available during a mandatory password "
            "change. Permission-protected operations require the listed grants and a completed "
            "password change. Superusers hold all grants.\n\n"
            "Application errors return a JSON object with a string `detail`. Request validation "
            "errors return an array of issues in `detail`. Unexpected server failures return "
            "HTTP 500 and may have a plain-text body. Every response includes `X-Request-ID`. "
            "The server echoes a caller-supplied ID that matches `[A-Za-z0-9._-]{1,128}` "
            "and generates an ID otherwise."
        ),
        version="0.6.0",
    )
    app.include_router(health.router)
    app.include_router(users_router, prefix="/api/v1")
    app.include_router(catalog_router, prefix="/api/v1")
    app.include_router(customers_router, prefix="/api/v1")
    app.include_router(finance_router, prefix="/api/v1")
    app.include_router(repairs_router, prefix="/api/v1")
    app.include_router(maintenance_router, prefix="/api/v1")
    app.include_router(inventory_router, prefix="/api/v1")
    app.include_router(purchasing_router, prefix="/api/v1")
    app.include_router(production_router, prefix="/api/v1")
    app.include_router(sales_router, prefix="/api/v1")
    app.include_router(warranty_router, prefix="/api/v1")
    app.include_router(warranty_claims_router, prefix="/api/v1")
    app.include_router(warranty_coverage_router, prefix="/api/v1")
    app.include_router(reporting_router, prefix="/api/v1")
    return app


configure_logging()
app = create_app()
