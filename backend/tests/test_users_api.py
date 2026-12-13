def register_user(client, first_name, last_name, email):
    response = client.post(
        "/auth/register",
        json={
            "firstName": first_name,
            "lastName": last_name,
            "email": email,
            "password": "password123",
        },
    )
    assert response.status_code == 201
    return response.json()


def test_list_users_returns_users_without_password(client):
    register_user(client, "Alice", "Dupont", "alice@example.com")
    register_user(client, "Bob", "Martin", "bob@example.com")

    response = client.get("/users")

    assert response.status_code == 200
    data = response.json()
    assert len(data) == 2

    first_user = data[0]
    assert "password" not in first_user
    assert "email" in first_user
    assert "lessons_done" in first_user


def test_get_user_returns_detail(client):
    user = register_user(client, "Alice", "Dupont", "alice@example.com")
    response = client.get(f"/users/{user['id']}")

    assert response.status_code == 200
    data = response.json()
    assert data["id"] == user["id"]
    assert data["prenom"] == "Alice"
    assert data["nom"] == "Dupont"


def test_get_user_not_found(client):
    response = client.get("/users/9999")

    assert response.status_code == 404
    assert response.json()["detail"] == "User not found"
