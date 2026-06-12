import pytest
from sqlalchemy import update

from app.db.models import User


@pytest.fixture
async def admin_headers(client, db_session):
    await client.post("/auth/signup",
                      json={"email": "admin@test.com", "password": "password123",
                            "name": "Admin"})
    await db_session.execute(
        update(User).where(User.email == "admin@test.com").values(is_admin=True)
    )
    await db_session.commit()
    login = await client.post("/auth/login",
                              json={"email": "admin@test.com", "password": "password123"})
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


async def test_non_admin_forbidden(client, auth_headers):
    headers = await auth_headers(email="plain@test.com")
    resp = await client.post("/admin/products",
                             json={"name": "X", "product_url": "u"}, headers=headers)
    assert resp.status_code == 403


async def test_admin_crud_and_import(client, admin_headers):
    create = await client.post(
        "/admin/products",
        json={"name": "Mug", "price_cents": 2000, "category": "drinkware",
              "product_url": "u1", "occasion_tags": ["birthday"]},
        headers=admin_headers,
    )
    assert create.status_code == 201
    pid = create.json()["id"]

    patch = await client.patch(f"/admin/products/{pid}",
                               json={"price_cents": 2500}, headers=admin_headers)
    assert patch.status_code == 200 and patch.json()["price_cents"] == 2500

    imp = await client.post(
        "/admin/products/import",
        json={"products": [
            {"name": "Pen", "price_cents": 500, "product_url": "u2"},
            {"name": "Book", "price_cents": 1500, "product_url": "u3"},
        ]},
        headers=admin_headers,
    )
    assert imp.status_code == 201 and imp.json()["created"] == 2

    dele = await client.delete(f"/admin/products/{pid}", headers=admin_headers)
    assert dele.status_code == 204
