from tests.integration.conftest import API, post, snapshot


def test_task_assignment_notes_visibility_and_archive(admin, make_user, login):
    worker = login(make_user(permissions=("tasks.read", "tasks.manage")))
    other = login(make_user(permissions=("tasks.read", "tasks.manage")))
    task = post(
        admin.client,
        f"{API}/tasks",
        title="کار\u0647\u0654 مالک",
        priority="urgent",
        assignee_ids=[str(worker.user.id), str(other.user.id)],
        deadline="2026-12-20T12:00:00+03:30",
    )
    path = f"{API}/tasks/{task['id']}"
    assert task["deadline"].endswith("Z")
    assert len(task["assignee_ids"]) == 2
    assert worker.client.get(path).status_code == 200
    outsider = login(make_user(permissions=("tasks.read", "tasks.manage")))
    assert outsider.client.get(path).status_code == 404
    assert outsider.client.get(f"{API}/tasks").json()["total"] == 0
    assert worker.client.get(f"{API}/tasks/oversight").status_code == 403
    assert worker.client.patch(path, json={"title": "cannot edit"}).status_code == 403
    assert worker.client.patch(path, json={"status": "in_progress"}).status_code == 200
    note = post(worker.client, path + "/notes", note="یادداشت\u0647\u0654 کاربر")
    assert note["actor_id"] == str(worker.user.id)
    assert worker.client.get(path + "/notes").json()[0]["note"] == note["note"]
    assert admin.client.patch(path, json={"is_archived": True}).status_code == 409
    assert worker.client.patch(path, json={"status": "completed"}).status_code == 200
    assert worker.client.patch(path, json={"status": "pending"}).status_code == 409
    assert admin.client.patch(path, json={"is_archived": True}).status_code == 200
    assert worker.client.get(f"{API}/tasks").json()["total"] == 0
    assert worker.client.get(f"{API}/tasks", params={"include_archived": True}).json()["total"] == 1
    assert worker.client.post(path + "/notes", json={"note": "hidden"}).status_code == 409
    assert admin.client.patch(path, json={"is_archived": False}).status_code == 200
    assert worker.client.get(path).json()["title"] == task["title"]
    events = admin.client.get(f"{API}/audit-events", params={"entity_id": task["id"]}).json()[
        "items"
    ]
    assert {e["action"] for e in events} >= {"task.created", "task.updated", "task.note_added"}
    assert all("یادداشت" not in str(e["details"]) for e in events)


def test_personal_task_cannot_delegate_or_link_without_grant(admin, make_user, login):
    account = login(make_user(permissions=("tasks.read", "tasks.manage")))
    response = account.client.post(
        f"{API}/tasks", json={"title": "Personal", "assignee_ids": [str(admin.user.id)]}
    )
    assert response.status_code == 403
    own = post(account.client, f"{API}/tasks", title="Personal")
    assert own["assignee_ids"] == [str(account.user.id)]
    assert (
        account.client.patch(
            f"{API}/tasks/{own['id']}", json={"assignee_ids": [str(admin.user.id)]}
        ).status_code
        == 403
    )
    assert (
        account.client.post(
            f"{API}/tasks",
            json={
                "title": "Linked",
                "linked_module": "production",
                "linked_record_id": str(admin.user.id),
            },
        ).status_code
        == 403
    )


def test_task_audit_failure_rolls_back(admin, sm, monkeypatch):
    from app.core import audit

    before = snapshot(sm)

    def fail(*args, **kwargs):
        raise RuntimeError("synthetic audit failure")

    monkeypatch.setattr(audit, "record", fail)
    import pytest

    with pytest.raises(RuntimeError):
        admin.client.post(f"{API}/tasks", json={"title": "rollback"})
    assert snapshot(sm) == before


def test_manager_can_reassign_and_link_existing_records(admin, make_user, login):
    from tests.integration.conftest import CATALOG

    product = post(
        admin.client, f"{CATALOG}/product-categories", code="amplifier", name="Amplifier"
    )
    production = post(
        admin.client, f"{API}/production-orders", product_id=product["id"], quantity=1
    )
    worker = make_user(permissions=("tasks.read", "tasks.manage"))
    other = make_user(permissions=("tasks.read", "tasks.manage"))
    task = post(
        admin.client,
        f"{API}/tasks",
        title="Linked task",
        linked_module="production",
        linked_record_id=production["id"],
        assignee_ids=[str(worker.id)],
    )
    path = f"{API}/tasks/{task['id']}"
    assert (
        admin.client.patch(path, json={"assignee_ids": [str(worker.id), str(other.id)]}).status_code
        == 200
    )
    assert login(other).client.get(path).status_code == 200
    assert admin.client.patch(path, json={"assignee_ids": [str(other.id)]}).status_code == 200
    assert login(worker).client.get(path).status_code == 404
    assert admin.client.get(path).json()["linked_record_id"] == production["id"]
