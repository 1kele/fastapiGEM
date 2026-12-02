from datetime import datetime

from src.enums.user_role import UserRole


async def test_registry(client, city):
    response = await client.post(
        "/auth/registry",
        json={
            "city_id": city.id,
            "first_name": "John",
            "password": "123",
            "last_name": "Doe",
            "email": "john.doe@example.com",
            "phone": "+15559876543",
            "date_of_birth": datetime(1995, 6, 15).date().isoformat(),
            "organization": "Global Gems Trading Ltd.",
            "experience": 7,
            "address": "221B Baker Street, London, UK"
        }
    )

    assert response.status_code == 200
    assert response.json()["id"] > 0
    assert response.json()["city_id"] == city.id
    assert response.json()["role"] == UserRole.USER


async def test_login(client, city):
    response = await client.post(
        "/auth/registry",
        json={
            "city_id": city.id,
            "first_name": "John",
            "password": "123",
            "last_name": "Doe",
            "email": "john.doe@example.com",
            "phone": "+15559876543",
            "date_of_birth": datetime(1995, 6, 15).date().isoformat(),
            "organization": "Global Gems Trading Ltd.",
            "experience": 7,
            "address": "221B Baker Street, London, UK"
        }
    )

    assert response.status_code == 200

    login = await client.post(
        "/auth/login",
        json={
            "email": "john.doe@example.com",
            "password": "123"
        }
    )

    assert login.status_code == 200
    assert "massage" in login.json()
    assert login.cookies.get("access_token") is not None

async def test_logout(client, user1):
    response = await client.post("/auth/logout")

    assert response.status_code == 200
    assert "massage" in response.json()
    assert response.cookies.get("access_token") is None