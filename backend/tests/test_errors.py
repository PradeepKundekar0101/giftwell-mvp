async def test_401_has_error_envelope(client):
    resp = await client.get("/auth/me")  # 401 path
    body = resp.json()
    assert "error" in body
    assert set(body["error"].keys()) >= {"code", "message", "request_id"}


async def test_request_id_header_present(client):
    resp = await client.get("/health")
    assert "x-request-id" in {k.lower() for k in resp.headers.keys()}
