import pytest

from app.socket import events


@pytest.mark.asyncio
async def test_sync_queue_ignores_non_host(emitted, monkeypatch):
    async def get_host_room(sid):
        return None

    async def save_room(code, room):
        raise AssertionError("room should not be saved")

    monkeypatch.setattr(events, "_get_host_room", get_host_room)
    monkeypatch.setattr(events, "_save_room", save_room)

    await events.sync_queue("sid-1", {"queue": [{"videoId": "track-23456", "title": "Track 2"}]})

    assert emitted == []


@pytest.mark.asyncio
async def test_sync_queue_updates_room_and_emits(
    emitted, monkeypatch, room_factory
):
    track = {"videoId": "track-23456", "title": "Track 2"}
    room = room_factory(now_playing=None, queue=[])
    saved = {}

    async def get_host_room(sid):
        return room

    async def save_room(code, updated_room):
        saved["code"] = code
        saved["room"] = updated_room

    monkeypatch.setattr(events, "_get_host_room", get_host_room)
    monkeypatch.setattr(events, "_save_room", save_room)
    monkeypatch.setattr(events.time, "time", lambda: 1000.0)
    events.SID_ROOMS["sid-1"] = "123456"

    await events.sync_queue(
        "sid-1",
        {"queue": [track], "now_playing": track, "is_playing": True},
    )

    assert saved["code"] == "123456"
    assert saved["room"]["queue"] == [track]
    assert saved["room"]["now_playing"] == track
    assert saved["room"]["is_playing"] is True
    assert saved["room"]["start_time"] == 1000.0
    assert emitted[0]["event"] == "queue_synced"
    assert emitted[0]["room"] == "123456"
    assert emitted[0]["data"] == {
        "queue": [track],
        "now_playing": track,
        "is_playing": True,
        "elapsed_seconds": 0,
    }


@pytest.mark.asyncio
async def test_sync_playback_pause_freezes_elapsed(
    emitted, monkeypatch, room_factory
):
    track = {"videoId": "track-23456", "title": "Track 2"}
    room = room_factory(
        now_playing=track,
        start_time=1000.0,
        elapsed_before_pause=0,
        is_playing=True,
    )
    saved = {}

    async def get_host_room(sid):
        return room

    async def save_room(code, updated_room):
        saved["room"] = updated_room

    monkeypatch.setattr(events, "_get_host_room", get_host_room)
    monkeypatch.setattr(events, "_save_room", save_room)
    monkeypatch.setattr(events.time, "time", lambda: 1030.0)
    events.SID_ROOMS["sid-1"] = "123456"
    events.SID_USER["sid-1"] = "user-1"

    await events.sync_playback("sid-1", {"now_playing": track, "is_playing": False})

    assert saved["room"]["is_playing"] is False
    assert saved["room"]["elapsed_before_pause"] == 30
    assert emitted[0]["data"]["elapsed_seconds"] == 30
    assert emitted[0]["data"]["is_playing"] is False


@pytest.mark.asyncio
async def test_sync_playback_updates_room_and_emits(
    emitted, monkeypatch, room_factory
):
    track = {"videoId": "track-23456", "title": "Track 2"}
    room = room_factory()
    saved = {}

    async def get_host_room(sid):
        return room

    async def save_room(code, updated_room):
        saved["code"] = code
        saved["room"] = updated_room

    monkeypatch.setattr(events, "_get_host_room", get_host_room)
    monkeypatch.setattr(events, "_save_room", save_room)
    monkeypatch.setattr(events.time, "time", lambda: 2000.0)
    events.SID_ROOMS["sid-1"] = "123456"
    events.SID_USER["sid-1"] = "user-1"

    await events.sync_playback(
        "sid-1", {"now_playing": track, "is_playing": True}
    )

    assert saved["room"]["now_playing"] == track
    assert saved["room"]["is_playing"] is True
    assert saved["room"]["start_time"] == 2000.0
    assert emitted[0]["event"] == "playback_synced"
    assert emitted[0]["room"] == "123456"
    assert emitted[0]["data"] == {
        "code": "123456",
        "user_id": "user-1",
        "now_playing": track,
        "is_playing": True,
        "elapsed_seconds": 0,
    }


@pytest.mark.asyncio
async def test_sync_queue_rejects_invalid_payloads(emitted, monkeypatch, room_factory):
    room = room_factory()

    async def get_host_room(sid):
        return room

    async def fail_save(*args, **kwargs):
        raise AssertionError("should not save invalid payload")

    monkeypatch.setattr(events, "_get_host_room", get_host_room)
    monkeypatch.setattr(events, "_save_room", fail_save)
    events.SID_ROOMS["sid-1"] = "123456"

    await events.sync_queue("sid-1", "not-a-dict")
    await events.sync_queue("sid-1", {"queue": [{"videoId": "bad", "title": "X"}]})
    await events.sync_queue("sid-1", {"now_playing": {"videoId": "bad", "title": "X"}})
    assert emitted == []


@pytest.mark.asyncio
async def test_sync_playback_rejects_invalid_elapsed_and_non_dict(
    emitted, monkeypatch, room_factory
):
    room = room_factory()

    async def get_host_room(sid):
        return room

    async def fail_save(*args, **kwargs):
        raise AssertionError("should not save invalid payload")

    monkeypatch.setattr(events, "_get_host_room", get_host_room)
    monkeypatch.setattr(events, "_save_room", fail_save)
    events.SID_ROOMS["sid-1"] = "123456"
    events.SID_USER["sid-1"] = "user-1"

    await events.sync_playback("sid-1", None)
    await events.sync_playback("sid-1", {"elapsed_seconds": -5})
    await events.sync_playback("sid-1", {"elapsed_seconds": float("nan")})
    await events.sync_playback("sid-1", {"elapsed_seconds": True})
    await events.sync_playback("sid-1", {"now_playing": {"videoId": "bad", "title": "X"}})
    assert emitted == []
