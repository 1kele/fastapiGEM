
async def test_get_me(client, user1):
    response = await client.get("/user/me")

    assert response.status_code == 200, response.json()
    assert response.json()["id"] == user1.id
    assert response.json()["email"] == user1.email
    assert response.json()["phone"] == user1.phone

async def test_get_me_unauthorized(client):
    response = await client.get("/user/me")

    assert response.status_code == 401

async def test_edit_my_profile(client, user1):
    response = await client.patch(
        "/user/me",
        json={"experience": 25}
    )

    assert response.status_code == 200
    assert response.json()["experience"] != user1.experience
    assert response.json()["experience"] == 25

async def test_edit_my_profile_unauthorized(client):
    response = await client.patch(
        "/user/me",
        json={"experience": 25}
    )

    assert response.status_code == 401


async def test_get_user_by_id(client, user1):
    response = await client.get(f"/user/{user1.id}")

    assert response.status_code == 200
    assert response.json()["first_name"] == user1.first_name
    assert response.json()["last_name"] == user1.last_name
    assert "phone" not in response.json()
    assert "email" not in response.json()
    assert "role" not in response.json()

async def test_get_user_by_id_unauthorized(client, user1):
    await client.post("/auth/logout")
    response = await client.get(f"/user/{user1.id}")

    assert response.status_code == 401