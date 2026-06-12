from app.db.models import Product


async def _seed_product(db_session) -> str:
    p = Product(name="Mug", price_cents=2000, product_url="p1")
    db_session.add(p)
    await db_session.commit()
    await db_session.refresh(p)
    return p.id


async def test_save_and_list_and_delete(client, db_session, auth_headers):
    pid = await _seed_product(db_session)
    headers = await auth_headers(email="saver@test.com")

    save = await client.post("/me/saved", json={"product_id": pid}, headers=headers)
    assert save.status_code == 201

    listed = await client.get("/me/saved", headers=headers)
    assert listed.status_code == 200
    assert len(listed.json()) == 1

    dele = await client.delete(f"/me/saved/{pid}", headers=headers)
    assert dele.status_code == 204
    assert len(((await client.get("/me/saved", headers=headers)).json())) == 0


async def test_saved_requires_auth(client):
    assert (await client.get("/me/saved")).status_code == 401
