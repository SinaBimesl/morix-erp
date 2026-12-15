"""Catalog content confirmed by the business documents.

Every row comes from docs/BUSINESS_REQUIREMENTS.md (the PDF transcription and
owner clarifications C1–C7). English names are glossary terms
(docs/DOMAIN_MODEL.md); `name_fa` is the PDF label. Nothing here is invented:
unresolved text ("موشتابا دسین", §7) is deliberately left out.
"""

import uuid
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core import audit
from app.core.locks import transaction_lock
from app.modules.catalog.models import (
    ContactChannel,
    EquipmentType,
    MaintenanceTask,
    ProductCategory,
    ReferenceMixin,
    RepairItemType,
    RepairService,
    RepairServiceItemType,
    Supply,
    WarrantyCategory,
)


@dataclass(frozen=True)
class Seed:
    """One row to seed, with its children. `extra` sets list-specific columns."""

    code: str
    name: str
    name_fa: str | None = None
    children: tuple["Seed", ...] = ()
    extra: Mapping[str, Any] = field(default_factory=dict)


def seed_tree(
    session: Session,
    model: type[ReferenceMixin],
    entity: str,
    seeds: Sequence[Seed],
    common: Mapping[str, Any] | None = None,
) -> list[str]:
    """Create the rows whose code does not exist yet; return the codes created.

    Existing rows are never changed, so a re-run cannot undo edits made through
    the API. Siblings are ordered as listed. `common` sets columns on every row.
    """
    transaction_lock(session, f"tree:{model.__tablename__}")
    existing = {code: row_id for code, row_id in session.execute(select(model.code, model.id))}
    created: list[str] = []

    def add(seeds: Sequence[Seed], parent_id: uuid.UUID | None) -> None:
        for position, seed in enumerate(seeds):
            if seed.code not in existing:
                row = model(
                    code=seed.code,
                    name=seed.name,
                    name_fa=seed.name_fa,
                    parent_id=parent_id,
                    sort_order=position,
                    **(common or {}),
                    **seed.extra,
                )
                session.add(row)
                session.flush()
                existing[seed.code] = row.id
                created.append(seed.code)
                audit.record(
                    session,
                    f"{entity}.created",
                    entity_type=entity,
                    entity_id=row.id,
                    details={"code": seed.code, "via": "seed"},
                )
            add(seed.children, existing[seed.code])

    add(seeds, None)
    return created


# §1.4 Production, with C1 (Bass Guitar), C2 (one category), C3 (Bartolini is a
# preamp type) and C4 (RG10 is an amplifier model).
PRODUCT_CATEGORIES = (
    Seed("guitar-parts-accessories", "Guitar Parts and Accessories", "قطعات گیتار / لوازم جانبی"),
    Seed(
        "guitar",
        "Guitar",
        "گیتار",
        children=(
            Seed(
                "electric-guitar",
                "Electric",
                "الکتریک",
                children=tuple(
                    Seed(f"electric-guitar-{n}-string", f"{n} string") for n in (6, 7, 8)
                ),
            ),
            Seed(
                "bass-guitar",
                "Bass Guitar",
                "بیس",
                children=tuple(Seed(f"bass-guitar-{n}-string", f"{n} string") for n in (4, 5, 6)),
            ),
        ),
    ),
    Seed("amplifier", "Amplifier", "آمپلی فایر", children=(Seed("amplifier-rg10", "RG10"),)),
    Seed(
        "guitar-preamp",
        "Guitar preamp",
        "پری آمپ گیتار",
        children=(
            Seed(
                "bass-guitar-preamp",
                "Bass Guitar",
                "گیتار بیس",
                children=(
                    Seed(
                        "bass-guitar-preamp-passive",
                        "Passive",
                        children=(Seed("bass-guitar-preamp-bartolini", "Bartolini", "بارتولینی"),),
                    ),
                ),
            ),
            Seed(
                "electric-guitar-preamp",
                "Electric Guitar",
                "گیتار الکتریک",
                children=(Seed("electric-guitar-preamp-active", "Active"),),
            ),
        ),
    ),
)

# §1.1 Repair and Service, with C1 (Bass Guitar) and C6 (classical and acoustic
# are repaired, not manufactured).
GUITAR_TYPES = (
    Seed("electric-guitar", "Electric", "الکتریک"),
    Seed("bass-guitar", "Bass Guitar", "باس"),
    Seed("classical-guitar", "Classical", "کلاسیک"),
    Seed("acoustic-guitar", "Acoustic", "آکوستیک"),
)
REPAIR_ITEM_TYPES = (
    Seed("guitar", "Guitar", "گیتار", children=GUITAR_TYPES),
    Seed("amplifier", "Amplifier", "آمپلی فایر"),
    Seed(
        "accessory-equipment",
        "Accessory equipment",
        "تجهیزات جانبی",
        children=(Seed("effects-units", "Effects and units", "افکت و یونیت"),),
    ),
)
# Each service applies to all four guitar types (§1.1).
REPAIR_SERVICES = (
    Seed("instrument-upgrade", "Instrument upgrade", "ارتقا ساز"),
    Seed("general-setup", "General setup", "رگلاژ عمومی"),
    Seed("fret-levelling", "Fret levelling", "فرت لول"),
    Seed("electronics-repair-upgrade", "Electronics repair and upgrade", "تعمیر و ارتقا الکترونیک"),
    Seed("refret", "Refret", "ری فرت"),
    Seed("paint-finish-repair", "Paint/finish repair", "ترمیم رنگ"),
)

# §1.2 Paint Department: equipment and its maintenance tasks.
EQUIPMENT_TYPES = (
    Seed("compressor", "Compressor", "کمپرسور"),
    Seed("spray-gun", "Spray gun", "پیستوله"),
    Seed("ventilation-system", "Ventilation system", "سیستم تهویه"),
)
MAINTENANCE_TASKS = {
    "compressor": (
        Seed("compressor-oil-check", "Oil check", "بررسی روغن"),
        Seed("compressor-belt-check", "Belt check", "بررسی تسمه"),
        Seed("compressor-air-filter", "Air filter", "فیلتر هوا"),
        Seed("compressor-fittings-check", "Fittings check", "بررسی اتصالات"),
    ),
    "spray-gun": (
        Seed(
            "spray-gun-cleaning",
            "Cleaning and inspection",
            "تمیز کاری و بررسی",
            children=(
                Seed("spray-gun-cup-washing", "Cup/tank washing", "شستشوی مخزن"),
                Seed("spray-gun-needle-air-cap", "Needle and air cap", "سوزن و کلاهک هوا"),
            ),
        ),
    ),
    "ventilation-system": (
        Seed("ventilation-cleaning", "Cleaning and inspection", "تمیزکاری و بررسی"),
    ),
}


def _supplies(spray_gun_type_id: object) -> tuple[Seed, ...]:
    """§1.2 Resource supply, with C5. The spray gun item is the spray gun
    equipment type (BR-PNT-3)."""
    return (
        Seed(
            "spraying-tools",
            "Spraying tools",
            "ابزار پاشش",
            children=(
                Seed(
                    "spray-gun",
                    "Spray gun",
                    "پیستوله",
                    extra={"equipment_type_id": spray_gun_type_id},
                ),
            ),
        ),
        Seed("wood-preparation", "Wood preparation", "آماده سازی چوب"),
        Seed(
            "paint-materials",
            "Paint materials",
            "تهیه اقلام رنگ",
            children=(
                Seed("paint", "Paint", "رنگ"),
                Seed("clear-coat", "Clear coat", "کیلر"),
                Seed("sealer", "Sealer", "سیلر"),
                Seed("hardener", "Hardener", "هاردنر"),
            ),
        ),
        Seed(
            "finishing-tools",
            "Finishing tools",
            "ابزار پرداخت",
            children=(
                Seed("sandpaper", "Sandpaper", "سنباده"),
                Seed("polish-pads", "Polish and polishing pads", "پولیش و پد پولیش"),
            ),
        ),
        Seed("solvents", "Solvents", "حلال ها", children=(Seed("thinner", "Thinner", "تینر"),)),
        Seed(
            "safety",
            "Safety and work environment",
            "ایمنی و محیط کار",
            children=(
                Seed("gloves", "Gloves", "دستکش"),
                Seed("mask", "Mask", "ماسک"),
                Seed("safety-goggles", "Safety goggles", "عینک مخصوص"),
            ),
        ),
    )


# §1.3 Customer Communication (not customer access to the system, C7).
CONTACT_CHANNELS = (
    Seed("third-party", "Third party", "شخص ثالث"),
    Seed("in-person", "In person", "حضوری"),
    Seed(
        "phone",
        "Phone",
        "تلفنی",
        children=(Seed("phone-call", "Call", "زنگ"), Seed("sms", "SMS", "پیامک")),
    ),
    Seed(
        "online",
        "Online",
        "آنلاین",
        children=(
            Seed("website", "Website", "سایت"),
            Seed("telegram", "Telegram", "تلگرام"),
            Seed("instagram", "Instagram", "اینستاگرام"),
            Seed("rubika", "Rubika", "روبیکا"),
            Seed("bale", "Bale", "بله"),
        ),
    ),
)


# §1.5 Warranty. Category identity is independent of Production (Q16).
WARRANTY_CATEGORIES = (
    Seed("guitar-parts-accessories", "Guitar Parts and Accessories", "قطعات گیتار / لوازم جانبی"),
    Seed("guitar", "Guitar", "گیتار"),
    Seed("amplifier", "Amplifier", "آمپلی فایر"),
    Seed("guitar-preamp", "Guitar preamp", "پری آمپ گیتار"),
)


def _ids(session: Session, model: type[EquipmentType] | type[RepairItemType]) -> dict[str, object]:
    return {code: row_id for code, row_id in session.execute(select(model.code, model.id))}


def seed_catalog(session: Session) -> dict[str, list[str]]:
    """Create every missing catalog row; return the codes created per list.

    Existing rows, and the applicability of existing services, are never
    changed.
    """
    created = {
        "product_categories": seed_tree(
            session, ProductCategory, "product_category", PRODUCT_CATEGORIES
        ),
        "repair_item_types": seed_tree(
            session, RepairItemType, "repair_item_type", REPAIR_ITEM_TYPES
        ),
        "repair_services": seed_tree(session, RepairService, "repair_service", REPAIR_SERVICES),
        "equipment_types": seed_tree(session, EquipmentType, "equipment_type", EQUIPMENT_TYPES),
    }

    item_types = _ids(session, RepairItemType)
    guitar_type_ids = [item_types[s.code] for s in GUITAR_TYPES if s.code in item_types]
    for service in session.scalars(
        select(RepairService).where(RepairService.code.in_(created["repair_services"]))
    ):
        service.item_type_rows = [
            RepairServiceItemType(item_type_id=item_type_id) for item_type_id in guitar_type_ids
        ]
        audit.record(
            session,
            "repair_service.item_types_set",
            entity_type="repair_service",
            entity_id=service.id,
            details={"item_type_ids": [str(i) for i in sorted(guitar_type_ids)], "via": "seed"},
        )

    equipment = _ids(session, EquipmentType)
    created["maintenance_tasks"] = []
    for equipment_code, tasks in MAINTENANCE_TASKS.items():
        if equipment_code in equipment:
            created["maintenance_tasks"] += seed_tree(
                session,
                MaintenanceTask,
                "maintenance_task",
                tasks,
                common={"equipment_type_id": equipment[equipment_code]},
            )
    created["supplies"] = seed_tree(
        session, Supply, "supply", _supplies(equipment.get("spray-gun"))
    )
    created["contact_channels"] = seed_tree(
        session, ContactChannel, "contact_channel", CONTACT_CHANNELS
    )
    created["warranty_categories"] = seed_tree(
        session, WarrantyCategory, "warranty_category", WARRANTY_CATEGORIES
    )
    session.flush()
    return created
