"""Traversal remains bounded for deeply nested or inconsistent catalog data."""

import uuid

from app.modules.catalog.models import ProductCategory
from app.modules.catalog.reference import _tree_order


def test_deep_tree_does_not_depend_on_python_recursion_limit() -> None:
    rows = [
        ProductCategory(
            id=uuid.UUID(int=n + 1),
            code=f"node-{n:04d}",
            name="Node",
            parent_id=uuid.UUID(int=n) if n else None,
        )
        for n in range(1500)
    ]

    assert list(_tree_order(rows)) == rows


def test_inconsistent_component_does_not_drop_or_duplicate_rows() -> None:
    a, b, root, child = [uuid.UUID(int=n) for n in range(1, 5)]
    rows = [
        ProductCategory(id=a, code="aa", name="A", parent_id=b),
        ProductCategory(id=b, code="bb", name="B", parent_id=a),
        ProductCategory(id=root, code="cc", name="Root", parent_id=None),
        ProductCategory(id=child, code="dd", name="Child", parent_id=root),
    ]

    assert [row.id for row in _tree_order(rows)] == [root, child, a, b]
