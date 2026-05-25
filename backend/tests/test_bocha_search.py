from types import SimpleNamespace

import pytest

from app import create_app
from app.services.bocha_search import BochaSearchError, BochaWebSearchService


def make_response(status_code=200, payload=None):
    class MockResponse:
        def __init__(self, status_code, payload):
            self.status_code = status_code
            self._payload = payload or {}

        def json(self):
            return self._payload

    return MockResponse(status_code, payload)


def test_bocha_service_normalizes_results(monkeypatch):
    payload = {
        "code": 200,
        "log_id": "log-123",
        "data": {
            "queryContext": {"originalQuery": "MiroFish"},
            "webPages": {
                "totalEstimatedMatches": 2,
                "value": [
                    {
                        "name": "Result A",
                        "url": "https://example.com/a",
                        "displayUrl": "example.com/a",
                        "snippet": "snippet a",
                        "summary": "summary a",
                        "siteName": "Example",
                    }
                ],
            },
        },
    }

    def fake_post(url, headers, json, timeout):
        assert json["summary"] is True
        assert json["query"] == "MiroFish"
        assert json["count"] == 5
        return make_response(200, payload)

    monkeypatch.setattr("app.services.bocha_search.requests.post", fake_post)
    service = BochaWebSearchService(api_key="sk-test")

    result = service.search({"query": "MiroFish", "count": 5, "freshness": "noLimit"})

    assert result["log_id"] == "log-123"
    assert result["query"] == "MiroFish"
    assert result["total_estimated_matches"] == 2
    assert result["results"][0]["name"] == "Result A"
    assert result["results"][0]["summary"] == "summary a"


def test_bocha_service_retries_on_429(monkeypatch):
    calls = {"count": 0}

    def fake_post(url, headers, json, timeout):
        calls["count"] += 1
        if calls["count"] < 3:
            return make_response(429, {"msg": "Too many requests"})
        return make_response(
            200,
            {
                "code": 200,
                "log_id": "log-retry",
                "data": {"queryContext": {"originalQuery": "retry"}, "webPages": {"value": []}},
            },
        )

    monkeypatch.setattr("app.services.bocha_search.requests.post", fake_post)
    monkeypatch.setattr("app.services.bocha_search.time.sleep", lambda _seconds: None)

    service = BochaWebSearchService(api_key="sk-test")
    result = service.search({"query": "retry"})

    assert result["log_id"] == "log-retry"
    assert calls["count"] == 3


def test_bocha_service_maps_401(monkeypatch):
    monkeypatch.setattr(
        "app.services.bocha_search.requests.post",
        lambda url, headers, json, timeout: make_response(401, {"msg": "Unauthorized"}),
    )

    service = BochaWebSearchService(api_key="sk-invalid")

    with pytest.raises(BochaSearchError) as exc:
        service.search({"query": "auth"})

    assert exc.value.status_code == 401
    assert "API Key invalid or missing" in exc.value.message


def test_bocha_api_returns_normalized_payload(monkeypatch):
    app = create_app()
    client = app.test_client()

    def fake_search(self, params, api_key_override=None):
        assert params["query"] == "news"
        assert api_key_override == "sk-inline"
        return {
            "log_id": "api-log",
            "query": "news",
            "total_estimated_matches": 1,
            "results": [{"name": "News Result", "url": "https://example.com", "summary": "text"}],
        }

    monkeypatch.setattr("app.api.bocha.BochaWebSearchService.search", fake_search)

    response = client.post(
        "/api/bocha/search",
        json={"query": "news", "count": 3, "api_key": "sk-inline"},
    )

    assert response.status_code == 200
    data = response.get_json()
    assert data["success"] is True
    assert data["data"]["log_id"] == "api-log"
    assert data["data"]["results"][0]["name"] == "News Result"


def test_bocha_api_handles_service_error(monkeypatch):
    app = create_app()
    client = app.test_client()

    def fake_search(self, params, api_key_override=None):
        raise BochaSearchError("rate limited", status_code=429)

    monkeypatch.setattr("app.api.bocha.BochaWebSearchService.search", fake_search)

    response = client.post("/api/bocha/search", json={"query": "news"})

    assert response.status_code == 429
    data = response.get_json()
    assert data["success"] is False
    assert data["error"]
