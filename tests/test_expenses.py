def test_expenses_crud_and_normalization(client, auth_headers: dict[str, str]) -> None:
    create_resp = client.post(
        "/expenses",
        headers=auth_headers,
        json={
            "amount": "2500.00",
            "category": "  Продукты  ",
            "description": "Молоко и хлеб",
            "spent_at": "2026-12-28T19:53:00Z",
        },
    )
    assert create_resp.status_code == 201
    created = create_resp.json()
    expense_id = created["id"]
    assert created["category"] == "продукты"
    assert created["amount"] == "2500.00"
    assert "created_at" in created

    # List + фильтр по категории
    list_resp = client.get("/expenses?category=  ПРОДУКТЫ ", headers=auth_headers)
    assert list_resp.status_code == 200
    assert len(list_resp.json()) == 1

    get_resp = client.get(f"/expenses/{expense_id}", headers=auth_headers)
    assert get_resp.status_code == 200
    assert get_resp.json()["id"] == expense_id

    # PATCH — частичное обновление только amount
    patch_resp = client.patch(
        f"/expenses/{expense_id}",
        headers=auth_headers,
        json={"amount": "3100.50"},
    )
    assert patch_resp.status_code == 200
    patched = patch_resp.json()
    assert patched["amount"] == "3100.50"
    assert patched["category"] == "продукты"
    assert patched["description"] == "Молоко и хлеб"

    # DELETE + проверка 404 после удаления
    delete_resp = client.delete(f"/expenses/{expense_id}", headers=auth_headers)
    assert delete_resp.status_code == 204

    after_delete = client.get(f"/expenses/{expense_id}", headers=auth_headers)
    assert after_delete.status_code == 404


def test_user_cannot_access_other_user_expense(client, auth_headers: dict[str, str]) -> None:
    created = client.post(
        "/expenses",
        headers=auth_headers,
        json={"amount": "100.00", "category": "автомобиль"},
    ).json()

    other_user = {"email": "other@example.com", "password": "AnotherPassword123!"}
    client.post("/auth/register", json=other_user)
    token = client.post(
        "/auth/login",
        data={"username": other_user["email"], "password": other_user["password"]},
    ).json()["access_token"]
    other_headers = {"Authorization": f"Bearer {token}"}

    assert client.get(f"/expenses/{created['id']}", headers=other_headers).status_code == 404
    assert (
        client.patch(
            f"/expenses/{created['id']}",
            headers=other_headers,
            json={"amount": "1.00"},
        ).status_code
        == 404
    )
    assert client.delete(f"/expenses/{created['id']}", headers=other_headers).status_code == 404
