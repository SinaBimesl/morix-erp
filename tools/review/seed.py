"""Synthetic Persian fixtures for the guarded local review environment only.

Only reference/bootstrap CLIs access persistence directly. All workshop writes,
role assignment and state transitions use the running HTTP API through Vite.
"""

import json
import os
import secrets
import sys
import urllib.error
import urllib.request
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
STATE = ROOT / ".env.review"
URL = "http://127.0.0.1:5173/api/v1"


def guard():
    if (
        os.environ.get("POSTGRES_DB"),
        os.environ.get("POSTGRES_HOST"),
        os.environ.get("POSTGRES_PORT"),
        os.environ.get("MORIX_REVIEW_STATE"),
    ) != ("morix_review_v1", "127.0.0.1", "55441", str(STATE)):
        raise SystemExit("Review fixtures require the launcher's isolated database configuration.")
    config = json.loads((STATE / "config.json").read_text())
    if config.get("marker") != "morix-local-v1-review-1" or config.get("root") != str(ROOT):
        raise SystemExit("Invalid review ownership marker.")


def save(name, value):
    path = STATE / name
    with path.open("w") as stream:
        path.chmod(0o600)
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


def api(method, path, body=None, token=None, expected=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    request = urllib.request.Request(
        URL + path,
        method=method,
        headers=headers,
        data=json.dumps(body).encode() if body is not None else None,
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            status, raw = response.status, response.read()
    except urllib.error.HTTPError as error:
        # Never echo request bodies: login/password operations contain secrets.
        raise RuntimeError(f"Review API {method} {path}: HTTP {error.code}") from None
    if expected is not None and status != expected:
        raise RuntimeError(f"Review API {method} {path}: expected {expected}, got {status}")
    return json.loads(raw) if raw else None


def login(account):
    return api(
        "POST",
        "/auth/login",
        {"username": account["username"], "password": account["password"]},
    )


def bootstrap():
    from app.core.db import get_engine, get_sessionmaker
    from app.main import app  # noqa: F401 — registers all permissions
    from app.modules.catalog.seed import seed_catalog
    from app.modules.users.cli import create_superuser
    from app.modules.users.models import User
    from app.modules.users.org_seed import seed_org
    from app.modules.users.role_seed import seed_roles
    from sqlalchemy import func, select

    with get_engine().connect() as connection:
        if int(connection.exec_driver_sql("SHOW server_version_num").scalar_one()) // 10000 != 17:
            raise RuntimeError("Review requires PostgreSQL 17.")
    with get_sessionmaker()() as session, session.begin():
        if session.scalar(select(func.count()).select_from(User)):
            raise RuntimeError("Refusing to bootstrap a database containing existing staff.")
        seed_catalog(session)
        seed_org(session)
        seed_roles(session)
    accounts = {
        "admin": {
            "username": "review.admin",
            "password": secrets.token_urlsafe(24),
            "full_name": "مدیر سامانه نمایشی",
            "role": "superuser",
        }
    }
    save("accounts.json", accounts)
    create_superuser(
        accounts["admin"]["username"],
        accounts["admin"]["full_name"],
        accounts["admin"]["password"],
    )
    print("Review reference data and private bootstrap account created.")


def seed():
    if (STATE / "seed-complete.json").exists():
        raise RuntimeError("Fixtures already exist; startup never replaces review edits.")
    accounts = json.loads((STATE / "accounts.json").read_text())
    auth = login(accounts["admin"])
    admin = auth["access_token"]
    if auth["user"]["must_change_password"]:
        password = secrets.token_urlsafe(24)
        api(
            "POST",
            "/auth/change-password",
            {
                "current_password": accounts["admin"]["password"],
                "new_password": password,
            },
            admin,
        )
        accounts["admin"]["password"] = password
        save("accounts.json", accounts)
    tokens = {"admin": admin}

    def get(path, actor="admin"):
        return api("GET", path, token=tokens[actor])

    def post(path, body=None, actor="admin"):
        return api("POST", path, body, tokens[actor])

    def patch(path, body, actor="admin"):
        return api("PATCH", path, body, tokens[actor])

    role_names = {
        "workshop-manager": "مدیر کارگاه",
        "technician": "تکنسین",
        "sales": "فروش",
        "accounting": "حسابداری",
    }
    roles = {row["code"]: row for row in get("/roles")}
    for code, name in role_names.items():
        patch("/roles/" + roles[code]["id"], {"name": name})
    departments = {row["code"]: row for row in get("/departments")}
    department_names = {
        "repair-service": "تعمیر و خدمات",
        "paint": "رنگ",
        "production": "تولید",
        "management": "مدیریت",
        "accounting": "حسابداری",
        "sales": "فروش",
        "purchasing": "خرید",
        "cnc": "سی‌ان‌سی",
        "carpentry": "نجاری",
        "warranty": "ضمانت",
        "customer-communication": "ارتباط با مشتری",
        "paint-equipment-maintenance": "نگهداری تجهیزات رنگ",
        "paint-resource-supply": "تأمین مواد رنگ",
        "paint-management": "مدیریت رنگ",
    }
    for code, name in department_names.items():
        patch("/departments/" + departments[code]["id"], {"name": name})
    staff = [
        ("manager", "workshop-manager", "management", "مریم فرهمند — نمایشی"),
        ("technician", "technician", "repair-service", "آرمان نادری — نمایشی"),
        ("sales", "sales", "sales", "سارا راد — نمایشی"),
        ("accounting", "accounting", "accounting", "رضا مهر — نمایشی"),
    ]
    for key, role, department, name in staff:
        temporary = secrets.token_urlsafe(24)
        account = {
            "username": "review." + key,
            "password": temporary,
            "full_name": name,
            "role": role,
        }
        user = post(
            "/users",
            {
                "username": account["username"],
                "password": temporary,
                "full_name": name,
                "department_id": departments[department]["id"],
                "role_ids": [roles[role]["id"]],
            },
        )
        account["user_id"] = user["id"]
        accounts[key] = account
        save("accounts.json", accounts)
        token = login(account)["access_token"]
        # Exercise the genuine initial-password gate, then establish private review passwords.
        password = secrets.token_urlsafe(24)
        api(
            "POST",
            "/auth/change-password",
            {"current_password": temporary, "new_password": password},
            token,
        )
        account["password"] = password
        save("accounts.json", accounts)
        tokens[key] = token
    team = post(
        "/teams",
        {
            "department_id": departments["repair-service"]["id"],
            "name": "گروه سرویس ساز — نمایشی",
        },
    )
    for key in ("technician", "manager"):
        api(
            "PUT",
            f"/teams/{team['id']}/members/{accounts[key]['user_id']}",
            {"is_lead": key == "technician"},
            admin,
        )
    customers = []
    channels = get("/catalog/contact-channels")
    for index, name in enumerate(
        (
            "علی نیک‌پی",
            "نگار بهرامی",
            "آموزشگاه آوای مهر",
            "حامد شریفی",
            "گروه موسیقی سپهر",
            "نسترن کاویانی",
            "فروشگاه کوک",
            "کیان رستگار",
        )
    ):
        customers.append(
            post(
                "/customers",
                {
                    "display_name": name + " — نمایشی",
                    "contact_channel_id": channels[index % len(channels)]["id"],
                },
                "sales",
            )
        )
    archived_customer = post("/customers", {"display_name": "مشتری بایگانی — نمایشی"}, "sales")
    patch("/customers/" + archived_customer["id"], {"is_active": False}, "sales")
    products = {row["code"]: row for row in get("/catalog/product-categories")}
    repair_types = get("/catalog/repair-item-types")
    guitar_type = next(row for row in repair_types if row["code"] == "electric-guitar")
    services = get("/catalog/repair-services")
    service = next((row for row in services if guitar_type["id"] in row["item_type_ids"]), None)
    repair_states = [
        "received",
        "diagnosed",
        "approved",
        "in_progress",
        "quality_control",
        "ready_for_handover",
        "handed_over",
        "cancelled",
    ]
    progression = repair_states[:7]
    for index, state in enumerate(repair_states):
        repair = post(
            "/repair-orders",
            {
                "customer_id": customers[index % len(customers)]["id"],
                "item_type_id": guitar_type["id"],
                "item_description": f"گیتار الکتریک شماره {index + 1} — نمایشی",
                "reported_issue": [
                    "نویز جک خروجی و نیاز به بررسی اتصال",
                    "تنظیم اکشن و تعویض سیم",
                    "بررسی کوک و پرداخت فرت",
                ][index % 3],
                "service_ids": [service["id"]] if service else [],
            },
            "technician",
        )
        stages = (
            ["cancelled"] if state == "cancelled" else progression[1 : progression.index(state) + 1]
        )
        if state == "in_progress":
            stages += ["quality_control", "in_progress"]
        for stage in stages:
            patch(
                "/repair-orders/" + repair["id"],
                {
                    "status": stage,
                    "transition_note": "تشخیص و کنترل فنی نمایشی؛ بازکاری اتصال خروجی",
                },
                "technician",
            )
    tasks = get("/catalog/maintenance-tasks")
    for index, (name, offset) in enumerate(
        (("کمپرسور خط رنگ", -3), ("کمپرسور کارگاه", 10), ("کمپرسور ذخیره", 30))
    ):
        task = tasks[index % len(tasks)]
        equipment = post(
            "/equipment",
            {
                "code": f"review-equipment-{index + 1}",
                "name": name + " — نمایشی",
                "equipment_type_id": task["equipment_type_id"],
            },
            "technician",
        )
        due = (datetime.now(UTC) + timedelta(days=offset)).isoformat()
        post(
            f"/equipment/{equipment['id']}/maintenance-schedules",
            {"task_id": task["id"], "interval_days": 30, "next_due_at": due},
            "technician",
        )
        if index == 1:
            post(
                f"/equipment/{equipment['id']}/maintenance",
                {
                    "task_id": task["id"],
                    "performed_at": (datetime.now(UTC) - timedelta(days=20)).isoformat(),
                    "notes": "بازدید و سرویس دوره‌ای انجام شد — نمایشی",
                },
                "technician",
            )
        if index == 2:
            patch("/equipment/" + equipment["id"], {"is_active": False}, "technician")
    supplies = get("/catalog/supplies")
    leaves = [
        row for row in supplies if not any(child["parent_id"] == row["id"] for child in supplies)
    ]
    references = [("supply_id", row["id"], "لیتر") for row in leaves[:3]]
    references += [("product_id", products["electric-guitar"]["id"], "عدد")]
    for index, (field, reference, unit) in enumerate(references):
        stock = post("/inventory/items", {field: reference, "unit": unit}, "manager")
        if index < 3:
            for delta, reason in (
                ("25.125", "موجودی افتتاحیه نمایشی"),
                ("-3.125", "مصرف ثبت‌شده مستقل نمایشی"),
            ):
                post(
                    f"/inventory/items/{stock['id']}/movements",
                    {"request_id": str(uuid.uuid4()), "delta": delta, "reason": reason},
                    "manager",
                )
    for index, state in enumerate(
        ("requested", "ordered", "received", "cancelled", "order_cancelled")
    ):
        purchase = post(
            "/purchase-requests",
            {
                "notes": f"تأمین مواد رنگ — نمایشی {index + 1}",
                "lines": [
                    {
                        "supply_id": leaves[index % len(leaves)]["id"],
                        "quantity": "12.500",
                        "unit": "لیتر",
                    }
                ],
            },
            "manager",
        )
        if state == "cancelled":
            post(f"/purchase-requests/{purchase['id']}/cancel", actor="manager")
        elif state != "requested":
            order = post(
                f"/purchase-requests/{purchase['id']}/order",
                {
                    "supplier_name": f"تأمین‌کننده رنگ نمایشی {index + 1}",
                    "supplier_reference": f"DEMO-PO-{index + 1}",
                },
                "manager",
            )
            if state in ("received", "order_cancelled"):
                patch(
                    "/purchase-orders/" + order["id"],
                    {"status": "received" if state == "received" else "cancelled"},
                    "manager",
                )
    families = [
        "electric-guitar",
        "bass-guitar",
        "amplifier-rg10",
        "guitar-preamp",
        "guitar-parts-accessories",
    ]
    for index, family in enumerate(families):
        product = products.get(family)
        if product is None:
            raise RuntimeError(f"Expected confirmed product category {family}")
        order = post(
            "/production-orders",
            {
                "product_id": product["id"],
                "quantity": 4,
                "notes": "برنامه ساخت کارگاه — نمایشی",
            },
            "technician",
        )
        if index in (1, 2):
            patch(
                "/production-orders/" + order["id"],
                {"status": "in_progress", "completed_quantity": 2},
                "technician",
            )
        if index == 2:
            patch(
                "/production-orders/" + order["id"],
                {"status": "completed", "completed_quantity": 4},
                "technician",
            )
        if index == 3:
            patch(
                "/production-orders/" + order["id"],
                {"status": "cancelled", "completed_quantity": 0},
                "technician",
            )
    for index, state in enumerate(("open", "fulfilled", "cancelled")):
        sale = post(
            "/sales-orders",
            {
                "customer_id": customers[index]["id"],
                "notes": f"سفارش ساز — نمایشی {index + 1}",
                "lines": [{"product_id": products["electric-guitar"]["id"], "quantity": 1}],
            },
            "sales",
        )
        if state != "open":
            patch("/sales-orders/" + sale["id"], {"status": state}, "sales")
    category = get("/catalog/warranty-categories")[0]
    inquiry = post(
        "/warranty-inquiries",
        {
            "customer_id": customers[0]["id"],
            "category_id": category["id"],
            "summary": "پرسش درباره بررسی فنی — نمایشی",
            "details": "نمونه آموزشی؛ هیچ تعهد واقعی ایجاد نمی‌کند.",
        },
        "sales",
    )
    old = post(
        "/warranty-inquiries",
        {
            "customer_id": customers[1]["id"],
            "category_id": category["id"],
            "summary": "پرسش بایگانی — نمایشی",
        },
        "sales",
    )
    patch("/warranty-inquiries/" + old["id"], {"is_archived": True}, "sales")
    coverages = []
    for archived in (False, True):
        coverage = post(
            "/warranty-coverages",
            {
                "customer_id": customers[0]["id"],
                "category_id": category["id"],
                "item_reference": "DEMO-WARRANTY-" + str(archived),
                "coverage": (
                    "صرفاً نمونه نمایشی برای بررسی دستی؛ شرایط و بازه‌ها سیاست واقعی کارگاه نیستند."
                ),
                "valid_from": (datetime.now(UTC) - timedelta(days=10)).isoformat(),
                "valid_until": (datetime.now(UTC) + timedelta(days=20)).isoformat(),
            },
            "manager",
        )
        coverages.append(coverage)
        if archived:
            patch(
                "/warranty-coverages/" + coverage["id"],
                {"is_archived": True},
                "manager",
            )
    for state in ("submitted", "in_review", "approved", "rejected"):
        claim = post(
            "/warranty-claims",
            {
                "customer_id": customers[0]["id"],
                "category_id": category["id"],
                "inquiry_id": inquiry["id"],
                "coverage_id": coverages[0]["id"],
                "summary": f"بررسی اتصال ساز — نمایشی {state}",
            },
            "sales",
        )
        if state != "submitted":
            patch("/warranty-claims/" + claim["id"], {"status": "in_review"}, "manager")
        if state in ("approved", "rejected"):
            patch(
                "/warranty-claims/" + claim["id"],
                {
                    "status": state,
                    "decision_reason": "نتیجه بررسی دستی نمایشی؛ فاقد اثر واقعی",
                },
                "manager",
            )
    for index, (kind, currency, target) in enumerate(
        (
            ("invoice", "IRT", "draft"),
            ("invoice", "IRT", "partial"),
            ("invoice", "IRR", "paid"),
            ("invoice", "IRT", "reversed"),
            ("expense", "IRR", "open"),
            ("income", "USD", "paid"),
            ("expense", "IRT", "void"),
        )
    ):
        body = {
            "kind": kind,
            "currency": currency,
            "description": f"سند کارگاه — نمایشی {index + 1}",
            "reference": f"DEMO-FIN-{index + 1}",
        }
        if kind == "invoice":
            body.update(
                customer_id=customers[index % len(customers)]["id"],
                lines=[
                    {"description": "خدمت یا ساز نمایشی", "amount": "1250000.1250"},
                    {"description": "قطعات نمایشی", "amount": "250000.0000"},
                ],
            )
        else:
            body["amount"] = "85.1250" if currency == "USD" else "450000.0000"
        record = post("/finance/records", body, "accounting")
        if target != "draft":
            patch(
                f"/finance/records/{record['id']}/status",
                {"status": "void" if target == "void" else "open"},
                "accounting",
            )
        if target in ("partial", "paid", "reversed"):
            payment = post(
                f"/finance/records/{record['id']}/payments",
                {
                    "request_id": str(uuid.uuid4()),
                    "currency": currency,
                    "amount": "500000.0000" if target == "partial" else record["amount"],
                    "reference": "پرداخت نمایشی",
                },
                "accounting",
            )
            if target == "reversed":
                post(
                    f"/finance/records/{record['id']}/payments/{payment['id']}/reversals",
                    {
                        "request_id": str(uuid.uuid4()),
                        "reason": "اصلاح پرداخت ثبت‌شده — نمایشی",
                    },
                    "accounting",
                )
    counts = {}
    for path in (
        "/customers",
        "/repair-orders",
        "/equipment",
        "/inventory/items",
        "/purchase-requests",
        "/purchase-orders",
        "/production-orders",
        "/sales-orders",
        "/warranty-inquiries",
        "/warranty-coverages",
        "/warranty-claims",
        "/finance/records",
        "/audit-events",
    ):
        response = get(path)
        counts[path] = response["total"] if isinstance(response, dict) else len(response)
    for token in tokens.values():
        api("POST", "/auth/logout", token=token)
    save(
        "seed-complete.json",
        {
            "seed_version": 1,
            "created_at": datetime.now(UTC).isoformat(),
            "counts": counts,
            "synthetic_only": True,
        },
    )
    print("Persian review fixtures committed through the real API. Counts: " + json.dumps(counts))


if __name__ == "__main__":
    os.umask(0o077)
    guard()
    if sys.argv[1:] == ["bootstrap"]:
        bootstrap()
    elif sys.argv[1:] == ["seed"]:
        seed()
    else:
        raise SystemExit("Use the review launcher; direct fixture invocation is guarded.")
