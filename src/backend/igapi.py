"""인스타 확인 — Instagram 비공식 API 로 「그 멤버가 지금 라이브 중인가」 를 묻는다 (v5.0.0, 명세 docs/INSTA_LIVE_SPEC.md §3-1).

주의: Instagram 약관 위반 · 문서 없는 API 다. 바뀌면 이 모듈 상수만 고친다. 미검증 상수는 0단계 실측(scripts/ig_probe.py)으로 확정한다.
외부 호출(requests)은 여기 fetch_story 하나뿐이고, 판정(parse_broadcast)은 순수 함수다.

self-test: python -m src.backend.igapi
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone

import requests

# 미검증 — 0단계 실측 전 값. 바뀌면 이 상수만 고친다.
STORY_URL = "https://i.instagram.com/api/v1/feed/user/{uid}/story/"
APP_ID = "936619743392459"
UA = ("Instagram 300.0.0.0.0 Android (30/11; 420dpi; 1080x2220; samsung; SM-G973N; beyond1; exynos9820; "
      "en_US; 300000000)")

_AUTH_MARKERS = ("login_required", "checkpoint_required")


def load_session() -> dict | None:
    """env IG_SESSION_JSON(JSON: sessionid · csrftoken · ds_user_id) 파싱. 없거나 깨졌으면 None."""
    raw = os.environ.get("IG_SESSION_JSON", "").strip()
    if not raw:
        return None
    try:
        s = json.loads(raw)
    except (ValueError, TypeError):
        return None
    if not isinstance(s, dict) or not s.get("sessionid"):
        return None
    return s


def fetch_story(uid: str, session: dict, *, timeout: int = 10) -> tuple[str, dict | None]:
    """스토리 피드 1회 조회. 반환 ("ok", json) · ("auth", None) · ("error", None)."""
    cookies = {k: str(session[k]) for k in ("sessionid", "csrftoken", "ds_user_id") if session.get(k)}
    headers = {"User-Agent": UA, "X-IG-App-ID": APP_ID}
    try:
        r = requests.get(STORY_URL.format(uid=uid), cookies=cookies, headers=headers, timeout=timeout)
    except requests.RequestException:
        return "error", None
    if r.status_code in (401, 403):
        return "auth", None
    if r.status_code != 200:
        return "error", None
    try:
        js = r.json()
    except ValueError:
        return "error", None
    if not isinstance(js, dict):
        return "error", None
    if any(m in js for m in _AUTH_MARKERS):
        return "auth", None
    return "ok", js


def _iso(ts) -> str | None:
    """published_time (초 · 숫자 또는 숫자 문자열) → UTC ISO-Z. 못 읽으면 None."""
    try:
        return datetime.fromtimestamp(int(float(ts)), tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    except (TypeError, ValueError, OverflowError, OSError):
        return None


def parse_broadcast(js) -> dict | None:
    """(순수) 스토리 응답에서 진행 중 방송을 뽑는다. 방송 없음 · 끝남 · 중단 · 깨진 입력 → None.

    `interrupted` 는 문서에 의미가 없어 방송 없음과 같게 본다 (연속 2회 규칙이 일시 끊김을 흡수).
    """
    if not isinstance(js, dict):
        return None
    b = js.get("broadcast")
    if not isinstance(b, dict):
        arr = js.get("broadcasts")
        b = arr[0] if isinstance(arr, list) and arr and isinstance(arr[0], dict) else None
    if not b:
        return None
    status = b.get("broadcast_status")
    if status not in (None, "active"):
        return None
    if b.get("id") is None:
        return None
    return {
        "id": str(b.get("id")),
        "status": status or "active",
        "published_at": _iso(b.get("published_time")),
        "viewer_count": b.get("viewer_count"),
    }


if __name__ == "__main__":
    import sys

    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

    # parse_broadcast: active / stopped / 없음 / broadcasts 배열 / published_time 변환 / 깨진 입력
    _act = {"broadcast": {"id": 17912345678901234, "broadcast_status": "active",
                          "published_time": 1798430400, "viewer_count": 42}}
    _r = parse_broadcast(_act)
    assert _r == {"id": "17912345678901234", "status": "active",
                  "published_at": "2026-12-28T04:00:00Z", "viewer_count": 42}, _r
    print("  active → id · status · published_at(초→ISO) · viewer_count")

    _r = parse_broadcast({"broadcast": {"id": 1, "broadcast_status": "active"}})
    assert _r["published_at"] is None and _r["viewer_count"] is None
    assert parse_broadcast({"broadcast": {"id": 1}})["status"] == "active"   # status 없음 = active
    print("  status 없음 → active · published_time 없음 → None")

    for _st in ("stopped", "hard_stop", "interrupted"):
        assert parse_broadcast({"broadcast": {"id": 2, "broadcast_status": _st}}) is None, _st
    print("  stopped · hard_stop · interrupted → None")

    assert parse_broadcast({}) is None
    assert parse_broadcast({"broadcast": None}) is None
    assert parse_broadcast({"reel": {}, "broadcasts": []}) is None
    print("  broadcast 없음 · 빈 응답 → None")

    _arr = {"broadcasts": [{"id": 3, "broadcast_status": "active", "published_time": "1798430400"}]}
    _r = parse_broadcast(_arr)
    assert _r and _r["id"] == "3" and _r["published_at"] == "2026-12-28T04:00:00Z", _r
    assert parse_broadcast({"broadcasts": [{"id": 4, "broadcast_status": "stopped"}]}) is None
    print("  broadcasts 배열 첫 항목 · 문자열 published_time")

    for _bad in (None, "x", [], 5, {"broadcast": "str"}, {"broadcast": {"broadcast_status": "active"}},
                 {"broadcasts": "x"}):
        assert parse_broadcast(_bad) is None, _bad
    print("  깨진 입력 → None (예외 없음)")

    # load_session: 없음 · 깨짐 · 정상
    _old = os.environ.get("IG_SESSION_JSON")
    try:
        os.environ.pop("IG_SESSION_JSON", None)
        assert load_session() is None
        os.environ["IG_SESSION_JSON"] = "{깨진"
        assert load_session() is None
        os.environ["IG_SESSION_JSON"] = json.dumps({"sessionid": "s", "csrftoken": "c", "ds_user_id": "1"})
        assert load_session()["sessionid"] == "s"
    finally:
        if _old is None:
            os.environ.pop("IG_SESSION_JSON", None)
        else:
            os.environ["IG_SESSION_JSON"] = _old
    print("  load_session: 없음 · 깨진 JSON → None, 정상 → dict")

    print("\nSUCCESS: igapi self-test 통과")
