# route tests


def test_event_detail_page_loads(client, login):
    login("organiser")
    res = client.get("/events/1")
    assert res.status_code == 200
    assert b"Ticket tiers" in res.data
    assert b"Early Bird" in res.data


def test_register_through_form(client, login):
    login("coordinator")
    res = client.post(
        "/events/1/register",
        data={
            "name": "Form Tester",
            "email": "form@test.test",
            "ticket_type_id": "2",
        },
        follow_redirects=True,
    )
    assert res.status_code == 200
    assert b"Booking reference" in res.data


def test_register_missing_fields_shows_error(client, login):
    login("coordinator")
    res = client.post(
        "/events/1/register",
        data={"name": "", "email": "", "ticket_type_id": ""},
    )
    assert b"required" in res.data


def test_add_ticket_as_organiser(client, login):
    login("organiser")
    res = client.post(
        "/events/1/tickets/add",
        data={
            "name": "Student",
            "pricing_strategy": "standard",
            "price": "49",
            "quantity_cap": "40",
        },
        follow_redirects=True,
    )
    assert b"Student" in res.data


def test_report_endpoints_return_json(client, login):
    login("organiser")
    for url in (
        "/reports/data/registrations-by-day",
        "/reports/data/ticket-distribution",
        "/reports/data/revenue-by-ticket",
    ):
        res = client.get(url)
        assert res.status_code == 200
        body = res.get_json()
        assert "labels" in body and "values" in body


def test_checkin_flow(client, login):
    # register someone then check them in as coordinator
    login("coordinator")
    client.post(
        "/events/1/register",
        data={"name": "Walk In", "email": "walk@test.test", "ticket_type_id": "2"},
        follow_redirects=True,
    )
    queue = client.get("/checkin")
    assert queue.status_code == 200
    assert b"Walk In" in queue.data
