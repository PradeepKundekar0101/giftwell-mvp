from app.db.models import Product


async def _seed(db_session):
    db_session.add_all([
        Product(name="A Mug", price_cents=2000, category="drinkware",
                occasion_tags=["birthday"], product_url="p1"),
        Product(name="B Pen", price_cents=9000, category="office", product_url="p2"),
    ])
    await db_session.commit()


async def test_list_products_filters_by_category(client, db_session):
    await _seed(db_session)
    resp = await client.get("/products", params={"category": "drinkware"})
    assert resp.status_code == 200
    items = resp.json()["items"]
    assert len(items) == 1 and items[0]["name"] == "A Mug"


async def test_get_product_404(client):
    assert (await client.get("/products/missing")).status_code == 404
