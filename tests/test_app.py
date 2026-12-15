def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json["status"] == "ok"


def test_get_courts(client):
    response = client.get("/api/courts")
    assert response.status_code == 200
    assert response.json["count"] > 0


def test_get_existing_court(client):
    response = client.get("/api/courts/1")
    assert response.status_code == 200


def test_missing_court(client):
    response = client.get("/api/courts/999")
    assert response.status_code == 404


def test_missing_quote_parameters(client):
    response = client.get("/api/quote")
    assert response.status_code == 400


def test_quote_valid(client):
    response = client.get(
        "/api/quote?court_id=1&date=2026-12-14&start_hour=18&hours=2"
    )
    assert response.status_code == 200
    assert response.json["subtotal"] == 3000
    assert response.json["gst"] == 540
    assert response.json["total"] == 3540


def test_quote_nine_pm(client):
    response = client.get(
        "/api/quote?court_id=1&date=2026-12-14&start_hour=21&hours=1"
    )
    assert response.status_code == 200
    assert response.json["total"] == 1770


def test_quote_invalid_duration(client):
    response = client.get(
        "/api/quote?court_id=1&date=2026-12-14&start_hour=18&hours=4"
    )
    assert response.status_code == 400


def test_quote_missing_court(client):
    response = client.get(
        "/api/quote?court_id=999&date=2026-12-14&start_hour=18&hours=1"
    )
    assert response.status_code == 404


def test_quote_invalid_date(client):
    response = client.get(
        "/api/quote?court_id=1&date=2026-02-30&start_hour=18&hours=1"
    )
    assert response.status_code == 400

def test_quote_weekend_surcharge(client):
    response = client.get(
        "/api/quote?court_id=1&date=2026-12-12&start_hour=18&hours=1"
    )
    assert response.status_code == 200
    assert response.json["subtotal"] == 1600
    assert response.json["gst"] == 288
    assert response.json["total"] == 1888