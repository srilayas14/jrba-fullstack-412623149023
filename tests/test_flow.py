
def test_complete_quote_flow(client):
    # Step 1: Check that the API is running
    health = client.get("/api/health")
    assert health.status_code == 200

    # Step 2: Get the available courts
    courts = client.get("/api/courts")
    assert courts.status_code == 200
    assert courts.json["count"] > 0

    # Step 3: Get a booking quote
    quote = client.get(
        "/api/quote?court_id=1&date=2026-12-14&start_hour=18&hours=2"
    )
    assert quote.status_code == 200
    assert quote.json["total"] == 3540
