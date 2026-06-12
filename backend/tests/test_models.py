from sqlalchemy import select

from app.db.models import Product, User


async def test_product_persists_with_json_tags(db_session):
    product = Product(
        name="Cozy Wool Socks",
        description="Warm merino socks",
        price_cents=2500,
        category="apparel",
        occasion_tags=["birthday", "christmas"],
        recipient_tags=["dad", "friend"],
        vibe_tags=["cozy"],
        product_url="https://example.com/socks",
    )
    db_session.add(product)
    await db_session.commit()

    row = (await db_session.execute(select(Product))).scalar_one()
    assert row.id is not None
    assert row.occasion_tags == ["birthday", "christmas"]
    assert row.source == "catalog"
    assert row.in_stock is True


async def test_user_defaults(db_session):
    user = User(email="a@b.com", password_hash="x", name="A")
    db_session.add(user)
    await db_session.commit()
    row = (await db_session.execute(select(User))).scalar_one()
    assert row.is_admin is False
    assert row.id is not None
