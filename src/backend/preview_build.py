"""
v3 preview.json 생성 (reconcile.py 포크 → 6상태).

reconcile.build_schedule 의 v3 대응:
  3상태 (upcoming/live/none) → 6상태 (announced/upcoming/watching/live/end/none)
  schedule.json → preview.json
  FSM 전이 적용 + ytnotif 머지 지원

순수 모듈 (네트워크·파일·시계 금지, now_iso 인자).
"""

import json
from datetime import datetime
from typing import TYPE_CHECKING

from . import preview, statemachine

if TYPE_CHECKING:
    from ..collector.youtube import VideoInfo

# videos.list 응답에서 추적 중이던 방송이 통째로 빠지면 "removed" 으로 보기 전
# 최소 유예 시간. (3h 시절 도입한 보정 — light tick 간격 2회 + 여유 기준, 현재도 값 유지)
STALE_REMOVE_SEC = 6 * 3600 + 1800  # 6.5h

# (v4.11.25) 게스트 멤버에게 자기 채널 방송이 이 창 안에 있으면 남의 카드 게스트에서 뺀다(시점별 송출 콜라보).
OWN_STREAM_GUEST_SEC = 20 * 60

# announced/upcoming 예고가 실물 upcoming/live 로 확정되는 시간 범위.
# 한 멤버가 저녁+翌朝 2슬롯을 잡는 경우도 있으므로 날짜 아니라 시간 근접.
# (v3.8.10) 4h → 45분. preview.match_item 기본 창과 같은 값 — 둘이 다르면 match_item 이 따로
# 받아준 예고를 다음 tick 의 2-b 가 다시 지운다(2026-09-25 아라레 22:30 예고가 같은
# channel_key=arale 인 그룹 방송 19:30 의 자리표시로 오판돼 archive 없이 사라질 뻔함).
SCHEDULED_SUPERSEDE_SEC = 45 * 60

# announced 행(x-relay/personal 유래)이 expires_at 없을 때 first_seen 기준 TTL.
ANNOUNCED_NO_TIME_TTL_SEC = 18 * 3600

# config/channels.json 의 그룹 공식 채널(@BDP_yumemita) 키. channel_order 밖(전용 레인 없음) —
# 이 채널에서 감지된 영상은 5인 합동(出演情報 과 동일하게 host="group")으로 팬아웃한다.
GROUP_CHANNEL_KEY = "group"


def is_group_release(video, channels_cfg: dict) -> bool:
    """(v4a) 방송 카드로 올리지 않는 영상인가 = **그룹 공식 채널**의 프리미어(녹화 영상 공개 — 싱글 무비 · 뮤비 · 커버 등).

    멤버 개인 채널 프리미어(퀴즈 · 기념 영상 등)는 방송 카드로 올린다(2026-10-01 운영자 결정 — 09-30 엔 채널 무관 전부 뺐다).
    프리미어 판정 자체는 `VideoInfo.is_premiere`(업로드 상태 processed / duration ≠ P0D). 카테고리로는 못 가른다 —
    그룹 채널은 싱글 무비 · 생방송 · 라디오가 전부 24(Entertainment)다(2026-10-01 실측).
    """
    if not getattr(video, "is_premiere", False):
        return False
    group_id = ((channels_cfg.get("channels") or {}).get(GROUP_CHANNEL_KEY) or {}).get("channel_id")
    return bool(group_id) and getattr(video, "channel_id", None) == group_id


def _age_sec(iso_then: str, now_iso: str) -> float:
    """now_iso - iso_then 을 초로. 파싱 실패 시 0."""
    try:
        then = datetime.fromisoformat(iso_then.replace("Z", "+00:00"))
        now = datetime.fromisoformat(now_iso.replace("Z", "+00:00"))
        return (now - then).total_seconds()
    except (ValueError, AttributeError):
        return 0.0


def _reached(iso_when: str, now_iso: str) -> bool:
    """now 가 iso_when 시각에 도달했는지. 파싱 실패 시 False."""
    try:
        when = datetime.fromisoformat(iso_when.replace("Z", "+00:00"))
        now = datetime.fromisoformat(now_iso.replace("Z", "+00:00"))
        return now >= when
    except (ValueError, AttributeError):
        return False


def _carry_collab(broadcast: dict, prev_entry: dict | None) -> None:
    """이전 announced 예고가 합동(collab_with)이었으면, 실물에 참여자를 이관.

    실물 broadcast 의 channel_key(방송 주체)는 제외하고 나머지를 collab_with 로.
    """
    if not prev_entry:
        return
    # (v4.0.8) 회원 전용 예고(자리표시)가 실물에 흡수되면 회원 전용도 이어받는다 — API 로 만든 실물은 membership=False
    # 라, 안 이으면 20:00 회원 방송에 태그가 없었다(2026-10-06 리츠). 이미 True 인 실물은 그대로.
    if prev_entry.get("membership") and not broadcast.get("membership"):
        broadcast["membership"] = True
    # (v4.5.8) 자리표시의 예고 시각을 실물에 announced_start 로 남긴다 — 실물 scheduled_start 는 YouTube 값이라, 「20:00 예고 →
    # 20:26 에 바로 시작한 영상」이면 프론트(king.js)가 지각을 17초로 재서 노노카 입장 연출이 안 나왔다(2026-10-20).
    # 프론트는 지각 기준을 min(scheduled_start, announced_start) 로 잡는다. 시각 미정 예고는 날짜뿐이라 넘기지 않고, 여러 번 흡수되면 가장 이른 것.
    ann = prev_entry.get("scheduled_start")
    if ann and not prev_entry.get("time_tbd"):
        cur = broadcast.get("announced_start")
        if not cur or _age_sec(ann, cur) > 0:
            broadcast["announced_start"] = ann
    if not prev_entry.get("collab_with"):
        return
    chain = [prev_entry.get("channel_key"), *(prev_entry.get("collab_with") or [])]
    others = [k for k in chain if k and k != broadcast.get("channel_key")]
    if others and not broadcast.get("collab_with"):
        broadcast["collab_with"] = others
    broadcast["kind"] = "collab"


def _participants_overlap(video: dict, placeholder: dict) -> bool:
    """(v4.11.21) 영상의 참여자(channel_key ∪ collab_with)와 자리표시의 참여자가 겹치나."""
    return bool({video.get("channel_key"), *(video.get("collab_with") or [])}
                & {placeholder.get("channel_key"), *(placeholder.get("collab_with") or [])})


def _supersedes(video: dict, placeholder: dict) -> bool:
    """영상 예고가 URL 없는 자리표시(같은 방송)를 대신하나 — 참여자가 겹치고 예정 시각이 ±45분 안.
    (v4.11.21) 영상의 참여자에 게스트(collab_with)도 넣는다 — 전엔 영상 주인 채널만 봐서, 리츠 주최 외부 영상에
    게스트로 들어간 유노의 20:00 자리표시가 「유노 개인 방송」으로 남아 엉뚱하게 취소됐다(2026-11-25).
    (v4.11.23) 플랫폼 예고(platform)는 어떤 영상에도 흡수되지 않는다."""
    ss, ann = video.get("scheduled_start"), placeholder.get("scheduled_start")
    return bool(video.get("video_id") and not video.get("cancelled") and ss and ann
                and not placeholder.get("platform")
                and placeholder.get("host") != "group"
                and _participants_overlap(video, placeholder)
                and abs(_age_sec(ss, ann)) <= SCHEDULED_SUPERSEDE_SEC)


def _late_start(video: dict) -> str | None:
    """(v4.11.23) 영상의 시작 시각 — 실제 시작이 있으면 그것, 없으면 예정 시각."""
    return video.get("actual_start") or video.get("scheduled_start")


def _late_supersedes(video: dict, placeholder: dict) -> bool:
    """(v4.11.23) 늦게 시작한 영상이 자리표시를 흡수하나 — 2026-12-03 아라레: 06:30 예고(URL 없음)에 74분 늦게 시작한
    같은 멤버 방송이 따로 카드로 생겼다. 조건을 모두 만족할 때만(±45분 규칙은 `_supersedes` 가 따로 본다):
    - 자리표시: video_id 없음 · announced · 취소 없음 · host != group · platform 없음 · scheduled_start 있음
    - 영상: video_id 있음 · 취소 없음 · 실제로 시작함(actual_start 있음 또는 live/end)
    - 참여자 겹침
    - 영상 시작 vs 가 자리표시 예정 ss − 45분 ≤ vs < ss 가 속한 하루의 끝(KST 04:00)
    """
    ann = placeholder.get("scheduled_start")
    if not (video.get("video_id") and not video.get("cancelled")
            and (video.get("actual_start") or video.get("state") in ("live", "end"))):
        return False
    if not (not placeholder.get("video_id") and placeholder.get("state") == "announced"
            and not placeholder.get("cancelled") and placeholder.get("host") != "group"
            and not placeholder.get("platform") and ann):
        return False
    vs = _late_start(video)
    end = preview.day_end(ann)
    if not (vs and end) or not _participants_overlap(video, placeholder):
        return False
    return -SCHEDULED_SUPERSEDE_SEC <= _age_sec(ann, vs) and not _reached(end, vs)


def absorb_placeholders(items: list, video: dict) -> list:
    """(v4.11.21) 영상 예고가 생기거나 참여자가 늘어난 **그 자리에서** 같은 방송의 자리표시를 흡수한다(다음 수집을 기다리지 않는다 —
    그 사이 들어온 취소 글이 자리표시를 엉뚱하게 고를 수 있다). 흡수 = 자리표시를 빼고 참여자 · 회원 전용 · 예고 시각을 영상에 넘긴다.
    `video` 는 `items` 안의 참조여야 한다(제자리 갱신). 취소 표시된 자리표시는 건드리지 않는다."""
    out = []
    for it in items:
        if (it is not video and not it.get("video_id") and it.get("state") == "announced"
                and not it.get("cancelled") and (_supersedes(video, it) or _late_supersedes(video, it))):
            _carry_collab(video, it)
            continue
        out.append(it)
    return out


def drop_guests_with_own_stream(items: list) -> None:
    """(v4.11.25) 게스트가 ±20분 안에 자기 채널 방송(영상)이 있으면 남의 카드 collab_with 에서 뺀다 — 제자리 수정.

    2026-12-14 BOMBANANA: 셋이 각자 자기 채널에서 송출했는데, 노노카가 리츠 예고를 인용해 리츠 카드에도
    게스트로 붙어 노노카 줄에 카드가 둘 떴다. 같은 시각에 자기 방송이 있으면 그쪽이 그 멤버의 방송이다.
    """
    own = [(it["channel_key"], _late_start(it)) for it in items
           if it.get("video_id") and not it.get("cancelled") and _late_start(it)]
    for it in items:
        cw, ss = it.get("collab_with"), _late_start(it)
        if not (cw and ss and it.get("video_id")):
            continue
        keep = [g for g in cw if not any(k == g and abs(_age_sec(t, ss)) <= OWN_STREAM_GUEST_SEC for k, t in own)]
        if keep != cw:
            it["collab_with"] = keep or None
            if not keep and it.get("kind") == "collab" and it.get("host") != "group":
                it["kind"] = None


def _keep_cancelled(item: dict, items: list, gone_items: list, now_iso: str) -> None:
    """(v4.11.14) 취소된 예고 — 수집 결과로 상태 · 시각을 바꾸지 않고 그날 끝(KST 04:00)까지 그대로 싣는다.
    지나면 아카이브로 옮긴다. 확인(wake)은 예약하지 않는다."""
    if preview.cancel_expired(item, now_iso):
        gone_items.append(preview.to_archive_record(item, now_iso))
    else:
        items.append(dict(item))


def build_preview(
    channels_cfg: dict,
    videos: dict[str, "VideoInfo"],
    prev_preview: dict,
    now_iso: str,
    *,
    avatars: dict | None = None,
    ytnotif_items: list[dict] | None = None,
    search_fn=None,
    skipped: list | None = None,
) -> tuple[dict, list[str], dict, list[dict]]:
    """
    Build new preview.json and identify wakes for Cloud Tasks enqueue.

    Args:
        channels_cfg: {"channel_order": [...], "channels": {key: {...}}}
        videos: {video_id: VideoInfo}
        prev_preview: Previous preview.json (or default if new)
        now_iso: Current time in ISO format
        avatars: optional {channel_id: avatar_url}
        ytnotif_items: optional list of ytnotif parsed dicts
        search_fn: (v4a D4) optional callable(channel_key) -> video_id | None.
            URL 없는 예고의 시작+2분 search.list 1회 (쿼터 100). None 이면 검색 안 함(순수 테스트용)

    Returns:
        (new_preview, transitions, wakes, gone_items) where:
        - new_preview: dict following preview.json contract
        - transitions: list of FSM log strings (for notify.diff_events)
        - wakes: {video_id: next_check_at_iso} — Cloud Tasks targets
        - gone_items: list of archive records (handlers 가 build_archive_appends 에 넘김)
    """
    avatars = avatars or {}
    ytnotif_items = ytnotif_items or []
    prev_channels = (prev_preview or {}).get("channels", {}) or {}
    prev_items = (prev_preview or {}).get("items", []) or []

    # 채널 ID → key 매핑
    channel_id_to_key = {}
    for key, channel_info in channels_cfg["channels"].items():
        channel_id_to_key[channel_info["channel_id"]] = key

    # 이전 아이템 by video_id/id 색인 (id는 announced/personal/x-relay 용)
    prev_by_video_id = {}
    prev_by_id = {}
    for item in prev_items:
        if item.get("video_id"):
            prev_by_video_id[item["video_id"]] = item
        if item.get("id"):
            prev_by_id[item["id"]] = item

    # 새 preview 구조
    new_preview = {
        "generated_at": now_iso,
        "channel_order": channels_cfg["channel_order"],
        "channels": {},
        "items": [],
    }

    # 채널 블록 구성 (avatar carry-over 포함)
    for key in channels_cfg["channel_order"]:
        ch = channels_cfg["channels"][key].copy()
        ch["channel_url"] = f"https://www.youtube.com/@{ch['handle']}"
        avatar = avatars.get(ch["channel_id"]) or prev_channels.get(key, {}).get("avatar")
        if avatar:
            ch["avatar"] = avatar
        new_preview["channels"][key] = ch

    items = []
    transitions = []
    wakes = {}
    gone_items = []  # archive 이관 아이템들

    # ─ 1. videos.list 결과 처리 (API 확정 영상) ─
    for video_id, video in videos.items():
        _cx = prev_by_video_id.get(video_id)
        if _cx and _cx.get("cancelled"):
            _keep_cancelled(_cx, items, gone_items, now_iso)
            continue
        if is_group_release(video, channels_cfg):
            # (v4a) 그룹 채널 프리미어(녹화 영상 공개 — 노래 · 뮤비 · 커버 등)는 방송이 아니다(2026-09-30 운영자 결정, 10-01 그룹 채널로 한정).
            # 새로 만들지 않고, 트윗 등으로 먼저 올라와 있던 항목도 이번에 뺀다(아카이브 안 함). 호출부가 `skipped` 로 받아 기록해 둔다(추후 플레이어 재료)
            if skipped is not None:
                skipped.append({"video_id": video_id, "channel_id": video.channel_id, "title": video.title,
                                "scheduled_start": video.scheduled_start,
                                "removed_item": (prev_by_video_id.get(video_id) or {}).get("id")})
            continue
        # video_id 는 고유하므로 이전 아이템은 video_id 로만 정확히 잡는다.
        # (in-progress items 대상 match_item 은 백투백 방송에서 오매칭 위험 → 안 씀)
        matched = prev_by_video_id.get(video_id)

        if video.channel_id not in channel_id_to_key:
            if not matched:
                continue  # 신규 발견인데 채널 미상 — 배정할 레인을 모르므로 스킵
            # 이미 추적 중이던 아이템(예: 외부 채널에서 열린 합동방송)은 채널이 미등록이어도
            # enrich 를 계속한다 — channel_key/collab_with/host 는 기존 값을 그대로 쓴다.
            # (v3.1.17 — 예전엔 여기서 무조건 continue 해서, 다음 tick 에 이 video_id 가
            # videos.list 후보로 다시 잡히자마자 섹션 1·2 양쪽에서 스킵되며 아카이브도
            # 안 되고 통째로 사라지는 버그가 있었다. 실측: 굿즈사 채널 합동 생중계.)
            channel_key = matched.get("channel_key")
            group_collab_with = None
        else:
            channel_key = channel_id_to_key[video.channel_id]

            # 그룹 공식 채널(@BDP_yumemita) 감지 — channel_order 밖이므로 전용 레인이 없다.
            # 5인 전원 레인에 팬아웃되도록 주 레인 + collab_with 로 변환(신규 생성시에만 필요).
            group_collab_with = None
            if channel_key == GROUP_CHANNEL_KEY and not matched:
                # (v4a) 수집(RSS · 예약된 영상 확인 · 알림 후 확인)은 그룹 영상을 **새로 만들지 않는다** — 참여 멤버 근거 없이
                # 5인 합동으로 팬아웃하게 되기 때문(2026-09-30 운영자 결정). 그룹 영상은 공식 트윗의 근거(이름 · 인원 표현 ·
                # 이미지 OCR) · 관리 페이지 선택으로만 등록되고, 등록된 뒤엔 위 matched 로 갱신된다. 지운 그룹 예고가 이미
                # 예약돼 있던 영상 확인으로 되살아나던 문제도 이것으로 막힌다.
                continue
            if channel_key == GROUP_CHANNEL_KEY:
                order = channels_cfg["channel_order"]
                channel_key = order[0]
                group_collab_with = order[1:] or None

        # (v4a D1) 3값: live=True · none=False · upcoming=None(미확인). 알림으로 먼저 live 가 된 아이템을
        # API 가 아직 upcoming 으로 보는 동안 end 로 떨어뜨리지 않기 위함(구: upcoming 도 False 였음).
        live_seen = True if video.live_state == "live" else (False if video.live_state == "none" else None)
        url = f"https://www.youtube.com/watch?v={video_id}"

        if matched:
            # 기존 아이템 업데이트
            item = dict(matched)
            # (v4a) 관리 페이지에서 운영자가 제목(원문·한글)을 고친 항목은 API 제목 · 자동 번역으로 덮지 않는다
            if not matched.get("title_manual"):
                if video.title != matched.get("title"):
                    # 제목이 바뀌면(신규 확정·API 재구성 등) 번역이 stale 해지므로 재번역 대상으로.
                    item["title_ko"] = None
                    item["needs_tl"] = bool(video.title)
                item["title"] = video.title
            item["thumbnail"] = video.thumbnail
            item["url"] = url
            item["video_id"] = video_id
            item["last_updated"] = now_iso
            # API scheduled_start 기록 (apply_overrides 용) — 항상 갱신
            item["api_start_seen"] = video.scheduled_start
            # (v4.7.2) 예정 시각은 자동 수정 권한(auto_edit)이 YT · X&YT 이고, 출처가 사람·트윗이 정한 값
            # (PROTECTED_TIME_SOURCES: personal · x-relay · manual)이 아닐 때만 API 값으로 덮는다.
            # 수동(manual) 권한이면 API 가 바뀌어도 유지 — 실제 변화는 xtweet.apply_overrides 가 맡는다.
            if preview.allows_api_time(item) and item.get("info_source") not in preview.PROTECTED_TIME_SOURCES:
                item["scheduled_start"] = video.scheduled_start
        else:
            # 신규 아이템
            if video.live_state in ("upcoming", "live"):
                item = preview.make_item(
                    channel_key=channel_key,
                    state="announced",  # FSM 이 판정
                    source="api",
                    now_iso=now_iso,
                    title=video.title,
                    thumbnail=video.thumbnail,
                    url=url,
                    video_id=video_id,
                    scheduled_start=video.scheduled_start,
                    api_start_seen=video.scheduled_start,
                    first_seen=now_iso,
                    collab_with=group_collab_with,
                    host="group" if group_collab_with else None,
                    kind="collab" if group_collab_with else None,
                )
            else:
                continue  # live_state="none" 은 처리 안 함 (이미 archive 됨)

        item["video_channel_id"] = video.channel_id   # (v4.11.21) 영상이 열리는 채널 — 취소 판정 후보 설명(개인 채널 · 외부 채널)
        # 프리미어 표시는 방송 전 판정(VideoInfo.is_premiere — upcoming 에서만 참)을 이어 붙여 방송 중 · 종료 뒤에도 유지한다.
        item["is_premiere"] = bool(getattr(video, "is_premiere", False) or item.get("is_premiere", False))

        if item["state"] == "announced":
            promoted = preview.promote_state(item)
            if promoted != item["state"]:
                item = preview.set_state(item, promoted, now_iso)

        # live 상태 설정
        if video.live_state == "live":
            if item["state"] not in ("watching", "live", "end"):
                item = preview.set_state(item, "live", now_iso)
            item["actual_start"] = video.actual_start
            item["concurrent_viewers"] = video.concurrent_viewers
        elif video.live_state == "none" and item["state"] == "live":
            # live 였던 것이 none 으로 → end 로 전이 (라이브 종료)
            item = preview.set_state(item, "end", now_iso)
            live_seen = False  # live 아님이 확정됨

        # FSM 파생
        tick = statemachine.derive(item, now_iso, live_seen=live_seen)
        transitions.extend(tick.log)

        # 상태 업데이트
        if tick.next_state != item["state"]:
            item = preview.set_state(item, tick.next_state, now_iso)
        item = preview.mark_end(item, now_iso, getattr(video, "actual_end", None))   # (v4.11.16) 끝난 시각

        # out 이면 archive 이관, 아니면 items 에 추가 (v4a D7 — 구 none)
        if tick.next_state == "out":
            gone_items.append(preview.to_archive_record(item, now_iso))
        else:
            items.append(item)
            # 다음 체크 시각 기록 — video_id 보유 아이템은 announced/upcoming 의
            # precheck 대기(scheduled_start-3분)도 포함해야 실제 시작을 놓치지 않는다.
            # (버그리포트 20260915: watching/live/end 로 좁혀놨더니 waiting-for-precheck
            # 상태로 몇 시간이고 wake 가 하나도 안 잡혀 정시 live 전환을 놓쳤다)
            if tick.next_check_at:
                wakes[video_id] = tick.next_check_at

    # ─ 2. 이전 prev_items 중 이번 videos 에 없던 것 처리 ─
    for prev_item in prev_items:
        vid = prev_item.get("video_id")
        if vid and vid in videos:
            continue  # 섹션 1 에서 이미 처리됨

        item = dict(prev_item)

        # (v4.11.14) 취소된 예고 — 유예 · TTL · 대체 판정 없이 그날 끝까지
        if item.get("cancelled"):
            _keep_cancelled(item, items, gone_items, now_iso)
            continue

        # 2-a. video_id 보유 아이템 — 이번 API 응답에서만 빠짐 → removed 유예 + FSM
        if vid:
            last_seen = item.get("last_updated")
            if not (last_seen and _age_sec(last_seen, now_iso) < STALE_REMOVE_SEC):
                # 유예 경과 → removed 로 archive
                gone_items.append(preview.to_archive_record(item, now_iso))
                continue
            # 유예 중 — carry + FSM(live_seen=None 미확인)
            tick = statemachine.derive(item, now_iso, live_seen=None)
            transitions.extend(tick.log)
            if tick.next_state != item["state"]:
                item = preview.set_state(item, tick.next_state, now_iso)
            item = preview.mark_end(item, now_iso)   # (v4.11.16)
            if tick.next_state == "out":
                gone_items.append(preview.to_archive_record(item, now_iso))
                continue
            if tick.next_check_at:
                wakes[vid] = tick.next_check_at
            items.append(item)
            continue

        # 2-b. video_id 없는 announced 자리표시 (x-relay/personal/yt-notif)
        announced_ss = item.get("scheduled_start")
        _host = item.get("host")
        # 참여자(channel_key ∪ collab_with) 중 아무 채널에나 실물이 ±45분(v3.8.10, 구 4h) 안에 뜨면 supersede.
        # host="group"(出演情報, 외부 이벤트)은 예외 — TTL 로만 소멸.
        if announced_ss and _host != "group":
            # (v4.0.8) 창 안 실물이 여럿이면 시각이 가장 가까운 것 — 처음 만난 것을 고르면 영상 처리 순서에 따라
            # 회원 전용 · 합동 정보가 옆 방송(예: 20:00 회원 자리표시 → 20:30 일반 영상)으로 넘어갔다
            # (v4.11.21) 판정은 `_supersedes` — 영상의 게스트도 참여자로 본다
            # (v4.11.23) 늦게 시작한 영상(`_late_supersedes`)도 후보 — 거리는 영상의 시작 시각 기준
            _hit = min(
                (it for it in items if _supersedes(it, item) or _late_supersedes(it, item)),
                key=lambda it: abs(_age_sec(
                    (_late_start(it) if _late_supersedes(it, item) and not _supersedes(it, item)
                     else it["scheduled_start"]), announced_ss)),
                default=None,
            )
            if _hit is not None:
                _carry_collab(_hit, item)  # _hit 은 items 안의 참조 → 제자리 갱신
                continue

        # (v4.11.23) 시각이 있는 URL 없는 예고 · 플랫폼 예고는 hold_until(그날 끝 KST 04:00 · 플랫폼 03:50)을 기준으로 한다 —
        # 늦게 시작한 같은 멤버 영상이 흡수할 수 있게 expires_at(예정 +3h) 보다 길게 남긴다. out 은 FSM 이 낸다(여기선 아카이브만).
        hold = preview.hold_until(item)
        if hold:
            if _reached(hold, now_iso):
                gone_items.append(preview.to_archive_record(item, now_iso))
                continue
        else:
            # expires_at / first_seen TTL
            exp = item.get("expires_at")
            if exp and _reached(exp, now_iso):
                gone_items.append(preview.to_archive_record(item, now_iso))
                continue
            if not exp:
                fs = item.get("first_seen")
                if fs and _age_sec(fs, now_iso) >= ANNOUNCED_NO_TIME_TTL_SEC:
                    gone_items.append(preview.to_archive_record(item, now_iso))
                    continue

        # 살아남음 — FSM (v4a: URL 없는 예고는 시작+2분 search.list 1회, D4 · (v4.11.23) out 은 그날 끝 hold_until — +1시간 out 폐지)
        tick = statemachine.derive(item, now_iso, live_seen=None)
        transitions.extend(tick.log)
        if tick.next_state != item["state"]:
            item = preview.set_state(item, tick.next_state, now_iso)
        if tick.next_state == "out":
            gone_items.append(preview.to_archive_record(item, now_iso))
            continue
        # (v4a D4) 검색 신호가 났고 검색 함수가 주어졌으면 1회 실행. 찾으면 video_id/url 을 붙이고
        # 즉시 reconcile(영상) 대상으로 올린다(wakes) — 다음 실행의 videos.list 가 제목·썸네일·상태를 채운다.
        if search_fn is not None and any(l.startswith("nourl-search") for l in tick.log):
            item = dict(item)
            item["search_checked"] = True
            item["last_updated"] = now_iso
            found = None
            try:
                found = search_fn(item.get("channel_key"))
            except Exception:  # noqa: BLE001
                found = None
            if found:
                item["video_id"] = found
                item["url"] = f"https://www.youtube.com/watch?v={found}"
                transitions.append(f"nourl-search-hit {item.get('id', '?')} {found}")
                wakes[found] = now_iso
            else:
                transitions.append(f"nourl-search-miss {item.get('id', '?')}")
        # video_id 없으면 wakes 에 안 넣는다 (Cloud Tasks 대상 아님 — handlers 가 light tick 예약)
        items.append(item)

    # ─ 3. ytnotif 머지 (있으면) ─
    #   video_id 로 기존 아이템을 찾아 상태/정보만 끌어올린다. 매칭 실패 + 채널 미상이면
    #   이번 틱에서는 skip — handlers 가 이 video_id 를 videos.list 후보로 넘겨 다음 틱에
    #   정규 파이프라인(섹션 1)이 채널까지 확정해 흡수한다.
    #   ponytail: 회원전용(videos.list 404 라 영영 채널 미상) 카드 구성은 D6(INGEST_YT_ENABLED) 뒤로.
    for nx_item in ytnotif_items:
        nx_vid = nx_item.get("video_id")
        # ytnotif 는 channel_key 가 없어 match_item 을 못 쓴다 → video_id 로 직접 스캔.
        idx = next((i for i, it in enumerate(items) if it.get("video_id") == nx_vid), None)
        if idx is None:
            continue
        it = dict(items[idx])
        kind = nx_item.get("kind")
        if nx_item.get("thumbnail"):
            it["thumbnail"] = it.get("thumbnail") or nx_item["thumbnail"]
        if nx_item.get("title") and not it.get("title"):
            it["title"] = nx_item["title"]
        if kind in ("reminder", "sub_start"):
            if it["state"] not in ("live", "end"):
                it = preview.set_state(it, "live", now_iso)
            it["actual_start"] = it.get("actual_start") or now_iso
            it = preview.mark_end(it, now_iso)   # (v4.11.16) 다시 live — 끝난 시각 지움
        elif kind == "tunein" and it["state"] == "announced" and not it.get("scheduled_start"):
            it["scheduled_start"] = nx_item.get("scheduled_start")
        it["last_updated"] = now_iso
        items[idx] = it

    drop_guests_with_own_stream(items)   # (v4.11.25)

    # ─ 4. 정렬 및 반환 ─
    # (v4a) 예전 방식(salt 없음)으로 만들어진 중복 id 정리 — 관리 수정·삭제·번역 반영이 id 로 대상을 찾는다
    new_preview["items"] = preview.ensure_unique_ids(preview.sort_items(items))
    return new_preview, transitions, wakes, gone_items


def build_archive_appends(
    prev_archive: dict,
    gone_items: list[dict],
    now_iso: str,
) -> tuple[dict, bool]:
    """
    Append gone_items to preview_archive.json.

    Args:
        prev_archive: Previous preview_archive.json (or default if new)
        gone_items: List of archive records (from build_preview gone_items)
        now_iso: Current time (for consistency)

    Returns:
        (new_archive, changed) where:
        - new_archive: Updated archive dict
        - changed: Whether any items were appended (True if new_archive modified)
    """
    new_archive = dict(prev_archive or {})
    new_archive["generated_at"] = now_iso
    archive_items = new_archive.get("items", []) or []

    # Dedupe by (video_id, id) — 같은 아이템이 이미 archive 에 있으면 스킵
    seen_keys = {
        (it.get("video_id"), it.get("id"))
        for it in archive_items
    }

    appended_count = 0
    for item in gone_items:
        key = (item.get("video_id"), item.get("id"))
        if key not in seen_keys:
            archive_items.append(item)
            seen_keys.add(key)
            appended_count += 1

    new_archive["items"] = archive_items
    changed = appended_count > 0
    return new_archive, changed


if __name__ == "__main__":
    # Self-test: reconcile 시나리오를 6상태 preview 로 재작성 + FSM 전이 + ytnotif
    import sys
    import types

    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

    print("=" * 70)
    print("✓ Test 1: API upcoming → announced (state)")
    print("=" * 70)
    now_iso = "2026-09-09T12:00:00Z"

    # 채널 구성
    channels_cfg = {
        "channel_order": ["arale", "yuno"],
        "channels": {
            "arale": {"channel_id": "UCWfF0DB6m_t2CE3KcOOOX7g", "handle": "araragi_ch"},
            "yuno": {"channel_id": "UC99kOG6_9RD0mR3OG4EOfxw", "handle": "sengoku_yuno"},
        },
    }

    videos = {
        "vid_up": types.SimpleNamespace(
            video_id="vid_up",
            channel_id="UCWfF0DB6m_t2CE3KcOOOX7g",
            title="Test Upcoming",
            thumbnail="https://i.ytimg.com/vi/vid_up/mqdefault.jpg",
            live_state="upcoming",
            scheduled_start="2026-09-09T13:00:00Z",  # 1h 뒤, watching 미진입
            actual_start=None,
            actual_end=None,
            concurrent_viewers=None,
        ),
    }

    prev_preview = preview.default_preview()
    new_preview, trans, wakes, _g = build_preview(channels_cfg, videos, prev_preview, now_iso)

    assert len(new_preview["items"]) == 1, f"Expected 1 item, got {len(new_preview['items'])}"
    item = new_preview["items"][0]
    assert item["state"] in ("announced", "upcoming"), f"Expected announced/upcoming, got {item['state']}"
    assert item["video_id"] == "vid_up"
    assert item["title"] == "Test Upcoming"
    assert item["is_premiere"] is False
    videos["vid_up"].is_premiere = True
    prem, *_ = build_preview(channels_cfg, videos, prev_preview, now_iso)
    assert prem["items"][0]["is_premiere"] is True
    updated, *_ = build_preview(channels_cfg, videos, new_preview, now_iso)
    assert updated["items"][0]["is_premiere"] is True
    videos["vid_up"].is_premiere = False
    retained, *_ = build_preview(channels_cfg, videos, prem, now_iso)
    assert retained["items"][0]["is_premiere"] is True
    # wakes 는 announced 이면 watching 진입 예약되지 않음
    print(f"  item state: {item['state']}, scheduled 1h away (watching check scheduled in FSM)")

    print("\n" + "=" * 70)
    print("✓ Test 2: API live → live (FSM)")
    print("=" * 70)
    videos_live = {
        "vid_live": types.SimpleNamespace(
            video_id="vid_live",
            channel_id="UC99kOG6_9RD0mR3OG4EOfxw",
            title="Test Live",
            thumbnail="https://i.ytimg.com/vi/vid_live/mqdefault.jpg",
            live_state="live",
            scheduled_start="2026-09-09T12:00:00Z",
            actual_start="2026-09-09T12:05:00Z",
            actual_end=None,
            concurrent_viewers=500,
        ),
    }
    new_preview_2, trans_2, wakes_2, _g = build_preview(
        channels_cfg, videos_live, prev_preview, now_iso
    )
    item_2 = new_preview_2["items"][0]
    assert item_2["state"] == "live", f"Expected live, got {item_2['state']}"
    assert item_2["actual_start"] == "2026-09-09T12:05:00Z"
    assert item_2["concurrent_viewers"] == 500
    print(f"  item state: {item_2['state']}, viewers: {item_2['concurrent_viewers']}")

    print("\n" + "=" * 70)
    print("✓ Test 3: Removed 유예 (6.5h 미만)")
    print("=" * 70)
    prev_with_item = preview.default_preview()
    prev_with_item["items"] = [
        preview.make_item(
            channel_key="arale",
            state="upcoming",
            source="api",
            now_iso="2026-09-09T08:00:00Z",  # 4시간 전
            video_id="old_vid",
            title="Old",
            url="https://youtube.com/watch?v=old_vid",
            scheduled_start="2026-09-09T14:00:00Z",
            last_updated="2026-09-09T08:00:00Z",
        ),
    ]
    new_preview_3, trans_3, wakes_3, _g = build_preview(
        channels_cfg, {}, prev_with_item, now_iso  # videos 비움
    )
    # old_vid 는 4시간 누락 (< 6.5h) → 유예, carry forward
    carried = next(
        (it for it in new_preview_3["items"] if it.get("video_id") == "old_vid"), None
    )
    assert carried is not None, "old_vid should be carried (유예)"
    print(f"  old_vid carried forward (4h < 6.5h stale threshold)")

    print("\n" + "=" * 70)
    print("✓ Test 4: ytnotif 머지 (kind=reminder → 매칭된 아이템 live 승격)")
    print("=" * 70)
    # 현실: handlers 가 nx_vid 를 videos.list 후보로 넘겨 섹션 1 이 아이템을 만든다.
    videos_nx = {
        "nx_vid": types.SimpleNamespace(
            video_id="nx_vid", channel_id="UCWfF0DB6m_t2CE3KcOOOX7g",
            title="ytnotif broadcast", thumbnail="https://i.ytimg.com/vi/nx_vid/mqdefault.jpg",
            live_state="upcoming", scheduled_start=now_iso,
            actual_start=None, actual_end=None, concurrent_viewers=None,
        ),
    }
    ytnotif_list = [{
        "video_id": "nx_vid", "url": "https://youtube.com/watch?v=nx_vid",
        "thumbnail": "https://i.ytimg.com/vi/nx_vid/mqdefault.jpg",
        "title": "ytnotif broadcast", "kind": "reminder",
        "scheduled_start": now_iso, "time_approx": False, "source": "yt-notif",
    }]
    new_preview_4, trans_4, wakes_4, _g = build_preview(
        channels_cfg, videos_nx, prev_preview, now_iso, ytnotif_items=ytnotif_list
    )
    nx_item = next((it for it in new_preview_4["items"] if it.get("video_id") == "nx_vid"), None)
    assert nx_item is not None, "ytnotif item not found"
    assert nx_item["state"] == "live", f"Expected live (reminder), got {nx_item['state']}"
    assert nx_item["actual_start"] == now_iso
    print(f"  ytnotif reminder → matched item live, actual_start set")

    # 미매칭 + 채널 미상 ytnotif 는 이번 틱에서 skip
    np4b, _, _, _ = build_preview(
        channels_cfg, {}, prev_preview, now_iso, ytnotif_items=[
            {"video_id": "orphan_vid", "kind": "reminder", "scheduled_start": now_iso,
             "url": "u", "thumbnail": "t", "title": "x", "source": "yt-notif"}
        ]
    )
    assert not np4b["items"], "미매칭 ytnotif 는 skip 되어야 함"
    print("  미매칭 ytnotif skip 확인")

    print("\n" + "=" * 70)
    print("✓ Test 5: archive append (gone_items)")
    print("=" * 70)
    gone = [
        preview.to_archive_record(
            preview.make_item(
                channel_key="arale",
                state="end",
                source="api",
                now_iso=now_iso,
                video_id="ended_vid",
                title="Ended",
                url="https://youtube.com/watch?v=ended_vid",
            ),
            now_iso,
        ),
    ]
    prev_archive = preview.default_preview()  # 구조는 다르지만 items 있음
    prev_archive["items"] = []
    new_archive, changed = build_archive_appends(prev_archive, gone, now_iso)
    assert changed, "Archive should be changed"
    assert len(new_archive["items"]) == 1
    assert new_archive["items"][0]["video_id"] == "ended_vid"
    print(f"  1 item appended to archive, changed={changed}")

    print("\n" + "=" * 70)
    print("✓ Test 6: collab supersede (announced+collab_with → announced 실물에 이관)")
    print("=" * 70)
    # x-relay 예고: arale 13:00 예정, nonoka 참여
    # API: arale upcoming 13:00 실물 (비슷한 시각)
    # → 예고 사라지고, 실물 upcoming 에 collab_with=[nonoka] 이관
    videos_collab = {
        "arale_up": types.SimpleNamespace(
            video_id="arale_up",
            channel_id="UCWfF0DB6m_t2CE3KcOOOX7g",
            title="Test Collab Broadcast",
            thumbnail="https://i.ytimg.com/vi/arale_up/mqdefault.jpg",
            live_state="upcoming",
            scheduled_start="2026-09-09T13:10:00Z",  # 예고와 10분 차
            actual_start=None,
            actual_end=None,
            concurrent_viewers=None,
        ),
    }

    prev_with_collab = preview.default_preview()
    prev_with_collab["items"] = [
        preview.make_item(
            channel_key="arale",
            state="announced",
            source="x-relay",
            now_iso=now_iso,
            id="pv_collab1",
            scheduled_start="2026-09-09T13:00:00Z",
            collab_with=["nonoka"],
            kind="collab",
            first_seen=now_iso,
        ),
    ]

    new_preview_6, trans_6, wakes_6, _g = build_preview(
        channels_cfg, videos_collab, prev_with_collab, now_iso
    )
    # 실물 arale_up 이 collab_with=[nonoka] 를 얻어야 함
    # 예고 "pv_collab1" 은 supersede 로 사라짐
    assert len(new_preview_6["items"]) == 1
    arale_item = new_preview_6["items"][0]
    assert arale_item["video_id"] == "arale_up"
    assert arale_item["collab_with"] == ["nonoka"], f"Got {arale_item.get('collab_with')}"
    assert arale_item["kind"] == "collab"
    assert arale_item.get("announced_start") == "2026-09-09T13:00:00Z", f"Got {arale_item.get('announced_start')}"
    print(f"  supersede: announced collab → upcoming real, collab_with transferred")

    print("\n" + "=" * 70)
    print("✓ Test 6c: (v4.5.8) 자리표시 예고 시각 → 실물 announced_start (2026-10-20 노노카 20:00 예고 → 20:26 바로 시작 — 테스트 채널은 yuno)")
    print("=" * 70)
    videos_6c = {
        "nono_live": types.SimpleNamespace(
            video_id="nono_live", channel_id=channels_cfg["channels"]["yuno"]["channel_id"],
            title="弾き語り", thumbnail="https://i.ytimg.com/vi/nono_live/mqdefault.jpg",
            live_state="live", scheduled_start="2026-09-09T11:26:26Z", actual_start="2026-09-09T11:26:43Z",
            actual_end=None, concurrent_viewers=100,
        ),
    }
    prev_6c = preview.default_preview()
    prev_6c["items"] = [
        preview.make_item(channel_key="yuno", state="announced", source="x-relay", now_iso=now_iso,
                          id="pv_nono_ann", scheduled_start="2026-09-09T11:00:00Z", first_seen=now_iso),
    ]
    new_6c, _t, _w, _g = build_preview(channels_cfg, videos_6c, prev_6c, now_iso)
    assert len(new_6c["items"]) == 1, new_6c["items"]
    it_6c = new_6c["items"][0]
    assert it_6c["video_id"] == "nono_live" and it_6c["scheduled_start"] == "2026-09-09T11:26:26Z"
    assert it_6c.get("announced_start") == "2026-09-09T11:00:00Z", it_6c.get("announced_start")
    # 다음 tick(자리표시 없음)에도 유지
    new_6c2, _t, _w, _g = build_preview(channels_cfg, videos_6c, new_6c, now_iso)
    assert new_6c2["items"][0].get("announced_start") == "2026-09-09T11:00:00Z"
    # 시각 미정 예고는 넘기지 않음
    prev_6c_tbd = preview.default_preview()
    prev_6c_tbd["items"] = [
        preview.make_item(channel_key="yuno", state="announced", source="personal", now_iso=now_iso,
                          id="pv_nono_tbd", scheduled_start="2026-09-09T11:00:00Z", time_tbd=True, first_seen=now_iso),
    ]
    new_6c3, _t, _w, _g = build_preview(channels_cfg, videos_6c, prev_6c_tbd, now_iso)
    assert all(not it.get("announced_start") for it in new_6c3["items"]), new_6c3["items"]
    print(f"  announced_start=11:00Z carried (scheduled_start 11:26:26Z 그대로), time_tbd 예고는 안 넘김")

    print("\n" + "=" * 70)
    print("✓ Test 6b: (v3.8.10) 그룹 방송 3h 뒤 아라레 개인 예고는 supersede 안 됨")
    print("=" * 70)
    # 그룹 공식 채널 방송은 channel_key=arale 로 저장된다. 같은 레인의 3h 뒤 개인 예고가
    # 그 자리표시로 오판돼 지워지면 안 된다(2026-09-25 19:30 DAY2 ↔ 아라레 22:30).
    videos_grp = {
        "grp_live": types.SimpleNamespace(
            video_id="grp_live",
            channel_id="UCWfF0DB6m_t2CE3KcOOOX7g",
            title="Group Live",
            thumbnail="https://i.ytimg.com/vi/grp_live/mqdefault.jpg",
            live_state="upcoming",
            scheduled_start="2026-09-09T10:30:00Z",
            actual_start=None,
            actual_end=None,
            concurrent_viewers=None,
        ),
    }
    prev_grp = preview.default_preview()
    prev_grp["items"] = [
        preview.make_item(
            channel_key="arale", state="announced", source="x-relay", now_iso=now_iso,
            id="pv_arale_solo", scheduled_start="2026-09-09T13:30:00Z", first_seen=now_iso,
        ),
    ]
    new_preview_6b, _t, _w, _g = build_preview(channels_cfg, videos_grp, prev_grp, now_iso)
    # (make_item 은 id 를 channel_key|first_seen 로 파생하므로 id 대신 video_id 유무로 구분)
    solo_6b = [it for it in new_preview_6b["items"]
               if not it.get("video_id") and it["scheduled_start"] == "2026-09-09T13:30:00Z"]
    assert len(new_preview_6b["items"]) == 2 and len(solo_6b) == 1, \
        f"3h 뒤 개인 예고가 supersede 됨: {new_preview_6b['items']}"
    print(f"  kept: group(video_id) + arale announced 13:30Z")

    print("\n" + "=" * 70)
    print("✓ Test 7: announced expires_at 도달 → archive")
    print("=" * 70)
    prev_with_expired = preview.default_preview()
    prev_with_expired["items"] = [
        preview.make_item(
            channel_key="yuno",
            state="announced",
            source="x-relay",
            now_iso="2026-09-09T11:00:00Z",
            id="pv_exp1",
            scheduled_start="2026-09-09T12:30:00Z",
            expires_at="2026-09-09T11:50:00Z",  # 이미 경과
            first_seen="2026-09-09T11:00:00Z",
        ),
    ]
    new_preview_7, trans_7, wakes_7, _g = build_preview(
        channels_cfg, {}, prev_with_expired, now_iso
    )
    # (v4.11.23) 시각 있는 URL 없는 예고는 expires_at 대신 hold_until(그날 끝 04:00 KST) 기준 — 아직 그날 안이므로 남는다
    assert len(new_preview_7["items"]) == 1, f"Expected 1 item (hold_until 전), got {len(new_preview_7['items'])}"
    print(f"  expires_at 지나도 hold_until 전이면 남음 (v4.11.23)")
    prev_hold_7 = preview.default_preview()
    prev_hold_7["items"] = [preview.make_item(
        channel_key="yuno", state="announced", source="x-relay", now_iso="2026-09-08T11:00:00Z",
        id="pv_exp2", scheduled_start="2026-09-08T12:00:00Z", first_seen="2026-09-08T11:00:00Z",
    )]
    new_preview_7b, _t7b, _w7b, _g7b = build_preview(channels_cfg, {}, prev_hold_7, now_iso)
    assert len(new_preview_7b["items"]) == 0, f"hold_until(09-08 04:00 KST 이후) 인데 남음: {new_preview_7b['items']}"
    print(f"  hold_until 도달(그날 끝) → archive")

    print("\n" + "=" * 70)
    print("✓ Test 8: watching 상태 FSM 전이 → live (live_seen=True)")
    print("=" * 70)
    prev_watching = preview.default_preview()
    prev_watching["items"] = [
        preview.make_item(
            channel_key="arale",
            state="watching",
            source="api",
            now_iso="2026-09-09T12:57:00Z",
            id="pv_watch1",
            video_id="watch_vid",
            url="https://youtube.com/watch?v=watch_vid",
            scheduled_start="2026-09-09T13:00:00Z",
            state_since="2026-09-09T12:57:00Z",
            first_seen=now_iso,
        ),
    ]
    # 이번 API 호출에서 watch_vid 가 live 로 보임
    videos_watch = {
        "watch_vid": types.SimpleNamespace(
            video_id="watch_vid",
            channel_id="UCWfF0DB6m_t2CE3KcOOOX7g",
            title="Test Watch to Live",
            thumbnail="https://i.ytimg.com/vi/watch_vid/mqdefault.jpg",
            live_state="live",
            scheduled_start="2026-09-09T13:00:00Z",
            actual_start="2026-09-09T13:02:00Z",
            actual_end=None,
            concurrent_viewers=300,
        ),
    }
    new_preview_8, trans_8, wakes_8, _g = build_preview(
        channels_cfg, videos_watch, prev_watching, now_iso
    )
    assert len(new_preview_8["items"]) == 1
    item_8 = new_preview_8["items"][0]
    assert item_8["state"] == "live", f"Expected live, got {item_8['state']}"
    assert "watch_vid" in wakes_8  # live 폴링 예약
    print(f"  watching + live_seen → live, check scheduled")

    print("\n" + "=" * 70)
    print("✓ Test 9: live → end transition (API에서 none 확인)")
    print("=" * 70)
    prev_live = preview.default_preview()
    prev_live["items"] = [
        preview.make_item(
            channel_key="yuno",
            state="live",
            source="api",
            now_iso="2026-09-09T13:00:00Z",
            id="pv_live1",
            video_id="end_vid",
            url="https://youtube.com/watch?v=end_vid",
            scheduled_start="2026-09-09T13:00:00Z",
            actual_start="2026-09-09T13:00:00Z",
            state_since="2026-09-09T13:00:00Z",
            first_seen=now_iso,
        ),
    ]
    # 이번 API 호출에서 end_vid 가 live_state="none" 으로 반환됨
    videos_ended = {
        "end_vid": types.SimpleNamespace(
            video_id="end_vid",
            channel_id="UC99kOG6_9RD0mR3OG4EOfxw",
            title="Test End",
            thumbnail="https://i.ytimg.com/vi/end_vid/mqdefault.jpg",
            live_state="none",  # 더 이상 live 아님
            scheduled_start="2026-09-09T13:00:00Z",
            actual_start="2026-09-09T13:00:00Z",
            actual_end="2026-09-09T13:05:00Z",
            concurrent_viewers=None,
        ),
    }
    new_preview_9, trans_9, wakes_9, _g = build_preview(
        channels_cfg, videos_ended, prev_live, now_iso
    )
    assert len(new_preview_9["items"]) == 1
    item_9 = new_preview_9["items"][0]
    assert item_9["state"] == "end", f"Expected end, got {item_9['state']}"
    assert "end_vid" in wakes_9  # end 폴링 예약 (30분 윈도우)
    assert item_9["actual_end"] == "2026-09-09T13:05:00Z", "(v4.11.16) 끝난 시각 = YouTube actualEndTime"
    _no_end = {"end_vid": types.SimpleNamespace(**{**vars(videos_ended["end_vid"]), "actual_end": None})}
    _p9b, _, _, _ = build_preview(channels_cfg, _no_end, prev_live, now_iso)
    assert _p9b["items"][0]["actual_end"] == now_iso, "(v4.11.16) actualEndTime 없으면 end 로 바꾼 시각"
    _relive = dict(item_9, state="end", state_since=now_iso)
    _vlive = {"end_vid": types.SimpleNamespace(**{**vars(videos_ended["end_vid"]), "live_state": "live", "actual_end": None})}
    _p9c, _, _, _ = build_preview(channels_cfg, _vlive, {**prev_live, "items": [_relive]}, now_iso)
    assert _p9c["items"][0]["state"] == "live" and "actual_end" not in _p9c["items"][0], "(v4.11.16) 다시 live 면 끝난 시각 지움"
    print("  (v4.11.16) actual_end — API 값 · 없으면 지금 · 다시 live 면 지움")
    print(f"  live (live_state=none) → end, check scheduled for deletion")

    print("\n" + "=" * 70)
    print("✓ Test 10: announced assumed_live → none (90분 경과)")
    print("=" * 70)
    prev_assumed = preview.default_preview()
    prev_assumed["items"] = [
        preview.make_item(
            channel_key="miyako",
            state="announced",
            source="x-relay",
            now_iso="2026-09-09T11:00:00Z",
            id="pv_assumed1",
            scheduled_start="2026-09-09T11:30:00Z",  # 이미 1.5시간 지남
            assumed_live=True,
            video_id=None,  # video_id 없음
            first_seen="2026-09-09T11:00:00Z",
        ),
    ]
    # now_iso = "2026-09-09T12:00:00Z", ss = 11:30 → diff = 30분, assumed_live 폴백은 90분에서
    # 하지만 위 시간 설정이 이상함. 시간을 다시 설정.
    now_iso_assumed = "2026-09-09T13:00:00Z"  # 11:30으로부터 90분 경과
    prev_assumed["items"][0]["scheduled_start"] = "2026-09-09T11:30:00Z"
    new_preview_10, trans_10, wakes_10, _g = build_preview(
        channels_cfg, {}, prev_assumed, now_iso_assumed
    )
    # (v4.11.23) URL 없는 예고의 +1시간 out 폐지 — 그날 끝(hold_until)까지 announced 로 남는다(구 단언: 0개)
    assert len(new_preview_10["items"]) == 1 and new_preview_10["items"][0]["state"] == "announced",         f"Expected 1 announced (그날 끝까지 유지), got {new_preview_10['items']}"
    print(f"  assumed_live (90min elapsed, no video_id) → 그날 끝까지 announced 유지 (v4.11.23)")

    print("\n" + "=" * 70)
    print("✓ Test 11: ytnotif kind=tunein → 매칭 아이템에 scheduled_start 보강")
    print("=" * 70)
    # tunein 은 videos.list 가 아직 시각을 안 준 announced 아이템에 파생 시각을 채운다.
    videos_tunein = {
        "tunein_vid": types.SimpleNamespace(
            video_id="tunein_vid", channel_id="UC99kOG6_9RD0mR3OG4EOfxw",
            title="tunein broadcast", thumbnail="https://i.ytimg.com/vi/tunein_vid/mqdefault.jpg",
            live_state="upcoming", scheduled_start=None,  # 아직 시각 미상
            actual_start=None, actual_end=None, concurrent_viewers=None,
        ),
    }
    ytnotif_tunein = [{
        "video_id": "tunein_vid", "url": "https://youtube.com/watch?v=tunein_vid",
        "thumbnail": "https://i.ytimg.com/vi/tunein_vid/mqdefault.jpg",
        "title": "tunein broadcast in 30min", "kind": "tunein",
        "scheduled_start": "2026-09-09T12:30:00Z", "time_approx": True, "source": "yt-notif",
    }]
    new_preview_11, trans_11, wakes_11, _g = build_preview(
        channels_cfg, videos_tunein, preview.default_preview(), now_iso, ytnotif_items=ytnotif_tunein
    )
    assert len(new_preview_11["items"]) == 1
    item_11 = new_preview_11["items"][0]
    assert item_11["state"] in ("announced", "upcoming"), f"got {item_11['state']}"
    assert item_11["scheduled_start"] == "2026-09-09T12:30:00Z", item_11["scheduled_start"]
    print(f"  ytnotif tunein → {item_11['state']}, scheduled_start 보강됨")

    print("\n" + "=" * 70)
    print("✓ Test 12: removed 유예 경과 (6.5h 이상 누락) → archive")
    print("=" * 70)
    prev_stale = preview.default_preview()
    prev_stale["items"] = [
        preview.make_item(
            channel_key="ritsu",
            state="live",
            source="api",
            now_iso="2026-09-08T15:00:00Z",  # 21시간 전
            id="pv_stale1",
            video_id="stale_vid",
            url="https://youtube.com/watch?v=stale_vid",
            scheduled_start="2026-09-08T14:00:00Z",
            actual_start="2026-09-08T14:05:00Z",
            state_since="2026-09-08T14:05:00Z",
            last_updated="2026-09-08T15:00:00Z",
            first_seen="2026-09-08T13:00:00Z",
        ),
    ]
    new_preview_12, trans_12, wakes_12, _g = build_preview(
        channels_cfg, {}, prev_stale, now_iso
    )
    # stale_vid 는 21시간 누락 (> 6.5h) → removed로 archive
    assert len(new_preview_12["items"]) == 0
    print(f"  stale video (21h no update) → removed, archived")

    print("\n" + "=" * 70)
    print("✓ Test 13: 그룹 공식 채널(@BDP_yumemita) 영상 — 수집은 새로 만들지 않고, 등록된 항목만 갱신 (v4a)")
    print("=" * 70)
    channels_cfg_g = {
        "channel_order": ["arale", "yuno", "nonoka"],
        "channels": {
            "arale": {"channel_id": "UCWfF0DB6m_t2CE3KcOOOX7g", "handle": "arale_ch"},
            "yuno": {"channel_id": "UC99kOG6_9RD0mR3OG4EOfxw", "handle": "yuno_ch"},
            "nonoka": {"channel_id": "UCGeCnpimiSN5rgiKbJzHd3A", "handle": "nonoka_ch"},
            "group": {"channel_id": "UCxL_Vlnhfo46sN6vPHR_4hA", "handle": "BDP_yumemita"},
        },
    }
    videos_group = {
        "grp_vid": types.SimpleNamespace(
            video_id="grp_vid",
            channel_id="UCxL_Vlnhfo46sN6vPHR_4hA",
            title="同時視聴配信 #13",
            thumbnail="https://i.ytimg.com/vi/grp_vid/mqdefault.jpg",
            live_state="live",
            scheduled_start="2026-09-11T13:58:00Z",
            actual_start="2026-09-11T13:58:00Z",
            actual_end=None,
            concurrent_viewers=1000,
        ),
    }
    # (v4a) 등록되지 않은 그룹 영상(RSS · 예약된 확인 · 지운 뒤 확인) → 만들지 않는다(근거 없는 5인 팬아웃 금지)
    new_preview_13x, *_x = build_preview(channels_cfg_g, videos_group, preview.default_preview(), now_iso)
    assert new_preview_13x["items"] == [], new_preview_13x["items"]
    print("  미등록 그룹 영상 → 새 항목 없음")
    # 공식 트윗 근거 · 관리자 선택으로 등록된 그룹 예고(여기선 아라레 + 유노 + 노노카) → 참여 멤버 유지한 채 API 로 갱신
    registered = preview.make_item(
        channel_key="arale", state="announced", source="x-relay", now_iso=now_iso,
        video_id="grp_vid", url="https://www.youtube.com/watch?v=grp_vid",
        scheduled_start="2026-09-11T13:58:00Z", collab_with=["yuno", "nonoka"], host="group", kind="collab",
    )
    new_preview_13, trans_13, wakes_13, _g = build_preview(
        channels_cfg_g, videos_group, {**preview.default_preview(), "items": [registered]}, now_iso
    )
    assert len(new_preview_13["items"]) == 1, new_preview_13["items"]
    grp_item = new_preview_13["items"][0]
    assert grp_item["channel_key"] == "arale", grp_item  # 등록된 주 레인 유지
    assert grp_item["collab_with"] == ["yuno", "nonoka"], grp_item
    assert grp_item["host"] == "group", grp_item
    assert grp_item["kind"] == "collab", grp_item
    assert grp_item["video_id"] == "grp_vid", grp_item
    assert grp_item["state"] == "live", grp_item
    print(f"  등록된 그룹 예고 → 참여 멤버 유지 · API 로 live 갱신")

    # 다음 tick 재매칭(video_id) — 기존 팬아웃 필드 유지 확인
    new_preview_13b, *_r = build_preview(
        channels_cfg_g, videos_group, new_preview_13, now_iso
    )
    grp_item_b = new_preview_13b["items"][0]
    assert grp_item_b["collab_with"] == ["yuno", "nonoka"], grp_item_b
    assert grp_item_b["host"] == "group", grp_item_b
    print(f"  재매칭(video_id)에도 팬아웃 필드 유지")

    # Test 14: title_ko/needs_tl (v3.1.13) — 신규 아이템은 needs_tl=True, 제목 불변이면
    # 유지, 제목이 바뀌면(예: API 재구성) title_ko 초기화 + needs_tl 재설정.
    assert grp_item["needs_tl"] is True and grp_item["title_ko"] is None, grp_item
    grp_item_translated = dict(grp_item)
    grp_item_translated["title_ko"] = "동시시청 방송 #13"
    grp_item_translated["needs_tl"] = False
    preview_with_tl = {**new_preview_13, "items": [grp_item_translated]}
    videos_group_retitled = {
        "grp_vid": types.SimpleNamespace(
            video_id="grp_vid", channel_id="UCxL_Vlnhfo46sN6vPHR_4hA",
            title="同時視聴配信 #13(タイトル変更)",
            thumbnail="https://i.ytimg.com/vi/grp_vid/mqdefault.jpg",
            live_state="live", scheduled_start="2026-09-11T13:58:00Z",
            actual_start="2026-09-11T13:58:00Z", actual_end=None, concurrent_viewers=1000,
        ),
    }
    new_preview_14, *_r = build_preview(
        channels_cfg_g, videos_group_retitled, preview_with_tl, now_iso
    )
    grp_item_14 = new_preview_14["items"][0]
    assert grp_item_14["title"] == "同時視聴配信 #13(タイトル変更)", grp_item_14
    assert grp_item_14["title_ko"] is None and grp_item_14["needs_tl"] is True, grp_item_14
    print("  title_ko/needs_tl: 신규=True, 제목 불변=유지, 제목 변경=재설정")

    # Test 14b (v4a): 운영자가 고친 제목(title_manual)은 API 제목 변경에도 유지 · 재번역 안 함
    manual = dict(grp_item_translated, title="運営者タイトル", title_ko="", title_manual=True)
    new_preview_14b, *_r = build_preview(
        channels_cfg_g, videos_group_retitled, {**new_preview_13, "items": [manual]}, now_iso
    )
    it14b = new_preview_14b["items"][0]
    assert it14b["title"] == "運営者タイトル" and it14b["title_ko"] == "" and it14b["needs_tl"] is False, it14b
    print("  (v4a) title_manual: API 제목 변경에도 운영자 제목 · 빈 번역 유지")

    # Test 15: 외부(미등록) 채널 소유 video_id 도 기존 아이템이면 enrich 계속 (v3.1.17)
    # 실측 버그: config/channels.json 미등록 채널(굿즈 판매사 등)에서 열린 합동방송을
    # 수동으로 반영해두면, 다음 tick 에 그 video_id 가 videos.list 후보로 다시 잡히자마자
    # "채널 미상 → continue" 로 섹션 1 을 통째로 건너뛰고, 섹션 2 도 "vid in videos → continue"
    # 로 건너뛰어(이미 섹션 1 이 처리했다고 착각) 그 아이템이 archive 도 안 되고 그냥
    # 사라졌다. 채널이 미상이어도 "이미 추적 중이던 아이템"이면 enrich 를 계속해야 한다.
    prev_ext = [
        preview.make_item(
            channel_key="arale", state="live", source="manual", now_iso=now_iso,
            title="외부 채널 합동 생중계", url="https://www.youtube.com/watch?v=ext_vid1",
            video_id="ext_vid1", scheduled_start=now_iso, actual_start=now_iso,
            collab_with=["yuno", "nonoka"], host="group", kind="collab",
        ),
    ]
    videos_ext_live = {
        "ext_vid1": types.SimpleNamespace(
            video_id="ext_vid1", channel_id="UC_UNTRACKED_EXTERNAL",
            title="외부 채널 합동 생중계(갱신)", thumbnail="https://i.ytimg.com/vi/ext_vid1/mqdefault.jpg",
            live_state="live", scheduled_start=now_iso, actual_start=now_iso,
            actual_end=None, concurrent_viewers=500,
        ),
    }
    new_preview_15a, *_r = build_preview(channels_cfg_g, videos_ext_live, {"items": prev_ext}, now_iso)
    assert len(new_preview_15a["items"]) == 1, new_preview_15a["items"]
    ext_item = new_preview_15a["items"][0]
    assert ext_item["video_id"] == "ext_vid1" and ext_item["state"] == "live", ext_item
    assert ext_item["channel_key"] == "arale" and ext_item["collab_with"] == ["yuno", "nonoka"], ext_item
    assert ext_item["title"] == "외부 채널 합동 생중계(갱신)", ext_item  # enrich 계속됨
    print("  미등록 채널이라도 기존 아이템이면 title/thumbnail enrich 계속")

    # 그 방송이 끝나면(live→none) 통째로 사라지지 않고 end 로 정상 전이해야 한다.
    videos_ext_ended = {
        "ext_vid1": types.SimpleNamespace(
            video_id="ext_vid1", channel_id="UC_UNTRACKED_EXTERNAL",
            title="외부 채널 합동 생중계(갱신)", thumbnail="https://i.ytimg.com/vi/ext_vid1/mqdefault.jpg",
            live_state="none", scheduled_start=now_iso, actual_start=now_iso,
            actual_end=now_iso, concurrent_viewers=None,
        ),
    }
    new_preview_15b, *_r = build_preview(channels_cfg_g, videos_ext_ended, new_preview_15a, now_iso)
    assert len(new_preview_15b["items"]) == 1, new_preview_15b["items"]
    assert new_preview_15b["items"][0]["state"] == "end", new_preview_15b["items"][0]
    print("  방송 종료(live→none) 시에도 사라지지 않고 end 로 정상 전이")

    # Test 16 (v4a D6): end 창 안에서 같은 영상이 다시 live 로 관측되면 live 로 복구
    new_preview_16, tr_16, *_r = build_preview(channels_cfg_g, videos_ext_live, new_preview_15b, now_iso)
    assert new_preview_16["items"][0]["state"] == "live", new_preview_16["items"][0]
    assert any("end-recover→live" in t for t in tr_16), tr_16
    print("  (v4a D6) end → 같은 영상 live 재관측 → live 복구")

    # Test 17 (v4a D4): URL 없는 예고 — 시작+2분 search.list 1회, 찾으면 video_id 부여 + 즉시 wake
    nourl = preview.make_item(
        channel_key="arale", state="announced", source="x-relay", now_iso="2026-09-29T11:00:00Z",
        title="歌枠", scheduled_start="2026-09-29T12:00:00Z", expires_at="2026-09-29T15:00:00Z",
    )
    calls = []
    def _search(ck):
        calls.append(ck)
        return "found_vid01"
    pv17, tr17, wk17, _g = build_preview(channels_cfg_g, {}, {"items": [nourl]}, "2026-09-29T12:01:00Z", search_fn=_search)
    assert calls == [] and pv17["items"][0].get("video_id") is None, "시작+2분 전엔 검색 안 함"
    pv17, tr17, wk17, _g = build_preview(channels_cfg_g, {}, pv17, "2026-09-29T12:02:00Z", search_fn=_search)
    it17 = pv17["items"][0]
    assert calls == ["arale"] and it17["video_id"] == "found_vid01" and it17["search_checked"] is True, it17
    assert wk17.get("found_vid01") == "2026-09-29T12:02:00Z", wk17
    # 못 찾은 경우: 1회만 검색하고, 예고+1시간에 out → 아카이브
    calls.clear()
    miss = lambda ck: calls.append(ck) or None
    pv17m, *_r = build_preview(channels_cfg_g, {}, {"items": [nourl]}, "2026-09-29T12:03:00Z", search_fn=miss)
    pv17m, *_r = build_preview(channels_cfg_g, {}, pv17m, "2026-09-29T12:30:00Z", search_fn=miss)
    assert calls == ["arale"], f"검색은 1회만: {calls}"
    # (v4.11.23) +1시간에는 남는다(늦게 시작한 영상 흡수 기한 = 그날 끝 KST 04:00 · 구 단언: +1시간 out)
    pv17o, _t, _w, gone17 = build_preview(channels_cfg_g, {}, pv17m, "2026-09-29T13:00:00Z", search_fn=miss)
    assert len(pv17o["items"]) == 1 and pv17o["items"][0]["state"] == "announced" and gone17 == [], (pv17o["items"], gone17)
    pv17o, _t, _w, gone17 = build_preview(channels_cfg_g, {}, pv17o, "2026-09-29T19:00:00Z", search_fn=miss)
    assert pv17o["items"] == [] and len(gone17) == 1, (pv17o["items"], gone17)
    print("  (v4a D4) URL 없는 예고: +2분 검색 1회(찾으면 video_id+즉시 wake) · (v4.11.23) 그날 끝 KST 04:00 에 아카이브")

    # (v4.0.8) 회원 전용 자리표시가 실물에 흡수되면 membership 이어받기
    _real = {"channel_key": "ritsu", "membership": False, "collab_with": None}
    _carry_collab(_real, {"channel_key": "ritsu", "membership": True, "collab_with": None})
    assert _real["membership"] is True and not _real.get("collab_with") and "kind" not in _real, _real
    _real2 = {"channel_key": "ritsu", "membership": True}
    _carry_collab(_real2, {"channel_key": "ritsu", "membership": False})
    assert _real2["membership"] is True                                           # 이미 True 인 실물은 그대로
    _real3 = {"channel_key": "arale", "membership": False}
    _carry_collab(_real3, {"channel_key": "ritsu", "membership": False, "collab_with": ["arale", "yuno"]})
    assert _real3["membership"] is False and _real3["collab_with"] == ["ritsu", "yuno"] and _real3["kind"] == "collab"
    print("  (v4.0.8) _carry_collab: 회원 전용 이어받기, 합동 이관 종전대로")

    # (v4.0.8) 2-b 흡수 대상 = 창 안에서 시각이 가장 가까운 실물 — 영상 처리 순서와 무관해야 한다
    _ph = {"id": "ph_mem", "channel_key": "arale", "state": "announced", "video_id": None, "membership": True,
           "source": "x-relay", "info_source": "x-relay", "host": None, "collab_with": None,
           "scheduled_start": "2026-09-09T13:00:00Z", "expires_at": "2026-09-09T18:00:00Z"}
    def _v(vid, ss):
        return types.SimpleNamespace(video_id=vid, channel_id="UCWfF0DB6m_t2CE3KcOOOX7g", title=vid,
                                     thumbnail="th", live_state="upcoming", scheduled_start=ss,
                                     actual_start=None, actual_end=None, concurrent_viewers=None)
    for _order in (("MEM", "NORM"), ("NORM", "MEM")):
        _vs = {"MEM": _v("MEM", "2026-09-09T13:00:00Z"), "NORM": _v("NORM", "2026-09-09T13:30:00Z")}
        _pv, _t, _w, _g = build_preview(channels_cfg, {k: _vs[k] for k in _order},
                                        dict(preview.default_preview(), items=[dict(_ph)]), now_iso)
        _mem = {i["video_id"]: i["membership"] for i in _pv["items"]}
        assert _mem == {"MEM": True, "NORM": False}, (_order, _mem)
    print("  (v4.0.8) 2-b: 회원 자리표시는 가장 가까운 실물(20:00)로 — 30분 뒤 일반 영상 불변, 순서 무관")

    # (v4.0.8) 기존 예고(영상 有) × 공식 스케줄 한 줄에 끼어든 신규 예고 — 회원/일반 4조합 × 신규 앞/뒤 × 유입 순서 2가지.
    # 2026-10-06 리츠(기존 21:00 일반 + 신규 20:00 회원, 「【メン限】20:00～／🎮21:00～ 峰月律」)가 첫 조합.
    from . import xrelay as _xr
    _cfg_r = {"channel_order": ["ritsu"], "channels": {"ritsu": {"channel_id": "UCritsu", "handle": "ritsu_yumemita"}}}
    _Z = {"20:00": "11:00", "21:00": "12:00"}
    def _vr(vid, hm):
        return types.SimpleNamespace(video_id=vid, channel_id="UCritsu", title=vid, thumbnail="th",
                                     live_state="upcoming", scheduled_start=f"2026-10-06T{_Z[hm]}:00Z",
                                     actual_start=None, actual_end=None, concurrent_viewers=None)
    _n = 0
    for _ex_mem, _new_mem in ((False, True), (True, False), (True, True), (False, False)):
        for _ex_hm, _new_hm in (("21:00", "20:00"), ("20:00", "21:00")):
            _line = "／".join(("【メン限】" if _m else "🎮") + f"{_hm}～"
                             for _hm, _m in sorted([(_ex_hm, _ex_mem), (_new_hm, _new_mem)])) + " 峰月律"
            _rows = _xr.parse_bdp_schedule("10/6(火)の配信スケジュール\n" + _line + "\n", "2026-10-06T09:04:10Z")
            _ex = {"id": "pvEX", "channel_key": "ritsu", "state": "upcoming", "video_id": "EX", "membership": _ex_mem,
                   "source": "api", "info_source": "api", "host": None, "collab_with": None, "title": "EX",
                   "thumbnail": "th", "url": "u", "scheduled_start": f"2026-10-06T{_Z[_ex_hm]}:00Z",
                   "first_seen": "2026-10-01T00:00:00Z", "state_since": "2026-10-01T00:00:00Z",
                   "last_updated": "2026-10-06T09:00:00Z"}
            _vs = {"EX": _vr("EX", _ex_hm), "NEW": _vr("NEW", _new_hm)}
            for _flow in ("schedule→video", "video→schedule"):
                if _flow == "schedule→video":
                    _its, _ = _xr.merge_announced([_ex], _rows, "2026-10-06T09:04:10Z")
                    _its = build_preview(_cfg_r, _vs, {"items": _its}, "2026-10-06T09:40:02Z")[0]["items"]
                else:
                    _its = build_preview(_cfg_r, _vs, {"items": [_ex]}, "2026-10-06T09:00:02Z")[0]["items"]
                    _its, _ = _xr.merge_announced(_its, _rows, "2026-10-06T09:04:10Z")
                _got = {i.get("video_id") or "placeholder": i["membership"] for i in _its}
                assert _got == {"EX": _ex_mem, "NEW": _new_mem}, (_line, _flow, _got)
                _n += 1
    print(f"  (v4.0.8) 기존 × 신규 회원/일반 4조합 · 신규 앞/뒤 · 유입 순서 2가지 — {_n}건 membership 기대대로")

    # (v4.7.2) 자동 수정 권한(auto_edit) — API 예약 시각이 저장된 예고 시각을 덮는지
    # 시나리오: 저장값 = 23:30 KST(14:30Z, 사람/트윗이 정함), API 예약 = 21:00 KST(12:00Z, 옛 시각)
    _api_12 = types.SimpleNamespace(
        video_id="V1", channel_id="UCWfF0DB6m_t2CE3KcOOOX7g", title="T", thumbnail="th",
        live_state="upcoming", scheduled_start="2026-10-24T12:00:00Z",
        actual_start=None, actual_end=None, concurrent_viewers=None,
    )
    def _prev_v1(**over):
        it = preview.make_item(channel_key="arale", state="upcoming", source="api", now_iso=now_iso,
                               video_id="V1", url="https://www.youtube.com/watch?v=V1", title="T",
                               scheduled_start="2026-10-24T14:30:00Z", info_source=over.pop("info_source", "api"))
        it.update(over)
        return {"generated_at": None, "channel_order": ["arale"], "channels": {}, "items": [it]}
    def _run_v1(prev):
        out = build_preview(channels_cfg, {"V1": _api_12}, prev, now_iso)[0]["items"]
        return next(i for i in out if i.get("video_id") == "V1")

    # ① info_source="manual"(운영자가 시각을 고친 항목) → API 시각이 달라도 scheduled_start 유지, api_start_seen 은 갱신
    _m = _run_v1(_prev_v1(info_source="manual"))
    assert _m["scheduled_start"] == "2026-10-24T14:30:00Z", f"manual 출처 시각이 API 로 덮임: {_m['scheduled_start']}"
    assert _m["api_start_seen"] == "2026-10-24T12:00:00Z", "api_start_seen 갱신 실패"
    # ② auto_edit="manual" + info_source="api" → 유지
    _m2 = _run_v1(_prev_v1(auto_edit="manual"))
    assert _m2["scheduled_start"] == "2026-10-24T14:30:00Z", f"수동 권한인데 API 로 덮임: {_m2['scheduled_start']}"
    # ③ 기본(필드 없음) + info_source="api" → 지금처럼 API 로 덮음
    _d = _run_v1(_prev_v1())
    assert _d["scheduled_start"] == "2026-10-24T12:00:00Z", f"기본 권한인데 API 로 안 덮음: {_d['scheduled_start']}"
    # ③' auto_edit="yt" + info_source="api" → YT 권한이라 API 로 덮음
    _y = _run_v1(_prev_v1(auto_edit="yt"))
    assert _y["scheduled_start"] == "2026-10-24T12:00:00Z", "YT 권한인데 API 로 안 덮음"
    # ④ 기본 권한이어도 personal 출처면 API 로 안 덮음(기존 동작 유지)
    _p = _run_v1(_prev_v1(info_source="personal"))
    assert _p["scheduled_start"] == "2026-10-24T14:30:00Z", "personal 출처가 API 로 덮임"
    print("✓ (v4.7.2) preview_build 자동 수정 권한 — manual 출처 · manual 권한 유지 / 기본·YT 는 API 로 덮음 / personal 유지")

    # (v4.11.14) 취소된 예고 — API 가 아직 upcoming 으로 보여도 · URL 없는 자리표시 TTL 이 지나도 그날 끝(KST 04:00)까지 그대로
    _cx = {"at": "2026-10-24T09:00:00Z", "by": "tweet", "tweet_id": "1", "tweet_url": "https://x.com/a/status/1"}
    _pc = _prev_v1(cancelled=_cx)
    _pc["items"][0]["state"] = "upcoming"
    _kept = build_preview(channels_cfg, {"V1": _api_12}, _pc, "2026-10-24T13:00:00Z")   # 22:00 KST — 시작 지남
    _k = next(i for i in _kept[0]["items"] if i.get("video_id") == "V1")
    assert _k == _pc["items"][0], "취소된 예고가 수집으로 바뀜"
    assert "V1" not in _kept[2], "취소된 예고에 확인(wake)이 예약됨"
    _gone = build_preview(channels_cfg, {"V1": _api_12}, _pc, "2026-10-24T19:00:00Z")    # 10/25 04:00 KST
    assert not _gone[0]["items"] and _gone[3][0]["cancelled"] == _cx, "그날 끝에 아카이브로 안 옮김"
    _ph = preview.make_item(channel_key="arale", state="announced", source="x-relay", now_iso="2026-10-24T01:00:00Z",
                            scheduled_start="2026-10-24T13:00:00Z", expires_at="2026-10-24T16:00:00Z")
    _ph["cancelled"] = _cx
    _keep_ph = build_preview(channels_cfg, {}, {"items": [_ph]}, "2026-10-24T17:00:00Z")[0]["items"]   # expires_at 지남
    assert [i["id"] for i in _keep_ph] == [_ph["id"]], "URL 없는 취소 예고가 TTL 로 사라짐"
    print("✓ (v4.11.14) 취소된 예고 — 수집이 안 바꿈 · wake 없음 · TTL 무시 · 그날 끝(04:00 KST)에 아카이브")

    # (v4.11.21) 게스트로 들어간 멤버의 자리표시도 흡수 — 2026-11-25 리츠 주최 외부 영상(파루카NEWS) · 유노 20:00 자리표시
    _vx = {"id": "pvV", "channel_key": "ritsu", "video_id": "zdFXJG5tRWc", "state": "upcoming",
           "scheduled_start": "2026-11-25T11:00:00Z", "collab_with": ["yuno"], "kind": "collab"}
    _y20 = {"id": "pvY20", "channel_key": "yuno", "state": "announced", "scheduled_start": "2026-11-25T11:00:00Z",
            "collab_with": [], "video_id": None}
    _y22 = dict(_y20, id="pvY22", scheduled_start="2026-11-25T13:00:00Z")          # 2시간 뒤 — 다른 방송
    _ycx = dict(_y20, id="pvYcx", cancelled={"at": "x"})                              # 취소 표시는 그대로
    _n2 = dict(_y20, id="pvN", channel_key="nonoka")                                   # 참여자 아님
    _out = absorb_placeholders([_vx, _y20, _y22, _ycx, _n2], _vx)
    assert [i["id"] for i in _out] == ["pvV", "pvY22", "pvYcx", "pvN"], _out
    assert _vx["announced_start"] == "2026-11-25T11:00:00Z" and _vx["collab_with"] == ["yuno"]
    _vs = dict(_vx, collab_with=None, kind=None)
    assert [i["id"] for i in absorb_placeholders([_vs, dict(_y20)], _vs)] == ["pvV", "pvY20"], "게스트 아니면 흡수 안 함"
    _tick = build_preview(channels_cfg, {}, {"items": [dict(_vx, last_updated="t", first_seen="t", source="personal",
                                                             url="https://www.youtube.com/watch?v=zdFXJG5tRWc"),
                                                        dict(_y20, expires_at="2026-11-25T14:00:00Z")]},
                          "2026-11-25T09:30:00Z")[0]["items"]
    assert "pvY20" not in [i["id"] for i in _tick], "수집도 게스트 멤버의 자리표시를 흡수"
    print("✓ (v4.11.21) 외부 영상 게스트 멤버의 자리표시 흡수 — 그 자리 · 수집 둘 다, 취소 표시 · 다른 시각 · 비참여자는 유지")

    print("\n" + "=" * 70)
    # (v4.11.23) 늦게 시작한 영상이 URL 없는 예고를 흡수 · 플랫폼 예고 · 그날 끝 TTL
    _LA = types.SimpleNamespace  # noqa
    _ar_ph = preview.make_item(channel_key="arale", state="announced", source="x-relay",
                               now_iso="2026-12-02T12:00:00Z", title="歌枠", scheduled_start="2026-12-02T21:30:00Z",
                               id="pvAr1203")
    def _ar_video(live_state, actual, sched):
        return _LA(video_id="xXMP1YCricM", channel_id="UCWfF0DB6m_t2CE3KcOOOX7g", title="歌枠", thumbnail="th",
                   live_state=live_state, scheduled_start=sched, actual_start=actual, actual_end=None,
                   concurrent_viewers=None)
    # 아라레 12-03 재현: 06:30 예고(URL 없음) → 74분 늦게 시작한 방송이 자리표시를 흡수 (영상 1개)
    _r1 = build_preview(channels_cfg_g, {"xXMP1YCricM": _ar_video("live", "2026-12-02T22:44:16Z", "2026-12-02T22:44:16Z")},
                        {"items": [_ar_ph]}, "2026-12-02T22:50:00Z")[0]["items"]
    assert len(_r1) == 1 and _r1[0].get("video_id") == "xXMP1YCricM" and _r1[0]["state"] == "live", _r1
    assert not any(i.get("video_id") is None and i["state"] == "announced" for i in _r1), "자리표시가 남음"
    # 대조 1: 아직 시작 안 한 영상(upcoming, actual 없음, 예정 ss+74분) → 흡수 안 함 (2개)
    _r2 = build_preview(channels_cfg_g, {"xXMP1YCricM": _ar_video("upcoming", None, "2026-12-02T22:44:16Z")},
                        {"items": [_ar_ph]}, "2026-12-02T22:50:00Z")[0]["items"]
    assert len(_r2) == 2, _r2
    # 대조 2: 영상 시작이 그날 끝(12-03 19:00Z = KST 12-04 04:00) 이후 — 흡수 안 함
    _late_v = {"video_id": "xXMP1YCricM", "channel_key": "arale", "state": "live", "actual_start": "2026-12-03T19:00:00Z",
               "scheduled_start": "2026-12-03T19:00:00Z"}
    assert not _late_supersedes(_late_v, _ar_ph) and _late_supersedes(dict(_late_v, actual_start="2026-12-03T18:59:00Z"), _ar_ph)
    # 대조 3: 플랫폼 자리표시는 ±10분 영상이 live 여도 흡수 안 함 (2개)
    _ig = preview.make_item(channel_key="arale", state="announced", source="x-relay", now_iso="2026-12-02T12:00:00Z",
                            scheduled_start="2026-12-02T21:30:00Z", platform="instagram",
                            url="https://www.instagram.com/arale_yumemita", id="pvIg1")
    _r3 = build_preview(channels_cfg_g, {"xXMP1YCricM": _ar_video("live", "2026-12-02T21:40:00Z", "2026-12-02T21:40:00Z")},
                        {"items": [_ig]}, "2026-12-02T21:45:00Z")[0]["items"]
    assert len(_r3) == 2 and any(i.get("platform") == "instagram" for i in _r3), _r3
    # URL 없는 예고가 예전 expires_at(ss+3h)을 지나도 그날 끝 전이면 남는다
    _r4 = build_preview(channels_cfg_g, {}, {"items": [_ar_ph]}, "2026-12-03T01:00:00Z")[0]["items"]
    assert len(_r4) == 1 and _r4[0]["state"] == "announced", _r4
    # 플랫폼 예고는 KST 03:50(= 12-03 18:50Z 직전 까지) 남고 그 뒤 아카이브
    _r5 = build_preview(channels_cfg_g, {}, {"items": [_ig]}, "2026-12-03T18:49:00Z")[0]["items"]
    assert len(_r5) == 1 and _r5[0]["platform"] == "instagram", _r5
    _r6 = build_preview(channels_cfg_g, {}, {"items": [_ig]}, "2026-12-03T18:50:00Z")
    assert _r6[0]["items"] == [] and len(_r6[3]) == 1, _r6
    print("(v4.11.23) 늦게 시작한 영상 흡수(아라레 12-03 재현 · 대조 3종) · 플랫폼 예고 흡수 제외 · 그날 끝 · 03:50 아카이브")

    # (v4.11.25) 2026-12-14 BOMBANANA 재현 — 노노카가 자기 채널 방송이 있으면 리츠 카드 게스트에서 빠진다
    _rt = {"id": "pvR", "channel_key": "ritsu", "video_id": "2fIxJpEiUfM", "state": "live", "kind": "collab",
           "scheduled_start": "2026-12-14T13:30:00Z", "actual_start": "2026-12-14T13:30:21Z", "collab_with": ["nonoka"]}
    _nn = {"id": "pvN", "channel_key": "nonoka", "video_id": "_KY-FY0tVrc", "state": "live",
           "scheduled_start": "2026-12-14T13:30:00Z", "actual_start": "2026-12-14T13:33:00Z", "collab_with": None}
    _a = [dict(_rt), dict(_nn)]
    drop_guests_with_own_stream(_a)
    assert _a[0]["collab_with"] is None and _a[0]["kind"] is None, _a[0]
    _far = [dict(_rt), dict(_nn, actual_start="2026-12-14T13:51:00Z")]           # 21분 차 — 다른 방송으로 본다
    drop_guests_with_own_stream(_far)
    assert _far[0]["collab_with"] == ["nonoka"], _far[0]
    _ph = [dict(_rt), dict(_nn, video_id=None)]                                    # URL 없는 자기 예고는 근거 아님
    drop_guests_with_own_stream(_ph)
    assert _ph[0]["collab_with"] == ["nonoka"], _ph[0]
    _two = [dict(_rt, collab_with=["arale", "nonoka"]), dict(_nn)]                # 다른 게스트는 남는다
    drop_guests_with_own_stream(_two)
    assert _two[0]["collab_with"] == ["arale"] and _two[0]["kind"] == "collab", _two[0]
    _bp = build_preview(channels_cfg, {}, {"items": [dict(_rt, url="u", first_seen="t", last_updated="t", source="api"),
                                                     dict(_nn, url="u2", first_seen="t", last_updated="t", source="api")]},
                        "2026-12-14T13:40:00Z")[0]["items"]
    assert next(i for i in _bp if i["id"] == "pvR")["collab_with"] is None, _bp
    print("✓ (v4.11.25) 자기 채널 방송이 ±20분 안에 있는 게스트는 남의 카드에서 뺀다(21분 · URL 없는 예고 · 다른 게스트는 유지)")

    print("SUCCESS: 모든 17개 self-test scenarios passed ✓ (v4a)")
    print("=" * 70)
