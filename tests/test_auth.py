def test_register_and_login_flow(client) -> None:
    payload = {"email": "anna@example.com", "password": "SecretPassword123!"}

    resp = client.post("/auth/register", json=payload)
    assert resp.status_code in (200, 201)

    # Повторная регистрация того же email не должна проходить
    dup = client.post("/auth/register", json=payload)
    assert dup.status_code in (400, 409)

    login = client.post(
        "/auth/login",
        data={"username": payload["email"], "password": payload["password"]},
    )
    assert login.status_code == 200
    token = login.json()["access_token"]

    me = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == payload["email"]


def test_me_without_token_returns_401(client) -> None:
    resp = client.get("/auth/me")
    assert resp.status_code == 401
