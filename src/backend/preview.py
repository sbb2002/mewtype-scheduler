"""
Preview items schema (v3) — 순수 모듈 (네트워크·파일·시계 금지, now_iso 인자).

v2 schedule.json 을 대체. state ∈ {announced, upcoming, watching, live, end}.
none = 파일에서 삭제(반환 안 함). 각 아이템의 생애: announced → (upcoming) → (watching) → live ↔ end → none.
"""

import hashlib
import json
from datetime import datetime, timedelta, timezone


def default_preview() -> dict:
    """
    Create a default empty preview structure.

    Returns:
        {"generated_at": None, "channel_order": [...], "channels": {}, "items": []}
    """
    return {
        "generated_at": None,
        "channel_order": [],
        "channels": {},
        "items": [],
    }


def new_id(channel_key: str, first_seen_iso: str, salt: str = "") -> str:
    """
    Generate a stable item ID from channel_key and first_seen timestamp.

    ID format: "pv_" + first 8 hex chars of sha1(f"{channel_key}|{first_seen}[|{salt}]").

    (v4a) salt — 같은 tick 에 같은 채널에서 여러 항목이 처음 발견되면 first_seen 이 같아
    id 가 겹쳤다(콜드 스타트 실측: 아라레 3건이 한 id). id 로 대상을 찾는 관리 수정·삭제가
    첫 항목에 잘못 적용되므로, make_item 이 video_id·url·scheduled_start·title 중 처음 있는
    값을 salt 로 섞는다. salt 가 비면 예전 방식과 같은 값.

    Args:
        channel_key: e.g., "arale"
        first_seen_iso: UTC ISO timestamp, e.g., "2026-08-30T12:00:00Z"
        salt: 항목 구분값 (없으면 "")

    Returns:
        ID like "pv_a1b2c3d4"
    """
    source = f"{channel_key}|{first_seen_iso}" + (f"|{salt}" if salt else "")
    hash_obj = hashlib.sha1(source.encode("utf-8"))
    return "pv_" + hash_obj.hexdigest()[:8]


def _id_salt(fields: dict) -> str:
    """new_id 의 salt — 항목을 구분하는 첫 번째 값(video_id → url → scheduled_start → title)."""
    for k in ("video_id", "url", "scheduled_start", "title"):
        if fields.get(k):
            return str(fields[k])
    return ""


def ensure_unique_ids(items: list[dict]) -> list[dict]:
    """(v4a) 같은 id 가 둘 이상이면 앞의 것만 id 를 유지하고 뒤의 것은 salt 로 새 id 를 준다.

    salt 도입 전에 만들어진(또는 salt 까지 같은) 중복 id 를 정리하는 용도. 새 id 는 다음 tick
    부터 video_id 매칭으로 그대로 이어진다. 입력은 수정하지 않는다.
    """
    seen: set = set()
    out = []
    for it in items:
        iid = it.get("id")
        if iid and iid in seen:
            base = f"{_id_salt(it)}|{len(out)}"
            n = 0
            nid = new_id(it.get("channel_key", ""), it.get("first_seen", ""), base)
            while nid in seen:
                n += 1
                nid = new_id(it.get("channel_key", ""), it.get("first_seen", ""), f"{base}|{n}")
            it = dict(it, id=nid)
            iid = nid
        if iid:
            seen.add(iid)
        out.append(it)
    return out


def make_item(
    *,
    channel_key: str,
    state: str,
    source: str,
    now_iso: str,
    **fields
) -> dict:
    """
    Create a new preview item with defaults and user-provided fields.

    Args:
        channel_key: e.g., "arale"
        state: One of announced|upcoming|watching|live|end
        source: One of x-relay|personal|yt-notif|api|manual
        now_iso: Current time in UTC ISO format
        **fields: Optional fields (title, url, video_id, scheduled_start, etc.)
                 Missing fields get schema defaults.

    Returns:
        Item dict following preview.json contract
    """
    # 필수 필드 — now_iso 로 초기화
    item = {
        "id": new_id(channel_key, fields.get("first_seen", now_iso), _id_salt(fields)),
        "state": state,
        "state_since": now_iso,
        "channel_key": channel_key,
        "source": source,
        "first_seen": fields.get("first_seen", now_iso),
        "last_updated": now_iso,
    }

    # 선택 필드 — 스키마 기본값 적용
    item["collab_with"] = fields.get("collab_with")
    item["host"] = fields.get("host")
    item["kind"] = fields.get("kind")
    item["membership"] = fields.get("membership", False)
    item["is_premiere"] = fields.get("is_premiere", False)
    item["title"] = fields.get("title")
    item["title_ko"] = fields.get("title_ko")
    item["needs_tl"] = fields.get("needs_tl", bool(fields.get("title")) and not fields.get("title_ko"))
    item["url"] = fields.get("url")
    item["platform"] = fields.get("platform")   # (v4.11.23) 플랫폼 예고 — instagram 등, 없으면 None (계약 A)
    item["video_id"] = fields.get("video_id")
    item["thumbnail"] = fields.get("thumbnail")
    item["scheduled_start"] = fields.get("scheduled_start")
    item["time_tbd"] = fields.get("time_tbd", False)
    item["actual_start"] = fields.get("actual_start")
    item["concurrent_viewers"] = fields.get("concurrent_viewers")
    item["info_source"] = fields.get("info_source", source)
    item["info_at"] = fields.get("info_at")
    item["api_start_seen"] = fields.get("api_start_seen")
    item["assumed_live"] = fields.get("assumed_live", False)

    # expires_at 계산 (명세 0.1)
    expires_at = fields.get("expires_at")
    if expires_at is None:
        expires_at = _calculate_expires_at(
            fields.get("scheduled_start"),
            fields.get("time_tbd", False),
            fields.get("membership", False),
        )
    item["expires_at"] = expires_at

    return item


def _calculate_expires_at(scheduled_start: str | None, time_tbd: bool, membership: bool) -> str | None:
    """
    Calculate expires_at based on scheduled_start, time_tbd, and membership.

    Rules (명세 0.1):
    - 공개: scheduled_start + 3h
    - membership: scheduled_start + 5h
    - time_tbd: 그날 JST 자정 (00:00 JST = 15:00 UTC 이전날)
    - 시각 없으면 None

    Args:
        scheduled_start: UTC ISO or None
        time_tbd: Whether scheduled_start is date-only
        membership: Whether this is membership-only

    Returns:
        Expiry time in UTC ISO or None
    """
    if not scheduled_start:
        return None

    try:
        dt = datetime.fromisoformat(scheduled_start.replace("Z", "+00:00"))
    except (ValueError, AttributeError):
        return None

    if time_tbd:
        # time_tbd 아이템은 "그 날짜" 끝까지 살아야 한다 → 예정일의 다음 JST 자정에 만료.
        # (placeholder scheduled_start = "<date>T00:00:00Z" → JST 로는 그날 09:00,
        #  여기에 하루를 더해 자정으로 내리면 그 날짜의 끝 = 다음 JST 00:00.)
        jst_tz = timezone(timedelta(hours=9))
        dt_jst = dt.astimezone(jst_tz)
        next_midnight_jst = (dt_jst + timedelta(days=1)).replace(
            hour=0, minute=0, second=0, microsecond=0
        )
        return next_midnight_jst.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    # 공개 또는 회원전용 기반 TTL
    ttl_hours = 5 if membership else 3
    expires = dt + timedelta(hours=ttl_hours)
    return expires.strftime("%Y-%m-%dT%H:%M:%SZ")


def _is_channel_page(url: str | None) -> bool:
    """(v4a) 유튜브 채널 페이지 url(`/@handle` · `/channel/` 등)인가 — 영상 없는 예고의 자리표시."""
    u = (url or "").lower()
    return "youtube.com/" in u and any(p in u for p in ("youtube.com/@", "youtube.com/channel/", "youtube.com/c/",
                                                        "youtube.com/user/"))


def _jst_day(item: dict) -> str | None:
    """(v4a) scheduled_start 의 JST 날짜(YYYY-MM-DD). 시각 미정 자리표시 `<날짜>T00:00:00Z` 도 그 날짜가 나온다(JST 09:00)."""
    ss = item.get("scheduled_start")
    if not ss:
        return None
    try:
        dt = datetime.fromisoformat(ss.replace("Z", "+00:00"))
    except (ValueError, AttributeError):
        return None
    return dt.astimezone(timezone(timedelta(hours=9))).strftime("%Y-%m-%d")


def match_item(
    items: list[dict],
    inc: dict,
    *,
    superscede_sec: int = 45 * 60,
) -> dict | None:
    """
    Find an existing item that matches the incoming item by:
    - Same channel_key
    - AND (video_id match OR url match OR scheduled_start within ±superscede_sec)
    - (v4a) url 매칭에서 채널 페이지 url(영상 없는 예고의 자리표시)은 뺀다. 대신 한쪽이 시각 미정(time_tbd)이면
      JST 날짜가 같을 때 같은 방송으로 본다(서로 다른 video_id 끼리는 제외).

    An item that has transitioned to "end" → "out" (archived, v4a D7 — 구 "none") will not match
    because it's already removed from items list (caller responsibility).

    Args:
        items: List of current preview items
        inc: Incoming item to match against
        superscede_sec: Time window for scheduled_start proximity (default 45min).
            (v3.8.10) 4h → 45분. 그룹 공식 채널 방송은 channel_key=channel_order[0](arale)로
            저장되므로, 그 앞뒤 4h 안에 잡힌 아라레 개인 방송 예고가 그룹 항목과 "같은 방송"으로
            매칭돼 흡수·유실됐다(2026-09-25 19:30 그룹 DAY2 ↔ 아라레 22:30). 실측(09-01~09-25,
            종료 라이브 47건): 같은 채널 종료→다음 시작 최소 6.7h, 라이브 최단 14.6분.

    Returns:
        Matching item dict or None
    """
    inc_channel = inc.get("channel_key")
    inc_video_id = inc.get("video_id")
    inc_url = inc.get("url")
    inc_ss = inc.get("scheduled_start")

    for item in items:
        if item.get("channel_key") != inc_channel:
            continue

        # video_id 매칭
        if inc_video_id and item.get("video_id") == inc_video_id:
            return item

        # url 매칭 — (v4a) 채널 페이지 url 은 빼고. 영상 없는 개인 · 수동 예고의 url 은 채널 페이지 자리표시라 같은 멤버의
        # 모든 예고가 같은 값이다 — 날짜가 달라도 두 예고가 한 건으로 합쳐지고 한쪽 시각이 사라졌다(2026-09-30 재현)
        if inc_url and not _is_channel_page(inc_url) and item.get("url") == inc_url:
            return item

        # (v4a) 한쪽이 시각 미정(time_tbd)이면 JST 날짜가 같을 때 같은 방송 — 위 url 자리표시 매칭이 우연히 맡던 일
        # (「10/11 配信」 뒤 「10/11 21:00〜」 가 같은 카드를 채우던 것)을 날짜 기준으로 대신한다. 서로 다른 영상이면 제외
        if ((inc.get("time_tbd") or item.get("time_tbd"))
                and not (inc_video_id and item.get("video_id"))
                and _jst_day(inc) and _jst_day(inc) == _jst_day(item)):
            return item

        # scheduled_start 시각근접 (±superscede_sec)
        if inc_ss and item.get("scheduled_start"):
            try:
                inc_dt = datetime.fromisoformat(inc_ss.replace("Z", "+00:00"))
                item_dt = datetime.fromisoformat(
                    item["scheduled_start"].replace("Z", "+00:00")
                )
                diff_sec = abs((inc_dt - item_dt).total_seconds())
                if diff_sec <= superscede_sec:
                    return item
            except (ValueError, AttributeError):
                pass

    return None


def sort_items(items: list[dict]) -> list[dict]:
    """
    Sort items by state priority → scheduled_start asc (None last) → id.

    State priority: live > watching > upcoming > announced

    Args:
        items: List of preview items

    Returns:
        Sorted list
    """
    state_priority = {"live": 0, "watching": 1, "upcoming": 2, "announced": 3}

    def sort_key(item):
        state = item.get("state", "announced")
        priority = state_priority.get(state, 99)
        ss = item.get("scheduled_start")
        item_id = item.get("id", "")
        # (priority, is_ss_none, ss_value, id)
        return (priority, ss is None, ss or "", item_id)

    return sorted(items, key=sort_key)


def promote_state(item: dict) -> str:
    """
    Determine whether item should be promoted to "upcoming" or stay "announced".

    Rules (v4a D14):
    - "upcoming" = video_id(영상 URL) && scheduled_start(날짜) && title
      (구 v3: + !time_tbd + thumbnail. 썸네일은 videos.list 에서만 오고(D15) 판정에 쓰지 않는다)
    - Otherwise = "announced"

    Args:
        item: Item dict

    Returns:
        "announced" or "upcoming"
    """
    has_ss = bool(item.get("scheduled_start"))
    has_title = bool(item.get("title"))
    has_video_id = bool(item.get("video_id"))

    if has_ss and has_title and has_video_id:
        return "upcoming"

    return "announced"


def set_state(item: dict, new_state: str, now_iso: str) -> dict:
    """
    Create a copy of item with state changed.

    Updates: state, state_since, last_updated

    Args:
        item: Original item dict
        new_state: New state value
        now_iso: Current time in UTC ISO

    Returns:
        Modified copy of item
    """
    result = dict(item)
    result["state"] = new_state
    result["state_since"] = now_iso
    result["last_updated"] = now_iso
    return result


# (v4.7.2) 자동 수정 권한 `auto_edit` — 예정 시각 · 취소(삭제)에만 적용. 상태 전이 · 제목 · 썸네일은 그대로.
#   x_yt = X&YT (트윗 + YouTube 예약 시각 변화로 자동 수정, 기본)
#   yt   = YT 만 (트윗으로는 시각을 안 고침 · 이 예고에 Groq 판정 안 함)
#   manual = 수동 (시각 자동 수정 전부 끔 · Groq 판정 안 함)
AUTO_EDIT_LEVELS = ("manual", "yt", "x_yt")
AUTO_EDIT_DEFAULT = "x_yt"
# 수집(API 재구성)이 scheduled_start 를 바로 덮지 않는 출처 — 사람/트윗이 정한 시각.
# API 쪽 실제 변화는 xtweet.apply_overrides 가 반영한다.
PROTECTED_TIME_SOURCES = ("personal", "x-relay", "manual")


def auto_edit_level(item: dict) -> str:
    """항목의 자동 수정 권한. 필드가 없거나 모르는 값이면 기본값 x_yt."""
    v = (item or {}).get("auto_edit")
    return v if v in AUTO_EDIT_LEVELS else AUTO_EDIT_DEFAULT


def allows_tweet_edit(item: dict) -> bool:
    """트윗(변경 · 취소 글, 예고 글)으로 시각 · 취소를 고칠 수 있는가 — X&YT 만."""
    return auto_edit_level(item) == "x_yt"


def allows_api_time(item: dict) -> bool:
    """YouTube 예약 시각 변화를 따라갈 수 있는가 — YT · X&YT."""
    return auto_edit_level(item) in ("yt", "x_yt")


# ── (v4.11.14) 취소된 예고 ─────────────────────────────────────────────────
# 방송 취소를 감지하면 예고를 바로 내리지 않고 `cancelled` 를 붙여 그날 끝(KST 04:00)까지 남긴다.
# cancelled = {"at": 취소 처리 시각 UTC ISO, "by": "tweet"|"admin", "tweet_id": str|None, "tweet_url": str|None}
# 붙은 항목은 수집(API · FSM · 재등록 차단)이 상태를 바꾸지 않고, cancel_until 이 지나면 아카이브로 옮긴다.

_KST = timezone(timedelta(hours=9))
DAY_EDGE_HOUR_KST = 4   # 프론트 「오늘」 구간 경계(timetable.js 와 같은 04:00)


def day_end(iso: str | None) -> str | None:
    """(v4.11.23) iso 가 속한 「하루」(KST 04:00 ~ 다음 04:00)의 끝(UTC ISO). 파싱 실패 · None → None."""
    if not iso:
        return None
    try:
        dt = datetime.fromisoformat(iso.replace("Z", "+00:00")).astimezone(_KST)
    except (ValueError, AttributeError):
        return None
    day = (dt - timedelta(hours=DAY_EDGE_HOUR_KST)).date()
    end = datetime(day.year, day.month, day.day, DAY_EDGE_HOUR_KST, tzinfo=_KST) + timedelta(days=1)
    return end.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def cancel_until(item: dict) -> str | None:
    """취소된 예고를 남겨 둘 마지막 시각(UTC ISO) — 예정 시각(없으면 취소 시각)이 속한 「하루」(KST 04:00 ~ 다음 04:00)의 끝."""
    base = item.get("scheduled_start") or ((item.get("cancelled") or {}).get("at"))
    return day_end(base)


# (v4.11.23) 플랫폼 예고(인스타 라이브 등 — YouTube 가 아닌 곳)는 시작 · 종료 신호가 없어 예고만 남기고
# 그날 KST 03:50 에 내린다. 04:00 날짜 경계 앞 10분 — light 틱(10분 간격)이 04:00 전에 확실히 내리려고.
PLATFORM_END_LEAD_SEC = 10 * 60


def platform_until(item: dict) -> str | None:
    """(v4.11.23) 플랫폼 예고를 내릴 시각(UTC ISO) = 예정 시각이 속한 하루의 끝 − 10분(KST 03:50)."""
    end = day_end(item.get("scheduled_start"))
    if not end:
        return None
    dt = datetime.fromisoformat(end.replace("Z", "+00:00")) - timedelta(seconds=PLATFORM_END_LEAD_SEC)
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def hold_until(item: dict) -> str | None:
    """(v4.11.23) URL 없는 예고를 남겨 둘 마지막 시각(UTC ISO). 늦게 시작한 같은 멤버 영상이 흡수할 수 있는 기한.
    플랫폼 예고 = platform_until, 그 밖 = 예정 시각이 속한 하루의 끝(KST 04:00).
    예정 시각이 없거나 time_tbd 면 None — 이 경우 기존 TTL(expires_at) 규칙을 그대로 쓴다."""
    if not item.get("scheduled_start") or item.get("time_tbd"):
        return None
    if item.get("platform"):
        return platform_until(item)
    return day_end(item.get("scheduled_start"))


def cancel_expired(item: dict, now_iso: str) -> bool:
    """취소된 예고가 남겨 둘 시간을 넘겼나. 시각을 모르면 True(남겨 둘 근거가 없다)."""
    until = cancel_until(item)
    if not until:
        return True
    return now_iso >= until


def mark_end(item: dict, now_iso: str, api_end=None) -> dict:
    """(v4.11.16) 방송이 끝난 시각 `actual_end` 를 붙인다 — 프론트가 방송 길이를 잴 때 쓴다(SPEC 계약 A).
    end · out 이면 YouTube actualEndTime(api_end) → 이미 있는 값 → 지금 순으로. 다시 live 가 되면 지운다.
    전엔 이 값이 없어 프론트가 「end 로 바꾼 시각(state_since)」 · 「보관 시각(archived_at, end 창 30분 뒤)」으로 재서 길게 보였다."""
    st = item.get("state")
    if st in ("end", "out") and item.get("actual_start"):   # 시작을 모르는 예고(방송 안 됨)엔 붙이지 않는다
        end = api_end or item.get("actual_end") or now_iso
        if item.get("actual_end") != end:
            item = dict(item)
            item["actual_end"] = end
    elif st == "live" and item.get("actual_end"):
        item = dict(item)
        item.pop("actual_end", None)
    return item


def to_archive_record(item: dict, now_iso: str) -> dict:
    """
    Convert an item to an archive record.

    Adds archived_at, preserves state (for auditing).

    Args:
        item: Item dict from preview.json
        now_iso: Current time in UTC ISO

    Returns:
        Archive record dict (intended for preview_archive.json)
    """
    record = dict(item)
    record["archived_at"] = now_iso
    return record


if __name__ == "__main__":
    # Self-test: match_item, sort_items, promote_state, new_id
    now = "2026-09-09T12:00:00Z"

    # Test 1: new_id 안정성
    id1 = new_id("arale", "2026-09-08T09:00:00Z")
    id2 = new_id("arale", "2026-09-08T09:00:00Z")
    assert id1 == id2, "new_id 재현성 실패"
    assert id1.startswith("pv_") and len(id1) == 11, "new_id 형식 실패"
    print(f"✓ new_id 안정성: {id1}")

    # Test (v4.11.14): 취소된 예고 보존 기한 = 예정 시각이 속한 하루(KST 04:00 경계)의 끝
    _c = {"scheduled_start": "2026-11-15T13:00:00Z", "cancelled": {"at": "2026-11-15T09:22:06Z"}}  # 11/15 22:00 KST
    assert cancel_until(_c) == "2026-11-15T19:00:00Z", cancel_until(_c)                          # → 11/16 04:00 KST
    _c2 = {"scheduled_start": "2026-11-15T17:30:00Z"}                                             # 11/16 02:30 KST = 11/15 의 하루
    assert cancel_until(_c2) == "2026-11-15T19:00:00Z", cancel_until(_c2)
    _c3 = {"scheduled_start": "2026-11-15T19:30:00Z"}                                             # 11/16 04:30 KST = 11/16 의 하루
    assert cancel_until(_c3) == "2026-11-16T19:00:00Z", cancel_until(_c3)
    assert cancel_until({"cancelled": {"at": "2026-11-15T09:22:06Z"}}) == "2026-11-15T19:00:00Z"   # 시각 없으면 취소 시각 기준
    assert not cancel_expired(_c, "2026-11-15T18:59:59Z") and cancel_expired(_c, "2026-11-15T19:00:00Z")
    assert cancel_expired({}, now)
    print("✓ (v4.11.14) cancel_until · cancel_expired")

    # Test (v4.11.23): day_end · platform_until · hold_until
    assert day_end("2026-12-02T21:30:00Z") == "2026-12-03T19:00:00Z"       # KST 12-03 06:30 → 12-04 04:00
    assert day_end("2026-12-02T18:30:00Z") == "2026-12-02T19:00:00Z"       # KST 12-03 03:30 → 12-03 04:00
    assert day_end(None) is None and day_end("not-a-date") is None
    assert platform_until({"scheduled_start": "2026-11-28T14:00:00Z", "platform": "instagram"}) == "2026-11-28T18:50:00Z"  # KST 11-29 03:50
    assert hold_until({"scheduled_start": "2026-12-02T21:30:00Z"}) == "2026-12-03T19:00:00Z"
    assert hold_until({"scheduled_start": "2026-11-28T14:00:00Z", "platform": "instagram"}) == "2026-11-28T18:50:00Z"
    assert hold_until({"scheduled_start": "2026-12-02T21:30:00Z", "time_tbd": True}) is None
    assert hold_until({"scheduled_start": None}) is None
    print("✓ (v4.11.23) day_end · platform_until · hold_until")

    # Test 1b: (v4a) 같은 tick·같은 채널 두 영상 → id 다름 / ensure_unique_ids
    a = make_item(channel_key="arale", state="upcoming", source="api", now_iso=now, video_id="V1")
    b = make_item(channel_key="arale", state="upcoming", source="api", now_iso=now, video_id="V2")
    assert a["id"] != b["id"], "같은 first_seen 이라도 video_id 가 다르면 id 가 달라야 함"
    dup = [dict(a), dict(b, id=a["id"]), dict(b, id=a["id"], video_id="V3")]
    fixed = ensure_unique_ids(dup)
    assert fixed[0]["id"] == a["id"], "앞 항목 id 유지"
    assert len({x["id"] for x in fixed}) == 3, "중복 id 정리 실패"
    assert dup[1]["id"] == a["id"], "입력 수정됨"
    assert ensure_unique_ids(fixed) == fixed, "이미 고유하면 그대로"
    print("✓ (v4a) id salt · ensure_unique_ids")

    # Test 2: match_item — video_id 매칭
    items = [
        {
            "id": "pv_aaa1",
            "channel_key": "arale",
            "video_id": "abc123",
            "url": "https://youtube.com/watch?v=abc123",
            "scheduled_start": "2026-09-09T13:00:00Z",
            "state": "announced",
        },
    ]
    inc = {
        "channel_key": "arale",
        "video_id": "abc123",
        "url": None,
        "scheduled_start": None,
    }
    match = match_item(items, inc)
    assert match is not None and match["id"] == "pv_aaa1", "video_id 매칭 실패"
    print(f"✓ match_item (video_id): {match['id']}")

    # Test 3: match_item — url 매칭
    inc2 = {
        "channel_key": "arale",
        "video_id": None,
        "url": "https://youtube.com/watch?v=abc123",
        "scheduled_start": None,
    }
    match2 = match_item(items, inc2)
    assert match2 is not None and match2["id"] == "pv_aaa1", "url 매칭 실패"
    print(f"✓ match_item (url): {match2['id']}")

    # Test 4: match_item — 시각근접 (명시 ±4h)
    inc3 = {
        "channel_key": "arale",
        "video_id": None,
        "url": None,
        "scheduled_start": "2026-09-09T14:30:00Z",  # 1.5h 뒤
    }
    match3 = match_item(items, inc3, superscede_sec=4 * 3600)
    assert (
        match3 is not None and match3["id"] == "pv_aaa1"
    ), "시각근접 매칭 실패"
    print(f"✓ match_item (scheduled_start ±4h): {match3['id']}")

    # Test 4b: (v3.8.10) 기본 창 45분 — 30분 차는 매칭, 3h 차(그룹 19:30 ↔ 아라레 22:30)는 미매칭
    inc3b = {"channel_key": "arale", "video_id": None, "url": None,
             "scheduled_start": "2026-09-09T13:30:00Z"}  # 30분 뒤
    assert match_item(items, inc3b) is not None, "45분 창 안(30분 차) 매칭 실패"
    inc3c = {"channel_key": "arale", "video_id": None, "url": None,
             "scheduled_start": "2026-09-09T16:00:00Z"}  # 3h 뒤
    assert match_item(items, inc3c) is None, "45분 창 밖(3h 차)인데 매칭됨"
    print("✓ match_item 기본 창 45분 (30분 차 매칭 / 3h 차 미매칭)")

    # Test 5: match_item — 다른 channel_key 는 매칭 안 함
    inc_other = {
        "channel_key": "yuno",
        "video_id": "abc123",
        "url": None,
        "scheduled_start": None,
    }
    match_other = match_item(items, inc_other)
    assert match_other is None, "다른 채널 매칭 (false positive)"
    print(f"✓ match_item (다른 channel_key): None")

    # Test 5b: (v4a) 채널 페이지 url 은 같은 방송 근거가 아님 — 같은 멤버의 영상 없는 예고 2건(다른 날)이 합쳐지지 않는다
    ch_url = "https://www.youtube.com/@miyako_yumemita"
    p_items = [{"id": "pv_m1", "channel_key": "miyako", "video_id": None, "url": ch_url,
                "scheduled_start": "2026-10-03T12:00:00Z", "time_tbd": False}]
    assert match_item(p_items, {"channel_key": "miyako", "video_id": None, "url": ch_url,
                                "scheduled_start": "2026-10-05T12:00:00Z"}) is None, "채널 url 로 다른 날 예고가 합쳐짐"
    assert match_item(p_items, {"channel_key": "miyako", "video_id": None, "url": ch_url,
                                "scheduled_start": "2026-10-03T12:20:00Z"}) is not None, "45분 창 안인데 미매칭"
    # 시각 미정 ↔ 같은 JST 날짜 (10/11 시각 미정 + 10/11 21:00 JST = 12:00Z) → 같은 방송, 다른 날은 아님
    tbd = [{"id": "pv_t1", "channel_key": "miyako", "video_id": None, "url": ch_url,
            "scheduled_start": "2026-10-11T00:00:00Z", "time_tbd": True}]
    assert match_item(tbd, {"channel_key": "miyako", "video_id": None, "url": ch_url,
                            "scheduled_start": "2026-10-11T12:00:00Z"}) is not None, "시각 미정 ↔ 같은 날 미매칭"
    assert match_item(tbd, {"channel_key": "miyako", "video_id": None, "url": ch_url,
                            "scheduled_start": "2026-10-11T16:00:00Z"}) is None, "JST 다음날(10/12 01:00)인데 매칭됨"
    assert match_item(tbd, {"channel_key": "miyako", "video_id": None, "url": ch_url,
                            "scheduled_start": "2026-10-12T00:00:00Z", "time_tbd": True}) is None, "다른 날 시각 미정끼리 매칭됨"
    assert _is_channel_page(ch_url) and not _is_channel_page("https://www.youtube.com/watch?v=abc")
    print("✓ match_item (v4a) 채널 url 자리표시 제외 · 시각 미정 ↔ 같은 JST 날짜")

    # Test 6: sort_items 우선순위
    unsorted = [
        {
            "id": "announced1",
            "state": "announced",
            "scheduled_start": "2026-09-10T12:00:00Z",
        },
        {
            "id": "live1",
            "state": "live",
            "scheduled_start": "2026-09-09T12:00:00Z",
        },
        {
            "id": "upcoming1",
            "state": "upcoming",
            "scheduled_start": "2026-09-09T14:00:00Z",
        },
        {
            "id": "watching1",
            "state": "watching",
            "scheduled_start": "2026-09-09T13:00:00Z",
        },
    ]
    sorted_items = sort_items(unsorted)
    order = [item["id"] for item in sorted_items]
    assert order == [
        "live1",
        "watching1",
        "upcoming1",
        "announced1",
    ], f"정렬 순서 실패: {order}"
    print(f"✓ sort_items: {order}")

    # Test 7: promote_state — upcoming 조건
    full_item = {
        "scheduled_start": "2026-09-09T13:00:00Z",
        "time_tbd": False,
        "title": "Test Title",
        "thumbnail": "https://i.ytimg.com/vi/abc123/mqdefault.jpg",
        "url": "https://youtube.com/watch?v=abc123",
        "video_id": "abc123",
    }
    promoted = promote_state(full_item)
    assert promoted == "upcoming", f"upcoming 승격 실패: {promoted}"
    print(f"✓ promote_state (full): {promoted}")

    # Test 8: promote_state — announced (no video_id)
    partial_item = {
        "scheduled_start": "2026-09-09T13:00:00Z",
        "time_tbd": False,
        "title": "Test Title",
        "thumbnail": "https://i.ytimg.com/vi/abc123/mqdefault.jpg",
        "url": "https://youtube.com/watch?v=abc123",
        "video_id": None,  # 빠짐
    }
    demoted = promote_state(partial_item)
    assert demoted == "announced", f"announced 강등 실패: {demoted}"
    print(f"✓ promote_state (no video_id): {demoted}")

    # Test 9: promote_state — time_tbd
    time_tbd_item = {
        "scheduled_start": "2026-09-09T00:00:00Z",
        "time_tbd": True,  # 시각 미정
        "title": "Test",
        "thumbnail": "https://i.ytimg.com/vi/abc123/mqdefault.jpg",
        "url": "https://youtube.com/watch?v=abc123",
        "video_id": "abc123",
    }
    state_tbd = promote_state(time_tbd_item)
    # (v4a D14) upcoming 필수 요소는 영상 URL · 날짜 · 제목 — 시각 미정(날짜만)이어도 영상이 있으면 upcoming
    assert state_tbd == "upcoming", f"time_tbd + 영상 → upcoming 실패: {state_tbd}"
    _no_thumb = dict(time_tbd_item, thumbnail=None, time_tbd=False)
    assert promote_state(_no_thumb) == "upcoming", "(v4a D14) 썸네일은 판정에 안 씀"
    assert promote_state(dict(_no_thumb, title=None)) == "announced", "제목 없으면 announced"
    print(f"✓ promote_state (time_tbd): {state_tbd}")

    # Test 10: set_state
    original = {"id": "pv_test", "state": "announced", "title": "Test"}
    updated = set_state(original, "upcoming", now)
    assert updated["state"] == "upcoming", "set_state 실패"
    assert updated["state_since"] == now, "state_since 미설정"
    assert updated["last_updated"] == now, "last_updated 미설정"
    assert updated["id"] == "pv_test", "원본 수정됨"
    assert original["state"] == "announced", "원본 변경됨 (깊은 복사 실패)"
    print(f"✓ set_state: announced → upcoming, 원본 보존")

    # Test 11: to_archive_record
    item_to_archive = {
        "id": "pv_archived",
        "state": "end",
        "channel_key": "arale",
        "title": "Test",
    }
    archived = to_archive_record(item_to_archive, now)
    assert archived["archived_at"] == now, "archived_at 미설정"
    assert archived["state"] == "end", "state 변경됨"
    assert archived["id"] == "pv_archived", "id 변경됨"
    print(f"✓ to_archive_record: {archived['id']}")
    # (v4.11.16) mark_end — 시작을 모르는 예고엔 안 붙임 · 있는 값 유지 · API 값 우선
    assert "actual_end" not in mark_end({"state": "out"}, now)
    _e = mark_end({"state": "end", "actual_start": "2026-09-09T10:00:00Z"}, now)
    assert _e["actual_end"] == now
    assert mark_end(dict(_e, state="out"), "2026-09-09T13:00:00Z")["actual_end"] == now
    assert mark_end(_e, now, "2026-09-09T11:50:00Z")["actual_end"] == "2026-09-09T11:50:00Z"
    assert "actual_end" not in mark_end(dict(_e, state="live"), now)
    print("✓ (v4.11.16) mark_end")

    # Test 12: expires_at 계산 — 공개 3h
    item_public = make_item(
        channel_key="arale",
        state="announced",
        source="api",
        now_iso=now,
        scheduled_start="2026-09-09T13:00:00Z",
        membership=False,
    )
    assert item_public["expires_at"] == "2026-09-09T16:00:00Z", (
        f"공개 3h 만료 계산 실패: {item_public['expires_at']}"
    )
    print(f"✓ expires_at (공개 3h): {item_public['expires_at']}")

    # Test 13: expires_at 계산 — 회원전용 5h
    item_membership = make_item(
        channel_key="arale",
        state="announced",
        source="yt-notif",
        now_iso=now,
        scheduled_start="2026-09-09T13:00:00Z",
        membership=True,
    )
    assert item_membership["expires_at"] == "2026-09-09T18:00:00Z", (
        f"회원전용 5h 만료 계산 실패: {item_membership['expires_at']}"
    )
    print(f"✓ expires_at (회원전용 5h): {item_membership['expires_at']}")

    # Test 14: title_ko/needs_tl 기본값 (v3.1.13) — 제목 있는데 번역 없으면 needs_tl=True
    item_titled = make_item(
        channel_key="arale", state="upcoming", source="api", now_iso=now,
        title="タイトル",
    )
    assert item_titled["title_ko"] is None and item_titled["needs_tl"] is True, item_titled
    item_no_title = make_item(channel_key="arale", state="announced", source="x-relay", now_iso=now)
    assert item_no_title["needs_tl"] is False, item_no_title
    item_pre_tl = make_item(
        channel_key="arale", state="upcoming", source="api", now_iso=now,
        title="タイトル", title_ko="제목",
    )
    assert item_pre_tl["needs_tl"] is False, item_pre_tl
    print("✓ title_ko/needs_tl 기본값 (제목 있음+미번역 → True, 제목 없음/이미 번역 → False)")

    # Test 15: (v4.7.2) auto_edit 권한 헬퍼 — 없음/모르는 값 = x_yt
    assert auto_edit_level({}) == "x_yt" and auto_edit_level({"auto_edit": "bogus"}) == "x_yt", "기본값 실패"
    assert auto_edit_level({"auto_edit": "yt"}) == "yt" and auto_edit_level({"auto_edit": "manual"}) == "manual"
    assert allows_tweet_edit({}) and not allows_tweet_edit({"auto_edit": "yt"}) and not allows_tweet_edit({"auto_edit": "manual"})
    assert allows_api_time({}) and allows_api_time({"auto_edit": "yt"}) and not allows_api_time({"auto_edit": "manual"})
    assert set(PROTECTED_TIME_SOURCES) == {"personal", "x-relay", "manual"}, "보호 출처 목록 실패"
    print("✓ (v4.7.2) auto_edit_level · allows_tweet_edit · allows_api_time")

    print("\n✓ All 14 self-test assertions passed")
