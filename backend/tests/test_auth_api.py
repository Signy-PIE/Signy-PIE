from configs.settings import AUTH_COOKIE_NAME


def register_user(client, email="alice@example.com"):
    response = client.post(
        "/auth/register",
        json={
            "firstName": "Alice",
            "lastName": "Dupont",
            "email": email,
            "password": "password123",
        },
    )
    assert response.status_code == 201
    return response.json()


def test_register_sets_cookie_and_returns_user(client):
    payload = {
        "firstName": "Jean",
        "lastName": "Dupuis",
        "email": "jean.dupuis@example.com",
        "password": "password123",
    }

    response = client.post("/auth/register", json=payload)

    assert response.status_code == 201
    data = response.json()
    assert data["email"] == payload["email"]
    assert data["firstName"] == payload["firstName"]
    assert data["lastName"] == payload["lastName"]
    assert data["provider"] == "email"
    assert response.cookies.get(AUTH_COOKIE_NAME)


def test_register_rejects_duplicate_email(client):
    register_user(client)
    payload = {
        "firstName": "Alice",
        "lastName": "Dupont",
        "email": "alice@example.com",
        "password": "password123",
    }

    response = client.post("/auth/register", json=payload)

    assert response.status_code == 409
    assert response.json()["detail"] == "Un compte existe déjà avec cet email."


def test_login_me_logout_flow(client):
    register_user(client)
    login_response = client.post(
        "/auth/login",
        json={"email": "alice@example.com", "password": "password123"},
    )

    assert login_response.status_code == 200
    assert login_response.cookies.get(AUTH_COOKIE_NAME)

    me_response = client.get("/auth/me")
    assert me_response.status_code == 200
    me_data = me_response.json()
    assert me_data["email"] == "alice@example.com"
    assert me_data["firstName"] == "Alice"
    assert me_data["lastName"] == "Dupont"

    logout_response = client.post("/auth/logout")
    assert logout_response.status_code == 204

    me_after_logout = client.get("/auth/me")
    assert me_after_logout.status_code == 401
    assert me_after_logout.json()["detail"] == "Non connecté."


def test_login_rejects_invalid_password(client):
    register_user(client)
    response = client.post(
        "/auth/login",
        json={"email": "alice@example.com", "password": "wrong-password"},
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Email ou mot de passe incorrect."
