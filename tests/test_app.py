import io
import json

import pytest
from botocore.stub import Stubber
from fastapi.testclient import TestClient

import app as faq_app

REQUEST = {"Bucket": "test-bucket", "Key": "faq.json"}
client = TestClient(faq_app.app)


@pytest.fixture
def s3_stub():
    with Stubber(faq_app.s3) as stub:
        yield stub


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_faq_is_read_from_s3(s3_stub):
    faq = [{"question": "How do I renew a book?", "answer": "Online."}]
    body = io.BytesIO(json.dumps(faq).encode())
    s3_stub.add_response("get_object", {"Body": body}, REQUEST)

    response = client.get("/faq")

    assert response.status_code == 200
    assert response.json() == faq


def test_missing_permission_is_logged_and_hidden_from_the_user(s3_stub, caplog):
    s3_stub.add_client_error("get_object", "AccessDenied", expected_params=REQUEST)

    response = client.get("/faq")

    assert response.status_code == 502
    assert response.json() == {"detail": "FAQ storage unavailable"}
    assert "AccessDenied" in caplog.text
