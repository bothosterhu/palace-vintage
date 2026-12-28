import asyncio

from fastapi import FastAPI
from fastapi.testclient import TestClient

import catalog
import emailer


def inquiry(**overrides):
    return {
        "name": "Asha Visitor",
        "company": "Studio North",
        "email": "asha@example.com",
        "phone": "+91 98765 43210",
        "country": "India",
        "product_interest": "Handcrafted furniture",
        "message": "I would like to learn more about your handcrafted work.",
        **overrides,
    }


def test_inquiry_endpoint_validates_and_forwards(monkeypatch):
    received = []

    async def capture(payload):
        received.append(payload)

    monkeypatch.setattr(catalog, "send_inquiry_alert", capture)
    app = FastAPI()
    app.include_router(catalog.router)

    with TestClient(app) as client:
        response = client.post("/api/inquiries", json=inquiry(name="  Asha Visitor  "))
        assert response.status_code == 201
        assert response.json() == {"ok": True}
        assert received[0]["name"] == "Asha Visitor"

        assert client.post("/api/inquiries", json=inquiry(email="invalid")).status_code == 422
        assert client.post("/api/inquiries", json=inquiry(phone="not a phone")).status_code == 422
        assert client.post("/api/inquiries", json=inquiry(message="short")).status_code == 422


def test_inquiry_email_escapes_submitted_content(monkeypatch):
    captured = {}

    async def capture(**kwargs):
        captured.update(kwargs)
        return "sent"

    monkeypatch.setattr(emailer, "send_email", capture)
    result = asyncio.run(emailer.send_inquiry_alert(inquiry(name="<script>alert(1)</script>", message="<b>Hello</b>")))

    assert result == "sent"
    assert captured["to"] == [emailer.EMAIL_REPLY_TO]
    assert "&lt;script&gt;" in captured["html"]
    assert "<script>" not in captured["html"]
    assert "&lt;b&gt;Hello&lt;/b&gt;" in captured["html"]
