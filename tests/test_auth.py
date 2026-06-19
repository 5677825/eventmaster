# auth tests


def test_login_page_loads(client):
    res = client.get("/login")
    assert res.status_code == 200
    assert b"Sign in" in res.data


def test_dashboard_redirects_when_logged_out(client):
    res = client.get("/dashboard")
    # login_required redirects to login
    assert res.status_code == 302
    assert "/login" in res.headers["Location"]


def test_login_then_dashboard(client, login):
    res = login("organiser")
    assert res.status_code == 200
    assert b"Dashboard" in res.data


def test_coordinator_cannot_create_event(client, login):
    login("coordinator")
    res = client.get("/events/new")
    assert res.status_code == 403


def test_organiser_can_open_create_event(client, login):
    login("organiser")
    res = client.get("/events/new")
    assert res.status_code == 200
    assert b"New conference" in res.data


def test_only_admin_sees_users(client, login):
    login("organiser")
    assert client.get("/users").status_code == 403
    # log out and back in as admin
    client.get("/logout")
    login("administrator")
    assert client.get("/users").status_code == 200


def test_admin_can_change_role(client, login):
    login("administrator")
    res = client.post("/users/1/role", data={"role": "coordinator"}, follow_redirects=True)
    assert res.status_code == 200
    assert b"Role updated" in res.data


def test_admin_cannot_change_own_role(client, login):
    login("administrator")  # admin is user id 3
    res = client.post("/users/3/role", data={"role": "organiser"}, follow_redirects=True)
    assert b"cannot change your own role" in res.data


def test_revoked_user_cannot_log_in(client, login):
    login("administrator")
    client.post("/users/1/access", follow_redirects=True)  # revoke the organiser
    client.get("/logout", follow_redirects=True)
    res = login("organiser")
    assert b"Incorrect email or password" in res.data


def test_non_admin_cannot_manage_users(client, login):
    login("coordinator")
    res = client.post("/users/1/role", data={"role": "administrator"})
    assert res.status_code == 403
