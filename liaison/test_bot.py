from __future__ import annotations

import uuid

import json
import sys
from pathlib import Path

import httpx
import jwt
import pytest
import respx
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ed25519

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bot import LiaisonMetrics, LiaisonService, StateStore


VALID_EVENT = {
    "id": "1314000000000000001",
    "guild_id": "1314000000000000100",
    "channel_id": "1314000000000000200",
    "content": "!diag",
    "author": {"id": "999000000000000001", "username": "kei_dev", "bot": False},
}


@pytest.fixture()
def harness(tmp_path: Path):
    priv = ed25519.Ed25519PrivateKey.generate()
    priv_pem = priv.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
    pub_pem = priv.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    links = {
        "999000000000000001": {
            "platform_sub": "urn:quantum-platform:user:ec016590-10b1-44b9-85ca-bbf1efbc3a41",
            "tenant": "nyameko",
            "scopes": ["admin:diagnostics"],
        }
    }
    db_file = tmp_path / "liaison.db"
    metrics = LiaisonMetrics()
    store = StateStore(db_file)
    svc = LiaisonService(
        links=links,
        store=store,
        private_key_pem=priv_pem,
        acp_base_url="http://acp.test",
        metrics=metrics,
        max_retries=1,
        retry_backoff_s=0.01,
        poll_interval_s=0.01,
        poll_timeout_s=1.0,
    )
    return svc, store, metrics, pub_pem, db_file, links, priv_pem


@respx.mock
def test_1_valid_envelope_and_jwt(harness):
    svc, store, _, pub_pem, *_ = harness
    post_route = respx.post("http://acp.test/v1/admin/tasks").mock(
        return_value=httpx.Response(201, json={"id": "task-101", "status": "queued"})
    )
    respx.get("http://acp.test/v1/admin/tasks/task-101").mock(
        return_value=httpx.Response(
            200,
            json={
                "id": "task-101",
                "status": "completed",
                "evidence": {"ready_pods": 1},
                "runs": [{"id": "run-201", "status": "completed", "explanation": "Pods are Ready.", "model_latency_ms": 350}],
            },
        )
    )

    res = svc.handle_event(VALID_EVENT)
    assert res["is_error"] is False
    assert res["task_id"] == "task-101"
    assert "Pods are Ready." in res["message"]

    req = post_route.calls[0].request
    assert req.headers["Idempotency-Key"] == str(uuid.uuid5(uuid.NAMESPACE_URL, "discord:1314000000000000100:1314000000000000200:1314000000000000001"))
    claims = jwt.decode(req.headers["Authorization"].removeprefix("Bearer "), pub_pem, algorithms=["EdDSA"], audience="agent-control-plane")
    assert claims["iss"] == "quantum-platform"
    assert claims["sub"] == "urn:quantum-platform:user:ec016590-10b1-44b9-85ca-bbf1efbc3a41"
    assert store.get("1314000000000000001")["acp_task_id"] == "task-101"


def test_2_malformed_payload(harness):
    svc, _, metrics, *_ = harness
    res = svc.handle_event({"id": "1314000000000000002", "content": "!diag"})
    assert res["is_error"] is True
    assert res["status"] == "malformed_event"
    assert metrics.adapter_errors.labels(reason="malformed")._value.get() == 1.0


@respx.mock
def test_3_duplicate_event_suppressed(harness):
    svc, _, metrics, *_ = harness
    post_route = respx.post("http://acp.test/v1/admin/tasks").mock(
        return_value=httpx.Response(201, json={"id": "task-101", "status": "completed", "explanation": "Healthy."})
    )
    respx.get("http://acp.test/v1/admin/tasks/task-101").mock(
        return_value=httpx.Response(200, json={"id": "task-101", "status": "completed", "explanation": "Healthy."})
    )

    first = svc.handle_event(VALID_EVENT)
    second = svc.handle_event(VALID_EVENT)
    assert post_route.call_count == 1
    assert first["task_id"] == second["task_id"] == "task-101"
    assert second["suppressed_duplicate"] is True
    assert metrics.duplicate_suppressed._value.get() == 1.0


@respx.mock
def test_4_unlinked_identity_denied(harness):
    svc, _, metrics, *_ = harness
    post_route = respx.post("http://acp.test/v1/admin/tasks").mock(return_value=httpx.Response(201, json={"id": "nope"}))
    unlinked = {**VALID_EVENT, "id": "1314000000000000003", "author": {"id": "888000000000000999", "username": "kei_dev", "bot": False}}

    res = svc.handle_event(unlinked)
    assert res["is_error"] is True
    assert res["status"] == "unauthorised"
    assert post_route.call_count == 0
    assert metrics.unauthorised_requests._value.get() == 1.0


@respx.mock
def test_5_authorised_command_mapping(harness):
    svc, *_ = harness
    post_route = respx.post("http://acp.test/v1/admin/tasks").mock(
        return_value=httpx.Response(201, json={"id": "task-505", "status": "completed"})
    )
    respx.get("http://acp.test/v1/admin/tasks/task-505").mock(
        return_value=httpx.Response(200, json={"id": "task-505", "status": "completed"})
    )

    mention_event = {**VALID_EVENT, "id": "1314000000000000004", "content": "<@1578585684548259872> diag"}
    res = svc.handle_event(mention_event)
    assert res["is_error"] is False
    assert json.loads(post_route.calls[0].request.content) == {"diagnostic": "quantum-platform-pod-readiness"}


@respx.mock
def test_6_acp_unavailable(harness):
    svc, store, metrics, *_ = harness
    respx.post("http://acp.test/v1/admin/tasks").mock(return_value=httpx.Response(503, json={"detail": "down"}))

    res = svc.handle_event(VALID_EVENT)
    assert res["is_error"] is True
    assert res["status"] == "acp_unavailable"
    assert metrics.adapter_retries._value.get() == 1.0
    assert store.get("1314000000000000001")["status"] == "acp_unavailable"


@respx.mock
def test_7_persistence_across_restart(harness):
    svc, _, _, _, db_file, links, priv_pem = harness
    respx.post("http://acp.test/v1/admin/tasks").mock(
        return_value=httpx.Response(201, json={"id": "task-777", "status": "completed"})
    )
    respx.get("http://acp.test/v1/admin/tasks/task-777").mock(
        return_value=httpx.Response(200, json={"id": "task-777", "status": "completed"})
    )

    svc.handle_event(VALID_EVENT)

    restarted = LiaisonService(
        links=links,
        store=StateStore(db_file),
        private_key_pem=priv_pem,
        acp_base_url="http://acp.test",
        metrics=LiaisonMetrics(),
    )
    replay = restarted.handle_event(VALID_EVENT)
    assert replay["suppressed_duplicate"] is True
    assert replay["task_id"] == "task-777"
