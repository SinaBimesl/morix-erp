"""The catalog seed matches docs/BUSINESS_REQUIREMENTS.md.

The expected trees below are transcribed from the document (§1.1–§1.4 and
owner clarifications C1–C6), independently of app/modules/catalog/seed.py.
Each node is (English name, PDF label or None, children).
"""

from typing import Any

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.core.audit import AuditEvent
from app.modules.catalog import cli
from app.modules.catalog.models import EquipmentType, ProductCategory, RepairService, Supply
from tests.catalog.conftest import API
from tests.conftest import Account

type Tree = list[tuple[str, str | None, "Tree"]]


def leaf(name: str, fa: str | None = None) -> tuple[str, str | None, Tree]:
    return (name, fa, [])


PRODUCT_CATEGORIES: Tree = [  # §1.4, C1–C4
    leaf("Guitar Parts and Accessories", "قطعات گیتار / لوازم جانبی"),
    (
        "Guitar",
        "گیتار",
        [
            ("Electric", "الکتریک", [leaf("6 string"), leaf("7 string"), leaf("8 string")]),
            ("Bass Guitar", "بیس", [leaf("4 string"), leaf("5 string"), leaf("6 string")]),
        ],
    ),
    ("Amplifier", "آمپلی فایر", [leaf("RG10")]),
    (
        "Guitar preamp",
        "پری آمپ گیتار",
        [
            ("Bass Guitar", "گیتار بیس", [("Passive", None, [leaf("Bartolini", "بارتولینی")])]),
            ("Electric Guitar", "گیتار الکتریک", [leaf("Active")]),
        ],
    ),
]
REPAIR_ITEM_TYPES: Tree = [  # §1.1, C1, C6
    (
        "Guitar",
        "گیتار",
        [
            leaf("Electric", "الکتریک"),
            leaf("Bass Guitar", "باس"),
            leaf("Classical", "کلاسیک"),
            leaf("Acoustic", "آکوستیک"),
        ],
    ),
    leaf("Amplifier", "آمپلی فایر"),
    ("Accessory equipment", "تجهیزات جانبی", [leaf("Effects and units", "افکت و یونیت")]),
]
REPAIR_SERVICES: Tree = [  # §1.1
    leaf("Instrument upgrade", "ارتقا ساز"),
    leaf("General setup", "رگلاژ عمومی"),
    leaf("Fret levelling", "فرت لول"),
    leaf("Electronics repair and upgrade", "تعمیر و ارتقا الکترونیک"),
    leaf("Refret", "ری فرت"),
    leaf("Paint/finish repair", "ترمیم رنگ"),
]
EQUIPMENT_TYPES: Tree = [  # §1.2
    leaf("Compressor", "کمپرسور"),
    leaf("Spray gun", "پیستوله"),
    leaf("Ventilation system", "سیستم تهویه"),
]
SUPPLIES: Tree = [  # §1.2, C5; "موشتابا دسین" is unresolved (§7) and not seeded
    ("Spraying tools", "ابزار پاشش", [leaf("Spray gun", "پیستوله")]),
    leaf("Wood preparation", "آماده سازی چوب"),
    (
        "Paint materials",
        "تهیه اقلام رنگ",
        [
            leaf("Paint", "رنگ"),
            leaf("Clear coat", "کیلر"),
            leaf("Sealer", "سیلر"),
            leaf("Hardener", "هاردنر"),
        ],
    ),
    (
        "Finishing tools",
        "ابزار پرداخت",
        [leaf("Sandpaper", "سنباده"), leaf("Polish and polishing pads", "پولیش و پد پولیش")],
    ),
    ("Solvents", "حلال ها", [leaf("Thinner", "تینر")]),
    (
        "Safety and work environment",
        "ایمنی و محیط کار",
        [leaf("Gloves", "دستکش"), leaf("Mask", "ماسک"), leaf("Safety goggles", "عینک مخصوص")],
    ),
]
CONTACT_CHANNELS: Tree = [  # §1.3
    leaf("Third party", "شخص ثالث"),
    leaf("In person", "حضوری"),
    ("Phone", "تلفنی", [leaf("Call", "زنگ"), leaf("SMS", "پیامک")]),
    (
        "Online",
        "آنلاین",
        [
            leaf("Website", "سایت"),
            leaf("Telegram", "تلگرام"),
            leaf("Instagram", "اینستاگرام"),
            leaf("Rubika", "روبیکا"),
            leaf("Bale", "بله"),
        ],
    ),
]
# Per equipment type (§1.2).
MAINTENANCE_TASKS: dict[str, Tree] = {
    "Compressor": [
        leaf("Oil check", "بررسی روغن"),
        leaf("Belt check", "بررسی تسمه"),
        leaf("Air filter", "فیلتر هوا"),
        leaf("Fittings check", "بررسی اتصالات"),
    ],
    "Spray gun": [
        (
            "Cleaning and inspection",
            "تمیز کاری و بررسی",
            [
                leaf("Cup/tank washing", "شستشوی مخزن"),
                leaf("Needle and air cap", "سوزن و کلاهک هوا"),
            ],
        )
    ],
    "Ventilation system": [leaf("Cleaning and inspection", "تمیزکاری و بررسی")],
}


def _tree(rows: list[dict[str, Any]], parent_id: str | None = None) -> Tree:
    """Rebuild the tree from an API listing (already in sort order)."""
    return [
        (row["name"], row["name_fa"], _tree(rows, row["id"]))
        for row in rows
        if row["parent_id"] == parent_id
    ]


@pytest.fixture
def seeded(sm: sessionmaker[Session], capsys: pytest.CaptureFixture[str]) -> str:
    assert cli.main(["seed"]) == 0
    return capsys.readouterr().out


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        ("/product-categories", PRODUCT_CATEGORIES),
        ("/repair-item-types", REPAIR_ITEM_TYPES),
        ("/repair-services", REPAIR_SERVICES),
        ("/equipment-types", EQUIPMENT_TYPES),
        ("/supplies", SUPPLIES),
        ("/contact-channels", CONTACT_CHANNELS),
        (
            "/warranty-categories",
            [
                leaf("Guitar Parts and Accessories", "قطعات گیتار / لوازم جانبی"),
                leaf("Guitar", "گیتار"),
                leaf("Amplifier", "آمپلی فایر"),
                leaf("Guitar preamp", "پری آمپ گیتار"),
            ],
        ),
    ],
)
@pytest.mark.usefixtures("seeded")
def test_seeded_list_matches_the_business_requirements(
    path: str, expected: Tree, reader: Account
) -> None:
    assert _tree(reader.client.get(f"{API}{path}").json()) == expected


@pytest.mark.usefixtures("seeded")
def test_seeded_maintenance_tasks_match_per_equipment_type(reader: Account) -> None:
    types = {t["id"]: t["name"] for t in reader.client.get(f"{API}/equipment-types").json()}
    tasks = reader.client.get(f"{API}/maintenance-tasks").json()
    by_type = {
        name: _tree([t for t in tasks if t["equipment_type_id"] == type_id])
        for type_id, name in types.items()
    }
    assert by_type == MAINTENANCE_TASKS


@pytest.mark.usefixtures("seeded")
def test_every_service_applies_to_the_four_guitar_types(reader: Account) -> None:
    item_types = reader.client.get(f"{API}/repair-item-types").json()
    guitar = next(t for t in item_types if t["code"] == "guitar")
    guitar_types = {t["id"] for t in item_types if t["parent_id"] == guitar["id"]}
    assert len(guitar_types) == 4
    for service in reader.client.get(f"{API}/repair-services").json():
        assert set(service["item_type_ids"]) == guitar_types, service["name"]


@pytest.mark.usefixtures("seeded")
def test_spray_gun_supply_is_the_spray_gun_equipment_type(sm: sessionmaker[Session]) -> None:
    with sm() as session:
        supply = session.scalars(select(Supply).where(Supply.code == "spray-gun")).one()
        equipment = session.scalars(
            select(EquipmentType).where(EquipmentType.code == "spray-gun")
        ).one()
        assert supply.equipment_type_id == equipment.id
        assert (supply.name, equipment.name) == ("Spray gun", "Spray gun")
        # Only the spray gun is linked to equipment.
        linked = session.scalars(select(Supply.code).where(Supply.equipment_type_id.is_not(None)))
        assert linked.all() == ["spray-gun"]


def test_seed_is_idempotent_and_never_changes_existing_rows(
    seeded: str, manager: Account, sm: sessionmaker[Session], capsys: pytest.CaptureFixture[str]
) -> None:
    assert "product_categories: created 18" in seeded
    with sm() as session:
        rg10 = session.scalars(
            select(ProductCategory).where(ProductCategory.code == "amplifier-rg10")
        ).one()
        refret = session.scalars(select(RepairService).where(RepairService.code == "refret")).one()
    manager.client.patch(
        f"{API}/product-categories/{rg10.id}", json={"name": "RG10 Mk II", "is_active": False}
    )
    manager.client.put(f"{API}/repair-services/{refret.id}/item-types", json={"item_type_ids": []})

    assert cli.main(["seed"]) == 0
    out = capsys.readouterr().out
    assert all(line.endswith("created 0") for line in out.strip().splitlines()), out

    with sm() as session:
        rg10_after = session.get(ProductCategory, rg10.id)
        assert rg10_after.name == "RG10 Mk II"
        assert rg10_after.is_active is False
        assert session.get(RepairService, refret.id).item_type_ids == []


def test_seed_audits_service_applicability_once(seeded: str, sm: sessionmaker[Session]) -> None:
    with sm() as session:
        services = {
            str(s.id): {str(i) for i in s.item_type_ids}
            for s in session.scalars(select(RepairService))
        }
        events = session.scalars(
            select(AuditEvent).where(AuditEvent.action == "repair_service.item_types_set")
        ).all()
        assert len(events) == len(services) == 6
        for event in events:
            assert event.actor_id is None
            assert event.details["via"] == "seed"
            assert set(event.details["item_type_ids"]) == services[event.entity_id]
        ids = {e.id for e in session.scalars(select(AuditEvent))}
    assert cli.main(["seed"]) == 0
    with sm() as session:
        assert {e.id for e in session.scalars(select(AuditEvent))} == ids
