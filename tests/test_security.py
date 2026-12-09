import copy
import os
os.environ.setdefault("ARK_API_KEY", "offline-test")
os.environ.setdefault("TOS_ENDPOINT", "https://example.org")
from fastapi.testclient import TestClient
from aiday_demo import server
from aiday_demo.tos_store import TOSStore
from tos import ACLType


def clients(monkeypatch):
    states = {}
    monkeypatch.setattr(server.task_manager, "_save", lambda s, **kw: states.update({s["task_id"]: copy.deepcopy(s)}))
    monkeypatch.setattr(server.task_manager, "load", lambda t: copy.deepcopy(states.get(t)))
    monkeypatch.setattr(server.task_manager, "maybe_resume", lambda s: None)
    return TestClient(server.app), TestClient(server.app), states


def test_separate_owners_cannot_read_or_submit(monkeypatch):
    a, b, states = clients(monkeypatch)
    tid = a.post("/api/task").json()["task_id"]
    assert states[tid]["owner"]
    assert a.get(f"/api/task/{tid}").status_code == 200
    assert b.get(f"/api/task/{tid}").status_code == 404
    response = b.post(f"/api/task/{tid}/generate", data={"gender": "male"},
        files={"image": ("test.png", b"offline", "image/png")})
    assert response.status_code == 404
    assert b.get(f"/api/task/{tid}/media").status_code == 404


def test_password_is_not_cookie_and_tampering_fails(monkeypatch):
    a, _, _ = clients(monkeypatch)
    monkeypatch.setattr(server.access, "password", "offline-password")
    assert a.post("/api/task").status_code == 401
    r = a.post("/api/auth", data={"password": "offline-password"})
    assert r.status_code == 200
    assert "offline-password" not in r.headers["set-cookie"]
    a.cookies.set(server.access.cookie_name, "forged")
    assert a.post("/api/task").status_code == 401


def test_origin_and_legacy_ownerless_task(monkeypatch):
    a, _, states = clients(monkeypatch)
    assert a.post("/api/task", headers={"Origin": "https://attacker.example"}).status_code == 403
    states["legacy"] = {"task_id": "legacy", "status": "succeeded"}
    assert a.get("/api/task/legacy").status_code == 404


def test_uploads_are_private():
    store = object.__new__(TOSStore)
    store._bucket = "offline"
    calls = []
    class Client:
        def put_object(self, *args, **kwargs):
            calls.append(kwargs)
    store._client = Client()
    assert store.put_bytes("tasks/x/video.mp4", b"offline") == "tasks/x/video.mp4"
    store.put_json("tasks/x/state.json", {})
    assert all(c["acl"] == ACLType.ACL_Private for c in calls)


def test_success_state_does_not_persist_provider_signatures(monkeypatch):
    from aiday_demo import task_manager as module
    from types import SimpleNamespace
    a, _, states = clients(monkeypatch)
    tid = a.post("/api/task").json()["task_id"]
    state = states[tid]
    state.update(portrait_key=f"tasks/{tid}/portrait.png", gender="male")
    signed = "https://example.org/video?X-Tos-Signature=" + "a" * 32
    portrait_urls = []
    monkeypatch.setattr(module.tos_store, "signed_url", lambda *args: signed)
    monkeypatch.setattr(module.asset_library, "create_asset_group", lambda **kw: "offline-group")
    monkeypatch.setattr(module.asset_library, "create_asset",
        lambda **kw: portrait_urls.append(kw["image_url"]) or "offline-asset")
    monkeypatch.setattr(module.asset_library, "get_asset", lambda *args: {"Status": "Active"})
    monkeypatch.setattr(module.video_client, "create_task", lambda **kw: "offline-task")
    monkeypatch.setattr(module.video_client, "get_task",
        lambda *args: SimpleNamespace(status="succeeded", content={"video_url": signed}))
    monkeypatch.setattr(module.tos_store, "upload_from_url", lambda key, *args, **kw: key)
    monkeypatch.setattr(module.tos_store, "verify_readable", lambda *args: True)
    server.task_manager._run_steps(state)
    assert portrait_urls == [signed]
    assert states[tid]["status"] == "succeeded"
    assert states[tid]["video_key"] == f"tasks/{tid}/video.mp4"
    assert "X-Tos-Signature" not in str(states[tid])
    response = a.get(f"/api/task/{tid}").json()
    assert response["video_url"] == f"/api/task/{tid}/media"
