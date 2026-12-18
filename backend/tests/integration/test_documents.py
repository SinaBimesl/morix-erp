import uuid

from sqlalchemy import select

from app.modules.documents.models import TemplateVersion
from tests.integration.conftest import API, post, snapshot


def layout():
    return [
        {"id": str(uuid.uuid4()), "kind": kind, "label": kind, "text": ""}
        for kind in ("customer", "lines", "totals")
    ]


def test_template_versions_and_financial_integrity(admin, sm):
    client = admin.client
    blocks = layout()
    blocks.append(
        {
            "id": str(uuid.uuid4()),
            "kind": "custom_field",
            "label": "متن",
            "text": "نام\u0647\u0654 کاربر",
        }
    )
    template = post(client, f"{API}/invoice-templates", name="Test", layout=blocks)
    customer = post(client, f"{API}/customers", display_name="Invoice customer")
    invoice = post(
        client,
        f"{API}/finance/records",
        kind="invoice",
        currency="IRT",
        description="Invoice",
        customer_id=customer["id"],
        lines=[{"description": "Exact", "amount": "99999999999.0001"}],
    )
    path = f"{API}/finance/records/{invoice['id']}"
    assert client.patch(path + "/status", json={"status": "open"}).status_code == 200
    before = client.get(path).json()
    body = {"expected_revision": 0, "template_version_id": template["version_id"], "layout": blocks}
    saved = client.put(path + "/presentation", json=body)
    assert saved.status_code == 200, saved.text
    assert client.get(path).json() == before
    assert saved.json()["layout"][-1]["text"] == blocks[-1]["text"]
    assert client.put(path + "/presentation", json=body).status_code == 409
    update = {"expected_version": 1, "name": "Renamed", "layout": blocks, "is_archived": True}
    result = client.patch(f"{API}/invoice-templates/{template['id']}", json=update)
    assert result.status_code == 200
    assert result.json()["version"] == 2
    assert client.patch(f"{API}/invoice-templates/{template['id']}", json=update).status_code == 409
    assert client.get(f"{API}/invoice-templates").json() == []
    assert (
        client.get(path + "/presentation").json()["template_version_id"] == template["version_id"]
    )
    with sm() as session:
        assert len(session.scalars(select(TemplateVersion)).all()) == 2
    assert (
        client.put(
            path + "/presentation", json={**body, "expected_revision": 1, "amount": "1"}
        ).status_code
        == 422
    )
    assert (
        client.put(
            path + "/presentation", json={**body, "expected_revision": 1, "layout": blocks[1:]}
        ).status_code
        == 422
    )
    assert (
        client.put(
            path + "/presentation",
            json={
                **body,
                "expected_revision": 1,
                "layout": [{**blocks[0], "text": "Replacement"}, *blocks[1:]],
            },
        ).status_code
        == 422
    )
    assert client.get(path).json() == before


def test_template_audit_rollback_and_independent_permissions(
    admin, sm, make_user, login, monkeypatch
):
    from app.core import audit

    account = login(make_user(permissions=("documents.read",)))
    assert (
        account.client.post(
            f"{API}/invoice-templates", json={"name": "denied", "layout": layout()}
        ).status_code
        == 403
    )
    before = snapshot(sm)

    def fail(*args, **kwargs):
        raise RuntimeError("synthetic audit failure")

    monkeypatch.setattr(audit, "record", fail)
    import pytest

    with pytest.raises(RuntimeError):
        admin.client.post(f"{API}/invoice-templates", json={"name": "rollback", "layout": layout()})
    assert snapshot(sm) == before
