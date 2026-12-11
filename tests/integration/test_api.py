def test_home(client):
    r = client.get("/")
    assert r.status_code == 200
    assert r.json()["service"] == "devsecops-demo"


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["database"] == "ok"


def test_security_headers(client):
    r = client.get("/")
    assert r.headers["X-Content-Type-Options"] == "nosniff"
    assert r.headers["X-Frame-Options"] == "DENY"
    assert r.headers["Referrer-Policy"] == "no-referrer"
    assert "default-src 'self'" in r.headers["Content-Security-Policy"]


def test_register_and_login_flow(client, registered_user):
    r = client.post(
        "/auth/login",
        json={
            "email": "alice@example.com",
            "password": "correct-horse-battery",
        },
    )
    assert r.status_code == 200
    token = r.json()["access_token"]
    assert token

    me = client.get("/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == "alice@example.com"


def test_duplicate_registration_conflict(client, registered_user):
    r = client.post(
        "/auth/register",
        json={"email": "alice@example.com", "password": "another-strong-pass"},
    )
    assert r.status_code == 409


def test_weak_password_rejected(client):
    r = client.post(
        "/auth/register",
        json={"email": "bob@example.com", "password": "short"},
    )
    assert r.status_code == 422


def test_malformed_email_rejected(client):
    r = client.post(
        "/auth/register",
        json={"email": "not-an-email", "password": "long-enough-password"},
    )
    assert r.status_code == 422


def test_login_wrong_password_and_unknown_user_same_error(client, registered_user):
    wrong = client.post(
        "/auth/login",
        json={"email": "alice@example.com", "password": "wrong-password-1"},
    )
    unknown = client.post(
        "/auth/login",
        json={"email": "nobody@example.com", "password": "wrong-password-1"},
    )
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json()["detail"] == unknown.json()["detail"]


def test_me_requires_valid_token(client, registered_user):
    assert client.get("/me").status_code == 401
    bad = client.get("/me", headers={"Authorization": "Bearer nonsense"})
    assert bad.status_code == 401
