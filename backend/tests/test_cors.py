async def test_cors_headers_present_on_request(client):
    resp = await client.get("/health", headers={"Origin": "http://localhost:3001"})
    assert resp.status_code == 200
    assert resp.headers.get("access-control-allow-origin") == "*"


async def test_cors_preflight_allows_authorization(client):
    resp = await client.options(
        "/auth/me",
        headers={
            "Origin": "http://localhost:3001",
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "authorization",
        },
    )
    assert resp.status_code in (200, 204)
    assert resp.headers.get("access-control-allow-origin") == "*"
