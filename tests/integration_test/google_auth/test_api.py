async def test_google_registry(client, mock_google_decode, mock_google_exchange):
    state = "state"
    client.cookies.set("__Host-oauth_state", state)
    response = await client.get("/auth/google/callback", params={"code": "fake_code", "state": state})

    assert response.status_code == 200
    assert "massage" in response.json()
    assert response.cookies.get("access_token") is not None
    assert response.cookies.get("refresh_token") is not None

async def test_google_register_unverified_email(client, mock_google_decode, mock_google_exchange):
    state = "state"
    client.cookies.set("__Host-oauth_state", state)
    mock_google_decode.return_value["email_verified"] = False
    response = await client.get("/auth/google/callback", params={"code": "fake_code", "state": state})

    assert response.status_code == 403
    assert response.cookies.get("access_token") is None
    assert response.cookies.get("refresh_token") is None

async def test_google_missing_code(client, mock_google_decode, mock_google_exchange):
    response = await client.get("/auth/google/callback")

    assert response.status_code == 422
    assert response.cookies.get("access_token") is None
    assert response.cookies.get("refresh_token") is None

async def test_google_email_already_exists(client, user1, mock_google_decode, mock_google_exchange):
    state = "state"
    client.cookies.set("__Host-oauth_state", state)

    mock_google_decode.return_value["email"] = user1.email
    response = await client.get("/auth/google/callback", params={"code": "fake_code", "state": state})

    assert response.status_code == 409
    assert response.cookies.get("access_token") is None
    assert response.cookies.get("refresh_token") is None