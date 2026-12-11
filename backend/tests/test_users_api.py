def test_list_users_returns_seeded_users_without_password(client):
    response = client.get("/users")

    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 2

    first_user = data[0]
    assert "password" not in first_user
    assert "email" in first_user
    assert "lessons_done" in first_user


def test_get_user_returns_detail(client):
    response = client.get("/users/1")

    assert response.status_code == 200
    data = response.json()
    assert data["id"] == 1
    assert data["prenom"] == "Alice"
    assert data["nom"] == "Dupont"


def test_get_user_not_found(client):
    response = client.get("/users/9999")

    assert response.status_code == 404
    assert response.json()["detail"] == "User not found"
