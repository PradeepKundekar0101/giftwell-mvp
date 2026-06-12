async def test_signup_then_me(client):
    resp = await client.post(
        "/auth/signup",
        json={"email": "a@b.com", "password": "password123", "name": "Ann"},
    )
    assert resp.status_code == 201
    token = resp.json()["access_token"]

    me = await client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == "a@b.com"
    assert me.json()["is_admin"] is False


async def test_duplicate_email_rejected(client):
    body = {"email": "dup@b.com", "password": "password123", "name": "D"}
    assert (await client.post("/auth/signup", json=body)).status_code == 201
    second = await client.post("/auth/signup", json=body)
    assert second.status_code == 409


async def test_login_wrong_password(client):
    await client.post(
        "/auth/signup",
        json={"email": "c@b.com", "password": "password123", "name": "C"},
    )
    bad = await client.post(
        "/auth/login", json={"email": "c@b.com", "password": "nope"}
    )
    assert bad.status_code == 401


async def test_me_requires_auth(client):
    assert (await client.get("/auth/me")).status_code == 401
