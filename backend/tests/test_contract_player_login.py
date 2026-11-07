"""Contract of POST /api/v1/auth/player-login (owner: track A): status codes, validation and the OpenAPI
contract. The foundation expects 501; track A replaces `test_stub_answers_501` with the real success case
(204 with a player cookie) and the rows of the error code table (404, 401, 429)."""

import pytest

from app.main import app

API = "/api/v1/auth/player-login"


async def test_stub_answers_501(anon_client):
    response = await anon_client.post(API, json={"device_id": "comm-1", "code": "3751"})
    assert response.status_code == 501


@pytest.mark.parametrize(
    "body",
    [
        {"device_id": "comm-1", "code": "375"},
        {"device_id": "comm-1", "code": "37510"},
        {"device_id": "comm-1", "code": "37a1"},
        {"device_id": "Comm 1", "code": "3751"},
        {"device_id": "comm-1"},
        {"device_id": "comm-1", "code": "3751", "extra": 1},
    ],
    ids=["three", "five", "letter", "bad-id", "no-code", "extra"],
)
async def test_code_must_be_four_digits(anon_client, body):
    assert (await anon_client.post(API, json=body)).status_code == 422


def test_openapi_documents_the_error_codes():
    operation = app.openapi()["paths"][API]["post"]
    assert {"204", "401", "404", "422", "429"} <= set(operation["responses"])
