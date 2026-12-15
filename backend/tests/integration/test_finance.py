import uuid
from decimal import Decimal

import pytest
from sqlalchemy import select
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session, sessionmaker

from app.modules.finance.models import FinancialRecord
from tests.conftest import Account
from tests.database import run_alembic
from tests.integration.conftest import API, post
from tests.test_security_concurrency import overlapping

RECORDS = f"{API}/finance/records"


def test_invoice_lifecycle_and_payment_reversal(admin: Account) -> None:
    client = admin.client
    customer = post(client, f"{API}/customers", display_name="Workshop customer")
    invoice = post(
        client,
        RECORDS,
        kind="invoice",
        customer_id=customer["id"],
        currency="IRR",
        description="Workshop invoice",
        lines=[
            {"description": "Parts", "amount": "10.0001"},
            {"description": "Repair", "amount": "50"},
        ],
    )
    path = f"{RECORDS}/{invoice['id']}"
    assert invoice["status"] == "draft"
    assert Decimal(invoice["amount"]) == Decimal("60.0001")
    assert client.patch(path, json={"amount": "50"}).status_code == 422
    response = client.patch(path, json={"lines": [{"description": "Setup", "amount": "50"}]})
    assert response.status_code == 200, response.text
    assert len(response.json()["lines"]) == 1
    assert Decimal(response.json()["amount"]) == 50

    body = {"request_id": str(uuid.uuid4()), "amount": "20.10", "currency": "IRR"}
    assert client.post(f"{path}/payments", json=body).status_code == 409
    assert client.patch(f"{path}/status", json={"status": "open"}).status_code == 200
    assert client.patch(path, json={"description": "Change"}).status_code == 409
    assert client.post(f"{path}/payments", json={**body, "currency": "USD"}).status_code == 422
    assert client.post(f"{path}/payments", json={**body, "amount": "50.0001"}).status_code == 409
    payment = post(client, f"{path}/payments", **body)
    assert post(client, f"{path}/payments", **body) == payment
    assert client.post(f"{path}/payments", json={**body, "amount": "20.11"}).status_code == 409
    assert Decimal(client.get(path).json()["balance"]) == Decimal("29.90")
    assert client.patch(f"{path}/status", json={"status": "void"}).status_code == 409

    reverse_path = f"{path}/payments/{payment['id']}/reversals"
    correction = {"request_id": str(uuid.uuid4()), "reason": "Payment misapplied"}
    reversal = post(client, reverse_path, **correction)
    assert reversal["reverses_id"] == payment["id"]
    assert post(client, reverse_path, **correction) == reversal
    assert (
        client.post(reverse_path, json={**correction, "request_id": str(uuid.uuid4())}).status_code
        == 409
    )
    void = client.patch(f"{path}/status", json={"status": "void"})
    assert void.status_code == 200, void.text
    assert Decimal(void.json()["balance"]) == 0
    assert client.get(f"{path}/payments").json()["total"] == 2
    assert client.get(RECORDS, params={"kind": "invoice", "status": "void"}).json()["total"] == 1


@pytest.mark.parametrize("kind", ["expense", "income"])
def test_competing_payments_cannot_overpay(
    admin: Account, sm: sessionmaker[Session], monkeypatch: pytest.MonkeyPatch, kind: str
) -> None:
    client = admin.client
    record = post(client, RECORDS, kind=kind, currency="IRR", description="Manual", amount="100")
    path = f"{RECORDS}/{record['id']}"
    assert client.patch(f"{path}/status", json={"status": "open"}).status_code == 200
    bodies = [
        {"request_id": str(uuid.uuid4()), "currency": "IRR", "amount": "60"} for _ in range(2)
    ]
    assert overlapping(
        sm,
        monkeypatch,
        lambda: client.post(f"{path}/payments", json=bodies[0]).status_code,
        lambda: client.post(f"{path}/payments", json=bodies[1]).status_code,
        "payment.recorded",
    ) == (201, 409)
    assert Decimal(client.get(path).json()["paid_amount"]) == 60
    assert client.get(f"{path}/payments").json()["total"] == 1


def test_populated_finance_downgrade_is_guarded(admin: Account, sm: sessionmaker[Session]) -> None:
    record = post(
        admin.client, RECORDS, kind="expense", currency="IRR", description="Manual", amount="1"
    )
    with pytest.raises(DBAPIError, match="Cannot downgrade 0017 with financial_records data"):
        run_alembic(sm.kw["bind"], "downgrade", "0016")
    with sm() as session:
        assert str(session.scalar(select(FinancialRecord.id))) == record["id"]


def test_explicit_currencies_conversion_and_mixed_payment_rejection(admin: Account) -> None:
    client = admin.client
    for currency in ("IRR", "IRT", "USD"):
        row = post(
            client,
            RECORDS,
            kind="income",
            currency=currency,
            description="Receipt",
            amount="1.0001",
        )
        path = f"{RECORDS}/{row['id']}"
        assert client.patch(f"{path}/status", json={"status": "open"}).status_code == 200
        other = "USD" if currency != "USD" else "IRR"
        assert (
            client.post(
                f"{path}/payments",
                json={
                    "request_id": str(uuid.uuid4()),
                    "amount": "1",
                    "currency": other,
                },
            ).status_code
            == 422
        )
    assert (
        client.post(
            RECORDS,
            json={
                "kind": "income",
                "currency": "EUR",
                "description": "Receipt",
                "amount": "1",
            },
        ).status_code
        == 422
    )
    conversion = f"{RECORDS}/conversion"
    params = {"amount": "0.0001", "source_currency": "IRR", "target_currency": "IRT"}
    response = client.get(conversion, params=params)
    assert response.status_code == 200, response.text
    assert Decimal(response.json()["converted_amount"]) == Decimal("0.00001")
    response = client.get(
        conversion, params={**params, "source_currency": "IRT", "target_currency": "IRR"}
    )
    assert Decimal(response.json()["converted_amount"]) == Decimal("0.001")
    assert client.get(conversion, params={**params, "source_currency": "USD"}).status_code == 422


def test_currency_upgrade_rejects_unsupported_history(
    admin: Account, sm: sessionmaker[Session]
) -> None:
    from sqlalchemy import text

    engine = sm.kw["bind"]
    row = post(
        admin.client, RECORDS, kind="income", currency="IRR", description="Legacy", amount="10"
    )
    run_alembic(engine, "downgrade", "0017")
    with engine.begin() as conn:
        conn.execute(text("UPDATE financial_records SET currency = 'EUR'"))
    with pytest.raises(DBAPIError):
        run_alembic(engine, "upgrade", "0018")
    with engine.begin() as conn:
        assert conn.scalar(text("SELECT version_num FROM alembic_version")) == "0017"
        assert conn.scalar(text("SELECT currency FROM financial_records")) == "EUR"
        conn.execute(text("UPDATE financial_records SET currency = 'IRR'"))
    run_alembic(engine, "upgrade", "head")
    assert admin.client.get(f"{RECORDS}/{row['id']}").json()["amount"] == "10.0000"
