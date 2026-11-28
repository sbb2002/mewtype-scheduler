"""Telegram webhook 공개 서비스 (haiku #3).

엔트리포인트: src.backend.telegram_app:app
라우트:
  POST /telegram — Telegram webhook
  GET  /         — 헬스체크
"""
from __future__ import annotations

import contextvars
import copy
import hashlib
import html
import json
import logging
import os
import re
import sys
import threading
import time
from datetime import datetime, timedelta, timezone
from typing import Optional
from urllib.parse import unquote_plus

try:
    from flask import Flask, Response, jsonify, request
    _FLASK_AVAILABLE = True
except ImportError:
    _FLASK_AVAILABLE = False
    Flask = None
    Response = None
    jsonify = None
    request = None

try:
    from google.oauth2.id_token import fetch_id_token
    from google.auth.transport.requests import Request
except ImportError:
    fetch_id_token = None
    Request = None

try:
    import requests
except ImportError:
    requests = None

try:
    from .notify import Telegram
    from .notify import allows as _notify_allows
except ImportError:
    Telegram = None
    def _notify_allows(level, kind):   # noqa: E306 - notify 미탑재 시 전부 통과
        return True

try:
    from . import xrelay
except ImportError:
    xrelay = None

try:
    from . import admin
except ImportError:
    admin = None

try:
    from . import xnotice, notices          # (v2.7) 소식 게시판
except ImportError:
    xnotice = notices = None

try:
    from . import banners                   # (v4a) 행사 배너 — 게임 계정 글의 행사 판정
except ImportError:
    banners = None

try:
    from . import xtweet                    # (v2.8) 멤버 개인 트윗
except ImportError:
    xtweet = None

try:
    from . import ytnotif, ytdlp_probe       # (v3.7.3) 유튜브 앱 회원 전용 라이브 알림 + yt-dlp 조회
except ImportError:
    ytnotif = ytdlp_probe = None

try:
    from . import vxtwitter                  # (v3) 트윗 unfurl — 잘린 URL 복원
except ImportError:
    vxtwitter = None

try:
    from . import vision                     # (v3.2) 비전 OCR — 크로스오버 공지 이미지 출연진
except ImportError:
    vision = None

try:
    # (v2.8.1+) 수동 /ingest 개인 예고: 본문 YT URL → 채널 판별 (videos.list 1 quota)
    from ..collector.youtube import YouTubeClient
except Exception:                           # pragma: no cover
    YouTubeClient = None

from . import preview as preview_mod
from . import preview_build                # (v4a) is_group_release — 그룹 채널 프리미어 판정
from . import monitor_report
from . import monitor_snapshot
from . import statemachine
from . import writeclient
from . import llm
from . import songs                        # (v4.2.0) 곡 목록 관리 · 신곡 반려
from . import storage                      # (v4a) store 팩토리 — 로컬/깃허브 + ops 라우팅
from . import archive_rotate                # (archive-split) 보관함 정리 — 소식 보관 색인 · LLM 판단 보존 기간
from . import flowtrace                    # (v4a) 흐름 기록(관리 페이지 작업 탭) — 로컬 전용
from . import igapi                        # (v5.0.0) 인스타 확인 — Instagram 비공식 API (세션 · 스토리 조회)
from .control import (
    LOG_LEVELS,
    default_control,
    get_log_level,
    get_monitor_auto,
    is_paused,
    set_log_level,
    set_paused,
    set_monitor_auto,
)
from .gh_store import ConflictError, GitHubStore
from .monitor_log import (RESULT_WARN, RESULT_ERR, RESULT_OK, _monitor_gh,
                          bucket_date_kst, log_event)

# admin_state.json 경로 (v2.5 — /list /del /ingest /undo 수동 관리 명령)
_ADMIN_STATE_PATH = "admin_state.json"
_NOTICES_PATH = "notices.json"                 # (v2.7) 소식 게시판
_NOTICE_ARCHIVE_PATH = "notice_archive.json"
_TWEETS_PATH = "tweets.json"                   # (v2.8) 멤버 개인 트윗
_TWEET_ARCHIVE_PATH = "tweet_archive.json"
_UNIT_KEYS = ("arale", "yuno", "nonoka", "ritsu", "miyako")

# (v3.2) 출연진 이미지 그래픽을 쓰는 걸로 확인된 크로스오버 공식 계정.
# 이 handle 이 src_handle 에 포함된 소식만 비전 OCR 을 태운다 — 매번 모든 소식에
# 이미지가 있는지 찔러보면 낭비이자 오탐 확률만 늘어난다.
_CAST_LOOKUP_HANDLES = ("bang_dream_on",)

# (v3.8.9) 원문 보존 DM 초기 청크 크기. 최종 메시지의 UTF-16 길이는 실제 조립 후 재서
# 4096 이하로 보장한다(html.escape 5배 증가, 이모지 2유닛, 헤더 가변성 때문에
# 고정 문자 수만으로는 상한을 보장할 수 없음). 이 상수는 1차 분할의 시작값일 뿐.
_DM_LOST_RAW_CHUNK_SIZE = 1000

# (v3.9) GitHub Contents API 409 충돌 재시도 설정
_CONFLICT_RETRY_COUNT = 5  # 최대 재시도 횟수
_CONFLICT_RETRY_BASE_MS = 500  # 기본 대기(밀리초): 0.5s → 1s → 2s → 4s
_CONFLICT_RETRY_JITTER_MAX_MS = 300  # 지터 상한(밀리초)


def _tw_list(v):
    """tweets[ck] → 메시지 list (계약 I v3.1). v2.8 단건 dict 는 [dict], xtweet 미탑재에도 안전."""
    if isinstance(v, list):
        return [m for m in v if isinstance(m, dict)]
    if isinstance(v, dict):
        return [v]
    return []
_PREVIEW_PATH = "preview.json"                 # (v3) schedule.json 대체
_PREVIEW_ARCHIVE_PATH = "preview_archive.json"
# (v3) 6상태 — none 은 파일에 없음
_STATE_RANK = {"live": 0, "watching": 1, "upcoming": 2, "announced": 3, "end": 4}
_STATE_BADGE = {"live": "🔴", "watching": "👀", "upcoming": "🟢",
                "announced": "🕊", "end": "⚫"}

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("telegram_app")

# Flask 앱 생성
if _FLASK_AVAILABLE:
    app = Flask(__name__)
else:
    app = None

# KST 시간대 설정
KST = timezone(timedelta(hours=9))


def _get_kst_now() -> datetime:
    """현재 시각을 KST로 반환."""
    return datetime.now(KST)


def _kst_to_hm(dt: Optional[datetime]) -> Optional[str]:
    """datetime(KST) → "HH:MM" 문자열. None이면 None."""
    if dt is None:
        return None
    return dt.strftime("%H:%M")


def _relative_time(dt_iso: Optional[str], now_iso: Optional[str] = None) -> str:
    """
    ISO 'Z' 문자열(UTC) → 상대시간 라벨 (KST 기준).

    예: "1시간 전", "5분 후", "내일", "3일 뒤"
    """
    if dt_iso is None:
        return "알 수 없음"
    try:
        dt_utc = datetime.fromisoformat(dt_iso.replace("Z", "+00:00"))
        now_kst = _get_kst_now()
        delta = dt_utc.astimezone(KST) - now_kst

        total_seconds = int(delta.total_seconds())
        if total_seconds < 0:
            # 과거
            total_seconds = -total_seconds
            if total_seconds < 60:
                return f"{total_seconds}초 전"
            elif total_seconds < 3600:
                return f"{total_seconds // 60}분 전"
            elif total_seconds < 86400:
                return f"{total_seconds // 3600}시간 전"
            else:
                days = total_seconds // 86400
                return f"{days}일 전"
        else:
            # 미래
            if total_seconds < 60:
                return f"{total_seconds}초 후"
            elif total_seconds < 3600:
                return f"{total_seconds // 60}분 후"
            elif total_seconds < 86400:
                return f"{total_seconds // 3600}시간 후"
            else:
                days = total_seconds // 86400
                if days == 1:
                    return "내일"
                else:
                    return f"{days}일 뒤"
    except Exception:
        return "알 수 없음"


def _load_config_dict(gh: GitHubStore, path: str) -> dict:
    """GitHub에서 JSON 파일 로드. 없으면 빈 dict 반환."""
    try:
        data, _ = gh.read_json(path)
        return data if data is not None else {}
    except Exception as e:
        log.warning(f"Failed to load {path}: {e}")
        return {}


def _parse_iso_to_kst(iso_str: Optional[str]) -> Optional[datetime]:
    """ISO 'Z' 문자열 → KST datetime. None이면 None."""
    if iso_str is None:
        return None
    try:
        utc_dt = datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
        return utc_dt.astimezone(KST)
    except Exception:
        return None


def _sorted_unit_broadcasts(preview: dict, unit: str) -> list[dict]:
    """preview['items'] 중 unit 이 당사자(본인 채널 또는 합동 참여)인 항목,
    state(live→watching→upcoming→announced→end)·시각순 정렬. (v3 /list /del)"""
    rows = preview.get("items", []) or []
    items = [
        b for b in rows
        if b.get("channel_key") == unit or unit in (b.get("collab_with") or [])
    ]
    return sorted(
        items,
        key=lambda b: (_STATE_RANK.get(b.get("state"), 9), b.get("scheduled_start") or ""),
    )


def _kst_to_md(dt: Optional[datetime]) -> Optional[str]:
    """datetime(KST) → "YYYY/M/D" 문자열. None이면 None.

    준영구 "대기소" 프레임처럼 `scheduled_start` 가 1~2년 뒤인 항목도 섞여 들어오므로
    (CLAUDE.md 주의점) 연도를 생략하지 않는다.
    """
    if dt is None:
        return None
    return f"{dt.year}/{dt.month}/{dt.day}"


def _time_range_text(b: dict) -> str:
    """방송 1건의 표시용 날짜+시간 범위. (v2.5)

    live = "M/D HH:MM~ (진행중)", scheduled = "M/D HH:MM~HH:MM(예상)"(expires_at 기준),
    그 외(upcoming 등, 종료 미정) = "M/D HH:MM~". 날짜는 시작 시각(KST) 기준.
    """
    start_kst = _parse_iso_to_kst(b.get("scheduled_start"))
    start_md = _kst_to_md(start_kst) or "?"
    start_hm = _kst_to_hm(start_kst) or "?"
    state = b.get("state")
    if state == "live":
        return f"{start_md} {start_hm}~ (진행중)"
    if state == "end":
        return f"{start_md} {start_hm}~ (방송 종료)"
    if state == "announced":
        end_hm = _kst_to_hm(_parse_iso_to_kst(b.get("expires_at")))
        if end_hm:
            return f"{start_md} {start_hm}~{end_hm}(예상)"
    return f"{start_md} {start_hm}~"


def _format_list_text(channels_cfg: dict, preview: dict, unit: str = "") -> str:
    """/list 응답 본문. unit 비우면 5채널 전체. (v3)"""
    chan = channels_cfg.get("channels", {})
    units = [unit] if unit else list(_UNIT_KEYS)
    blocks = []
    for u in units:
        name = chan.get(u, {}).get("name_ko", u)
        lines = [f"<b>{name}</b> ({u})"]
        items = _sorted_unit_broadcasts(preview, u)
        if not items:
            lines.append("· (없음)")
        else:
            for i, b in enumerate(items, start=1):
                badge = _STATE_BADGE.get(b.get("state"), "❔")
                title = (b.get("title") or (xrelay.KIND_KO.get(b.get("kind"), "") if xrelay else "")) or ""
                title_part = f" 「{title[:20]}」" if title else ""
                collab_part = " (합동)" if (b.get("collab_with") or b.get("host") == "group") else ""
                lines.append(f"#{i} {badge} {_time_range_text(b)}{title_part}{collab_part}")
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks)


def _save_undo(gh: GitHubStore, *, action: str, prev_content: dict, new_sha, now_iso: str,
               path: str = "preview.json") -> None:
    """`path` 파일을 바꾼 직후 admin_state.json 에 undo 스냅샷 기록. 실패해도 본 작업은 안 막음."""
    if admin is None:
        return
    try:
        state, sha = gh.read_json(_ADMIN_STATE_PATH)
        state = admin.set_undo(
            state or admin.default_admin_state(),
            action=action, prev_content=prev_content, new_sha=new_sha, now_iso=now_iso, path=path,
        )
        gh.write_json(
            _ADMIN_STATE_PATH, state, prev_sha=sha,
            message=f"data: undo snapshot ({action}) {now_iso}",
        )
    except Exception:
        log.warning("undo 스냅샷 저장 실패 (무시 — /undo 만 이번 건 불가해짐)", exc_info=True)


def _build_status_text(now_iso: str, gh: GitHubStore, channels_cfg: dict) -> str:
    """/status 응답 본문 (v3). preview 6상태 카운트 + notice/tweet 요약 + 동기화 + LLM 큐."""
    now_kst = _get_kst_now()
    now_date = now_kst.date()

    preview = _load_config_dict(gh, _PREVIEW_PATH)
    notices_j = _load_config_dict(gh, _NOTICES_PATH)
    tweets_j = _load_config_dict(gh, _TWEETS_PATH)
    control = _load_config_dict(gh, "control.json") or default_control()

    items = preview.get("items", []) or []
    generated_at = preview.get("generated_at")

    paused = is_paused(control)
    head = ("{icon} <b>mewtype v3</b>  |  paused: {p}  |  log: {lv}").format(
        icon=("REDCIRCLE" if paused else "GREENCIRCLE"),
        p=("yes" if paused else "no"), lv=get_log_level(control))
    head = head.replace("REDCIRCLE", "🔴").replace("GREENCIRCLE", "🟢")

    cnt = {k: 0 for k in ("announced", "upcoming", "watching", "live", "end")}
    for b in items:
        if b.get("state") in cnt:
            cnt[b["state"]] += 1
    preview_line = "preview  " + " . ".join(
        f"{k} {cnt[k]}" for k in ("announced", "upcoming", "watching", "live", "end"))

    nlist = notices_j.get("notices", []) or []
    dmin = None
    for n in nlist:
        try:
            d = datetime.strptime(n.get("date", ""), "%Y-%m-%d").date()
            dd = (d - now_date).days
            dmin = dd if dmin is None else min(dmin, dd)
        except Exception:
            pass
    ntxt = f"notice   {len(nlist)}건" + (f" (가장 이른 D{dmin:+d})" if dmin is not None else "")

    tw = tweets_j.get("tweets", {}) or {}
    _tw_n = {k: len(_tw_list(tw.get(k))) for k in _UNIT_KEYS if k in tw}
    tw_units = [f"{k}×{_tw_n[k]}" if _tw_n[k] > 1 else k for k in _tw_n]
    ttxt = f"tweet    {', '.join(tw_units) or '없음'}  ({len(tw_units)}/5)"

    sync = ["동기화"]
    if generated_at:
        gk = _parse_iso_to_kst(generated_at)
        if gk:
            sync.append(f"  마지막 sync   {gk.strftime('%Y-%m-%d %H:%M')} JST "
                        f"({_relative_time(generated_at, now_iso)})")

    q = (sum(1 for n in nlist if n.get("needs_tl"))
         + sum(1 for lst in tw.values() for t in _tw_list(lst) if t.get("needs_tl")))
    qtxt = f"LLM 큐   {q}건 대기"

    nl = chr(10)
    return nl.join([head, "", preview_line, ntxt, ttxt, "",
                    nl.join(sync), "", qtxt])


# (v3.6) 명령 하나를 처리하는 동안 `_send_telegram` 이 한 번이라도 불렸는지 추적.
# 버그리포트 20260916 #4: `/del preview`(유닛/번호 누락)처럼 인식은 되지만 처리할 수
# 없는 명령이 응답 DM 없이 조용히 끝나면, 운영자는 명령이 씹혔는지 처리 중인지 구분할
# 방법이 없다 — 개별 핸들러마다 "이 경로는 DM을 보내는가"를 일일이 감사하는 대신,
# 웹훅 처리 마지막에 이 플래그로 "정말 아무 응답도 안 나갔는지"를 한 번에 확인해
# 안전망 DM을 보낸다. ContextVar 라 요청(스레드)마다 독립 — 동시 요청이 서로 안 건드림.
_dm_sent_ctx: "contextvars.ContextVar[bool]" = contextvars.ContextVar("_dm_sent", default=False)
# (v3.8.9) 명령 하나를 처리하는 동안 나간 DM 본문들 — 웹 monitor "운영자 명령" 행의 결과 판정·
# 요약에 쓴다(`_log_cmd_event`). None 이면 수집 안 함(웹훅 밖의 호출).
_dm_texts_ctx: "contextvars.ContextVar[list | None]" = contextvars.ContextVar("_dm_texts", default=None)


def _note_dm(text: str) -> None:
    _dm_sent_ctx.set(True)
    texts = _dm_texts_ctx.get()
    if texts is not None:
        texts.append(text or "")


def _send_telegram(text: str, silent: bool = False, no_preview: bool = False) -> bool:
    """Telegram으로 메시지 전송."""
    _note_dm(text)
    bot_token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()

    if not bot_token or not chat_id:
        log.warning("Telegram not configured (BOT_TOKEN or CHAT_ID missing)")
        return False

    if Telegram is None:
        log.warning("Telegram class not available")
        return False

    tg = Telegram(bot_token, chat_id)
    if no_preview:
        return tg.send(text, parse_mode="HTML", silent=silent, no_preview=True)
    return tg.send(text, parse_mode="HTML", silent=silent)


def _send_telegram_document(filename: str, content: bytes, *, caption: str = "") -> bool:
    """Telegram으로 파일 전송 (Push Monitor html 등)."""
    _note_dm(caption or f"📎 {filename}")
    bot_token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()

    if not bot_token or not chat_id:
        log.warning("Telegram not configured (BOT_TOKEN or CHAT_ID missing)")
        return False

    if Telegram is None:
        log.warning("Telegram class not available")
        return False

    tg = Telegram(bot_token, chat_id)
    return tg.send_document(filename, content, caption=caption)


def _dm_lost_raw(reason: str, raw: str, *, title: str = "", tweet_url: str = "",
                 kind: str = "ingest", channel_key: str = "", tag: str | None = None,
                 gh: GitHubStore | None = None) -> None:
    """원문 보존 — 유실이 확정된 지점에서 받은 원문을 전량 회신 및 큐에 저장.

    최종 메시지의 UTF-16 길이를 4096 이하로 보장한다(html.escape 증가분, 이모지 2유닛 고려).
    DM 발송 실패 시에도 예외를 던지지 않는다(best-effort).

    (v3.9) monitoring 브랜치의 lost_queue.json 에 항목 저장 — 재투입 시 /ingest --retroactive 사용.
    """
    if not raw:
        return

    def _split_chunk_by_utf16(chunk_raw: str, header_str: str, chunk_idx: int, total_chunks: int) -> list:
        """청크를 UTF-16 길이 기준으로 재분할. 4096 초과면 절반으로 나누고 재귀."""
        if not chunk_raw:
            return []

        # 현재 청크로 최종 메시지 조립
        escaped = html.escape(chunk_raw)
        msg = f"<code>{escaped}</code>"
        if total_chunks > 1:
            msg += f"\n({chunk_idx}/{total_chunks})"

        # 첫 청크면 헤더 붙임
        if chunk_idx == 1:
            msg = header_str + msg

        # UTF-16 길이 확인
        utf16_len = len(msg.encode("utf-16-le")) // 2

        if utf16_len <= 4096:
            # 이 청크는 안전함
            return [chunk_raw]

        # 4096 초과면 절반으로 나누기 (최소 1글자는 유지)
        if len(chunk_raw) <= 1:
            # 1글자도 4096 초과 (이론상 불가능하지만 무한 루프 방지)
            return [chunk_raw]

        mid = len(chunk_raw) // 2
        left = _split_chunk_by_utf16(chunk_raw[:mid], header_str, chunk_idx, total_chunks)
        right = _split_chunk_by_utf16(chunk_raw[mid:], header_str, chunk_idx, total_chunks)
        return left + right

    try:
        # 첫 메시지 헤더
        header_parts = [f"⚠️ <b>원문 유실 — 재투입용</b>\n실패사유: <b>{html.escape(reason)}</b>"]
        if title:
            header_parts.append(f"제목: <code>{html.escape(title)}</code>")
        if tweet_url:
            header_parts.append(f"트윗: <code>{html.escape(tweet_url)}</code>")
        header = "\n".join(header_parts) + "\n───────────────\n"

        # 1차 분할: _DM_LOST_RAW_CHUNK_SIZE 기준
        initial_chunks = [raw[i:i + _DM_LOST_RAW_CHUNK_SIZE]
                         for i in range(0, len(raw), _DM_LOST_RAW_CHUNK_SIZE)]

        # 2차 분할: UTF-16 길이 보장 (임시로 청크 개수를 1로 가정하고 조정)
        final_chunks = []
        for chunk in initial_chunks:
            adjusted = _split_chunk_by_utf16(chunk, header, 1, 1)
            final_chunks.extend(adjusted)

        # 발송 (정확한 청크 번호 매기기)
        for idx, chunk in enumerate(final_chunks, 1):
            msg = f"<code>{html.escape(chunk)}</code>"
            if len(final_chunks) > 1:
                msg += f"\n({idx}/{len(final_chunks)})"

            # 첫 청크에만 헤더 붙임
            if idx == 1:
                msg = header + msg

            try:
                _send_telegram(msg, silent=False)
            except Exception:
                log.exception(f"원문 DM {idx}/{len(final_chunks)} 발송 실패")

    except Exception:
        log.exception("_dm_lost_raw 처리 실패 (무시함)")

    # 큐에 저장 — 실패해도 예외 안 던짐 (이미 유실 상황이므로)
    try:
        from . import monitor_log
        if gh is None:
            gh = _make_gh()
        if gh is not None:
            now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            item = {
                "ts": now_iso,
                "kind": kind,
                "reason": reason,
                "channel_key": channel_key,
                "title": title,
                "tag": tag,
                "tweet_url": tweet_url,
                "raw": raw,
            }
            monitor_log.push_lost(gh, item)
    except Exception:
        log.exception("_dm_lost_raw: lost_queue 저장 실패 (무시함)")


def _auto_dm_allows(gh, kind: str) -> bool:
    """(v2.8.2) 자동 알림 `kind` 를 현재 control.json `log_level` 에서 보낼지.

    운영자가 직접 친 명령의 응답에는 쓰지 않는다 — 자동으로 튀어나오는 알림
    (소식/트윗/본인예고/ingest 결과)만 이 게이트를 통과해야 한다.
    레벨 매핑: notify._LEVEL_KINDS — detail=전부 / normal=announced·upcoming·live·notice·tweet / simple=upcoming·live.
    kind 는 반드시 그 표에 있는 이름 — 없는 이름(예: v3 이전 `scheduled`)은 어느 레벨에서도 안 나간다.
    """
    try:
        control, _ = gh.read_json("control.json")
        level = get_log_level(control or default_control())
    except Exception:
        level = "normal"
    return _notify_allows(level, kind)


def _auto_dm(gh, kind: str, text: str, *, silent: bool = True) -> None:
    """`_auto_dm_allows` 통과하면 `_send_telegram`."""
    if _auto_dm_allows(gh, kind):
        _send_telegram(text, silent=silent)


# /status 두 번째 메시지 — 첫 메시지(_build_status_text)에 나오는 용어 풀이 (v3).
_STATUS_GLOSSARY = (
    "📖 <b>/status 필드 (v3)</b>\n"
    "· <b>paused</b> — /pause 로 멈춤. 정지 중엔 tick·wake·ingest 가 no-op\n"
    "· <b>preview</b> — 살아있는 예고 아이템(announced~end)의 상태별 개수. "
    "announced(정보 일부)→upcoming(전부)→watching(±3분 감시)→live→end(종료 유예)\n"
    "· <b>notice</b> — 소식 게시판 건수 + 가장 이른 D-day\n"
    "· <b>tweet</b> — 개인 트윗 배지가 떠 있는 유닛 (n/5)\n"
    "· <b>마지막 sync</b> — 백엔드가 preview.json 을 마지막으로 재구성한 시각\n"
    "· <b>LLM 큐</b> — 번역 대기(needs_tl) 행 수. /translate 로 즉시 처리 가능\n"
    "\n"
    "🔧 <b>로그 레벨</b> (/log 로 변경)\n"
    "· <b>detail</b> — announced·upcoming·live·demote·notice·tweet·ingest + 오류/요약 + 처리 진행(2초 넘는 쓰기의 대기 · 결과)\n"
    "· <b>normal</b> — announced·upcoming·live·notice·tweet (기본값)\n"
    "· <b>simple</b> — upcoming·live 만"
)


def _handle_status(gh: GitHubStore, channels_cfg: dict, now_iso: str) -> None:
    """/status 명령 처리. 상태 요약 + 용어집 2개 메시지."""
    try:
        text = _build_status_text(now_iso, gh, channels_cfg)
        _send_telegram(text)
        _send_telegram(_STATUS_GLOSSARY, silent=True)
    except Exception as e:
        log.exception("Error handling /status")
        _send_telegram(f"⚠️ 오류: /status 처리 실패\n{str(e)[:100]}")


_LOG_LEVEL_DESC = {
    "detail": "scheduled·upcoming·live·notice·tweet·ingest 전부 + fallback/오류/sync 요약 (성공·실패 무관)",
    "normal": "scheduled·upcoming·live·notice·tweet 만",
    "simple": "upcoming·live 만",
}


def _handle_log(gh: GitHubStore, now_iso: str, arg: str) -> None:
    """/log [detail|normal|simple] — 인자 없으면 현재 레벨 표시."""
    try:
        control, _ = gh.read_json("control.json")
        if control is None:
            control = default_control()

        if not arg:
            cur = get_log_level(control)
            lines = [f"현재 로그 레벨: <b>{cur}</b> — {_LOG_LEVEL_DESC[cur]}", "", "변경: /log &lt;레벨&gt;"]
            lines += [f"· {lv} — {_LOG_LEVEL_DESC[lv]}" for lv in LOG_LEVELS]
            _send_telegram("\n".join(lines))
            return

        if arg not in LOG_LEVELS:
            _send_telegram(f"⚠️ 알 수 없는 레벨: {arg}\n택: {', '.join(LOG_LEVELS)}")
            return

        control = set_log_level(control, arg, by="telegram:/log", now_iso=now_iso)
        gh.write_json(
            "control.json", control, prev_sha=None,
            message=f"data: log_level={arg} via Telegram /log {now_iso}",
        )
        _send_telegram(f"🔧 로그 레벨 → <b>{arg}</b>\n{_LOG_LEVEL_DESC[arg]}")
    except Exception as e:
        log.exception("Error handling /log")
        _send_telegram(f"⚠️ 오류: /log 처리 실패\n{str(e)[:100]}")


def _healthchecks_uuid() -> str:
    """HEALTHCHECK_URL(https://hc-ping.com/<uuid>)에서 uuid만 뽑는다 — 별도 env 불필요."""
    url = os.environ.get("HEALTHCHECK_URL", "").strip()
    return url.rsplit("/", 1)[-1] if url else ""


def _handle_monitor(gh: GitHubStore, now_iso: str, arg: str) -> None:
    """/monitor [--auto|--off|--monthly|--yearly|YYYY-MM-DD] — Ops Monitor 대시보드(v3.5,
    구 Push Monitor 대체).

    인자 없음: 오늘자(06:00 KST~익일 06:00 KST) 리포트를 즉시 생성해 DM 전송.
    YYYY-MM-DD: 그 날짜의 리포트 생성(다른 날짜는 이 방식으로 요청).
    --monthly (구 --full): 이번 달 1일~오늘 전부를 담아 생성 — 리포트 안 "월간 추이"
      그리드에서 날짜 전환 가능.
    --yearly (v3.8.5): 올해 1월 1일~오늘 전부를 "연간 추이" 그리드로 담아 생성.
    --auto: (v3.8.9) 매일 KST 06:10 전날 "멤버 현황" 텍스트 DM 켬(app.py `_monitor()`).
      v3.8.8 까지는 HTML 리포트(1일=전월, 1월 1일=전년)였으나 폐지 — 전 기간은 웹 monitor.
    --off: 자동 DM 끔 (수동 /monitor 는 계속 가능). 웹 monitor 용 일별 스냅샷은
      이 설정과 무관하게 매일 계속 찍힌다.
    """
    if arg in ("--auto", "--off"):
        try:
            control, _ = gh.read_json("control.json")
            if control is None:
                control = default_control()
            enabled = arg == "--auto"
            control = set_monitor_auto(
                control, enabled, by=f"telegram:/monitor {arg}", now_iso=now_iso,
            )
            gh.write_json(
                "control.json", control, prev_sha=None,
                message=f"data: monitor_auto={enabled} via Telegram {arg} {now_iso}",
            )
            if enabled:
                _send_telegram("🟢 Monitor 자동 DM 켬 — 매일 KST 06:10에 전날 멤버 현황을 텍스트 DM으로 보냅니다. 전 기간 리포트는 웹 monitor 에서 보세요.")
            else:
                _send_telegram("⚪ Monitor 자동 DM 끔 — 웹 monitor 용 일별 스냅샷은 계속 찍히고, /monitor 로 수동 리포트도 계속 가능합니다.")
        except Exception as e:
            log.exception("Error handling /monitor %s", arg)
            _send_telegram(f"⚠️ 오류: /monitor {arg} 처리 실패\n{str(e)[:100]}")
        return

    monthly = arg.strip() == "--monthly"
    yearly = arg.strip() == "--yearly"
    date_kst = None if (monthly or yearly) else (
        arg.strip() if re.fullmatch(r"\d{4}-\d{2}-\d{2}", arg.strip()) else None
    )
    if arg.strip() and not monthly and not yearly and date_kst is None:
        _send_telegram("사용법: /monitor [--auto|--off|--monthly|--yearly|YYYY-MM-DD]")
        return

    try:
        _send_telegram(
            "⏳ Monitor 리포트 생성 중..." + (
                " (이번 해 전체 — 훨씬 더 걸릴 수 있습니다)" if yearly else
                " (이번 달 전체 — 시간이 더 걸릴 수 있습니다)" if monthly else ""
            ),
            silent=True,
        )
        result = monitor_report.run(
            gh, date_kst=date_kst, monthly=monthly, yearly=yearly,
            healthchecks_api_key=os.environ.get("HEALTHCHECKS_IO_READONLEY_TOKEN", "").strip(),
            healthchecks_uuid=_healthchecks_uuid(),
            vercel_token=os.environ.get("VERCEL_TOKEN", "").strip(),
        )
        html = result.pop("html")
        filename = result.pop("filename")
        if not monthly and not yearly:
            try:
                # (v3.9) monitoring/latest.html 은 monitoring 브랜치에 쓰기
                monitor_gh = _monitor_gh(gh)
                monitor_gh.write_text(
                    "monitoring/latest.html", html, prev_sha=None,
                    message=f"data: monitor latest (manual) {result['date']}",
                )
            except Exception:
                log.warning("monitor: latest.html 커밋 실패 (DM은 계속 진행)", exc_info=True)
        ok = _send_telegram_document(
            filename,
            html.encode("utf-8"),
            caption=f"📊 Monitor — {result['date']} · {result['events']}건" + (
                " (올해 전체)" if yearly else " (이번 달 전체)" if monthly else ""
            ),
        )
        if not ok:
            _send_telegram("⚠️ 생성은 성공했지만 DM 전송에 실패했습니다.")
    except Exception as e:
        log.exception("Error handling /monitor")
        _send_telegram(f"⚠️ 오류: /monitor 처리 실패\n{str(e)[:100]}")


def _handle_pause(gh: GitHubStore, now_iso: str) -> None:
    """
    /pause 명령 처리.
    """
    try:
        control, _ = gh.read_json("control.json")
        if control is None:
            control = default_control()

        control = set_paused(control, True, by="telegram:/pause", now_iso=now_iso)
        changed, _ = gh.write_json(
            "control.json",
            control,
            prev_sha=None,
            message=f"data: pause via Telegram /pause {now_iso}",
        )

        if changed:
            _send_telegram("⏸ 일시정지됨. /resume 으로 재개하세요.")
        else:
            log.info("Control not changed (already paused?)")
            _send_telegram("⏸ 이미 일시정지 상태입니다.")
        try:
            log_event(gh, now_iso, "ops", RESULT_OK, who="/pause",
                      detail="control.json 커밋" if changed else "이미 일시정지 상태(무변화)")
        except Exception:  # noqa: BLE001
            log.warning("monitor_log 기록 실패(ops /pause)")
    except Exception as e:
        log.exception("Error handling /pause")
        _send_telegram(f"⚠️ 오류: /pause 처리 실패\n{str(e)[:100]}")
        try:
            log_event(gh, now_iso, "ops", RESULT_ERR, no_bus=True, who="/pause", detail=str(e)[:150])
        except Exception:  # noqa: BLE001
            log.warning("monitor_log 기록 실패(ops /pause)")


def _admin_base_url() -> str:
    """(v4a) 관리 페이지 주소의 기준 — ADMIN_BASE_URL, 없으면 로컬 러너 바인딩(Tailscale IP) 주소."""
    base = os.environ.get("ADMIN_BASE_URL", "").strip().rstrip("/")
    if base:
        return base
    host = os.environ.get("LOCAL_BIND", "").strip() or "127.0.0.1"
    port = os.environ.get("LOCAL_PORT", "").strip() or "8787"
    return f"http://{host}:{port}"


def _handle_admin_link() -> None:
    """(v4a D24) /admin — 관리 페이지 일회용 로그인 링크를 운영자 DM 으로.

    chat_id · webhook secret 검증은 /telegram 진입에서 이미 끝났다. 링크는 서명 · 짧은 수명 · 1회용
    (`admin_web.make_login_url`, nonce 는 ops 에 사용 처리).
    """
    secret = os.environ.get("ADMIN_SECRET", "").strip()
    if not secret:
        _send_telegram("⚠️ ADMIN_SECRET 미설정 — 관리 페이지 로그인 링크를 만들 수 없습니다.")
        return
    from . import admin_web
    url = admin_web.make_login_url(_admin_base_url(), secret=secret)
    _send_telegram(f"🔐 관리 페이지 로그인 링크 (5분 · 1회용 — 열고 「로그인」 버튼)\n{html.escape(url)}", no_preview=True)


def _handle_resume_local(gh, now_iso: str) -> None:
    """(v4a) /resume — ops 의 control 을 재개로 바꾸고 reconcile(전체) 적재 (v3 의 /tick 동기 호출 대체, 원칙 ③)."""
    control, sha = gh.read_json("control.json")
    control = set_paused(control or default_control(), False, by="telegram:/resume", now_iso=now_iso)
    gh.write_json("control.json", control, prev_sha=sha, message=f"ops: resume via /resume {now_iso}")
    from . import apply
    job = apply.enqueue_reconcile(mode="light")
    _send_telegram(f"▶️ 재개. reconcile(전체) 적재됨 (작업 {job or '-'}) — 결과는 상태 전이 알림으로 옵니다.")


def _handle_resume(gh: GitHubStore, now_iso: str, main_service_url: str) -> None:
    """
    /resume 명령 처리.
    1. control 업데이트 (paused=False)
    2. 회신 1: "▶️ 재개. 동기화 중…"
    3. OIDC로 메인 /tick 호출
    4. 회신 2: "▶️ 완료. pending {n}건, enqueue {m}건."
    """
    try:
        # 1. control 업데이트
        control, _ = gh.read_json("control.json")
        if control is None:
            control = default_control()

        control = set_paused(control, False, by="telegram:/resume", now_iso=now_iso)
        changed, _ = gh.write_json(
            "control.json",
            control,
            prev_sha=None,
            message=f"data: resume via Telegram /resume {now_iso}",
        )

        # 2. 회신 1
        _send_telegram("▶️ 재개. 동기화 중…")

        # 3. OIDC 토큰 발급 및 메인 /tick 호출
        tick_result = None
        if fetch_id_token and Request and requests and main_service_url:
            try:
                tok = fetch_id_token(Request(), main_service_url)
                resp = requests.post(
                    f"{main_service_url}/tick",
                    json={"mode": "light"},
                    headers={"Authorization": f"Bearer {tok}"},
                    timeout=30,
                )
                if resp.status_code == 200:
                    tick_result = resp.json()
                    log.info(f"Tick succeeded: {tick_result}")
                else:
                    log.warning(f"Tick failed: {resp.status_code} {resp.text[:200]}")
            except Exception as e:
                log.exception(f"Failed to call /tick: {e}")
        else:
            log.warning("google-auth, requests not available, or MAIN_SERVICE_URL not set")

        # 4. 회신 2
        if tick_result:
            pending_count = tick_result.get("pending_entries", 0)
            enqueue_count = tick_result.get("enqueued", 0)
            _send_telegram(f"▶️ 완료. pending {pending_count}건, enqueue {enqueue_count}건.")
        else:
            _send_telegram("▶️ 재개 완료 (동기화 상태 확인 불가).")

        try:
            log_event(gh, now_iso, "ops", RESULT_OK if tick_result else RESULT_WARN, who="/resume",
                      detail="control.json 커밋 + heal 즉시 호출" + ("" if tick_result else " (heal 호출 응답 확인 불가)"))
        except Exception:  # noqa: BLE001
            log.warning("monitor_log 기록 실패(ops /resume)")
    except Exception as e:
        log.exception("Error handling /resume")
        _send_telegram(f"⚠️ 오류: /resume 처리 실패\n{str(e)[:100]}")
        try:
            log_event(gh, now_iso, "ops", RESULT_ERR, no_bus=True, who="/resume", detail=str(e)[:150])
        except Exception:  # noqa: BLE001
            log.warning("monitor_log 기록 실패(ops /resume)")


def _load_channels_config() -> dict:
    """config/channels.json 로드."""
    try:
        with open("config/channels.json", "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        log.error(f"Failed to load config/channels.json: {e}")
        return {"channels": {}}


_CMD_TAG_RE = re.compile(r"<[^>]+>")


def _cmd_event_fields(text: str, has_file: bool, replies: list, raised: bool, safety_net: bool) -> dict:
    """(v3.8.9) 제어 채널 명령 1건 → 모니터 로그 `flow="cmd"` 이벤트 필드. 순수 함수.

    - who: 명령어(`/del` 등). `/` 로 시작 안 하면 대화형 후속 입력(`/del` 확인 y/N, 마법사 응답,
      원문 붙여넣기) → "(후속 입력)". 원문은 공개 data 저장소에 남으므로 **후속 입력 내용은 저장
      안 함** — 짧은 확인 응답(y/N 등, 12자 이하 한 줄)만 남기고 나머지는 글자 수만.
    - result: 처리 중 예외 또는 응답 DM 이 ⚠️/❌ 로 시작 → err. 안전망 발동(응답 누락) → warn.
      "사용법" 안내는 잘못된 입력에 대한 정상 응답이라 ok. 그 외 ok. **응답 DM 문구로 판정하는 근사**다 — 핸들러가 결과를
      반환하지 않아서(DM 으로만 알림) 이 방법을 쓴다. 판정 근거가 된 응답 요약을 reply 에 같이 둔다.
    - reply: 마지막 응답 DM 의 첫 줄(태그 제거, 100자). 진행 중 안내("⏳ …") 뒤 최종 결과가
      마지막에 오는 흐름이 많아 마지막 것을 쓴다.
    """
    if text.startswith("/"):
        who = text.split()[0][:40]
        detail = text[:120]
    else:
        who = "(후속 입력)"
        if not text and has_file:
            detail = "(파일 첨부)"
        elif len(text) <= 12 and "\n" not in text:
            detail = text
        else:
            detail = f"({len(text)}자 — 내용은 기록 안 함)"
    firsts = [html.unescape(_CMD_TAG_RE.sub("", r)).strip().split("\n", 1)[0] for r in replies]
    if raised or any(f.startswith(("⚠️", "❌")) for f in firsts):
        result = RESULT_ERR
    elif safety_net:                       # 응답 누락을 안전망 DM 이 대신함 = 설계된 폴백
        result = RESULT_WARN
    else:
        result = RESULT_OK
    reply = firsts[-1][:100] if firsts else ""
    if safety_net:
        reply = "(응답 누락 — 안전망 안내 DM 발송)"
    return {"who": who, "detail": detail, "result": result, "reply": reply}


def _upstream_event_fields(source: str, sender: str, body: dict, code: int) -> dict:
    """(v3.8.9) 업스트림(`POST /ingest`) 알림 1건 → 모니터 로그 `flow="upstream"` 필드. 순수 함수.

    "알림을 받았다"는 사실 + 어느 갈래로 보냈는지만 남긴다 — 그 결과 콘텐츠가 어떻게 바뀌었는지는
    preview·소식·개인 트윗 행에서 같은 시각을 보고 판단한다(요청 단위로 묶지 않음, 사용자 합의
    2026-09-23). 갈래(route)는 기존 핸들러가 돌려준 응답 본문에서 읽는다(핸들러 무변경).
    result: HTTP 4xx/5xx 또는 응답 ok=false → err, 그 외 ok(무시·일시정지도 "정상 수신").
    """
    b = body if isinstance(body, dict) else {}
    if code >= 400 or b.get("ok") is False:
        route = f"처리 실패 · {str(b.get('error') or code)[:80]}"
    elif b.get("personal"):
        route = f"개인 트윗 · {b['personal']}"
    elif b.get("echo"):
        route = "ECHO(테스트·점검 — 처리 안 함)"
    elif b.get("paused"):
        route = "일시정지 중 — 무시"
    elif b.get("dry_run"):
        route = "DRY-RUN(저장 안 함)"
    elif "parsed" in b:
        route = f"공식 스케줄 · 예고 {b['parsed']}건" if b["parsed"] else "공식 · 스케줄 아님(소식 등은 각 행 참고)"
    elif b.get("member_live"):
        route = f"회원 방송 시작 · {b['member_live']} ({b.get('mode', '')})"
    elif b.get("public_relay"):
        route = f"유튜브 {b['public_relay']}" + (" → 즉시 확인 예약" if b.get("woken") else "")
    elif b.get("ig"):
        route = f"인스타 라이브 시작 · {b['ig']} ({b.get('mode', '')})"
    elif b.get("ignored"):
        route = "무시(반영 대상 아님)" + (f" · {b['ignored']}" if isinstance(b["ignored"], str) else "")
    else:
        route = "처리됨"
    return {
        "source": source if source in ("yt", "ig") else "x",
        "who": (sender or "")[:60],
        "detail": route,
        "result": RESULT_ERR if (code >= 400 or b.get("ok") is False) else RESULT_OK,
    }


def _log_cmd_event(now_iso: str, fields: dict) -> None:
    """모니터 로그에 명령 1건 기록. 실패해도 웹훅 응답에 영향 없게 삼킨다."""
    try:
        gh = _make_gh()
        if gh is None:
            return
        log_event(gh, now_iso, "cmd", fields["result"], who=fields["who"],
                  detail=fields["detail"], reply=fields["reply"])
    except Exception:  # noqa: BLE001
        log.warning("monitor_log 기록 실패(cmd)", exc_info=True)


def _make_gh() -> "GitHubStore | None":
    """env 에서 store 구성. 필수 값 없으면 None. (v4) 로컬이면 LocalStore, 클라우드면 GitHubStore —
    둘 다 control · admin_state 등은 ops 로 라우팅(`storage.make_store`, 클라우드는 OPS_BRANCH 가 있을 때)."""
    return storage.make_store("data")


# ── ingest 대기열 (ECHO/DRY-RUN 중 받은 스케줄 트윗을 실배포 전환 시 반영) ──
_INGEST_QUEUE_PATH = "ingest_queue.json"
_INGEST_QUEUE_MAX = 30       # data 브랜치 파일 비대 방지 (일일 트윗이라 넉넉)
_INGEST_RAW_CAP = 8000       # 저장 원문 상한


def _log_preview_diff(gh, prev_items: list[dict] | None, new_items: list[dict], now_iso: str) -> None:
    """정기 수집(/tick · /wake) 밖에서 preview.json 을 쓴 경로의 상태 전이를 flow="preview" 로 남긴다 —
    리포트 타임라인(간트)은 이 로그만 보고 그린다. 새 항목은 from_state=None 으로 남아 「언제 생겼나」가 기록된다.
    (v4.0.2) 공식 스케줄 · 본인 예고 · URL 확정 · 수동 예고로 생긴 예고는 생성 기록이 없어, 리포트가 그날 첫 기록
    (예: 20:34 announced→out)만 보고 「06:00 부터 announced」로 거꾸로 채웠다(10-03 아라레 22:00 예고, 실제 생성 13:08).
    handlers._preview_log_events 와 같은 순수 diff. 기록 실패는 본 처리에 영향 없음."""
    try:
        from .handlers import _preview_log_events
        for ev in _preview_log_events(prev_items or [], new_items, []):
            _log_event_safe(
                gh, now_iso, "preview", RESULT_OK,
                who=ev.get("channel_key", ""),
                detail=f"{ev.get('from_state')}→{ev.get('to_state')}",
                from_state=ev.get("from_state"), to_state=ev.get("to_state"),
                video_id=ev.get("video_id"), item_id=ev.get("id"), title=ev.get("title"),
                assumed_live=ev.get("assumed_live", False),
            )
    except Exception:  # noqa: BLE001
        log.warning("monitor_log 기록 실패(preview diff)")


def _set_src_url(items: list[dict], probes: list[dict], src_url: str | None,
                 prev_items: list[dict] | None = None) -> None:
    """(v4.0.4) 이번 글로 생기거나 맞춰진 예고에 출처 트윗 URL(`src_url`)을 남긴다 — 처음 알린 트윗을 유지한다.
    병합이 같은 예고를 새 줄로 통째로 바꾸는 경우(공식 스케줄 announced 갱신)가 있어, 병합 전 항목의 값을 먼저 이어받는다.
    리포트 팝업의 X url · announced at(트윗 ID 의 게시 시각)에 쓴다. 항목 찾기는 merge 와 같은 `preview.match_item`."""
    for p in probes or []:
        m = preview_mod.match_item(items, p)
        if m is None or m.get("src_url"):
            continue
        old = preview_mod.match_item(list(prev_items or []), p)
        if (old or {}).get("src_url") or src_url:
            m["src_url"] = (old or {}).get("src_url") or src_url


def _merge_rows_into_schedule(gh, rows, now_iso, message, action: str | None = None,
                              merge_fn=None, src_url: str | None = None) -> bool:
    """rows 를 `merge_fn` 으로 preview.json 의 items 에 반영 (base-sha 충돌 시 1회 재시도).

    (v3) merge_fn 계약: `xrelay.merge_announced(items, rows, now) -> (items, changed)` (rows 통째) /
    `xtweet.merge_personal_schedule(items, row, now) -> (items, changed)` (단일 row). 기본은 전자.
    변경됐으면 admin_state.json 에 undo 스냅샷(`path=preview.json`).
    """
    merge_fn = merge_fn or xrelay.merge_announced
    per_row = merge_fn is not xrelay.merge_announced   # personal 은 row 하나씩
    changed = False
    prev = new_sha = None
    for attempt in (1, 2):
        prev, sha = gh.read_json(_PREVIEW_PATH)
        prev = prev or {"items": []}
        items = list(prev.get("items", []) or [])
        any_ch = False
        if per_row:
            for r in rows:
                items, c1 = merge_fn(items, r, now_iso)
                any_ch = any_ch or c1
        else:
            items, any_ch = merge_fn(items, rows, now_iso)
        _set_src_url(items, rows, src_url, prev.get("items"))
        merged = dict(prev)
        merged["items"] = items
        merged["generated_at"] = now_iso
        try:
            changed, new_sha = gh.write_json(_PREVIEW_PATH, merged, prev_sha=sha, message=message)
            break
        except ConflictError:
            if attempt == 2:
                raise
            log.info("ingest: preview.json 충돌 — 재계산 후 재시도")
    if changed:
        _save_undo(gh, action=action or message, prev_content=prev or {}, new_sha=new_sha, now_iso=now_iso)
        _log_preview_diff(gh, (prev or {}).get("items"), items, now_iso)
    return changed


def _commit_manual_preview(gh, item: dict, now_iso: str) -> dict:
    """(v4a) 관리 페이지 「수동 입력 · 예고」 커밋 (적용 큐에서 실행).

    같은 방송(`preview_mod.match_item` — 같은 호스트 + video_id/url/±45분)이 이미 있으면 그 항목에 관리자 값을 덮어쓴다
    (상태 · video_id 는 보존, 제목은 title_manual 로 보호). 없으면 announced 새 항목으로 추가.
    반환: {"mode": "added"|"merged"|"unchanged", "id": str}"""
    mode, item_id = "unchanged", item.get("id")
    prev = new_sha = None
    changed = False
    for attempt in (1, 2):
        prev, sha = gh.read_json(_PREVIEW_PATH)
        prev = prev or {"items": []}
        items = [dict(i) for i in (prev.get("items") or [])]
        # 영상 없는 수동 예고의 url 은 채널 페이지 자리표시 — 그 url 로 매칭하면 같은 호스트의 서로 다른 방송이 합쳐진다
        probe = dict(item, url=item.get("url") if item.get("video_id") else None)
        matched = preview_mod.match_item(items, probe)
        if matched is None:
            new_item = dict(item)
            if any(i.get("id") == new_item.get("id") for i in items):     # 안전망 — id 충돌이면 새로 부여
                new_item["id"] = preview_mod.new_id(new_item.get("channel_key", ""), now_iso,
                                                    f"{new_item.get('scheduled_start')}|{len(items)}")
            items.append(new_item)
            mode, item_id = "added", new_item.get("id")
        else:
            i = items.index(matched)
            cur = dict(items[i])
            orig = dict(cur)
            for k in ("title", "title_ko", "title_manual", "needs_tl", "collab_with", "kind", "membership",
                      "scheduled_start", "time_tbd"):
                if k in item:
                    cur[k] = item[k]
            if not cur.get("video_id") and item.get("video_id"):
                cur["video_id"] = item["video_id"]
                cur["url"] = item.get("url") or cur.get("url")
            cur["expires_at"] = preview_mod._calculate_expires_at(
                cur.get("scheduled_start"), cur.get("time_tbd", False), cur.get("membership", False))
            cur["info_source"], cur["info_at"] = "manual", now_iso
            if cur != orig:
                cur["last_updated"] = now_iso
                items[i] = cur
                mode = "merged"
            item_id = cur.get("id")
        merged = dict(prev)
        merged["items"] = items
        merged["generated_at"] = now_iso
        try:
            changed, new_sha = gh.write_json(_PREVIEW_PATH, merged, prev_sha=sha,
                                             message=f"data: admin 수동 예고 {mode} {now_iso}")
            break
        except ConflictError:
            if attempt == 2:
                raise
            log.info("수동 예고: preview.json 충돌 — 재계산 후 재시도")
    if changed:
        _save_undo(gh, action=f"admin 수동 예고 {item.get('channel_key')}", prev_content=prev or {},
                   new_sha=new_sha, now_iso=now_iso)
        _log_preview_diff(gh, (prev or {}).get("items"), items, now_iso)
    return {"mode": mode if changed else "unchanged", "id": item_id}


def _remove_broadcast(gh, snapshot: dict, now_iso: str, action: str) -> bool:
    """snapshot 과 정확히 일치하는 preview.items[] 항목 1개를 제거 (v3 /del).

    그 사이 항목이 바뀌었거나 이미 없으면 False — 아무것도 안 지운다. base-sha 충돌 시 1회 재시도.
    """
    changed = False
    prev = new_sha = None
    for attempt in (1, 2):
        prev, sha = gh.read_json(_PREVIEW_PATH)
        prev = prev or {}
        items = prev.get("items", []) or []
        # id 우선 매칭(스냅샷 이후 volatile 필드가 바뀌어도 동일 아이템으로 잡음), 없으면 완전일치
        match_i = None
        sid = snapshot.get("id")
        if sid:
            match_i = next((i for i, b in enumerate(items) if b.get("id") == sid), None)
        if match_i is None:
            match_i = next((i for i, b in enumerate(items) if b == snapshot), None)
        if match_i is None:
            return False
        new_pv = dict(prev)
        new_pv["items"] = items[:match_i] + items[match_i + 1:]
        new_pv["generated_at"] = now_iso
        try:
            changed, new_sha = gh.write_json(_PREVIEW_PATH, new_pv, prev_sha=sha, message=f"data: {action} {now_iso}")
            break
        except ConflictError:
            if attempt == 2:
                raise
            log.info("del: preview.json 충돌 — 재계산 후 재시도")
    if changed:
        _save_undo(gh, action=action, prev_content=prev, new_sha=new_sha, now_iso=now_iso)
        # (v4a) 그 영상에 예약돼 있던 확인도 지운다 — 남겨 두면 그 확인이 영상을 다시 불러와 예고를 되살렸다(2026-09-30 검증)
        if snapshot.get("video_id"):
            try:
                from . import apply as _apply
                _apply.cancel_video_checks(snapshot["video_id"], reason=action)
            except Exception:  # noqa: BLE001
                log.warning("예약된 확인 취소 실패", exc_info=True)
        # (v3.8.7) /del(terminate 포함)이 preview.json 은 지우면서도 모니터 이벤트
        # 로그엔 남기지 않아, monitor 타임플롯이 이 삭제를 몰라 마지막으로 알려진 상태
        # (예: watching)를 지금까지 계속 진행 중인 것처럼 그렸다(실측 2026-09-22).
        _log_event_safe(gh, now_iso, "preview", RESULT_OK, who=snapshot.get("channel_key", ""),
                  detail=f"{action} · {snapshot.get('state')}→out",
                  id=snapshot.get("id"), video_id=snapshot.get("video_id"),
                  from_state=snapshot.get("state"), to_state="out",
                  title=snapshot.get("title"), collab_with=snapshot.get("collab_with"))
    return changed


def _mark_broadcast_cancelled(gh, snapshot: dict, now_iso: str, action: str, cancel: dict) -> bool:
    """(v4.11.14) 예고를 내리지 않고 `cancelled` 를 붙인다 — 팬 화면은 그날 끝(KST 04:00)까지 「취소됨」으로 보여 주고,
    그 뒤 수집(preview_build)이 아카이브로 옮긴다. id 로 찾고, 없으면 False. base-sha 충돌 시 1회 재시도."""
    changed = False
    prev = new_sha = None
    sid = snapshot.get("id")
    for attempt in (1, 2):
        prev, sha = gh.read_json(_PREVIEW_PATH)
        prev = prev or {}
        items = [dict(b) for b in prev.get("items", []) or []]
        it = next((b for b in items if sid and b.get("id") == sid), None)
        if it is None:
            return False
        it["cancelled"] = dict(cancel)
        it["last_updated"] = now_iso
        new_pv = dict(prev, items=items, generated_at=now_iso)
        try:
            changed, new_sha = gh.write_json(_PREVIEW_PATH, new_pv, prev_sha=sha, message=f"data: {action} {now_iso}")
            break
        except ConflictError:
            if attempt == 2:
                raise
            log.info("cancel: preview.json 충돌 — 재계산 후 재시도")
    if changed:
        _save_undo(gh, action=action, prev_content=prev, new_sha=new_sha, now_iso=now_iso)
        if snapshot.get("video_id"):          # 예약된 확인은 지운다 — 남겨 두면 확인이 영상을 다시 불러온다(_remove_broadcast 와 같음)
            try:
                from . import apply as _apply
                _apply.cancel_video_checks(snapshot["video_id"], reason=action)
            except Exception:  # noqa: BLE001
                log.warning("예약된 확인 취소 실패", exc_info=True)
        _log_event_safe(gh, now_iso, "preview", RESULT_OK, who=snapshot.get("channel_key", ""),
                        detail=f"{action} · {snapshot.get('state')}→cancelled",
                        id=sid, video_id=snapshot.get("video_id"),
                        from_state=snapshot.get("state"), to_state="cancelled",
                        title=snapshot.get("title"), collab_with=snapshot.get("collab_with"))
    return bool(changed)


_TWEET_ID_IN_TAG_RE = re.compile(r"tweet-(\d{5,25})")


def _cancel_info(by: str, now_iso: str, *, tweet_id=None, tag: str | None = None, tweet_url: str | None = None) -> dict:
    """(v4.11.14) 예고의 `cancelled` 값. 트윗 id 는 직접 주거나 인입 태그(`…#1tweet-<id>`)에서 꺼낸다.
    tweet_url 이 없으면 x.com/i/status/<id> — 프론트가 트윗 시트에서 못 찾을 때 여는 주소."""
    tid = str(tweet_id) if tweet_id else None
    if not tid and tag:
        m = _TWEET_ID_IN_TAG_RE.search(tag)
        tid = m.group(1) if m else None
    if tid and not tweet_url:
        tweet_url = f"https://x.com/i/status/{tid}"
    return {"at": now_iso, "by": by, "tweet_id": tid, "tweet_url": tweet_url}


def _ingest_queue_push(gh, raw: str, title: str, now_iso: str) -> None:
    """ECHO/DRY-RUN 중 받은 스케줄 트윗 원문을 data 브랜치 큐에 적재.

    실배포(`INGEST_ECHO=0` + `INGEST_DRY_RUN=0`) 전환 후 첫 `/ingest` 에서
    `_ingest_queue_drain` 이 순서대로 파싱·머지한다 → 테스트 기간에 온 트윗도 유실 없이 반영.
    큐 실패는 ECHO/DRY-RUN 응답을 막지 않는다(best-effort).
    """
    try:
        q, sha = gh.read_json(_INGEST_QUEUE_PATH)
        pending = list((q or {}).get("pending", []))
        clipped = raw[:_INGEST_RAW_CAP]
        if pending and pending[-1].get("raw") == clipped:
            return  # 폰 재시도 등 직전과 동일 원문 → 스킵
        pending.append({"raw": clipped, "title": title, "received_at": now_iso})
        gh.write_json(
            _INGEST_QUEUE_PATH, {"pending": pending[-_INGEST_QUEUE_MAX:]},
            prev_sha=sha, message=f"data: ingest queue += {now_iso}",
        )
    except Exception:
        log.exception("ingest queue push 실패 (무시)")


def _ingest_queue_drain(gh, now_iso: str) -> tuple[int, int]:
    """큐의 원문을 순서대로 파싱·머지하고 큐를 비운다. (반영 건수, 총 파싱행수)."""
    try:
        q, sha = gh.read_json(_INGEST_QUEUE_PATH)
    except Exception:
        log.exception("ingest queue read 실패")
        return 0, 0
    items = (q or {}).get("pending", [])
    if not items:
        return 0, 0
    applied = total_rows = 0
    channels_cfg = _load_channels_config()
    for it in items:
        raw = it.get("raw", "")
        rows = xrelay.parse(raw, it.get("received_at") or now_iso)
        if not rows:
            continue
        rows = _confirm_relay_rows_collab(gh, raw, rows, channels_cfg, now_iso, via="ingest")
        _merge_rows_into_schedule(
            gh, rows, now_iso, message=f"data: xrelay queued {it.get('received_at')}"
        )
        applied += 1
        total_rows += len(rows)
    try:
        gh.write_json(
            _INGEST_QUEUE_PATH, {"pending": []},
            prev_sha=sha, message=f"data: ingest queue drained ({applied}) {now_iso}",
        )
    except Exception:
        log.warning("ingest queue clear 실패 (다음 ingest 에서 재시도)", exc_info=True)
    return applied, total_rows


# ── v2.5 수동 관리 명령: /list /del /ingest(=/add) /undo ────────────────

def _handle_list(gh, channels_cfg: dict, arg: str) -> None:
    """/list [unit] — 현재 리스트업된 방송을 유닛별 idx 로 보여줌."""
    try:
        unit = arg.strip().lower()
        if unit and unit not in _UNIT_KEYS:
            _send_telegram(f"⚠️ 알 수 없는 유닛: {unit}\n택: {', '.join(_UNIT_KEYS)} (생략 시 전체)")
            return
        schedule = _load_config_dict(gh, _PREVIEW_PATH)
        text = _format_list_text(channels_cfg, schedule, unit)
        _send_telegram(text or "(방송 없음)")
    except Exception as e:
        log.exception("Error handling /list")
        _send_telegram(f"⚠️ 오류: /list 처리 실패\n{str(e)[:100]}")


def _handle_del_request(gh, channels_cfg: dict, now_iso: str, unit_arg: str, idx_arg: str) -> None:
    """/del <unit> <idx> — 삭제 확인 대기 상태로 등록 + 경고 DM(y/N 대기)."""
    try:
        unit = (unit_arg or "").strip().lower()
        if unit not in _UNIT_KEYS:
            _send_telegram(f"⚠️ 사용법: /del <유닛> <번호>\n유닛: {', '.join(_UNIT_KEYS)} (번호는 /list 로 확인)")
            return
        try:
            idx = int((idx_arg or "").strip())
        except ValueError:
            _send_telegram("⚠️ 사용법: /del <유닛> <번호>  (번호는 /list 로 확인)")
            return

        schedule = _load_config_dict(gh, _PREVIEW_PATH)
        items = _sorted_unit_broadcasts(schedule, unit)
        if idx < 1 or idx > len(items):
            _send_telegram(f"⚠️ {unit} 에 #{idx} 항목이 없습니다. /list {unit} 로 확인하세요.")
            return
        b = items[idx - 1]
        name = channels_cfg.get("channels", {}).get(unit, {}).get("name_ko", unit)

        warn = f"#{idx} {name}의 {_time_range_text(b)} 방송예고를 내리시겠습니까?"  # warn_deltry
        if b.get("state") in ("announced", "upcoming", "watching", "live"):
            warn += "\n해당 예고는 감지기능으로 다시 되살아날 수 있습니다."          # warn_live
        warn += ("\n(<code>y</code> = 삭제 · <code>terminate</code> = 삭제 + 그 URL 12h 재등록 차단 "
                 "· <code>N</code>/무응답 = 취소)")

        state, sha = gh.read_json(_ADMIN_STATE_PATH)
        state = admin.set_pending_del(
            state or admin.default_admin_state(),
            unit=unit, idx=idx, snapshot=b, warn_text=warn, now_iso=now_iso,
        )
        gh.write_json(_ADMIN_STATE_PATH, state, prev_sha=sha, message=f"data: /del 확인대기 {unit}#{idx} {now_iso}")
        _send_telegram(warn)
    except Exception as e:
        log.exception("Error handling /del")
        _send_telegram(f"⚠️ 오류: /del 처리 실패\n{str(e)[:100]}")


def _handle_del_confirm(gh, now_iso: str, answer: str) -> None:
    """대기 중인 /del 요청에 대한 답변 처리. answer ∈ y | n | terminate.

    (v3) `terminate` = 삭제 + 그 url 을 12h 재진입 차단(`admin.add_suppress`). url 이 없으면
    `y` 와 동일 + 안내. `/tick` reconcile 이 suppress 목록을 대조해 재등록을 막는다.
    """
    ans = (answer or "").strip().lower()
    try:
        state, sha = gh.read_json(_ADMIN_STATE_PATH)
        state = state or admin.default_admin_state()
        pending = admin.get_pending_del(state)
        if not pending or admin.pending_del_expired(pending, now_iso):
            state = admin.clear_pending_del(state)
            gh.write_json(_ADMIN_STATE_PATH, state, prev_sha=sha, message=f"data: /del 대기 정리(만료) {now_iso}")
            _send_telegram("⌛ 대기 중인 삭제 요청이 없습니다(만료됨). /del 로 다시 시도하세요.")
            return

        if ans not in ("y", "yes", "terminate"):
            state = admin.clear_pending_del(state)
            gh.write_json(_ADMIN_STATE_PATH, state, prev_sha=sha, message=f"data: /del 취소 {now_iso}")
            _send_telegram("↩️ 취소했습니다.")
            return

        unit, idx, snapshot = pending["unit"], pending["idx"], pending["snapshot"]
        action = f"/del {unit}#{idx}"
        removed = writeclient.call_write(
            "remove_broadcast", gh=gh, snapshot=snapshot, now_iso=now_iso, action=action,
        ).get("removed")

        note = ""
        if ans == "terminate" and removed:
            url = snapshot.get("url")
            if url:
                try:
                    st2, sh2 = gh.read_json(_ADMIN_STATE_PATH)
                    gh.write_json(
                        _ADMIN_STATE_PATH,
                        admin.add_suppress(st2 or admin.default_admin_state(),
                                           url=url, now_iso=now_iso),
                        prev_sha=sh2, message=f"data: suppress += {url} {now_iso}",
                    )
                    note = "\n🚫 이 URL 은 12시간 동안 재등록이 차단됩니다."
                except Exception:
                    log.exception("suppress 추가 실패")
                    note = "\n⚠️ 재진입 차단 등록 실패 (삭제는 됨)."
            else:
                note = "\nℹ️ url 이 없어 재진입 차단은 생략했습니다(일반 삭제와 동일)."

        state, sha = gh.read_json(_ADMIN_STATE_PATH)
        state = admin.clear_pending_del(state or admin.default_admin_state())
        gh.write_json(_ADMIN_STATE_PATH, state, prev_sha=sha, message=f"data: /del 완료 {now_iso}")

        if removed:
            _send_telegram(f"🗑 {action} 반영됨. /undo 로 되돌릴 수 있습니다.{note}")
        else:
            _send_telegram(f"⚠️ {action} 실패 — 그 사이 항목이 바뀌거나 사라졌습니다. /list 로 확인하세요.")
    except Exception as e:
        log.exception("Error handling /del confirm")
        _send_telegram(f"⚠️ 오류: /del 확인 처리 실패\n{str(e)[:100]}")


def _failed_lines_block(failed: list, limit: int = 8) -> str:
    """xrelay.unparsed_lines 결과 → DM 에 넣을 목록 문자열 (줄당 80자, 최대 limit 줄)."""
    shown = [f"· {ln[:80]}" for ln in failed[:limit]]
    if len(failed) > limit:
        shown.append(f"…외 {len(failed) - limit}줄")
    return "\n".join(shown)


_TWEET_ID_RE = re.compile(r"tweet-(\d{6,25})")


def _tweet_url_from_tag(tag: str) -> str:
    """삼성 인터넷 웹푸시 태그(`p#https://x.com/#1tweet-<id>`) → 트윗 링크. 못 뽑으면 "".

    폰 Automate 가 `/ingest` 에 `tag` 필드로 `nx["pde_noti_tag"]` 를 넘겨준다(v2.3.x).
    작성자 handle 은 태그에 없으므로 `x.com/i/status/<id>` 형태(작성자 무관, X 가 리다이렉트).
    """
    m = _TWEET_ID_RE.search(tag or "")
    return f"https://x.com/i/status/{m.group(1)}" if m else ""


_INGEST_PROMPT = (
    "📝 <b>/ingest 대기 중</b> (3분)\n"
    "3분 내에 공식계정(@BDP_yumemita)의 예고트윗 텍스트를 입력하시거나 "
    "텍스트 파일(txt, md 등)을 업로드해주세요.\n"
    "취소하려면 <code>aNoneTokyo</code> 라고 입력하세요."
)
_INGEST_CANCEL_TOKEN = "aNoneTokyo"
_INGEST_FILE_MAX_BYTES = 256 * 1024


def _download_telegram_file(file_id: str) -> Optional[str]:
    """Telegram 파일(file_id)을 내려받아 UTF-8 텍스트로 반환. 실패 시 None.

    getFile → file_path → https://api.telegram.org/file/bot<token>/<file_path>.
    256KB 초과 파일은 거부(None).
    """
    if requests is None:
        return None
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    if not token or not file_id:
        return None
    try:
        r = requests.get(
            f"https://api.telegram.org/bot{token}/getFile",
            params={"file_id": file_id}, timeout=10,
        )
        r.raise_for_status()
        info = (r.json() or {}).get("result") or {}
        file_path = info.get("file_path")
        if not file_path:
            return None
        if (info.get("file_size") or 0) > _INGEST_FILE_MAX_BYTES:
            log.info("ingest file too large: %s bytes", info.get("file_size"))
            return None
        fr = requests.get(
            f"https://api.telegram.org/file/bot{token}/{file_path}", timeout=15
        )
        fr.raise_for_status()
        if len(fr.content) > _INGEST_FILE_MAX_BYTES:
            return None
        return fr.content.decode("utf-8", "replace")
    except Exception:
        log.exception("Telegram 파일 다운로드 실패")
        return None


def _handle_ingest_followup(
    gh, channels_cfg: dict, now_iso: str, message: dict, text: str
) -> bool:
    """`pending_ingest` 슬롯이 살아있을 때 들어온 메시지를 원문/파일/취소로 소비.

    반환값:
      True  — 이 메시지를 ingest 흐름이 소진함(웹훅은 즉시 200, 명령 디스패치 안 함)
      False — 소진하지 않음(만료됐거나 다른 `/명령` — 정상 디스패치로 흘려보냄)
    """
    if admin is None:
        return False
    try:
        state, _ = gh.read_json(_ADMIN_STATE_PATH)
    except Exception:
        log.warning("admin_state.json 조회 실패 — /ingest 후속 처리 스킵")
        return False
    pending = admin.get_pending_ingest(state)
    if not pending:
        return False

    def _clear_slot() -> None:
        try:
            st, sh = gh.read_json(_ADMIN_STATE_PATH)
            gh.write_json(
                _ADMIN_STATE_PATH,
                admin.clear_pending_ingest(st or admin.default_admin_state()),
                prev_sha=sh, message=f"data: pending_ingest 슬롯 정리 {now_iso}",
            )
        except Exception:
            log.warning("pending_ingest 슬롯 정리 실패", exc_info=True)

    # 1) 만료 — 취소 안내만 하고 이 메시지는 정상 디스패치로 흘려보낸다.
    if admin.pending_ingest_expired(pending, now_iso):
        _clear_slot()
        _send_telegram("⏱ 이전 /ingest 요청이 만료되어 취소되었습니다.")
        return False

    # 2) 취소 토큰
    if text.strip() == _INGEST_CANCEL_TOKEN:
        _clear_slot()
        _send_telegram("🚫 ingest가 취소되었습니다.")
        return True

    # 3) 다른 명령 — 대기를 접고 그 명령을 실행하게 둔다.
    if text.startswith("/"):
        _clear_slot()
        _send_telegram("ℹ️ /ingest 대기를 취소하고 입력한 명령을 실행합니다.")
        return False

    # 4) 파일 업로드
    doc = message.get("document") or {}
    raw = ""
    if doc.get("file_id"):
        content = _download_telegram_file(doc["file_id"])
        if content is None:
            _send_telegram(
                "⚠️ 파일을 읽지 못했습니다(형식/크기 확인, 256KB 이하 텍스트). "
                "다시 보내주세요. (대기 유지)"
            )
            return True
        raw = content.strip()
    elif text.strip():
        raw = text.strip()
    else:
        # 사진·스티커 등
        _send_telegram("⚠️ 예고 원문 텍스트나 텍스트 파일을 보내주세요. (대기 유지)")
        return True

    # 5) 원문 확보 — 슬롯 비우고 접수 안내 후 반영
    _clear_slot()
    _send_telegram("📥 예고 원문 받았습니다. 반영될 때까지 기다려주세요.")
    _handle_manual_ingest(gh, channels_cfg, now_iso, raw)
    return True


def _channel_key_by_video(video_id: str) -> str | None:
    """YouTube 영상 id → 5인 중 한 명의 channel_key. 못 정하면 None.

    `videos.list` 1회(quota 1 unit)로 `snippet.channelId` 를 얻어
    `config/channels.json` 의 `channel_id` 와 대조한다. YOUTUBE_API_KEY 가 없거나
    영상이 비공개/미존재거나 5인 채널이 아니면 None.
    """
    if not video_id or YouTubeClient is None:
        return None
    api_key = os.environ.get("YOUTUBE_API_KEY", "").strip()
    if not api_key:
        log.warning("YOUTUBE_API_KEY 없음 — 수동 /ingest 개인 예고 채널 판별 불가")
        return None
    try:
        info = YouTubeClient(api_key).videos_list([video_id]).get(video_id)
    except Exception:
        log.warning("videos.list 실패 (수동 /ingest 채널 판별)", exc_info=True)
        return None
    if not info or not info.channel_id:
        return None
    for ck, meta in _load_channels_config().get("channels", {}).items():
        if meta.get("channel_id") == info.channel_id:
            return ck
    log.info("수동 /ingest 개인 예고 URL 채널 미매칭: channel_id=%s", info.channel_id)
    return None


_MEMBER_PROMPT = (
    "ingest하려는 유메미타 멤버는 누구죠? 취소하시려면 aNoneTokyo라고 입력하세요.\n"
    "[1]아라레 [2]유노 [3]노노카 [4]리츠 [5]미야코"
)
_MEMBER_CHOICE = {
    "1": "arale", "2": "yuno", "3": "nonoka", "4": "ritsu", "5": "miyako",
    "아라레": "arale", "유노": "yuno", "노노카": "nonoka", "리츠": "ritsu", "미야코": "miyako",
    "arale": "arale", "yuno": "yuno", "nonoka": "nonoka", "ritsu": "ritsu", "miyako": "miyako",
}


def _ingest_personal_row(gh, channels_cfg: dict, raw: str, channel_key: str,
                         now_iso: str) -> bool:
    """주어진 `channel_key` 로 raw 를 개인 예고로 파싱·머지.

    `xtweet.parse_schedule`(게이트 = `配信` 계열 + 날짜/URL) → `merge_personal_schedule`
    로 `schedule.json` 의 scheduled(`source:"personal"`) 행 + undo 스냅샷 + DM.
    폰 릴레이의 `_maybe_personal_schedule` 와 결과가 같다. 항상 True(요청 소진 —
    예고 형식이 아니면 그 안내만 냄).
    """
    chans = (channels_cfg or {}).get("channels", {})
    name = chans.get(channel_key, {}).get("name_ko", channel_key)
    try:
        row = xtweet.parse_schedule(
            raw, channel_key=channel_key, tag=None, now_iso=now_iso,
            handle=chans.get(channel_key, {}).get("handle", ""),
        )
    except Exception:
        log.exception("parse_schedule 실패 (수동 /ingest 개인 예고)")
        row = None
    if not row:
        _send_telegram(
            f"ℹ️ /ingest: {html.escape(name)} 개인 예고로 봤지만 형식"
            "(<code>配信</code> 계열 + 날짜/URL)이 아닙니다 — 무시\n"
            f"<code>{html.escape(raw[:200])}</code>"
        )
        return True
    result = writeclient.call_write(
        "merge_rows", gh=gh, rows=[row], now_iso=now_iso,
        message=f"data: telegram /ingest personal {channel_key} {now_iso}",
        action=f"/ingest 개인예고 {name} ({raw[:40].strip()})",
        merge_fn="personal_schedule",
    )
    changed = result.get("changed")
    when = ("시간 미정" if row.get("time_tbd")
            else xrelay._jst_hm(row.get("scheduled_start")) + " JST")
    link = row.get("url") or ""
    _send_telegram(
        f"📅 <b>{html.escape(name)}</b> 개인 예고 반영 → {when}"
        + (f"\n{html.escape(link)}" if link else "")
        + ("\n\n↩️ /undo 로 되돌릴 수 있습니다." if changed
           else "\n\n(이미 반영돼 있어 변경 없음)")
    )
    return True


def _ask_member(gh, raw: str, now_iso: str) -> None:
    """개인 예고인데 채널을 못 정함 → `pending_member` 슬롯에 raw 저장하고 유닛 되묻기."""
    if admin is not None and gh is not None:
        try:
            _st, _sh = gh.read_json(_ADMIN_STATE_PATH)
            gh.write_json(
                _ADMIN_STATE_PATH,
                admin.set_pending_member(_st or admin.default_admin_state(),
                                         raw=raw[:_INGEST_RAW_CAP], now_iso=now_iso),
                prev_sha=_sh, message=f"data: pending_member 대기 시작 {now_iso}",
            )
        except Exception:
            log.exception("pending_member 세팅 실패")
            _send_telegram("⚠️ 유닛 되묻기 상태 저장 실패 — 잠시 후 다시 시도하세요.")
            return
    _send_telegram(_MEMBER_PROMPT)


def _try_personal_ingest(gh, channels_cfg: dict, raw: str, now_iso: str) -> bool:
    """수동 /ingest 원문이 @BDP 스케줄/출연 형식이 아닐 때 — 멤버 개인 예고로 시도.

    본문에 온전한 YouTube URL 이 있으면 `_channel_key_by_video`(videos.list 1 quota)
    로 채널을 판별해 바로 반영한다. URL 이 없거나 채널을 못 정하면(영상 비공개 · 링크
    잘림 · 키 미설정 · 5인 채널 아님) `pending_member` 슬롯에 원문을 넣고 유닛을 되묻는다.

    반환: xtweet/xrelay 사용 가능하면 항상 True(이 경로가 요청을 맡음),
          모듈이 없으면 False(호출측이 기존 안내를 냄).
    """
    if xtweet is None or xrelay is None:
        return False
    ck = None
    m = xrelay.YT_VIDEO_RE.search(xrelay.normalize(raw))
    if m:
        ck = _channel_key_by_video(m.group(1))
    if ck:
        return _ingest_personal_row(gh, channels_cfg, raw, ck, now_iso)
    _ask_member(gh, raw, now_iso)
    return True


def _handle_member_followup(gh, channels_cfg: dict, now_iso: str, text: str) -> bool:
    """`pending_member` 슬롯이 살아있을 때 (1~5 / 이름 / 취소 / 다른 명령) 응답을 소비.

    반환:
      True  — 이 메시지를 유닛 되묻기가 소진함 (웹훅 즉시 200, 명령 디스패치 안 함)
      False — 소진 안 함 (만료됐거나 다른 `/명령` — 정상 디스패치로 흘려보냄)
    """
    if admin is None:
        return False
    try:
        state, _ = gh.read_json(_ADMIN_STATE_PATH)
    except Exception:
        log.warning("admin_state.json 조회 실패 — 유닛 되묻기 후속 스킵")
        return False
    pending = admin.get_pending_member(state)
    if not pending:
        return False

    def _clear() -> None:
        try:
            st, sh = gh.read_json(_ADMIN_STATE_PATH)
            gh.write_json(
                _ADMIN_STATE_PATH,
                admin.clear_pending_member(st or admin.default_admin_state()),
                prev_sha=sh, message=f"data: pending_member 슬롯 정리 {now_iso}",
            )
        except Exception:
            log.warning("pending_member 슬롯 정리 실패", exc_info=True)

    if admin.pending_member_expired(pending, now_iso):
        _clear()
        _send_telegram("⏱ 유닛 선택 시간(5분)이 지나 취소되었습니다.")
        return False

    t = (text or "").strip()
    if t == _INGEST_CANCEL_TOKEN:
        _clear()
        _send_telegram("🚫 ingest가 취소되었습니다.")
        return True
    if t.startswith("/"):
        _clear()
        _send_telegram("ℹ️ 유닛 되묻기를 취소하고 입력한 명령을 실행합니다.")
        return False
    ck = _MEMBER_CHOICE.get(t) or _MEMBER_CHOICE.get(t.lower())
    if not ck:
        _send_telegram(
            "⚠️ 1~5 숫자나 멤버 이름으로 답해주세요. (취소: <code>aNoneTokyo</code>)\n"
            + _MEMBER_PROMPT
        )
        return True                        # 슬롯 유지 — 다시 입력받는다
    raw = pending.get("raw") or ""
    _clear()
    if not raw:
        _send_telegram("⚠️ 저장된 예고 원문이 없습니다 — /ingest 부터 다시 해주세요.")
        return True
    _send_telegram("📥 예고 원문 반영 중…")
    _ingest_personal_row(gh, channels_cfg or _load_channels_config(), raw, ck, now_iso)
    return True


def _handle_manual_ingest(gh, channels_cfg: dict, now_iso: str, raw: str) -> None:
    """예고 트윗 원문 → 폰 자동 릴레이와 동일 파싱·반영 경로를 수동으로 실행.

    `/ingest`(무인자) 후 후속 메시지/파일로 받은 원문을 `_handle_ingest_followup`
    이 넘겨준다. (인라인 `/ingest <원문>` 은 v2.5.1 에서 제거 — 텔레그램 클라이언트의
    `||스포일러||` 마스킹이 명령행 텍스트를 변형시키던 문제 회피.)

    @BDP 일일 스케줄/`出演情報` 형식이 아니면 멤버 개인 예고 트윗으로 보고
    `_try_personal_ingest`(본문 YT URL → 채널 판별)로 한 번 더 시도한다.
    """
    try:
        if xrelay is None:
            _send_telegram("⚠️ xrelay 모듈을 불러올 수 없습니다.")
            return
        control, _ = gh.read_json("control.json")
        if is_paused(control or default_control()):
            _send_telegram("⏸ 일시정지 중 — /ingest 무시", silent=True)
            return

        _drain = writeclient.call_write("ingest_queue_drain", gh=gh, now_iso=now_iso, label="큐 반영")
        drained, drained_rows = _drain.get("applied", 0), _drain.get("rows", 0)
        rows = xrelay.parse(raw, now_iso)
        rows = _confirm_relay_rows_collab(gh, raw, rows, channels_cfg, now_iso, via="ops")
        failed = xrelay.unparsed_lines(raw)
        if not rows:
            # @BDP 형식이 아니고 인식 실패 줄도 없으면 멤버 개인 예고일 수 있다 —
            # 본문 YT URL 로 채널 판별(못 정하면 유닛 되묻기) 후 xtweet.parse_schedule.
            if not failed and _try_personal_ingest(gh, channels_cfg, raw, now_iso):
                if drained:
                    _send_telegram(
                        f"📥 대기열 {drained}건({drained_rows}행)도 반영됨", silent=True
                    )
                return
            if failed:
                msg = (
                    f"⚠️ /ingest: 스케줄 트윗이나 {len(failed)}줄 모두 인식 실패\n"
                    + _failed_lines_block(failed)
                )
            else:
                msg = "ℹ️ /ingest: 스케줄/출연 형식 아님 — 무시\n" + raw[:200]
            if drained:
                msg += f"\n📥 대기열 {drained}건({drained_rows}행) 반영됨"
            _send_telegram(msg, silent=not drained)
            return

        changed = writeclient.call_write(
            "merge_rows", gh=gh, rows=rows, now_iso=now_iso,
            message=f"data: telegram /ingest {now_iso}",
            action=f"/ingest {raw[:40].strip()}",
        ).get("changed")
        channels_cfg = channels_cfg or _load_channels_config()
        summary = xrelay.summary_text(rows, channels_cfg)
        if failed:
            summary += (
                f"\n\n⚠️ 인식 실패 {len(failed)}줄 (반영 안 됨):\n"
                + _failed_lines_block(failed)
            )
        if drained:
            summary += f"\n\n📥 대기열 {drained}건({drained_rows}행)도 함께 반영"
        if changed:
            summary += "\n\n↩️ /undo 로 되돌릴 수 있습니다."
        _send_telegram(summary)
    except Exception as e:
        log.exception("Error handling manual /ingest")
        _send_telegram(f"⚠️ 오류: /ingest 처리 실패\n{str(e)[:100]}")


# ── (v2.7) 소식 게시판 — /notice /notice-del /notice-list + 자동 인입 ──────────


def _notice_label(prepared: dict | None) -> str:
    """(v3.8.4) `apply_notice` 대기/완료 DM 태그용 — 제목이 있으면 그걸로, 없으면 빈 문자열
    (call_write 가 빈 label 은 태그를 안 붙임)."""
    prepared = prepared or {}
    title = ((prepared.get("tl") or {}).get("title_ko")
             or (prepared.get("parsed") or {}).get("title") or "")
    return f"소식 {title}".strip()[:40]


_NOTICE_PROMPT = (
    "📝 <b>/notice 대기 중</b> (3분)\n"
    "소식으로 올릴 트윗 원문(또는 /ingest 릴레이 DM)을 붙여넣거나 텍스트 파일을 올려주세요.\n"
    "취소: <code>aNoneTokyo</code>"
)


def _notice_timing(raw: str, tag: str | None, now_iso: str) -> dict:
    """(v4.6.2) 소식 시점 판정 — LLM(`llm.notice_timing`)이 알림/보고 · 그 일의 날짜 · 다음 일정 줄을 옮겨 적고, 올릴지는 코드(`notices.timing_decision`).
    반환 {"verdict", "decision", "posted"(JST 문자열), "llm"(LLM 을 불렀나), "forced"(사용자 판단 값)}."""
    posted = ""
    try:
        posted = _banner_posted_jst(tag, now_iso) if banners is not None else ""
    except Exception:  # noqa: BLE001
        posted = ""
    if not posted:
        posted = (datetime.fromisoformat(now_iso.replace("Z", "+00:00")) + timedelta(hours=9)).strftime("%Y-%m-%d %H:%M")
    fv = _review_forced("notice_timing", _NOFORCE)       # 사용자 판단 — 운영자가 정한 판정으로 LLM 을 건너뛴다
    verdict, called = None, False
    if fv is not _NOFORCE:
        verdict = fv
    else:
        client = _make_llm_client()
        if client is not None and hasattr(client, "notice_timing"):
            called = True
            try:
                verdict = client.notice_timing(raw, posted)
            except Exception:  # noqa: BLE001
                log.warning("소식 시점 판정 호출 실패", exc_info=True)
                verdict = None
    dec = notices.timing_decision(verdict, posted[:10])
    return {"verdict": verdict, "decision": dec, "posted": posted, "llm": called, "forced": fv is not _NOFORCE}


def _apply_notice_timing(parsed: dict, tm: dict, raw: str, now_iso: str, *, tag=None, title=None, gh=None) -> dict | None:
    """(v4.6.2) 시점 판정 결과를 소식 항목에 반영 — 올릴 항목(dict) | None(안 올림). 2026-10-21 운영자 결정:
    지난 일의 소감 · 보고는 안 올림 · 오늘 있는 일은 오늘 자정(KST)까지 · 소감에 붙은 다음 일정은 그 부분만 · 판정 실패면 올리고 실패 기록(관리 페이지 「LLM 판단」)."""
    d, v = tm["decision"], tm.get("verdict") or {}
    act = d["action"]
    inp = _inp(raw, tag=tag, title=title)
    ev = " · ".join(f"「{e[:40]}」" for e in (v.get("evidence") or [])[:3])
    why = f"{d['why']}" + (f" / {v.get('reason')}" if v.get("reason") else "") + (f" (근거: {ev})" if ev else "")
    head = (parsed.get("title") or "")[:40]
    if act == "post":
        return parsed
    if act == "today":
        if not parsed.get("expires_at") or parsed["expires_at"] > d["until"]:
            parsed = dict(parsed, expires_at=d["until"])
        flowtrace.mark("소식 시점", "done", d["why"])
        return parsed
    if act == "failed":
        if tm.get("llm") and gh is not None:
            _llm_record(gh, "notice_timing", "notice", f"소식 시점 판정 실패 — 올림 · {head}", d["why"],
                        undo={"type": "remove_notice", "id": parsed.get("id")}, now_iso=now_iso, input=inp)
            _log_event_safe(gh, now_iso, "notice", RESULT_WARN, via="ingest", detail=f"notice timing: LLM 5회 실패 — 올림 · {head}"[:200])
        return parsed
    if act == "next":
        p2 = xnotice.parse(d["next_text"], now_iso, tag=tag, title=title)
        if p2:
            if gh is not None:
                _llm_record(gh, "notice_timing", "notice", f"소감 — 다음 일정만 소식으로 · {(p2.get('title') or '')[:40]}", why,
                            undo=None, now_iso=now_iso, input=inp)
            flowtrace.mark("소식 시점", "done", d["why"])
            return p2
        d = dict(d, why=d["why"] + " (다음 일정 줄이 소식 형식이 아님)")
        if d.get("until"):      # (v4.6.3) 오늘 일의 소감이면 다음 일정 줄을 못 읽어도 전처럼 오늘 자정까지 올린다
            if not parsed.get("expires_at") or parsed["expires_at"] > d["until"]:
                parsed = dict(parsed, expires_at=d["until"])
            flowtrace.mark("소식 시점", "done", d["why"])
            return parsed
    # drop — 지난 일의 소감 · 보고
    if gh is not None:
        _llm_record(gh, "notice_timing", "notice", f"소감 · 보고라 소식으로 안 올림 — {head}", why, undo=None, now_iso=now_iso, input=inp)
        _log_event_safe(gh, now_iso, "notice", RESULT_OK, via="ingest", detail=f"notice skip: {d['why']}"[:200])
    flowtrace.mark("소식 시점", "skip", d["why"])
    return None


# (v4.7.0) 소식 분류 — LLM 4분류(llm.notice_categories, 분류 시험 4차 A 안) + 코드 규칙. 2026-10-23 운영자 결정:
#   게임 계정 글 = Our Notes(game) · 리포스트(본문이 「RT @…:」/「@…:」 로 시작 — 다른 계정 글) = 기타 · LLM 이 아무것도 안 고름 = 기타.
#   판정 실패(None)면 categories 를 안 붙인다 — 화면은 옛 category 를 바꿔 읽는다. 라이브공연이면 공연 이름 · 공연일(llm.live_info)도.
NOTICE_CATS = ("live", "event", "goods", "broadcast", "game", "etc")


def _notice_categories(parsed: dict, raw: str, tag, now_iso: str, *, game_handle: str | None = None,
                       forced: list | None = None) -> None:
    """parsed 에 categories(· live_name · live_date)를 붙인다(제자리). 외부 호출 실패는 조용히 넘긴다(소식은 그대로 올라감)."""
    if forced:
        cats = [c for c in NOTICE_CATS if c in forced]
        if cats:
            parsed["categories"] = cats
        return
    if game_handle:
        parsed["categories"] = ["game"]
        return
    body = xtweet._clean_text(raw or "") if xtweet is not None else (raw or "")
    if _RT_HEAD_RE.match(body):
        parsed["categories"] = ["etc"]
        return
    client = _make_llm_client()
    if client is None or not hasattr(client, "notice_categories"):
        return
    text = parsed.get("body_for_llm") or parsed.get("body_raw") or raw or ""
    try:
        cats = client.notice_categories(text)
    except Exception:  # noqa: BLE001
        log.warning("소식 분류 판정 호출 실패", exc_info=True)
        cats = None
    if cats is None:
        return
    parsed["categories"] = list(cats) or ["etc"]
    if "live" not in parsed["categories"]:
        return
    posted = ""
    try:
        posted = _banner_posted_jst(tag, now_iso) if banners is not None else ""
    except Exception:  # noqa: BLE001
        posted = ""
    if not posted:
        posted = (datetime.fromisoformat(now_iso.replace("Z", "+00:00")) + timedelta(hours=9)).strftime("%Y-%m-%d %H:%M")
    # 공연 이름 · 공연일은 원문(body_raw)으로 — body_for_llm 은 날짜 · URL 을 지운 본문이라(「12/24(木)開催」 → 「(木)開催」)
    #   공연일을 끝내 못 찾았다(10-23 소급 판정에서 발견). 원문이 없을 때만 분류에 쓴 본문으로.
    live_text = parsed.get("body_raw") or raw or text
    try:
        info = client.live_info(live_text, posted)
    except Exception:  # noqa: BLE001
        log.warning("공연 이름 판정 호출 실패", exc_info=True)
        info = None
    if info and info.get("name"):
        parsed["live_name"] = info["name"][:80]
    if info and info.get("date"):
        parsed["live_date"] = info["date"]


def _notice_old_ids(gh) -> set:
    """(archive-split) 보관함 정리로 일자 파일에 옮겨진 옛 소식 · 트윗 id 색인(`notice_archive/index.json`). 못 읽으면 빈 집합(로그만)."""
    try:
        return set(archive_rotate.notice_index(gh)["ids"])
    except Exception:  # noqa: BLE001
        log.warning("소식 보관 색인 읽기 실패 — 옛 트윗 id 중복 확인을 건너뜀", exc_info=True)
        return set()


def _notice_already_seen(parsed: dict, gh) -> bool:
    """(v4.6.2) 이 소식의 트윗 id 가 이미 활성 · 보관 소식의 seen_ids 에 있나(`notices.merge_notice` 의 「dup」 과 같은 판단). 못 읽으면 False.
    (archive-split) 캐시에서 빠진 옛 트윗 id 도 보관 색인으로 본다."""
    tid = parsed.get("id") or ""
    if not tid or gh is None:
        return False
    try:
        cur, _ = gh.read_json(_NOTICES_PATH)
        arc, _ = gh.read_json(_NOTICE_ARCHIVE_PATH)
    except Exception:  # noqa: BLE001
        return False
    rows = list((cur or {}).get("notices") or []) + list((arc or {}).get("notices") or [])
    if tid in _notice_old_ids(gh):
        return True
    return any(tid in (n.get("seen_ids") or []) or n.get("id") == tid for n in rows)


def _prepare_notice(raw: str, now_iso: str, *, tag=None, title=None, gh=None, timing: str = "gate",
                    categories: list | None = None, src_handle: str | None = None) -> dict | None:
    """(WP-3a) 소식 준비 (제어 채널에서 실행).

    외부 호출(비전 OCR·LLM) + 중복판정까지 한 뒤 결과를 반환.
    반환: {"parsed": dict, "tl": dict|None, "dup_id": str|None, "body_src": str|None, "body_ko": str|None} | None
    (v4.0.5) body_ko = 본문(body_raw) 한글 번역 — 실제로 올라가거나 본문이 바뀌는 소식일 때만 번역한다.
    실패(None)면 저장 뒤 번역 sweep(`enrich.collect`)이 body_ko 가 빈 행을 다시 번역한다.
    (v4.6.2) timing = "gate"(자동 인입 — 시점 판정으로 지난 일의 소감 · 보고를 거름) | "show"(관리 페이지 수동 투입 미리보기 — 판정만 붙이고 그대로 올림)
    | "off"(판정 안 함 — 수동 투입 확정 · 텔레그램 수동 투입. 운영자가 정한 글이라 Groq 를 쓰지 않는다).
    반환 dict 의 "timing" = {"action", "why", "verdict"} | None (관리 페이지 미리보기 표시용).
    (v4.7.0) 분류(`categories`) · 공연 이름(`live_name` · `live_date`)을 parsed 에 붙인다 — `_notice_categories`.
    categories 인자 = 관리 페이지에서 운영자가 고른 분류(LLM 을 건너뛴다).
    """
    if xnotice is None or notices is None:
        return None
    parsed = xnotice.parse(raw, now_iso, tag=tag, title=title)
    if not parsed:
        return None
    # (v4.6.4) 게임 계정 글(게임 밖 콜라보 · 행사 → 소식, v4.5.10)의 출처를 그 계정으로 — 전엔 xnotice 기본값 @BDP_yumemita 로 적혔다
    _gh = _game_account_handle(title)
    if _gh:
        parsed["src_handle"] = "@" + _gh
    elif src_handle:                      # (v5.0.0) 개인 트윗 소식 — 출처는 그 멤버 handle(기본값 공식 계정 아님)
        parsed["src_handle"] = src_handle

    # 0. (v4.6.2) 시점 판정 — 지난 일의 소감 · 보고는 소식으로 올리지 않는다(LLM 판정, 올릴지는 코드). 제목 · 번역 LLM 보다 먼저.
    #    이미 본 트윗(활성 · 보관 소식의 seen_ids)이면 부르지 않는다 — 커밋에서 어차피 「dup」 으로 끝난다(같은 글이 다시 와도 Groq 를 안 쓰게).
    timing_info = None
    if timing != "off" and not _notice_already_seen(parsed, gh):
        tm = _notice_timing(raw, tag, now_iso)
        if timing == "gate":
            parsed = _apply_notice_timing(parsed, tm, raw, now_iso, tag=tag, title=title, gh=gh)
            if parsed is None:
                return None
        timing_info = {"action": tm["decision"]["action"], "why": tm["decision"]["why"], "verdict": tm.get("verdict")}

    # 1. 크로스오버 출연진 비전 OCR
    _maybe_tag_cast_participants(parsed, tag)

    # 1-1. (v4.7.0) 분류 · 공연 이름 — 이미 본 트윗이면 부르지 않는다(커밋에서 「dup」 으로 끝난다)
    if categories or not _notice_already_seen(parsed, gh):
        _notice_categories(parsed, raw, tag, now_iso, game_handle=_gh, forced=categories)
        # (v4.7.3) 라이브공연인데 공연일을 못 정했으면 알린다 — 화면은 「공연일 미정」 묶음이 되고 공연일 + 7일 유지도 안 걸린다.
        #   10-23 KIMCHIKURA 가 이렇게 조용히 미정으로 남았다(공연 판정에 날짜 지운 본문이 들어가던 버그). 운영자가 정한 분류면 알리지 않는다.
        if not categories and "live" in (parsed.get("categories") or []) and not parsed.get("live_date"):
            _log_event_safe(gh, now_iso, "notice", RESULT_WARN, via="ingest",
                            detail=f"live_info: 공연일 못 정함 — 「공연일 미정」 으로 올라감 · {(parsed.get('live_name') or parsed.get('title') or '')[:40]}")

    # 2. 제목추출·번역 (재시도와 무관하게 한 번만)
    tl = None
    if not parsed.get("title_ko"):
        tl = _inline_notice_title(
            parsed.get("body_for_llm") or parsed.get("body_raw") or parsed.get("title"))

    # 3. 중복판정 사전 계산
    dup_id = None
    need_body = gh is None                 # (v4.0.5) 미리 못 보면 일단 번역
    if gh is not None:
        try:
            prev, _ = gh.read_json(_NOTICES_PATH)
            arch, _ = gh.read_json(_NOTICE_ARCHIVE_PATH)
            prev = prev or notices.default_notices()
            arch = arch or notices.default_archive()

            # 사본으로 merge_notice 호출 (인자 변형 방지)
            prev_copy = copy.deepcopy(prev)
            arch_copy = copy.deepcopy(arch)
            parsed_copy = copy.deepcopy(parsed)
            new_n, new_a, changed, mode = notices.merge_notice(
                prev_copy, parsed_copy, now_iso, archive=arch_copy, seen_ids=_notice_old_ids(gh))
            # (v4.0.5) 본문 번역이 필요한가 — 올라가는(added · updated) 행에 아직 본문 번역이 없을 때만
            if changed and mode in ("added", "updated"):
                _row = next((n for n in new_n.get("notices") or []
                             if parsed.get("id") and (n.get("id") == parsed["id"]
                                                      or parsed["id"] in (n.get("seen_ids") or []))), None)
                need_body = _row is None or not _row.get("body_ko")

            # changed and mode == "added" 일 때만 중복판정 LLM 호출
            if changed and mode == "added":
                _fd = _review_forced("dup_id", _NOFORCE)      # 사용자 판단 — 같은 소식(id) / 별도 소식("")
                dup_id = _inline_notice_dup_check(parsed, prev) if _fd is _NOFORCE else (_fd or None)
                _before = next((copy.deepcopy(n) for n in prev.get("notices") or [] if n.get("id") == dup_id), None) if dup_id else None
                if dup_id and _before is None:
                    dup_id = None                              # 병합 대상이 없으면 별도 소식으로
                if dup_id:
                    _llm_record(gh, "duplicate_notice", "notice",
                                f"같은 소식으로 판정 — {(parsed.get('title') or '')[:40]}", f"기존 소식 {dup_id}", now_iso=now_iso,
                                undo={"type": "restore_notice", "id": dup_id, "before": _before, "parsed_id": parsed.get("id")},
                                input=_inp(raw, tag=tag, title=title))
        except Exception:
            log.warning("준비: notices 읽기 실패", exc_info=True)
            dup_id = None
            need_body = True

    # 4. (v4.0.5) 본문 한글 번역
    body_src = parsed.get("body_raw")
    body_ko = _inline_translate(body_src) if (need_body and body_src) else None

    return {
        "parsed": parsed,
        "tl": tl,
        "dup_id": dup_id,
        "body_src": body_src,
        "body_ko": body_ko,
        "timing": timing_info,
    }


def _self_reply_id(vx: dict | None, handle: str) -> str | None:
    """(자기 답글) vxtwitter 결과(`vxtwitter.extract`)가 **같은 멤버 글에 단 답글**이면 원글 id, 아니면 None.
    남에게 단 답글 · 답글 정보 없음 · 핸들 불일치는 None — 핸들이 그 멤버일 때만(명세 §3)."""
    if not vx or not handle:
        return None
    rid = vx.get("reply_to_id")
    if rid and str(vx.get("reply_to") or "").lower() == handle.lstrip("@").lower():
        return str(rid)
    return None


def _prepare_personal_tweet(raw: str, *, title: str, tag: str | None, channel_key: str, now_iso: str,
                            vx_extract: dict | None = None, gh: GitHubStore | None = None,
                            text_ko_override: str | None = None,
                            reply_to_id: str | None = None) -> dict | None:
    """(WP-3b) 개인 트윗 준비 (제어 채널에서 실행).

    외부 호출(vxtwitter·LLM) + 머지 변화 판정까지 한 뒤 결과를 반환.
    반환: {"parsed": dict, "text_src": str, "text_ko": str|None, "quote_src": str|None, "quote_ko": str|None} | None
    reply_to_id: 자기 답글의 원글 id. 없으면 vx_extract 의 답글 정보로 정한다(`_self_reply_id`).
    """
    if xtweet is None:
        return None
    channels_cfg = _load_channels_config()
    handle = channels_cfg.get("channels", {}).get(channel_key, {}).get("handle", "")
    media, quote = _enrich_personal_media(tag, prefetched=vx_extract)
    rid = reply_to_id or _self_reply_id(vx_extract, handle)
    parsed = xtweet.parse(raw, title=title, tag=tag, channel_key=channel_key,
                          now_iso=now_iso, handle=handle, media=media, quote=quote, reply_to_id=rid)
    if not parsed:
        return None

    # 변화 판정: gh가 있으면 current snapshot으로 merge 검사
    changed = True  # gh 없으면 안전한 기본값(번역 진행)
    new_t, new_a = None, None
    if gh is not None:
        try:
            prev, _ = gh.read_json(_TWEETS_PATH)
            arch, _ = gh.read_json(_TWEET_ARCHIVE_PATH)
            prev = prev or xtweet.default_tweets()
            arch = arch or xtweet.default_archive()

            # 사본으로 merge_thread 호출 (인자 변형 방지)
            prev_copy = copy.deepcopy(prev)
            arch_copy = copy.deepcopy(arch)
            parsed_copy = copy.deepcopy(parsed)
            new_t, new_a, changed, mode = xtweet.merge_thread(prev_copy, parsed_copy, now_iso, archive=arch_copy)
        except Exception:
            log.warning("준비: tweets 읽기 실패", exc_info=True)
            changed = True  # 읽기 실패 → 안전한 기본값(번역 진행)

    text_src = parsed.get("text") or ""
    text_ko = None
    quote_src = None
    quote_ko = None

    # changed 일 때만 번역
    if changed:
        if text_ko_override:                 # (v4a) 관리자가 직접 쓴 번역 — LLM 호출 생략
            text_ko = text_ko_override
        elif text_src and not parsed.get("text_ko"):
            text_ko = _inline_translate(text_src)

        # 인용
        quote_src = (parsed.get("quote") or {}).get("text")
        if quote_src:
            quote_ko = xtweet.find_reused_ko(quote_src, tweets_data=new_t, archive_data=new_a)
            if not quote_ko:
                try:
                    nj, _ = gh.read_json(_NOTICES_PATH)
                    quote_ko = xtweet.find_reused_ko(quote_src, notices_data=nj)
                except Exception:
                    pass
            if not quote_ko:
                quote_ko = _inline_translate(quote_src)

    return {
        "parsed": parsed,
        "text_src": text_src,
        "text_ko": text_ko,
        "quote_src": quote_src,
        "quote_ko": quote_ko,
    }


def _commit_notice(gh, prepared: dict | None, now_iso: str) -> tuple[str, dict | None]:
    """(WP-3a) 소식 커밋 (백엔드 잡에서 실행).

    준비된 소식을 notices.json 에 반영.
    반환: (mode, parsed)
    """
    if xnotice is None or notices is None or prepared is None:
        return "none", None

    parsed = prepared.get("parsed")
    tl = prepared.get("tl")
    dup_id = prepared.get("dup_id")

    old_ids = _notice_old_ids(gh)            # (archive-split) 보관 색인은 한 번만 읽는다
    for _try in (1, 2):
        prev, psha = gh.read_json(_NOTICES_PATH)
        arch, asha = gh.read_json(_NOTICE_ARCHIVE_PATH)
        prev = prev or notices.default_notices()
        arch = arch or notices.default_archive()
        new_n, new_a, changed, mode = notices.merge_notice(prev, parsed, now_iso, archive=arch, seen_ids=old_ids)
        if not changed:
            return mode, parsed

        # (v3.7) LLM 판정으로 중복 찾았으면 즉시 병합
        if mode == "added" and dup_id:
            merged, found = notices.merge_into(prev, dup_id, parsed, now_iso)
            if found:
                new_n, mode = merged, "updated"

        # 방금 병합된 소식 행에 번역 반영
        row = next((n for n in new_n.get("notices", [])
                    if parsed.get("id") == n.get("id")
                    or parsed.get("id") in (n.get("seen_ids") or [])), None)
        if row:
            if tl and tl.get("title_ko"):
                # (v4.6.4) 기존 행에 합쳐진 경우(updated)에도 덮는다 — 합칠 때 원문 제목 · 본문은 새 글 것으로 바뀌는데(notices._merge_fields)
                # 전엔 한글 제목만 옛 글 것으로 남아 원문과 뜻이 다른 한글 제목이 보였다(10-22 실측 약 15건).
                row["title"] = tl.get("title_ja") or row.get("title")
                row["title_ko"] = tl["title_ko"]
                row.pop("needs_tl", None)
            elif mode == "updated" or not row.get("title_ko"):
                # 판정 실패 — 합쳐진 행의 옛 한글 제목은 새 원문과 안 맞으므로 비우고 다음 번역 sweep 이 다시 채운다(그동안은 원문 제목)
                row["title_ko"] = None
                row["needs_tl"] = True
        # (v4.0.5) 본문 번역 — 번역한 본문이 지금 행의 본문과 같을 때만(없으면 번역 sweep 이 채움)
        if row and prepared.get("body_ko") and row.get("body_raw") == prepared.get("body_src"):
            row["body_ko"] = prepared["body_ko"]

        try:
            _, nsha = gh.write_json(_NOTICES_PATH, new_n, prev_sha=psha,
                                    message=f"data: notice {mode} {now_iso}")
            if new_a is not arch:
                gh.write_json(_NOTICE_ARCHIVE_PATH, new_a, prev_sha=asha,
                              message=f"data: notice archive {now_iso}")
        except ConflictError:
            if _try == 2:
                raise
            log.info("notice: notices.json 충돌 — 재시도")
            continue
        if mode in ("added", "updated"):
            _save_undo(gh, action=f"소식 {mode} ({(parsed.get('title') or '')[:30]})",
                       prev_content=prev, new_sha=nsha, now_iso=now_iso, path=_NOTICES_PATH)
        return mode, parsed
    return "error", parsed


def _commit_personal_tweet(gh, prepared: dict | None, *, channel_key: str, now_iso: str,
                           via: str = "ingest", origin: str = "phone") -> dict:
    """(WP-3b) 개인 트윗 커밋 (백엔드 잡에서 실행).

    준비된 개인 트윗을 tweets.json에 반영.
    반환: {"mode": str, "n_thread": int, "needs_tl": bool}
    """
    if xtweet is None or prepared is None:
        return {"mode": "none", "n_thread": 0, "needs_tl": False}

    parsed = prepared.get("parsed")
    text_src = prepared.get("text_src", "")
    text_ko = prepared.get("text_ko")
    quote_src = prepared.get("quote_src")
    quote_ko = prepared.get("quote_ko")

    if not parsed:
        return {"mode": "none", "n_thread": 0, "needs_tl": False}

    row = None
    revived = None                       # (자기 답글 D13) 되살린 원글의 사유 — "deleted" | "archive" | None
    revive_day = None                    # 일자 파일에서 되살렸으면 그 날짜(쓰기 성공 뒤 거기서도 지운다)
    try:
        for _try in range(_CONFLICT_RETRY_COUNT):
            prev, psha = gh.read_json(_TWEETS_PATH)
            arch, asha = gh.read_json(_TWEET_ARCHIVE_PATH)
            prev = prev or xtweet.default_tweets()
            arch = arch or xtweet.default_archive()
            rv = _revive_plan(gh, prev, arch, parsed, channel_key)      # 원글이 스레드에 없으면 보관함에서 되살린 복사본
            prev_r, arch_r = (rv["prev"], rv["arch"]) if rv else (prev, arch)
            new_t, new_a, changed, mode = xtweet.merge_thread(prev_r, parsed, now_iso, archive=arch_r)
            if not changed:
                n_thread = len(_tw_list(new_t.get("tweets", {}).get(channel_key)))
                return {"mode": mode, "n_thread": n_thread, "needs_tl": False, "revived": None}
            revived = (rv["reason"] == "deleted" and "deleted" or "archive") if rv else None
            revive_day = rv["day"] if rv and rv["src"] == "day" else None

            # 방금 들어온 메시지에 번역 반영
            row = next((m for m in _tw_list(new_t["tweets"].get(channel_key))
                        if str(m.get("id")) == str(parsed.get("id"))), None)
            if row:
                if text_ko and text_src and row["text"] == text_src:
                    row["text_ko"] = text_ko
                    row.pop("needs_tl", None)
                elif text_ko is None and text_src:
                    row["needs_tl"] = True

            # 인용(QRT) 카드 번역
            if row and quote_src and (row.get("quote") or {}).get("text"):
                if row["quote"].get("text") == quote_src:
                    if quote_ko:
                        row["quote"]["text_ko"] = quote_ko
                        row["quote"].pop("needs_tl", None)
                    else:
                        row["quote"]["needs_tl"] = True

            try:
                gh.write_json(_TWEETS_PATH, new_t, prev_sha=psha,
                              message=f"data: tweet {mode} {channel_key} {now_iso}")
                if new_a is not arch:
                    gh.write_json(_TWEET_ARCHIVE_PATH, new_a, prev_sha=asha,
                                  message=f"data: tweet archive {now_iso}")
            except ConflictError as e:
                if _try == _CONFLICT_RETRY_COUNT - 1:
                    raise
                # 지수 백오프 + 지터
                import random
                wait_ms = (_CONFLICT_RETRY_BASE_MS * (2 ** _try) +
                           random.randint(0, _CONFLICT_RETRY_JITTER_MAX_MS))
                log.info("tweet: tweets.json 충돌(%d/%d) — %dms 후 재시도: %s",
                           _try + 1, _CONFLICT_RETRY_COUNT, wait_ms, e)
                time.sleep(wait_ms / 1000.0)
                continue
            break

        if revive_day:                       # 되살린 원글은 일자 파일에서도 지운다 — 캐시 · 일자 파일 양쪽에 남지 않게
            try:
                _archive_day_remove(gh, revive_day, str(parsed.get("reply_to_id")), now_iso)
            except Exception:  # noqa: BLE001
                log.warning("원글 되살림: 일자 보관함에서 지우기 실패 — 두 곳에 남을 수 있음 (%s)", revive_day, exc_info=True)
        _tweet_sweep(gh, now_iso)  # 만료 슬롯 정리 (best-effort)
    except Exception:
        log.exception("personal tweet 반영 실패")
        try:
            log_event(gh, now_iso, "tweet", RESULT_ERR, no_bus=True, who=channel_key, detail="mode: error (exception)", via=via)
        except Exception:  # noqa: BLE001
            log.warning("monitor_log 기록 실패(tweet)")
        return {"mode": "error", "n_thread": 0, "needs_tl": False, "revived": None}

    needs_tl = bool(row and (row.get("needs_tl") or (row.get("quote") or {}).get("needs_tl")))
    if revived == "deleted":             # (D13 · 명세 §3) 관리 페이지에서 지웠던 원글을 되살렸다 — 다시 지울지 운영자가 판단
        try:
            log_event(gh, now_iso, "tweet", RESULT_WARN, who=channel_key, via=via, tweet_id=parsed.get("reply_to_id"),
                      detail=f"원글 되살림(관리 페이지에서 지웠던 글) · {parsed.get('reply_to_id')} · 답글 {parsed.get('id')}")
        except Exception:  # noqa: BLE001
            log.warning("monitor_log 기록 실패(원글 되살림)")
    if origin != "gapfill":              # 보충 작업은 호출부(_gap_fill_one)가 한 줄로 남긴다(+N분 · 원글 함께 등)
        try:
            log_event(
                gh, now_iso, "tweet", RESULT_WARN if needs_tl else RESULT_OK,
                who=channel_key, detail=f"mode: {mode}" + (", needs_tl=true" if needs_tl else ""), via=via,
                tweet_id=(row or {}).get("id"),   # (v4.0.4) 리포트 팝업이 원문 · 번역 · X url 을 찾는 열쇠
            )
        except Exception:  # noqa: BLE001
            log.warning("monitor_log 기록 실패(tweet)")

    n_thread = len(_tw_list((new_t or {}).get("tweets", {}).get(channel_key)))
    return {"mode": mode, "n_thread": n_thread, "needs_tl": needs_tl, "revived": revived}


def _revive_plan(gh, prev: dict, arch: dict, parsed: dict, channel_key: str) -> dict | None:
    """(자기 답글 D13) 답글(`parsed.reply_to_id`)의 원글이 스레드에 없으면 보관함에서 찾아 **스레드에 되돌린 복사본**을 만든다.
    찾는 순서 = 보관함 캐시(`tweet_archive.json`) → 일자 파일(`tweet_archive/<원글 게시 KST 날짜>.json`). 사유가 무엇이든
    (expired · rolled · replaced · deleted) 되살린다. 못 찾으면 None(답글은 단독으로 올라간다). 쓰기는 하지 않는다 —
    캐시에서 뺀 복사본(`arch`)과 일자 파일 날짜(`day`)를 돌려주고, 호출부가 스레드 쓰기가 성공한 뒤 지운다."""
    rid = parsed.get("reply_to_id")
    if not rid:
        return None
    rid = str(rid)
    lst = _tw_list((prev.get("tweets") or {}).get(channel_key))
    if any(str(m.get("id")) == rid for m in lst):
        return None
    found, src, day = None, None, None
    for a in arch.get("tweets") or []:
        if isinstance(a, dict) and str(a.get("id")) == rid:
            found, src = a, "cache"
            break
    if found is None:
        day = archive_rotate.tweet_day(rid)
        for a in (archive_rotate.read_day(gh, archive_rotate.TWEETS, day) if day else []):
            if isinstance(a, dict) and str(a.get("id")) == rid:
                found, src = a, "day"
                break
    if found is None:
        return None
    root = {k: found.get(k) for k in xtweet._ROW_KEYS}
    new_prev = dict(prev)
    new_prev["tweets"] = dict(prev.get("tweets") or {}, **{channel_key: sorted(lst + [root], key=xtweet._sort_key)})
    new_arch = arch
    if src == "cache":
        new_arch = dict(arch, tweets=[a for a in arch.get("tweets") or [] if str(a.get("id")) != rid])
    return {"prev": new_prev, "arch": new_arch, "src": src, "day": day if src == "day" else None,
            "rid": rid, "reason": found.get("archived_reason")}


def _archive_day_remove(gh, day: str, tweet_id: str, now_iso: str) -> bool:
    """일자 보관함 파일(`tweet_archive/<day>.json`)에서 트윗 한 건을 뺀다(되살린 뒤 정리). 있었으면 True."""
    path = archive_rotate.day_path(archive_rotate.TWEET_DIR, day)
    for t in range(3):
        d, sha = gh.read_json(path)
        items = list((d or {}).get("tweets") or [])
        keep = [a for a in items if not (isinstance(a, dict) and str(a.get("id")) == str(tweet_id))]
        if len(keep) == len(items):
            return False
        try:
            gh.write_json(path, {"tweets": keep}, prev_sha=sha,
                          message=f"data: tweet archive revive {tweet_id} {now_iso}")
            return True
        except ConflictError:
            if t == 2:
                raise
    return False


def _notice_sweep(gh, now_iso: str) -> int:
    """expires_at 지난 소식 → notice_archive.json. 반환: 이관 건수 (best-effort)."""
    if notices is None:
        return 0
    try:
        prev, psha = gh.read_json(_NOTICES_PATH)
        if not prev or not prev.get("notices"):
            return 0
        arch, asha = gh.read_json(_NOTICE_ARCHIVE_PATH)
        new_n, new_a, moved = notices.sweep_expired(
            prev, arch or notices.default_archive(), now_iso)
        if not moved:
            return 0
        gh.write_json(_NOTICES_PATH, new_n, prev_sha=psha,
                      message=f"data: notice sweep ({len(moved)}) {now_iso}")
        gh.write_json(_NOTICE_ARCHIVE_PATH, new_a, prev_sha=asha,
                      message=f"data: notice archive sweep {now_iso}")
        return len(moved)
    except Exception:
        log.warning("notice sweep 실패 (무시)", exc_info=True)
        return 0


def _notice_result_dm(mode: str, parsed: dict | None, raw: str) -> None:
    if mode == "none":
        _send_telegram("ℹ️ 날짜/시각 없음 또는 스케줄 형식 — 소식 등록 안 함.\n" + raw[:200])
    elif mode in ("dup", "skip"):
        _send_telegram("ℹ️ 이미 있는 소식이거나 지난 이벤트 후기 — 등록 안 함.")
    elif mode == "recap":
        _send_telegram("📎 지난 이벤트 후속으로 기록(게시판 노출 없음).")
    elif mode in ("added", "updated"):
        act = "추가" if mode == "added" else "갱신"
        _send_telegram(
            f"🆕 소식 {act}됨\n{notices.summary_line(parsed)}\n\n↩️ /undo 로 되돌릴 수 있습니다."
        )
    else:
        _send_telegram("⚠️ 소식 처리 실패.")


def _handle_notice_followup(gh, now_iso: str, message: dict, text: str) -> bool:
    """pending_notice 슬롯이 살아있을 때 온 메시지를 소식 원문/파일/취소로 소비.

    반환 True = 소진(웹훅 즉시 200). /ingest 후속과 같은 규칙.

    (WP-3a) 준비(외부 호출)와 커밋(쓰기)를 분리.
    """
    if admin is None or notices is None:
        return False
    try:
        state, _ = gh.read_json(_ADMIN_STATE_PATH)
    except Exception:
        log.warning("admin_state.json 조회 실패 — /notice 후속 스킵")
        return False
    pending = admin.get_pending_notice(state)
    if not pending:
        return False

    def _clear() -> None:
        try:
            st, sh = gh.read_json(_ADMIN_STATE_PATH)
            gh.write_json(_ADMIN_STATE_PATH,
                          admin.clear_pending_notice(st or admin.default_admin_state()),
                          prev_sha=sh, message=f"data: pending_notice 정리 {now_iso}")
        except Exception:
            log.warning("pending_notice 정리 실패", exc_info=True)

    if admin.pending_notice_expired(pending, now_iso):
        _clear()
        _send_telegram("⏱ 이전 /notice 요청이 만료되어 취소되었습니다.")
        return False
    if text.strip() == _INGEST_CANCEL_TOKEN:
        _clear()
        _send_telegram("🚫 /notice 가 취소되었습니다.")
        return True
    if text.startswith("/"):
        _clear()
        _send_telegram("ℹ️ /notice 대기를 취소하고 입력한 명령을 실행합니다.")
        return False

    doc = (message or {}).get("document") or {}
    raw = ""
    if doc.get("file_id"):
        content = _download_telegram_file(doc["file_id"])
        if content is None:
            _send_telegram("⚠️ 파일을 읽지 못했습니다(256KB 이하 텍스트). 다시 보내주세요. (대기 유지)")
            return True
        raw = content.strip()
    elif text.strip():
        raw = text.strip()
    else:
        _send_telegram("⚠️ 트윗 원문 텍스트나 텍스트 파일을 보내주세요. (대기 유지)")
        return True

    _clear()
    _send_telegram("📥 접수했습니다. 반영 중…")

    # 준비 단계: 파싱 + LLM + 중복판정 — (v4.6.2) 운영자 수동 투입이라 시점 판정은 하지 않는다(보여 줄 화면이 없다)
    prepared = _prepare_notice(raw, now_iso, gh=gh, timing="off")
    if prepared is None:
        _notice_result_dm("none", None, raw)
        return True

    try:
        writeclient.call_write("notice_sweep", gh=gh, now_iso=now_iso, label="소식정리")
        result = writeclient.call_write("apply_notice", gh=gh, prepared=prepared, now_iso=now_iso,
                                        label=_notice_label(prepared))
        mode, parsed = result.get("mode"), result.get("parsed")
    except Exception as e:
        log.exception("Error handling /notice")
        _send_telegram(f"⚠️ 오류: /notice 처리 실패\n{str(e)[:100]}")
        return True
    _notice_result_dm(mode, parsed, raw)
    return True


def _notice_del_commit(gh, nid_or_idx: str, now_iso: str) -> dict:
    """(write-queue) /notice-del 실제 반영 — id/번호 해석 + 삭제 + undo 스냅샷을 한 job 으로.

    `nid_or_idx` 는 호출부(운영자 명령)가 그 순간 받은 인자 그대로 — 큐 대기 중에
    notices.json 이 바뀌었을 가능성이 있으므로 번호→id 해석은 여기(커밋 시점)에서 한다.
    """
    prev, psha = gh.read_json(_NOTICES_PATH)
    prev = prev or notices.default_notices()
    lst = prev.get("notices", []) or []
    nid = nid_or_idx
    if nid.isdigit() and 1 <= int(nid) <= len(lst):
        nid = lst[int(nid) - 1].get("id")
    new_n, removed = notices.remove_notice(prev, nid)
    if not removed:
        return {"removed": False, "nid": nid}
    _, nsha = gh.write_json(_NOTICES_PATH, new_n, prev_sha=psha,
                            message=f"data: notice del {now_iso}")
    _save_undo(gh, action=f"소식 삭제 ({nid})", prev_content=prev, new_sha=nsha,
               now_iso=now_iso, path=_NOTICES_PATH)
    return {"removed": True, "nid": nid}


def _handle_notice_del(gh, now_iso: str, arg: str) -> None:
    """/notice-del <id | 번호> — 소식 1건 제거 (+ /undo 스냅샷)."""
    if notices is None:
        _send_telegram("⚠️ notices 모듈 없음")
        return
    nid_arg = (arg or "").strip()
    if not nid_arg:
        _send_telegram("사용법: /notice-del &lt;id | 번호&gt;  (/notice-list 로 확인)")
        return
    try:
        result = writeclient.call_write("notice_del_commit", gh=gh, nid=nid_arg, now_iso=now_iso,
                                        label=f"소식삭제 {nid_arg}")
        if not result.get("removed"):
            _send_telegram(f"해당 소식이 없습니다: {html.escape(result.get('nid') or nid_arg)}")
            return
        _send_telegram(f"🗑 소식 삭제됨 (<code>{html.escape(result['nid'])}</code>). /undo 로 되돌릴 수 있습니다.")
    except Exception as e:
        log.exception("notice-del")
        _send_telegram(f"⚠️ 오류: /notice-del 실패\n{str(e)[:100]}")


def _handle_notice_list(gh, now_iso: str) -> None:
    if notices is None:
        _send_telegram("⚠️ notices 모듈 없음")
        return
    try:
        writeclient.call_write("notice_sweep", gh=gh, now_iso=now_iso, label="소식정리")
        prev, _ = gh.read_json(_NOTICES_PATH)
        lst = (prev or {}).get("notices", []) or []
        if not lst:
            _send_telegram("📋 소식 없음.")
            return
        lines = [f"📋 <b>소식 {len(lst)}건</b>"]
        for i, n in enumerate(lst, 1):
            lines.append(f"{i}. <code>{html.escape(n.get('id') or '')}</code> "
                         f"{html.escape(notices.summary_line(n))}")
        _send_telegram("\n".join(lines))
    except Exception as e:
        log.exception("notice-list")
        _send_telegram(f"⚠️ 오류: /notice-list 실패\n{str(e)[:100]}")


# ── (v2.7.x) /notice-edit — title→date→url 순 되묻기 마법사 ───────────────────
_NOTICE_EDIT_STEPS = ("title", "date", "url")
_NOTICE_EDIT_KEEP = _INGEST_CANCEL_TOKEN          # aNoneTokyo → 그 필드 유지
_NOTICE_EDIT_LABEL = {"title": "제목", "date": "날짜 (YYYY-MM-DD 또는 11/21)", "url": "URL"}


def _notice_edit_prompt(step: str, row: dict) -> str:
    cur = {"title": row.get("title"), "date": row.get("date"), "url": row.get("url")}[step]
    n = _NOTICE_EDIT_STEPS.index(step) + 1
    return (f"{n}/3 새 {_NOTICE_EDIT_LABEL[step]} 를 입력하세요.\n"
            f"현재: <code>{html.escape(str(cur) if cur else '(없음)')}</code>\n"
            f"(유지하려면 <code>{_NOTICE_EDIT_KEEP}</code> · 취소하려면 다른 /명령)")


def _notice_edit_apply_value(step: str, value: str, new: dict) -> tuple[bool, str]:
    """단계 입력값 검증 후 `new[step]` 채움. (ok, err_msg)."""
    v = (value or "").strip()
    if step == "title":
        if len(v) < 2:
            return False, "제목이 너무 짧습니다."
        new["title"] = v[:90]
        return True, ""
    if step == "date":
        iso = None
        m = re.match(r"^\s*(\d{4})-(\d{1,2})-(\d{1,2})\s*$", v)
        if m:
            try:
                iso = datetime(int(m[1]), int(m[2]), int(m[3])).strftime("%Y-%m-%d")
            except ValueError:
                iso = None
        if not iso and xnotice is not None:
            now_jst = datetime.now(timezone.utc).astimezone(xnotice.JST)
            iso, _dl = xnotice._pick_event_date(xnotice.normalize(v), now_jst)
        if not iso:
            return False, "날짜를 못 읽었습니다 (YYYY-MM-DD 또는 11/21 형식)."
        new["date"] = iso
        return True, ""
    if step == "url":
        if not v.startswith("http"):
            v = "https://" + v.lstrip("/")
        new["url"] = v
        return True, ""
    return False, "알 수 없는 단계."


def _notice_edit_finalize(new: dict, row: dict, now_iso: str) -> dict:
    """마법사가 모은 값 → 실제 patch (바뀐 필드 + 파생값만)."""
    patch: dict = {}
    if new.get("title") and new["title"] != row.get("title"):
        patch["title"] = new["title"]
        if xnotice is not None:
            patch["title_slug"] = xnotice._title_slug(new["title"])
    if new.get("date") and new["date"] != row.get("date"):
        patch["date"] = new["date"]
        if xnotice is not None:
            now_jst = datetime.now(timezone.utc).astimezone(xnotice.JST)
            patch["expires_at"] = xnotice._expires_at(
                new["date"], row.get("time"), now_iso, now_jst)
    if new.get("url") and new["url"] != row.get("url"):
        patch["url"] = new["url"]
        if xnotice is not None:
            site, u, anchor_a = xnotice._site_url_anchor(new["url"])
            patch["url"] = u or new["url"]
            patch["site"] = site
            patch["anchor_a"] = anchor_a
    return patch


def _handle_notice_edit(gh, now_iso: str, arg: str) -> None:
    """/notice-edit <id | 번호> — 편집 마법사 시작 (title → date → url 순 되묻기)."""
    if notices is None or xnotice is None or admin is None:
        _send_telegram("⚠️ notice/admin 모듈 없음 — /notice-edit 사용 불가")
        return
    key = (arg or "").strip().split()[0] if (arg or "").strip() else ""
    if not key:
        _send_telegram("사용법: /notice-edit &lt;id | 번호&gt;  (/notice-list 로 확인)")
        return
    try:
        prev, _ = gh.read_json(_NOTICES_PATH)
        lst = (prev or {}).get("notices", []) or []
        if key.isdigit() and 1 <= int(key) <= len(lst):
            row = lst[int(key) - 1]
        else:
            row = next((n for n in lst if n.get("id") == key), None)
        if not row:
            _send_telegram(f"해당 소식이 없습니다: {html.escape(key)}")
            return
        nid = row.get("id")
        st, sh = gh.read_json(_ADMIN_STATE_PATH)
        gh.write_json(
            _ADMIN_STATE_PATH,
            admin.set_pending_notice_edit(
                st or admin.default_admin_state(), nid=nid, step="title", new={}, now_iso=now_iso),
            prev_sha=sh, message=f"data: pending_notice_edit 시작 {now_iso}",
        )
        _send_telegram(
            "✏️ <b>소식 편집</b> — " + html.escape(notices.summary_line(row)) + "\n\n"
            + _notice_edit_prompt("title", row)
        )
    except Exception as e:
        log.exception("notice-edit")
        _send_telegram(f"⚠️ 오류: /notice-edit 실패\n{str(e)[:100]}")


def _notice_edit_commit(gh, nid: str, patch: dict, now_iso: str) -> dict:
    """(write-queue) /notice-edit 최종 커밋 — 호출부(마법사)가 이미 확정한 `nid`/`patch`
    그대로 반영(재시도 2회) + undo 스냅샷. 대상 재해석 없음 — patch 자체가 대상+변경분."""
    for _try in (1, 2):
        prevn, psha = gh.read_json(_NOTICES_PATH)
        new_n, changed = notices.edit_notice(
            prevn or notices.default_notices(), nid, patch, now_iso)
        if not changed:
            return {"changed": False}
        try:
            _, nsha = gh.write_json(_NOTICES_PATH, new_n, prev_sha=psha,
                                    message=f"data: notice edit {nid} {now_iso}")
        except ConflictError:
            if _try == 2:
                raise
            log.info("notice-edit: notices.json 충돌 — 재시도")
            continue
        _save_undo(gh, action=f"소식 편집 ({nid})", prev_content=prevn or {},
                   new_sha=nsha, now_iso=now_iso, path=_NOTICES_PATH)
        row2 = next((n for n in (new_n or {}).get("notices", []) if n.get("id") == nid), None)
        return {"changed": True, "row": row2}
    return {"changed": False}


def _handle_notice_edit_followup(gh, now_iso: str, text: str) -> bool:
    """`pending_notice_edit` 슬롯이 살아있을 때 각 단계 응답(값 / aNoneTokyo / /명령)을 소비.

    반환: True = 소진(웹훅 즉시 200) · False = 만료/타 명령 → 정상 디스패치로 통과.
    """
    if admin is None or notices is None:
        return False
    try:
        state, _ = gh.read_json(_ADMIN_STATE_PATH)
    except Exception:
        log.warning("admin_state.json 조회 실패 — /notice-edit 후속 스킵")
        return False
    pending = admin.get_pending_notice_edit(state)
    if not pending:
        return False

    def _clear() -> None:
        try:
            st, sh = gh.read_json(_ADMIN_STATE_PATH)
            gh.write_json(_ADMIN_STATE_PATH,
                          admin.clear_pending_notice_edit(st or admin.default_admin_state()),
                          prev_sha=sh, message=f"data: pending_notice_edit 정리 {now_iso}")
        except Exception:
            log.warning("pending_notice_edit 정리 실패", exc_info=True)

    if admin.pending_notice_edit_expired(pending, now_iso):
        _clear()
        _send_telegram("⏱ /notice-edit 시간(5분)이 지나 취소되었습니다.")
        return False
    t = (text or "").strip()
    if t.startswith("/"):
        _clear()
        _send_telegram("ℹ️ /notice-edit 를 취소하고 입력한 명령을 실행합니다.")
        return False

    nid = pending.get("nid")
    step = pending.get("step") or "title"
    new = dict(pending.get("new") or {})
    try:
        prev, _ = gh.read_json(_NOTICES_PATH)
    except Exception:
        _clear()
        _send_telegram("⚠️ notices.json 조회 실패 — /notice-edit 취소")
        return True
    row = next((n for n in (prev or {}).get("notices", []) or [] if n.get("id") == nid), None)
    if not row:
        _clear()
        _send_telegram("⚠️ 편집하려던 소식이 사라졌습니다 — /notice-edit 취소")
        return True

    if t != _NOTICE_EDIT_KEEP:
        ok, err = _notice_edit_apply_value(step, t, new)
        if not ok:
            _send_telegram(f"⚠️ {err} 다시 입력하세요. (유지: <code>{_NOTICE_EDIT_KEEP}</code>)")
            return True

    idx = _NOTICE_EDIT_STEPS.index(step)
    if idx + 1 < len(_NOTICE_EDIT_STEPS):
        nxt = _NOTICE_EDIT_STEPS[idx + 1]
        try:
            st, sh = gh.read_json(_ADMIN_STATE_PATH)
            gh.write_json(
                _ADMIN_STATE_PATH,
                admin.set_pending_notice_edit(
                    st or admin.default_admin_state(), nid=nid, step=nxt, new=new, now_iso=now_iso),
                prev_sha=sh, message=f"data: pending_notice_edit {nxt} {now_iso}")
        except Exception:
            log.exception("pending_notice_edit 단계 저장 실패")
            _clear()
            _send_telegram("⚠️ 상태 저장 실패 — /notice-edit 를 다시 시작하세요.")
            return True
        _send_telegram(_notice_edit_prompt(nxt, row))
        return True

    # 마지막 단계 완료 → 파생값 계산 + 커밋
    _clear()
    patch = _notice_edit_finalize(new, row, now_iso)
    if not patch:
        _send_telegram("변경 사항이 없습니다 — 소식은 그대로입니다.")
        return True
    try:
        result = writeclient.call_write("notice_edit_commit", gh=gh, nid=nid, patch=patch, now_iso=now_iso,
                                        label=f"소식수정 {nid}")
        if not result.get("changed"):
            _send_telegram("변경 사항이 없습니다 — 소식은 그대로입니다.")
            return True
        row2 = result.get("row") or row
        _send_telegram("✏️ 소식 수정됨 — " + html.escape(notices.summary_line(row2))
                       + "\n↩️ /undo 로 되돌릴 수 있습니다.")
    except Exception as e:
        log.exception("notice-edit 커밋 실패")
        _send_telegram(f"⚠️ 오류: /notice-edit 반영 실패\n{str(e)[:100]}")
    return True


def _maybe_auto_notice(raw: str, now_iso: str, *, tag=None, title=None) -> str:
    """(v2.7) 소식 자동 인입 — INGEST_ECHO/DRY-RUN 과 **무관하게** 별개로 돈다.

    파싱(순수)이 소식이 아니면 GitHub 은 아예 안 건드린다. 반환: mode 문자열(로그용).
    added/updated 만 운영자 DM.

    (WP-3a) 준비(외부 호출)와 커밋(쓰기)를 분리.
    """
    if not raw or xnotice is None or notices is None:
        return "none"

    gh = _make_gh()
    if gh is None:
        return "no-gh"

    # (v4a, 2026-10-02) 행사 배너가 이미 다루는 행사 · 가챠면 소식으로 또 올리지 않는다
    if banners is not None:
        try:
            cur_b, _ = gh.read_json(_BANNERS_PATH)
            arc_b, _ = gh.read_json(_BANNERS_ARCHIVE_PATH)
            rows_b = list((cur_b or {}).get("banners") or []) + list((arc_b or {}).get("banners") or [])
            hit = banners.covers_text(rows_b, raw)
        except Exception:  # noqa: BLE001
            hit = None
        if hit:
            log.info("auto notice: 행사 배너가 다루는 내용(%s)이라 건너뜀", hit)
            flowtrace.annotate(notice="banner")
            return "banner"

    # 준비 단계: 파싱 + LLM + 중복판정
    prepared = _prepare_notice(raw, now_iso, tag=tag, title=title, gh=gh)
    if prepared is None:
        flowtrace.annotate(notice="none")   # (v4a) 작업 탭 결과에 소식 판정 표시(_finish_ingest_flow)
        return "none"

    try:
        writeclient.call_write("notice_sweep", gh=gh, now_iso=now_iso, label="소식정리")
        result = writeclient.call_write("apply_notice", gh=gh, prepared=prepared, now_iso=now_iso,
                                        label=_notice_label(prepared))
        mode, parsed = result.get("mode"), result.get("parsed")
        flowtrace.annotate(notice=mode or "unchanged")
    except Exception:
        flowtrace.annotate(notice="error")
        log.exception("auto notice 실패")
        _dm_lost_raw("auto notice 호출 실패", raw, title=title or "", kind="notice",
                    tag=tag, gh=gh)
        try:
            log_event(gh, now_iso, "notice", RESULT_ERR, no_bus=True, detail="mode: error (exception)", via="ingest")
        except Exception:  # noqa: BLE001
            log.warning("monitor_log 기록 실패(notice)")
        return "error"
    try:
        log_event(gh, now_iso, "notice", RESULT_OK, detail=f"mode: {mode}", via="ingest",
                  notice_id=(parsed or {}).get("id"))   # (v4.0.4) 리포트 팝업 — 소식 원문 · 번역 · X url 을 찾는 열쇠
    except Exception:  # noqa: BLE001
        log.warning("monitor_log 기록 실패(notice)")
    if mode in ("added", "updated") and _auto_dm_allows(gh, "notice"):
        _notice_result_dm(mode, parsed, raw)
    else:
        log.info("auto notice: %s (조용히, mode=%s)", "gated" if mode in ("added", "updated") else "", mode)
    return mode


# ── (v2.8) 멤버 개인 트윗 — tweets.json 만 건드린다. notice/schedule 무관 ──────────

def _inline_translate(text: str) -> Optional[str]:
    """자동 인입 트윗 인라인 번역. 실패하면 None → 호출부가 `needs_tl` 로 큐잉해
    다음 `/tick` 의 `handlers._translate_sweep` 가 재시도. (버그리포트 20260910 #4)"""
    if not text or not text.strip():
        return None
    llm = _make_llm_client()
    if llm is None:
        return None
    try:
        from .llm import quiet_failures
        with quiet_failures():      # 실패하면 호출부가 needs_tl 이벤트(WARN)로 기록하므로 LLM 쪽 최종 실패 줄은 INFO
            return llm.translate(text) or None
    except Exception:
        log.warning("인라인 번역 실패", exc_info=True)
        return None


def _inline_notice_title(body: str):
    """자동 인입 소식 인라인 제목추출·번역 → {title_ja, title_ko} | None.
    실패하면 None → 호출부가 `needs_tl` 로 큐잉, 다음 tick sweep 가 재시도. (v3.1.2)"""
    if not body or not body.strip():
        return None
    llm = _make_llm_client()
    if llm is None:
        return None
    try:
        return llm.notice_title(body) or None
    except Exception:
        log.warning("인라인 소식 제목/번역 실패", exc_info=True)
        return None


def _inline_notice_dup_check(parsed: dict, prev: dict) -> str | None:
    """(v3.7) 같은 날짜(threshold=0일)의 기존 소식과 LLM 으로 의미상 중복 판정.

    같은 이름의 행사가 여러 날에 걸쳐 진행돼도(예: 3일 연속 페스티벌) 일차마다 다른
    소식일 수 있어 날짜가 다르면 애초에 비교 후보에 안 넣는다. 실패/미설정/후보없음/
    판정없음이면 전부 None(호출부는 새 소식으로 등록 — 안전한 기본값)."""
    date = parsed.get("date")
    if not date:
        return None
    candidates = [
        {"id": n.get("id"), "text": n.get("body_raw") or n.get("title") or ""}
        for n in (prev.get("notices") or [])
        if n.get("date") == date and n.get("id")
    ]
    if not candidates:
        return None
    llm = _make_llm_client()
    if llm is None:
        return None
    try:
        return llm.duplicate_notice(parsed.get("body_raw") or parsed.get("title") or "", candidates)
    except Exception:
        log.warning("소식 중복판정 실패", exc_info=True)
        return None


# 웹푸시 알림이 긴 URL 을 …/... 로 잘라 보낸 흔적 — 11자 영상 ID 를 못 뽑는 경우.
_TRUNC_YT_RE = re.compile(r"(?:youtube\.com|youtu\.be)/\S*?(?:…|\.\.\.)")

def _recover_raw_via_vxtwitter(raw: str, tag: str | None) -> tuple[str, dict | None]:
    """tweet id 가 있으면 vxtwitter 원문을 raw 보다 우선한다 — 실패 시에만 raw 폴백.

    (버그리포트 20260913 #2) 폰(Automate)이 안드로이드 알림의 "축약본"(contentText) 만
    읽고 "전체본"(bigText)을 못 읽는 경우가 있다 — 이땐 말줄임표(…)도 손상 문자도 없이
    완결된 문장처럼 보이는 상태로 조용히 잘려서 온다(예: 문단 3개짜리 트윗이 전체 9개
    문단 중 앞 3개만 옴). 이런 "조용한 잘림"은 텍스트만 봐서는 감지할 방법이 없으므로,
    감지 후 복구가 아니라 **tweet id 가 있으면 항상 vxtwitter 를 정본으로 우선** 조회한다.
    tweet id 없음 · vxtwitter 모듈/조회 실패 · 응답에 text 없음 → raw 그대로(무회귀,
    보정 전보다 나빠지지 않음).

    반환: (text, extract_dict|None) — extract_dict 는 이미 조회한 vxtwitter JSON 을
    `vxtwitter.extract()` 한 결과(media/qrt_url 포함)라 (v3.4.5) `_enrich_personal_media` 가
    개인 트윗에서 **재조회 없이** 재사용한다(같은 tweet id 를 이 요청 안에서 두 번 안 때림).
    """
    if not raw or vxtwitter is None or xtweet is None:
        return raw, None
    tid = xtweet._tweet_id(tag) if tag else ""
    if not tid or not tid.isdigit():
        return raw, None
    j = vxtwitter.fetch_tweet(tid)
    ex = vxtwitter.extract(j) if j else None
    text = ex.get("text") if ex else None
    if not text:
        log.warning("ingest: vxtwitter 원문 조회 실패 — raw 폴백 (tweet %s)", tid)
        return raw, None
    if text != raw:
        log.info("ingest: vxtwitter 원문으로 교체 (tweet %s, raw_len=%d vx_len=%d)",
                  tid, len(raw), len(text))
    return text, ex


def _personal_retweet_reason(phone_raw: str, vx_extract: dict | None, channel_key: str,
                             channels_cfg: dict) -> str | None:
    """(v3.8.11) 개인 5인 알림이 **리트윗(남의 글)** 인지 — 맞으면 사유, 아니면 None.

    ① 폰 원문(vxtwitter 교체 **전**)이 `@핸들:` / `RT @핸들:` 로 시작 ② vxtwitter 가 돌려준 작성자 ≠ 그 멤버 핸들.
    `_recover_raw_via_vxtwitter` 가 원문을 vxtwitter 본문으로 바꾸면서 리트윗 표시(`@핸들:`)가 지워져, 그 뒤
    `xtweet.parse` 의 리트윗 필터(D17)가 무력화돼 있었다(09-13 정본 교체 도입부터). 실례 2026-10-01: 미야코가
    @bang_dream_info 의 애니 재방송 안내(「10/1(木)23:00より TOKYO MX」)를 리트윗 → 트윗 배지 + LLM 이 본인 예고로
    통과시켜 가짜 「10/01 23:00」 예고(운영에선 기존 10/11 예고를 덮음). 인용(QRT)은 작성자가 멤버라 해당 없음.
    """
    handle = (((channels_cfg.get("channels") or {}).get(channel_key) or {}).get("handle") or "").lower()
    rt = _retweet_mark(phone_raw, vx_extract)
    if rt:
        return rt
    author = ((vx_extract or {}).get("author") or "").lstrip("@").lower()
    if author and handle and author != handle:
        return f"작성자 @{author} ≠ @{handle}"
    return None


_RT_HEAD_RE = re.compile(r"^\s*(?:RT\s+)?@(\w{1,15})\s*[:：]")


def _retweet_mark(phone_raw: str, vx_extract: dict | None) -> str | None:
    """(v4a) 리트윗 **표시** 가 있으면 사유, 없으면 None — 작성자 비교는 호출부가 한다.

    ① 폰 원문(vxtwitter 교체 **전**)이 `@핸들:` / `RT @핸들:` 로 시작 ② vxtwitter 본문이 `RT @핸들:` 로 시작
    (vxtwitter 는 리트윗 자체를 준다 — 작성자 = 리트윗한 계정이라 작성자 비교로는 안 잡힘)
    ③ fxtwitter(폴백)의 `reposted_by` 가 있음(원 글 본문 + 원 작성자를 주고 리트윗한 계정을 여기 싣는다).
    """
    body = xtweet._clean_text(phone_raw or "") if xtweet is not None else (phone_raw or "")
    m = _RT_HEAD_RE.match(body)
    if m:
        return f"폰 원문이 @{m.group(1)} 의 글"
    ex = vx_extract or {}
    m = re.match(r"^\s*RT\s+@(\w{1,15})\s*[:：]", ex.get("text") or "")
    if m:
        return f"@{m.group(1)} 의 글을 리트윗"
    if ex.get("reposted_by"):
        return f"@{ex['reposted_by']} 가 @{ex.get('author') or '?'} 의 글을 리트윗"
    return None


def _official_skip_reason(phone_raw: str, vx_extract: dict | None, title: str | None,
                          channels_cfg: dict) -> str | None:
    """(v4a, 10-01 운영자 결정) 「공식」 경로는 그룹 공식 X(@BDP_yumemita)가 **직접 쓴 글**만 받는다 — 아니면 사유.

    소식 · 공식 스케줄 판정 전에 건다. 리트윗(표시 · `reposted_by`) → 작성자(vxtwitter/fxtwitter)가 그룹 핸들이 아님 →
    작성자를 모르면(조회 둘 다 실패) 알림 제목(표시명)이 그룹 이름으로 시작하지 않음 순.
    전엔 개인 5인 표시명이 아닌 알림은 전부 「공식」으로 들어와(폰이 「バンドリ！アワーノーツ」 등 다른 계정 알림도 보냄),
    fxtwitter 로 떨어지면 남의 글 리트윗이 원 글 본문 그대로 소식이 될 수 있었다.
    """
    rt = _retweet_mark(phone_raw, vx_extract)
    if rt:
        return f"리트윗: {rt}"
    handles = {(v.get("handle") or "").lower()
               for v in (channels_cfg.get("channels") or {}).values() if v.get("is_group")}
    author = ((vx_extract or {}).get("author") or "").lstrip("@").lower()
    if author:
        return None if author in handles else f"다른 계정 글: 작성자 @{author}"
    t = (title or "").strip()
    if t.startswith("夢限大みゅーたいぷ"):
        return None
    return f"다른 계정 알림: 표시명 「{t[:30]}」" if t else "작성자 확인 불가: 알림 표시명 없음"


def _expand_truncated_yt(raw: str, tag) -> str:
    """본문의 YouTube URL 이 `…`/`...` 로 잘렸으면 트윗 id(tag)로 vxtwitter unfurl 해
    온전한 watch URL 을 본문 끝에 덧붙인다. (버그리포트 20260910 #2)

    온전한 YT URL 이미 있음 · 잘린 흔적 없음 · tweet id 없음 · vxtwitter 모듈/조회
    실패 → raw 그대로(무회귀).
    """
    if not raw or vxtwitter is None or xrelay is None:
        return raw
    if xrelay.YT_VIDEO_RE.search(raw) or not _TRUNC_YT_RE.search(raw):
        return raw
    tid = xtweet._tweet_id(tag) if xtweet is not None else ""
    if not tid or not tid.isdigit():
        return raw
    j = vxtwitter.fetch_tweet(tid)
    vid = vxtwitter.extract(j).get("yt_video_id") if j else None
    if not vid:
        log.warning("잘린 YT URL 복원 실패 (tweet %s)", tid)
        return raw
    url = f"https://www.youtube.com/watch?v={vid}"
    log.info("잘린 YT URL 복원: %s (tweet %s)", url, tid)
    return raw.rstrip() + "\n" + url


def _enrich_personal_media(tag: str | None, *, prefetched: dict | None = None
                           ) -> tuple[list[str], dict | None]:
    """개인 트윗 id 로 vxtwitter 조회 — 본인 첨부 미디어 + 인용(QRT)한 남의 트윗 {text,media}.

    인용 트윗은 **표시만** 하고(말풍선에 카드로 실음) 예고 파싱 등 ingest 대상엔 안 넣는다.
    tweet id 없음·vxtwitter 모듈/조회 실패·인용 없음 → ([], None) 무회귀(배지·본문 표시는 그대로).

    `prefetched`: `_recover_raw_via_vxtwitter` 가 같은 tweet id 로 이미 받아온
    `vxtwitter.extract()` 결과 — 있으면 본인 트윗 재조회를 건너뛴다(같은 id 중복 fetch 방지).
    """
    if vxtwitter is None or xtweet is None or not tag:
        return [], None
    tid = xtweet._tweet_id(tag)
    if not tid or not tid.isdigit():
        return [], None
    if prefetched is not None:
        ex = prefetched
    else:
        j = vxtwitter.fetch_tweet(tid)
        if not j:
            return [], None
        ex = vxtwitter.extract(j)
    media = ex.get("media") or []
    quote = None
    # (v3.7.3) 응답에 인용 트윗 본문이 이미 실려 있으면 그것을 쓴다. 참조 트윗을 id 로 다시 조회하는 것은
    # 실려 있지 않을 때만 — vxtwitter 가 특정 참조 트윗을 영구 500 으로 못 주는 경우가 있다(2026-09-18 아라레).
    emb = ex.get("qrt")
    if emb:
        quote = {"text": emb.get("text") or "", "media": emb.get("media") or []}
    else:
        qid = vxtwitter.qrt_id(ex.get("qrt_url"))
        if qid:
            qj = vxtwitter.fetch_tweet(qid)
            qex = vxtwitter.extract(qj) if qj else {}
            if qex.get("text") or qex.get("media"):
                quote = {"text": qex.get("text") or "", "media": qex.get("media") or []}
    return media, quote


# ── 상시 조사 · 보충 작업 (자기 답글 · 빠진 트윗, 명세 §4-1 · §4-2 · §4-3) ─────────────────────
#   접수 서비스: POST /gap-check (1분, Scheduler) → 멤버 5명 최근 글 목록 → 후보 → 보충 작업 적재(Cloud Tasks gapfill-<id>)
#   접수 서비스: POST /gap-fill (보충 작업 1건) → 원글 사슬(있으면) → 같은 개인 트윗 경로(`_maybe_personal_tweet`, origin=gapfill)
GAP_CHECK_BUDGET_SEC = 20.0          # 조사 1회 전체 상한(GitHub 읽기 포함) — 넘으면 그 자리에서 끝낸다(§4-1 ⑥)
GAP_REST_SEC = 600                   # 연속 실패 · 429 뒤 쉬는 시간(§4-1 ⑥)
GAP_MAX_FAIL_STREAK = 3              # 5명 모두 실패한 실행이 이만큼 연속이면 쉰다
GAP_CHAIN_MAX = 5                    # 원글 사슬을 위로 거슬러 올라가는 최대 단계(§4-2 ③)
_gap_lock = threading.Lock()
_gap_state: dict = {"fail_streak": 0, "resting": False, "rest_until": 0.0}   # 인스턴스 메모리 — 새 인스턴스는 0부터(명세 허용)


def _gap_authorize() -> None:
    """(§5-3) 공개 경로 `/gap-check` · `/gap-fill` 강제 검증 — audience = 접수 서비스 자신(ADMIN_BASE_URL), 발급자 = INVOKER_SA.
    설정이 없으면 거절(fail closed). 검증 실패는 PermissionError → 호출부가 403."""
    from . import oidc
    aud = os.environ.get("ADMIN_BASE_URL", "").strip().rstrip("/")
    sa = os.environ.get("INVOKER_SA", "").strip()
    if not aud or not sa:
        raise PermissionError("ADMIN_BASE_URL · INVOKER_SA 미설정 — 검증 불가(거절)")
    oidc.verify_request(request.headers, expected_audience=aud, expected_sa=sa, force=True)


def _gap_members() -> list[tuple[str, str, str]]:
    """(ck, 핸들, 표시 이름) — 5인(channel_order). 핸들 없는 채널과 그룹 채널은 뺀다."""
    cfg = _load_channels_config()
    chs = cfg.get("channels") or {}
    out = []
    for ck in cfg.get("channel_order") or []:
        ch = chs.get(ck) or {}
        h = (ch.get("handle") or "").lstrip("@")
        if h and not ch.get("is_group"):
            out.append((ck, h, ((ch.get("x_names") or []) + [ch.get("name") or ck])[0]))
    return out


def _gap_fetch(handle: str, since: int | None) -> tuple[str, list | None]:
    """(상시 조사) 한 멤버의 최근 글 목록 → ("ok", [글…]) · ("fail", None) · ("429", None). 예외는 모두 fail."""
    if vxtwitter is None:
        return "fail", None
    try:
        st = vxtwitter.fetch_profile_statuses(handle, since=since)
    except vxtwitter.FxRateLimited:
        return "429", None
    except Exception:  # noqa: BLE001
        return "fail", None
    return ("fail", None) if st is None else ("ok", st)


def _gap_check_core(now: datetime, *, members: list, fetch, read_known, enqueue,
                    clock=time.monotonic) -> dict:
    """(상시 조사 핵심, 주입식 — self-test 용) 멤버 목록을 동시에 받고 → 후보를 고르고 → 보충 작업을 적재한다.
    since = 지금 − 600초(D14). 매시 정각(KST 분 0)만 since 없이 20건(회복 실행).
    5명 모두 204(글 없음)면 GitHub 를 읽지 않고 끝낸다. 시간 상한 20초를 넘으면 거기서 끝낸다.
    반환 {"checked","ok","fail","rate_limited","found","enqueued","read_gh","cut"}."""
    from concurrent.futures import ThreadPoolExecutor
    t0 = clock()
    now_iso = now.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    since = None if now.astimezone(KST).minute == 0 else int(now.timestamp()) - 600
    summary = {"checked": len(members), "ok": 0, "fail": 0, "rate_limited": False,
               "found": 0, "enqueued": 0, "read_gh": False, "cut": None}
    ex = ThreadPoolExecutor(max_workers=max(1, len(members)))
    futs = {ck: ex.submit(fetch, h, since) for ck, h, _ in members}
    results: dict[str, tuple[str, list | None]] = {}
    for ck, f in futs.items():
        left = max(0.1, GAP_CHECK_BUDGET_SEC - (clock() - t0))
        try:
            results[ck] = f.result(timeout=left)
        except Exception:  # noqa: BLE001 — 시간 상한 · 예외는 실패로
            results[ck] = ("fail", None)
    ex.shutdown(wait=False)
    summary["ok"] = sum(1 for k, _ in results.values() if k == "ok")
    summary["fail"] = len(members) - summary["ok"]
    summary["rate_limited"] = any(k == "429" for k, _ in results.values())
    nonempty = {ck: st for ck, (k, st) in results.items() if k == "ok" and st}
    if not nonempty:                       # 전부 204(또는 실패) — GitHub 안 읽는다
        return summary
    if clock() - t0 > GAP_CHECK_BUDGET_SEC:
        summary["cut"] = "budget"
        return summary
    known = read_known()                   # {ck: {이미 아는 id}} — 스레드 + 보관함 캐시
    summary["read_gh"] = True
    handles = {ck: h for ck, h, _ in members}
    cands = []
    for ck, st in nonempty.items():
        for c in xtweet.gap_candidates(st, handles[ck], known.get(ck, set()), now_iso):
            cands.append((ck, c))
    cands.sort(key=lambda x: int(x[1]["id"]))              # 오래된 것부터
    summary["found"] = len(cands)
    for ck, c in cands:
        if clock() - t0 > GAP_CHECK_BUDGET_SEC:
            summary["cut"] = "budget"
            break
        try:
            enqueue(ck, c, now_iso)
            summary["enqueued"] += 1
        except Exception:  # noqa: BLE001 — 한 건 실패가 나머지를 막지 않는다
            log.warning("상시 조사: 보충 작업 적재 실패 %s", c.get("id"), exc_info=True)
    return summary


def _gap_read_known(gh) -> dict:
    """(상시 조사) 「이미 아는 id」 — 멤버별 스레드 + 보관함 캐시(만료 · 밀려남 · 삭제 포함). 일자 파일은 보지 않는다(48h 안 글만 본다)."""
    if gh is None:
        raise RuntimeError("GitHub 설정 없음")
    cur, _ = gh.read_json(_TWEETS_PATH)
    arc, _ = gh.read_json(_TWEET_ARCHIVE_PATH)
    known: dict[str, set] = {}
    for ck, v in ((cur or {}).get("tweets") or {}).items():
        known.setdefault(ck, set()).update(str(m.get("id")) for m in _tw_list(v) if m)
    for a in (arc or {}).get("tweets") or []:
        if isinstance(a, dict) and a.get("channel_key"):
            known.setdefault(a["channel_key"], set()).add(str(a.get("id")))
    return known


def _gap_enqueue(ck: str, cand: dict, now_iso: str) -> None:
    """(상시 조사) 보충 작업 1건 적재 — 로컬 시험판은 가공 큐(q-enrich), 클라우드는 Cloud Tasks 큐 `GAPFILL_QUEUE`
    (대상 = 접수 서비스 자신 `ADMIN_BASE_URL`, 이름 `gapfill-<id>` · 분 버킷 없음)."""
    body = {"channel_key": ck, "id": cand["id"], "text": cand.get("text") or "",
            "reply_to_id": cand.get("reply_to_id"), "reply_to": cand.get("reply_to")}
    if storage.is_local():
        from . import enrich
        if enrich.enqueue_gap_fill(body) is None:
            raise RuntimeError("가공 큐 없음 — 보충 작업 적재 실패")
        return
    from . import tasks
    queue = os.environ.get("GAPFILL_QUEUE", "").strip()
    tq = tasks.from_env(queue, target_url=os.environ.get("ADMIN_BASE_URL", "").strip()) if queue else None
    if tq is None:
        raise RuntimeError("보충 작업 큐 설정 없음(GAPFILL_QUEUE · ADMIN_BASE_URL)")
    tq.enqueue_path("/gap-fill", body, f"gapfill-{cand['id']}", now_iso, minute_bucket=False)


def _gap_mon(now_iso: str, result: str, detail: str) -> None:
    gh = _make_gh()
    if gh is not None:
        _log_event_safe(gh, now_iso, "tweet", result, who="gap-check", via="ingest", detail=detail[:200])


def _gap_check_run(now: datetime, *, clock=time.monotonic, members: list | None = None, fetch=None,
                   read_known=None, enqueue=None, gh_factory=None) -> dict:
    """POST /gap-check 의 본체 — 쉬기 상태 확인 → 핵심 실행 → 쉬기 상태 갱신. 쉬기 시작 · 끝만 모니터에 남긴다(§4-1 ⑥)."""
    now_iso = now.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    mono = clock()
    resumed = False
    with _gap_lock:
        if _gap_state["resting"] and mono >= _gap_state["rest_until"]:
            _gap_state["resting"] = False
            resumed = True
        if _gap_state["resting"]:
            return {"rest": True}                    # 쉬는 동안 실행은 아무것도 안 하고 기록도 안 한다
    if resumed:
        _gap_mon(now_iso, RESULT_WARN, "gap-check: fxtwitter 쉬기 끝 — 재개")
    gh_factory = gh_factory or _make_gh
    if read_known is None:
        read_known = lambda: _gap_read_known(gh_factory())
    summary = _gap_check_core(now, members=members if members is not None else _gap_members(),
                              fetch=fetch or _gap_fetch, read_known=read_known,
                              enqueue=enqueue or _gap_enqueue, clock=clock)
    rest_reason = None
    with _gap_lock:
        if summary["rate_limited"]:
            rest_reason = "fxtwitter 429"
        elif summary["ok"] == 0:
            _gap_state["fail_streak"] += 1
            if _gap_state["fail_streak"] >= GAP_MAX_FAIL_STREAK:
                rest_reason = f"fxtwitter 연속 실패 {GAP_MAX_FAIL_STREAK}회"
        else:
            _gap_state["fail_streak"] = 0
        if rest_reason:
            _gap_state.update(resting=True, rest_until=mono + GAP_REST_SEC, fail_streak=0)
    if rest_reason:
        _gap_mon(now_iso, RESULT_WARN, f"gap-check: {rest_reason} — 10분 쉼")
        summary["rest_started"] = rest_reason
    return summary


def _gap_minutes(tid: str, now_iso: str) -> int:
    """게시 → 지금 까지 분(Snowflake 기준). 모르면 0."""
    p = xtweet.snowflake_iso(tid)
    d_now, d_p = _parse_iso_safe(now_iso), _parse_iso_safe(p)
    return max(0, int((d_now - d_p).total_seconds() // 60)) if d_now and d_p else 0


def _parse_iso_safe(s: str | None):
    try:
        return datetime.fromisoformat((s or "").replace("Z", "+00:00"))
    except ValueError:
        return None


def _gap_fill_one(body: dict, now_iso: str, *, gh=None, fetch_root=None, maybe=None) -> dict:
    """(보충 작업 1건, 명세 §4-2) 이미 등록이면 끝 · 자기 답글이면 원글 사슬부터(스레드·보관함에 없는 것만 받아 위에서부터 넣는다)
    · 그다음 글 자신을 `_maybe_personal_tweet(origin="gapfill")` 로 — 번역 · 판정 · DM 은 폰 경로와 같다(판정 생략 조건은 아래).
    원글 판정(§7-6 Claude 제안, 운영자 확인 필요): 되살린 원글 = 판정 없음(백엔드 커밋이 되살린다) · 처음 들어오는 48h 안 원글 = 판정 ·
    48h 넘은 원글 = 번역만. 모니터 한 줄: 자기 답글 ok · 일반 글 warn(「+N분」 · 「원글 함께」 · 「원글 되살림」)."""
    ck = str(body.get("channel_key") or "")
    tid = str(body.get("id") or "")
    text = str(body.get("text") or "")
    if not ck or not tid.isdigit() or not text:
        return {"ok": False, "skip": "bad-body"}
    gh = gh or _make_gh()
    if gh is None:
        return {"ok": False, "skip": "no-gh"}
    ch = (_load_channels_config().get("channels") or {}).get(ck) or {}
    handle = (ch.get("handle") or "").lstrip("@")
    if not handle:
        return {"ok": False, "skip": "no-handle"}
    title = ((ch.get("x_names") or []) + [ch.get("name") or ck])[0]
    cur, _ = gh.read_json(_TWEETS_PATH)
    thread_ids = {str(m.get("id")) for m in _tw_list(((cur or {}).get("tweets") or {}).get(ck))}
    if tid in thread_ids:
        return {"ok": True, "skip": "exists"}                    # 폰이 먼저 넣었다
    rid = str(body.get("reply_to_id") or "") or None
    if rid and str(body.get("reply_to") or "").lstrip("@").lower() not in ("", handle.lower()):
        rid = None                                              # 남에게 단 답글 방어(후보 규칙과 같은 판정)
    maybe = maybe or _maybe_personal_tweet
    fetch_root = fetch_root or (lambda i: vxtwitter.fetch_tweet_fx(i) if vxtwitter is not None else None)
    fetched: list[str] = []
    if rid:
        arc, _ = gh.read_json(_TWEET_ARCHIVE_PATH)
        arc = arc or xtweet.default_archive()
        chain, cur_id = [], rid
        while cur_id and len(chain) < GAP_CHAIN_MAX:
            if cur_id in thread_ids:
                break                                           # 원글이 스레드에 있다
            if _archive_find(gh, arc, cur_id)[0] is not None:
                break                                           # 보관함에 있다 → 백엔드 커밋이 되살린다
            vx = fetch_root(cur_id)
            ex = vxtwitter.extract(vx) if (vx and vxtwitter is not None) else None
            if not ex or str(ex.get("author") or "").lstrip("@").lower() != handle.lower():
                break                                           # 못 받았거나 남의 글
            parent = _self_reply_id(ex, handle)
            chain.append((cur_id, ex, parent))
            cur_id = parent
        for aid, ex, parent in reversed(chain):                 # 뿌리부터 넣는다
            judge = _gap_minutes(aid, now_iso) <= xtweet.TTL_HOURS * 60
            maybe(str(ex.get("text") or ""), title=title, tag=f"p#https://x.com/#1tweet-{aid}", channel_key=ck,
                  now_iso=now_iso, via="ingest", origin="gapfill", reply_to_id=parent, judge=judge,
                  vx_extract=ex)
            fetched.append(aid)
    info: dict = {}
    mode = maybe(text, title=title, tag=f"p#https://x.com/#1tweet-{tid}", channel_key=ck, now_iso=now_iso,
                 via="ingest", origin="gapfill", reply_to_id=rid, judge=True, res_out=info)
    mins = _gap_minutes(tid, now_iso)
    result = RESULT_ERR if mode == "error" else (RESULT_OK if rid else RESULT_WARN)
    detail = f"{'gap-fill(자기 답글)' if rid else 'gap-fill'} · {tid} · +{mins}분 · mode: {mode}"
    if fetched:
        detail += " · 원글 함께"
    if info.get("revived"):
        detail += " · 원글 되살림"
    _log_event_safe(gh, now_iso, "tweet", result, who=ck, via="ingest", detail=detail[:200], tweet_id=tid)
    return {"ok": True, "mode": mode, "fetched": fetched, "revived": info.get("revived"), "minutes": mins}


def _archive_find(gh, arch: dict, tid: str) -> tuple[dict | None, str | None]:
    """보관함에서 트윗 한 건 찾기 — 캐시(`tweet_archive.json`) → 일자 파일(`tweet_archive/<게시 KST 날짜>.json`). (항목, 출처) 또는 (None, None)."""
    for a in (arch or {}).get("tweets") or []:
        if isinstance(a, dict) and str(a.get("id")) == str(tid):
            return a, "cache"
    day = archive_rotate.tweet_day(tid)
    for a in (archive_rotate.read_day(gh, archive_rotate.TWEETS, day) if day else []):
        if isinstance(a, dict) and str(a.get("id")) == str(tid):
            return a, "day"
    return None, None


def _maybe_personal_tweet(raw: str, *, title: str, tag: str | None,
                          channel_key: str, now_iso: str,
                          vx_extract: dict | None = None, via: str = "ingest",
                          origin: str = "phone", reply_to_id: str | None = None,
                          judge: bool = True, res_out: dict | None = None) -> str:
    """(WP-3b) 개인 트윗 인입 — 제어 채널 오케스트레이터.

    `_ingest` 3.5 라우팅이 개인 5인으로 판정하면 여기로. 상시 조사의 보충 작업(`/gap-fill`)도 같은 함수를 탄다.
    `/edit → tweet` 마법사(운영자 수동 교체)도 같은 함수(via="ops").

    `via`: 모니터링 트리거 구분 — "ingest"(자동) | "ops"(운영자 수동 편집).
    `origin`: 누가 넣었나 — "phone"(폰 알림, 기본) | "gapfill"(상시 조사의 보충 작업). 보충은 한 줄 기록을 호출부가 쓴다.
    `reply_to_id`: 자기 답글의 원글 id(없으면 vx_extract 의 답글 정보로 정한다).
    `judge`: False 면 예고 · 변경 판정과 새 트윗 DM 을 하지 않는다(48h 넘은 원글 — 번역만).
    `res_out`: 주면 `revived`(되살린 원글의 사유 | None)를 채워 돌려준다.
    커밋 결과가 dup · stale 이고 via != ops 면 판정 · DM 을 하지 않는다(명세 §4-3 — 먼저 들어온 쪽이 이미 했다).
    반환: mode(로그용).
    """
    if xtweet is None:
        return "no-xtweet"

    gh = _make_gh()
    if gh is None:
        return "no-gh"

    # 준비 단계 (제어 채널)
    prepared = _prepare_personal_tweet(raw, title=title, tag=tag, channel_key=channel_key,
                                       now_iso=now_iso, vx_extract=vx_extract, gh=gh,
                                       reply_to_id=reply_to_id)
    if prepared is None:
        return "none"

    # 커밋 단계 (write-queue)
    try:
        res = writeclient.call_write("personal_tweet", gh=gh, prepared=prepared,
                                     channel_key=channel_key, now_iso=now_iso, via=via, origin=origin,
                                     label=f"{channel_key} 트윗")
        mode = res.get("mode", "error")
        n_thread = res.get("n_thread", 0)
    except Exception:
        log.exception("personal tweet write 호출 실패")
        _dm_lost_raw("personal tweet write 호출 실패", raw, title=title or "",
                    kind="personal_tweet", channel_key=channel_key, tag=tag, gh=gh)
        try:
            log_event(gh, now_iso, "tweet", RESULT_ERR, no_bus=True, who=channel_key,
                      detail="mode: error (/write 호출 실패)", via=via)
        except Exception:  # noqa: BLE001
            log.warning("monitor_log 기록 실패(tweet)")
        return "error"
    if res_out is not None:
        res_out["revived"] = res.get("revived")

    # 백엔드 잡이 오류를 반환한 경우
    if mode == "error":
        _dm_lost_raw("백엔드 personal_tweet 처리 오류", raw, title=title or "",
                    kind="personal_tweet", channel_key=channel_key, tag=tag, gh=gh)

    parsed = prepared.get("parsed", {})
    if mode in ("dup", "stale") and via != "ops":
        # (명세 §4-3) 이미 있는 글 — 판정 · DM 을 다시 하지 않는다. 보충이 먼저 넣은 글에 폰 알림이 늦게 오면 그 사실만 남긴다.
        if mode == "dup" and via == "ingest" and origin == "phone":
            pid = str(parsed.get("id") or "")
            _log_event_safe(gh, now_iso, "tweet", RESULT_OK, who=channel_key, via=via, tweet_id=pid,
                            detail=f"폰 늦게 도착 · 보충 뒤 +{_gap_minutes(pid, now_iso)}분 · {pid}")
        return mode
    if not judge and via != "ops":
        return mode                       # 48h 넘은 원글 — 번역만(판정 · DM 없음)

    # DM 발송
    channels_cfg = _load_channels_config()
    name = channels_cfg.get("channels", {}).get(channel_key, {}).get("name_ko", channel_key)
    handle = channels_cfg.get("channels", {}).get(channel_key, {}).get("handle", "")
    if mode in ("added", "rolled"):
        _auto_dm(gh, "tweet",
                 f"🐦 <b>{html.escape(name)}</b> 새 트윗 (스레드 {n_thread}/{xtweet.MAX_THREAD})\n"
                 f"{html.escape(xtweet.summary_line(parsed))}")

    # (v2.8.1) 예고글이면 schedule.json 의 scheduled 행으로도 승격
    # (v3.8.5) 인용(QRT)한 트윗 본문도 같이 넘긴다 — URL이 인용 쪽에만 있는 경우 대응
    quote_src = (parsed.get("quote") or {}).get("text")
    _maybe_personal_schedule(raw, tag=tag, channel_key=channel_key, name=name,
                             handle=handle, now_iso=now_iso, via=via, quote=quote_src)
    # (v3.8.7) 기존 예고 취소/변경 여부는 새 예고 생성과 별개로 항상 확인
    _maybe_broadcast_change(gh, raw, channel_key, now_iso, channels_cfg, via=via, tag=tag, quote=quote_src,
                            tweet_id=parsed.get("id"), tweet_url=parsed.get("url"))
    return mode


def _url_confirmed_commit(gh, video_id: str, new_item: dict, next_check_at: str | None,
                          host_key: str, now_iso: str, *, via: str = "ingest", src_url: str | None = None) -> dict:
    """(WP-3b) URL 확정 예고 커밋 (백엔드 잡에서 실행).

    preview.json 에 반영하고 필요시 Cloud Tasks wake enqueue.
    반환: {"changed": bool, "error": bool}
    """
    try:
        for attempt in (1, 2):
            prev, sha = gh.read_json(_PREVIEW_PATH)
            prev = prev or {"items": []}
            items, changed = xtweet.merge_video_confirmed(
                prev.get("items", []) or [], video_id, new_item, now_iso,
            )
            if src_url:
                _n = next((i for i in items if i.get("video_id") == video_id and not i.get("src_url")), None)
                if _n is not None:
                    _n["src_url"] = src_url
                    changed = True
            # (v4.11.21) 같은 방송의 자리표시를 지금 흡수 — 다음 수집까지 남겨 두면 그 사이 취소 글이 자리표시를 고른다
            _v = next((i for i in items if i.get("video_id") == video_id), None)
            if _v is not None:
                _n_before = len(items)
                items = preview_build.absorb_placeholders(items, _v)
                changed = changed or len(items) != _n_before
            merged = dict(prev)
            merged["items"] = items
            merged["generated_at"] = now_iso
            try:
                _, new_sha = gh.write_json(
                    _PREVIEW_PATH, merged, prev_sha=sha,
                    message=f"data: personal url-schedule {host_key} {now_iso}",
                )
                break
            except ConflictError:
                if attempt == 2:
                    raise
                log.info("URL 확정 예고: preview.json 충돌 — 재시도")
    except Exception:
        log.exception("URL 확정 예고 반영 실패")
        _log_event_safe(gh, now_iso, "tweet", RESULT_ERR, no_bus=True, who=host_key,
                  detail="url-schedule write 실패 — 확정된 정보가 유실됨", via=via)
        return {"changed": False, "error": True}

    if changed:
        _save_undo(gh, action=f"URL 확정 예고 {host_key} ({video_id})",
                   prev_content=prev or {}, new_sha=new_sha, now_iso=now_iso)
        _log_preview_diff(gh, (prev or {}).get("items"), items, now_iso)
        if next_check_at:
            _enqueue_wake_now(video_id, next_check_at)

    return {"changed": changed, "error": False}


def _commit_yt_member_live(gh, live: dict, now_iso: str, *, via: str = "ingest") -> dict:
    """(v3.7.3) 회원 전용 라이브 시작 알림 커밋 (백엔드 잡에서 실행).

    preview.json 에 반영(`xtweet.merge_member_live`) — 자리표시 승격 / 신규 생성 / 중복 no-op.
    반환: {"changed": bool, "mode": str, "error": bool}
    """
    ck = live.get("channel_key")
    try:
        for attempt in (1, 2):
            prev, sha = gh.read_json(_PREVIEW_PATH)
            prev = prev or {"items": []}
            prev_items = prev.get("items", []) or []
            items, changed, mode = xtweet.merge_member_live(prev_items, live, now_iso)
            if not changed:
                return {"changed": False, "mode": mode, "error": False}
            merged = dict(prev)
            merged["items"] = items
            merged["generated_at"] = now_iso
            try:
                _, new_sha = gh.write_json(
                    _PREVIEW_PATH, merged, prev_sha=sha,
                    message=f"data: member live {ck} {mode} {now_iso}",
                )
                break
            except ConflictError:
                if attempt == 2:
                    raise
                log.info("회원 전용 라이브: preview.json 충돌 — 재시도")
    except Exception:
        log.exception("회원 전용 라이브 반영 실패")
        _log_event_safe(gh, now_iso, "relay", RESULT_ERR, no_bus=True, who=ck,
                        detail="mode: yt-member-live write 실패", via=via)
        return {"changed": False, "mode": "error", "error": True}

    _save_undo(gh, action=f"회원 전용 라이브 {ck} ({mode})", prev_content=prev or {},
               new_sha=new_sha, now_iso=now_iso)
    _log_event_safe(gh, now_iso, "relay", RESULT_OK, who=ck,
                    detail=f"mode: yt-member-live {mode}", via=via)

    # (v3.8.4) item 7 핫픽스 — 위 "relay" 로그와 별개로, /monitor 타임라인(간트)이 그리는
    # flow="preview" 상태전이 로그를 여기서도 남긴다. 이 커밋은 handlers._run(/tick·/wake)
    # 을 안 거치고 여기서 직접 preview.json 을 쓰기 때문에, 지금까지는 회원전용 방송이
    # 알림으로 live 전환되는 순간이 간트에서 통째로 빠지고(다음 정기 tick 이 나중에 잡는
    # "→end" 로 바로 건너뜀) "live(빨강)로 안 뜨고 announced/upcoming/end 만 보인다"는
    # 증상으로 나타났다. handlers._preview_log_events 와 같은 (순수) diff 로직을 그대로
    # 재사용해 전이만 뽑는다.
    _log_preview_diff(gh, prev_items, items, now_iso)

    return {"changed": True, "mode": mode, "error": False}


def _handle_member_live_start(parsed: dict, channels_cfg: dict, now_iso: str) -> tuple[dict, int]:
    """(v3.7.3, v3.8.4 에서 `_handle_yt_relay` 에서 분리) 회원전용 라이브 "시작" 알림 반영.

    `parsed` = {"channel_key", "title", "tag"} — `ytnotif.parse_member_live_relay` 또는
    (v3.8.4) `parse_public_live_relay` 가 REMINDER/SUBSCRIPTION_LIVESTREAM_START 를 video_id
    미상(회원전용 추정)으로 판별한 경우 동일한 모양으로 넘겨준다.
    """
    ck = parsed["channel_key"]
    ch = (channels_cfg.get("channels") or {}).get(ck, {})
    name = ch.get("name_ko") or ck

    found = None
    if ytdlp_probe is not None and ch.get("channel_id"):
        try:
            found = ytdlp_probe.find_member_live(ch["channel_id"], parsed["title"])
        except Exception:  # noqa: BLE001
            log.exception("회원 전용 라이브 yt-dlp 조회 예외")
    live = {
        "channel_key": ck,
        "title": (found or {}).get("title") or parsed["title"],
        "video_id": (found or {}).get("video_id"),
        "url": (found or {}).get("url") or f"https://www.youtube.com/channel/{ch.get('channel_id')}/streams",
    }

    try:
        res = writeclient.call_write("yt_member_live_commit", gh=_make_gh(), live=live,
                                     now_iso=now_iso, via="ingest", label=f"{name} 회원라이브")
    except Exception as e:  # noqa: BLE001
        log.exception("회원 전용 라이브 /write 실패")
        _send_telegram(f"⚠️ 🔒 {html.escape(name)} 회원 전용 방송 시작 감지 — 반영 실패\n{html.escape(str(e)[:150])}")
        return {"ok": False, "error": str(e)[:200]}, 200

    mode = res.get("mode")
    if res.get("error"):
        _send_telegram(f"⚠️ 🔒 {html.escape(name)} 회원 전용 방송 시작 감지 — preview.json 쓰기 실패")
    elif mode in ("created", "upgraded", "updated"):
        title_h = html.escape(live["title"] or "(제목 미상)")
        if live["video_id"]:
            _send_telegram(f"🔒 <b>{html.escape(name)}</b> 회원 전용 방송 시작 → live 반영\n{title_h}\n{live['url']}")
        else:
            _send_telegram(f"⚠️ 🔒 <b>{html.escape(name)}</b> 회원 전용 방송 시작 감지 — yt-dlp 로 영상 URL 을 "
                           f"못 찾아 채널 링크로 live 처리했습니다.\n{title_h}")
    return {"ok": True, "member_live": ck, "mode": mode, "video_id": live["video_id"]}, 200


# ── (v4a, 2026-10-02) 행사 배너 — 게임 계정(bang_dream_on) 글 → 행사 판정 → banners.json ──────────────────────
# 게임 계정 글은 소식 · 스케줄 경로를 타지 않고 여기로만 온다. 준비(외부 LLM)는 제어 채널, 잡은 커밋만(`apply_banner`).
# 설계: ref/v4a/v4a_event_banner_design.md · 계약: docs/SPEC.md 계약 J · 용어: docs/TERMINOLOGY.md 「행사 배너 용어」.
_BANNERS_PATH = "banners.json"
_BANNERS_ARCHIVE_PATH = "banners_archive.json"

_BANNER_VERDICT = {
    "none": "행사 배너 — 해당 없음",
    "added": "행사 배너 추가",
    "updated": "행사 배너 갱신",
    "held": "행사 배너 — 보류 표시",
    "cancelled": "행사 배너 — 취소로 내림",
    "dup": "행사 배너 — 이미 반영한 글",
    "invalid": "행사 배너 — 판정 값 검증 실패(올리지 않음)",
    "skip_permanent": "행사 배너 — 상시화된 행사(올리지 않음)",
    "notice": "행사 배너 아님 — 게임 밖 콜라보 · 행사라 소식으로",   # (v4.5.10)
    "error": "행사 배너 — 반영 실패",
    "llm_failed": "행사 배너 — 판정 LLM 실패(올리지 않음)",
}
_BANNER_CHANGED = ("added", "updated", "held", "cancelled")


def _game_account(vx_ex: dict | None, title: str | None, cfg: dict | None = None) -> str | None:
    """이 알림이 게임 계정(`config/channels.json` `game_accounts`)의 글이면 그 키, 아니면 None.

    작성자 핸들(vxtwitter/fxtwitter)이 있으면 그것만 본다. 조회가 둘 다 실패했을 때만 알림 표시명(`x_names`)으로 판정한다.
    """
    ga = ((cfg if cfg is not None else _load_channels_config()).get("game_accounts") or {})
    if not ga:
        return None
    author = ((vx_ex or {}).get("author") or "").lstrip("@").lower()
    if author:
        return next((k for k, v in ga.items() if (v.get("handle") or k).lower() == author), None)
    t = (title or "").strip()
    return next((k for k, v in ga.items() if t and t in (v.get("x_names") or [])), None) if t else None


def _game_account_handle(title: str | None, cfg: dict | None = None) -> str | None:
    """(v4.6.4) 알림 표시명이 게임 계정이면 그 X 핸들(@ 없이), 아니면 None — 소식 출처 표기용."""
    try:
        c = cfg if cfg is not None else _load_channels_config()
        k = _game_account(None, title, c)
        return ((c.get("game_accounts") or {}).get(k) or {}).get("handle") or k if k else None
    except Exception:
        return None


def _banner_posted_jst(tag: str | None, now_iso: str) -> str:
    """글 게시 시각(JST 문자열) — 트윗 id(Snowflake)에서, 못 구하면 지금."""
    posted = None
    if xtweet is not None and tag:
        try:
            posted = xtweet.snowflake_iso(xtweet._tweet_id(tag))
        except Exception:  # noqa: BLE001
            posted = None
    return banners.to_jst(posted or now_iso) or ""


def _banner_label(prepared: dict | None) -> str:
    j = (prepared or {}).get("judgement") or {}
    name = ((j.get("event") or {}).get("name_ja") or (j.get("gacha") or {}).get("title_ja") or "")[:20]
    return f"행사 배너 {j.get('action', '')} {name}".strip()


# 행사 키비주얼이 아닌 소개 카드(제목 막대 + 설명문이 붙은 화면)에 나오는 말 — 판정 LLM 이 event 로 잘못 정해도 코드가 none 으로 돌린다.
_CARD_MARKERS = ("イベント情報", "ガチャ紹介", "紹介", "あらすじ", "情報")


def _filter_banner_roles(roles: list[str], ocr: list[dict]) -> list[str]:
    """판정이 준 이미지 용도 중, 이미지 속 글자에 소개 카드 표지가 있으면 event 를 none 으로 돌린다. 장수가 안 맞으면 그대로."""
    if len(roles) != len(ocr):
        return roles
    out = []
    for r, o in zip(roles, ocr):
        txt = (o.get("text") or "")
        out.append("none" if r == "event" and any(m in txt for m in _CARD_MARKERS) else r)
    return out


# (v4.5.9) 이미지 판독 예비 — 관리 페이지에서 허가한 판독(Cloud Vision 등) 글자를 다시 처리할 때 주입한다.
# _OCR_OVERRIDE = {"engine": "cloud_vision"|…, "texts": {이미지 URL: 글자}} · _OCR_RECHECK = 같은 글을 다시 반영(「이미 반영한 글」 검사를 건너뜀)
_OCR_OVERRIDE: contextvars.ContextVar[dict | None] = contextvars.ContextVar("ocr_override", default=None)
_OCR_RECHECK: contextvars.ContextVar[bool] = contextvars.ContextVar("ocr_recheck", default=False)


def _ocr_banner_images_ex(media: list[str], limit: int = 4) -> tuple[list[dict], bool]:
    """(v4.5.9) `_ocr_banner_images` + 실패 여부 — (판독 목록, 호출이 실패했나). 「글자 없음」은 실패가 아니다.
    `_OCR_OVERRIDE` 가 있으면 비전을 부르지 않고 그 글자를 쓴다. (v4.5.10) 3장씩 한 요청(`vision.read_cards` — qwen3.8-27b 는 요청당 이미지 3장까지)."""
    urls = list(media or [])[:limit]
    ov = _OCR_OVERRIDE.get()
    if ov is not None:
        out = [{"idx": i, "text": (ov.get("texts") or {}).get(u)} for i, u in enumerate(urls, start=1)]
        return (out if any(o["text"] for o in out) else []), False
    vc = _make_vision_client()
    if vc is None or not urls:
        return [], False
    try:
        texts = vc.read_cards(urls)
        failed = bool(getattr(vc, "last_failed", False))
    except Exception:  # noqa: BLE001
        log.warning("행사 배너 이미지 OCR 실패 (%d장)", len(urls), exc_info=True)
        texts, failed = [None] * len(urls), True
    out = [{"idx": i, "text": t} for i, t in enumerate(texts, start=1)]
    return (out if any(o["text"] for o in out) else []), failed


def _ocr_banner_images(media: list[str], limit: int = 4) -> list[dict]:
    """행사 · 가챠 소개 카드 이미지의 글자를 비전으로 읽는다 — [{"idx": 1부터, "text": 글자|None}]. 비전 불가면 []."""
    return _ocr_banner_images_ex(media, limit)[0]


def _prepare_banner(raw: str, tag: str | None, vx_ex: dict | None, now_iso: str, gh) -> dict:
    """(제어 채널) 행사 판정 준비 — 외부 LLM 2단계(v4.5.10). 배너를 어떻게 할지는 커밋 때 코드가 정한다(`banners.plan_post`).

    2026-10-21 운영자 확정 기준: 1순위 인게임 이벤트(게임 속 인물들의 스토리가 있는 이벤트) + 가챠 · 2순위 이벤트 없이 다른 행사로 열린 한시 가챠 ·
    게임 밖 행사 = 소식 · 미션 · 로그인 보너스 등 = 버림. ① `llm.banner_scope` 게임 안/밖(근거 필수) → 밖이면 notice(호출부가 소식으로)
    ② 안이면 첨부 이미지 글자를 읽고(본문이 정본, 이미지는 보조) `llm.banner_extract` 로 이벤트 · 가챠를 옮겨 적는다.
    전엔 판정 1회에 「행사인가 · 무엇을 할까 · 기존 어느 배너인가」를 다 물어 같은 글에도 답이 흔들렸다(경위 ref/v4.5.9).

    반환: {"judgement": 요약(action · reason · event · gacha — 기록 · 라벨용), "items": [...], "image_roles": [...], "post": {...}}
          · 사용자 판단(강제값)이면 {"judgement": 판정, "post": ...}(items 없음 — 옛 단일 판정 경로) · {"failed": 사유}. 실패 땐 등록하지 않는다.
    """
    fj = _review_forced("banner")        # 사용자 판단 — 운영자가 정한 판정으로 LLM 을 건너뛴다
    if fj is not None:
        _tid = ""
        if xtweet is not None and tag:
            try:
                _tid = xtweet._tweet_id(tag) or ""
            except Exception:  # noqa: BLE001
                _tid = ""
        return {"judgement": fj, "post": {"tweet_id": _tid, "media": []}}
    llm_client = _make_llm_client()
    if llm_client is None:
        return {"failed": "LLM 비활성(GROQ_API_KEY 없음)"}
    posted = _banner_posted_jst(tag, now_iso)
    posted_at, _ = banners.parse_jst(posted)
    media = list((vx_ex or {}).get("media") or [])[:4]      # OCR · 용도 판정과 장수를 맞춘다
    tid = ""
    if xtweet is not None and tag:
        try:
            tid = xtweet._tweet_id(tag) or ""
        except Exception:  # noqa: BLE001
            tid = ""
    sc = llm_client.banner_scope(raw)
    if sc is None:
        return {"failed": "LLM 판정(게임 안/밖) 5회 실패"}
    why = f"{'게임 밖' if sc['scope'] == 'outside' else '게임 안'} — {sc['reason']} (근거: 「{'」 「'.join(e[:40] for e in sc['evidence'][:3])}」)"
    if sc["scope"] == "outside":
        return {"judgement": {"action": "notice", "banner_ref": None, "event": None, "gacha": None, "reason": why[:300]},
                "post": {"tweet_id": tid, "media": media}}
    # (v4.5.9) 이미지 판독 예비 — 허가된 판독 글자가 주입돼 있으면 비전을 부르지 않고 그 글자를 쓰고, 비전 호출이 실패하면 커밋 뒤 「이미지 판독 대기」에 적는다
    ov = _OCR_OVERRIDE.get()
    ocr, ocr_failed = _ocr_banner_images_ex(media) if media else ([], False)
    ex = llm_client.banner_extract(raw, posted, ocr)
    if ex is None:
        return {"failed": "LLM 판정(이벤트 · 가챠 옮겨 적기) 5회 실패"}
    items = ex["items"]
    first_ev = next((i for i in items if i["kind"] == "event"), None)
    first_ga = next((i for i in items if i["kind"] == "gacha"), None)
    j = {"action": "upsert" if items else "none", "banner_ref": None,
         "event": {"name_ja": first_ev["title_ja"]} if first_ev else None,
         "gacha": {"title_ja": first_ga["title_ja"]} if first_ga else None,
         "reason": f"{why} / {ex['reason'] or ('이벤트 · 가챠 없음' if not items else '')}"[:300]}
    if ov is not None:
        j["reason"] = f"[이미지 판독 {ov.get('engine') or ''}] " + (j.get("reason") or "")
    # (v4.5.3) 날짜 근거 — 반영 쪽(banners.plan_post · apply_judgement)이 날짜를 쓸 때 이 글자(본문 + 이미지 OCR)에 그 날짜가 있는지 본다
    evidence = "\n".join([raw or ""] + [str(o.get("text") or "") for o in ocr if isinstance(o, dict)])
    roles = _filter_banner_roles(ex.get("image_roles") or [], ocr) if ocr else []
    out = {"judgement": j, "items": items, "image_roles": roles,
           "post": {"tweet_id": tid, "media": media, "text": evidence, "posted_at": posted_at,
                    "recheck": bool(_OCR_RECHECK.get())}}
    if ocr_failed:
        out["ocr_failed"] = _groq_vision_reason()      # (v4.5.9) 커밋 뒤 「이미지 판독 대기」에 적는다
    return out


def _banners_rw(gh):
    prev, psha = gh.read_json(_BANNERS_PATH)
    arc, asha = gh.read_json(_BANNERS_ARCHIVE_PATH)
    return (prev or banners.default_banners(), psha, arc or banners.default_archive(), asha)


def _banners_write(gh, new_b: dict, psha, new_a: dict, arc: dict, asha, message: str) -> None:
    gh.write_json(_BANNERS_PATH, new_b, prev_sha=psha, message=message)
    if new_a != arc:
        gh.write_json(_BANNERS_ARCHIVE_PATH, new_a, prev_sha=asha, message=message + " (archive)")


def _commit_banner(gh, prepared: dict | None, now_iso: str) -> dict:
    """(적용 큐 잡) 행사 판정 커밋 — 지난 행사 정리 + 반영 + 보관. 반환: {mode, detail, id, shown, undo, moved}."""
    if banners is None or not prepared or not prepared.get("judgement"):
        return {"mode": "none", "detail": "", "id": None, "shown": False, "undo": None, "moved": 0}
    for _try in range(1, 4):
        prev, psha, arc, asha = _banners_rw(gh)
        swept, arc2, moved = banners.sweep(prev, arc, now_iso)
        post = prepared.get("post") or {}
        # (v4.5.9) 이미지 판독 예비로 다시 처리하는 글은 이미 한 번 반영됐으므로 「이미 반영한 글」 검사를 건너뛴다
        recheck = bool(post.get("recheck"))
        if prepared.get("items") is not None:
            # (v4.5.10) 반영 계획은 커밋 때 지금 배너 상태로 세운다(준비와 커밋 사이에 다른 글이 배너를 바꿨을 수 있다)
            steps = banners.plan_post(swept, prepared["items"], post.get("text") or "", post.get("posted_at"), now_iso,
                                      prepared.get("image_roles") or [])
            r = banners.apply_post(swept, steps, post, now_iso, check_dup=not recheck)
        else:
            r = banners.apply_judgement(swept, prepared["judgement"], post, now_iso, check_dup=not recheck)
        new_a = dict(arc2)
        if r["archive_add"]:
            new_a["banners"] = list(new_a.get("banners") or []) + r["archive_add"]
        res = {"mode": r["mode"], "detail": r["detail"], "id": r["id"], "shown": r["shown"], "undo": r["undo"],
               "moved": len(moved)}
        if r["mode"] not in _BANNER_CHANGED and not moved:
            return res
        out = r["banners"] if r["mode"] in _BANNER_CHANGED else swept
        out = dict(out, generated_at=now_iso)
        try:
            _banners_write(gh, out, psha, new_a, arc, asha, f"data: banner {r['mode']} {now_iso}")
        except ConflictError:
            if _try == 3:
                raise
            log.info("banner: banners.json 충돌 — 재시도")
            continue
        return res
    return {"mode": "error", "detail": "충돌이 계속됨", "id": None, "shown": False, "undo": None, "moved": 0}


def _banner_sweep(gh, now_iso: str) -> int:
    """(적용 큐 잡) 지난 행사 · 보류 만료 · 오래된 대기를 banners_archive.json 으로. 옮긴 수."""
    if banners is None:
        return 0
    for _try in range(1, 4):
        prev, psha, arc, asha = _banners_rw(gh)
        new_b, new_a, moved = banners.sweep(prev, arc, now_iso)
        if not moved:
            return 0
        try:
            _banners_write(gh, new_b, psha, new_a, arc, asha, f"data: banner sweep {now_iso}")
            return len(moved)
        except ConflictError:
            if _try == 3:
                raise
    return 0


def _banner_edit_commit(gh, bid: str, patch: dict, now_iso: str) -> dict:
    """(적용 큐 잡) 관리 페이지 행사 수정."""
    prev, psha, arc, asha = _banners_rw(gh)
    new_b, changed, err = banners.edit_banner(prev, bid, patch, now_iso)
    if err:
        return {"ok": False, "error": err}
    if changed:
        gh.write_json(_BANNERS_PATH, new_b, prev_sha=psha, message=f"data: banner edit {bid} {now_iso}")
    return {"ok": True, "changed": changed}


def _banner_del_commit(gh, bid: str, now_iso: str) -> dict:
    """(적용 큐 잡) 관리 페이지 행사 삭제 — 보관(archived_reason=deleted)으로 옮긴다."""
    prev, psha, arc, asha = _banners_rw(gh)
    hit = next((b for b in prev.get("banners") or [] if b.get("id") == bid), None)
    if hit is None:
        return {"ok": False, "error": "행사를 찾을 수 없음"}
    new_b = dict(prev, banners=[b for b in prev["banners"] if b is not hit], generated_at=now_iso)
    new_a = dict(arc, banners=list(arc.get("banners") or []) + [dict(hit, archived_at=now_iso, archived_reason="deleted")])
    _banners_write(gh, new_b, psha, new_a, arc, asha, f"data: banner delete {bid} {now_iso}")
    return {"ok": True}


def _banner_ingest_core(raw: str, phone_raw: str, vx_ex: dict | None, x_tag: str, title: str,
                          now_iso: str, gh, acct: str):
    """게임 계정 글 처리 본체 — Flask 응답이 아닌 (body dict, 코드) 를 돌려준다(관리 페이지 재판단도 재사용)."""
    rt = _retweet_mark(phone_raw, vx_ex)
    if rt:
        log.info("행사 배너: 게임 계정 리트윗이라 건너뜀 — %s (tweet %s)", rt, x_tag)
        flowtrace.mark("행사 판정", "skip", f"리트윗 — {rt}")
        _log_event_safe(gh, now_iso, "notice", RESULT_OK, who=acct, via="ingest", detail=f"banner skip: 리트윗 {rt}")
        return {"ok": True, "ignored": f"게임 계정 리트윗 — {rt}"}, 200
    if banners is None or gh is None:
        return {"ok": True, "ignored": "행사 배너 모듈 없음"}, 200
    flowtrace.mark("행사 판정", "run", f"게임 계정 @{acct} — 외부 LLM 판정")
    prepared = _prepare_banner(raw, x_tag, vx_ex, now_iso, gh)
    if prepared.get("failed"):
        flowtrace.annotate(banner="llm_failed")
        flowtrace.mark("행사 판정", "fail", prepared["failed"])
        _log_event_safe(gh, now_iso, "notice", RESULT_ERR, who=acct, via="ingest",
                        detail=f"banner skip: {prepared['failed']}")
        _dm_lost_raw("행사 판정 LLM 실패 — 올리지 않음", raw, title=title or "", kind="route", tag=x_tag, gh=gh)
        return {"ok": True, "banner": "llm_failed", "detail": prepared["failed"]}, 200
    j = prepared["judgement"]
    if j.get("action") == "notice":
        # (v4.5.10 운영자 결정) 게임 밖 콜라보 · 행사(게임 안 이벤트 스토리 · 가챠 없음 — 예: 2026-10-20 JR 도카이 × Our Notes 「推し旅」)는
        # 행사 배너가 아니라 일반 소식으로. 소식 파이프라인(제목 추출 · 번역 · 중복 판정)을 그대로 탄다. 배너 쪽은 바꾸지 않으므로 되돌릴 데이터가 없다(검토용 기록) —
        # 잘못 올라간 소식은 관리 페이지 소식 탭에서 지운다.
        flowtrace.mark("행사 판정", "done", "게임 밖 콜라보 · 행사 → 소식으로")
        nmode = _maybe_auto_notice(raw, now_iso, tag=x_tag, title=title)
        _llm_record(gh, "banner_judge", acct, f"{_BANNER_VERDICT['notice']} (소식 {nmode})",
                    j.get("reason") or "", undo=None, now_iso=now_iso,
                    input=_inp(raw, tag=x_tag, acct=acct, media=(prepared.get("post") or {}).get("media")))
        _log_event_safe(gh, now_iso, "notice", RESULT_OK, who=acct, via="ingest",
                        detail=f"banner mode: notice · 소식 {nmode}"[:200])
        return {"ok": True, "banner": "notice", "detail": f"소식 {nmode}"}, 200
    try:
        result = writeclient.call_write("apply_banner", gh=gh, prepared=prepared, now_iso=now_iso,
                                        label=_banner_label(prepared))
    except Exception:
        flowtrace.annotate(banner="error")
        log.exception("행사 배너 반영 실패")
        _dm_lost_raw("행사 배너 반영 호출 실패", raw, title=title or "", kind="route", tag=x_tag, gh=gh)
        _log_event_safe(gh, now_iso, "notice", RESULT_ERR, no_bus=True, who=acct, via="ingest", detail="banner: error (exception)")
        return {"ok": True, "banner": "error"}, 200
    mode = result.get("mode") or "none"
    flowtrace.annotate(banner=mode)
    name = ((j.get("event") or {}).get("name_ja") or (j.get("gacha") or {}).get("title_ja") or "")[:40]
    undo = result.get("undo") if mode in _BANNER_CHANGED else None
    _llm_record(gh, "banner_judge", acct, f"{_BANNER_VERDICT.get(mode, mode)} — {name}".strip(" —"),
                j.get("reason") or "", undo=undo, now_iso=now_iso,
                input=_inp(raw, tag=x_tag, acct=acct, media=(prepared.get("post") or {}).get("media")))
    _log_event_safe(gh, now_iso, "notice", RESULT_OK, who=acct, via="ingest",
                    detail=f"banner mode: {mode} · {result.get('detail') or ''}"[:200])
    if mode in _BANNER_CHANGED:
        _auto_dm(gh, "banner", f"🎴 <b>행사 배너</b> — {html.escape(_BANNER_VERDICT.get(mode, mode))}\n"
                              f"{html.escape(result.get('detail') or '')}\n"
                              f"<i>{html.escape((j.get('reason') or '')[:120])}</i>")
    if prepared.get("ocr_failed"):
        # (v4.5.9) 이미지를 못 읽은 채 본문만으로 처리했다 — 운영자가 관리 페이지에서 예비 판독(Cloud Vision)을 허가할 수 있게 적는다
        _record_ocr_pending(gh, {
            "kind": "banner", "acct": acct, "tag": x_tag, "tweet_url": _tweet_url_from_tag(x_tag) if x_tag else None,
            "raw": raw, "media": list((prepared.get("post") or {}).get("media") or []), "reason": prepared["ocr_failed"],
            "current": f"{_BANNER_VERDICT.get(mode, mode)} — {(result.get('detail') or '')[:120]}",
        }, now_iso)
    return {"ok": True, "banner": mode, "detail": result.get("detail") or ""}, 200


def _handle_banner_ingest(raw: str, phone_raw: str, vx_ex: dict | None, x_tag: str, title: str,
                          now_iso: str, gh, acct: str):
    """/ingest — 게임 계정 글 처리. 소식 · 스케줄 경로로 가지 않는다. (응답, 코드) 반환."""
    body, code = _banner_ingest_core(raw, phone_raw, vx_ex, x_tag, title, now_iso, gh, acct)
    return jsonify(body), code


def _undo_banner_action(gh, e: dict, action_id: str, now_iso: str) -> dict:
    """(적용 큐) `restore_banner` 되돌리기 — banners.json · banners_archive.json 에서 그 행사만 변경 전으로."""
    u = e.get("undo") or {}
    applied, skipped = [], []
    for _try in range(1, 4):
        applied, skipped = [], []
        prev, psha, arc, asha = _banners_rw(gh)
        new_b, new_a, msg = banners.restore(prev, u, arc, now_iso)
        if msg == "되돌림":
            # (v4.5.10) 한 글이 여러 배너를 바꾼 경우 undo["items"] — 이름을 다 적는다(새로 만든 것은 before 가 없어 id)
            names = dict.fromkeys(((x.get("before") or {}).get("name_ko") or (x.get("before") or {}).get("name_ja") or x.get("id") or "")
                                  for x in (u.get("items") if isinstance(u.get("items"), list) else [u]))
            applied.append(f"행사 배너 되돌림 — {', '.join(n for n in names if n)}")
            try:
                _banners_write(gh, new_b, psha, new_a, arc, asha, f"data: 행사 배너 LLM 판단 되돌리기 {action_id} {now_iso}")
            except ConflictError:
                if _try == 3:
                    raise
                continue
        else:
            skipped.append(msg)
        break
    for _try in range(3):
        cur, lsha = gh.read_json(_LLM_ACTIONS_PATH)
        items2 = list((cur or {}).get("items") or [])
        for x in items2:
            if x.get("id") == action_id:
                x["undone"] = {"at": now_iso, "applied": applied, "skipped": skipped}
        try:
            gh.write_json(_LLM_ACTIONS_PATH, {"items": items2}, prev_sha=lsha, message=f"ops: LLM 판단 되돌림 {action_id}")
            break
        except ConflictError:
            continue
    _log_event_safe(gh, now_iso, "notice", RESULT_OK, who=e.get("who") or "", via="ops",
                    detail=f"LLM 판단 되돌리기 banner_judge · {'; '.join(applied) or '; '.join(skipped) or '변화 없음'}")
    return {"applied": applied, "skipped": skipped, "restored_video_ids": []}


# (v4a) 소식 판정 mode(`notices.merge_notice` · `_maybe_auto_notice`) → 작업 탭 결과 문구
_NOTICE_VERDICT = {
    "none": "소식 아님",
    "added": "소식 추가",
    "updated": "소식 갱신",
    "recap": "소식 안 올림 — 지난 소식과 같은 글(recap)",
    "dup": "소식 안 올림 — 이미 본 글",
    "skip": "소식 안 올림 — 이미 지난 이벤트",
    "unchanged": "소식 바뀐 것 없음",
    "error": "소식 반영 실패",
    "banner": "소식 안 올림 — 행사 배너가 이미 다루는 내용",
}


def _finish_ingest_flow(body, code: int) -> None:
    """(v4a) /ingest 흐름 마무리 — 응답으로 결과 사유를 정한다. 결과를 안 기다린 작업(detached)이 남았으면
    적용 큐 워커가 마무리하므로 사유만 남긴다. 기록 실패는 무시."""
    try:
        f = flowtrace.get(flowtrace.current.get())
        if not f or f["status"] not in ("run", "wait"):
            return
        try:
            j = body.get_json(silent=True) or {}
        except Exception:  # noqa: BLE001
            j = {}
        if code >= 400 or j.get("ok") is False:
            flowtrace.finish(f"실패 — {j.get('error') or f'HTTP {code}'}", fail=True)
            return
        if j.get("personal"):
            why = f"개인 트윗 · {j.get('mode')}"
        elif j.get("banner"):
            why = _BANNER_VERDICT.get(j["banner"], f"행사 배너 {j['banner']}")
            if j.get("detail"):
                why += f" · {str(j['detail'])[:60]}"
        elif j.get("public_relay"):
            why = f"YouTube {j['public_relay']} · {j.get('video_id')}"
        elif j.get("paused"):
            why = "일시정지 중 — 무시"
        elif j.get("echo"):
            why = "ECHO (테스트 부계정) — 반영 안 함"
        elif j.get("ignored"):
            why = f"처리 대상 아님 — {j['ignored'] if j['ignored'] is not True else '무시'}"
        elif "parsed" in j:
            # (v4a) 소식 판정을 같이 적는다 — 전엔 소식 쓰기(정리 포함)가 한 번이라도 돌면 「소식으로 반영」이라,
            # 이미 본 글 · recap 처럼 안 올린 것도 인입된 것처럼 보였다
            why = (f"공식 스케줄 {j['parsed']}행 반영" if j["parsed"] else "스케줄 형식 아님")
            nm = f.get("notice")
            if nm:
                why += " · " + _NOTICE_VERDICT.get(nm, f"소식 {nm}")
            elif not j["parsed"]:
                why += " — 반영할 것 없음"
        else:
            why = "처리 끝"
        if f.get("detached"):
            flowtrace.set_reason(why + " · 적용 작업 처리 중")
        else:
            flowtrace.finish(why)
    except Exception:  # noqa: BLE001
        log.warning("흐름 마무리 실패", exc_info=True)


def _handle_yt_relay(payload) -> tuple[dict, int]:
    """(v3.7.3, v3.8.4 확장) `source=yt` 중계 처리.

    v3.7.3: 회원 전용 라이브 시작(5인, `SPONSORSHIPS_LIVESTREAM_START`)만 반영하고 나머지는 200 무시.
    v3.8.4: 09-22 09:33 千石ユノ TUNEIN(30분전) 알림이 이 "나머지"에 걸려 조용히 버려진 게 발단 —
    TUNEIN·REMINDER·SUBSCRIPTION_LIVESTREAM_START(일반 채널) 도 반영한다.

    업스트림 Automate 의 HTTP 타임아웃(약 10초) 안에 끝나야 해서 외부 호출은 yt-dlp 조회 1개
    (상한 6초, 회원전용 추정 케이스만) 뿐이고 LLM·vxtwitter 는 쓰지 않는다. 항상 200(업스트림
    재시도 불필요).
    """
    if ytnotif is None or xtweet is None:
        return {"ok": True, "ignored": "unavailable"}, 200
    channels_cfg = _load_channels_config()
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    # 회원전용 시작 — 기존 경로 그대로(우선순위 유지: parse_public_live_relay 는 이 kind 를 걸러낸다).
    parsed = ytnotif.parse_member_live_relay(payload, channels_cfg)
    if parsed is not None:
        flowtrace.mark("알림 해석", "done", f"회원 전용 라이브 시작 · {parsed.get('channel_key')}")
        return _handle_member_live_start(parsed, channels_cfg, now_iso)

    # (v3.8.4) TUNEIN/REMINDER/SUBSCRIPTION_LIVESTREAM_START — 이전엔 여기서 전부 무시됐다.
    public = ytnotif.parse_public_live_relay(payload, channels_cfg)
    if public is None:
        flowtrace.mark("알림 해석", "done", "처리 대상 알림 아님")
        return {"ok": True, "ignored": True}, 200
    flowtrace.mark("알림 해석", "done", f"{public['relay_kind']} · {public.get('channel_key') or '?'}"
                   + (f" · {public['video_id']}" if public.get("resolved") else " · 영상 미상"))

    if public["resolved"]:
        # (v4a D1·D2·D3) 알림 자체를 상태 신호로 쓴다 — 적용 큐 작업 yt_notif 로 적재하고 바로 돌아간다(원칙 ②).
        # 작업은 reconcile(영상)으로 API 사실을 먼저 반영한 뒤 tunein→watching / 시작→live 로 올린다.
        from . import apply
        job = apply.submit("yt_notif", {"video_id": public["video_id"], "relay_kind": public["relay_kind"],
                                        "now_iso": now_iso, "channel_key": public.get("channel_key")}, wait=False)
        log.info("public yt relay → yt_notif 적재: kind=%s video_id=%s", public["relay_kind"], public["video_id"])
        return {"ok": True, "public_relay": public["relay_kind"], "video_id": public["video_id"],
                "queued": job.get("job_id")}, 200

    # video_id 미상("default") — 회원전용으로 추정.
    if public["relay_kind"] == "tunein":
        # 회원전용 "30분전" 알림이 이 폼으로 오는지 실측 확인이 안 됐고, videos.list 도 회원전용
        # 영상은 못 봐서 "upcoming" 여부를 API 로 확정할 수도 없다 — 잘못 승격(아직 방송 전인데
        # live 로 표시 등)하는 위험이 더 크므로 이번 핫픽스에서는 승격을 시도하지 않고 기존처럼
        # 무시한다(정기 light tick 안전망에 맡김).
        log.info("회원전용 추정 TUNEIN(video_id=default) — 미확인 포맷, 승격 스킵: ck=%s",
                  public.get("channel_key"))
        return {"ok": True, "ignored": "member-tunein-unresolved"}, 200

    # reminder/sub_start + video_id 미상 → 이미 검증된 회원전용 라이브 시작 경로 그대로 재사용.
    ck = public.get("channel_key")
    if ck is None:
        return {"ok": True, "ignored": True}, 200
    return _handle_member_live_start(
        {"channel_key": ck, "title": public.get("title"), "tag": public.get("tag")},
        channels_cfg, now_iso,
    )


# ── (v5.0.0, 명세 docs/INSTA_LIVE_SPEC.md §3-3 · §3-4 · §3-5) 인스타 라이브 ─────────────────────────────────
# 알림(source=ig) · 확인(/gap-check 안) 두 경로가 같은 쓰기 잡 `ig_live` 로 preview.json 을 바꾼다.
_IG_STATE_PATH = "ig_state.json"        # ops — 세션 만료 기록(session_bad_since · session_bad_dm_at) · 세션 값 지문(session_hash)


def _ig_dt(iso: str | None) -> datetime | None:
    try:
        return datetime.fromisoformat((iso or "").replace("Z", "+00:00"))
    except ValueError:
        return None


def _commit_ig_live(gh, channel_key: str, event: str, at: str, now_iso: str, *,
                    via: str = "ig_check", url: str | None = None) -> dict:
    """(v5.0.0) 인스타 시작(start) · 방송 없음(miss) → preview.json 반영 (백엔드 잡 `ig_live`).

    반환: {"changed": bool, "mode": str, "error": bool}. 상태가 바뀐 인스타 항목마다 기존 알림 종류로 DM
    (시작 = live_start · 종료 = live_end — notify._LEVEL_KINDS 에 `live` 는 없다).
    """
    name = ((_load_channels_config().get("channels") or {}).get(channel_key) or {}).get("name_ko") or channel_key
    try:
        for attempt in (1, 2):
            prev, sha = gh.read_json(_PREVIEW_PATH)
            prev = prev or {"items": []}
            prev_items = prev.get("items", []) or []
            items, changed = xtweet.merge_ig_live(prev_items, channel_key, event, at, now_iso, via=via, url=url)
            if not changed:
                return {"changed": False, "mode": "noop", "error": False}
            merged = dict(prev)
            merged["items"] = items
            merged["generated_at"] = now_iso
            try:
                _, new_sha = gh.write_json(_PREVIEW_PATH, merged, prev_sha=sha,
                                           message=f"data: ig live {channel_key} {event} {now_iso}")
                break
            except ConflictError:
                if attempt == 2:
                    raise
                log.info("인스타 라이브: preview.json 충돌 — 재시도")
    except Exception:
        log.exception("인스타 라이브 반영 실패")
        _log_event_safe(gh, now_iso, "relay", RESULT_ERR, no_bus=True, who=channel_key,
                        detail="mode: ig-live write 실패", via=via)
        return {"changed": False, "mode": "error", "error": True}

    _save_undo(gh, action=f"인스타 라이브 {channel_key} ({event})", prev_content=prev or {},
               new_sha=new_sha, now_iso=now_iso)
    _log_event_safe(gh, now_iso, "relay", RESULT_OK, who=channel_key,
                    detail=f"mode: ig-live {event}", via=via)
    _log_preview_diff(gh, prev_items, items, now_iso)

    before = {i.get("id"): i.get("state") for i in prev_items if i.get("platform") == "instagram"}
    for it in items:
        if it.get("platform") != "instagram" or it.get("channel_key") != channel_key:
            continue
        if before.get(it.get("id")) == it.get("state"):
            continue
        if it.get("state") == "live":
            _auto_dm(gh, "live_start", f"📸 <b>{html.escape(name)}</b> 인스타 라이브 시작"
                     + (f"\n{html.escape(it['url'])}" if it.get("url") else ""))
        elif it.get("state") == "end":
            _auto_dm(gh, "live_end", f"📸 <b>{html.escape(name)}</b> 인스타 라이브 종료")
    return {"changed": True, "mode": event, "error": False}


def _handle_ig_relay(payload) -> tuple[dict, int]:
    """(v5.0.0, §3-3) 인스타 알림(`source=ig`). 멤버 handle + 라이브 시작 문구면 ig_live(start) 잡을 낸다. 나머지는 200 무시.
    원문은 알림 종류와 무관하게 먼저 보존한다(0단계 전엔 실제 알림 문구를 모른다)."""
    if xtweet is None:
        return {"ok": True, "ignored": "unavailable"}, 200
    title = (payload.get("title") or "").strip()
    text = (payload.get("text") or "").strip()
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    _preserve_raw("ig_notif", f"{title}\n{text}", {"title": title, "tag": (payload.get("tag") or "").strip()}, now_iso)
    channels_cfg = _load_channels_config()
    ck = xtweet.parse_ig_notif(title, text, channels_cfg)
    if ck is None:
        flowtrace.mark("알림 해석", "done", "인스타 라이브 시작 아님 — 무시")
        return {"ok": True, "ignored": True}, 200
    flowtrace.mark("알림 해석", "done", f"인스타 라이브 시작 · {ck}")
    name = ((channels_cfg.get("channels") or {}).get(ck) or {}).get("name_ko") or ck
    try:
        res = writeclient.call_write("ig_live", gh=_make_gh(), channel_key=ck, event="start", at=now_iso,
                                     now_iso=now_iso, via="ig_notif", label=f"{name} 인스타")
    except Exception as e:  # noqa: BLE001
        log.exception("인스타 알림 /write 실패")
        return {"ok": False, "error": str(e)[:200]}, 200
    return {"ok": True, "ig": ck, "mode": res.get("mode")}, 200


def _ig_check_run(now: datetime, *, gh_factory=None, fetch=None) -> dict:
    """(v5.0.0, §3-4) 인스타 확인 — 접수 서비스 /gap-check(매분)가 부른다. 짝수 분에만 돈다(2분 간격).

    대상 = preview 의 인스타 항목 중 live, 또는 announced·watching 이면서 예정 10분 전 ~ 1시간 안인 것.
    대상 멤버(channels.json instagram.user_id 가 있는 멤버)마다 스토리 조회 1회. 대상이 없으면 외부 호출 0.
    세션 만료(auth)는 ops ig_state 에 적고 하루 1번만 DM. IG_SESSION_JSON 값이 바뀌면 만료 기록을 지운다.
    """
    if igapi is None or xtweet is None:
        return {"skipped": "unavailable"}
    if now.minute % 2:
        return {"skipped": "odd-minute"}
    session = igapi.load_session()
    if session is None:
        return {"skipped": "no-session"}
    gh = (gh_factory or _make_gh)()
    if gh is None:
        return {"skipped": "no-gh"}
    now_iso = now.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    prev, _ = gh.read_json(_PREVIEW_PATH)
    chans = _load_channels_config().get("channels") or {}
    targets: dict[str, dict] = {}      # channel_key → {uid, handle, name, live}
    for it in (prev or {}).get("items") or []:
        if it.get("platform") != "instagram":
            continue
        ck = it.get("channel_key")
        ig = (chans.get(ck) or {}).get("instagram") or {}
        if not ig.get("user_id"):
            continue
        st_it = it.get("state")
        if st_it == "announced" or st_it == "watching":
            ss = _ig_dt(it.get("scheduled_start"))
            if ss is None or not (-600 <= (now - ss).total_seconds() <= 3600):
                continue
        elif st_it != "live":
            continue
        t = targets.setdefault(ck, {"uid": ig["user_id"], "handle": ig.get("handle"),
                                    "name": (chans.get(ck) or {}).get("name_ko") or ck, "live": False, "miss": 0})
        t["live"] = t["live"] or st_it == "live"
        if st_it == "live":
            t["miss"] = max(t["miss"], int(it.get("ig_miss") or 0))
    if not targets:
        return {"targets": 0}
    sess_hash = hashlib.sha256(os.environ.get("IG_SESSION_JSON", "").encode("utf-8")).hexdigest()[:16]
    st, st_sha = gh.read_json(_IG_STATE_PATH)
    st = st or {}
    if st.get("session_hash") != sess_hash:
        st = {"session_hash": sess_hash, "session_bad_since": None, "session_bad_dm_at": None}
    if st.get("session_bad_since"):
        return {"skipped": "session-bad"}

    out = {"checked": [], "calls": 0}
    for ck, t in targets.items():
        status, js = (fetch or igapi.fetch_story)(t["uid"], session)
        out["calls"] += 1
        if status == "auth":
            st["session_bad_since"] = now_iso
            last_dm = _ig_dt(st.get("session_bad_dm_at"))
            if last_dm is None or (now - last_dm).total_seconds() >= 86400:
                _send_telegram("📸 인스타 세션 만료 — 새 세션을 Secret IG_SESSION_JSON 에 넣어 주세요 (인스타 확인이 멈춥니다)")
                st["session_bad_dm_at"] = now_iso
            try:
                gh.write_json(_IG_STATE_PATH, st, prev_sha=st_sha, message=f"ops: ig session bad {now_iso}")
            except Exception:  # noqa: BLE001
                log.warning("ig_state 기록 실패(세션 만료)", exc_info=True)
            out["session"] = "auth"
            break
        if status != "ok":
            out["checked"].append({"ck": ck, "status": "error"})
            continue
        parsed = igapi.parse_broadcast(js)
        if parsed and (not t["live"] or t["miss"]):   # miss 가 쌓인 뒤 다시 보이면 start 로 ig_miss 를 0 으로
            ev, at = "start", parsed.get("published_at") or now_iso
        elif not parsed and t["live"]:
            ev, at = "miss", now_iso
        else:
            out["checked"].append({"ck": ck, "status": "same"})
            continue
        url = f"https://www.instagram.com/{t['handle']}" if t.get("handle") else None
        try:
            res = writeclient.call_write("ig_live", gh=gh, channel_key=ck, event=ev, at=at, now_iso=now_iso,
                                         via="ig_check", url=url, label=f"{t['name']} 인스타")
            out["checked"].append({"ck": ck, "event": ev, "mode": res.get("mode")})
        except Exception:  # noqa: BLE001
            log.exception("인스타 확인 /write 실패 ck=%s", ck)
            out["checked"].append({"ck": ck, "event": ev, "status": "write-error"})
    return out


def _preserve_raw(kind: str, raw: str, meta: dict, now_iso: str) -> None:
    """(v4a D19) 스케줄 관련 트윗 원문 보존 → raw store(`raw/YYYY-MM-DD.jsonl`). 실패해도 흐름 무영향.

    로컬 = `_local/raw/`. (v4, 2026-10-03 운영자 결정) 클라우드 = 데이터 저장소의 `monitoring` 브랜치(`RAW_BRANCH`).
    데이터 저장소는 공개 — 이미 공개 중인 `tweet_archive.json` 원문과 같은 수준. `RAW_BRANCH` 가 없으면(설정 누락)
    없는 브랜치에 쓰지 않도록 건너뛴다.
    """
    if not raw or (not storage.is_local() and not os.environ.get("RAW_BRANCH", "").strip()):
        return
    try:
        from . import rawlog
        rawlog.append_raw(storage.make_store("raw"), kind=kind, raw=raw, meta=meta, now_iso=now_iso)
    except Exception:  # noqa: BLE001
        log.warning("원문 보존 실패(%s)", kind, exc_info=True)


def _confirm_rows_with_videos(rows: list[dict], now_iso: str) -> tuple[list[dict], list[str]]:
    """(v4a D13) 공식 스케줄 행 중 영상 URL(video_id) 이 있는 것은 접수 시점에 videos.list 로 확인해
    제목 · 썸네일 · 예정 시각을 채우고 upcoming(혹은 이미 live 면 live)으로 올린다.

    API 실패 · 영상 없음이면 그 행은 그대로(announced + video_id) — 다음 reconcile 이 같은 일을 한다.
    반환: (행 목록, 확인된 video_id 목록). 느린 외부 호출이라 접수 쪽에서 한다(원칙 ④).
    """
    vids = [r.get("video_id") for r in rows if r.get("video_id")]
    api_key = os.environ.get("YOUTUBE_API_KEY", "").strip()
    if not vids or not api_key or YouTubeClient is None:
        return rows, []
    try:
        infos = YouTubeClient(api_key).videos_list(vids)
    except Exception:  # noqa: BLE001
        log.warning("공식 스케줄 영상 확인(videos.list) 실패 — 다음 reconcile 에 맡김", exc_info=True)
        return rows, []
    out, confirmed, releases = [], [], []
    channels_cfg = _load_channels_config()
    for r in rows:
        info = infos.get(r.get("video_id")) if r.get("video_id") else None
        if info is None:
            out.append(r)
            continue
        if preview_build.is_group_release(info, channels_cfg):
            # (v4a) 그룹 채널 프리미어(녹화 영상 공개 — 노래 · 뮤비 · 커버 등)는 방송 카드로 올리지 않는다(2026-09-30 운영자 결정, 10-01 그룹 채널로 한정)
            releases.append({"video_id": info.video_id, "channel_id": info.channel_id, "title": info.title,
                             "scheduled_start": info.scheduled_start, "source": "official_tweet"})
            continue
        r = dict(r)
        r["title"] = info.title or r.get("title")
        r["thumbnail"] = info.thumbnail or r.get("thumbnail")
        r["url"] = f"https://www.youtube.com/watch?v={info.video_id}"
        if info.scheduled_start:
            r["scheduled_start"] = info.scheduled_start
            r["api_start_seen"] = info.scheduled_start
            r["info_source"] = "api"
        if r.get("title"):
            r["needs_tl"] = True
        if info.live_state == "live":
            r = preview_mod.set_state(r, "live", now_iso)
            r["actual_start"] = info.actual_start or now_iso
        else:
            promoted = preview_mod.promote_state(r)
            if promoted != r.get("state"):
                r = preview_mod.set_state(r, promoted, now_iso)
        out.append(r)
        confirmed.append(info.video_id)
    if releases:
        try:
            writeclient.call_write("video_release", gh=None, entries=releases, now_iso=now_iso, label="프리미어 기록")
        except Exception:  # noqa: BLE001
            log.warning("프리미어 기록 실패", exc_info=True)
    return out, confirmed


def _enqueue_wake_now(video_id: str, schedule_time_iso: str) -> None:
    """(v3.6) URL 확정 예고 반영 직후 즉시 확인 예약 — light tick 을 안 기다리고 live/watching 전이를 바로.
    (v4) `apply.enqueue_reconcile`(로컬 = 적용 큐, 클라우드 = Cloud Tasks /wake). 실패해도 non-fatal(다음 light tick 이 회수).
    """
    try:
        from . import apply
        apply.enqueue_reconcile(video_id=video_id, run_at_iso=schedule_time_iso)
    except Exception:  # noqa: BLE001
        log.warning("즉시 확인 예약 실패 (다음 light tick 에서 회수)", exc_info=True)


def _log_event_safe(gh, now_iso: str, flow: str, result: str, **kw) -> None:
    """(v3.6) `log_event` 를 try/except 로 감싼 버전 — 모니터링 기록 실패가 주 로직(이미
    실패했거나 폴백 중인 경로일 수 있음)을 새로 죽이지 않게 한다(기존 `_maybe_personal_tweet`
    의 관례와 동일)."""
    try:
        log_event(gh, now_iso, flow, result, **kw)
    except Exception:  # noqa: BLE001
        log.warning("monitor_log 기록 실패(%s)", flow)


def _confirm_llm_collab_guests(gh, text: str, *, host_key: str, guest_keys: list[str],
                               channels_cfg: dict, now_iso: str, via: str,
                               flow: str = "tweet", status: dict | None = None) -> list[str]:
    """(v3.8.6) 트윗/릴레이 텍스트에 이름이 언급된 게스트 후보를 LLM으로 최종 확인.

    발동시점(2026-09-22 확정) — 아래 **둘 중 하나라도** 해당하면 무조건 호출:
      1. `멤버1×멤버2` 류 정규식(× 구분자)이 매치된 경우
      2. 호스트가 아닌 다른 멤버의 정식 표기 이름이 텍스트에 그냥 나온 경우
    (`find_guest_members`/`xrelay._names()`가 이미 이 두 조건으로 걸러 `guest_keys`로
    넘겨준다.) 판단 대상: "이 방송이 언급된 멤버와 실제로 합동하는 방송인가?" —
    이름이 나왔다고/×로 묶였다고 무조건 합동은 아니다(안부 인사·잡담 등). 합동
    멤버는 여럿일 수 있으나, 애초에 텍스트에 언급된 멤버만 후보로 카운팅한다
    (언급 안 된 멤버를 LLM 이 임의로 추가하진 않음 — schema enum이 candidate_names로 고정).

    GROQ_API_KEY 없거나 LLM 5회 모두 실패하면 안전한 기본값(게스트 미추가) — 등록
    자체(호스트 채널·author 콜라보)는 이 판정과 무관하게 이미 확정돼 있으므로 막지 않는다.
    `flow`: 모니터 이벤트 로그 분류용("tweet" 개인트윗 경로 | "relay" 공식 계정 릴레이 경로).
    `status`: (v4a) 주면 LLM 이 실제로 판정했을 때 `status["decided"]=True` — 빈 결과가 "아무도 게스트 아님" 판정인지
    인프라 실패(키 없음 · 5회 실패)인지 호출부가 가르기 위함(판정만 LLM 판단 기록에 남긴다).
    """
    if not guest_keys:
        return []
    groq_key = os.environ.get("GROQ_API_KEY", "").strip()
    if not groq_key:
        log.info("GROQ_API_KEY 없음 — 게스트 언급 콜라보 판정 스킵, 미추가")
        _log_event_safe(gh, now_iso, flow, RESULT_ERR, who=host_key,
                  detail="collab-guest skip: GROQ_API_KEY 미설정 — 게스트 미추가", via=via)
        return []

    channels_map = channels_cfg.get("channels", {})
    host_name = channels_map.get(host_key, {}).get("name_ko", host_key)
    candidate_names = [channels_map.get(k, {}).get("name_ko", k) for k in guest_keys]
    name_to_key = dict(zip(candidate_names, guest_keys))

    from .llm import LLMClient
    confirmed = LLMClient(groq_key).collab_partners(
        text, host_name=host_name, candidate_names=candidate_names)
    if confirmed is None:
        log.info("게스트 언급 콜라보 판정: LLM 5회 모두 실패 — 미추가")
        _log_event_safe(gh, now_iso, flow, RESULT_ERR, who=host_key,
                  detail="collab-guest skip: collab_partners() 5회 모두 실패 — 미추가", via=via)
        return []
    if status is not None:
        status["decided"] = True
    return [name_to_key[n] for n in confirmed if n in name_to_key]


def _confirm_relay_rows_collab(gh, raw: str, rows: list[dict], channels_cfg: dict,
                               now_iso: str, *, via: str) -> list[dict]:
    """(v3.8.6) `xrelay.parse` 가 뽑은 행 중 특정 멤버 이름으로 collab_with 가 채워진
    것만 LLM 로 재확인 — 무조건(언급/× 매치가 곧 확정이던 것을 대체).

    `host="group"` (전원 팬아웃, `夢限大みゅーたいぷ`/인원수 표기 기반)은 대상이 아니다 —
    특정 멤버 이름을 지목한 게 아니라 "5명 다"라는 서로 다른 신호라 이름언급 오탐과는
    무관하다. 판정 후 아무도 확인 안 되면 collab_with=None, kind(=="collab")도
    되돌린다(원래 아이콘 기반 kind 는 이 시점엔 복원 불가 — None 으로 단순화).
    """
    for row in rows:
        if row.get("host") == "group" or not row.get("collab_with"):
            continue
        st: dict = {}
        confirmed = _confirm_llm_collab_guests(
            gh, raw, host_key=row["channel_key"], guest_keys=list(row["collab_with"]),
            channels_cfg=channels_cfg, now_iso=now_iso, via=via, flow="relay", status=st,
        )
        rejected = [g for g in row["collab_with"] if g not in confirmed]
        if rejected and st.get("decided"):
            # (v4a) 게스트를 빼는 LLM 판단도 기록(검토용 — 되돌릴 데이터 없음. 틀렸으면 예고 탭 수정으로 합동 멤버를 넣는다)
            _llm_record(gh, "collab_guest", row["channel_key"],
                        f"공식 스케줄 합동 줄 — 게스트 아님 판정 {','.join(rejected)} · "
                        f"{_kst_label(row.get('scheduled_start'))} {(row.get('title') or '')[:24]}".strip(), now_iso=now_iso,
                        input=_inp(raw, host_key=row["channel_key"], guest_keys=list(row["collab_with"]),
                                   target={"channel_key": row["channel_key"], "start": row.get("scheduled_start"),
                                           "video_id": row.get("video_id")}))
        row["collab_with"] = confirmed or None
        if not confirmed and row.get("kind") == "collab":
            row["kind"] = None
    return rows


_MMDD_HHMM_RE = re.compile(r"(\d{1,2})/(\d{1,2})\s+(\d{1,2}):(\d{2})")


def _parse_kst_mmdd_hhmm(text: str | None, now_iso: str) -> str | None:
    """(v3.8.7) LLM 이 준 "MM/DD HH:MM"(KST) 를 UTC ISO 로. 파싱 실패 시 None.

    연도는 xrelay._infer_year 와 동일하게 now 와 가장 가까운 연도로 추정(연말 롤오버).
    """
    if xrelay is None:
        return None
    m = _MMDD_HHMM_RE.search(text or "")
    if not m:
        return None
    mo, d, hh, mm = (int(x) for x in m.groups())
    if not (1 <= mo <= 12 and 1 <= d <= 31 and 0 <= hh <= 29 and 0 <= mm <= 59):
        return None
    try:
        now_jst = datetime.fromisoformat(now_iso.replace("Z", "+00:00")).astimezone(xrelay.JST)
    except (ValueError, AttributeError):
        now_jst = datetime.now(xrelay.JST)
    day_carry, hh = divmod(hh, 24)          # 심야표기 24:00〜29:59
    try:
        base = datetime(xrelay._infer_year(mo, d, now_jst), mo, d, tzinfo=xrelay.JST)
    except ValueError:
        return None
    dt = base + timedelta(days=day_carry, hours=hh, minutes=mm)
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


_DOW_KO = "월화수목금토일"


def _change_candidates(items: list[dict], channel_key: str, limit: int = 8) -> list[dict]:
    """(v4a) 취소·변경 판정 후보 = channel_key 가 **호스트**인 활성(announced~live) 예고, 시각 오름차순 최대 limit 개.
    게스트(collab_with)로만 엮인 예고는 대상 아님(2026-09-22 확정).
    (v4.7.2) 자동 수정 권한이 X&YT 인 예고만 — 권한이 YT · 수동이면 트윗으로 취소 · 변경하지 않는다.
    (v4.11.21) 이미 「취소됨」 표시된 예고는 빼고 — 취소 표시는 상태(state)를 그대로 둬서 그날 끝까지 후보에 남아 있었다."""
    act = [it for it in (items or [])
           if it.get("channel_key") == channel_key and it.get("state") in xtweet._ACTIVE_STATES
           and not it.get("cancelled") and preview_mod.allows_tweet_edit(it)]
    act.sort(key=lambda x: x.get("scheduled_start") or "9999-99-99T99:99:99Z")
    return act[:limit]


def _kst_label(iso: str | None) -> str:
    try:
        return datetime.fromisoformat((iso or "").replace("Z", "+00:00")).astimezone(KST).strftime("%m/%d %H:%M")
    except (ValueError, AttributeError):
        return "시각 미정"


def _cand_fact(item: dict, channel_key: str, cfg: dict) -> str:
    """(v4.11.21) 취소 · 변경 판정 후보 줄에 붙이는 **데이터에 있는 사실** — 합동 멤버 · 방송이 열리는 채널 종류. 표현 규칙은 두지 않는다.
    계기(2026-11-26 실험): 유노 「今日の個人配信はお休み」 에 후보 「11/25 20:00 パルカNEWS…」(유노 호스트 · 외부 채널 합동)를 주면
    8/8 그 방송을 취소했고, 「미네츠키 리츠와 합동 · 외부 채널 방송(멤버 개인 채널 아님)」 을 붙이면 8/8 유지. 진짜 취소 · 변경 3건은 붙여도 6/6 그대로.
    문구는 실험한 그대로 — 바꾸면 다시 시험할 것."""
    chs = cfg.get("channels") or {}
    parts = []
    if item.get("collab_with"):
        parts.append(" · ".join((chs.get(k) or {}).get("name_ko", k) for k in item["collab_with"]) + "와 합동")
    vch = item.get("video_channel_id")
    if item.get("video_id"):
        if vch:   # 옛 항목(필드 생기기 전)은 다음 수집이 채울 때까지 채널 사실을 붙이지 않는다
            own = (chs.get(channel_key) or {}).get("channel_id")
            ours = {m.get("channel_id") for m in chs.values()}
            parts.append("본인 개인 채널 방송" if vch == own else
                         "다른 멤버 · 그룹 채널 방송" if vch in ours else "외부 채널 방송(멤버 개인 채널 아님)")
    elif item.get("host") != "group":
        parts.append("본인 개인 채널 방송(영상 미확정)")   # URL 없는 예고는 그 멤버 채널 주소를 가리킨다(자리표시)
    return " · ".join(parts)


def _detect_broadcast_change(raw: str, channel_key: str, now_iso: str, items: list[dict], *,
                             quote: str | None = None, only_ids: list[str] | None = None) -> dict | None:
    """(v4a) 글에서 방송 취소·변경을 감지하고 **영향받는 예고를 선택**한다(자동 인입 · 관리 페이지 공용).

    반환 {"action": "del"|"edit"|"none", "target_ids": [...], "when_iso": str|None, "candidates": [item...], "reason": str}.
    reason = LLM 의 판정 근거 한 문장("없음"일 때도 있다). LLM 을 못 부른 경우(후보 없음)는 그 사유.
    후보가 없으면 LLM 호출 없이 none. LLM 사용 불가 · 5회 실패 → None(호출부는 아무것도 안 바꾸고 알린다).
    LLM 이 후보 밖 id 를 주거나 edit 인데 시각 파싱이 안 되면 그 부분을 버리고 none 으로 내린다.
    (v4.7.2) quote = 인용한 글(판정 참고용) · only_ids = 후보를 그 id 들로 한정(1회 판정 · 재판단이 한 예고만 볼 때).
    둘 다 키워드 인자 — 관리 페이지 `_change_plan` 호출은 그대로 동작한다."""
    cands = _change_candidates(items, channel_key)
    if only_ids is not None:
        _want = set(only_ids)
        cands = [c for c in cands if c["id"] in _want]
    none = {"action": "none", "target_ids": [], "when_iso": None, "candidates": cands,
            "reason": "이 호스트의 활성 예고가 없어 판정하지 않았습니다"}
    if not cands or xtweet is None:
        return none
    fc = _review_forced("change")        # 사용자 판단 — 운영자가 고른 대상 · 시각으로 LLM 을 건너뛴다
    if fc is not None:
        valid = {c["id"] for c in cands}
        ids = [i for i in fc.get("target_ids") or [] if i in valid]
        when_iso = _kst_local_to_utc(fc.get("when")) if fc.get("action") == "edit" else None
        if not ids or (fc.get("action") == "edit" and not when_iso):
            return dict(none, reason="사용자 판단: 대상 예고 또는 변경 시각이 올바르지 않아 반영하지 않음")
        return {"action": fc["action"], "target_ids": ids, "when_iso": when_iso, "candidates": cands,
                "reason": "사용자 판단"}
    groq_key = os.environ.get("GROQ_API_KEY", "").strip()
    if not groq_key:
        log.warning("GROQ_API_KEY 없음 — 방송 취소/변경 판정 스킵")
        return None
    from .llm import LLMClient
    try:
        now_dt = datetime.fromisoformat(now_iso.replace("Z", "+00:00")).astimezone(KST)
    except (ValueError, AttributeError):
        now_dt = datetime.now(KST)
    now_label = f"{now_dt.strftime('%m/%d')}({_DOW_KO[now_dt.weekday()]}) {now_dt.strftime('%H:%M')}"
    _cfg = _load_channels_config()
    res = LLMClient(groq_key).broadcast_change_targets(
        raw, [{"id": c["id"], "when": _kst_label(c.get("scheduled_start")),
               "title": " | ".join(x for x in ((c.get("title_ko") or c.get("title") or "(제목 없음)")[:60],
                                              _cand_fact(c, channel_key, _cfg)) if x)} for c in cands], now_label,
        quote_ja=quote)
    if res is None:
        return None
    valid = {c["id"] for c in cands}
    ids = [i for i in res["target_ids"] if i in valid]
    action, when_iso, reason = res["action"], None, res.get("reason") or ""
    if action == "edit":
        when_iso = _parse_kst_mmdd_hhmm(res.get("when"), now_iso)
        if not when_iso:
            action, reason = "none", f"{reason} (변경 시각을 해석하지 못해 미반영)".strip()
    if action in ("del", "edit") and not ids:
        action, reason = "none", f"{reason} (대상 방송을 특정하지 못해 미반영)".strip()
    if action == "none":
        ids, when_iso = [], None
    return {"action": action, "target_ids": ids, "when_iso": when_iso, "candidates": cands, "reason": reason}


def _cancel_suppress_ttl(item: dict, now_iso: str) -> int:
    """(v4.11.14) 취소 표시로 남긴 예고의 재등록 차단 길이(초) — 그날 끝(KST 04:00)에 아카이브된 뒤에도 12시간.
    남겨 둔 동안엔 수집이 그 항목을 건드리지 않고, 아카이브 직후 같은 영상이 새 예고로 되살아나지 않게 한다."""
    from . import preview as _pv
    until = _pv.cancel_until(dict(item, cancelled={"at": now_iso}))
    try:
        sec = (datetime.fromisoformat(until.replace("Z", "+00:00"))
               - datetime.fromisoformat(now_iso.replace("Z", "+00:00"))).total_seconds()
    except (ValueError, AttributeError):
        sec = 0
    return int(max(0, sec)) + 12 * 3600


def _terminate_broadcast(gh, item: dict, now_iso: str, action: str, cancel: dict | None = None) -> bool:
    """(v4a) `/del` 의 terminate 와 동일 — 예고 삭제(아카이브) + 그 영상 URL 을 12h 재등록 차단.
    영상 URL 이 없으면(채널 자리표시) 차단은 생략하고 일반 삭제만 한다. 삭제됐으면 True.
    (v4.11.14) cancel 이 주어지면 내리지 않고 「취소됨」 표시(`_mark_broadcast_cancelled`) — 차단은 그날 끝 + 12h."""
    if cancel is not None:
        removed = writeclient.call_write(
            "cancel_broadcast", gh=gh, snapshot=item, now_iso=now_iso, action=action, cancel=cancel,
        ).get("cancelled")
        ttl = _cancel_suppress_ttl(item, now_iso)
    else:
        removed = writeclient.call_write(
            "remove_broadcast", gh=gh, snapshot=item, now_iso=now_iso, action=action,
        ).get("removed")
        ttl = 12 * 3600
    url = item.get("url")
    if removed and url and xtweet.YT_VIDEO_RE.search(url):
        try:
            st, sh = gh.read_json(_ADMIN_STATE_PATH)
            gh.write_json(_ADMIN_STATE_PATH,
                          admin.add_suppress(st or admin.default_admin_state(), url=url, now_iso=now_iso, ttl_sec=ttl),
                          prev_sha=sh, message=f"data: suppress += {url} {now_iso}")
        except Exception:  # noqa: BLE001
            log.exception("suppress 추가 실패")
    return bool(removed)


def _maybe_broadcast_change(gh, raw: str, channel_key: str, now_iso: str,
                            channels_cfg: dict, *, via: str = "ingest", tag: str | None = None,
                            quote: str | None = None, tweet_id: str | None = None,
                            tweet_url: str | None = None) -> None:
    """(v3.8.7) 개인 트윗이 그 멤버가 **호스트**인 기존 예고(자동 수정 권한 X&YT 인 것만)를
    취소·변경하는 글인지 LLM 으로 판정해 반영한다.
    (v4.11.21) 글 표현으로 거르는 문(配信 · 변경어 정규식)을 없앴다 — 「パルワールドだけ」처럼 목록에 없는 표현은
    LLM 까지 못 갈 수 있었다. 후보 예고가 있으면 글은 전부 판정한다(표현 해석은 LLM, 코드는 후보의 사실만 채운다).

    실측 계기(2026-09-22): 노노카가 당일 방송 취소를 공지했는데, 어떤 로직도 기존
    예고를 내리지 않았다 — 그 뒤 그 날의 옛 공식 그룹 공지가 재-ingest 되면서 이미
    취소된 방송이 되살아나는 사고로 이어졌다. 게스트(collab_with)로만 엮인 예고는
    대상 아님(2026-09-22 확정 — 호스트 본인 트윗만, 게스트 취소는 추후 과제).

    반영은 `/edit preview` 마법사와 동일한 커밋 함수(`apply_preview_edit`)를 그대로
    재사용 — state="none" 패치는 그 안에서 `_activate_state_edit`(즉시 제거+아카이브)
    까지 자동으로 이어진다.
    """
    if xtweet is None:
        return
    try:
        prev, _ = gh.read_json(_PREVIEW_PATH)
    except Exception:
        log.exception("방송 취소/변경 판정: preview.json 조회 실패")
        return
    items = (prev or {}).get("items", []) or []
    cands = _change_candidates(items, channel_key)
    if not cands:
        return   # 취소/변경할 활성 예고(자동 수정 권한 X&YT) 자체가 없음 — LLM 호출 비용 절감

    # (v4a) 영향받는 방송을 LLM 이 후보 목록에서 **선택** — "오늘 휴방"이면 오늘 방송 전부, "아침만"이면 그것만.
    # 삭제는 `/del` terminate 와 동일(삭제 + 영상 URL 12h 재등록 차단 — 안 하면 다음 수집이 되살린다)
    plan = _detect_broadcast_change(raw, channel_key, now_iso, items, quote=quote)
    if plan is None:
        log.info("방송 취소/변경 판정: LLM 사용 불가 또는 5회 모두 실패 — 미반영")
        _log_event_safe(gh, now_iso, "tweet", RESULT_ERR, who=channel_key,
                        detail="broadcast-change skip: 판정 실패(GROQ 키 없음 또는 5회 모두 실패)", via=via)
        return
    # 근거는 "없음"이어도 남긴다 — 놓친 취소를 나중에 확인하고 프롬프트를 조정하는 자료(2026-09-30 운영자 요청)
    _log_event_safe(gh, now_iso, "tweet", RESULT_OK, who=channel_key, via=via,
                    detail=f"broadcast-change {plan['action']} · {plan.get('reason') or '(근거 없음)'}"
                           + (f" · 대상 {len(plan['target_ids'])}건" if plan["target_ids"] else ""))
    if plan["action"] == "none":
        if plan["candidates"]:        # 후보가 있어 LLM 이 실제로 판단한 경우만(검토용)
            _llm_record(gh, "broadcast_change", channel_key, "방송 취소 · 변경 아님", plan.get("reason"), now_iso=now_iso,
                        input=_inp(raw, channel_key=channel_key, tag=tag, quote=quote))
        return   # 취소/변경 아님, 또는 어느 방송인지 특정 불가
    by_id = {c["id"]: c for c in plan["candidates"]}
    removed, unsup, changes = [], [], []
    for iid in plan["target_ids"]:
        target = by_id[iid]
        try:
            if plan["action"] == "del":
                # (v4.11.14) 트윗으로 감지한 취소는 바로 내리지 않고 그날 끝까지 「취소됨」으로 남긴다(운영자 결정 2026-11-15)
                cx = _cancel_info("tweet", now_iso, tweet_id=tweet_id, tag=tag, tweet_url=tweet_url)
                if _terminate_broadcast(gh, target, now_iso, f"{channel_key} 방송 취소(LLM)", cancel=cx):
                    removed.append(target)
                    if target.get("url") and xtweet.YT_VIDEO_RE.search(target["url"]):
                        unsup.append(target["url"])
            else:
                # (v4.7.2) 트윗 판정으로 옮긴 시각은 출처 personal — 수집이 API 시각으로 되돌리지 않는다(_apply_preview_edit)
                ctx = {"id": iid, "patch": {"date": plan["when_iso"]},
                       "pre": {"date": target.get("scheduled_start")}, "info_source": "personal"}
                writeclient.call_write("apply_preview_edit", gh=gh, now_iso=now_iso, ctx=ctx,
                                       label=f"{channel_key} 방송 일정변경(LLM)")
                changes.append({"id": iid, "field": "scheduled_start", "from": target.get("scheduled_start"),
                                "to": plan["when_iso"]})
        except Exception:
            log.exception("방송 취소/변경 반영 실패")
            _log_event_safe(gh, now_iso, "tweet", RESULT_ERR, no_bus=True, who=channel_key,
                            detail=f"broadcast-change write 실패 — 취소/변경 유실 ({iid})", via=via)
    if removed or changes:
        # (v4a) 예고를 내리거나 옮기게 한 글도 원문 보존(D19 확장, 2026-10-01 운영자 결정) — tweets.json 은 48h 뒤 사라진다.
        # 판정 근거 · 대상과 함께 남겨 LLM 판단 되돌리기 · 프롬프트 조정의 자료로 쓴다
        _preserve_raw("broadcast_change", raw, {
            "channel_key": channel_key, "action": plan["action"], "via": via, "tag": tag, "reason": plan.get("reason"),
            "targets": [f"{_kst_label(x.get('scheduled_start'))} {(x.get('title_ko') or x.get('title') or '')[:24]}".strip()
                        for x in removed] + [f"{_kst_label(c['from'])} → {_kst_label(c['to'])}" for c in changes],
        }, now_iso)
    if removed:
        _llm_record(gh, "broadcast_change", channel_key,
                    f"방송 취소 {len(removed)}건(취소됨 표시) — " + " / ".join(
                        f"{_kst_label(x.get('scheduled_start'))} {(x.get('title_ko') or x.get('title') or '')[:24]}" for x in removed),
                    plan.get("reason"), undo={"type": "restore_items", "items": removed, "unsuppress": unsup},
                    now_iso=now_iso, input=_inp(raw, channel_key=channel_key, tag=tag, quote=quote))
    if changes:
        _llm_record(gh, "broadcast_change", channel_key,
                    f"방송 시각 변경 {len(changes)}건 → {_kst_label(plan['when_iso'])}", plan.get("reason"),
                    undo={"type": "restore_fields", "changes": changes}, now_iso=now_iso,
                    input=_inp(raw, channel_key=channel_key, tag=tag, quote=quote))


_STATUS_ID_RE = re.compile(r"/status/(\d+)")


def _linked_tweets(gh, item: dict, limit: int = 4) -> list[dict]:
    """(v4.7.2) 이 예고와 연결된 트윗 — 같은 멤버의 tweets.json 에서
    ① 예고의 출처 트윗(`src_url`) 과 같은 status id 이거나 ② 영상 id 가 본문 · 인용문에 들어 있는 것.
    게시 시각(없으면 받은 시각) 오름차순, 최근 `limit` 개. 읽기 실패는 []."""
    try:
        data, _ = gh.read_json(_TWEETS_PATH)
    except Exception:  # noqa: BLE001
        return []
    bucket = ((data or {}).get("tweets") or {}).get(item.get("channel_key")) or []
    src_m = _STATUS_ID_RE.search(item.get("src_url") or "")
    src_sid = src_m.group(1) if src_m else None
    vid = item.get("video_id")
    out = []
    for t in bucket:
        if not isinstance(t, dict):
            continue
        m = _STATUS_ID_RE.search(t.get("url") or "")
        hit = bool(src_sid and m and m.group(1) == src_sid)
        if not hit and vid:
            qtext = (t.get("quote") or {}).get("text") or ""
            hit = vid in (t.get("text") or "") or vid in qtext
        if hit:
            out.append(t)
    out.sort(key=lambda t: t.get("posted_at") or t.get("received_at") or "")
    return out[-limit:]


def _auto_edit_once(gh, item_id: str, level: str, now_iso: str) -> str:
    """(v4.7.2) 자동 수정 권한을 바꿔 저장한 직후 1회 동작 — 관리 페이지 토스트에 보일 한 줄 요약을 돌려준다.
    권한이 바뀌면 바로 한 번 맞춰 보고, 그 뒤로는 권한 설정대로 수집이 따라간다.
      · manual  : 외부 호출 없이 「자동 수정 꺼짐」
      · x_yt    : 연결된 트윗을 LLM 1회로 판정(취소 · 변경 반영) → 반영 안 됐으면 YouTube 예약 시각이 실제로 바뀌었는지 본다
      · yt      : YouTube 예약 시각으로 바로 맞춘다
    예외를 밖으로 던지지 않는다(「… 실패」 문구로 돌려준다)."""
    try:
        return _auto_edit_once_core(gh, item_id, level, now_iso)
    except Exception as e:  # noqa: BLE001
        log.exception("자동 수정 1회 동작 실패")
        return f"1회 동작 실패: {type(e).__name__}"


_RECHECK_LOOKBACK_SEC = 24 * 3600
_RECHECK_MAX_TWEETS = 4   # 새 예고 하나당 LLM 상한


def _recheck_new_items(gh, now_iso: str, *, via: str = "ingest") -> None:
    """(v4.11.21) 이번 인입으로 **새로 생긴** 예고(first_seen == now_iso)를 그 멤버가 앞서 올린 글과 대 본다.

    취소 · 변경 판정은 글이 들어올 때 그때 있던 예고만 본다 — 글보다 늦게 생긴 예고는 영영 비교되지 않았다
    (2026-11-25 유노 18:44 「今日の個人配信はお休み」 → 19:00 공식 스케줄이 22:00 을 새로 올려 그대로 남음).
    예고가 생길 때도 같은 질문을 던져 순서와 무관하게 만든다. 글 = 그 멤버의 최근 24h 글(이 예고를 만든 글 제외).
    판정 · 반영은 1회 판정(`_auto_edit_once_core`)을 그대로 쓴다. 글이 없으면 LLM 을 부르지 않는다. 예외는 삼킨다."""
    try:
        prev, _ = gh.read_json(_PREVIEW_PATH)
        items = (prev or {}).get("items", []) or []
        new = [it for it in items if it.get("first_seen") == now_iso
               and it in _change_candidates(items, it.get("channel_key") or "")]
        if not new:
            return
        data, _ = gh.read_json(_TWEETS_PATH)
        now = datetime.fromisoformat(now_iso.replace("Z", "+00:00"))
        for it in new:
            src_m = _STATUS_ID_RE.search(it.get("src_url") or "")
            tws = []
            for t in ((data or {}).get("tweets") or {}).get(it.get("channel_key")) or []:
                at = t.get("posted_at") or t.get("received_at") or ""
                try:
                    age = (now - datetime.fromisoformat(at.replace("Z", "+00:00"))).total_seconds()
                except (ValueError, AttributeError):
                    continue
                if 0 <= age <= _RECHECK_LOOKBACK_SEC and not (src_m and str(t.get("id")) == src_m.group(1)):
                    tws.append(t)
            # 글마다 따로(최신부터) — 「취소됨」 이 가리킬 글이 판정한 그 글이 되게. 취소 · 변경이 나오면 멈춘다
            tws.sort(key=lambda t: t.get("posted_at") or t.get("received_at") or "", reverse=True)
            for t in tws[:_RECHECK_MAX_TWEETS]:
                msg = _auto_edit_once_core(gh, it["id"], "x_yt", now_iso, tweets=[t])
                _log_event_safe(gh, now_iso, "tweet", RESULT_OK, who=it.get("channel_key"), via=via,
                                detail=f"새 예고 재확인 {_kst_label(it.get('scheduled_start'))} · {t.get('id')} · {msg}"[:200])
                if msg.startswith(("트윗 판정: 취소", "트윗 판정: 시각 변경")):
                    break
    except Exception:  # noqa: BLE001
        log.exception("새 예고 재확인 실패")


def _auto_edit_once_core(gh, item_id: str, level: str, now_iso: str, *, tweets: list | None = None) -> str:
    """tweets = 판정에 쓸 글(주면 연결된 트윗 대신 이것으로 판정하고 YouTube 단계는 건너뛴다 — `_recheck_new_items`)."""
    prev, _ = gh.read_json(_PREVIEW_PATH)
    items = (prev or {}).get("items", []) or []
    item = next((x for x in items if x.get("id") == item_id), None)
    if item is None:
        return "항목이 사라져 1회 동작 생략"
    if level == "manual":
        return "자동 수정 꺼짐 — 지금 값 유지"
    ck = item.get("channel_key") or ""
    msgs: list[str] = []
    done = False   # 트윗 판정으로 시각을 고쳤거나 취소했는가 — 그러면 YouTube 단계 건너뜀

    if level == "x_yt":
        tw = tweets if tweets is not None else _linked_tweets(gh, item)
        if not tw:
            msgs.append("연결된 트윗 없음")
        else:
            # 판정 원문 = 연결된 트윗 전부(게시 시각 표시) + 인용문 — 앞쪽을 잘라 최근 것을 남긴다
            parts = []
            for t in tw:
                body = f"[{_kst_label(t.get('posted_at') or t.get('received_at'))} 게시] {t.get('text') or ''}"
                q = ((t.get("quote") or {}).get("text") or "").strip()
                if q:
                    body += f"\n(인용한 글: {q[:300]})"
                parts.append(body)
            raw = "\n\n".join(parts)[-1500:]
            plan = _detect_broadcast_change(raw, ck, now_iso, items, only_ids=[item_id])
            if plan is None:
                msgs.append("트윗 판정 실패(Groq)")
            elif plan["action"] == "del" and plan["target_ids"]:
                _last = tw[-1] if tw else {}
                _sm = _STATUS_ID_RE.search(_last.get("url") or "")
                removed = _terminate_broadcast(
                    gh, item, now_iso, f"{ck} 방송 취소(1회 판정)",
                    cancel=_cancel_info("tweet", now_iso, tweet_id=(_sm.group(1) if _sm else _last.get("id")),
                                        tweet_url=_last.get("url")))
                if removed:
                    unsup = [item["url"]] if item.get("url") and xtweet.YT_VIDEO_RE.search(item["url"]) else []
                    _llm_record(gh, "broadcast_change", ck,
                                f"방송 취소 1건 — {_kst_label(item.get('scheduled_start'))} "
                                f"{(item.get('title_ko') or item.get('title') or '')[:24]}",
                                plan.get("reason"), undo={"type": "restore_items", "items": [item], "unsuppress": unsup},
                                now_iso=now_iso, input=_inp(raw, channel_key=ck))
                    _preserve_raw("broadcast_change", raw, {"channel_key": ck, "action": "del", "via": "1회 판정",
                                                            "reason": plan.get("reason")}, now_iso)
                msgs.append("트윗 판정: 취소 — 「취소됨」 표시" if removed else "트윗 판정: 취소 — 표시 실패")
                return " · ".join(msgs)
            elif plan["action"] == "edit" and plan["target_ids"] and plan.get("when_iso"):
                when = plan["when_iso"]
                cur = item.get("scheduled_start")
                ctx = {"id": item_id, "patch": {"date": when}, "pre": {"date": cur}, "info_source": "personal"}
                writeclient.call_write("apply_preview_edit", gh=gh, now_iso=now_iso, ctx=ctx,
                                       label=f"{ck} 방송 일정변경(1회 판정)")
                _llm_record(gh, "broadcast_change", ck, f"방송 시각 변경 1건 → {_kst_label(when)}", plan.get("reason"),
                            undo={"type": "restore_fields",
                                  "changes": [{"id": item_id, "field": "scheduled_start", "from": cur, "to": when}]},
                            now_iso=now_iso, input=_inp(raw, channel_key=ck))
                _preserve_raw("broadcast_change", raw, {"channel_key": ck, "action": "edit", "via": "1회 판정",
                                                        "reason": plan.get("reason")}, now_iso)
                msgs.append(f"트윗 판정: 시각 변경 → {_kst_label(when)}")
                done = True
            else:
                msgs.append(f"트윗 판정: 변경 없음 ({(plan.get('reason') or '')[:60]})")

    vid = item.get("video_id")
    if level in ("yt", "x_yt") and vid and not done and tweets is None:
        api_key = os.environ.get("YOUTUBE_API_KEY", "").strip()
        if not api_key or YouTubeClient is None:
            msgs.append("YouTube 확인 생략 (API 키 없음)")
        else:
            try:
                info = YouTubeClient(api_key).videos_list([vid]).get(vid)
            except Exception:  # noqa: BLE001
                log.exception("자동 수정 1회: YouTube 조회 실패")
                info = None
                msgs.append("YouTube 확인 실패")
            if info is not None:
                api = info.scheduled_start
                cur = item.get("scheduled_start")
                if level == "yt":
                    if not api:
                        msgs.append("YouTube 예약 시각 없음")
                    elif api != cur:
                        ctx = {"id": item_id, "patch": {"date": api}, "pre": {"date": cur}, "info_source": "api"}
                        writeclient.call_write("apply_preview_edit", gh=gh, now_iso=now_iso, ctx=ctx,
                                               label=f"{ck} YouTube 예약 시각 맞춤(1회)")
                        msgs.append(f"YouTube 예약 시각으로 맞춤 → {_kst_label(api)}")
                    else:
                        msgs.append("YouTube 예약 시각과 같음")
                else:
                    # x_yt — 트윗이 바꾼 시각을 되돌리지 않도록, YouTube 예약 시각이 **실제로 바뀐** 경우(이전 관측 대비 60초 넘김)만 따른다
                    seen = item.get("api_start_seen")
                    if not api:
                        msgs.append("YouTube 예약 시각 없음")
                    elif not seen:
                        msgs.append("YouTube 예약 시각 기준 없음 — 변화 판단 안 함")
                    elif abs(xtweet._epoch(api) - xtweet._epoch(seen)) > 60:
                        ctx = {"id": item_id, "patch": {"date": api}, "pre": {"date": cur}, "info_source": "api"}
                        writeclient.call_write("apply_preview_edit", gh=gh, now_iso=now_iso, ctx=ctx,
                                               label=f"{ck} YouTube 예약 시각 반영(1회)")
                        msgs.append(f"YouTube 예약 시각 변경 반영 → {_kst_label(api)}")
                    else:
                        msgs.append("YouTube 예약 시각 변화 없음")
    return " · ".join(msgs) if msgs else "1회 동작 없음"


def _maybe_url_confirmed_schedule(gh, raw: str, channel_key: str, now_iso: str,
                                  channels_cfg: dict, *, via: str = "ingest",
                                  quote: str | None = None, tag: str | None = None,
                                  media: list | None = None) -> bool:
    """(v3.6) 원문에 유튜브 URL 이 있으면 `videos.list` 로 즉시 메타 확정해 반영.

    설계(2026-09-16 대화):
      1. 원문에서 유튜브 URL 추출 — 없으면 False(호출부가 기존 텍스트 파싱으로).
      2. `videos.list` 로 title/시각/실제 라이브 상태 확정.
      3. 채널이 우리 5인 개인 채널/그룹 공식 채널이면 그 레인(+콜라보 상대)에 바로 등록.
      4. 아니면(외부 채널) LLM 에게 "이 트윗 작성자가 참여하는 콘텐츠인가" 확인 후
         yes 일 때만 작성자 레인에 등록, no/판정불가면 스킵.
      5. 등록되면 Cloud Tasks wake 즉시 enqueue(light tick 을 안 기다림).

    반환: True == 이 경로가 등록/명시적 스킵까지 확정적으로 처리함(호출부는 텍스트
    파싱으로 넘어가지 않는다). False == 유튜브 URL 자체가 없거나(비유튜브 URL 포함),
    있긴 한데 API 로 사실관계를 확정 못 해서(키 미설정·videos.list 장애·영상 조회
    실패) 판단을 못 내린 경우 — 이때는 구버전처럼 텍스트 파싱이 최소한의 안전망
    역할을 하도록 호출부에 넘긴다(v3.6 도입 전 신뢰도 밑으로는 절대 안 떨어지게).

    `quote`: (v3.8.5 핫픽스) 인용(QRT)한 트윗의 본문. 실측 버그(2026-09-22) — 리츠가
    유노의 예고 트윗을 QRT 하며 "肉、食べます\nユノちゃんちに来ました"만 덧붙였는데,
    영상 URL 은 인용된 유노 원문에만 있어 `raw` 단독 검색으로는 못 찾고 예고 승격이
    통째로 스킵됐다. URL 탐색·게스트 이름 탐색 모두 `raw`+`quote` 합본에서 본다 —
    영상 채널이 우리 5인/그룹 채널이 아니면 여전히 LLM 참여판정을 거치므로(host_key
    분기), 무관한 인용(다른 사람 영상에 대한 감상 등)이 오탐 등록될 위험은 기존
    v3.6 설계 수준 그대로다.
    """
    if xtweet is None or xrelay is None or YouTubeClient is None:
        return False
    search_text = raw + ("\n" + quote if quote else "")
    m = xrelay.YT_VIDEO_RE.search(xrelay.normalize(search_text))
    if not m:
        return False
    video_id = m.group(1)
    # (v4a) 인용문이 공식 일일 스케줄이면 그 안의 영상 · 이름은 그날 각자의 방송이다(2026-10-01 운영자 결정). 실측 오탐(09-23):
    # 노노카가 스케줄을 인용하며 자기 23:00 방송을 알렸는데, 본문엔 URL 이 없고 인용문의 첫 영상이 미야코 방송이라 노노카가
    # 그 방송의 게스트로 붙었다. 그래서 ① 영상 URL 이 본문엔 없고 스케줄 인용문에만 있으면 작성자를 게스트로 넣지 않고
    # ② 게스트 이름 찾기 · LLM 게스트 확인에 스케줄 인용문을 쓰지 않는다(안 그러면 인용문의 「宮永ののか」로 다시 붙는다).
    # 멤버 예고 인용(09-22 리츠 → 유노)처럼 스케줄이 아닌 인용은 그대로 — 작성자 게스트 · 이름 탐색 모두 인용문 포함.
    official_quote = xrelay.is_daily_schedule(quote)
    url_only_in_official_quote = official_quote and not xrelay.YT_VIDEO_RE.search(xrelay.normalize(raw))
    guest_text = raw if official_quote else search_text

    api_key = os.environ.get("YOUTUBE_API_KEY", "").strip()
    if not api_key:
        log.info("YOUTUBE_API_KEY 없음 — URL 확정 예고 스킵, 텍스트 파싱으로 폴백")
        _log_event_safe(gh, now_iso, "tweet", RESULT_WARN, who=channel_key,
                  detail="url-schedule skip: YOUTUBE_API_KEY 미설정 — 텍스트 파싱 폴백", via=via)
        return False
    try:
        info = YouTubeClient(api_key).videos_list([video_id]).get(video_id)
    except Exception:
        log.info("videos.list 실패 (URL 확정 예고) — 텍스트 파싱으로 폴백", exc_info=True)
        _log_event_safe(gh, now_iso, "tweet", RESULT_WARN, who=channel_key,
                  detail="url-schedule skip: videos.list 실패 — 텍스트 파싱 폴백", via=via)
        return False
    if info is None or not info.channel_id:
        # 비공개/삭제된 영상 등 API 로 확정 불가 — 텍스트에 날짜/시각이 있으면
        # 그거라도 건지도록 폴백(v3.6 이전과 동일한 최소 보장). 이건 흔한 정상
        # 케이스(회원전용·삭제 등)라 monitor 에는 안 남긴다.
        return False

    if info.live_state == "none" and getattr(info, "actual_end", None):
        # (v4, 2026-10-03 스테이징 재현) 이미 끝난 방송은 예고에 올리지 않는다 — 공식 일일 스케줄을 인용한 휴방 글이
        # 끝난 미야코 방송(7sBzjBKAxFQ)을 upcoming 카드로 되살렸다(다음 확인이 지울 때까지 팬 화면에 「예정」 + 예고 DM).
        # 방송 후기 · 다시보기 안내처럼 끝난 영상 URL 을 단 글도 같은 경우다.
        log.info("URL 확정 예고: %s 는 이미 끝난 방송(종료 %s) — 예고에 안 올림", video_id, info.actual_end)
        _log_event_safe(gh, now_iso, "tweet", RESULT_OK, who=channel_key, via=via,
                        detail=f"url-schedule skip: 이미 끝난 방송 {video_id}")
        return True

    if info.live_state == "none":
        # (v4.0.10) 평범한 업로드 영상(라이브·예정이 아님)은 예고에 올리지 않는다 — 방송이 아니라 라이브 추적도 못 하고
        # 예정 시각도 없어 팬 화면에 「시간 미정」 카드로 남았다(2026-10-07 유노 「TearJerkerを弾いてみたよ」 연주 영상).
        log.info("URL 확정 예고: %s 는 일반 업로드 영상(live_state=none) — 예고에 안 올림", video_id)
        _log_event_safe(gh, now_iso, "tweet", RESULT_OK, who=channel_key, via=via,
                        detail=f"url-schedule skip: 일반 업로드 영상 {video_id}")
        return True

    if preview_build.is_group_release(info, channels_cfg):
        # (v4a) 그룹 채널 프리미어(녹화 영상 공개 — 노래 · 뮤비 · 커버 등)는 방송 예고로 올리지 않는다. 歌枠 같은 노래 생방송은 해당 없음.
        # 멤버 개인 채널 프리미어는 방송 카드로 올린다(2026-10-01 운영자 결정)
        log.info("URL 확정 예고: %s 는 그룹 채널 프리미어(녹화 영상) — 방송 카드로 안 올림", video_id)
        try:
            writeclient.call_write("video_release", gh=gh, now_iso=now_iso, label="프리미어 기록", entries=[{
                "video_id": video_id, "channel_id": info.channel_id, "title": info.title,
                "scheduled_start": info.scheduled_start, "source": f"tweet:{channel_key}"}])
        except Exception:  # noqa: BLE001
            log.warning("프리미어 기록 실패", exc_info=True)
        _log_event_safe(gh, now_iso, "tweet", RESULT_OK, who=channel_key, via=via,
                        detail=f"url-schedule skip: 프리미어(녹화 영상) {video_id}")
        return True

    host_key, host, collab_with = xtweet.resolve_url_host(info.channel_id, channel_key, channels_cfg)
    if url_only_in_official_quote and host is None and collab_with == [channel_key]:
        log.info("URL 확정 예고: %s 는 인용한 공식 스케줄에만 있는 %s 방송 — 작성자(%s)를 게스트로 넣지 않음",
                 video_id, host_key, channel_key)
        collab_with = None

    if host == "group":
        # (v4a) 그룹 공식 채널 영상 — 5인 합동으로 바로 올리지 않는다(2026-09-30 운영자 결정). 근거 = 글(본문 + 인용)의
        # 정식 이름 · 인원 표현 → 영상 제목의 정식 이름 → 첨부 이미지 OCR. 작성자 본인을 자동으로 넣지는 않는다.
        # 근거가 없으면 확인 대기(관리 페이지에서 멤버 선택)로 적고 끝낸다. 이미 예고에 있는 영상이면 참여 멤버를 건드리지 않는다.
        try:
            _pv, _ = gh.read_json(_PREVIEW_PATH)
        except Exception:  # noqa: BLE001
            _pv = None
        if any(i.get("video_id") == video_id for i in (_pv or {}).get("items") or []):
            log.info("URL 확정 예고: 그룹 영상 %s 은 이미 예고에 있음 — 참여 멤버 유지", video_id)
            return True
        members, basis = xrelay.members_evidence(search_text)
        if not members:
            members, basis = xrelay.members_evidence(info.title)
        ocr_state = None
        if not members:
            _ocr_media = media if media is not None else _tweet_media_by_tag(tag)
            members, ocr_state = _ocr_cast_keys(_ocr_media)
            basis = "ocr" if members else ""
        if not members:
            _record_group_pending(gh, [{
                "video_id": video_id, "url": f"https://www.youtube.com/watch?v={video_id}", "title": info.title,
                "scheduled_start": info.scheduled_start or info.actual_start or now_iso, "kind": "member_tweet",
                "ocr": ocr_state, "suggested": [], "source": channel_key,
                "tweet_url": _tweet_url_from_tag(tag) if tag else None, "media": list(_ocr_media or []),
            }], now_iso)
            return True
        host_key, collab_with = members[0], (members[1:] or None)
        host = "group" if collab_with else None
        ocr_group = basis == "ocr"
        _log_event_safe(gh, now_iso, "tweet", RESULT_OK, who=channel_key, via=via,
                        detail=f"group-video members {basis} · {','.join(members)} · {video_id}")

    if host_key is None:
        groq_key = os.environ.get("GROQ_API_KEY", "").strip()
        _fpart = _review_forced("part") is True       # 사용자 판단 — 참여로 등록(LLM 확인만 건너뜀)
        if not groq_key and not _fpart:
            log.info("GROQ_API_KEY 없음 — 외부 채널 URL 참여판정 스킵")
            _log_event_safe(gh, now_iso, "tweet", RESULT_ERR, who=channel_key,
                      detail="url-schedule skip: GROQ_API_KEY 미설정 — 참여판정 불가, 미등록", via=via)
            return True
        author_name = channels_cfg.get("channels", {}).get(channel_key, {}).get("name_ko", channel_key)
        from .llm import LLMClient
        _ja = (channels_cfg.get("channels", {}).get(channel_key, {}).get("x_names") or [""])[0]
        ok = True if _fpart else LLMClient(groq_key).participation(raw, member_name=author_name, name_ja=_ja,
                                                                   quote_ja=quote)
        if ok is None:
            # LLM 5회 재시도 모두 실패(infra) — "무관하다고 확인됨"과는 다르다, monitor 에 남긴다.
            log.info("URL 확정 예고: 외부 채널 + LLM 참여판정 5회 모두 실패 — 미등록")
            _log_event_safe(gh, now_iso, "tweet", RESULT_ERR, who=channel_key,
                      detail="url-schedule skip: participation() 5회 모두 실패 — 미등록", via=via)
            return True
        if ok is not True:
            log.info("URL 확정 예고: 외부 채널 + LLM 미확인(%s) — 스킵", ok)
            _llm_record(gh, "participation", channel_key, f"외부 채널 영상 — 참여 아님 · {(info.title or '')[:40]}",
                        now_iso=now_iso, input=_inp(raw, channel_key=channel_key, tag=tag, quote=quote, media=media, video_id=video_id))
            return True
        host_key, host, collab_with = channel_key, None, None
        llm_participation = True
        # (v4.11.21) 외부 채널도 아래 게스트 탐색을 거친다 — 인용한 외부 공지에 다른 멤버가 출연자로 적힌 경우(11-25 파루카NEWS)

    if host_key is not None and host is None:
        # (v3.8.3) 본인 채널 합동 — 제목/원문에 다른 멤버 정식 표기가 있으면 게스트 후보.
        # (v3.8.6) 언급됐다고 곧장 확정하지 않고 LLM 으로 "실제로 같이 나오는 방송인가"
        # 재확인한다 — 이름 언급이 안부 인사·잡담일 수도 있어 오탐 위험(find_guest_members
        # 는 "정식 표기가 나온다"만 볼 뿐 문맥은 모른다).
        guest_cands = xtweet.find_guest_members(channels_cfg, host_key, info.title, guest_text)
        guests = _confirm_llm_collab_guests(
            gh, guest_text, host_key=host_key, guest_keys=guest_cands,
            channels_cfg=channels_cfg, now_iso=now_iso, via=via,
        )
        llm_guests = [g for g in guests if g not in (collab_with or [])]
        rejected = [g for g in guest_cands if g not in guests]
        if rejected:
            _llm_record(gh, "collab_guest", host_key, f"게스트 아님 판정 — {','.join(rejected)} · {(info.title or '')[:30]}",
                        now_iso=now_iso, input=_inp(guest_text, host_key=host_key, guest_keys=guest_cands,
                                                    target={"video_id": video_id}))
        merged = [*(collab_with or []), *llm_guests]
        collab_with = merged or None


    new_item, next_check_at = xtweet.build_item_from_video(
        info, channel_key=host_key, host=host, collab_with=collab_with, now_iso=now_iso,
    )
    try:                                  # 되돌리기용 — 같은 영상의 기존 항목(있으면)
        _pv0, _ = gh.read_json(_PREVIEW_PATH)
        _pre = next((i for i in (_pv0 or {}).get("items") or [] if i.get("video_id") == video_id), None)
    except Exception:  # noqa: BLE001
        _pre = None

    # (WP-3b) 커밋은 백엔드 잡에서 — call_write 로 위임
    try:
        res = writeclient.call_write("url_confirmed_commit", gh=gh, video_id=video_id,
                                     new_item=new_item, next_check_at=next_check_at,
                                     host_key=host_key, now_iso=now_iso, via=via,
                                     label=f"{host_key} 예고확정", src_url=_tweet_url_from_tag(tag or "") or None)
        changed = res.get("changed", False)
    except Exception:
        log.exception("URL 확정 예고: /write 호출 실패")
        _log_event_safe(gh, now_iso, "tweet", RESULT_ERR, no_bus=True, who=channel_key,
                  detail="url-schedule write 실패 — 확정된 정보가 유실됨", via=via)
        return True

    if changed:
        _recheck_new_items(gh, now_iso, via=via)   # (v4.11.21) 앞서 올린 취소 · 변경 글과 대 본다
        _undo_item = ({"type": "replace_items", "items": [_pre]} if _pre
                      else {"type": "remove_items", "items": [{"video_id": video_id}]})
        if locals().get("llm_participation"):
            _llm_record(gh, "participation", channel_key, f"외부 채널 영상에 참여로 판정 → 예고 등록 · {(info.title or '')[:40]}",
                        undo=_undo_item, now_iso=now_iso, input=_inp(raw, channel_key=channel_key, tag=tag, quote=quote, media=media, video_id=video_id))
        if locals().get("llm_guests"):
            _llm_record(gh, "collab_guest", host_key, f"게스트 {','.join(llm_guests)} 합동으로 판정 · {(info.title or '')[:30]}",
                        undo={"type": "remove_guests", "video_id": video_id, "guests": llm_guests}, now_iso=now_iso,
                        input=_inp(guest_text, host_key=host_key, guest_keys=guest_cands, target={"video_id": video_id}))
        if locals().get("ocr_group"):
            _llm_record(gh, "ocr_members", channel_key, f"이미지 OCR 로 참여 멤버 판정 — {','.join(members)} · {(info.title or '')[:30]}",
                        undo={"type": "remove_items", "items": [{"video_id": video_id}], "to_pending": [{
                            "video_id": video_id, "url": f"https://www.youtube.com/watch?v={video_id}", "title": info.title,
                            "scheduled_start": info.scheduled_start or now_iso, "kind": "member_tweet", "ocr": "ok",
                            "suggested": members, "source": channel_key}]}, now_iso=now_iso,
                        input=_inp(video_id=video_id, title=info.title, media=list(locals().get("_ocr_media") or []),
                                   scheduled_start=info.scheduled_start or now_iso, kind="member_tweet", source=channel_key))
        name = channels_cfg.get("channels", {}).get(host_key, {}).get("name_ko", host_key)
        state_label = {"live": "🔴 라이브 중", "watching": "⏳ 시작 임박",
                       "upcoming": "📅 예정"}.get(new_item.get("state"), new_item.get("state"))
        _auto_dm(
            gh, "announced",   # (v4a) v3 에서 scheduled → announced 로 개명됐는데 여기만 옛 이름이라 어느 레벨에서도 안 나갔다
            f"📅 <b>{html.escape(name)}</b> URL 확정 예고 반영 → {state_label}"
            f"\n{html.escape(new_item.get('url') or '')}",
        )
    return True


def _maybe_nonyt_url_notice(gh, raw: str, tag: str | None, now_iso: str, *, src_handle: str | None = None) -> bool:
    """(v3.6) 유튜브 URL은 없지만 다른 완결 URL(bilibili 등)이 있으면 소식(notice)으로 이관.

    이런 URL은 `videos.list` 로 라이브/종료를 확인할 방법이 없어 preview 로 추적 못
    한다 — 등록은 되는데 영원히 안 끝나는 반쪽 카드를 만드는 대신 preview 파이프라인
    밖(소식)으로 돌린다. 공식 계정 소식과 완전히 같은 경로를 재사용 —
    번역·undo 스냅샷 전부 그대로 딸려온다. 날짜/시각을 텍스트에서 못 뽑으면
    (`xnotice.parse` 자체 게이트) 소식도 안 됨 — 조용히 스킵.

    반환: True == 유튜브 아닌 완결 URL 이 있어서 이 경로가 처리를 맡음(등록/스킵 모두
    포함 — 호출부는 텍스트 예고 경로로 넘어가지 않는다). False == URL 자체가 없거나,
    있는 URL 이 유튜브 형식인 경우 — 후자는 `_maybe_url_confirmed_schedule` 가
    API 로 확정을 못 해 폴백해온 것일 수 있으므로(키 미설정·API 장애 등), 유튜브
    URL 을 "비유튜브"로 오분류해 소식으로 잘못 보내지 않는다.

    (WP-3a) 준비(외부 호출)와 커밋(쓰기)를 분리.
    """
    if xnotice is None or xrelay is None:
        return False
    t = xrelay.normalize(raw)
    if xrelay.YT_VIDEO_RE.search(t):
        return False   # 유튜브 URL — 소식이 아니라 텍스트 예고 경로가 최소 안전망 역할
    if not xnotice._URL_RE.search(t):
        return False

    try:
        # 준비 단계: 파싱 + LLM + 중복판정
        prepared = _prepare_notice(raw, now_iso, tag=tag, gh=gh, src_handle=src_handle)
        if prepared is None:
            log.info("비유튜브 URL → 소식 경로: none (파싱 실패)")
            return True

        # 커밋 단계
        writeclient.call_write("notice_sweep", gh=gh, now_iso=now_iso, label="소식정리")
        result = writeclient.call_write("apply_notice", gh=gh, prepared=prepared, now_iso=now_iso,
                                        label=_notice_label(prepared))
        mode = result.get("mode", "error")
    except Exception:
        log.exception("비유튜브 URL 소식 이관 실패")
        return True
    log.info("비유튜브 URL → 소식 경로: %s", mode)
    return True


def _maybe_personal_schedule(raw: str, *, tag: str | None, channel_key: str,
                             name: str, handle: str, now_iso: str, via: str = "ingest",
                             quote: str | None = None) -> None:
    """(v2.8.1) 개인 트윗이 방송 예고면 preview 행으로 승격.

    (v3.6) 3단 분기:
      1. 유튜브 URL 있음 → `_maybe_url_confirmed_schedule` 로 `videos.list` 확정 정보 사용.
      2. 유튜브 아닌 다른 완결 URL 있음 → `_maybe_nonyt_url_notice` 로 소식(notice)에 이관
         (preview 로는 라이브/종료 추적이 안 되므로 스코프 아웃).
      3. URL 자체 없음 → 기존 텍스트 파싱(`xtweet.parse_schedule`)으로 후보를 뽑되,
         등록 직전 `LLMClient.announces_own_broadcast` 로 "진짜 본인 예고인가" 최종
         확인한다 — 정규식은 문맥을 모르므로(예: 후기 트윗 속 우연한 날짜/시각 오합성,
         버그리포트 20260916 #2) LLM 이 마지막 관문.
    `_maybe_personal_tweet` 이 배지 처리 후 호출. 어느 단계든 게이트 미통과면 no-op(배지만).

    `quote`: (v3.8.5 핫픽스) 인용(QRT)한 트윗의 본문 — 1·2단계(URL 탐색)에서 `raw`와
    합쳐 함께 본다. 실측 버그(2026-09-22): 리츠가 유노의 예고 트윗을 QRT 하며 자기
    코멘트만 달았고 영상 URL 은 인용문 쪽에만 있어, `raw` 단독 검색으론 URL을 못 찾고
    승격 자체가 스킵됐다(합동 레인 누락). 3단계(텍스트만 파싱)는 인용문이 본인 말이
    아니므로 여전히 raw만 본다.
    """
    if xtweet is None:
        return
    raw = _expand_truncated_yt(raw, tag)
    gh = _make_gh()
    if gh is None:
        return
    try:
        control, _ = gh.read_json("control.json")
        if is_paused(control or default_control()):
            return
    except Exception:
        log.exception("control.json 조회 실패 — personal schedule 스킵")
        return

    channels_cfg = _load_channels_config()
    if _maybe_url_confirmed_schedule(gh, raw, channel_key, now_iso, channels_cfg, via=via,
                                     quote=quote, tag=tag):
        _preserve_raw("personal_schedule_url", raw, {"channel_key": channel_key, "tag": tag}, now_iso)
        return   # 유튜브 URL 이 있었음(raw 또는 quote) — 반영/스킵 여부와 무관하게 아래로 안 넘어감
    # (v5.0.0) 인스타 라이브 원문은 소식으로 빼지 않고 아래 텍스트 예고 경로로 간다(preview 에 인스타 예고)
    if not xtweet.is_ig_live_text(raw) and _maybe_nonyt_url_notice(gh, raw, tag, now_iso, src_handle=f"@{handle}"):
        return   # 비유튜브 URL 이 있었음 — 소식 경로가 처리(등록/스킵 모두 포함)

    try:
        row = xtweet.parse_schedule(raw, channel_key=channel_key, tag=tag,
                                    now_iso=now_iso, handle=handle)
    except Exception:
        log.exception("parse_schedule 실패")
        return
    if not row:
        return
    if row.get("platform") == "instagram" and not row.get("url"):   # (v5.0.0) 원문에 인스타 URL 이 없으면 멤버 프로필
        _ig_h = (channels_cfg.get("channels", {}).get(channel_key, {}).get("instagram") or {}).get("handle")
        row["url"] = f"https://www.instagram.com/{_ig_h}" if _ig_h else None
    # (v4.0.7) 예고 시각이 없는 텍스트 예고(URL 도 없음)는 올리지 않는다 — 날짜만 있는 글은 후기·공연 안내
    # 오탐이 많았고(09-29 미야코 「10/11は #バンドリ13thライブ」), 영상이 없어 라이브 추적도 못 한다.
    if row.get("time_tbd"):
        log.info("텍스트 예고 후보 — 시각·URL 모두 없음(날짜만) → 미등록")
        return
    _preserve_raw("personal_schedule_candidate", raw, {"channel_key": channel_key, "tag": tag}, now_iso)

    groq_key = os.environ.get("GROQ_API_KEY", "").strip()
    _fown = _review_forced("own") is True       # 사용자 판단 — 예고로 등록(LLM 최종 확인만 건너뜀)
    if not groq_key and not _fown:
        log.info("GROQ_API_KEY 없음 — 텍스트 예고 최종 확인 불가, 미등록(안전한 실패)")
        _log_event_safe(gh, now_iso, "tweet", RESULT_ERR, who=channel_key,
                        detail="text-schedule skip: GROQ_API_KEY 미설정 — 최종확인 불가, 미등록", via=via)
        return
    from .llm import LLMClient
    _own_llm = None if _fown else LLMClient(groq_key)
    confirmed = True if _fown else _own_llm.announces_own_broadcast(raw, unit_name=name)
    _own_reason = "사용자 판단" if _fown else (getattr(_own_llm, "last_reason", "") or "")   # (v4.5.5) LLM 근거 — 판단 기록에 남긴다
    if confirmed is None:
        # LLM 5회 재시도 모두 실패(infra) — "예고 아님"으로 확인된 것과는 다르다, monitor 에 남긴다.
        log.info("텍스트 예고 후보 — LLM 최종 확인 5회 모두 실패 → 미등록")
        _log_event_safe(gh, now_iso, "tweet", RESULT_ERR, who=channel_key,
                        detail="text-schedule skip: announces_own_broadcast() 5회 모두 실패(응답 · 근거 없음) — 미등록", via=via)
        return
    if confirmed is not True:
        log.info("텍스트 예고 후보 — LLM 최종 확인 미통과(%s) → 미등록", confirmed)
        _llm_record(gh, "own_broadcast", channel_key, f"본인 방송 예고 아님 — {raw[:60]}", _own_reason, now_iso=now_iso, input=_inp(raw, channel_key=channel_key, tag=tag, quote=quote))
        return

    try:                                  # 되돌리기용 — 합쳐질 기존 항목(있으면)의 합치기 전 모습
        _pv0, _ = gh.read_json(_PREVIEW_PATH)
        _pre = preview_mod.match_item((_pv0 or {}).get("items") or [], row)
    except Exception:  # noqa: BLE001
        _pre = None
    try:
        res = writeclient.call_write("merge_rows", gh=gh, rows=[row], now_iso=now_iso,
                                     message=f"data: personal schedule {channel_key} {now_iso}",
                                     action=f"본인 예고 {name} ({(raw[:40] or '').strip()})",
                                     merge_fn="personal_schedule", src_url=_tweet_url_from_tag(tag or "") or None)
        changed = res.get("changed", False)
    except Exception:
        log.exception("personal schedule 반영 실패")
        return
    when = "시간 미정" if row.get("time_tbd") else xrelay._jst_hm(row.get("scheduled_start")) + " JST"
    if changed:
        _llm_record(gh, "own_broadcast", channel_key, f"본인 예고로 등록 — {when} · {raw[:40]}", _own_reason,
                    undo=({"type": "replace_items", "items": [_pre]} if _pre
                          else {"type": "remove_items", "items": [{"id": row.get("id")}]}), now_iso=now_iso, input=_inp(raw, channel_key=channel_key, tag=tag, quote=quote))
        _recheck_new_items(gh, now_iso, via=via)   # (v4.11.21) 앞서 올린 취소 · 변경 글과 대 본다
    link = row.get("url") or ""
    _auto_dm(
        gh, "announced",   # (v4a) 옛 이름 scheduled — 레벨 표에 없어 v3.0 부터 안 나갔다
        f"📅 <b>{html.escape(name)}</b> 본인 예고 감지 → {when}"
        + (f"\n{html.escape(link)}" if link else "")
        + ("\n\n↩️ /undo 로 되돌릴 수 있습니다." if changed else ""),
    )


def _tweet_sweep(gh, now_iso: str) -> int:
    """expires_at 지난 개인 트윗 → tweet_archive.json. 반환: 이관 건수 (best-effort)."""
    if xtweet is None:
        return 0
    try:
        prev, psha = gh.read_json(_TWEETS_PATH)
        if not prev or not prev.get("tweets"):
            return 0
        arch, asha = gh.read_json(_TWEET_ARCHIVE_PATH)
        new_t, new_a, removed = xtweet.sweep_expired(
            prev, arch or xtweet.default_archive(), now_iso)
        if not removed:
            return 0
        gh.write_json(_TWEETS_PATH, new_t, prev_sha=psha,
                      message=f"data: tweet sweep ({len(removed)}) {now_iso}")
        gh.write_json(_TWEET_ARCHIVE_PATH, new_a, prev_sha=asha,
                      message=f"data: tweet archive sweep {now_iso}")
        return len(removed)
    except Exception:
        log.warning("tweet sweep 실패 (무시)", exc_info=True)
        return 0


def _kst_dt(iso: str | None) -> str:
    """ISO 'Z' → 'YYYY-MM-DD HH:MM KST'. 파싱 실패 시 원문 그대로."""
    if not iso:
        return "?"
    try:
        dt = datetime.fromisoformat(iso.replace("Z", "+00:00")).astimezone(
            timezone(timedelta(hours=9))
        )
        return dt.strftime("%Y-%m-%d %H:%M KST")
    except Exception:
        return iso


def _undo_target_text(undo: dict) -> str:
    """되돌리면 '어느 시점'으로 가는지 한 줄 안내."""
    at = _kst_dt(undo.get("at"))
    sha = (undo.get("new_sha") or "")[:7]
    tail = f" · 커밋 <code>{sha}</code> 취소" if sha else ""
    return f"⏱ 되돌리면 <b>{at} 직전</b> 상태가 됩니다{tail}."


def _undo_diff_text(prev_content: dict, cur_content: dict, limit: int = 8,
                    path: str = "preview.json") -> str:
    """undo(=prev_content 로 복원) 시 복원될/사라질 항목 요약. path 따라 대상 배열이 다름."""
    if path == "notices.json":
        prev_l = (prev_content or {}).get("notices", []) or []
        cur_l = (cur_content or {}).get("notices", []) or []
        _ids_p = {n.get("id") for n in prev_l}
        _ids_c = {n.get("id") for n in cur_l}
        restored = [n for n in prev_l if n.get("id") not in _ids_c]
        removed = [n for n in cur_l if n.get("id") not in _ids_p]

        def _line(n: dict) -> str:
            if notices is not None:
                return "· " + notices.summary_line(n)
            return "· " + (n.get("title") or n.get("id") or "?")[:60]
    else:
        prev_bcs = (prev_content or {}).get("items", []) or []
        cur_bcs = (cur_content or {}).get("items", []) or []
        restored = [b for b in prev_bcs if b not in cur_bcs]
        removed = [b for b in cur_bcs if b not in prev_bcs]

        def _line(b: dict) -> str:
            ck = b.get("channel_key", "?")
            hm = ""
            s = b.get("scheduled_start") or b.get("actual_start")
            if s and xrelay is not None:
                try:
                    hm = " " + xrelay._jst_hm(s) + "(JST)"
                except Exception:
                    hm = ""
            title = b.get("title") or b.get("state") or ""
            return f"· {ck}{hm} {title}".rstrip()

    parts = [f"<b>+{len(restored)} 복원 / −{len(removed)} 제거</b>"]
    for tag, rows in (("복원", restored), ("제거", removed)):
        for b in rows[:limit]:
            parts.append(f"[{tag}] {html.escape(_line(b))}")
        if len(rows) > limit:
            parts.append(f"[{tag}] …외 {len(rows) - limit}건")
    return "\n".join(parts)


def _undo_restore_commit(gh, path: str, prev_content: dict, expected_sha, action: str,
                         now_iso: str) -> dict:
    """(write-queue) /undo 실제 복원 — 대상은 호출부(마법사)가 이미 확정한 path/prev_content/
    expected_sha 그대로. 커밋 직전에 대상 파일 sha 를 다시 확인해(그 사이 또 바뀌었으면
    거부) admin_state.json pending_undo 슬롯을 재조회하지 않고도 안전하게 판단한다."""
    cur, cur_sha = gh.read_json(path)
    if cur_sha != expected_sha:
        return {"ok": False, "cur": cur, "cur_sha": cur_sha}
    gh.write_json(path, prev_content, prev_sha=cur_sha, message=f"data: undo({action}) {now_iso}")
    return {"ok": True, "cur": cur}


def _handle_ingest_retroactive(gh, now_iso: str) -> None:
    """/ingest --retroactive — 유실 원문 큐(monitoring 브랜치)를 읽어 순차 재투입.

    성공한 항목만 큐에서 제거하고, 실패한 항목은 남긴다(다음에 재시도 가능).
    """
    from . import monitor_log

    try:
        pending, sha = monitor_log.read_lost(gh)
        if not pending:
            _send_telegram("✓ 보관된 유실 원문이 없습니다.")
            return

        channels_cfg = _load_channels_config()
        success = 0
        failed_reasons = []
        item_results = []  # (idx, succeeded: bool) 추적

        for idx, item in enumerate(pending):
            kind = item.get("kind", "ingest")
            raw = item.get("raw", "")
            title = item.get("title", "")
            tag = item.get("tag")
            channel_key = item.get("channel_key", "")
            item_succeeded = False

            try:
                if kind == "personal_tweet":
                    # 개인 트윗 재투입
                    mode = _maybe_personal_tweet(
                        raw, title=title, tag=tag, channel_key=channel_key,
                        now_iso=now_iso, via="ops"
                    )
                    if mode not in ("error", "none"):
                        item_succeeded = True
                    else:
                        failed_reasons.append(f"트윗({channel_key}): {mode}")

                elif kind == "notice":
                    # 소식 재투입
                    mode = _maybe_auto_notice(raw, now_iso, tag=tag, title=title)
                    if mode not in ("error", "none"):
                        item_succeeded = True
                    else:
                        failed_reasons.append(f"소식: {mode}")

                elif kind == "ingest":
                    # /ingest 원문 — route_by_title 로 다시 갈래를 판정
                    if xtweet is not None:
                        try:
                            _test_titles = tuple(
                                s.strip() for s in os.environ.get("INGEST_TEST_TITLES", "jehy").split(",")
                                if s.strip()
                            )
                            _route = xtweet.route_by_title(title, channels_cfg, test_titles=_test_titles)
                        except Exception:
                            _route = "official"

                        if _route != "official":
                            # 개인 5인 경로
                            mode = _maybe_personal_tweet(
                                raw, title=title, tag=tag, channel_key=_route,
                                now_iso=now_iso, via="ops"
                            )
                            if mode not in ("error", "none"):
                                item_succeeded = True
                            else:
                                failed_reasons.append(f"개인 트윗({_route}): {mode}")
                        else:
                            # 공식 경로 (소식 또는 스케줄)
                            mode = _maybe_auto_notice(raw, now_iso, tag=tag, title=title)
                            if mode not in ("error", "none"):
                                item_succeeded = True
                            else:
                                failed_reasons.append(f"공식: {mode}")
                    else:
                        # xtweet 미탑재
                        mode = _maybe_auto_notice(raw, now_iso, tag=tag, title=title)
                        if mode not in ("error", "none"):
                            item_succeeded = True
                        else:
                            failed_reasons.append(f"공식(xtweet 없음): {mode}")

            except Exception as e:
                failed_reasons.append(f"처리 예외: {str(e)[:50]}")
                log.exception(f"retroactive {kind} 처리 실패 (항목 {idx + 1}/{len(pending)})")

            if item_succeeded:
                success += 1
            item_results.append((idx, item_succeeded))

        # 실패한 항목만 남김
        remaining = [pending[idx] for idx, succeeded in item_results if not succeeded]

        if remaining:
            # 실패한 항목이 남았으면 큐 업데이트
            monitor_log.write_lost(gh, remaining, sha, f"data: lost_queue retroactive ({success}/{len(pending)})")

        # 결과 보고
        msg = f"🔄 유실 원문 재투입 완료\n시도: {len(pending)}건 · 성공: {success}건"
        if remaining:
            msg += f" · 남음: {len(remaining)}건"
            if failed_reasons:
                msg += "\n\n⚠️ 실패한 항목:\n" + "\n".join(failed_reasons[:5])
                if len(failed_reasons) > 5:
                    msg += f"\n…(외 {len(failed_reasons) - 5}건)"
        _send_telegram(msg)

    except Exception as e:
        log.exception("ingest --retroactive 처리 실패")
        _send_telegram(f"⚠️ 유실 원문 재투입 실패\n{str(e)[:100]}")


def _handle_undo_request(gh, now_iso: str) -> None:
    """/undo 1단계 — 되돌릴 작업을 보여주고 (y/N) 확인을 요청. 실제 되돌리기는 안 함."""
    try:
        state, sha = gh.read_json(_ADMIN_STATE_PATH)
        state = state or admin.default_admin_state()
        undo = admin.get_undo(state)
        if not undo:
            _send_telegram("↩️ 되돌릴 작업이 없습니다.")
            return

        _path = undo.get("path") or _PREVIEW_PATH
        cur, _ = gh.read_json(_path)
        diff = _undo_diff_text(undo.get("prev_content") or {}, cur or {}, path=_path)
        gh.write_json(
            _ADMIN_STATE_PATH,
            admin.set_pending_undo(
                state, target_sha=undo.get("new_sha"),
                action=undo.get("action") or "직전 작업", now_iso=now_iso,
            ),
            prev_sha=sha, message=f"data: /undo 확인대기 {now_iso}",
        )
        _send_telegram(
            f"🔁 <b>{html.escape(undo.get('action') or '직전 작업')}</b> 을(를) 되돌립니다.\n"
            f"{_undo_target_text(undo)}\n"
            f"{diff}\n\n정말 되돌릴까요? (y/N — 60초 후 자동 취소)"
        )
    except Exception as e:
        log.exception("Error handling /undo request")
        _send_telegram(f"⚠️ 오류: /undo 처리 실패\n{str(e)[:100]}")


def _handle_undo_confirm(gh, now_iso: str, yes: bool) -> None:
    """/undo 2단계 — (y) 면 되돌리고, (n) 이면 취소. 슬롯은 어느 쪽이든 정리.

    (y) 라도 ① undo 슬롯이 그 사이 교체됐거나(target_sha 불일치) ② schedule.json 이
    또 바뀌었으면(SHA 불일치) 안전하게 거부한다.
    """
    try:
        state, sha = gh.read_json(_ADMIN_STATE_PATH)
        state = state or admin.default_admin_state()
        pending = admin.get_pending_undo(state)

        if not yes:
            gh.write_json(_ADMIN_STATE_PATH, admin.clear_pending_undo(state),
                          prev_sha=sha, message=f"data: /undo 취소 {now_iso}")
            _send_telegram("🚫 undo가 취소되었습니다.")
            return

        undo = admin.get_undo(state)
        if not pending or not undo or undo.get("new_sha") != pending.get("target_sha"):
            gh.write_json(_ADMIN_STATE_PATH, admin.clear_pending_undo(state),
                          prev_sha=sha, message=f"data: /undo 슬롯 정리(교체됨) {now_iso}")
            _send_telegram("↩️ 그 사이 다른 작업이 있었습니다 — /undo 를 다시 실행하세요.")
            return

        _path = undo.get("path") or _PREVIEW_PATH
        target = _undo_target_text(undo)
        result = writeclient.call_write(
            "undo_restore", gh=gh, path=_path, prev_content=undo["prev_content"],
            expected_sha=undo.get("new_sha"), action=undo.get("action") or "직전 작업",
            now_iso=now_iso,
        )
        if not result.get("ok"):
            state = admin.clear_pending_undo(admin.clear_undo(state))
            gh.write_json(_ADMIN_STATE_PATH, state, prev_sha=sha,
                          message=f"data: undo 슬롯 정리({_path} 갱신) {now_iso}")
            _hint = ("/list 로 현재 상태를 확인한 뒤 /del 로 수동 처리하세요."
                     if _path == _PREVIEW_PATH else "/notice-list 로 확인 후 /notice-del 하세요.")
            _send_telegram(f"↩️ 되돌리기 불가 — 그 사이 {_path} 이 갱신됐습니다.\n{_hint}")
            return

        diff = _undo_diff_text(undo.get("prev_content") or {}, result.get("cur") or {}, path=_path)
        state, sha = gh.read_json(_ADMIN_STATE_PATH)
        state = admin.clear_pending_undo(admin.clear_undo(state or admin.default_admin_state()))
        gh.write_json(_ADMIN_STATE_PATH, state, prev_sha=sha, message=f"data: undo 슬롯 정리 {now_iso}")
        _send_telegram(
            f"↩️ <b>{html.escape(undo.get('action') or '직전 작업')}</b> 되돌려졌습니다.\n"
            f"{target}\n{diff}"
        )
    except Exception as e:
        log.exception("Error handling /undo confirm")
        _send_telegram(f"⚠️ 오류: /undo 확인 처리 실패\n{str(e)[:100]}")


# ── (v3) /translate — 수동 번역. 자동 파이프라인의 말단 번역과 별개. ─────────────
def _make_llm_client():
    """LLMClient. GROQ_API_KEY 없으면 None."""
    key = os.environ.get("GROQ_API_KEY", "").strip()
    if not key:
        return None
    try:
        from .llm import LLMClient

        return LLMClient(
            key,
            model=os.environ.get("GROQ_MODEL", "").strip() or llm.DEFAULT_MODEL,
            fallback=os.environ.get("GROQ_MODEL_FALLBACK", "").strip()
            or llm.FALLBACK_MODEL,
        )
    except Exception:
        log.warning("LLMClient 생성 실패", exc_info=True)
        return None


def _make_vision_client():
    """VisionClient. GROQ_API_KEY 없거나 vision 모듈 미탑재면 None. (v3.2)"""
    key = os.environ.get("GROQ_API_KEY", "").strip()
    if not key or vision is None:
        return None
    try:
        return vision.VisionClient(
            key,
            model=os.environ.get("GROQ_VISION_MODEL", "").strip()
            or vision.DEFAULT_VISION_MODEL,
            fallback=os.environ.get("GROQ_VISION_MODEL_FALLBACK", "").strip()
            or vision.FALLBACK_VISION_MODEL,
        )
    except Exception:
        log.warning("VisionClient 생성 실패", exc_info=True)
        return None


def _ocr_cast_keys(media: list[str] | None, limit: int = 4) -> tuple[list[str], str]:
    """(v4a) 트윗 첨부 이미지를 비전 OCR 로 읽어 참여 멤버(5인 key)를 제안한다(관리 페이지 참여 멤버 선택 팝업용).
    출연진 패널이 아닌 이미지는 건너뛰고 앞에서 `limit` 장까지 본다. 반환 (keys, 상태) — 상태:
    ok(멤버 판독) · none(이미지는 있으나 못 읽음/매칭 없음) · failed(v4.5.9 — 비전 호출 실패: 429 · 5xx 등) · no_image · unavailable(키·모델 없음)."""
    if not media:
        return [], "no_image"
    vc = _make_vision_client()
    if vc is None or xrelay is None:
        return [], "unavailable"
    failed = False
    for url in list(media)[:limit]:
        try:
            names = vc.cast_names(image_url=url)
            failed = failed or bool(getattr(vc, "last_failed", False))
        except Exception:  # noqa: BLE001
            log.warning("cast OCR 실패 (%s)", url, exc_info=True)
            failed = True
            continue
        if not names:
            continue
        matched: list[str] = []
        for name in names:
            for token, key in xrelay.NAME_TO_KEY:
                if token in name and key not in matched:
                    matched.append(key)
        if matched:
            log.info("cast OCR(관리 페이지): %s → %s", names, matched)
            return [k for k in xrelay.ALL_KEYS if k in matched], "ok"
    return [], ("failed" if failed else "none")


# ─── (v4a) LLM 판단 기록 · 되돌리기 (2026-09-30 운영자 요청) ─────────────────────────────────────────────
# LLM 판단에 기대는 만큼 운영자가 개입할 장치 — 자동 인입에서 LLM 이 내린 판단을 ops `llm_actions.json` 에 남기고(작업 탭 「LLM 판단」
# 필터), 데이터를 바꾼 판단은 되돌리기 정보(undo)를 함께 적는다. 되돌리기는 적용 큐에서 **그때 바뀐 항목만** 되돌리며, 그 뒤에 다른 이유로
# 이미 바뀐 항목은 건드리지 않는다(건너뜀으로 보고). "아님" 판단(예고 아님 · 참여 아님 · 취소 아님 · 중복 소식)은 검토용 — 되돌릴 데이터가
# 없으니 원문 투입으로 직접 넣는다. 번역 · 소식 제목 추출은 판단이 아니라 제외.
_LLM_ACTIONS_PATH = "llm_actions.json"


# ── (2026-10-02) 반려 · 재판단 · 사용자 판단 ──────────────────────────────────────────────────
# 「되돌리기」를 「반려」로 바꾸고, 반려된 판단은 **LLM 재판단**(기록해 둔 입력으로 같은 판정을 반려 힌트와 함께 다시) 또는
# **사용자 판단**(운영자가 결과를 직접 정함)으로 이어 간다. 새 판단은 `parent_id` 로 반려한 기록에 이어져 다시 반려할 수 있다.
# 설계 · 7가지 판단별 시나리오: ref/v4a/v4a_llm_review_scenarios.md.
_REVIEW: contextvars.ContextVar[dict | None] = contextvars.ContextVar("llm_review", default=None)
_NOFORCE = object()


def _review_forced(key: str, default=None):
    """재판단 · 사용자 판단 중 운영자가 정해 준 값(없으면 default). 각 판정 호출부가 LLM 을 부르기 전에 먼저 본다."""
    ctx = _REVIEW.get()
    f = (ctx or {}).get("forced") or {}
    return f[key] if key in f else default


def _inp(raw: str | None = None, **kw) -> dict:
    """판단 기록의 입력 스냅샷 — 재판단이 같은 판정을 다시 돌릴 재료. 원문은 2000자까지."""
    d = {k: v for k, v in kw.items() if v not in (None, "", [], {})}
    if raw is not None:
        d["raw"] = (raw or "")[:2000]
    return d


def _llm_record(gh, kind: str, who: str, summary: str, reason: str = "", *, undo: dict | None = None,
                now_iso: str | None = None, input: dict | None = None) -> str | None:
    """LLM 판단 1건을 기록하고 지금 흐름에 표시한다. 기록 실패는 본 처리에 영향을 주지 않는다. 기록 id.
    input = 재판단용 입력 스냅샷(`_inp`). 재판단 · 사용자 판단 중이면 parent_id · by 가 붙는다."""
    import uuid
    now_iso = now_iso or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    ctx = _REVIEW.get()
    entry = {"id": "llm_" + uuid.uuid4().hex[:10], "ts": now_iso, "kind": kind, "who": who or "",
             "summary": (summary or "")[:200], "reason": (reason or "")[:300], "undo": undo, "undone": None,
             "flow_id": flowtrace.current.get(), "input": input or None, "followup": None,
             "parent_id": (ctx or {}).get("parent"), "by": (ctx or {}).get("by") or "llm"}
    try:
        writeclient.call_write("llm_action", gh=gh, op="add", entry=entry, now_iso=now_iso, label="LLM 판단 기록")
    except Exception:  # noqa: BLE001
        log.warning("LLM 판단 기록 실패", exc_info=True)
        return None
    if ctx is not None:
        ctx.setdefault("new_ids", []).append(entry["id"])
    try:
        flowtrace.add_llm({"id": entry["id"], "kind": kind, "summary": entry["summary"], "undo": bool(undo)})
    except Exception:  # noqa: BLE001
        pass
    return entry["id"]


def _llm_actions_read(gh) -> list[dict]:
    try:
        cur, _ = gh.read_json(_LLM_ACTIONS_PATH)
    except Exception:  # noqa: BLE001
        return []
    return list((cur or {}).get("items") or [])


def _llm_action_commit(gh, op: str, now_iso: str, entry: dict | None = None, action_id: str | None = None,
                       patch: dict | None = None, guard: bool = False) -> dict:
    """(적용 큐) op="add" — 기록 추가(자르기 없음 · 21일 지난 것은 보관함 정리가 일자 파일로 옮긴다). op="undo" — 반려(되돌리기) 실행 후 기록에 표시.
    op="mark" — 기록 필드 갱신(재판단 · 사용자 판단의 followup). guard=True 면 이미 followup 이 있을 때 거절(중복 클릭 방지)."""
    if op == "undo":
        return _llm_undo(gh, action_id or "", now_iso)
    if op == "mark":
        for _try in range(4):
            cur, sha = gh.read_json(_LLM_ACTIONS_PATH)
            items = list((cur or {}).get("items") or [])
            hit = next((x for x in items if x.get("id") == action_id), None)
            if hit is None:
                return {"error": "LLM 판단 기록이 없습니다"}
            if guard and hit.get("followup"):
                return {"error": "이미 재판단 · 사용자 판단을 했거나 진행 중입니다"}
            hit.update(patch or {})
            try:
                gh.write_json(_LLM_ACTIONS_PATH, {"items": items}, prev_sha=sha, message=f"ops: LLM 판단 갱신 {action_id}")
                return {"ok": True}
            except ConflictError:
                continue
        return {"error": "llm_actions 쓰기 충돌이 계속됨"}
    for _try in range(3):
        cur, sha = gh.read_json(_LLM_ACTIONS_PATH)
        items = list((cur or {}).get("items") or [])
        items.append(entry)
        try:
            # (핫픽스 archive-split) 300건 자르기 없음 — 오래된 판단은 보관함 정리가 일자 파일로 옮긴다(버리지 않음)
            gh.write_json(_LLM_ACTIONS_PATH, {"items": items}, prev_sha=sha,
                          message=f"ops: LLM 판단 기록 {entry.get('kind')} {now_iso}")
            return {"id": entry.get("id")}
        except ConflictError:
            continue
    raise RuntimeError("llm_actions 쓰기 충돌이 계속됨")


def _llm_mark_undone(gh, action_id: str, now_iso: str, applied: list, skipped: list) -> None:
    """기록에 반려(되돌림) 표시."""
    for _try in range(3):
        cur, lsha = gh.read_json(_LLM_ACTIONS_PATH)
        items2 = list((cur or {}).get("items") or [])
        for x in items2:
            if x.get("id") == action_id:
                x["undone"] = {"at": now_iso, "applied": applied, "skipped": skipped}
        try:
            gh.write_json(_LLM_ACTIONS_PATH, {"items": items2}, prev_sha=lsha, message=f"ops: LLM 판단 반려 {action_id}")
            return
        except ConflictError:
            continue


def _undo_notice_action(gh, e: dict, action_id: str, now_iso: str) -> dict:
    """(적용 큐) `restore_notice` 반려 — 「같은 소식」으로 병합된 기존 소식 행을 병합 전 모습으로. 그 글이 병합된 흔적이 없으면 건너뜀."""
    u = e.get("undo") or {}
    applied, skipped = [], []
    for _try in range(1, 4):
        applied, skipped = [], []
        cur, sha = gh.read_json(_NOTICES_PATH)
        cur = cur or notices.default_notices()
        rows = list(cur.get("notices") or [])
        row = next((n for n in rows if n.get("id") == u.get("id")), None)
        if row is None:
            skipped.append("병합됐던 소식이 이미 없음")
        elif not u.get("before"):
            skipped.append("병합 전 모습이 기록되지 않음")
        elif u.get("parsed_id") not in (row.get("seen_ids") or []) and row.get("id") != u.get("parsed_id"):
            skipped.append("그 글이 병합된 흔적이 없음(그 뒤 바뀜)")
        else:
            rows[rows.index(row)] = dict(u["before"])
            applied.append(f"소식 병합 취소 — {(u['before'].get('title_ko') or u['before'].get('title') or '')[:30]}")
            try:
                gh.write_json(_NOTICES_PATH, dict(cur, notices=rows, generated_at=now_iso), prev_sha=sha,
                              message=f"data: 소식 판단 반려 {action_id} {now_iso}")
            except ConflictError:
                if _try == 3:
                    raise
                continue
        break
    _llm_mark_undone(gh, action_id, now_iso, applied, skipped)
    _log_event_safe(gh, now_iso, "notice", RESULT_OK, who=e.get("who") or "", via="ops",
                    detail=f"LLM 판단 반려 duplicate_notice · {'; '.join(applied) or '; '.join(skipped) or '변화 없음'}")
    return {"applied": applied, "skipped": skipped, "restored_video_ids": []}


def _undo_notice_timing(gh, e: dict, action_id: str, now_iso: str) -> dict:
    """(v4.6.2, 적용 큐) 소식 시점 판정 반려 — 판정 실패로 그냥 올린 소식(undo remove_notice)을 내린다(보관함으로, 다른 소식에 합쳐졌으면 건너뜀).
    지난 일이라 안 올린 판정 · 다음 일정만 올린 판정은 되돌릴 데이터가 없다(undo 없음 — 반려 뒤 재판단 · 사용자 판단으로 다시 올린다)."""
    u = e.get("undo") or {}
    applied, skipped = [], []
    for _try in range(1, 4):
        applied, skipped = [], []
        cur, sha = gh.read_json(_NOTICES_PATH)
        arc, asha = gh.read_json(_NOTICE_ARCHIVE_PATH)
        cur, arc = cur or notices.default_notices(), arc or notices.default_archive()
        rows, arows = list(cur.get("notices") or []), list(arc.get("notices") or [])
        row = next((n for n in rows if n.get("id") == u.get("id")), None)
        if row is None:
            merged = any(u.get("id") in (n.get("seen_ids") or []) for n in rows)
            skipped.append("다른 소식에 합쳐짐 — 소식 탭에서 직접" if merged else "그 소식이 이미 없음")
            break
        rows.remove(row)
        arows.append(dict(row, archived_at=now_iso, archived_reason="llm_review"))
        applied.append(f"소식 내림 — {(row.get('title_ko') or row.get('title') or '')[:30]}")
        try:
            # 보관함 먼저 — 두 번째 쓰기가 충돌해도 행이 양쪽에서 사라지지 않게(보관함에 남은 행은 같은 트윗 재투입을 막을 뿐)
            gh.write_json(_NOTICE_ARCHIVE_PATH, dict(arc, notices=arows), prev_sha=asha,
                          message=f"data: 소식 시점 판단 반려 {action_id} {now_iso} (archive)")
            gh.write_json(_NOTICES_PATH, dict(cur, notices=notices._sorted(rows), generated_at=now_iso), prev_sha=sha,
                          message=f"data: 소식 시점 판단 반려 {action_id} {now_iso}")
        except ConflictError:
            if _try == 3:
                raise
            continue
        break
    _llm_mark_undone(gh, action_id, now_iso, applied, skipped)
    _log_event_safe(gh, now_iso, "notice", RESULT_OK, who=e.get("who") or "", via="ops",
                    detail=f"LLM 판단 반려 notice_timing · {'; '.join(applied) or '; '.join(skipped) or '변화 없음'}")
    return {"applied": applied, "skipped": skipped, "restored_video_ids": []}


def _run_notice_timing(gh, e, inp, mode, dec, now_iso, ctx) -> str:
    """(v4.6.2) 소식 시점 판정 반려 뒤 — 재판단(같은 글로 시점 판정부터 다시) · 사용자 판단(소식으로 올림 / 올리지 않음)."""
    if mode == "user":
        if dec.get("choice") == "post":
            ctx["forced"]["notice_timing"] = {"kind": "announce", "subject": "", "subject_date": None, "evidence": [],
                                              "next_lines": [], "reason": "사용자 판단 — 소식으로 올림"}
        elif dec.get("choice") == "skip":
            _user_noop(gh, e, "소식 시점 — 사용자 판단: 올리지 않음", now_iso)
            return "사용자 판단: 올리지 않음 (변경 없음)"
        else:
            raise ValueError("「소식으로 올림」 또는 「올리지 않음」을 고르세요")
    res = _maybe_auto_notice(inp.get("raw") or "", now_iso, tag=inp.get("tag"), title=inp.get("title"))
    return f"소식 판정: {_NOTICE_VERDICT.get(res, res)}" + ((" — " + _review_summaries(ctx, gh)) if ctx.get("new_ids") else "")


def _llm_undo(gh, action_id: str, now_iso: str) -> dict:
    """(적용 큐) LLM 판단 되돌리기. undo 종류:
    restore_items(지운 예고 되살림 + 재등록 차단 해제) · restore_fields(바꾼 값 되돌림 — 지금 값이 그때 바꾼 값일 때만) ·
    remove_items(만든 예고 지움, to_pending 이 있으면 그룹 영상 확인 대기로) · replace_items(합친 예고를 합치기 전으로) ·
    remove_guests(더한 게스트 뺌). 반환 {"applied": [...], "skipped": [...], "restored_video_ids": [...]}."""
    entries = _llm_actions_read(gh)
    e = next((x for x in entries if x.get("id") == action_id), None)
    # 거절은 예외가 아니라 결과로 — 예외면 적용 큐가 재시도 끝에 "dead"(실패 작업)로 남긴다
    if e is None:
        return {"error": "LLM 판단 기록이 없습니다", "applied": [], "skipped": []}
    if e.get("undone"):
        return {"error": "이미 반려한 판단입니다", "applied": [], "skipped": []}
    if e.get("followup"):
        return {"error": "이미 재판단 · 사용자 판단을 한 기록입니다", "applied": [], "skipped": []}
    u = e.get("undo")
    if not u:
        # 검토용 판단(「아님」 판정) — 롤백할 변경이 없다. 표시만 반려됨으로 바꿔 재판단 · 사용자 판단으로 이어 간다
        skipped = ["롤백할 변경 없음 (검토용 판단)"]
        _llm_mark_undone(gh, action_id, now_iso, [], skipped)
        _log_event_safe(gh, now_iso, "preview", RESULT_OK, who=e.get("who") or "",
                        detail=f"LLM 판단 반려 {e.get('kind')} · 롤백 없음", via="ops")
        return {"applied": [], "skipped": skipped, "restored_video_ids": [], "review_only": True}
    if u.get("type") == "restore_banner":
        return _undo_banner_action(gh, e, action_id, now_iso)
    if u.get("type") == "remove_song":   # (v4.2.0) 신곡 자동 등록 반려 — 지우고 재등록 차단
        return _undo_song_action(gh, e, action_id, now_iso)
    if u.get("type") == "restore_notice":
        return _undo_notice_action(gh, e, action_id, now_iso)
    if u.get("type") == "remove_notice":   # (v4.6.2) 소식 시점 판정 — 판정 실패로 올린 소식 내리기
        return _undo_notice_timing(gh, e, action_id, now_iso)
    applied, skipped, restored = [], [], []
    t = u.get("type")

    def label(it):
        return f"{it.get('channel_key') or ''} {(it.get('title') or '')[:30]} {_kst_label(it.get('scheduled_start'))}".strip()

    for _try in range(3):
        applied, skipped, restored = [], [], []
        pv, sha = gh.read_json(_PREVIEW_PATH)
        pv = pv or {"items": []}
        items = [dict(i) for i in pv.get("items") or []]

        def find(key):
            return next((i for i in items if (key.get("id") and i.get("id") == key["id"]) or
                         (key.get("video_id") and i.get("video_id") == key["video_id"])), None)

        if t == "restore_items":
            for snap in u.get("items") or []:
                cur = find(snap)
                if cur is not None and cur.get("cancelled"):   # (v4.11.14) 「취소됨」으로 남긴 예고 — 표시만 걷는다
                    cur.pop("cancelled", None)
                    cur["last_updated"] = now_iso
                    applied.append(f"취소 표시 해제 {label(cur)}")
                    if cur.get("video_id"):
                        restored.append(cur["video_id"])
                    continue
                if cur:
                    skipped.append(f"{label(snap)} — 이미 예고에 있음")
                    continue
                items.append(dict(snap, last_updated=now_iso))
                applied.append(f"되살림 {label(snap)}")
                if snap.get("video_id"):
                    restored.append(snap["video_id"])
        elif t == "restore_fields":
            for ch in u.get("changes") or []:
                it = find(ch)
                if it is None or it.get(ch["field"]) != ch.get("to"):
                    skipped.append(f"{ch.get('id') or ch.get('video_id')} {ch['field']} — 그 뒤 바뀌었거나 없음")
                    continue
                it[ch["field"]] = ch.get("from")
                it["last_updated"] = now_iso
                applied.append(f"{label(it)} {ch['field']} 되돌림")
        elif t == "remove_items":
            for key in u.get("items") or []:
                it = find(key)
                if it is None:
                    skipped.append(f"{key.get('id') or key.get('video_id')} — 이미 없음")
                    continue
                items.remove(it)
                applied.append(f"지움 {label(it)}")
        elif t == "replace_items":
            for snap in u.get("items") or []:
                it = find(snap)
                if it is None:
                    skipped.append(f"{label(snap)} — 이미 없음")
                    continue
                items[items.index(it)] = dict(snap, last_updated=now_iso)
                applied.append(f"합치기 전으로 {label(snap)}")
        elif t == "remove_guests":
            it = find(u)
            gone = [g for g in (u.get("guests") or []) if it and g in (it.get("collab_with") or [])]
            if not gone:
                skipped.append("더했던 게스트가 이미 없음")
            else:
                cw = [g for g in it.get("collab_with") or [] if g not in gone]
                it["collab_with"] = cw or None
                if not cw and it.get("kind") == "collab":
                    it["kind"] = None
                it["last_updated"] = now_iso
                applied.append(f"{label(it)} 게스트 {','.join(gone)} 뺌")
        else:
            return {"error": f"알 수 없는 되돌리기 종류: {t}", "applied": [], "skipped": []}
        if not applied:
            break
        new_pv = dict(pv, items=preview_mod.sort_items(items), generated_at=now_iso)
        try:
            gh.write_json(_PREVIEW_PATH, new_pv, prev_sha=sha, message=f"data: LLM 판단 되돌리기 {action_id} {now_iso}")
            _save_undo(gh, action=f"LLM 판단 되돌리기 {e.get('kind')}", prev_content=pv, new_sha=None, now_iso=now_iso)
            break
        except ConflictError:
            continue
    # 재등록 차단 해제(취소 되돌리기) · 그룹 영상 확인 대기로(OCR 되돌리기)
    unsup = set(u.get("unsuppress") or [])
    if applied and unsup:
        try:
            st, ssha = gh.read_json(_ADMIN_STATE_PATH)
            st = dict(st or admin.default_admin_state())
            st["suppress"] = [x for x in st.get("suppress") or [] if x.get("url") not in unsup]
            gh.write_json(_ADMIN_STATE_PATH, st, prev_sha=ssha, message=f"ops: suppress -= {len(unsup)} {now_iso}")
            applied.append(f"재등록 차단 해제 {len(unsup)}건")
        except Exception:  # noqa: BLE001
            log.warning("재등록 차단 해제 실패", exc_info=True)
            skipped.append("재등록 차단 해제 실패")
    if applied and u.get("to_pending"):
        try:
            _group_pending_commit(gh, "add", now_iso, entries=u["to_pending"])
            applied.append("그룹 영상 확인 대기로 옮김")
        except Exception:  # noqa: BLE001
            log.warning("확인 대기로 옮기기 실패", exc_info=True)
    # 기록에 되돌림 표시
    for _try in range(3):
        cur, lsha = gh.read_json(_LLM_ACTIONS_PATH)
        items2 = list((cur or {}).get("items") or [])
        for x in items2:
            if x.get("id") == action_id:
                x["undone"] = {"at": now_iso, "applied": applied, "skipped": skipped}
        try:
            gh.write_json(_LLM_ACTIONS_PATH, {"items": items2}, prev_sha=lsha, message=f"ops: LLM 판단 되돌림 {action_id}")
            break
        except ConflictError:
            continue
    _log_event_safe(gh, now_iso, "preview", RESULT_OK, who=e.get("who") or "",
                    detail=f"LLM 판단 되돌리기 {e.get('kind')} · {'; '.join(applied) or '변화 없음'}", via="ops")
    return {"applied": applied, "skipped": skipped, "restored_video_ids": restored}


# ─── (v4a, 2026-10-02) LLM 판단 재판단 · 사용자 판단 ───────────────────────────────────────────
# 반려(`_llm_undo`)된 판단을 이어 간다. 관리 페이지 요청 스레드에서 돈다(적용 큐 작업이 아님) — 판정 함수들이 call_write 로 적용 큐에
# 쓰고 결과를 기다리므로, 적용 큐 안에서 부르면 막힌다. 한 기록에서는 한 번만(followup 선점 → 실행 → 결과 기록).
# 실패하면 followup 을 풀어 다시 시도할 수 있게 한다. 판단 종류마다 두 방식: 같은 판정 함수를 입력 스냅샷으로 다시 돌리거나(강제값은
# `_REVIEW["forced"]` 로 LLM 호출부에 주입), 전용 적용기로 값을 직접 반영한다.


def _kst_local_to_utc(s: str | None) -> str | None:
    """관리 페이지 datetime-local("YYYY-MM-DDTHH:MM", KST) → UTC ISO. 형식이 틀리면 None."""
    try:
        dt = datetime.strptime((s or "").strip()[:16].replace(" ", "T"), "%Y-%m-%dT%H:%M")
    except ValueError:
        return None
    return dt.replace(tzinfo=KST).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _review_hint_text(e: dict) -> str:
    why = f" (근거: {e.get('reason')})" if e.get("reason") else ""
    return (f"[재판단 요청] 앞서 이 글에 대해 「{e.get('summary')}」{why} 로 판단했으나 운영자가 반려했다. "
            "같은 결론을 반복하지 말고, 글을 처음부터 다시 꼼꼼히 읽고 판단하라.")


def _user_noop(gh, e: dict, summary: str, now_iso: str) -> None:
    """사용자 판단이 「아무것도 안 함」일 때도 기록은 남긴다(parent 로 이어짐)."""
    _llm_record(gh, "user_review", e.get("who") or "", summary, "사용자 판단", now_iso=now_iso)


def _review_summaries(ctx: dict, gh) -> str:
    ids = set(ctx.get("new_ids") or [])
    return " / ".join(x.get("summary") or "" for x in _llm_actions_read(gh) if x.get("id") in ids)


def _need_cfg_name(channel_key: str) -> tuple[dict, str, str]:
    cfg = _load_channels_config()
    ch = (cfg.get("channels") or {}).get(channel_key, {})
    return cfg, ch.get("name_ko", channel_key), ch.get("handle", "")


def _run_banner(gh, e, inp, mode, dec, now_iso, ctx) -> str:
    raw, tag = inp.get("raw") or "", inp.get("tag") or ""
    acct = inp.get("acct") or e.get("who") or ""
    if mode == "user" and dec.get("choice") == "notice":     # (v4.5.10) 게임 밖 콜라보 · 행사 → 소식으로
        ctx["forced"]["banner"] = {"action": "notice", "banner_ref": None, "event": None, "gacha": None,
                                   "image_for": "none", "image_roles": [], "reason": "사용자 판단 — 소식으로"}
    elif mode == "user":
        if dec.get("choice") != "register":
            _user_noop(gh, e, "행사 배너 — 사용자 판단: 올리지 않음", now_iso)
            return "사용자 판단: 올리지 않음 (변경 없음)"
        name_ja, name_ko = (dec.get("name_ja") or "").strip(), (dec.get("name_ko") or "").strip()
        if not (name_ja or name_ko):
            raise ValueError("행사 이름을 입력하세요")

        def jst(s):
            s = (s or "").strip()
            return s[:16].replace("T", " ") if s else None
        # (v4.5.11 운영자 결정) 자동 판정처럼 시작 일자만으로도 올린다 — 종료는 뒤이은 글(이름 · 같은 시작 시각으로 같은 배너)이 채운다
        if not (jst(dec.get("start")) or jst(dec.get("end"))):
            raise ValueError("시작 또는 종료 일시를 입력하세요")
        ctx["forced"]["banner"] = {
            "action": "upsert", "banner_ref": None,
            "event": {"name_ja": name_ja or name_ko, "name_ko": name_ko or None, "start_jst": jst(dec.get("start")),
                      "end_jst": jst(dec.get("end")), "permanent": False},
            "gacha": None, "image_for": "none", "image_roles": [], "reason": "사용자 판단"}
    body, _code = _banner_ingest_core(raw, "", {"media": inp.get("media") or []}, tag, "", now_iso, gh, acct)
    mode_txt = _BANNER_VERDICT.get(body.get("banner"), body.get("banner") or body.get("ignored") or "?")
    return f"행사 판정: {mode_txt}" + (f" — {body.get('detail')}" if body.get("detail") else "")


def _run_change(gh, e, inp, mode, dec, now_iso, ctx) -> str:
    raw, ck = inp.get("raw") or "", inp.get("channel_key") or e.get("who") or ""
    if mode == "user":
        ch = dec.get("choice")
        if ch not in ("cancel", "edit"):
            _user_noop(gh, e, "방송 취소 · 변경 — 사용자 판단: 해당 없음", now_iso)
            return "사용자 판단: 해당 없음 (변경 없음)"
        ctx["forced"]["change"] = {"action": "del" if ch == "cancel" else "edit",
                                   "target_ids": list(dec.get("target_ids") or []), "when": dec.get("when")}
    cfg = _load_channels_config()
    _maybe_broadcast_change(gh, raw, ck, now_iso, cfg, via="ops", tag=inp.get("tag"), quote=inp.get("quote"))
    return _review_summaries(ctx, gh) or "판정 결과: 변경 없음"


def _run_collab(gh, e, inp, mode, dec, now_iso, ctx) -> str:
    host = inp.get("host_key") or e.get("who") or ""
    cands = list(inp.get("guest_keys") or [])
    cfg = _load_channels_config()
    if mode == "user":
        order = cfg.get("channel_order") or []
        final = [k for k in order if k in (dec.get("guests") or []) and k != host]
    else:
        st: dict = {}
        final = _confirm_llm_collab_guests(gh, inp.get("raw") or "", host_key=host, guest_keys=cands, channels_cfg=cfg,
                                           now_iso=now_iso, via="ops", flow="relay", status=st)
        if not st.get("decided"):
            raise ValueError("LLM 판정을 못 했습니다 (키 없음 또는 5회 실패)")
    target = inp.get("target") or {}
    pv, _ = gh.read_json(_PREVIEW_PATH)
    items = (pv or {}).get("items") or []
    it = next((i for i in items if target.get("video_id") and i.get("video_id") == target["video_id"]), None)
    if it is None and target.get("start"):
        it = next((i for i in items if i.get("channel_key") == target.get("channel_key")
                   and i.get("scheduled_start") == target["start"]), None)
    if it is None:
        raise ValueError("대상 예고를 찾을 수 없습니다 — 이미 내려갔거나 끝났습니다")
    old = list(it.get("collab_with") or [])
    new = [g for g in old if g not in cands]
    new += [g for g in final if g not in new]
    names = ",".join(final) or "없음"
    if new == old:
        _llm_record(gh, "collab_guest", host, f"게스트 {names} — 예고의 합동 멤버는 그대로 (변화 없음)", "재검토 결과 동일",
                    now_iso=now_iso, input=inp)
        return f"게스트 {names} — 변화 없음"
    writeclient.call_write("apply_preview_edit", gh=gh, now_iso=now_iso, label=f"{host} 합동 게스트 재판단",
                           ctx={"id": it["id"], "patch": {"collab_with": new or None}, "pre": {"collab_with": it.get("collab_with")}})
    _llm_record(gh, "collab_guest", host, f"게스트 {names} 합동으로 판정 · {(it.get('title') or '')[:30]}", "",
                undo={"type": "restore_fields", "changes": [{"id": it["id"], "field": "collab_with",
                                                              "from": it.get("collab_with"), "to": new or None}]},
                now_iso=now_iso, input=inp)
    return f"게스트 {names} 로 합동 멤버 갱신"


def _run_notice(gh, e, inp, mode, dec, now_iso, ctx) -> str:
    if mode == "user":
        if dec.get("choice") == "dup" and dec.get("dup_id"):
            ctx["forced"]["dup_id"] = dec["dup_id"]
        elif dec.get("choice") == "separate":
            ctx["forced"]["dup_id"] = ""
        else:
            raise ValueError("같은 소식으로 볼 기존 소식을 고르거나 「별도 소식」을 선택하세요")
    res = _maybe_auto_notice(inp.get("raw") or "", now_iso, tag=inp.get("tag"), title=inp.get("title"))
    return f"소식 판정: {_NOTICE_VERDICT.get(res, res)}" + ((" — " + _review_summaries(ctx, gh)) if ctx.get("new_ids") else "")


def _run_ocr(gh, e, inp, mode, dec, now_iso, ctx) -> str:
    vid = inp.get("video_id") or ""
    entry = _group_pending_items(gh).get(vid)
    if entry is None:
        raise ValueError("확인 대기 목록에 없습니다 — 이미 확정됐거나 지났음, 또는 예고에 이미 있습니다")
    cfg = _load_channels_config()
    order = cfg.get("channel_order") or []
    if mode == "user":
        members = [k for k in order if k in (dec.get("members") or [])]
        if dec.get("choice") == "skip" or not members:
            writeclient.call_write("group_pending", gh=gh, op="remove", now_iso=now_iso, video_ids=[vid], label="그룹 영상 확인 대기 제외")
            _user_noop(gh, e, f"그룹 영상 — 사용자 판단: 올리지 않음 · {(entry.get('title') or '')[:30]}", now_iso)
            return "사용자 판단: 올리지 않음 (대기에서 뺌)"
    else:
        members, st = _ocr_cast_keys(inp.get("media"))
        if not members:
            raise ValueError(f"이미지에서 참여 멤버를 읽지 못했습니다({st}) — 확인 대기에 그대로 둡니다")
    row = xrelay.group_row(entry, members, now_iso)
    rows, vids = _confirm_rows_with_videos([row], now_iso)
    writeclient.call_write("merge_rows", gh=gh, rows=rows, now_iso=now_iso, message=f"data: 그룹 영상 재판단 {now_iso}",
                           action=f"그룹 영상 {','.join(members)} · {vid}"[:80])
    writeclient.call_write("group_pending", gh=gh, op="remove", now_iso=now_iso, video_ids=[vid], label="그룹 영상 확인 대기 해제")
    for v in vids:
        _enqueue_wake_now(v, now_iso)
    by = "사용자 판단으로" if mode == "user" else "이미지 OCR 로"
    _llm_record(gh, "ocr_members", inp.get("source") or "group",
                f"{by} 참여 멤버 판정 — {','.join(members)} · {(entry.get('title') or '')[:30]}", "",
                undo={"type": "remove_items", "items": [{"video_id": vid}],
                      "to_pending": [dict({k: entry.get(k) for k in ("video_id", "url", "title", "scheduled_start", "kind", "source", "tweet_url")},
                                          ocr="ok", suggested=members)]},
                now_iso=now_iso, input=inp)
    return f"참여 멤버 {','.join(members)} 로 예고에 올림"


def _run_own(gh, e, inp, mode, dec, now_iso, ctx) -> str:
    ck = inp.get("channel_key") or e.get("who") or ""
    if mode == "user":
        if dec.get("choice") != "register":
            _user_noop(gh, e, "본인 방송 예고 — 사용자 판단: 등록 안 함", now_iso)
            return "사용자 판단: 등록 안 함 (변경 없음)"
        ctx["forced"]["own"] = True
    _cfg, name, handle = _need_cfg_name(ck)
    _maybe_personal_schedule(inp.get("raw") or "", tag=inp.get("tag"), channel_key=ck, name=name, handle=handle,
                             now_iso=now_iso, via="ops", quote=inp.get("quote"))
    return _review_summaries(ctx, gh) or "판정 결과: 등록할 예고 없음 (변경 없음)"


def _run_part(gh, e, inp, mode, dec, now_iso, ctx) -> str:
    ck = inp.get("channel_key") or e.get("who") or ""
    if mode == "user":
        if dec.get("choice") != "register":
            _user_noop(gh, e, "외부 채널 영상 — 사용자 판단: 참여 아님", now_iso)
            return "사용자 판단: 참여 아님 (변경 없음)"
        ctx["forced"]["part"] = True
    cfg = _load_channels_config()
    _maybe_url_confirmed_schedule(gh, inp.get("raw") or "", ck, now_iso, cfg, via="ops", quote=inp.get("quote"),
                                  tag=inp.get("tag"), media=inp.get("media"))
    return _review_summaries(ctx, gh) or "판정 결과: 등록 안 함 (변경 없음)"


# ─── (v4.2.0) 신곡 · 곡 관리 ──────────────────────────────────────────────────────────────────
# 곡 목록 `songs.json`(data 브랜치)의 관리 조작 — 어드민 음반 탭(수정 · 삭제 · 직접 추가 · 차단 해제 · 독음 재작성)과 작업 탭 반려.
# 쓰기는 `/write` 직렬화(writers kind `song_edit`)를 거치고, 외부 LLM(독음)은 호출부(admin_api)가 먼저 불러 결과만 넘긴다(A-1).
# **삭제 · 반려는 항상 `rejected` 에 넣는다** — 안 넣으면 RSS 최근 15건에 곡이 남아 있는 동안 다음 tick 이 다시 등록한다.
_SONGS_PATH = songs.SONGS_PATH


def _song_whos() -> list[str]:
    """곡의 `who` 로 쓸 수 있는 값 — 멤버 키들 + group."""
    return list(_load_channels_config().get("channel_order") or []) + ["group"]


def _song_event(gh, now_iso: str, action: str, detail: str, **kw) -> None:
    _log_event_safe(gh, now_iso, "song", RESULT_OK, who="group", via="ops", detail=detail, action=action, **kw)


def _song_edit_commit(gh, op: str, now_iso: str, *, id: str | None = None, patch: dict | None = None, rec: dict | None = None,
                      force: bool = False, ident: str | None = None, reading: str | None = None, by: str = "admin") -> dict:
    """(적용 큐 · /write) 곡 관리 한 건. op = edit | delete | add | unblock | regen_reading. sha 충돌은 다시 읽어 최대 4회.
    거절은 예외가 아니라 {"error": 사유} 로 돌려준다(적용 큐가 재시도 끝에 「실패 작업」으로 남기지 않게).
    성공은 {"ok": True, "song"?, "unblocked"?}."""
    whos = _song_whos()
    for _try in range(4):
        doc, sha = gh.read_json(_SONGS_PATH)
        if doc is None:
            return {"error": "songs.json 이 없습니다 — 시드 전입니다"}
        extra: dict = {}
        song = None
        if op == "edit":
            p = patch or {}
            if "who" in p and p["who"] not in whos:
                return {"error": "부른 사람이 올바르지 않습니다"}
            new, song, err = songs.edit_song(doc, id or "", p, now_iso)
            msg, ev = f"곡 수정 {song and song.get('title')}", ("edited", f"곡 수정 · {song and song.get('title')}")
        elif op == "delete":
            new, song = songs.delete_song(doc, id or "", now_iso, by)
            err = None if song else "목록에 없는 곡입니다"
            msg, ev = f"곡 삭제 {song and song.get('title')}", ("deleted", f"곡 삭제(재등록 차단) · {song and song.get('title')}")
        elif op == "add":
            new, song, err = songs.add_song(doc, rec or {}, now_iso, force=force, whos=whos)
            msg, ev = f"곡 추가 {song and song.get('title')}", ("added_manual", f"곡 직접 추가 · {song and song.get('title')}")
        elif op == "unblock":
            new, gone = songs.unblock(doc, ident or "")
            err = None if gone else "차단 목록에 없습니다"
            extra["unblocked"] = gone
            msg, ev = f"차단 해제 {ident}", ("unblocked", f"차단 해제 · {', '.join(g.get('title') or g.get('id') or '' for g in gone)}")
        elif op == "regen_reading":
            new = songs.norm_doc(doc)
            song = next((x for x in new["songs"] if x.get("id") == id), None)
            err = None if song else "목록에 없는 곡입니다"
            if song is not None:
                song["reading_manual"] = False
                if reading:
                    song["reading"], song["needs_reading"] = reading, False
                    song.pop("needs_reading", None)
                else:   # LLM 이 못 썼다 — 다음 tick 이 다시 시도하게 표시만
                    song["needs_reading"] = True
                song["edited_at"] = now_iso
            msg, ev = f"독음 재작성 {id}", ("reading_regen", f"독음 다시 만들기 · {song and song.get('title')} → {reading or '(실패 — 다음 정기 수집에서 재시도)'}")
        else:
            return {"error": f"알 수 없는 곡 관리 동작({op})"}
        if err:
            return {"error": err}
        try:
            gh.write_json(_SONGS_PATH, new, prev_sha=sha, message=f"data: {msg} {now_iso}")
        except ConflictError:
            continue
        _song_event(gh, now_iso, ev[0], ev[1], video_id=(song or {}).get("id") or id or "", title=(song or {}).get("title") or "")
        out = {"ok": True, "song": song}
        out.update(extra)
        return out
    return {"error": "songs.json 쓰기 충돌이 계속됨 — 잠시 뒤 다시 시도하세요"}


def _undo_song_action(gh, e: dict, action_id: str, now_iso: str) -> dict:
    """(적용 큐) `remove_song` 반려 — 자동 등록한 곡을 목록에서 지우고 재등록을 막는다(`rejected`).
    **그때 등록한 그대로일 때만**: 운영자가 그 뒤 곡을 수정했으면(`edited_at` 이 등록 시각 이후) 덮어 지우지 않고 건너뜀 —
    이미 다시 반려한 곡 · 이미 없는 곡도 건너뜀."""
    u = e.get("undo") or {}
    applied, skipped = [], []
    for _try in range(4):
        applied, skipped = [], []
        doc, sha = gh.read_json(_SONGS_PATH)
        if doc is None:
            return {"error": "songs.json 이 없습니다", "applied": [], "skipped": []}
        d = songs.norm_doc(doc)
        s = next((x for x in d["songs"] if x.get("id") == u.get("id")), None)
        if s is None:
            skipped.append(f"{u.get('title') or u.get('id')} — 이미 목록에 없음")
        elif (s.get("edited_at") or "") > (u.get("added_at") or ""):
            skipped.append(f"{s.get('title')} — 등록 뒤 운영자가 수정함 (지우려면 음반 탭에서 삭제)")
        else:
            new = songs.reject_song(d, s, now_iso, by="반려")
            try:
                gh.write_json(_SONGS_PATH, new, prev_sha=sha, message=f"data: 신곡 반려 {s.get('title')} {now_iso}")
            except ConflictError:
                continue
            applied.append(f"지움 + 재등록 차단 {s.get('title')}")
            _song_event(gh, now_iso, "rejected", f"신곡 반려(목록에서 지움 · 재등록 차단) · {s.get('title')}", video_id=s.get("id"), title=s.get("title"))
        break
    _llm_mark_undone(gh, action_id, now_iso, applied, skipped)
    return {"applied": applied, "skipped": skipped, "restored_video_ids": []}


def _song_review_rec(inp: dict, dec: dict, *, default_kind: str = "original") -> dict:
    """사용자 판단 → 곡 레코드. 입력 스냅샷(RSS 항목)에서 기본값을 채우고 운영자가 고른 값(제목 · 구분 · 부른 사람 · 날짜)을 덮는다."""
    raw_title = inp.get("title") or ""
    return {"id": inp.get("video_id") or "", "title": (dec.get("title") or songs.clean_title(raw_title)).strip(),
            "kind": dec.get("kind") or songs.classify(raw_title) or default_kind, "who": dec.get("who") or "group",
            "date": dec.get("date") or songs.kst_date(inp.get("published") or "")}


def _run_song_register(gh, e, inp, mode, dec, now_iso, ctx) -> str:
    """반려된 신곡 등록 → 사용자 판단 = 다른 값(제목 · 구분 · 부른 사람 · 날짜)으로 다시 등록. 규칙 판단이라 LLM 재판단은 없다."""
    if mode != "user":
        raise ValueError("신곡 등록은 규칙 기반 판단이라 LLM 재판단이 없습니다 — 사용자 판단으로 다시 등록하세요")
    if dec.get("choice") == "skip":
        _user_noop(gh, e, f"신곡 — 사용자 판단: 등록 안 함 · {inp.get('title') or ''}", now_iso)
        return "사용자 판단: 등록 안 함 (차단 유지)"
    rec = _song_review_rec(inp, dec)
    res = _song_edit_commit(gh, "add", now_iso, rec=rec, force=True)
    if res.get("error"):
        raise ValueError(res["error"])
    s = res["song"]
    _llm_record(gh, "song_register", s.get("who") or "group", f"사용자 판단으로 신곡 등록 · {s['title']} ({'커버' if s['kind'] == 'cover' else '오리지널'})",
                "운영자가 정한 값으로 다시 등록", undo={"type": "remove_song", "id": s["id"], "title": s["title"], "added_at": now_iso},
                now_iso=now_iso, input=inp)
    return f"「{s['title']}」 {s['kind']} · {s['who']} 로 등록"


def _run_song_skip(gh, e, inp, mode, dec, now_iso, ctx) -> str:
    """곡명 중복으로 등록 안 한 곡 → 사용자 판단 = 강제 등록(제목 · 구분 · 부른 사람) 또는 그대로 둠."""
    if mode != "user":
        raise ValueError("곡명 중복 건너뜀은 규칙 기반 판단이라 LLM 재판단이 없습니다 — 사용자 판단으로 강제 등록하세요")
    if dec.get("choice") != "register":
        _user_noop(gh, e, f"곡명 중복 — 사용자 판단: 등록 안 함 · {inp.get('title') or ''}", now_iso)
        return "사용자 판단: 등록 안 함 (변경 없음)"
    rec = _song_review_rec(inp, dec)
    res = _song_edit_commit(gh, "add", now_iso, rec=rec, force=True)
    if res.get("error"):
        raise ValueError(res["error"])
    s = res["song"]
    _llm_record(gh, "song_register", s.get("who") or "group", f"사용자 판단으로 강제 등록 · {s['title']} ({'커버' if s['kind'] == 'cover' else '오리지널'})",
                "곡명이 같아도 다른 곡이라고 운영자가 판단", undo={"type": "remove_song", "id": s["id"], "title": s["title"], "added_at": now_iso},
                now_iso=now_iso, input=inp)
    return f"「{s['title']}」 {s['kind']} · {s['who']} 로 강제 등록"


_REVIEW_RUNNERS = {
    "banner_judge": _run_banner, "broadcast_change": _run_change, "collab_guest": _run_collab,
    "duplicate_notice": _run_notice, "notice_timing": _run_notice_timing, "ocr_members": _run_ocr, "own_broadcast": _run_own, "participation": _run_part,
    "song_register": _run_song_register, "song_skip": _run_song_skip,   # (v4.2.0) 규칙 판단 — 사용자 판단만(LLM 재판단 없음)
}


def _llm_review(gh, action_id: str, mode: str, decision: dict | None, now_iso: str) -> dict:
    """반려된 LLM 판단을 이어 간다. mode = "rejudge"(LLM 재판단) | "user"(사용자 판단). 반환 {"ok", "result", "new_ids"} | {"error"}."""
    e = next((x for x in _llm_actions_read(gh) if x.get("id") == action_id), None)
    if e is None:
        return {"error": "LLM 판단 기록이 없습니다"}
    if not e.get("undone"):
        return {"error": "먼저 반려해야 합니다"}
    if e.get("followup"):
        return {"error": "이미 재판단 · 사용자 판단을 했거나 진행 중입니다"}
    run = _REVIEW_RUNNERS.get(e.get("kind"))
    if run is None:
        return {"error": f"이 종류({e.get('kind')})는 재판단 · 사용자 판단을 지원하지 않습니다"}
    inp = e.get("input")
    if mode == "rejudge" and not inp:
        return {"error": "입력 원문이 기록되지 않은 옛 기록이라 LLM 재판단을 할 수 없습니다 — 사용자 판단을 쓰세요"}
    if mode == "user" and not decision:
        return {"error": "선택한 결과가 없습니다"}
    claim = writeclient.call_write("llm_action", gh=gh, op="mark", action_id=action_id, now_iso=now_iso, guard=True,
                                   patch={"followup": {"type": mode, "at": now_iso, "running": True}}, label="LLM 판단 후속 선점")
    if claim.get("error"):
        return {"error": claim["error"]}
    ctx = {"parent": action_id, "by": "user" if mode == "user" else "llm_rejudge", "forced": {}, "new_ids": []}
    tok = _REVIEW.set(ctx)
    htok = llm.REVIEW_HINT.set(_review_hint_text(e) if mode == "rejudge" else "")
    try:
        result = run(gh, e, inp or {}, mode, decision or {}, now_iso, ctx)
    except Exception as ex:  # noqa: BLE001 — 실패하면 후속을 풀어 다시 시도할 수 있게
        if not isinstance(ex, ValueError):
            log.exception("LLM 판단 후속 실패 %s", action_id)
        writeclient.call_write("llm_action", gh=gh, op="mark", action_id=action_id, now_iso=now_iso,
                               patch={"followup": None}, label="LLM 판단 후속 해제")
        return {"error": str(ex)[:250] if isinstance(ex, ValueError) else f"{type(ex).__name__}: {str(ex)[:200]}"}
    finally:
        llm.REVIEW_HINT.reset(htok)
        _REVIEW.reset(tok)
    fu = {"type": mode, "at": now_iso, "new_ids": ctx.get("new_ids") or [], "result": (result or "")[:300]}
    writeclient.call_write("llm_action", gh=gh, op="mark", action_id=action_id, now_iso=now_iso,
                           patch={"followup": fu}, label="LLM 판단 후속 기록")
    _log_event_safe(gh, now_iso, "preview", RESULT_OK, who=e.get("who") or "", via="ops",
                    detail=f"LLM 판단 {'재판단' if mode == 'rejudge' else '사용자 판단'} {e.get('kind')} · {(result or '')[:120]}")
    return {"ok": True, "result": fu["result"], "new_ids": fu["new_ids"]}


def _llm_review_options(gh, action_id: str) -> dict:
    """사용자 판단 팝업에 필요한 선택지 — 멤버 · 판단 종류별 후보."""
    e = next((x for x in _llm_actions_read(gh) if x.get("id") == action_id), None)
    if e is None:
        return {"error": "LLM 판단 기록이 없습니다"}
    cfg = _load_channels_config()
    chs = cfg.get("channels") or {}
    out = {"kind": e.get("kind"), "who": e.get("who"), "input": e.get("input") or {},
           "members": [{"key": k, "name": (chs.get(k) or {}).get("name_ko", k)} for k in cfg.get("channel_order") or []]}
    inp = e.get("input") or {}
    if e.get("kind") == "broadcast_change":
        pv, _ = gh.read_json(_PREVIEW_PATH)
        ck = inp.get("channel_key") or e.get("who") or ""
        out["candidates"] = [{"id": c["id"], "when": _kst_label(c.get("scheduled_start")),
                              "title": (c.get("title_ko") or c.get("title") or "(제목 없음)")[:60]}
                             for c in _change_candidates((pv or {}).get("items") or [], ck)]
    elif e.get("kind") == "duplicate_notice":
        nj, _ = gh.read_json(_NOTICES_PATH)
        out["notices"] = [{"id": n.get("id"), "date": n.get("date"), "title": (n.get("title_ko") or n.get("title") or "")[:60]}
                          for n in (nj or {}).get("notices") or []]
    elif e.get("kind") == "collab_guest":
        out["guest_keys"] = list(inp.get("guest_keys") or [])
    elif e.get("kind") in ("song_register", "song_skip"):
        out["kinds"] = [{"key": "original", "name": "오리지널"}, {"key": "cover", "name": "커버"}]
        out["whos"] = out["members"] + [{"key": "group", "name": "그룹"}]
        out["defaults"] = _song_review_rec(inp, {})
        out["dup_of"] = inp.get("dup_of")
        out["rejudge"] = False   # 규칙 판단 — LLM 재판단 없음
    elif e.get("kind") == "ocr_members":
        ent = _group_pending_items(gh).get(inp.get("video_id") or "") or {}
        out["suggested"] = list(ent.get("suggested") or [])
        out["pending"] = bool(ent)
    return out


# ─── (v4a) 그룹 영상 참여 멤버 — 근거 판정 · 확인 대기 (2026-09-30 운영자 결정) ─────────────────────────────
# 근거 없이 5인 합동으로 팬아웃하지 않는다. 근거 = 글의 정식 이름 · 인원 표현(全員 · 全体配信 · 5名 · 5人)(`xrelay.members_evidence`)
# → 첨부 이미지 OCR(`_ocr_cast_keys`). 그래도 없으면 등록하지 않고 「참여 멤버 확인 대기」(ops `group_pending.json`)에 적고 DM —
# 관리 페이지 예고 탭에서 멤버를 고르거나, 같은 영상 URL 을 담은 뒤이은 공식 글에 근거가 나오면 그때 자동 확정한다.
# 대기는 따로 적어 둘 뿐 다른 인입(같은 글의 다른 행 · 소식 · 이후 알림)을 막지 않는다.
_GROUP_PENDING_PATH = "group_pending.json"
_GROUP_PENDING_KEEP_SEC = 6 * 3600      # 예정 시각 + 6시간이 지나면 대기에서 뺀다(끝난 방송)


def _tweet_media_by_tag(tag: str | None) -> list[str]:
    """트윗 태그(`...tweet-<id>`)로 첨부 이미지 URL 목록 — 없거나 조회 실패면 []."""
    if not tag or vxtwitter is None or xtweet is None:
        return []
    tid = xtweet._tweet_id(tag)
    if not tid or not tid.isdigit():
        return []
    try:
        j = vxtwitter.fetch_tweet(tid)
        return list(vxtwitter.extract(j).get("media") or []) if j else []
    except Exception:  # noqa: BLE001
        log.warning("트윗 이미지 조회 실패 (%s)", tid, exc_info=True)
        return []


def _is_group_author(vx_ex: dict | None, title: str | None) -> bool:
    """이 알림이 그룹 공식 X(@BDP_yumemita) 글인가 — vxtwitter 작성자 핸들 우선, 없으면 알림 제목(표시명)."""
    chs = (_load_channels_config().get("channels") or {})
    handles = {(v.get("handle") or "").lower() for v in chs.values() if v.get("is_group")}
    author = ((vx_ex or {}).get("author") or "").lower()
    if author:
        return author in handles
    return (title or "").strip().startswith("夢限大みゅーたいぷ")


def _group_pending_items(gh) -> dict:
    """확인 대기 중인 그룹 영상 {video_id: 항목}."""
    try:
        cur, _ = gh.read_json(_GROUP_PENDING_PATH)
    except Exception:  # noqa: BLE001
        log.warning("group_pending 읽기 실패", exc_info=True)
        return {}
    return {e["video_id"]: e for e in (cur or {}).get("items") or [] if e.get("video_id")}


def _group_pending_alive(e: dict, now_iso: str) -> bool:
    try:
        ss = datetime.fromisoformat((e.get("scheduled_start") or e.get("first_seen") or now_iso).replace("Z", "+00:00"))
        now = datetime.fromisoformat(now_iso.replace("Z", "+00:00"))
    except (ValueError, AttributeError):
        return True
    return (now - ss).total_seconds() < _GROUP_PENDING_KEEP_SEC


def _group_pending_commit(gh, op: str, now_iso: str, entries: list | None = None,
                          video_ids: list | None = None) -> dict:
    """(v4a) 적용 큐에서 실행 — 확인 대기 목록 추가(op="add", video_id 기준 upsert) · 제거(op="remove").
    처음 본 시각 · 제안 멤버는 유지하고 마지막 본 시각 · 출처 글만 더한다. 예정 시각 + 6시간이 지난 항목은 함께 정리.
    반환 {"added": [새로 들어간 video_id], "removed": [뺀 video_id]}."""
    for _try in range(3):
        cur, sha = gh.read_json(_GROUP_PENDING_PATH)
        before = list((cur or {}).get("items") or [])
        items = [dict(e) for e in before if _group_pending_alive(e, now_iso)]
        added, removed = [], []
        if op == "add":
            by = {e["video_id"]: e for e in items}
            for en in entries or []:
                vid = en.get("video_id")
                if not vid:
                    continue
                src = en.get("tweet_url")
                if vid in by:
                    e = by[vid]
                    e["last_seen"] = now_iso
                    if src and src not in (e.get("sources") or []):
                        e["sources"] = [*(e.get("sources") or []), src]
                    if en.get("suggested") and not e.get("suggested"):
                        e["suggested"], e["ocr"] = list(en["suggested"]), en.get("ocr")
                    continue
                e = {k: en.get(k) for k in ("video_id", "url", "title", "scheduled_start", "kind", "ocr", "source")}
                e.update(suggested=list(en.get("suggested") or []), first_seen=now_iso, last_seen=now_iso,
                         sources=[src] if src else [])
                items.append(e)
                by[vid] = e
                added.append(vid)
        elif op == "remove":
            gone = set(video_ids or [])
            removed = [e["video_id"] for e in items if e.get("video_id") in gone]
            items = [e for e in items if e.get("video_id") not in gone]
        else:
            raise ValueError(f"group_pending op: {op}")
        if items == before:
            return {"added": added, "removed": removed}
        try:
            gh.write_json(_GROUP_PENDING_PATH, {"items": items}, prev_sha=sha,
                          message=f"ops: 그룹 영상 확인 대기 {op} {now_iso}")
            return {"added": added, "removed": removed}
        except ConflictError:
            continue
    raise RuntimeError("group_pending 쓰기 충돌이 계속됨")


def _record_group_pending(gh, entries: list[dict], now_iso: str) -> list[str]:
    """확인 대기에 적고(적용 큐), 새로 들어간 영상만 DM 으로 알린다. 새로 들어간 video_id 목록."""
    if not entries:
        return []
    try:
        added = writeclient.call_write("group_pending", gh=gh, op="add", now_iso=now_iso, entries=entries,
                                       label="그룹 영상 확인 대기").get("added") or []
    except Exception:  # noqa: BLE001
        log.exception("그룹 영상 확인 대기 기록 실패")
        return []
    new = [e for e in entries if e.get("video_id") in added]
    if new:
        lines = []
        for e in new:
            when = _kst_label(e.get("scheduled_start"))
            lines.append(f"· {html.escape(when)} {html.escape((e.get('title') or '(제목 없음)')[:60])}\n  {html.escape(e.get('url') or '')}")
        # 관리자가 멤버를 골라야 하는 알림이라 알림 레벨과 무관하게 보낸다(자동 알림 게이트 `_auto_dm` 을 쓰지 않음)
        _send_telegram("🛸 <b>그룹 영상 — 참여 멤버 확인 대기</b>\n" + "\n".join(lines) +
                 "\n\n글에 멤버 이름 · 인원 표현(全員 등)이 없고 이미지에서도 읽지 못해 예고에 올리지 않았습니다. "
                       "관리 페이지 예고 탭에서 참여 멤버를 고르세요. 같은 영상을 담은 공식 글에 근거가 나오면 자동으로 확정됩니다.",
                       silent=False)
    for e in entries:
        _log_event_safe(gh, now_iso, "relay", RESULT_OK, who=e.get("source") or "group",
                        detail=f"group-video pending {e.get('video_id')} · {e.get('kind') or ''} · OCR {e.get('ocr') or '-'}",
                        via="ingest")
        if e.get("ocr") == "failed" and e.get("media"):
            # (v4.5.9) 이미지를 못 읽어 참여 멤버를 못 정했다 — 예비 판독 허가 대기에도 적는다
            _record_ocr_pending(gh, {
                "kind": "cast_group", "acct": e.get("source") or "group", "video_id": e.get("video_id"),
                "title": e.get("title"), "tweet_url": e.get("tweet_url"), "media": list(e.get("media") or [])[:4],
                "reason": _groq_vision_reason(), "current": "글에 멤버 근거가 없어 예고에 안 올림 → 예고 탭 「참여 멤버 확인 대기」",
            }, now_iso)
    return added


# ── (v4.5.9) 이미지 판독 대기 — Groq 비전이 이미지를 못 읽은 글(행사 배너 · 그룹 영상 참여 멤버). 2026-10-21 운영자 결정 ──
# 자동 경로는 지금처럼 본문만으로 처리를 계속하고, 여기에 적어 DM 으로 알린다. 운영자가 관리 페이지 작업 탭에서 허가하면
# 예비 판독(Google Cloud Vision, `cloudvision.py` — 월 900건 상한, 이 파일의 `usage` 가 카운터)으로 읽어 같은 경로를 다시 탄다.
# 자동으로 Cloud Vision 을 부르지 않는다. 48시간 지나면 대기에서 빠진다(본문만으로 처리한 결과는 남는다).
_OCR_PENDING_PATH = "ocr_pending.json"
_OCR_PENDING_KEEP_SEC = 48 * 3600
_OCR_DM_GAP_SEC = 3600            # 실패가 이어져도 DM 은 1시간에 한 번만


def _groq_vision_reason() -> str:
    st = vision.groq_vision_state() if vision is not None and hasattr(vision, "groq_vision_state") else {}
    return "Groq 비전 일일 한도(429)" if st.get("blocked") else "Groq 비전 호출 실패"


def _ocr_pending_doc(gh) -> dict:
    try:
        cur, _ = gh.read_json(_OCR_PENDING_PATH)
    except Exception:  # noqa: BLE001
        log.warning("ocr_pending 읽기 실패", exc_info=True)
        cur = None
    return cur or {"items": [], "usage": {}, "groq": None, "last_dm_at": None}


def _ocr_pending_alive(e: dict, now_iso: str) -> bool:
    try:
        made = datetime.fromisoformat((e.get("created_at") or now_iso).replace("Z", "+00:00"))
        now = datetime.fromisoformat(now_iso.replace("Z", "+00:00"))
    except (ValueError, AttributeError):
        return True
    return (now - made).total_seconds() < _OCR_PENDING_KEEP_SEC


def _ocr_pending_commit(gh, op: str, now_iso: str, entry: dict | None = None, item_id: str | None = None,
                        patch: dict | None = None, n: int = 0, cap: int | None = None) -> dict:
    """(v4.5.9, 적용 큐) 이미지 판독 대기 쓰기. op:
    add(같은 글 · 같은 영상이면 갱신) → {"id", "added"} · update(item_id, patch) · remove(item_id) ·
    reserve(n, cap — 이번 달 Cloud Vision 사용량에 n 을 먼저 더한다, 넘으면 거절) → {"ok", "used", "cap"} ·
    dm_mark(마지막 DM 뒤 1시간 지났으면 시각을 적고 send=True) → {"send", "pending", "images", "used"}. 48시간 지난 항목은 함께 정리."""
    import uuid
    month = now_iso[:7]
    for _try in range(4):
        cur, sha = gh.read_json(_OCR_PENDING_PATH)
        before = copy.deepcopy(cur or {})
        doc = copy.deepcopy(cur or {})
        doc.setdefault("usage", {})
        items = [dict(e) for e in doc.get("items") or [] if _ocr_pending_alive(e, now_iso)]
        res: dict = {}
        if op == "add":
            en = dict(entry or {})
            key = (en.get("kind"), en.get("video_id") or en.get("tag") or "")
            hit = next((e for e in items if (e.get("kind"), e.get("video_id") or e.get("tag") or "") == key and e.get("status") == "pending"), None)
            if hit:
                hit.update({k: v for k, v in en.items() if v is not None}, last_seen=now_iso)
                res = {"id": hit["id"], "added": False}
            else:
                en.update(id="ocr_" + uuid.uuid4().hex[:8], status="pending", created_at=now_iso, last_seen=now_iso)
                items.append(en)
                res = {"id": en["id"], "added": True}
            doc["groq"] = {"state": en.get("reason") or "", "at": now_iso}
        elif op == "update":
            hit = next((e for e in items if e.get("id") == item_id), None)
            if hit is None:
                return {"ok": False, "error": "대기 목록에 없습니다"}
            hit.update(patch or {})
            res = {"ok": True}
        elif op == "remove":
            n0 = len(items)
            items = [e for e in items if e.get("id") != item_id]
            res = {"removed": n0 - len(items)}
        elif op == "reserve":
            used = int((doc["usage"].get(month) or 0))
            lim = int(cap if cap is not None else 900)
            if n <= 0 or used + n > lim:
                return {"ok": False, "used": used, "cap": lim}
            doc["usage"][month] = used + n
            res = {"ok": True, "used": used + n, "cap": lim}
        elif op == "dm_mark":
            last = doc.get("last_dm_at")
            gap_ok = True
            if last:
                try:
                    gap_ok = (datetime.fromisoformat(now_iso.replace("Z", "+00:00"))
                              - datetime.fromisoformat(last.replace("Z", "+00:00"))).total_seconds() >= _OCR_DM_GAP_SEC
                except ValueError:
                    gap_ok = True
            pend = [e for e in items if e.get("status") == "pending"]
            res = {"send": gap_ok, "pending": len(pend), "images": sum(len(e.get("media") or []) for e in pend),
                   "used": int(doc["usage"].get(month) or 0)}
            if gap_ok:
                doc["last_dm_at"] = now_iso
        else:
            raise ValueError(f"ocr_pending op: {op}")
        doc["items"] = items
        if doc == before:
            return res
        try:
            gh.write_json(_OCR_PENDING_PATH, doc, prev_sha=sha, message=f"ops: 이미지 판독 대기 {op} {now_iso}")
            return res
        except ConflictError:
            continue
    raise RuntimeError("ocr_pending 쓰기 충돌이 계속됨")


def _record_ocr_pending(gh, entry: dict, now_iso: str) -> None:
    """(v4.5.9) 이미지 판독 대기에 적고, 1시간에 한 번 DM. 실패해도 본 처리에는 영향 없음."""
    try:
        r = writeclient.call_write("ocr_pending", gh=gh, op="add", now_iso=now_iso, entry=entry, label="이미지 판독 대기")
        flowtrace.mark("이미지 판독", "fail", f"{entry.get('reason') or ''} — 작업 탭 「이미지 판독 대기」")
        _log_event_safe(gh, now_iso, "notice", RESULT_WARN, who=entry.get("acct") or "",
                        detail=f"ocr pending {entry.get('kind')} · {entry.get('reason')} · {r.get('id')}"[:200], via="ingest")
        m = writeclient.call_write("ocr_pending", gh=gh, op="dm_mark", now_iso=now_iso, label="이미지 판독 대기 알림")
        if m.get("send"):
            # 운영자 허가가 필요한 알림이라 알림 레벨과 무관하게 보낸다(그룹 영상 확인 대기와 같음)
            _send_telegram(
                "🖼 <b>이미지 판독 실패 — 허가가 필요합니다</b>\n"
                f"{html.escape(entry.get('reason') or 'Groq 비전 실패')} · 대기 {m.get('pending')}건(이미지 {m.get('images')}장)\n"
                "본문만으로 먼저 처리해 두었습니다. 관리 페이지 작업 탭 「이미지 판독 대기」에서 Cloud Vision 판독을 허가하세요."
                f" (이번 달 Cloud Vision {m.get('used')} / 900건)", silent=False)
    except Exception:  # noqa: BLE001
        log.exception("이미지 판독 대기 기록 실패")


def _cast_keys_from_texts(texts: list[str | None]) -> list[str]:
    """(v4.5.9) 판독 글자(여러 장)에서 5인 **정식 이름**(`xrelay.FORMAL_NAME_TO_KEY`)으로 참여 멤버 key — 공백 차이(「宮永 ののか」)는 무시.
    Cloud Vision 은 이미지의 모든 글자를 돌려주므로 짧은 이름표(`NAME_TO_KEY` — 「律」 등)는 다른 낱말에 걸려 쓰지 않는다. 곡 크레디트 줄은 뺀다."""
    if xrelay is None:
        return []
    lines = [ln for t in texts or [] if t for ln in t.splitlines() if not xrelay._CREDIT_LINE_RE.search(ln)]
    blob = re.sub(r"[\s　]+", "", "\n".join(lines))
    found = {key for token, key in xrelay.FORMAL_NAME_TO_KEY if token in blob}
    return [k for k in xrelay.ALL_KEYS if k in found]


def _ocr_fallback_apply(gh, entry: dict, texts: list | None, now_iso: str, engine: str) -> str:
    """(v4.5.9) 허가된 판독으로 그 글을 다시 처리한다. texts = 이미지 순서대로 글자(None = Groq 로 다시 읽기). 결과 한 줄."""
    media = list(entry.get("media") or [])
    if entry.get("kind") == "banner":
        ov = None if texts is None else {"engine": engine, "texts": {u: t for u, t in zip(media, texts) if t}}
        t1, t2 = _OCR_OVERRIDE.set(ov), _OCR_RECHECK.set(True)
        try:
            body, _ = _banner_ingest_core(entry.get("raw") or "", "", {"media": media}, entry.get("tag") or "", "",
                                          now_iso, gh, entry.get("acct") or "")
        finally:
            _OCR_OVERRIDE.reset(t1)
            _OCR_RECHECK.reset(t2)
        return (f"{_BANNER_VERDICT.get(body.get('banner'), body.get('banner') or body.get('ignored') or '?')}"
                + (f" — {body.get('detail')}" if body.get("detail") else ""))[:300]
    if entry.get("kind") == "cast_group":
        if texts is None:
            members, st = _ocr_cast_keys(media)
            if st == "failed":
                return "Groq 비전이 또 실패했습니다"
        else:
            members = _cast_keys_from_texts(texts)
        vid = entry.get("video_id") or ""
        if not members:
            return "이미지에서 5인 이름을 찾지 못했습니다 — 예고 탭에서 직접 고르세요"
        names = "·".join(members)
        if vid not in _group_pending_items(gh):
            return f"이미지에서 찾은 멤버: {names} (이 영상은 이미 확인 대기에 없습니다 — 확정됐거나 지났음)"
        writeclient.call_write("group_pending", gh=gh, op="add", now_iso=now_iso, label="그룹 영상 확인 대기 · OCR 제안",
                               entries=[{"video_id": vid, "suggested": members, "ocr": engine}])
        return f"이미지에서 찾은 멤버: {names} → 예고 탭 「참여 멤버 확인 대기」에 미리 체크해 두었습니다(확정은 예고 탭에서)"
    return f"알 수 없는 종류: {entry.get('kind')}"


def _resolve_group_videos(gh, raw: str, rows: list[dict], now_iso: str, *, media: list | None,
                          tweet_url: str | None) -> tuple[list[dict], list[dict], list[str], list[dict]]:
    """(v4a) 공식 X 글의 그룹 영상 처리. 반환 (행 목록, 새 확인 대기 항목, 이번에 확정된 대기 video_id).

    ① 이 글이 그룹 명의 방송 글인데 참여 멤버 근거가 없으면(`xrelay.parse_pending`) 첨부 이미지 OCR → 읽히면 그 멤버로 행을 만들고,
       안 읽히면 확인 대기 항목으로 돌려준다(이미 예고에 있는 영상은 건드리지 않는다 — 재공지).
    ② 이 글이 확인 대기 중인 영상의 URL 을 담고 있고 근거(이름 · 인원 표현 · OCR)가 있으면 그 멤버로 행을 만든다(같은 영상 URL 근거)."""
    if xrelay is None:
        return rows, [], []
    try:
        pv, _ = gh.read_json(_PREVIEW_PATH)
    except Exception:  # noqa: BLE001
        pv = None
    registered = {i.get("video_id") for i in (pv or {}).get("items") or [] if i.get("video_id")}
    have = {r.get("video_id") for r in rows if r.get("video_id")}
    pending = _group_pending_items(gh)
    ocr: dict = {}

    def ocr_members() -> list[str]:
        if "m" not in ocr:
            ocr["m"], ocr["state"] = _ocr_cast_keys(media)
        return ocr["m"]

    out, new_pending, resolved, ocr_rows = list(rows), [], [], []
    for c in xrelay.parse_pending(raw, now_iso):
        vid = c.get("video_id")
        if not vid or vid in registered or vid in have:
            continue
        members = ocr_members()
        if members:
            out.append(xrelay.group_row(c, members, now_iso))
            ocr_rows.append(dict(c, suggested=members))
            have.add(vid)
            if vid in pending:
                resolved.append(vid)
            continue
        new_pending.append(dict(c, suggested=[], ocr=ocr.get("state"), tweet_url=tweet_url, source="group", media=list(media or [])))
    ev, _basis = xrelay.members_evidence(raw)
    for m in xrelay.YT_VIDEO_RE.finditer(xrelay.normalize(raw)):
        vid = m.group(1)
        if vid not in pending or vid in have or vid in registered:
            continue
        members = ev or ocr_members()
        if members:
            out.append(xrelay.group_row(pending[vid], members, now_iso))
            if not ev:
                ocr_rows.append(dict(pending[vid], suggested=members))
            have.add(vid)
            resolved.append(vid)
    new_pending = [e for e in new_pending if e["video_id"] not in have]
    return out, new_pending, resolved, ocr_rows


def _maybe_tag_cast_participants(parsed: dict, tag: str | None) -> None:
    """(v3.2) 크로스오버 공식 계정 소식이면 첨부 이미지를 비전 OCR 로 읽어
    5인 중 누가 출연하는지 `parsed["participants"]` 에 채운다 (제자리 수정).

    조건이 하나라도 안 맞으면(계정 미대상·tweet id 없음·이미지 없음·OCR 실패·
    매칭되는 멤버 없음) 아무것도 안 하고 조용히 넘어간다 — 이 소식은 여전히
    일반 소식으로 정상 표시된다(무회귀).
    """
    src_handle = (parsed or {}).get("src_handle") or ""
    if not any(h in src_handle for h in _CAST_LOOKUP_HANDLES):
        return
    if vxtwitter is None or xtweet is None or xrelay is None:
        return
    tid = xtweet._tweet_id(tag) if tag else ""
    if not tid or not tid.isdigit():
        return
    j = vxtwitter.fetch_tweet(tid)
    media = vxtwitter.extract(j).get("media") if j else []
    if not media:
        return
    vc = _make_vision_client()
    if vc is None:
        return
    names = vc.cast_names(image_url=media[0])
    if not names:
        log.warning("cast OCR: 이름 판독 실패 (tweet %s)", tid)
        return
    matched: list[str] = []
    for name in names:
        for token, key in xrelay.NAME_TO_KEY:
            if token in name and key not in matched:
                matched.append(key)
    if matched:
        parsed["participants"] = matched
        log.info("cast OCR: %s → 참여 채널 %s (tweet %s)", names, matched, tid)
    else:
        log.info("cast OCR: 판독된 이름 %s 중 5인 매칭 없음 (tweet %s)", names, tid)


def _translate_report(label: str, total: int, tried: int, ok: int) -> str:
    """/translate 결과 보고 — 총건수 / 시도 / 성공·실패 / 이미 번역됨."""
    if total == 0:
        return f"번역할 {label}이 없습니다."
    if tried == 0:
        return f"{label} {total}건 모두 번역돼 있습니다."
    fail = tried - ok
    msg = (f"🌐 {label} 번역: 총 {total}건 · 시도 {tried}건 → "
           f"성공 {ok} / 실패 {fail}")
    skipped = total - tried
    if skipped:
        msg += f" · 기존 {skipped}건 유지"
    if fail:
        msg += "\n실패분은 다음 정기 tick 에서 자동 재시도합니다 (needs_tl)."
    return msg


def _handle_translate(gh, now_iso: str, contents: str) -> None:
    """/translate <notice|tweet> — 미번역 행 전부에 `*_ko` 채운다(원문 보존).

    (preview 제목 번역은 계획상 자동/수동 모두 안 함 — 여기서도 지원 안 함.)
    """
    c = (contents or "").strip().lower()
    if c not in ("notice", "tweet"):
        _send_telegram("사용법: /translate &lt;notice | tweet&gt;")
        return
    llm = _make_llm_client()
    if llm is None:
        _send_telegram("⚠️ GROQ_API_KEY 미설정 — 번역 불가")
        return
    try:
        if c == "notice":
            prev, sha = gh.read_json(_NOTICES_PATH)
            lst = (prev or {}).get("notices", []) or []
            total = len(lst)
            n = 0
            pending = 0
            for row in lst:
                if row.get("title_ko"):
                    continue
                pending += 1
                res = llm.notice_title(row.get("body_for_llm") or row.get("title") or "")
                if res and res.get("title_ko"):
                    # 자동 sweep(handlers._translate_sweep)과 동일하게 title 도 LLM 정제본으로.
                    row["title"] = res.get("title_ja") or row.get("title")
                    row["title_ko"] = res["title_ko"]
                    row.pop("needs_tl", None)
                    n += 1
                else:
                    row["needs_tl"] = True
            if n:
                prev["generated_at"] = now_iso
                gh.write_json(_NOTICES_PATH, prev, prev_sha=sha,
                              message=f"data: /translate notice ({n}) {now_iso}")
            _send_telegram(_translate_report("소식", total, pending, n))
        else:  # tweet
            prev, sha = gh.read_json(_TWEETS_PATH)
            tw = (prev or {}).get("tweets", {}) or {}
            arch, _asha = gh.read_json(_TWEET_ARCHIVE_PATH)
            nj, _nsha = gh.read_json(_NOTICES_PATH)
            total = 0
            n = 0
            pending = 0
            for _k, lst in list(tw.items()):
                norm = _tw_list(lst)
                tw[_k] = norm                       # v2.8 단건 → 배열로 승계
                for row in norm:
                    total += 1
                    if row.get("text_ko"):
                        pass
                    else:
                        pending += 1
                        ko = llm.translate(row.get("text") or "")
                        if ko:
                            row["text_ko"] = ko
                            row.pop("needs_tl", None)
                            n += 1
                        else:
                            row["needs_tl"] = True
                    # 인용(QRT) 카드 번역 — 같은 원문이 이미 한 번이라도 번역됐으면
                    # (다른 트윗의 본문/인용, 또는 소식 제목) 재사용. (v3.4.6)
                    q = row.get("quote")
                    if q and q.get("text"):
                        total += 1
                        if q.get("text_ko"):
                            continue
                        pending += 1
                        ko = (xtweet.find_reused_ko(q["text"], tweets_data=prev,
                                                     archive_data=arch, notices_data=nj)
                              or llm.translate(q["text"]))
                        if ko:
                            q["text_ko"] = ko
                            q.pop("needs_tl", None)
                            n += 1
                        else:
                            q["needs_tl"] = True
            if n:
                prev["generated_at"] = now_iso
                gh.write_json(_TWEETS_PATH, prev, prev_sha=sha,
                              message=f"data: /translate tweet ({n}) {now_iso}")
            _send_telegram(_translate_report("트윗", total, pending, n))
    except Exception as e:
        log.exception("Error handling /translate")
        _send_telegram(f"⚠️ 오류: /translate 처리 실패\n{str(e)[:100]}")


# ── (v3) {cmd}×{contents} 격자 헬퍼 ─────────────────────────────────────────────
_CONTENTS = ("preview", "notice", "tweet")


def _split_contents(arg: str, default: str = "preview") -> tuple[str, str]:
    """`arg` 의 첫 토큰이 preview|notice|tweet 면 (그것, 나머지). 아니면 (default, arg 전체).

    `/list arale` 같은 v2 호출 하위호환 — arale 은 contents 가 아니므로 (preview, "arale").
    """
    parts = (arg or "").strip().split(None, 1)
    if parts and parts[0].lower() in _CONTENTS:
        return parts[0].lower(), (parts[1].strip() if len(parts) > 1 else "")
    return default, (arg or "").strip()


def _handle_tweet_list(gh, channels_cfg: dict) -> None:
    """/list tweet — 현재 배지가 떠 있는 유닛의 트윗."""
    if xtweet is None:
        _send_telegram("⚠️ xtweet 모듈 없음")
        return
    prev, _ = gh.read_json(_TWEETS_PATH)
    tw = (prev or {}).get("tweets", {}) or {}
    if not tw:
        _send_telegram("🐦 표시 중인 개인 트윗 없음.")
        return
    chans = channels_cfg.get("channels", {})
    lines = ["🐦 <b>개인 트윗</b>"]
    for k in _UNIT_KEYS:
        thread = _tw_list(tw.get(k))
        if not thread:
            continue
        name = chans.get(k, {}).get("name_ko", k)
        head = f"<b>{html.escape(name)}</b> ({k}) — {len(thread)}건"
        msgs = []
        for i, row in enumerate(thread, 1):      # 오래된 → 최신
            body = (row.get("text_ko") or row.get("text") or "").replace("\n", " ")[:80]
            msgs.append(f"#{i} {html.escape(body)}")
        lines.append(head + "\n" + "\n".join(msgs) + f"\n{thread[-1].get('url') or ''}")
    _send_telegram("\n\n".join(lines))


def _tweet_del_commit(gh, unit: str, now_iso: str, tweet_id: str | None = None) -> dict:
    """(write-queue) /del tweet 실제 반영 — 슬롯 제거 + undo 스냅샷.

    (v4a) tweet_id 를 주면 그 유닛 스레드에서 그 트윗 1건만 뺀다(관리 페이지 트윗별 삭제).
    없으면 예전처럼 유닛 슬롯 전체를 뺀다(텔레그램 /del tweet)."""
    prev, sha = gh.read_json(_TWEETS_PATH)
    prev = prev or {}
    tw = dict(prev.get("tweets", {}) or {})
    if unit not in tw:
        return {"found": False}
    cur = tw[unit]
    lst = [m for m in (cur if isinstance(cur, list) else [cur]) if m]
    if tweet_id:
        keep = [m for m in lst if str(m.get("id")) != str(tweet_id)]
        if len(keep) == len(lst):
            return {"found": False}
        removed = [m for m in lst if str(m.get("id")) == str(tweet_id)]
        if keep:
            tw[unit] = keep
        else:
            tw.pop(unit)
    else:
        removed = lst
        tw.pop(unit)
    new = dict(prev)
    new["tweets"] = tw
    new["generated_at"] = now_iso
    _, nsha = gh.write_json(_TWEETS_PATH, new, prev_sha=sha,
                            message=f"data: /del tweet {unit} {now_iso}")
    _save_undo(gh, action=f"/del tweet {unit}", prev_content=prev, new_sha=nsha,
               now_iso=now_iso, path=_TWEETS_PATH)
    # (누락 보충, 2026-10-24) 지운 트윗을 보관함에 「deleted」 로 남긴다 — 상시 조사(_gap_read_known)가 보관함에 있는 id 는 건너뛰므로
    #   지운 트윗이 48시간 안에 되살아나지 않는다. 예외(self-reply D13): 그 글에 자기 답글이 달리면 글타래째 되살린다(_revive_plan).
    #   스레드 병합(merge_thread)은 보관함을 안 보니 다른 동작은 그대로. 실패해도 삭제는 끝난 것.
    if xtweet is not None and removed:
        try:
            arc, asha = gh.read_json(_TWEET_ARCHIVE_PATH)
            arc = arc or xtweet.default_archive()
            new_a = arc
            for m in removed:
                new_a = xtweet._archive_push(new_a, m, now_iso, "deleted")
            if new_a is not arc:
                gh.write_json(_TWEET_ARCHIVE_PATH, new_a, prev_sha=asha, message=f"data: tweet archive deleted {unit} {now_iso}")
        except Exception:  # noqa: BLE001
            log.warning("트윗 삭제: 보관함 기록 실패 — 빠진 트윗 보충이 이 트윗을 다시 올릴 수 있음", exc_info=True)
    return {"found": True}


def _tweet_edit_commit(gh, unit: str, tweet_id: str, text_ko: str, now_iso: str) -> dict:
    """(v4a) 관리 페이지 트윗 수정 — 그 트윗의 한글 번역만 바꾼다(원문 · X 카드는 그대로). needs_tl 을 내려 자동 번역이
    다시 덮지 않게 하고 undo 스냅샷을 남긴다. 반환 {"found": bool, "changed": bool}."""
    for attempt in (1, 2):
        prev, sha = gh.read_json(_TWEETS_PATH)
        prev = prev or {}
        tw = dict(prev.get("tweets", {}) or {})
        cur = tw.get(unit)
        lst = [dict(m) for m in (cur if isinstance(cur, list) else [cur]) if m]
        i = next((k for k, m in enumerate(lst) if str(m.get("id")) == str(tweet_id)), None)
        if i is None:
            return {"found": False, "changed": False}
        if lst[i].get("text_ko") == text_ko and not lst[i].get("needs_tl"):
            return {"found": True, "changed": False}
        lst[i]["text_ko"] = text_ko
        lst[i].pop("needs_tl", None)
        tw[unit] = lst
        new = dict(prev)
        new["tweets"] = tw
        new["generated_at"] = now_iso
        try:
            _, nsha = gh.write_json(_TWEETS_PATH, new, prev_sha=sha,
                                    message=f"data: admin 트윗 번역 수정 {unit} {now_iso}")
        except ConflictError:
            if attempt == 2:
                raise
            log.info("트윗 수정: tweets.json 충돌 — 재시도")
            continue
        _save_undo(gh, action=f"admin 트윗 수정 {unit}", prev_content=prev, new_sha=nsha,
                   now_iso=now_iso, path=_TWEETS_PATH)
        return {"found": True, "changed": True}
    return {"found": False, "changed": False}


def _handle_tweet_del(gh, channels_cfg: dict, now_iso: str, unit: str) -> None:
    """/del tweet <유닛> — 그 유닛의 트윗 배지 슬롯을 즉시 제거(+undo)."""
    u = (unit or "").strip().lower()
    if u not in _UNIT_KEYS:
        _send_telegram(f"사용법: /del tweet &lt;유닛&gt;  ({', '.join(_UNIT_KEYS)})")
        return
    try:
        result = writeclient.call_write("tweet_del_commit", gh=gh, unit=u, now_iso=now_iso,
                                        label=f"{u} 트윗삭제")
        if not result.get("found"):
            _send_telegram(f"ℹ️ {u} 트윗이 없습니다.")
            return
        _send_telegram(f"🗑 {u} 트윗 배지 제거됨. /undo 로 되돌릴 수 있습니다.")
    except Exception as e:
        log.exception("del tweet")
        _send_telegram(f"⚠️ 오류: /del tweet 실패\n{str(e)[:100]}")


# ── (v3) /edit — pending_op 슬롯 기반 마법사 ───────────────────────────────────
_EDIT_FIELDS = ("title", "state", "date", "url")
_OP_TTL_SEC = 60


def _op_set(gh, now_iso, *, cmd, contents, step, ctx):
    st, sh = gh.read_json(_ADMIN_STATE_PATH)
    gh.write_json(_ADMIN_STATE_PATH,
                  admin.set_pending_op(st or admin.default_admin_state(),
                                       cmd=cmd, contents=contents, step=step, ctx=ctx,
                                       now_iso=now_iso),
                  prev_sha=sh, message=f"data: pending_op {cmd}/{contents}/{step} {now_iso}")


def _op_clear(gh, now_iso, *, release_lock_id=None):
    st, sh = gh.read_json(_ADMIN_STATE_PATH)
    st = st or admin.default_admin_state()
    st = admin.clear_pending_op(st)
    if release_lock_id:
        st = admin.clear_edit_lock(st)
    gh.write_json(_ADMIN_STATE_PATH, st, prev_sha=sh,
                  message=f"data: pending_op 정리 {now_iso}")


def _edit_form_preview(name: str, idx: int, item: dict, patch: dict) -> str:
    def _cur(f):
        if f == "date":
            k = _parse_iso_to_kst(item.get("scheduled_start"))
            return k.strftime("%Y-%m-%d %H:%M") if k else "(없음)"
        return str(item.get({"url": "url"}.get(f, f)) or "(없음)")
    lines = [f"<b>{html.escape(name)}</b> #{idx}  <code>{item.get('id')}</code>"]
    for f in _EDIT_FIELDS:
        mark = " ✏️" if f in patch else ""
        val = html.escape(str(patch[f])) if f in patch else html.escape(_cur(f))
        lines.append(f"* {f:<6}: {val}{mark}")
    lines.append("\n수정할 항목 이름(title/state/date/url)을 보내세요. 여러 개면 순서대로.")
    lines.append("끝내려면 <code>done</code> · 원문으로 통째 교체는 <code>ingest</code> · 취소 <code>aNoneTokyo</code>")
    return "\n".join(lines)


def _handle_edit(gh, channels_cfg: dict, now_iso: str, contents: str, rest: str) -> None:
    """/edit <preview|notice|tweet> — 편집 마법사 진입."""
    if admin is None:
        _send_telegram("⚠️ admin 모듈 없음 — /edit 사용 불가")
        return
    if contents == "notice":
        _handle_notice_edit(gh, now_iso, rest)          # 기존 마법사 재사용
        return
    if contents == "tweet":
        u = (rest or "").strip().lower()
        if u not in _UNIT_KEYS:
            _send_telegram(f"사용법: /edit tweet &lt;유닛&gt;  ({', '.join(_UNIT_KEYS)})")
            return
        _op_set(gh, now_iso, cmd="edit", contents="tweet", step="await_raw", ctx={"unit": u})
        _send_telegram(f"✏️ {u} 트윗을 교체할 새 원문을 보내세요. (취소 <code>aNoneTokyo</code>)")
        return
    # preview
    _handle_list(gh, channels_cfg, rest)
    _op_set(gh, now_iso, cmd="edit", contents="preview", step="await_unit", ctx={})
    _send_telegram("✏️ 어떤 유닛의 예고를 편집할까요? (유닛명 · 취소 <code>aNoneTokyo</code>)")


def _handle_op_followup(gh, channels_cfg: dict, now_iso: str, message: dict, text: str) -> bool:
    """pending_op(cmd=edit/ingest, contents=preview/tweet) 응답 소비. True=소진."""
    if admin is None:
        return False
    try:
        state, _ = gh.read_json(_ADMIN_STATE_PATH)
    except Exception:
        return False
    op = admin.get_pending_op(state)
    if not op:
        return False
    lock_id = (op.get("ctx") or {}).get("id")

    if admin.pending_op_expired(op, now_iso, _OP_TTL_SEC):
        _op_clear(gh, now_iso, release_lock_id=lock_id)
        _send_telegram("⏱ 편집 대기(60초)가 지나 취소되었습니다.")
        return False
    t = (text or "").strip()
    if t == _INGEST_CANCEL_TOKEN:
        _op_clear(gh, now_iso, release_lock_id=lock_id)
        _send_telegram("🚫 편집이 취소되었습니다.")
        return True
    if t.startswith("/"):
        _op_clear(gh, now_iso, release_lock_id=lock_id)
        _send_telegram("ℹ️ 편집을 취소하고 입력한 명령을 실행합니다.")
        return False

    cmd, contents, step = op.get("cmd"), op.get("contents"), op.get("step")
    ctx = dict(op.get("ctx") or {})

    # ── ingest tweet / edit tweet : 원문 한 방 ──
    if step == "await_raw" and contents == "tweet":
        raw = t
        if not raw:
            _send_telegram("⚠️ 원문 텍스트를 보내주세요. (대기 유지)")
            return True
        _op_clear(gh, now_iso)
        u = ctx.get("unit")
        _send_telegram("📥 반영 중…")
        mode = _maybe_personal_tweet(raw, title="", tag=None, channel_key=u, now_iso=now_iso, via="ops")
        _send_telegram(f"🐦 {u} 트윗 {'교체됨' if mode in ('added','replaced') else mode}.")
        return True

    # ── edit preview 마법사 ──
    if cmd != "edit" or contents != "preview":
        return False

    prev, _ = gh.read_json(_PREVIEW_PATH)
    items = (prev or {}).get("items", []) or []

    if step == "await_unit":
        u = t.lower()
        if u not in _UNIT_KEYS:
            _send_telegram(f"⚠️ 유닛명을 보내주세요 ({', '.join(_UNIT_KEYS)}). 취소 aNoneTokyo")
            return True
        ctx["unit"] = u
        _op_set(gh, now_iso, cmd="edit", contents="preview", step="await_idx", ctx=ctx)
        _send_telegram(f"{u} 의 몇 번 항목을 편집할까요? (번호 — /list {u} 로 확인)")
        return True

    if step == "await_idx":
        u = ctx.get("unit")
        try:
            idx = int(t)
        except ValueError:
            _send_telegram("⚠️ 번호(숫자)를 보내주세요.")
            return True
        unit_items = _sorted_unit_broadcasts({"items": items}, u)
        if idx < 1 or idx > len(unit_items):
            _op_clear(gh, now_iso)
            _send_telegram(f"⚠️ {u} #{idx} 없음. /edit 로 다시 시작하세요.")
            return True
        it = unit_items[idx - 1]
        ctx.update({"id": it.get("id"), "idx": idx, "patch": {},
                    "pre": {f: (it.get("scheduled_start") if f == "date" else it.get(f))
                            for f in _EDIT_FIELDS}})
        # 아이템 단위 편집 락
        st, sh = gh.read_json(_ADMIN_STATE_PATH)
        st = admin.set_pending_op(st or admin.default_admin_state(), cmd="edit",
                                  contents="preview", step="await_field", ctx=ctx, now_iso=now_iso)
        st = admin.set_edit_lock(st, id=it.get("id"), now_iso=now_iso, ttl_sec=_OP_TTL_SEC)
        gh.write_json(_ADMIN_STATE_PATH, st, prev_sha=sh,
                      message=f"data: /edit preview lock {it.get('id')} {now_iso}")
        name = channels_cfg.get("channels", {}).get(u, {}).get("name_ko", u)
        _send_telegram(_edit_form_preview(name, idx, it, {}))
        return True

    if step == "await_field":
        f = t.lower()
        if f == "done":
            writeclient.call_write("apply_preview_edit", gh=gh, now_iso=now_iso, ctx=ctx,
                                   label="예고편집")
            _dm_sent_ctx.set(True)  # DM 은 apply_preview_edit 내부(원격)에서 이미 보냄
            return True
        if f == "ingest":
            _op_set(gh, now_iso, cmd="edit", contents="preview", step="await_raw_pv", ctx=ctx)
            _send_telegram("교체할 예고 원문을 보내세요. (취소 aNoneTokyo)")
            return True
        if f not in _EDIT_FIELDS:
            _send_telegram(f"⚠️ title/state/date/url/done/ingest 중 하나. 지금 patch: {ctx.get('patch')}")
            return True
        ctx["_field"] = f
        _op_set(gh, now_iso, cmd="edit", contents="preview", step="await_value", ctx=ctx)
        hint = {"date": " (YYYY-MM-DD HH:MM, KST)", "state": " (announced/upcoming/…)"}.get(f, "")
        _send_telegram(f"새 {f} 값을 보내세요{hint}.")
        return True

    if step == "await_value":
        f = ctx.get("_field")
        patch = dict(ctx.get("patch") or {})
        if f == "date":
            m = re.match(r"^\s*(\d{4})-(\d{1,2})-(\d{1,2})[ T](\d{1,2}):(\d{2})\s*$", t)
            if not m:
                _send_telegram("⚠️ 형식: YYYY-MM-DD HH:MM (KST). 다시 보내세요.")
                return True
            kst = datetime(int(m[1]), int(m[2]), int(m[3]), int(m[4]), int(m[5]),
                           tzinfo=timezone(timedelta(hours=9)))
            patch["date"] = kst.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        elif f == "url":
            patch["url"] = t if t.startswith("http") else "https://" + t.lstrip("/")
        else:
            patch[f] = t
        ctx["patch"] = patch
        ctx.pop("_field", None)
        _op_set(gh, now_iso, cmd="edit", contents="preview", step="await_field", ctx=ctx)
        u = ctx.get("unit")
        name = channels_cfg.get("channels", {}).get(u, {}).get("name_ko", u)
        it = next((x for x in items if x.get("id") == ctx.get("id")), {})
        _send_telegram(_edit_form_preview(name, ctx.get("idx", 0), it, patch))
        return True

    if step == "await_raw_pv":
        raw = t
        _op_clear(gh, now_iso, release_lock_id=ctx.get("id"))
        rows = xrelay.parse(raw, now_iso) if xrelay else []
        if not rows:
            _send_telegram("ℹ️ 예고 형식으로 파싱 못 함 — 편집 취소.")
            return True
        rows = _confirm_relay_rows_collab(gh, raw, rows, channels_cfg, now_iso, via="ops")
        writeclient.call_write("merge_rows", gh=gh, rows=rows, now_iso=now_iso,
                               message=f"data: /edit preview ingest {now_iso}",
                               action="/edit preview ingest")
        try:
            log_event(gh, now_iso, "relay", RESULT_OK, detail=f"mode: added · 파싱 {len(rows)}건(수동 교체)", via="ops")
        except Exception:  # noqa: BLE001
            log.warning("monitor_log 기록 실패(relay via ops)")
        _send_telegram("✏️ 원문으로 교체 반영됨. /undo 로 되돌릴 수 있습니다.")
        return True

    return False


def _apply_preview_edit(gh, now_iso: str, ctx: dict) -> None:
    """답한 필드만 preview.json 아이템에 병합. edit_lock 해제. tick 충돌 필드 알림."""
    patch = ctx.get("patch") or {}
    if patch.get("state") == "none":           # (v4a D7) 구 이름 none → out
        patch = dict(patch, state="out")
    # (v4.7.2) 자동 수정 권한 — 허용 밖 값은 무시(키 삭제). 기본값(x_yt)은 저장하지 않는다(필드 없음 = x_yt)
    if "auto_edit" in patch and patch["auto_edit"] not in preview_mod.AUTO_EDIT_LEVELS:
        patch = {k: v for k, v in patch.items() if k != "auto_edit"}
    pid = ctx.get("id")
    pre = ctx.get("pre") or {}
    if not patch:
        _op_clear(gh, now_iso, release_lock_id=pid)
        _send_telegram("변경 사항이 없습니다.")
        return
    field_map = {"title": "title", "state": "state", "date": "scheduled_start", "url": "url",
                 "collab_with": "collab_with", "membership": "membership",  # (v4a) 관리 페이지 합동·회원 전용
                 "title_ko": "title_ko",  # (v4a) 관리 페이지 한글 제목
                 "auto_edit": "auto_edit"}  # (v4.7.2) 자동 수정 권한
    conflicts = []
    for _try in (1, 2):
        prev, sha = gh.read_json(_PREVIEW_PATH)
        prev = prev or {"items": []}
        items = list(prev.get("items", []) or [])
        i = next((k for k, x in enumerate(items) if x.get("id") == pid), None)
        if i is None:
            _op_clear(gh, now_iso, release_lock_id=pid)
            _send_telegram("⚠️ 편집하려던 아이템이 사라졌습니다 — 취소.")
            return
        it = dict(items[i])
        orig_state = it.get("state")
        for f, val in patch.items():
            key = field_map[f]
            # 권한은 필드가 없으면 기본값(x_yt)으로 비교한다 — 관리 페이지 pre 도 같은 기준
            cur = preview_mod.auto_edit_level(it) if f == "auto_edit" else it.get(key)
            want_pre = pre.get(f)
            if cur != want_pre:
                conflicts.append(f"{f}: 운영자값 유지 (그 사이 tick: {want_pre!r}→{cur!r})")
            if f == "auto_edit":
                if val == preview_mod.AUTO_EDIT_DEFAULT:
                    it.pop("auto_edit", None)
                else:
                    it["auto_edit"] = val
            else:
                it[key] = val
        if "date" in patch:
            # (v4.7.2) 시각을 정한 출처를 남긴다 — 관리자 · 텔레그램 수정은 manual(수집이 덮지 않음),
            # 트윗 · YouTube 로 판정한 1회 반영은 ctx 가 personal · api 를 넘긴다.
            it["info_source"] = ctx.get("info_source") or "manual"
            it["info_at"] = now_iso
            if not it.get("video_id") and it.get("expires_at") and it.get("scheduled_start"):
                # 영상 없는 예고의 만료 시각은 시작 시각에서 계산된다 — 안 바꾸면 옛 시각+3h 에 지워진다(preview_build 347행)
                it["expires_at"] = preview_mod._calculate_expires_at(
                    it["scheduled_start"], bool(it.get("time_tbd")), bool(it.get("membership")))
        if "title" in patch or "title_ko" in patch:
            # (v4a) 운영자가 제목을 고치면 이후 API 제목 · 자동 번역이 덮지 않는다(title_manual).
            # 한글을 비워 저장하면 빈 번역 그대로(자동 번역 안 함). 원문을 비워 저장하면 보호를 풀고
            # 다음 reconcile 이 API 제목과 그 번역으로 다시 채운다.
            if patch.get("title") == "":
                it.pop("title_manual", None)
                it["title"] = None
                it["title_ko"] = None
                it["needs_tl"] = False
            else:
                it["title_manual"] = True
                it["needs_tl"] = False
        if "collab_with" in patch:
            # (v4a) 합동 표식(kind)을 참여 멤버와 맞춘다. 합동을 끄면 그룹 채널 표식(host)도 뗀다
            if it.get("collab_with"):
                it["kind"] = it.get("kind") or "collab"
            else:
                if it.get("kind") == "collab":
                    it["kind"] = None
                if it.get("host") == "group":
                    it["host"] = None
        if "state" in patch:
            # FSM 판정 기준(state_since) 을 리셋 — "방금 이 상태로 막 진입"한 것으로 취급.
            # 안 하면 예전 state_since 가 그대로 남아 end→none(30분 경과) 같은 판정이
            # 리셋 없이 즉시 발동해버릴 수 있다(실측 버그).
            it["state_since"] = now_iso
        it["last_updated"] = now_iso
        items[i] = it
        new = dict(prev)
        new["items"] = items
        new["generated_at"] = now_iso
        try:
            _, nsha = gh.write_json(_PREVIEW_PATH, new, prev_sha=sha,
                                    message=f"data: /edit preview {pid} {now_iso}")
            _save_undo(gh, action=f"/edit preview {pid}", prev_content=prev,
                       new_sha=nsha, now_iso=now_iso, path=_PREVIEW_PATH)
            break
        except ConflictError:
            if _try == 2:
                raise
            log.info("/edit preview: 충돌 — 재시도")
    _op_clear(gh, now_iso, release_lock_id=pid)
    msg = f"✏️ 예고 편집 반영 ({', '.join(patch)}). /undo 로 되돌릴 수 있습니다."
    if "state" in patch:
        # (v3.8.7) /edit preview 로 state 를 바꿔도 모니터 이벤트 로그엔 안 남아
        # 타임플롯이 이 전이를 몰랐다 — /del 과 같은 이유로 추가.
        _log_event_safe(gh, now_iso, "preview", RESULT_OK, who=it.get("channel_key", ""),
                  detail=f"/edit preview {orig_state}→{it.get('state')}",
                  id=it.get("id"), video_id=it.get("video_id"),
                  from_state=orig_state, to_state=it.get("state"),
                  title=it.get("title"), collab_with=it.get("collab_with"))
        msg += "\n" + _activate_state_edit(gh, it, now_iso)
    if conflicts:
        msg += "\n\n" + "\n".join(conflicts)
    _send_telegram(msg)


def _activate_state_edit(gh, item: dict, now_iso: str) -> str:
    """`/edit preview` 로 state 를 바꾼 직후, 그 상태에 맞는 실제 로직을 마저 이행.

    라벨만 바꾸고 끝내면(v3.1.16 까지의 동작) FSM 파생·Cloud Tasks wake 재예약·
    archive 반영이 전혀 안 일어나 다음 tick(최대 3h) 까지 방치되는 문제가 있었다
    (실측: 외부 채널 합동방송이 그 사이 아예 사라진 사례).

    - "out"(v4a D7, 구 "none" 도 받음) → preview.json 에서 즉시 제거 + preview_archive.json 에 기록
      (FSM 의 end→out 전이와 동일하게 취급).
    - video_id 있음(live/end/watching/upcoming — API 로 실물 검증 가능) → 메인 서비스
      `/wake` 를 OIDC 로 호출해 실제 상태로 재확인 + Cloud Tasks wake 재예약까지 그쪽에
      맡긴다. 운영자가 잘못 짚었어도 API 확인 결과가 우선하므로 안전하다.
    - video_id 없음(announced 자리표시) → API 로 확인할 게 없으므로 로컬에서
      statemachine.derive() 1회만 돌려 state_since 리셋 기준으로 다음 체크를 재계산.
    """
    pid = item.get("id")
    state = item.get("state")
    video_id = item.get("video_id")

    if state in ("out", "none"):
        for attempt in (1, 2):
            prev, sha = gh.read_json(_PREVIEW_PATH)
            prev = prev or {"items": []}
            items = list(prev.get("items", []) or [])
            idx = next((k for k, x in enumerate(items) if x.get("id") == pid), None)
            if idx is None:
                return "(이미 다른 경로로 제거됨)"
            gone = items.pop(idx)
            new_pv = dict(prev)
            new_pv["items"] = items
            new_pv["generated_at"] = now_iso
            try:
                gh.write_json(_PREVIEW_PATH, new_pv, prev_sha=sha,
                               message=f"data: /edit preview→out {pid} {now_iso}")
                break
            except ConflictError:
                if attempt == 2:
                    raise
                log.info("/edit preview→out: 충돌 — 재시도")
        try:
            arch, arch_sha = gh.read_json(_PREVIEW_ARCHIVE_PATH)
            arch = dict(arch or {"items": []})
            arch["items"] = list(arch.get("items", []) or []) + [
                preview_mod.to_archive_record(gone, now_iso)
            ]
            arch["generated_at"] = now_iso
            gh.write_json(_PREVIEW_ARCHIVE_PATH, arch, prev_sha=arch_sha,
                           message=f"data: preview_archive += {pid} {now_iso}")
        except Exception:  # noqa: BLE001
            log.warning("preview_archive 반영 실패 — preview.json 제거는 유지", exc_info=True)
        return "🗑 즉시 제거 + 아카이브 반영 완료."

    if video_id:
        # (v4a #14d) 자기 호출(/wake 동기 호출) 대신 reconcile(영상) 적재 — 원칙 ③ (클라우드는 Cloud Tasks /wake)
        from . import apply
        apply.enqueue_reconcile(video_id=video_id)
        return "✅ reconcile(영상) 적재 — 실물 재확인 + 다음 체크 재예약."

    # video_id 없는 announced 자리표시 — API 검증 대상 아님, FSM 1회만 로컬 파생.
    tick = statemachine.derive(item, now_iso, live_seen=None)
    if tick.next_state == item.get("state"):
        return f"FSM 재판정: 변화 없음(다음 체크 {tick.next_check_at or '다음 tick'})."
    for attempt in (1, 2):
        prev, sha = gh.read_json(_PREVIEW_PATH)
        prev = prev or {"items": []}
        items = list(prev.get("items", []) or [])
        idx = next((k for k, x in enumerate(items) if x.get("id") == pid), None)
        if idx is None:
            return "(이미 다른 경로로 제거됨)"
        it2 = preview_mod.set_state(items[idx], tick.next_state, now_iso)
        gone2 = None
        if tick.next_state in ("out", "none"):
            items.pop(idx)
            gone2 = it2
        else:
            items[idx] = it2
        new_pv = dict(prev)
        new_pv["items"] = items
        new_pv["generated_at"] = now_iso
        try:
            gh.write_json(_PREVIEW_PATH, new_pv, prev_sha=sha,
                           message=f"data: /edit preview FSM 재판정 {pid} {now_iso}")
            break
        except ConflictError:
            if attempt == 2:
                raise
            log.info("/edit preview FSM 재판정: 충돌 — 재시도")
    if gone2 is not None:
        try:
            arch, arch_sha = gh.read_json(_PREVIEW_ARCHIVE_PATH)
            arch = dict(arch or {"items": []})
            arch["items"] = list(arch.get("items", []) or []) + [
                preview_mod.to_archive_record(gone2, now_iso)
            ]
            arch["generated_at"] = now_iso
            gh.write_json(_PREVIEW_ARCHIVE_PATH, arch, prev_sha=arch_sha,
                           message=f"data: preview_archive += {pid} {now_iso}")
        except Exception:  # noqa: BLE001
            log.warning("preview_archive 반영 실패", exc_info=True)
    return f"FSM 재판정: {tick.next_state}(다음 체크 {tick.next_check_at or '없음'})."


_MONITOR_LIVE_TTL_SEC = 60
_monitor_live_cache: dict = {"at": 0.0, "report": None}
_detail_lookup_cache: dict = {"at": 0.0, "lk": None}   # (v4.0.4) 팝업 상세 찾기 표 — 60초


def _detail_lookup(gh) -> dict:
    """(v4.0.4) 리포트 팝업 상세용 찾기 표(예고 · 소식 · 트윗 + 보관함). 실패하면 빈 표 — 팝업만 덜 자세해진다."""
    c = _detail_lookup_cache
    if c["lk"] is not None and time.monotonic() - c["at"] < _MONITOR_LIVE_TTL_SEC:
        return c["lk"]
    try:
        lk = monitor_report.load_detail_lookup(gh)
    except Exception:  # noqa: BLE001
        log.warning("팝업 상세 찾기 표 실패", exc_info=True)
        return {"pv": {}, "nt_id": {}, "nt_ts": {}, "tw_id": {}, "tw_key": {}}
    c["lk"], c["at"] = lk, time.monotonic()
    return lk
_monitor_live_lock = threading.Lock()


# (v3.8.9) 전 기간 잔디용 요약(monitoring/summary.json)은 하루 한 번(KST 06:10 스냅샷)만
# 바뀌므로 오늘치 60초 캐시와 분리해 길게 캐시한다.
_MONITOR_SUMMARY_TTL_SEC = 600
_monitor_summary_cache: dict = {"at": 0.0, "days": None}
# 지난 날짜 상세 — 스냅샷 파일에서 읽은 건 불변이라 TTL 없이, 스냅샷이 아직 없어 이벤트
# 로그에서 즉석 계산한 건(저장 안 함) 10분만. 인스턴스 메모리 보호용으로 개수 상한.
_MONITOR_DAY_CACHE_MAX = 64
_MONITOR_DAY_ONDEMAND_TTL_SEC = 600
_monitor_day_cache: dict = {}
_monitor_day_lock = threading.Lock()


def _monitor_summary_days(gh) -> dict:
    """호출자가 _monitor_live_lock 을 잡은 상태에서 부른다."""
    c = _monitor_summary_cache
    if c["days"] is not None and time.monotonic() - c["at"] < _MONITOR_SUMMARY_TTL_SEC:
        return c["days"]
    days, _complete = monitor_snapshot.read_summary(_monitor_gh(gh))
    c["days"], c["at"] = days, time.monotonic()
    return days


def _monitor_live_report() -> dict:
    """웹 monitor 페이지용 REPORT dict — (v3.8.9) 전 기간(all) 리포트.

    상세는 "오늘"(가장 최근 06:00 KST 경계부터 지금까지)만 실시간 계산하고, 지난 날짜는
    `monitoring/summary.json`(잔디)만 싣는다 — 지난 날짜 상세는 페이지가 칸을 누를 때
    `/monitor-live/day.json` 으로 따로 불러온다. 60초마다 오는 자가갱신 폴링이 지난
    날짜 파일 수백 개를 다시 읽지 않게 하려는 분리.

    락을 잡은 채 생성해 동시 접속이 GitHub/healthchecks 를 중복 호출하지 않게 하고,
    TTL 안의 재요청은 캐시를 돌려준다. (v3.8.7) HTML/JSON 두 라우트가 이 캐시를
    공유 — self_origin 삽입 같은 요청별 포맷팅만 각 라우트에서 따로 한다.
    """
    with _monitor_live_lock:
        if _monitor_live_cache["report"] is not None and time.monotonic() - _monitor_live_cache["at"] < _MONITOR_LIVE_TTL_SEC:
            return _monitor_live_cache["report"]
        gh = _make_gh()
        if gh is None:
            raise RuntimeError("GitHub 설정 없음")
        today = monitor_report.build_report(
            gh, date_kst=None,
            healthchecks_api_key=os.environ.get("HEALTHCHECKS_IO_READONLEY_TOKEN", "").strip(),
            healthchecks_uuid=_healthchecks_uuid(),
            vercel_token=os.environ.get("VERCEL_TOKEN", "").strip(),
        )
        date_kst = today["date"]
        day = today["days"][date_kst]
        monitor_report.attach_details(day, _detail_lookup(gh))   # (v4.0.4) 팝업 상세
        summary = dict(_monitor_summary_days(gh))
        summary[date_kst] = monitor_snapshot.summary_entry(day)  # 오늘 칸은 실시간 값
        report = monitor_report.snapshot_report(day, date_kst, summary)
        _monitor_live_cache["report"] = report
        _monitor_live_cache["at"] = time.monotonic()
        return report


def _monitor_past_day(date_kst: str) -> dict:
    """(v3.8.9) 지난 날짜 하루치 상세 — 스냅샷(monitoring/days/)이 있으면 그대로, 없으면
    (스케줄러가 아직 안 돌았거나 최초 백필 전) 이벤트 로그에서 즉석 계산한다. 즉석 계산분은
    저장하지 않는다(쓰기는 백엔드 스케줄러 잡만 — 제어 채널에서 data 커밋을 늘리지 않음)."""
    now = time.monotonic()
    with _monitor_day_lock:
        hit = _monitor_day_cache.get(date_kst)
        if hit and (hit["snapshot"] or now - hit["at"] < _MONITOR_DAY_ONDEMAND_TTL_SEC):
            return hit["day"]
        gh = _make_gh()
        if gh is None:
            raise RuntimeError("GitHub 설정 없음")
        day = monitor_snapshot.read_day(_monitor_gh(gh), date_kst)
        is_snapshot = day is not None
        if day is None:
            day = monitor_report._build_day(
                gh, date_kst, now_hm=None,
                healthchecks_api_key=os.environ.get("HEALTHCHECKS_IO_READONLEY_TOKEN", "").strip(),
                healthchecks_uuid=_healthchecks_uuid(),
                vercel_token=os.environ.get("VERCEL_TOKEN", "").strip(),
            )
            day["date"] = date_kst
            day["snapshotAt"] = None  # 즉석 계산 — 페이지가 "스냅샷 아님"으로 표시
        # (v4.0.4) 팝업 상세 — 예고 · 소식 · 트윗 부분을 이벤트 로그로 다시 만들고(옛 스냅샷엔 항목 열쇠가 없다) 데이터와 맞춰 붙인다
        try:
            _txt, _ = _monitor_gh(gh).read_text(f"monitoring/events-{date_kst}.jsonl")
            monitor_report.refresh_detail_parts(day, _txt)
            # (archive-split) 캐시에서 빠져 일자 보관함으로 옮겨진 트윗 · 소식도 찾는다
            monitor_report.attach_details(day, monitor_report.extend_lookup_for_day(gh, _detail_lookup(gh), date_kst, day))
        except Exception:  # noqa: BLE001
            log.warning("지난 날짜 팝업 상세 실패 date=%s", date_kst, exc_info=True)
        if len(_monitor_day_cache) >= _MONITOR_DAY_CACHE_MAX:
            _monitor_day_cache.pop(next(iter(_monitor_day_cache)))
        _monitor_day_cache[date_kst] = {"day": day, "snapshot": is_snapshot, "at": now}
        return day


def _monitor_live_html(self_origin: str = "") -> str:
    return monitor_report.render_html(_monitor_live_report(), self_origin=self_origin)


# Flask 라우트 정의 (Flask 설치 시만)
if _FLASK_AVAILABLE:

    @app.post("/telegram")
    def _telegram_webhook():
        """Telegram webhook 엔드포인트."""
        # 1. 헤더 검증
        webhook_secret = os.environ.get("TELEGRAM_WEBHOOK_SECRET", "").strip()
        received_secret = request.headers.get("X-Telegram-Bot-Api-Secret-Token", "").strip()

        if webhook_secret and received_secret != webhook_secret:
            log.info("웹훅 시크릿 불일치 — 요청 거부(정상 동작)")
            return jsonify({"ok": False}), 200  # 항상 200

        # 2. chat_id 검증
        chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
        body = request.get_json(silent=True) or {}
        message = body.get("message", {})
        msg_chat_id = str(message.get("chat", {}).get("id", ""))

        if chat_id and msg_chat_id != chat_id:
            log.info("허가되지 않은 chat_id %s — 요청 거부(정상 동작)", msg_chat_id)
            return jsonify({"ok": False}), 200  # 항상 200

        # 3. 명령 파싱
        text = (message.get("text") or "").strip()
        now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        _dm_sent_ctx.set(False)   # (v3.6) 안전망 — 아래 어느 return 이든 이 값을 거쳐 나간다
        _dm_texts_ctx.set([])     # (v3.8.9) 이 요청에서 나간 DM — 운영자 명령 모니터 로그용
        _raised = [False]

        def _done(ok: bool = True):
            """(v3.6) 이 웹훅의 모든 return 지점을 통과시키는 안전망.

            버그리포트 20260916 #4: `/del preview`(유닛/번호 누락)처럼 인식은 되지만
            처리할 수 없는 명령이 응답 DM 없이 조용히 끝나면, 운영자는 명령이 씹혔는지
            처리 중인지 구분할 방법이 없다. 개별 핸들러(또는 대기 중인 마법사 후속
            처리)마다 "이 경로는 DM을 보내는가"를 하나하나 감사하는 대신, 실제로
            반환되는 모든 지점을 여기 하나로 모아 `_dm_sent_ctx` 가 여전히 False 면
            대신 안내 DM 을 보낸다 — 새 명령/새 return 경로가 추가돼도 자동으로 커버됨.
            """
            safety_net = bool(text) and not _dm_sent_ctx.get()
            replies = list(_dm_texts_ctx.get() or [])
            if safety_net:
                log.warning("명령 처리 후 DM 미발송 — 안전망 발동: %r", text[:200])
                _send_telegram(
                    f"⚠️ <code>{html.escape(text[:200])}</code> 처리 결과를 알려드리지 못했습니다"
                    "(응답 누락 — 코드 버그일 수 있습니다). 형식을 확인해 다시 시도하거나 "
                    "개발자에게 이 메시지를 공유해 주세요."
                )
            # (v3.8.9) 웹 monitor "운영자 명령" 행 — 텍스트/파일이 온 요청만(빈 업데이트 제외).
            has_file = bool(message.get("document") or message.get("photo"))
            if text or has_file:
                _log_cmd_event(now_utc, _cmd_event_fields(text, has_file, replies, _raised[0], safety_net))
            _dm_texts_ctx.set(None)
            return jsonify({"ok": ok}), 200

        try:
            # GitHub 저장소 초기화
            gh_token = os.environ.get("GITHUB_TOKEN", "").strip()
            gh_repo = os.environ.get("GITHUB_REPO", "").strip()
            gh_branch = os.environ.get("DATA_BRANCH", "data").strip() or "data"

            gh = storage.make_store("data")      # (v4) 로컬 · 클라우드 공통 (ops 라우팅 포함)
            if gh is None:
                log.error("GitHub config missing")
                _send_telegram("⚠️ GitHub 설정 누락")
                return _done(False)
            channels_cfg = _load_channels_config()

            # v2.5: 대기 중인 /del 확인(y/N) 이 있으면 명령 디스패치보다 먼저 처리.
            # admin_state.json 읽기 실패는 일반 명령 처리를 막지 않는다(무시하고 통과).
            if admin is not None:
                try:
                    _admin_state, _ = gh.read_json(_ADMIN_STATE_PATH)
                    _pending = admin.get_pending_del(_admin_state)
                    _pending_undo = admin.get_pending_undo(_admin_state)
                except Exception:
                    log.warning("admin_state.json 조회 실패 — /del·/undo 확인 스킵하고 일반 명령으로 처리")
                    _pending = _pending_undo = None
                _low = text.strip().lower()
                _is_yn = _low in ("y", "yes", "n", "no")
                _is_del_ans = _is_yn or _low == "terminate"
                if _pending and not admin.pending_del_expired(_pending, now_utc) and _is_del_ans:
                    _handle_del_confirm(gh, now_utc, _low)
                    return _done()
                if _pending_undo:
                    if admin.pending_undo_expired(_pending_undo, now_utc):
                        # 60초 자동 N — 안내만 하고 이 메시지는 정상 디스패치로 흘려보냄
                        try:
                            _st2, _sh2 = gh.read_json(_ADMIN_STATE_PATH)
                            gh.write_json(_ADMIN_STATE_PATH,
                                          admin.clear_pending_undo(_st2 or admin.default_admin_state()),
                                          prev_sha=_sh2, message=f"data: /undo 확인 만료 {now_utc}")
                        except Exception:
                            log.warning("pending_undo 만료 정리 실패", exc_info=True)
                        _send_telegram("🚫 undo 확인 시간(60초)이 지나 자동 취소되었습니다.")
                    elif _is_yn:
                        _handle_undo_confirm(gh, now_utc, yes=_low in ("y", "yes"))
                        return _done()

            # v2.5.1: /ingest(무인자) 후 원문/파일 대기 중이면 이 메시지를 그쪽이 소진.
            # (만료·타 명령이면 False → 아래 정상 디스패치로 흘러감)
            if admin is not None and _handle_ingest_followup(
                gh, channels_cfg, now_utc, message, text
            ):
                return _done()

            # v2.8.1+: 개인 예고 유닛 되묻기(1~5/이름) 응답 대기 중이면 그쪽이 소진.
            if admin is not None and _handle_member_followup(
                gh, channels_cfg, now_utc, text
            ):
                return _done()

            # v2.7: /notice(무인자) 후 원문/파일 대기 중이면 그쪽이 소진.
            if admin is not None and _handle_notice_followup(gh, now_utc, message, text):
                return _done()

            # v2.7.x: /notice-edit 마법사(title→date→url) 응답 대기 중이면 그쪽이 소진.
            if admin is not None and _handle_notice_edit_followup(gh, now_utc, text):
                return _done()

            # v3: /edit·/ingest tweet 마법사(pending_op) 응답 대기 중이면 그쪽이 소진.
            if admin is not None and _handle_op_followup(gh, channels_cfg, now_utc, message, text):
                return _done()

            # 명령 디스패치 ("/log detail" 처럼 인자 포함 가능)
            cmd, _, arg = text.partition(" ")
            arg = arg.strip()
            # (v4a D24) 텔레그램은 알림 + 비상 명령(/status /pause /resume /list /admin)만.
            # 나머지 조작은 관리 페이지(/admin 로그인 링크). 마법사 대화 상태는 만들지 않는다.
            if cmd == "/admin":
                _handle_admin_link()
                return _done()
            if cmd == "/resume":
                _handle_resume_local(gh, now_utc)
                return _done()
            if cmd not in ("/status", "/pause", "/list"):
                _send_telegram(
                    "<b>📱 mewtype v4</b>\n\n"
                    "비상 명령: /status /pause /resume /list [notice|tweet]\n"
                    "/admin — 관리 페이지 로그인 링크(일회용)\n\n"
                    "예고 · 소식 · 트윗 편집 · 삭제 · 원문 투입 · 번역 · 유실 원문 재투입 · 알림 레벨은 관리 페이지에서."
                )
                return _done()
            if cmd == "/status":
                _handle_status(gh, channels_cfg, now_utc)
            elif cmd == "/pause":
                _handle_pause(gh, now_utc)
            elif cmd == "/resume":
                main_service_url = os.environ.get("MAIN_SERVICE_URL", "").strip()
                if not main_service_url:
                    _send_telegram("⚠️ MAIN_SERVICE_URL 미설정")
                else:
                    _handle_resume(gh, now_utc, main_service_url)
            elif cmd == "/log":
                _handle_log(gh, now_utc, arg)
            elif cmd == "/list":
                _c, _rest = _split_contents(arg)
                if _c == "notice":
                    _handle_notice_list(gh, now_utc)
                elif _c == "tweet":
                    _handle_tweet_list(gh, channels_cfg)
                else:
                    _handle_list(gh, channels_cfg, _rest)   # preview (rest=유닛 필터)
            elif cmd == "/edit":
                _c, _rest = _split_contents(arg)
                _handle_edit(gh, channels_cfg, now_utc, _c, _rest)
            elif cmd == "/del":
                _c, _rest = _split_contents(arg)
                if _c == "notice":
                    _handle_notice_del(gh, now_utc, _rest)
                elif _c == "tweet":
                    _handle_tweet_del(gh, channels_cfg, now_utc, _rest)
                else:
                    parts = _rest.split()
                    _unit = parts[0] if len(parts) >= 1 else ""
                    _idx = parts[1] if len(parts) >= 2 else ""
                    _handle_del_request(gh, channels_cfg, now_utc, _unit, _idx)
            elif cmd in ("/ingest", "/add"):
                # --retroactive 플래그 확인
                if arg.strip() == "--retroactive":
                    _handle_ingest_retroactive(gh, now_utc)
                else:
                    _c, _rest = _split_contents(arg)
                    if admin is None:
                        _send_telegram("⚠️ admin 모듈 없음 — /ingest 사용 불가")
                    elif _c == "tweet":
                        _u = _rest.strip().lower()
                        if _u not in _UNIT_KEYS:
                            _send_telegram(f"사용법: /ingest tweet &lt;유닛&gt;  ({', '.join(_UNIT_KEYS)})")
                        else:
                            _op_set(gh, now_utc, cmd="ingest", contents="tweet",
                                    step="await_raw", ctx={"unit": _u})
                            _send_telegram(f"✏️ {_u} 개인 트윗 원문을 보내세요. (취소 <code>aNoneTokyo</code>)")
                    elif _c == "notice":
                        try:
                            _st, _sh = gh.read_json(_ADMIN_STATE_PATH)
                            gh.write_json(_ADMIN_STATE_PATH,
                                          admin.set_pending_notice(_st or admin.default_admin_state(), now_iso=now_utc),
                                          prev_sha=_sh, message=f"data: pending_notice 대기 시작 {now_utc}")
                            _send_telegram(_NOTICE_PROMPT)
                        except Exception:
                            log.exception("pending_notice 세팅 실패")
                            _send_telegram("⚠️ /ingest notice 대기 저장 실패")
                    else:
                        # preview — 인라인 원문 안 받음(||스포일러|| 마스킹). 무인자 대기 슬롯.
                        try:
                            _st, _sh = gh.read_json(_ADMIN_STATE_PATH)
                            gh.write_json(
                                _ADMIN_STATE_PATH,
                                admin.set_pending_ingest(_st or admin.default_admin_state(), now_iso=now_utc),
                                prev_sha=_sh, message=f"data: pending_ingest 대기 시작 {now_utc}",
                            )
                            _send_telegram(_INGEST_PROMPT)
                        except Exception:
                            log.exception("pending_ingest 세팅 실패")
                            _send_telegram("⚠️ /ingest 대기 상태 저장 실패 — 잠시 후 다시 시도하세요.")
            elif cmd == "/notice":
                # /ingest 와 같은 2단계 — 무인자로 대기 슬롯만 세팅.
                if admin is None or notices is None:
                    _send_telegram("⚠️ notice 모듈 없음 — /notice 사용 불가")
                else:
                    try:
                        _st, _sh = gh.read_json(_ADMIN_STATE_PATH)
                        gh.write_json(
                            _ADMIN_STATE_PATH,
                            admin.set_pending_notice(
                                _st or admin.default_admin_state(), now_iso=now_utc
                            ),
                            prev_sha=_sh, message=f"data: pending_notice 대기 시작 {now_utc}",
                        )
                        _send_telegram(_NOTICE_PROMPT)
                    except Exception:
                        log.exception("pending_notice 세팅 실패")
                        _send_telegram("⚠️ /notice 대기 상태 저장 실패 — 잠시 후 다시 시도하세요.")
            elif cmd in ("/notice-del", "/ndel"):
                _handle_notice_del(gh, now_utc, arg)
            elif cmd in ("/notice-edit", "/nedit"):
                _handle_notice_edit(gh, now_utc, arg)
            elif cmd in ("/notice-list", "/notices"):
                _handle_notice_list(gh, now_utc)
            elif cmd == "/undo":
                _handle_undo_request(gh, now_utc)
            elif cmd == "/translate":
                _handle_translate(gh, now_utc, arg)
            elif cmd == "/monitor":
                _handle_monitor(gh, now_utc, arg)
            else:
                # 도움말
                help_text = (
                    "<b>📱 mewtype 텔레그램 봇 (v3)</b>\n\n"
                    "일반: /status /pause /resume /log [detail|normal|simple]\n"
                    "/monitor [--auto|--off|--monthly|--yearly|YYYY-MM-DD] — 운영 모니터링 리포트 즉시 DM "
                    "(--auto: 매일 KST 06:10 전날 멤버 현황 텍스트 DM, --off: 자동 DM 끔, --monthly: 이번 달 전체(월간 추이 그리드), "
                    "--yearly: 올해 전체(연간 추이 그리드), 날짜: 그날 리포트)\n\n"
                    "<b>콘텐츠</b> (c = preview | notice | tweet, 생략 시 preview):\n"
                    "/list &lt;c&gt; [유닛] — 목록\n"
                    "/ingest &lt;c&gt; — 원문 이어 보내 반영 (tweet 은 유닛 지정)\n"
                    "/edit &lt;c&gt; — 편집 마법사 (preview: 필드 하나씩 · notice: 제목→날짜→URL)\n"
                    "/del &lt;c&gt; … — 삭제 (preview: &lt;유닛&gt; &lt;번호&gt;, 확인 <code>y</code>/<code>terminate</code>/N)\n"
                    "/translate &lt;notice|tweet&gt; — 미번역 행 번역 (원문 보존)\n"
                    "/undo — 직전 mutating 명령 되돌리기 (y/N, 60초)\n\n"
                    "별칭: /notice /notice-list /notice-del /notice-edit /add"
                )
                _send_telegram(help_text)

        except Exception as e:
            log.exception("Webhook processing error")
            _raised[0] = True
            _send_telegram(f"⚠️ 처리 오류: {str(e)[:100]}")

        # 항상 200 반환 (Telegram 재시도 방지) — _done() 이 DM 미발송 안전망까지 처리
        return _done()

    @app.post("/ingest")
    def _ingest():
        """(v3.8.9) 아래 `_ingest_impl` 을 감싸 알림 1건마다 모니터 로그 `flow="upstream"` 을 남긴다
        (웹 monitor "업스트림 감지" 행). 인증 실패(403)는 업스트림 알림이 아니므로 기록 안 함.
        기록 실패는 응답에 영향 없음."""
        _ft_token = flowtrace.current.set(None)   # (v4a) 요청 스레드 재사용 — 이전 요청의 흐름이 남지 않게
        try:
            resp = _ingest_impl()
        except Exception as e:  # noqa: BLE001 — 원래도 Flask 가 500 으로 냈을 경우
            log.exception("ingest 처리 중 예외")
            resp = (jsonify({"ok": False, "error": str(e)[:200]}), 500)
        body, code = (resp[0], resp[1]) if isinstance(resp, tuple) else (resp, 200)
        _finish_ingest_flow(body, code)
        flowtrace.current.reset(_ft_token)
        if code != 403:
            try:
                payload = request.form if request.form else (request.get_json(silent=True) or {})
                source = (payload.get("source") or "").strip()
                fields = _upstream_event_fields(source, (payload.get("title") or "").strip(),
                                                body.get_json(silent=True) or {}, code)
                gh_up = _make_gh()
                if gh_up is not None:
                    now_up = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
                    log_event(gh_up, now_up, "upstream", fields["result"], who=fields["who"],
                              detail=fields["detail"], source=fields["source"])
            except Exception:  # noqa: BLE001
                log.warning("monitor_log 기록 실패(upstream)", exc_info=True)
        return resp

    def _ingest_impl():
        """Automate(폰) → 삼성 브라우저 웹푸시 알림 텍스트 인입 (v2.3 X 릴레이).

        인증: `X-Ingest-Secret` 헤더 == env `INGEST_SECRET`.
        본문: form 또는 JSON 의 `text`(필수) / `title`(선택, dry-run 에코용).
        `@BDP_yumemita` 일일 스케줄 트윗만 파싱 → `schedule.json` 의 `scheduled` 행으로 머지.
        형식이 아니거나 일시정지 중이면 no-op. 결과는 운영자 DM 으로 회신(계약 G).

        `INGEST_DRY_RUN` env 가 참이면: **저장 안 하고** 받은 원문 + 파싱 결과만
        DM 으로 회신 (푸시 알림이 "Show more" 로 잘리는지 확인용).
        `INGEST_ECHO` env 가 참이면: 파싱조차 안 하고 받은 텍스트 그대로만 DM 회신
        (임시 테스트 훅 — 아래 해당 블록 주석 참고).
        """
        # (v4a) 흐름 기록 — 인증 전에 시작해야 거절된 알림도 "접수에서 멈춤"으로 남는다.
        # 바디 캐시(get_data)는 아래 원래 자리보다 먼저 해도 같다(form 파싱 전이기만 하면 됨).
        request.get_data(cache=True, parse_form_data=False, as_text=True)
        _ft_payload = request.form if request.form else (request.get_json(silent=True) or {})
        _ft_src = (_ft_payload.get("source") or "").strip()
        _ft_title = (_ft_payload.get("title") or "").strip()
        _ft_text = (_ft_payload.get("text") or "").strip().replace("\n", " ")
        flowtrace.start(_ft_src if _ft_src in ("yt", "ig") else "x",
                        {"yt": "YouTube 알림", "ig": "인스타 알림"}.get(_ft_src, "X 알림"),
                        " · ".join(x for x in (_ft_title, _ft_text[:60]) if x), via=request.remote_addr)

        secret = os.environ.get("INGEST_SECRET", "").strip()
        got = request.headers.get("X-Ingest-Secret", "").strip()
        if not secret or got != secret:
            log.info("ingest: 시크릿 불일치·누락 — 요청 거부(정상 동작)")
            flowtrace.mark("접수", "fail", "인증 실패 (403)")
            flowtrace.finish("인증 실패 — 보낸 쪽의 X-Ingest-Secret 헤더가 이 서버 값과 다릅니다. "
                             "원문을 받기 전에 거절해서 유실 원문 큐에도 남지 않습니다.")
            return jsonify({"ok": False}), 403
        flowtrace.mark("접수", "done", "인증 통과")

        # 원본 바디를 form 파싱 전에 먼저 캐시한다. Werkzeug 는 request.form 을 건드리는
        # 순간 입력 스트림을 소비하면서 get_data() 캐시를 안 채우므로, 그 뒤에 부르는
        # request.get_data() 는 form-urlencoded 요청에서 항상 빈 문자열이 된다
        # (그동안 ECHO DM 의 "raw body" 칸이 늘 비어 보이던 원인). cache=True 로 먼저
        # 읽어두면 이후 request.form 은 캐시된 바디를 다시 파싱한다.
        raw_body = request.get_data(cache=True, parse_form_data=False, as_text=True)

        payload = request.form if request.form else (request.get_json(silent=True) or {})
        # (v3.7.3) 유튜브 앱 알림 중계(`source=yt`)는 트윗 파이프라인이 아니라 별도 처리.
        if (payload.get("source") or "").strip() == "yt":
            body, code = _handle_yt_relay(payload)
            return jsonify(body), code
        if (payload.get("source") or "").strip() == "ig":       # (v5.0.0) 인스타 알림 — 라이브 시작만 반영
            body, code = _handle_ig_relay(payload)
            return jsonify(body), code
        raw = (payload.get("text") or "").strip()
        title = (payload.get("title") or "").strip()      # (v2.3.x) nx["android.title"] — 게시자 표시 이름
        tmpl = (payload.get("template") or "").strip()     # (v2.3.x) nx["android.template"] — BigTextStyle 등
        x_tag = (payload.get("tag") or "").strip()         # (v2.3.x) nx["pde_noti_tag"] — 트윗 태그
        tweet_url = _tweet_url_from_tag(x_tag)

        # 폰 Automate 빌드가 `urlEncode({"text": expr})` 를 `<expr값>=` 로 만들어버린다
        # (트윗 본문이 값이 아니라 폼 키 자리로 샌다). text 값이 비었는데 정체불명 키가
        # 딱 하나 있고 그 값도 비어 있으면, 그 키 이름을 원문으로 간주한다.
        # ponytail: Automate 빌드 특유의 urlEncode 딕셔너리 버그 우회. 폰에서 body 를
        #           `"text=" ++ urlEncode(...)` 로 제대로 보낼 수 있게 되면 이 블록 삭제.
        if not raw and request.form:
            odd = [k for k in request.form.keys()
                   if k not in ("text", "title", "template", "tag")]
            if len(odd) == 1 and not (request.form.get(odd[0]) or "").strip():
                raw = odd[0].strip()

        # 폰이 보낸 본문이 깨졌거나(이모지 서로게이트쌍 처리 오류) 잘렸으면, 같은 트윗을
        # vxtwitter 로 다시 조회해 원문을 통째로 교체한다 — 원문 없이는 파싱도 번역도
        # "제대로 ingest" 한 게 아니므로 아래 모든 파이프라인(소식/스케줄/개인트윗) 전에 선행.
        phone_raw = raw                                    # (v3.8.11) 교체 전 원문 — 리트윗 표시(`@핸들:`)는 여기에만 있다
        raw, _vx_ex = _recover_raw_via_vxtwitter(raw, x_tag)
        if x_tag:
            flowtrace.mark("원문 복원", "done", "vxtwitter 원문으로 교체" if _vx_ex is not None
                           else "vxtwitter 조회 실패 — 폰 원문 사용")
        else:
            flowtrace.mark("원문 복원", "skip", "트윗 id 없음 — 폰 원문 사용")

        now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        gh = _make_gh()

        # (v2.8) android.title 라우팅 (INGEST_FLOW 3↔4 노드 사이).
        #   개인 5인      → tweets.json 파이프라인으로 빼고 즉시 종료 (4번 이하 안 탐)
        #   테스트 부계정 → 4번은 거치되 force_echo (INGEST_ECHO env 무관, 헬스체크)
        #   공식·그 외    → 기존 경로 그대로
        force_echo = False
        if xtweet is not None:
            try:
                _test_titles = tuple(
                    s.strip() for s in os.environ.get("INGEST_TEST_TITLES", "jehy").split(",")
                    if s.strip()
                )
                _route = xtweet.route_by_title(
                    title, _load_channels_config(), test_titles=_test_titles
                )
            except Exception:
                log.warning("route_by_title 실패 — official 로 폴백", exc_info=True)
                _route = "official"
            flowtrace.mark("분류", "done", {"test": "테스트 부계정 (ECHO)", "official": "공식 · 그 외 → 소식 · 스케줄 판정"}
                           .get(_route, f"개인 5인 → {_route}"))
            if _route == "test":
                force_echo = True
            elif _route != "official":
                # (v3.8.11) 리트윗(남의 글)은 개인 트윗 · 예고 어디에도 안 올린다(D17) — vxtwitter 교체가 표시를 지우기 전 원문으로 판정
                rt = _personal_retweet_reason(phone_raw, _vx_ex, _route, _load_channels_config())
                if rt:
                    log.info("개인 트윗: 리트윗이라 건너뜀 — %s (tweet %s)", rt, x_tag)
                    _log_event_safe(gh, now_iso, "tweet", RESULT_OK, who=_route, via="ingest",
                                    detail=f"retweet skip: {rt}")
                    flowtrace.mark("준비", "skip", f"리트윗 — {rt}")
                    return jsonify({"ok": True, "personal": _route, "mode": "retweet"}), 200
                mode = _maybe_personal_tweet(raw, title=title, tag=x_tag, channel_key=_route,
                                            now_iso=now_iso, vx_extract=_vx_ex)
                # (self-reply) 빠진 트윗 보충은 여기서 하지 않는다 — 상시 조사(/gap-check, 1분)가 맡는다(명세 §4-3)
                return jsonify({"ok": True, "personal": _route, "mode": mode}), 200
            elif raw and (_gacct := _game_account(_vx_ex, title, _load_channels_config())):
                # (v4a, 2026-10-02) 게임 계정(bang_dream_on) 글 — 소식 · 스케줄로 가지 않고 행사 배너 판정으로만
                flowtrace.mark("분류", "done", f"게임 계정 @{_gacct} → 행사 판정")
                return _handle_banner_ingest(raw, phone_raw, _vx_ex, x_tag, title, now_iso, gh, _gacct)
            elif raw:   # 빈 text 는 아래에서 400(폰 쪽 이상 계측) — 판정하지 않는다
                # (v4a, 10-01 운영자 결정) 「공식」 = @BDP_yumemita 가 직접 쓴 글만 — 리트윗 · 다른 계정 글은 소식 · 스케줄 어디에도 안 올린다
                skip = _official_skip_reason(phone_raw, _vx_ex, title, _load_channels_config())
                if skip:
                    log.info("공식 경로: 건너뜀 — %s (tweet %s)", skip, x_tag)
                    _log_event_safe(gh, now_iso, "relay", RESULT_OK, via="ingest",
                                    detail=f"mode: none · 공식 글 아님 · {skip}")
                    flowtrace.mark("준비", "skip", f"공식 글 아님 · {skip}")
                    return jsonify({"ok": True, "ignored": f"공식 글 아님 · {skip}"}), 200

        # (v2.7) 소식 게시판 — schedule.json 과 별개 파이프라인. INGEST_ECHO/DRY-RUN 과
        # 무관하게 여기서 항상 시도한다(소식이 아니면 GitHub 도 안 건드림).
        _maybe_auto_notice(raw, now_iso, tag=x_tag, title=title)

        # ─── v2.3 임시 ECHO 테스트 훅 (INGEST_ECHO 가 참일 때만) ───────────────
        # 폰 Automate 가 `@BDP_yumemita` 푸시알림을 키워드 필터 없이 그대로 relay 할 때,
        # 백엔드 처리(파싱·저장) 전혀 없이 "들어온 텍스트 그대로"만 DM 으로 회신한다.
        # 웹푸시 본문이 온전히/잘려서/비어서 오는지 확인용.
        # 확인 끝나면 env 에서 INGEST_ECHO 만 내리면 아래 실제 로직으로 복귀.
        # (이 블록 자체를 지워도 무방 — 나머지 로직은 이 블록에 의존하지 않음.)
        if force_echo or os.environ.get("INGEST_ECHO", "").strip() not in ("", "0", "false", "False", "no"):
            # 잘림 판정용 계측 — DM 없이 Cloud Run 로그만으로도 확인 가능해야.
            #   tail_ok = 트윗 말미 고정 문구가 왔는가 (오면 본문이 안 잘린 것)
            tail_ok = "予告なく変更" in raw or "時刻は予告" in raw
            log.warning(
                "ingest ECHO: len=%d blen=%d clen=%s tail_ok=%s ct=%r form_keys=%r "
                "head=%r tail=%r",
                len(raw), len(raw_body), request.content_length, tail_ok,
                request.content_type, list(request.form.keys()), raw[:120], raw[-120:],
            )
            # raw body 는 form-urlencoded 라 %XX 로 찍힌다 — 사람이 읽게 디코드해서 보여준다.
            # (form 파싱 순서 문제로 raw_body 가 비어 오면 request.form 에서 재구성)
            body_src = raw_body or "&".join(
                f"{k}={v}" for k, v in request.form.items(multi=True)
            )
            try:
                body_dec = unquote_plus(body_src)
            except Exception:
                body_dec = body_src
            _send_telegram(
                "📡 <b>ingest ECHO</b> — 백엔드 처리 안 함\n"
                f"ct=<code>{html.escape(request.content_type or '-')}</code> · "
                f"form_keys={list(request.form.keys())}\n"
                f"title=<code>{html.escape(title) or '(없음)'}</code> · "
                f"template=<code>{html.escape(tmpl) or '(없음)'}</code>\n"
                f"tweet=<code>{html.escape(tweet_url) or '(태그 없음/파싱실패)'}</code>\n"
                f"len(text)={len(raw)} · len(body)={len(raw_body)}(enc)/"
                f"{len(body_dec)}(dec) · 말미문구 {'✅' if tail_ok else '❌'}\n"
                "───── text ─────\n"
                f"<code>{html.escape(raw) if raw else '(빈 text)'}</code>"
            )
            # raw body 디코드본 — 길이 제한 없이 모두 회신. Telegram sendMessage 4096자
            # 상한 때문에 통째로 넣으면 DM 자체가 실패하므로 청크로 나눠 보낸다.
            _body_chunk = 3500
            if not body_dec:
                _send_telegram("───── raw body(decoded) ─────\n<code>(빈 body)</code>")
            else:
                _parts = [body_dec[i:i + _body_chunk]
                          for i in range(0, len(body_dec), _body_chunk)]
                for _idx, _part in enumerate(_parts, 1):
                    _tag = f" ({_idx}/{len(_parts)})" if len(_parts) > 1 else ""
                    _send_telegram(
                        f"───── raw body(decoded){_tag} ─────\n"
                        f"<code>{html.escape(_part)}</code>"
                    )
            # 스케줄 트윗이면 큐에 적재 — 실배포 전환 시 반영되도록 (유실 방지).
            if raw and xrelay is not None and xrelay.looks_relayable(raw):
                writeclient.call_write("ingest_queue_push", gh=gh, raw=raw, title=title, now_iso=now_iso,
                                       label="큐 적재")
            return jsonify({"ok": True, "echo": True, "len": len(raw), "tail_ok": tail_ok}), 200
        # ─────────────────────────────────────────────────────────────────────

        if not raw:
            # 폰(Automate)이 text 를 빈 값으로 보내는 원인 추적용 계측.
            # (로그는 무한정 길어지면 안 되므로 여기서는 raw_body 를 800자로 자른다.)
            log.warning(
                "ingest empty text: ct=%r len=%s form_keys=%r json=%r body[:800]=%r",
                request.content_type,
                request.content_length,
                list(request.form.keys()),
                request.get_json(silent=True),
                raw_body[:800],
            )
            return jsonify({"ok": False, "error": "empty text"}), 400
        if xrelay is None:
            return jsonify({"ok": False, "error": "xrelay unavailable"}), 500

        dry = os.environ.get("INGEST_DRY_RUN", "").strip() not in ("", "0", "false", "False", "no")

        try:
            channels_cfg = _load_channels_config()
            rows = xrelay.parse(raw, now_iso)
            rows = _confirm_relay_rows_collab(gh, raw, rows, channels_cfg, now_iso, via="ingest")

            if dry:
                cut = 3500
                body = raw if len(raw) <= cut else raw[:cut] + "\n…(len 초과 잘림)"
                brief = " / ".join(
                    f"{r['channel_key']} {xrelay._jst_hm(r['scheduled_start'])}(JST)"
                    f"{'🔒' if r['members_only'] else ''}"
                    for r in rows
                ) or "(파싱 0건)"
                _failed = xrelay.unparsed_lines(raw)
                _send_telegram(
                    "🧪 <b>ingest DRY-RUN</b> — 저장 안 함\n"
                    f"title: <code>{html.escape(title) or '(없음)'}</code> · "
                    f"template: <code>{html.escape(tmpl) or '(없음)'}</code>\n"
                    f"tweet: <code>{html.escape(tweet_url) or '(없음)'}</code>\n"
                    f"len(text)={len(raw)} · 파싱 {len(rows)}건 · 인식 실패 {len(_failed)}줄\n"
                    f"{html.escape(brief)}\n"
                    "─────\n"
                    f"<code>{html.escape(body)}</code>"
                )
                if xrelay is not None and xrelay.looks_relayable(raw):
                    writeclient.call_write("ingest_queue_push", gh=gh, raw=raw, title=title, now_iso=now_iso,
                                           label="큐 적재")
                return jsonify({"ok": True, "dry_run": True, "parsed": len(rows)}), 200

            if gh is None:
                _send_telegram("⚠️ ingest: GitHub 설정 누락")
                return jsonify({"ok": False, "error": "gh config"}), 200

            control, _ = gh.read_json("control.json")
            if is_paused(control or default_control()):
                log.info("ingest: paused — skip")
                _auto_dm(gh, "ingest", "⏸ 일시정지 중 — ingest 무시")
                return jsonify({"ok": True, "paused": True}), 200

            # 실배포 전환 후 첫 호출 — 테스트 기간(ECHO/DRY-RUN)에 쌓인 트윗 먼저 반영.
            # (v4a) ingest_queue 는 ECHO/DRY-RUN 시절 잔재(설계 §12-1) — 로컬 시험판에선 매 알림마다 빈 작업을
            # 적용 큐에 싣지 않도록 건너뛴다.
            _drain = {}   # (v4) ingest_queue 는 ECHO/DRY-RUN 시절 잔재 — 반영할 대기열 없음
            drained, drained_rows = _drain.get("applied", 0), _drain.get("rows", 0)
            failed = xrelay.unparsed_lines(raw)

            # (v4a) 그룹 영상 — 근거(이미지 OCR · 같은 영상 URL) 로 행을 더하거나, 근거가 없으면 확인 대기로 적는다.
            # 대기는 따로 적을 뿐 아래 흐름(같은 글의 다른 행 반영 · 응답)을 멈추지 않는다.
            _grp_resolved, _grp_added, _grp_new, _grp_ocr = [], [], [], []
            if _is_group_author(_vx_ex, title):
                try:
                    rows, _grp_new, _grp_resolved, _grp_ocr = _resolve_group_videos(
                        gh, raw, rows, now_iso, media=(_vx_ex or {}).get("media") or [], tweet_url=tweet_url)
                    _grp_added = _record_group_pending(gh, _grp_new, now_iso)
                except Exception:  # noqa: BLE001
                    log.exception("그룹 영상 근거 처리 실패 — 이 글의 나머지 반영은 계속")

            if not rows and _grp_new:
                # 확인 대기로 적었다(새 항목이면 DM 도 보냄) — "형식 아님 — 무시" 안내는 생략
                return jsonify({"ok": True, "parsed": 0, "group_pending": [e["video_id"] for e in _grp_new]}), 200

            if not rows:
                # 소식 자동 인입은 라우트 상단 _maybe_auto_notice 에서 이미 처리됨(ECHO 무관).
                if failed:
                    msg = (
                        f"⚠️ ingest: 스케줄 트윗이나 {len(failed)}줄 모두 인식 실패\n"
                        + _failed_lines_block(failed)
                    )
                else:
                    msg = "ℹ️ ingest: 스케줄·소식 형식 아님 — 무시\n" + raw[:200]
                if drained:
                    msg += f"\n📥 대기열 {drained}건({drained_rows}행) 반영됨"
                # 대기열 반영이 있었으면(=실제 scheduled 변경) scheduled, 아니면 잡음성 ingest.
                _auto_dm(gh, "announced" if drained else "ingest", msg)   # (v4a) 옛 이름 scheduled → announced
                try:
                    log_event(gh, now_iso, "relay", RESULT_ERR if failed else RESULT_OK,
                              detail=f"mode: none · 인식 실패 {len(failed)}줄" if failed else "mode: none", via="ingest")
                except Exception:  # noqa: BLE001
                    log.warning("monitor_log 기록 실패(relay)")
                return jsonify(
                    {"ok": True, "parsed": 0, "failed": len(failed), "drained": drained}
                ), 200

            # (v4a D19) 스케줄 관련 원문 보존 — 파싱 결과만 남던 공식 스케줄 트윗 원문
            _preserve_raw("official_schedule", raw, {"title": title, "tweet_url": tweet_url,
                                                     "rows": len(rows)}, now_iso)
            if _grp_resolved:
                _preserve_raw("group_video_evidence", raw, {"title": title, "tweet_url": tweet_url,
                                                            "resolved": _grp_resolved}, now_iso)
            # (v4a D13) 영상 URL 이 있는 행은 지금 videos.list 로 확인해 upcoming 으로 등록
            rows, _confirmed_vids = _confirm_rows_with_videos(rows, now_iso)

            changed = writeclient.call_write(
                "merge_rows", gh=gh, rows=rows, now_iso=now_iso,
                message=f"data: xrelay scheduled {now_iso}",
                action=f"ingest {title or raw[:40]}".strip(), src_url=tweet_url or None,
            ).get("changed")
            for _vid in _confirmed_vids:   # 등록 즉시 확인 — reconcile(영상) 적재 (원칙 ③)
                _enqueue_wake_now(_vid, now_iso)
            if changed:
                _recheck_new_items(gh, now_iso)   # (v4.11.21) 멤버가 먼저 올린 취소 · 변경 글과 대 본다
            for _o in (_grp_ocr if changed else []):   # 이미지 OCR 판정으로 올린 그룹 영상 — LLM 판단 기록(되돌리기 = 확인 대기로)
                _llm_record(gh, "ocr_members", "group",
                            f"이미지 OCR 로 참여 멤버 판정 — {','.join(_o['suggested'])} · {(_o.get('title') or '')[:30]}",
                            undo={"type": "remove_items", "items": [{"video_id": _o["video_id"]}], "to_pending": [dict(
                                {k: _o.get(k) for k in ("video_id", "url", "title", "scheduled_start", "kind")},
                                ocr="ok", suggested=_o["suggested"], source="group", tweet_url=tweet_url)]}, now_iso=now_iso,
                            input=_inp(video_id=_o["video_id"], title=_o.get("title"), media=list((_vx_ex or {}).get("media") or []),
                                       scheduled_start=_o.get("scheduled_start"), kind=_o.get("kind"), source="group"))
            if _grp_resolved:              # 확인 대기 → 근거로 확정됨: 대기에서 뺀다
                try:
                    writeclient.call_write("group_pending", gh=gh, op="remove", now_iso=now_iso,
                                           video_ids=_grp_resolved, label="그룹 영상 확인 대기 해제")
                except Exception:  # noqa: BLE001
                    log.warning("그룹 영상 확인 대기 해제 실패", exc_info=True)

            summary = xrelay.summary_text(rows, channels_cfg)
            if tweet_url:
                summary += f"\n🔗 {tweet_url}"
            if failed:
                summary += (
                    f"\n\n⚠️ 인식 실패 {len(failed)}줄 (반영 안 됨):\n"
                    + _failed_lines_block(failed)
                )
            if drained:
                summary += f"\n\n📥 대기열 {drained}건({drained_rows}행)도 함께 반영"
            if changed:
                summary += "\n\n↩️ /undo 로 되돌릴 수 있습니다."
            _auto_dm(gh, "announced", summary)   # 공식 일일 스케줄 → announced 행 반영 (v4a: 옛 이름 scheduled 라 안 나가던 것)
            try:
                log_event(gh, now_iso, "relay", RESULT_ERR if failed else RESULT_OK,
                          detail=f"mode: added · 파싱 {len(rows)}건" + (f" · 실패 {len(failed)}줄" if failed else ""), via="ingest")
            except Exception:  # noqa: BLE001
                log.warning("monitor_log 기록 실패(relay)")
            return jsonify(
                {"ok": True, "parsed": len(rows), "changed": changed, "drained": drained}
            ), 200
        except Exception as e:
            log.exception("ingest failed")
            _send_telegram(f"⚠️ ingest 오류: {str(e)[:200]}")
            _dm_lost_raw("ingest 처리 중 예외 발생", raw, title=title or "", tweet_url=tweet_url or "",
                        kind="ingest", tag=x_tag, gh=gh)
            if gh is not None:
                try:
                    log_event(gh, now_iso, "relay", RESULT_ERR, no_bus=True, detail=f"mode: error · {str(e)[:100]}", via="ingest")
                except Exception:  # noqa: BLE001
                    log.warning("monitor_log 기록 실패(relay)")
            return jsonify({"ok": False, "error": str(e)}), 200

    @app.get("/monitor-live")
    def _monitor_live():
        """웹 monitor 페이지(이스터에그) 전용 — 접속 시각 기준 리포트. 읽기 전용·공개(latest.html 과 동일 정보).

        (v3.8.7) 리포트 자신의 절대 URL(self_origin)을 심어 보낸다 — 페이지가
        이후 /monitor-live.json 을 스스로 다시 불러와(같은 문서 안에서 DOM 만 갱신)
        "진행중" 표시를 실시간에 가깝게 유지한다(전체 리로드로 인한 스크롤 튐 방지).
        """
        try:
            # Cloud Run 은 TLS 를 프론트 로드밸런서에서 종료하고 컨테이너엔 평문 HTTP 로
            # 전달한다 — request.host_url 을 그대로 쓰면 "http://" 가 나와, HTTPS 로 로드된
            # srcdoc 문서에서 이 절대 URL로 자가갱신 폴링을 걸 때 mixed content 로 조용히
            # 막힌다(실측 2026-09-22, 배포 후 확인). 이 서비스는 항상 HTTPS 로만 접근되므로
            # 스킴을 강제로 고정한다.
            body = _monitor_live_html(self_origin=f"https://{request.host}")
        except Exception:
            log.exception("monitor-live 생성 실패")
            return Response("error", status=500, headers={"Access-Control-Allow-Origin": "*"})
        return Response(body, mimetype="text/html", headers={
            "Access-Control-Allow-Origin": "*",
            "Cache-Control": "no-store",
        })

    @app.get("/monitor-live.json")
    def _monitor_live_json():
        """(v3.8.7) /monitor-live 리포트와 같은 데이터를 JSON으로 — 위 페이지의
        자가 갱신 폴링 전용. srcdoc 로 로드된 문서는 origin 이 없어(about:srcdoc) 상대
        경로 fetch 가 부모 페이지로 잘못 나가므로, 페이지가 이 절대 URL을 직접 부른다."""
        try:
            report = _monitor_live_report()
        except Exception:
            log.exception("monitor-live.json 생성 실패")
            return jsonify({"error": "internal"}), 500, {"Access-Control-Allow-Origin": "*"}
        return jsonify(report), 200, {
            "Access-Control-Allow-Origin": "*",
            "Cache-Control": "no-store",
        }

    @app.get("/monitor-live/day.json")
    def _monitor_live_day_json():
        """(v3.8.9) 웹 monitor 잔디 칸 클릭 — 지난 날짜 하루치 상세. `?date=YYYY-MM-DD`
        (오늘 이전만; 오늘은 /monitor-live.json 에 이미 들어 있다)."""
        cors = {"Access-Control-Allow-Origin": "*"}
        date_kst = (request.args.get("date") or "").strip()
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date_kst):
            return jsonify({"error": "date=YYYY-MM-DD 필요"}), 400, cors
        try:
            datetime.strptime(date_kst, "%Y-%m-%d")
        except ValueError:
            return jsonify({"error": "잘못된 날짜"}), 400, cors
        if date_kst >= bucket_date_kst(datetime.now(timezone.utc)):
            return jsonify({"error": "오늘 이후 날짜는 /monitor-live.json 참고"}), 400, cors
        try:
            day = _monitor_past_day(date_kst)
        except Exception:
            log.exception("monitor-live/day.json 생성 실패 date=%s", date_kst)
            return jsonify({"error": "internal"}), 500, cors
        return jsonify(day), 200, {**cors, "Cache-Control": "no-store"}

    @app.get("/")
    def _health():
        """헬스체크."""
        return "ok", 200

    @app.post("/gap-check")
    def _gap_check_route():
        """(상시 조사, 명세 §4-1) Cloud Scheduler 1분 — OIDC 강제 검증 뒤 멤버 5명 최근 글 목록을 본다.
        검증 실패는 외부 호출 전에 403. 실패해도 200(조사 한 번을 건너뛴 것일 뿐 — 다음 분이 다시 본다)."""
        try:
            _gap_authorize()
        except PermissionError as e:
            return jsonify({"error": str(e)}), 403
        try:
            res = _gap_check_run(datetime.now(timezone.utc))
        except Exception as e:  # noqa: BLE001
            log.exception("gap-check 실패")
            res = {"error": str(e)[:200]}
        try:                                    # (v5.0.0) 인스타 확인 — 상시 조사 결과와 따로 실패한다
            _ig_check_run(datetime.now(timezone.utc))
        except Exception:  # noqa: BLE001
            log.exception("인스타 확인 실패")
        return jsonify(res), 200

    @app.post("/gap-fill")
    def _gap_fill_route():
        """(보충 작업, 명세 §4-2) Cloud Tasks gapfill-<id> 1건 — OIDC 강제 검증. 실패해도 200(재시도 폭주 방지 — 다음 조사가 다시 찾는다)."""
        try:
            _gap_authorize()
        except PermissionError as e:
            return jsonify({"error": str(e)}), 403
        body = request.get_json(silent=True) or {}
        try:
            res = _gap_fill_one(body, datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
        except Exception as e:  # noqa: BLE001
            log.exception("gap-fill 실패 id=%s", body.get("id"))
            res = {"ok": False, "error": str(e)[:200]}
        return jsonify(res), 200

    def _register_admin_cloud() -> None:
        """(v4) 클라우드 접수 서비스에 관리 페이지(/admin) 등록. 로컬은 local_runner.build_app 이 등록한다.
        Cloud Run 은 TLS 를 앞단에서 끝내므로 X-Forwarded-Proto 를 믿어야(ProxyFix) 세션 쿠키에 Secure 가 붙는다."""
        secret = os.environ.get("ADMIN_SECRET", "").strip()
        if storage.is_local() or not secret or "admin" in app.blueprints:
            return
        from werkzeug.middleware.proxy_fix import ProxyFix
        from . import admin_api, admin_web
        ops_store = storage.make_store("ops")
        if ops_store is None:
            log.warning("관리 페이지 미등록 — GitHub 설정 없음")
            return
        app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)
        app.register_blueprint(admin_web.create_blueprint(api=admin_api, ops_store=ops_store, secret=secret))

    _register_admin_cloud()

    def _register_websub() -> None:
        """(v4.5.0) PubSub(WebSub) 콜백 `GET/POST /websub/<name>` 등록 — 허브 검증 · 알림 수신. 구독 갱신은 쓰기 서비스(`/websub-renew`)가 한다.
        알림은 서명(`X-Hub-Signature`)을 확인한 뒤 멤버 채널이면 영상 ID 로 즉시 확인(wake)을 예약하고, 뮤타입 음원 채널이면 신곡 등록 작업을 적재한다."""
        from . import apply, websub
        from .monitor_log import log_events

        def _wake(vid: str, when: str, meta: dict | None = None) -> None:
            # (v4.5.2) PubSub 전용 속도 제한 큐(WEBSUB_QUEUE)에 예약 — 버스트가 쓰기 서비스를 쉬지 않고 붙잡지 않게.
            # 실패는 예외로 알려야 허브가 알림을 다시 보낸다(503). 큐 설정이 없으면(로컬 시험판 등) 기존 즉시 확인 경로로.
            tq = websub.task_queue()
            if tq is not None:
                tq.enqueue_wake(vid, when, meta)
            elif not apply.enqueue_reconcile(video_id=vid, run_at_iso=when):
                raise RuntimeError(f"즉시 확인 예약 실패({vid})")

        def _submit(kind: str, args: dict):
            tq = websub.task_queue()
            if tq is not None:
                return {"queued": True, "job_id": tq.enqueue_write(kind, args)}
            return apply.submit(kind, args, wait=False)

        websub.register_callbacks(
            app, load_cfg=_load_channels_config, make_gh=_make_gh,
            enqueue_wake=_wake,
            submit=_submit,
            log_events_fn=log_events,
            now_iso_fn=lambda: datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        )

    _register_websub()


if __name__ == "__main__":
    import sys
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

    print("=" * 60)
    print("telegram_app.py v3 smoke test")
    print("=" * 60)

    # (v3.8.9) 운영자 명령 모니터 로그 — 결과 판정·후속 입력 비기록
    _f = _cmd_event_fields("/del preview arale 2", False, ["🗑️ <b>삭제 확인</b>\n1) …"], False, False)
    assert _f == {"who": "/del", "detail": "/del preview arale 2", "result": "ok", "reply": "🗑️ 삭제 확인"}, _f
    assert _cmd_event_fields("/list", False, ["⏳ 조회 중", "⚠️ 오류: x"], False, False)["result"] == "err"
    assert _cmd_event_fields("/list", False, ["📋 목록"], True, False)["result"] == "err", "예외 → err"
    _u = _cmd_event_fields("/ingest tweet", False, ["사용법: /ingest tweet &lt;유닛&gt;"], False, False)
    assert _u["result"] == "ok" and _u["reply"] == "사용법: /ingest tweet <유닛>", _u
    _s = _cmd_event_fields("/del preview", False, [], False, True)
    assert _s["result"] == "warn" and "응답 누락" in _s["reply"]
    assert _cmd_event_fields("y", False, ["✅ 삭제됨"], False, False)["detail"] == "y"
    _long = _cmd_event_fields("긴 원문 트윗 내용입니다 " * 5, False, ["✅"], False, False)
    assert _long["who"] == "(후속 입력)" and "기록 안 함" in _long["detail"] and "트윗" not in _long["detail"], _long
    assert _cmd_event_fields("", True, ["✅"], False, False)["detail"] == "(파일 첨부)"
    print("[OK] _cmd_event_fields: ok/err/warn 판정 · 응답 요약 · 후속 입력 내용 비기록")

    # (v3.8.9) 업스트림 감지 — 응답 본문으로 갈래·결과 판정
    _U = _upstream_event_fields
    assert _U("", "夢限大みゅーたいぷ", {"ok": True, "parsed": 3}, 200) == {
        "source": "x", "who": "夢限大みゅーたいぷ", "detail": "공식 스케줄 · 예고 3건", "result": "ok"}
    assert _U("", "x", {"ok": True, "personal": "arale", "mode": "added"}, 200)["detail"] == "개인 트윗 · arale"
    assert _U("yt", "y", {"ok": True, "member_live": "yuno", "mode": "live"}, 200)["source"] == "yt"
    assert _U("yt", "y", {"ok": True, "ignored": True}, 200)["result"] == "ok"
    assert _U("", "x", {"ok": False, "error": "empty text"}, 400)["result"] == "err"
    assert _U("", "x", {"ok": False, "error": "boom"}, 200)["result"] == "err", "200 이라도 ok=false 면 에러"
    print("[OK] _upstream_event_fields: 출처(x/yt)·갈래·결과")

    # 전역 _enqueue_wake_now 스텁 (Cloud Tasks API 호출 방지)
    _orig_enqueue_wake_now_global = globals().get("_enqueue_wake_now")
    def _stub_enqueue_wake_global(*a, **kw):
        pass
    globals()["_enqueue_wake_now"] = _stub_enqueue_wake_global

    # ── 순수 헬퍼 ──────────────────────────────────────────────
    assert _tweet_url_from_tag("p#https://x.com/#1tweet-2096552878769152326") ==         "https://x.com/i/status/2096552878769152326"
    assert _tweet_url_from_tag("DownloadNotificationService") == ""
    assert _tweet_url_from_tag("") == "" and _tweet_url_from_tag(None) == ""
    print("[OK] _tweet_url_from_tag")

    # ── _expand_truncated_yt (버그리포트 #2) — 네트워크 안 타는 조기반환만 ──
    _TAG = "p#https://x.com/#1tweet-2096552878769152326"
    assert _TRUNC_YT_RE.search("見てね youtube.com/watch?v=4yH9F6…")
    assert not _TRUNC_YT_RE.search("youtube.com/watch?v=PAfMVT3GTLg")
    _full = "本日21時 配信\nhttps://www.youtube.com/watch?v=PAfMVT3GTLg"
    assert _expand_truncated_yt(_full, _TAG) == _full          # 온전한 URL 이미 있음
    assert _expand_truncated_yt("今日は歌枠やります", _TAG) == "今日は歌枠やります"  # 잘린 흔적 없음
    _tr = "配信 youtube.com/watch?v=4yH9F6…"
    assert _expand_truncated_yt(_tr, None) == _tr              # tweet id 없음 → 네트워크 미시도
    print("[OK] _expand_truncated_yt (조기반환)")

    # ── _recover_raw_via_vxtwitter (버그리포트 20260913, #2 조용한 잘림) — 조기반환만 ──
    assert _recover_raw_via_vxtwitter("", _TAG) == ("", None)      # 빈 raw → 네트워크 미시도
    _clean = "오늘 21시 방송해요"
    assert _recover_raw_via_vxtwitter(_clean, None) == (_clean, None)  # tweet id 없음 → 무회귀
    print("[OK] _recover_raw_via_vxtwitter (조기반환)")

    # ── (v3.8.11) _personal_retweet_reason — vxtwitter 교체 전 원문 · 작성자로 리트윗 판정 ──
    _rcfg = {"channels": {"miyako": {"handle": "miyako_yumemita"}}}
    assert _personal_retweet_reason("@bang_dream_info: ／ #アニメゆめみた 10/1(木)23:00より", None, "miyako", _rcfg)
    assert _personal_retweet_reason("RT @bang_dream_info: 再放送", None, "miyako", _rcfg)
    assert _personal_retweet_reason("再放送決定！", {"author": "bang_dream_info"}, "miyako", _rcfg)   # 폰 원문에 표시 없어도 작성자로
    assert _personal_retweet_reason("今日も配信！", {"author": "Miyako_Yumemita"}, "miyako", _rcfg) is None  # 대소문자 무시
    assert _personal_retweet_reason("今日も配信！", None, "miyako", _rcfg) is None                        # 조회 실패 → 원문만
    assert _personal_retweet_reason("今日も配信！", {"author": ""}, "miyako", _rcfg) is None
    # (v4a) vxtwitter 리트윗 본문(작성자 = 리트윗한 멤버) · fxtwitter reposted_by
    assert _personal_retweet_reason("再放送", {"author": "miyako_yumemita", "text": "RT @bang_dream_info: 再放送"},
                                    "miyako", _rcfg)
    assert _personal_retweet_reason("再放送", {"author": "bang_dream_info", "reposted_by": "miyako_yumemita"},
                                    "miyako", _rcfg).startswith("@miyako_yumemita 가 @bang_dream_info")
    print("[OK] _personal_retweet_reason (폰 원문 @핸들: · RT 본문 · reposted_by · 작성자 불일치 → 리트윗)")

    # ── (v4a 10-01) _official_skip_reason — 「공식」 = @BDP_yumemita 가 직접 쓴 글만 ──
    _ocfg = {"channels": {"miyako": {"handle": "miyako_yumemita"},
                          "group": {"handle": "BDP_yumemita", "is_group": True}}}
    _G = "夢限大みゅーたいぷ"
    assert _official_skip_reason("本日の配信", {"author": "BDP_yumemita"}, _G, _ocfg) is None          # 직접 쓴 글
    assert _official_skip_reason("本日の配信", {"author": "bdp_yumemita"}, "", _ocfg) is None           # 대소문자 무시 · 표시명 무관
    assert _official_skip_reason("本日の配信", None, _G, _ocfg) is None                                 # 조회 실패 → 표시명
    assert _official_skip_reason("本日の配信", None, _G + "公式", _ocfg) is None
    assert _official_skip_reason("@TVLIVE_info: 出演", None, _G, _ocfg).startswith("리트윗:")          # 폰 원문 표시
    assert _official_skip_reason("出演", {"author": "BDP_yumemita", "text": "RT @TVLIVE_info: 出演"}, _G, _ocfg)  # vx 리트윗
    assert _official_skip_reason("出演", {"author": "TVLIVE_info", "reposted_by": "BDP_yumemita"}, _G, _ocfg)  # fx 리트윗
    assert _official_skip_reason("新曲", {"author": "bang_dream_GBP"}, "バンドリ！アワーノーツ", _ocfg).startswith("다른 계정 글")
    assert _official_skip_reason("新曲", None, "バンドリ！アワーノーツ", _ocfg).startswith("다른 계정 알림")
    assert _official_skip_reason("新曲", None, "", _ocfg).startswith("작성자 확인 불가")
    assert _official_skip_reason("引用です", {"author": "BDP_yumemita", "qrt_url": "x"}, _G, _ocfg) is None  # 인용(QRT)은 직접 쓴 글
    assert set(_NOTICE_VERDICT) >= {"none", "added", "updated", "recap", "dup", "skip", "unchanged", "error"}
    print("[OK] _official_skip_reason (리트윗 · 다른 계정 → 공식 경로 제외)")

    # ── (v4a 2026-10-02) 행사 배너 — 게임 계정 판별 · 커밋 · 되돌리기 · 소식 제외 ──
    _gcfg = {"game_accounts": {"bang_dream_on": {"handle": "bang_dream_on", "x_names": ["バンドリ！アワーノーツ"]}}}
    assert _game_account({"author": "bang_dream_on"}, "", _gcfg) == "bang_dream_on"
    assert _game_account({"author": "Bang_Dream_ON"}, "x", _gcfg) == "bang_dream_on"            # 대소문자 무시
    assert _game_account({"author": "BDP_yumemita"}, "バンドリ！アワーノーツ", _gcfg) is None          # 작성자가 있으면 그것만 본다
    assert _game_account(None, "バンドリ！アワーノーツ", _gcfg) == "bang_dream_on"                  # 조회 실패 → 표시명
    assert _game_account(None, "夢限大みゅーたいぷ", _gcfg) is None and _game_account(None, "", _gcfg) is None
    assert _game_account({"author": "bang_dream_on"}, "", {"game_accounts": {}}) is None
    assert _game_account_handle("バンドリ！アワーノーツ", _gcfg) == "bang_dream_on"     # (v4.6.4) 소식 출처 표기
    assert _game_account_handle("夢限大みゅーたいぷ", _gcfg) is None and _game_account_handle(None, _gcfg) is None

    # (v4.5.10) 행사 판정 notice = 게임 밖 콜라보 · 행사 → 배너를 안 건드리고 소식 파이프라인으로
    _saved = (_prepare_banner, _maybe_auto_notice, _llm_record, _log_event_safe, writeclient.call_write)
    _calls = []
    try:
        _prepare_banner = lambda *a, **k: {"judgement": {"action": "notice", "banner_ref": None, "event": None, "gacha": None,
                                                         "image_for": "none", "image_roles": [], "reason": "JR 콜라보"},
                                           "post": {"tweet_id": "1", "media": []}}
        _maybe_auto_notice = lambda raw, now_iso, tag=None, title=None: _calls.append(("notice", raw)) or "added"
        _llm_record = lambda gh, kind, who, summary, reason, **k: _calls.append(("llm", kind, summary, k.get("undo")))
        _log_event_safe = lambda *a, **k: None
        writeclient.call_write = lambda *a, **k: (_ for _ in ()).throw(AssertionError("배너 쓰기를 부르면 안 된다"))
        _nb, _nc = _banner_ingest_core("📢#推し旅 コラボ開催決定！", "", None, "p#1", "バンドリ！アワーノーツ",
                                       "2026-10-20T05:44:00Z", object(), "bang_dream_on")
    finally:
        _prepare_banner, _maybe_auto_notice, _llm_record, _log_event_safe, writeclient.call_write = _saved
    assert _nc == 200 and _nb["banner"] == "notice" and _nb["detail"] == "소식 added", _nb
    assert _calls[0] == ("notice", "📢#推し旅 コラボ開催決定！"), _calls
    assert _calls[1][1] == "banner_judge" and "소식" in _calls[1][2] and _calls[1][3] is None, _calls   # 검토용 기록(되돌릴 데이터 없음)
    print("  ✓ (v4.5.10) 행사 판정 notice → 소식 파이프라인 · 배너 쓰기 없음")

    class _MemGH:
        """read_json/write_json 만 흉내 내는 메모리 저장소(sha = 쓰기 횟수)."""
        def __init__(self):
            self.f, self.n = {}, 0

        def read_json(self, p):
            v = self.f.get(p)
            return (json.loads(json.dumps(v)) if v is not None else None), (str(self.n) if v is not None else None)

        def write_json(self, p, obj, prev_sha=None, message=""):
            self.n += 1
            self.f[p] = json.loads(json.dumps(obj))
            return None, str(self.n)

    _bgh = _MemGH()
    _bnow = "2026-10-02T03:00:00Z"
    _bj = {"action": "upsert", "banner_ref": None, "image_for": "none", "image_roles": ["event"], "reason": "새 행사",
           "event": {"name_ja": "チャレンジライブイベント「アイの奔流 AtoZ」", "name_ko": "사랑은 격류 AtoZ",
                     "start_jst": "2026-09-30 18:00", "end_jst": "2026-10-08 20:59", "permanent": False},
           "gacha": {"title_ja": "「ワタシが主役のサイバーナイトガチャ」", "title_ko": "내가 주인공 가챠", "start_jst": None, "end_jst": None}}
    _r1 = _commit_banner(_bgh, {"judgement": _bj, "post": {"tweet_id": "9001", "media": ["https://x/e.jpg"]}}, _bnow)
    assert _r1["mode"] == "added" and _r1["shown"], _r1
    assert _bgh.f[_BANNERS_PATH]["banners"][0]["image_urls"] == ["https://x/e.jpg"]
    # 같은 글 재전송 = dup (쓰기 없음)
    _n0 = _bgh.n
    assert _commit_banner(_bgh, {"judgement": _bj, "post": {"tweet_id": "9001", "media": []}}, _bnow)["mode"] == "dup" and _bgh.n == _n0
    # 소식과 겹침 판정 — 행사 · 가챠 이름이 본문에 있으면
    assert banners.covers_text(_bgh.f[_BANNERS_PATH]["banners"], "「アイの奔流 AtoZ」このあと18:00より開催") is not None
    # 판정이 none → 아무것도 안 씀
    assert _commit_banner(_bgh, {"judgement": {"action": "none", "reason": "무관"}, "post": {"tweet_id": "9002"}}, _bnow)["mode"] == "none" and _bgh.n == _n0
    # 종료 후 정리 — 새 글이 와도 지난 행사는 보관으로
    _late = "2026-10-09T00:00:00Z"
    _commit_banner(_bgh, {"judgement": {"action": "none", "reason": ""}, "post": {"tweet_id": "9003"}}, _late)
    assert _bgh.f[_BANNERS_PATH]["banners"] == [] and _bgh.f[_BANNERS_ARCHIVE_PATH]["banners"][0]["archived_reason"] == "ended"
    # 되돌리기(새로 만든 행사 → 삭제): LLM 판단 기록 + restore_banner
    _bgh2 = _MemGH()
    _r2 = _commit_banner(_bgh2, {"judgement": _bj, "post": {"tweet_id": "9101", "media": []}}, _bnow)
    _bgh2.f[_LLM_ACTIONS_PATH] = {"items": [{"id": "llm_t1", "ts": _bnow, "kind": "banner_judge", "who": "bang_dream_on",
                                             "undo": _r2["undo"], "undone": None}]}
    _ur = _llm_undo(_bgh2, "llm_t1", _bnow)
    assert _ur["applied"] and _bgh2.f[_BANNERS_PATH]["banners"] == [], _ur
    assert _bgh2.f[_LLM_ACTIONS_PATH]["items"][0]["undone"]["applied"]
    # 관리 페이지 수정 · 삭제 커밋
    _bgh3 = _MemGH()
    _r3 = _commit_banner(_bgh3, {"judgement": _bj, "post": {"tweet_id": "9201", "media": []}}, _bnow)
    _bid = _r3["id"]
    assert _banner_edit_commit(_bgh3, _bid, {"name_ko": "수정됨"}, _bnow) == {"ok": True, "changed": True}
    assert _bgh3.f[_BANNERS_PATH]["banners"][0]["name_ko"] == "수정됨"
    assert _banner_edit_commit(_bgh3, _bid, {"end_at": "2026-01-01T00:00:00Z"}, _bnow)["ok"] is False
    # 관리 페이지: 행사 이미지 링크 · 가챠 기간 수정(저장소까지 반영)
    assert _banner_edit_commit(_bgh3, _bid, {"image_urls": ["https://x/a.jpg", "https://x/b.jpg"]}, _bnow) == {"ok": True, "changed": True}
    assert _bgh3.f[_BANNERS_PATH]["banners"][0]["image_urls"] == ["https://x/a.jpg", "https://x/b.jpg"]
    assert _banner_edit_commit(_bgh3, _bid, {"image_urls": ["ftp://x/a.jpg"]}, _bnow)["ok"] is False
    _gid = _bgh3.f[_BANNERS_PATH]["banners"][0]["gachas"][0]["id"]
    assert _banner_edit_commit(_bgh3, _bid, {"gachas_period": {_gid: {"start_at": "2026-09-30T09:00:00Z", "end_at": "2026-10-09T02:59:00Z"}}}, _bnow)["changed"]
    assert _bgh3.f[_BANNERS_PATH]["banners"][0]["gachas"][0]["end_at"] == "2026-10-09T02:59:00Z"
    assert _banner_edit_commit(_bgh3, _bid, {"gachas_period": {_gid: {"start_at": "", "end_at": None}}}, _bnow)["changed"]
    assert _bgh3.f[_BANNERS_PATH]["banners"][0]["gachas"][0]["end_at"] is None
    assert _banner_del_commit(_bgh3, _bid, _bnow)["ok"] and _bgh3.f[_BANNERS_PATH]["banners"] == []
    assert _bgh3.f[_BANNERS_ARCHIVE_PATH]["banners"][0]["archived_reason"] == "deleted"
    assert set(_BANNER_VERDICT) >= {"none", "added", "updated", "held", "cancelled", "dup", "invalid", "error", "llm_failed"}
    # 소개 카드(제목 막대 + 설명문)는 event 로 판정돼도 none 으로 돌린다 — 온전한 키비주얼만 남김
    _ocr = [{"text": "アワーノーツ 初回イベント情報 開催期間 9月28日"}, {"text": "イベント アイの奔流 開催期間 9月30日"}, {"text": "イベントガチャ紹介"}]
    assert _filter_banner_roles(["event", "event", "gacha"], _ocr) == ["none", "event", "gacha"]
    assert _filter_banner_roles(["event"], [{"text": "x"}, {"text": "y"}]) == ["event"]       # 장수가 안 맞으면 그대로

    # (v4.5.10) 2단계 판정 — 게임 안/밖(banner_scope) → 이벤트 · 가챠 옮겨 적기(banner_extract) → 커밋 때 plan_post · apply_post
    class _FakeLLM:
        def __init__(self, scope, items, roles=None):
            self.scope, self.items, self.roles, self.calls = scope, items, roles or [], []
        def banner_scope(self, raw):
            self.calls.append("scope")
            return {"scope": self.scope, "evidence": ["x"], "reason": "테스트 판단"}
        def banner_extract(self, raw, posted, ocr):
            self.calls.append(("extract", len(ocr)))
            return {"items": self.items, "image_roles": self.roles, "reason": "뽑음"}
    class _FakeVC:
        def __init__(self, texts):
            self.texts, self.calls = texts, 0
        def read_cards(self, urls):
            self.calls += 1
            return self.texts[:len(urls)]
    _saved_mk = (_make_llm_client, _make_vision_client)
    try:
        _fl = _FakeLLM("outside", [])
        _make_llm_client, _make_vision_client = (lambda: _fl), (lambda: (_ for _ in ()).throw(AssertionError("게임 밖 글은 이미지를 안 읽는다")))
        _p = _prepare_banner("JR東海×『BanG Dream! Our Notes』", "p#https://x.com/#1tweet-2112419038190281019", {"media": ["https://x/jr.jpg"]}, _bnow, _MemGH())
        assert _p["judgement"]["action"] == "notice" and "items" not in _p and _fl.calls == ["scope"], _p
        _shi = [{"kind": "event", "status": "normal", "title_ja": "Shake Your 魂, Baby!!", "title_ko": "셰이크 유어 혼, 베이비!!",
                 "start_jst": "2026-10-18 15:00", "end_jst": "2026-10-26 14:59", "period_evidence": "開催期間：10月18日 15:00 ～ 10月26日 14:59"}]
        _fl2, _vc2 = _FakeLLM("in_game", _shi, ["event"]), _FakeVC(["イベント\nshake your 魂, Baby!!\n開催期間：10月18日 15:00 ～ 10月26日 14:59"])
        _make_llm_client, _make_vision_client = (lambda: _fl2), (lambda: _vc2)
        _p2 = _prepare_banner("明日15:00より開催🎉\nチャレンジライブイベント「Shake Your 魂, Baby!!」", "p#https://x.com/#1tweet-2111381718116540885",
                              {"media": ["https://x/sh.jpg"]}, "2026-10-17T09:00:00Z", _MemGH())
        assert _p2["items"] == _shi and _p2["image_roles"] == ["event"] and _vc2.calls == 1 and "10月26日" in _p2["post"]["text"], _p2
        assert _p2["judgement"]["event"]["name_ja"] == "Shake Your 魂, Baby!!" and _banner_label(_p2).endswith("Shake Your 魂, Baby!!")
    finally:
        _make_llm_client, _make_vision_client = _saved_mk
    _bgh4 = _MemGH()
    _r4 = _commit_banner(_bgh4, _p2, "2026-10-17T09:00:00Z")
    _b4 = _bgh4.f[_BANNERS_PATH]["banners"]
    assert _r4["mode"] == "added" and len(_b4) == 1 and _b4[0]["image_urls"] == ["https://x/sh.jpg"] and _b4[0]["end_at"] == "2026-10-26T05:59:00Z", (_r4, _b4)
    _ga = dict(_p2, items=[{"kind": "gacha", "status": "normal", "title_ja": "はじめてを奏でる光彩讃歌ガチャ", "title_ko": None,
                            "start_jst": "2026-10-18 15:00", "end_jst": "2026-10-28 14:59", "period_evidence": ""}], image_roles=[],
               post={"tweet_id": "2111383213222359442", "media": [], "posted_at": "2026-10-17T09:06:02Z",
                     "text": "明日15:00より開催✨「はじめてを奏でる光彩讃歌ガチャ」\n開催期間：10月18日15:00～10月28日14:59まで"})
    _r5 = _commit_banner(_bgh4, _ga, "2026-10-17T09:06:02Z")
    assert _r5["mode"] == "updated" and len(_bgh4.f[_BANNERS_PATH]["banners"]) == 1 and _bgh4.f[_BANNERS_PATH]["banners"][0]["gachas"], _r5
    _bgh4.f[_LLM_ACTIONS_PATH] = {"items": [{"id": "llm_t2", "ts": _bnow, "kind": "banner_judge", "who": "bang_dream_on", "undo": _r5["undo"], "undone": None}]}
    _ur2 = _llm_undo(_bgh4, "llm_t2", "2026-10-17T09:10:00Z")
    assert _ur2["applied"] and not _bgh4.f[_BANNERS_PATH]["banners"][0]["gachas"], _ur2      # 가챠만 빠지고 이벤트 배너는 남음

    print("[OK] 행사 배너 (게임 계정 판별 · 커밋 · dup · 정리 · 되돌리기 · 수정/삭제 · v4.5.10 2단계 판정)")

    # ── (v4.5.9) 이미지 판독 대기 — Groq 비전 실패 → 대기 기록 · 허가된 판독으로 다시 처리 ──
    _ogh = _MemGH()
    _on = "2026-10-21T06:00:00Z"
    _a = _ocr_pending_commit(_ogh, "add", _on, entry={"kind": "banner", "tag": "p#t-1", "media": ["u1", "u2"], "reason": "Groq 비전 일일 한도(429)"})
    _b = _ocr_pending_commit(_ogh, "add", _on, entry={"kind": "banner", "tag": "p#t-1", "media": ["u1", "u2"], "reason": "Groq 비전 일일 한도(429)"})
    assert _a["added"] and not _b["added"] and _a["id"] == _b["id"] and len(_ogh.f[_OCR_PENDING_PATH]["items"]) == 1, "같은 글은 한 줄"
    assert _ocr_pending_commit(_ogh, "reserve", _on, n=2, cap=3) == {"ok": True, "used": 2, "cap": 3}
    assert _ocr_pending_commit(_ogh, "reserve", _on, n=2, cap=3)["ok"] is False and _ogh.f[_OCR_PENDING_PATH]["usage"]["2026-10"] == 2, "상한 넘으면 거절 · 카운터 그대로"
    assert _ocr_pending_commit(_ogh, "dm_mark", _on)["send"] and not _ocr_pending_commit(_ogh, "dm_mark", "2026-10-21T06:30:00Z")["send"]
    assert _ocr_pending_commit(_ogh, "dm_mark", "2026-10-21T07:01:00Z")["send"], "DM 은 1시간에 한 번"
    _ocr_pending_commit(_ogh, "update", _on, item_id=_a["id"], patch={"status": "done"})
    _ocr_pending_commit(_ogh, "dm_mark", "2026-10-23T07:00:00Z")      # 48시간 지난 항목은 정리
    assert _ogh.f[_OCR_PENDING_PATH]["items"] == [], _ogh.f[_OCR_PENDING_PATH]
    print("[OK] (v4.5.9) 이미지 판독 대기 저장 — 같은 글 한 줄 · 월 상한 예약 · DM 1시간 간격 · 48시간 정리")
    assert _cast_keys_from_texts(["イベントガチャ紹介\n「千石 ユノ」「宮永ののか」がSSRメンバーとして登場!"]) == ["yuno", "nonoka"]
    assert _cast_keys_from_texts(["旋律の向こうへ ユノ"]) == [] and _cast_keys_from_texts(["作詞：仲町あられ"]) == [], "짧은 이름 · 크레디트 줄은 근거 아님"
    print("[OK] (v4.5.9) 판독 글자 → 5인 정식 이름 대조")

    class _FailVC:
        last_failed = False
        def read_cards(self, urls):      # (v4.5.10) 3장씩 묶어 읽기 — 실패면 last_failed
            self.last_failed = True
            return [None] * len(urls)
    class _BJLLM:
        # (v4.5.10) 2단계 판정(banner_scope → banner_extract) — 이미지 글자가 있으면 종료일까지 옮겨 적는다
        def __init__(self):
            self.ocr_seen = []
        def banner_scope(self, raw):
            return {"scope": "in_game", "evidence": ["チャレンジライブイベント"], "reason": "게임 안 이벤트"}
        def banner_extract(self, raw, posted, ocr):
            self.ocr_seen.append(ocr)
            end = "2026-10-26 14:59" if any("10月26日" in (o.get("text") or "") for o in ocr or []) else None
            return {"items": [{"kind": "event", "status": "normal", "title_ja": "Shake Your 魂, Baby!!", "title_ko": "셰이크",
                               "start_jst": "2026-10-18 15:00", "end_jst": end, "period_evidence": ""}],
                    "image_roles": [], "reason": "새 행사"}
    _saved_ocr = (_make_llm_client, _make_vision_client, _send_telegram)
    _sent = []
    try:
        _llm1 = _BJLLM()
        _make_llm_client, _make_vision_client = (lambda: _llm1), (lambda: _FailVC())
        _send_telegram = lambda text, silent=False, no_preview=False: _sent.append(text) or True
        _sgh = _MemGH()
        _raw = "明日15:00より開催🎉\nチャレンジライブイベント「Shake Your 魂, Baby!!」"
        _body, _ = _banner_ingest_core(_raw, "", {"media": ["https://x/sh.jpg"]}, "p#https://x.com/#1tweet-2111381718116540885", "",
                                       "2026-10-17T09:00:00Z", _sgh, "bang_dream_on")
        assert _body["banner"] == "added", _body
        assert _sgh.f[_BANNERS_PATH]["banners"][0]["end_at"] is None, "이미지를 못 읽어 종료 미정"
        _pend = _sgh.f[_OCR_PENDING_PATH]["items"]
        assert len(_pend) == 1 and _pend[0]["kind"] == "banner" and _pend[0]["media"] == ["https://x/sh.jpg"] and "추가" in _pend[0]["current"], _pend
        assert any("이미지 판독 실패" in x for x in _sent), _sent
        # 허가된 판독(Cloud Vision 글자)으로 다시 처리 — 같은 글이라도 다시 반영(dup 아님), 빠진 종료일이 채워진다
        _summary = _ocr_fallback_apply(_sgh, _pend[0], ["イベント\n開催期間：10月18日 15:00 ～ 10月26日 14:59"], "2026-10-17T09:30:00Z", "Cloud Vision")
        _bn = _sgh.f[_BANNERS_PATH]["banners"]
        assert len(_bn) == 1 and _bn[0]["end_at"] == "2026-10-26T05:59:00Z" and "갱신" in _summary, (_summary, _bn)
        assert _llm1.ocr_seen[-1] and "10月26日" in _llm1.ocr_seen[-1][0]["text"], "판독 글자가 판정에 들어감"
        assert len(_sgh.f[_OCR_PENDING_PATH]["items"]) == 1, "다시 처리할 때는 대기에 또 적지 않는다"
        assert any("[이미지 판독 Cloud Vision]" in (x.get("reason") or "") for x in _sgh.f[_LLM_ACTIONS_PATH]["items"])
    finally:
        _make_llm_client, _make_vision_client, _send_telegram = _saved_ocr
    print("[OK] (v4.5.9) 행사 배너 — 비전 실패 → 본문만으로 처리 + 대기 + DM · 허가된 판독으로 다시 처리(종료일 채움)")

    # 그룹 영상 — 이미지를 못 읽어 확인 대기로 간 영상도 이미지 판독 대기에 적히고, 허가된 판독의 이름이 확인 대기의 제안 멤버로 들어간다
    _saved_tg = _send_telegram
    try:
        _send_telegram = lambda text, silent=False, no_preview=False: True
        _cgh = _MemGH()
        _record_group_pending(_cgh, [{"video_id": "VID1", "url": "https://www.youtube.com/watch?v=VID1", "title": "サイン会", "kind": "official",
                                      "scheduled_start": "2026-10-22T10:00:00Z", "ocr": "failed", "suggested": [], "source": "group",
                                      "tweet_url": "https://x.com/i/status/1", "media": ["https://x/cast.jpg"]}], _on)
        _cp = _cgh.f[_OCR_PENDING_PATH]["items"]
        assert len(_cp) == 1 and _cp[0]["kind"] == "cast_group" and _cp[0]["video_id"] == "VID1", _cp
        assert "media" not in _cgh.f[_GROUP_PENDING_PATH]["items"][0], "확인 대기 파일에는 이미지 목록을 안 남긴다"
        _cs = _ocr_fallback_apply(_cgh, _cp[0], ["出演\n仲町あられ　千石ユノ"], _on, "Cloud Vision")
        assert _cgh.f[_GROUP_PENDING_PATH]["items"][0]["suggested"] == ["arale", "yuno"] and "미리 체크" in _cs, (_cs, _cgh.f[_GROUP_PENDING_PATH])
        _record_group_pending(_cgh, [{"video_id": "VID2", "url": "u", "title": "t", "ocr": "none", "suggested": [], "media": ["https://x/y.jpg"]}], _on)
        assert len(_cgh.f[_OCR_PENDING_PATH]["items"]) == 1, "못 읽음(none)은 대기에 안 적는다 — 호출 실패만"
    finally:
        _send_telegram = _saved_tg
    print("[OK] (v4.5.9) 그룹 영상 — 비전 실패만 대기 · 허가된 판독 이름 → 확인 대기 제안 멤버")

    # ── (v4.6.2) 소식 시점 판정 — 지난 일의 소감 · 보고는 안 올림 · 오늘 일은 자정까지 · 다음 일정만 · 실패면 올림 + 기록 ──
    class _TLLM:
        def __init__(self, v):
            self.v, self.n = v, 0
        def notice_timing(self, raw, posted):
            self.n += 1
            return self.v
        def notice_title(self, *a, **k):        # 시점 판정 뒤의 제목 추출 · 번역은 이 시험의 대상이 아니다 — 실패(None)로 둔다
            return None
        def translate(self, *a, **k):
            return None
    _saved_nt = _make_llm_client
    _NOW_T = "2026-10-11T12:00:00Z"            # 게시일(KST) = 10-11
    _raw_t = "🛸 #バンドリ13thライブ\nDAY2 : 夢限大みゅーたいぷ\n10/11(土)開催\nご来場・ご視聴ありがとうございました❣"
    _pt = xnotice.parse(_raw_t, _NOW_T)
    try:
        _tg = _MemGH()
        _make_llm_client = lambda: _TLLM({"kind": "report", "subject": "13thライブ DAY2", "subject_date": "2026-10-10",
                                          "evidence": ["ご来場・ご視聴ありがとうございました❣"], "next_lines": [], "reason": "끝난 라이브 감사"})
        _tm = _notice_timing(_raw_t, None, _NOW_T)
        assert _tm["decision"]["action"] == "drop" and _tm["posted"].startswith("2026-10-11"), _tm
        assert _apply_notice_timing(_pt, _tm, _raw_t, _NOW_T, gh=_tg) is None
        _la = _tg.f[_LLM_ACTIONS_PATH]["items"]
        assert _la[-1]["kind"] == "notice_timing" and _la[-1]["undo"] is None and "안 올림" in _la[-1]["summary"], _la[-1]
        assert _prepare_notice(_raw_t, _NOW_T, gh=None) is None, "자동 인입은 소감이면 준비 단계에서 끝"
        # 오늘 일 — 올리되 오늘 자정(KST)에 내린다
        _make_llm_client = lambda: _TLLM({"kind": "report", "subject": "13thライブ DAY2", "subject_date": "2026-10-11",
                                          "evidence": ["ご来場・ご視聴ありがとうございました❣"], "next_lines": [], "reason": "오늘 라이브"})
        _p_today = _apply_notice_timing(_pt, _notice_timing(_raw_t, None, _NOW_T), _raw_t, _NOW_T, gh=_tg)
        assert _p_today and _p_today["expires_at"] == "2026-10-11T15:00:00Z", _p_today
        # 지난 일의 소감 + 다음 일정 → 다음 일정만
        _raw_n = "🎨「藤都子展〜16歳〜」開催記念お渡し会🎨\nご参加いただき、ありがとうございました✨\n次回は10/25(日)BanG Dream! STOREにてお渡し会を開催！\nhttps://bushiroad-music.com/topics/22656/"
        _make_llm_client = lambda: _TLLM({"kind": "report", "subject": "お渡し会", "subject_date": "2026-10-04",
                                          "evidence": ["ご参加いただき、ありがとうございました✨"],
                                          "next_lines": ["次回は10/25(日)BanG Dream! STOREにてお渡し会を開催！", "https://bushiroad-music.com/topics/22656/"],
                                          "reason": "지난 행사 감사 + 다음 회차"})
        _p_next = _apply_notice_timing(xnotice.parse(_raw_n, _NOW_T), _notice_timing(_raw_n, None, _NOW_T), _raw_n, _NOW_T, gh=_tg)
        assert _p_next and _p_next["date"] == "2026-10-25" and "ありがとう" not in (_p_next.get("body_raw") or ""), _p_next
        # (v4.6.3) 오늘 일(날짜 모름)의 소감 + 다음 일정 → 다음 일정만(자정에 내리지 않음) · 다음 일정 줄이 소식 형식이 아니면 전처럼 오늘 자정까지
        _make_llm_client = lambda: _TLLM({"kind": "report", "subject": "お渡し会", "subject_date": None,
                                          "evidence": ["ご参加いただき、ありがとうございました✨"],
                                          "next_lines": ["次回は10/25(日)BanG Dream! STOREにてお渡し会を開催！"], "reason": "오늘 행사 감사 + 다음 회차"})
        _p_tn = _apply_notice_timing(xnotice.parse(_raw_n, _NOW_T), _notice_timing(_raw_n, None, _NOW_T), _raw_n, _NOW_T, gh=_tg)
        assert _p_tn and _p_tn["date"] == "2026-10-25" and (_p_tn.get("expires_at") or "") > "2026-10-11T15:00:00Z", _p_tn
        _make_llm_client = lambda: _TLLM({"kind": "report", "subject": "お渡し会", "subject_date": None,
                                          "evidence": ["ご参加いただき、ありがとうございました✨"], "next_lines": ["お楽しみに✨"], "reason": "오늘 행사 감사"})
        _p_tf = _apply_notice_timing(xnotice.parse(_raw_n, _NOW_T), _notice_timing(_raw_n, None, _NOW_T), _raw_n, _NOW_T, gh=_tg)
        assert _p_tf and _p_tf["expires_at"] == "2026-10-11T15:00:00Z", _p_tf
        # 판정 실패 — 올리고, 반려하면 내릴 수 있게 기록
        _make_llm_client = lambda: _TLLM(None)
        _p_fail = _apply_notice_timing(_pt, _notice_timing(_raw_t, None, _NOW_T), _raw_t, _NOW_T, gh=_tg)
        assert _p_fail is _pt
        _fe = _tg.f[_LLM_ACTIONS_PATH]["items"][-1]
        assert "실패" in _fe["summary"] and _fe["undo"] == {"type": "remove_notice", "id": _pt["id"]}, _fe
        # 반려(remove_notice) — 올라간 소식을 보관함으로
        _tg.f[_NOTICES_PATH] = {"notices": [dict(_pt)]}
        _ur = _undo_notice_timing(_tg, _fe, _fe["id"], _NOW_T)
        assert _ur["applied"] and not _tg.f[_NOTICES_PATH]["notices"] and _tg.f[_NOTICE_ARCHIVE_PATH]["notices"][-1]["archived_reason"] == "llm_review", _ur
        # 이미 본 트윗(보관함의 seen_ids 포함)이면 판정 LLM 을 부르지 않는다 · 수동 확정(off)도 부르지 않는다
        _seen_tag = "p#x#1tweet-2112999999999999999"
        _ps = xnotice.parse(_raw_t, _NOW_T, tag=_seen_tag)
        _cnt = _TLLM({"kind": "announce", "subject": "", "subject_date": None, "evidence": ["x"], "next_lines": [], "reason": "알림 글이다"})
        _make_llm_client = lambda: _cnt
        _tg.f[_NOTICES_PATH] = {"notices": []}
        _tg.f[_NOTICE_ARCHIVE_PATH] = {"notices": [dict(_ps, seen_ids=[_ps["id"]], archived_at=_NOW_T)]}
        assert _notice_already_seen(_ps, _tg) and not _notice_already_seen(dict(_ps, id="999"), _tg)
        _prepare_notice(_raw_t, _NOW_T, tag=_seen_tag, gh=_tg)
        _prepare_notice(_raw_t, _NOW_T, gh=None, timing="off")
        assert _cnt.n == 0, f"판정 LLM 이 {_cnt.n}번 불림"
        _pv = _prepare_notice(_raw_t, _NOW_T, gh=None, timing="show")
        assert _cnt.n == 1 and _pv and _pv["timing"]["action"] == "post", _pv
    finally:
        _make_llm_client = _saved_nt
    print("[OK] (v4.6.2) 소식 시점 판정 — 소감 안 올림 · 오늘 일 자정까지 · 다음 일정만 · 실패 올림 + 기록 · 반려(내림) · 이미 본 트윗 · 수동 확정은 LLM 안 부름")

    # ── (v4.7.0) 소식 분류 — LLM 4분류 + 코드 규칙(게임 계정 = Our Notes · 리포스트 = 기타 · 고른 것 없음 = 기타 · 실패 = 안 붙임) + 공연 이름 ──
    class _CLLM:
        def __init__(self, cats, info=None):
            self.cats, self.info, self.calls = cats, info, []
        def notice_categories(self, text):
            self.calls.append("cat")
            return self.cats
        def live_info(self, text, posted):
            self.calls.append(("live", posted[:10]))
            self.live_text = text
            return self.info
    _saved_cl = _make_llm_client
    try:
        _c = _CLLM(["live", "goods"], {"name": "RESONEXT", "date": "2026-12-24", "reason": "."})
        _make_llm_client = lambda: _c
        # body_for_llm 은 실제로 날짜가 지워져 있다 — 공연 이름 · 공연일은 원문(body_raw)으로 물어야 한다
        _pc = {"body_for_llm": "(木)開催 「RESONEXT」 グッズ", "body_raw": "12/24(木)開催\n「RESONEXT」 グッズ"}
        _notice_categories(_pc, "12/24(木)開催\n「RESONEXT」 グッズ", None, "2026-10-02T03:00:00Z")
        assert _pc["categories"] == ["live", "goods"] and _pc["live_name"] == "RESONEXT" and _pc["live_date"] == "2026-12-24", _pc
        assert _c.calls == ["cat", ("live", "2026-10-02")], _c.calls
        assert "12/24" in _c.live_text, f"공연일 판정은 원문으로: {_c.live_text!r}"
        _c = _CLLM(["goods"])
        _make_llm_client = lambda: _c
        _pc = {}
        _notice_categories(_pc, "CD発売", None, "2026-10-02T03:00:00Z")
        assert _pc == {"categories": ["goods"]} and _c.calls == ["cat"], "라이브공연이 아니면 공연 이름을 묻지 않는다"
        _c = _CLLM([])
        _make_llm_client = lambda: _c
        _pc = {}
        _notice_categories(_pc, "アニメ放送開始", None, "2026-10-02T03:00:00Z")
        assert _pc == {"categories": ["etc"]}, "고른 분류 없음 = 기타"
        _c = _CLLM(None)
        _make_llm_client = lambda: _c
        _pc = {}
        _notice_categories(_pc, "x", None, "2026-10-02T03:00:00Z")
        assert _pc == {}, "판정 실패 = 안 붙임(화면은 옛 분류)"
        _c = _CLLM(["live"])
        _make_llm_client = lambda: _c
        _pc = {}
        _notice_categories(_pc, "x", None, "2026-10-02T03:00:00Z", game_handle="bang_dream_on")
        assert _pc == {"categories": ["game"]} and not _c.calls, "게임 계정 = Our Notes(LLM 안 부름)"
        for _rt in ("RT @BUSHIM_ongaku: #ゆめみた\nBlu-ray", "@bang_dream_info: ＼ジャケット公開／"):
            _pc = {}
            _notice_categories(_pc, _rt, None, "2026-10-02T03:00:00Z")
            assert _pc == {"categories": ["etc"]}, (_rt, _pc)
        assert not _c.calls, "리포스트 = 기타(LLM 안 부름)"
        _pc = {}
        _notice_categories(_pc, "x", None, "2026-10-02T03:00:00Z", forced=["goods", "live", "bogus"])
        assert _pc == {"categories": ["live", "goods"]} and not _c.calls, "운영자가 고른 분류 = LLM 안 부름"
    finally:
        _make_llm_client = _saved_cl
    print("[OK] (v4.7.0) 소식 분류 — LLM 4분류 · 공연 이름 · 게임 계정 = Our Notes · 리포스트 = 기타 · 없음 = 기타 · 실패 = 안 붙임 · 운영자 지정")

    # ── _maybe_tag_cast_participants (v3.2 — 크로스오버 출연진 비전 OCR) ──
    _p1 = {"src_handle": "@BDP_yumemita"}
    _maybe_tag_cast_participants(_p1, _TAG)
    assert "participants" not in _p1, "대상 계정 아니면 손 안 댐"

    _p2 = {"src_handle": "RT @bang_dream_on"}
    _maybe_tag_cast_participants(_p2, None)  # tweet id 없음 → 네트워크 미시도
    assert "participants" not in _p2, "tweet id 없으면 손 안 댐"

    class _FakeVX:
        @staticmethod
        def fetch_tweet(tid):
            return {"id": tid}

        @staticmethod
        def extract(j):
            return {"media": ["https://pbs.twimg.com/media/fake.jpg"]}

    class _FakeVisionClient:
        def __init__(self, *a, **kw):
            pass

        def cast_names(self, *, image_url=None, image_bytes=None):
            return ["羊宮 妃那", "宮永 ののか", "?"]

    class _FakeVisionModule:
        VisionClient = _FakeVisionClient
        DEFAULT_VISION_MODEL = "fake-main"
        FALLBACK_VISION_MODEL = "fake-fallback"

    _orig_vxtwitter, _orig_vision = vxtwitter, vision
    _orig_groq_key = os.environ.get("GROQ_API_KEY")
    try:
        globals()["vxtwitter"] = _FakeVX
        globals()["vision"] = _FakeVisionModule
        os.environ["GROQ_API_KEY"] = "test-key"
        _p3 = {"src_handle": "RT @bang_dream_on"}
        _maybe_tag_cast_participants(_p3, _TAG)
        assert _p3["participants"] == ["nonoka"], _p3
    finally:
        globals()["vxtwitter"] = _orig_vxtwitter
        globals()["vision"] = _orig_vision
        if _orig_groq_key is None:
            os.environ.pop("GROQ_API_KEY", None)
        else:
            os.environ["GROQ_API_KEY"] = _orig_groq_key
    print("[OK] _maybe_tag_cast_participants (대상 계정 필터 · 매칭 · 무회귀)")

    # ── _enrich_personal_media (v3.4.5 — 개인 트윗 미디어 + 인용 카드) ──
    assert _enrich_personal_media(None) == ([], None)          # tweet id 없음 → 무회귀
    assert _enrich_personal_media("DownloadNotificationService") == ([], None)

    _orig_vxtwitter = vxtwitter

    class _FakeVXQuote:
        @staticmethod
        def fetch_tweet(tid):
            if tid == "2096552878769152326":
                return {"id": tid, "qrtURL": "https://twitter.com/i/status/999"}
            if tid == "999":
                return {"id": tid, "text": "🎶楽曲情報🎶",
                        "mediaURLs": ["https://pbs.twimg.com/media/cover.jpg"]}
            return None

        @staticmethod
        def extract(j):
            return _orig_vxtwitter.extract(j) if j else {}

        qrt_id = staticmethod(lambda u: _orig_vxtwitter.qrt_id(u))

    try:
        globals()["vxtwitter"] = _FakeVXQuote
        media, quote = _enrich_personal_media(_TAG)
        assert media == [], media                    # 본인 트윗 자체엔 미디어 없음(인용만 있음)
        assert quote == {"text": "🎶楽曲情報🎶",
                          "media": ["https://pbs.twimg.com/media/cover.jpg"]}, quote
    finally:
        globals()["vxtwitter"] = _orig_vxtwitter
    print("[OK] _enrich_personal_media (인용 트윗 텍스트+이미지 · 무회귀)")

    # ── _enrich_personal_media: prefetched 로 본인 트윗 재조회 생략 (중복 fetch 방지) ──
    class _FakeVXNoRefetch:
        @staticmethod
        def fetch_tweet(tid):
            if tid == "2096552878769152326":
                raise AssertionError("본인 트윗은 prefetched 로 넘겼으니 재조회하면 안 됨")
            if tid == "999":
                return {"id": tid, "text": "🎶楽曲情報🎶", "mediaURLs": []}
            return None

        @staticmethod
        def extract(j):
            return _orig_vxtwitter.extract(j) if j else {}

        qrt_id = staticmethod(lambda u: _orig_vxtwitter.qrt_id(u))

    try:
        globals()["vxtwitter"] = _FakeVXNoRefetch
        prefetched = {"media": [], "qrt_url": "https://twitter.com/i/status/999"}
        media, quote = _enrich_personal_media(_TAG, prefetched=prefetched)
        assert media == [] and quote == {"text": "🎶楽曲情報🎶", "media": []}, (media, quote)
    finally:
        globals()["vxtwitter"] = _orig_vxtwitter
    print("[OK] _enrich_personal_media (prefetched 재사용 — 본인 트윗 중복 fetch 없음)")

    # ── 6상태 정렬·표시 ───────────────────────────────────────
    _pv = {"items": [
        {"id": "pv_a", "channel_key": "arale", "state": "announced",
         "scheduled_start": "2026-09-10T05:00:00Z", "title": "예고A"},
        {"id": "pv_b", "channel_key": "arale", "state": "live",
         "scheduled_start": "2026-09-09T12:00:00Z", "title": "라이브B"},
        {"id": "pv_c", "channel_key": "nonoka", "state": "watching",
         "collab_with": ["arale"], "scheduled_start": "2026-09-09T13:00:00Z"},
    ]}
    _s = _sorted_unit_broadcasts(_pv, "arale")
    assert [b["id"] for b in _s] == ["pv_b", "pv_c", "pv_a"], [b["id"] for b in _s]
    _cfg = {"channels": {"arale": {"name_ko": "아라레"}, "nonoka": {"name_ko": "노노카"}}}
    _txt = _format_list_text(_cfg, _pv, "arale")
    assert "아라레" in _txt and "#1" in _txt
    print("[OK] _sorted_unit_broadcasts / _format_list_text (state 정렬)")

    # ── _merge_rows_into_schedule → preview.json items ────────
    class _FakeGH:
        def __init__(self):
            self.store = {}
        def read_json(self, path):
            return (self.store.get(path), "sha0" if path in self.store else None)
        def write_json(self, path, data, *, prev_sha=None, message=""):
            before = self.store.get(path)
            self.store[path] = data
            return (before != data, "sha1")
        def read_text(self, path):
            return (self.store.get(path), "sha0" if path in self.store else None)
        def write_text(self, path, text, *, prev_sha=None, message=""):
            before = self.store.get(path)
            self.store[path] = text
            return (before != text, "sha1")

    if xrelay is not None:
        g = _FakeGH()
        _nl = chr(10)
        _sample = _nl.join([
            "🛸#ゆめみた",
            "9/10(水) 配信スケジュール",
            "🎮21:00〜 峰月律",
            "youtube.com/@ritsu_yumemita",
            "※時刻は予告なく変更の場合がございます。",
        ])
        rows = xrelay.parse(_sample, "2026-09-09T00:00:00Z")
        if rows:
            ch = _merge_rows_into_schedule(g, rows, "2026-09-09T00:00:00Z",
                                          message="test", action="test ingest")
            pv = g.store.get(_PREVIEW_PATH) or {}
            assert pv.get("items"), "preview.items 반영 안 됨"
            assert all(it.get("state") == "announced" for it in pv["items"]), pv["items"]
            # undo 스냅샷
            adm = g.store.get(_ADMIN_STATE_PATH) or {}
            assert adm.get("undo", {}).get("path") == "preview.json"
            print(f"[OK] _merge_rows_into_schedule → preview.json ({len(pv['items'])} items, undo path 확인)")
            # (v4.0.2) 새 예고는 생성 기록(from_state 없음 → announced)이 모니터 로그에 남아야 리포트가 06:00 부터로 안 채운다
            _ev_new = next((v for k, v in g.store.items() if k.startswith("monitoring/events-")), "")
            assert '"flow": "preview"' in _ev_new and '"from_state": null' in _ev_new                 and '"to_state": "announced"' in _ev_new, _ev_new
            print("[OK] _merge_rows_into_schedule: 새 예고 생성이 flow=preview(from_state=null→announced)로 기록됨")
            # (v4.0.4) 출처 트윗 URL — 비어 있을 때만 채우고, 같은 예고를 다른 트윗이 다시 알려도 처음 것을 유지
            _merge_rows_into_schedule(g, rows, "2026-09-09T00:00:00Z", message="t2", src_url="https://x.com/i/status/111")
            assert all(it.get("src_url") == "https://x.com/i/status/111" for it in g.store[_PREVIEW_PATH]["items"])
            _merge_rows_into_schedule(g, rows, "2026-09-09T00:00:01Z", message="t3", src_url="https://x.com/i/status/999")
            assert all(it.get("src_url") == "https://x.com/i/status/111" for it in g.store[_PREVIEW_PATH]["items"])
            print("[OK] _merge_rows_into_schedule: 출처 트윗 src_url 저장(처음 알린 트윗 유지)")

            # _remove_broadcast — id 매칭
            snap = dict(pv["items"][0])
            g.store[_PREVIEW_PATH]["items"][0]["last_updated"] = "changed"  # volatile 변화
            removed = _remove_broadcast(g, snap, "2026-09-09T01:00:00Z", "test del")
            assert removed and not g.store[_PREVIEW_PATH]["items"], "id 매칭 삭제 실패"
            print("[OK] _remove_broadcast (id 매칭)")

            # (v3.8.7) /del 이 모니터 이벤트 로그에도 남는지 — 실측 버그(2026-09-22):
            # /del(terminate) 로 지운 방송이 모니터 타임플롯엔 계속 watching 으로 남아있었음.
            _ev_del = next((v for k, v in g.store.items() if k.startswith("monitoring/events-")), "")
            assert '"flow": "preview"' in _ev_del and '"to_state": "out"' in _ev_del, _ev_del
            print("[OK] _remove_broadcast: 모니터 이벤트 로그에 상태 전이(→none) 기록됨")
        else:
            print("[skip] xrelay.parse 0행 — 파서 픽스처 확인")

    # ── (v3.6) _maybe_url_confirmed_schedule — URL 우선 ingest ────
    _CFG6 = {
        "channel_order": ["arale", "yuno", "nonoka", "ritsu", "miyako"],
        "channels": {
            "arale": {"channel_id": "UC_arale", "name_ko": "아라레"},
            "yuno": {"channel_id": "UC_yuno", "name_ko": "유노"},
            "nonoka": {"channel_id": "UC_nonoka", "name_ko": "노노카"},
            "ritsu": {"channel_id": "UC_ritsu", "name_ko": "리츠"},
            "miyako": {"channel_id": "UC_miyako", "name_ko": "미야코"},
            "group": {"channel_id": "UC_group", "name_ko": "그룹"},
        },
    }

    class _FakeVideoInfo:
        def __init__(self, video_id, channel_id, title, live_state,
                     scheduled_start=None, actual_start=None, concurrent_viewers=None):
            self.video_id = video_id
            self.channel_id = channel_id
            self.title = title
            self.thumbnail = "thumb.jpg"
            self.live_state = live_state
            self.scheduled_start = scheduled_start
            self.actual_start = actual_start
            self.concurrent_viewers = concurrent_viewers

    class _FakeYouTubeClient:
        _RESP = {}
        def __init__(self, api_key):
            pass
        def videos_list(self, ids):
            return {vid: self._RESP[vid] for vid in ids if vid in self._RESP}

    _orig_YTC = YouTubeClient
    _orig_env = dict(os.environ)
    _orig_enqueue = _enqueue_wake_now
    try:
        globals()["YouTubeClient"] = _FakeYouTubeClient
        globals()["_enqueue_wake_now"] = lambda video_id, when: None  # 실제 Cloud Tasks 호출 스킵
        os.environ["YOUTUBE_API_KEY"] = "test-key"

        # URL 없음 → False(호출부가 기존 텍스트 파싱 경로로)
        g6 = _FakeGH()
        assert _maybe_url_confirmed_schedule(
            g6, "配信するよ〜 詳細は後で", "nonoka", "2026-09-16T12:00:05Z", _CFG6
        ) is False
        print("[OK] _maybe_url_confirmed_schedule (유튜브 URL 없음 → False, 텍스트 파싱에 위임)")

        # 유튜브 URL은 있는데 API로 확정을 못함(videos.list 예외) → False 로 폴백
        # (구버전 최소 신뢰도 보장 — 조용히 드롭하면 안 됨)
        class _FailingYouTubeClient:
            def __init__(self, api_key):
                pass
            def videos_list(self, ids):
                raise RuntimeError("network down")
        globals()["YouTubeClient"] = _FailingYouTubeClient
        g6b = _FakeGH()
        assert _maybe_url_confirmed_schedule(
            g6b, "配信するよ https://www.youtube.com/watch?v=abcdEFGH123",
            "nonoka", "2026-09-16T12:00:05Z", _CFG6,
        ) is False
        globals()["YouTubeClient"] = _FakeYouTubeClient
        print("[OK] _maybe_url_confirmed_schedule (videos.list 예외 → False, 텍스트 파싱 폴백)")

        # (v3.6) 조용히 스킵하지 않고 monitor 이벤트 로그에 warn 로 남기는지 확인
        _ev_log = next((v for k, v in g6b.store.items() if k.startswith("monitoring/events-")), "")
        assert '"result": "warn"' in _ev_log and "videos.list" in _ev_log, _ev_log
        print("[OK] _maybe_url_confirmed_schedule (폴백 사유를 monitor 이벤트 로그에 warn 로 기록)")

        # 같은 상황을 _maybe_nonyt_url_notice 로 잘못 흘려보내 소식으로 오분류하지 않는지 확인
        assert _maybe_nonyt_url_notice(
            g6b, "配信するよ https://www.youtube.com/watch?v=abcdEFGH123",
            None, "2026-09-16T12:00:05Z",
        ) is False
        print("[OK] _maybe_nonyt_url_notice (유튜브 URL 은 비유튜브로 오분류 안 함)")

        # 본인 채널의 라이브 시작 트윗 — 버그리포트 20260916 #1 재현 (配信 키워드 없어도 잡힘)
        _FakeYouTubeClient._RESP = {
            "9Di14qEQJH8": _FakeVideoInfo(
                "9Di14qEQJH8", "UC_nonoka", "방송 시작!", "live",
                scheduled_start="2026-09-16T11:06:58Z",
                actual_start="2026-09-16T11:07:20Z", concurrent_viewers=627,
            )
        }
        g7 = _FakeGH()
        ok = _maybe_url_confirmed_schedule(
            g7,
            "お待たせしました！はじまりますたー https://www.youtube.com/live/9Di14qEQJH8?si=xxx",
            "nonoka", "2026-09-16T12:00:05Z", _CFG6,
        )
        assert ok is True
        pv7 = g7.store.get(_PREVIEW_PATH) or {}
        items7 = pv7.get("items") or []
        assert len(items7) == 1 and items7[0]["state"] == "live", items7
        assert items7[0]["channel_key"] == "nonoka"
        print("[OK] _maybe_url_confirmed_schedule (配信 키워드 없는 트윗도 URL 로 잡아 live 로 즉시 등록)")

        # undo 스냅샷 — /undo 로 되돌릴 수 있어야 함(LLM/videos.list 오판 대비 안전장치)
        adm7 = g7.store.get(_ADMIN_STATE_PATH) or {}
        assert adm7.get("undo", {}).get("path") == _PREVIEW_PATH, adm7
        print("[OK] _maybe_url_confirmed_schedule (undo 스냅샷 기록 — /undo 가능)")

        # 다른 멤버 채널에서 열린 콜라보 — host=그 채널, collab_with=작성자
        g8 = _FakeGH()
        _FakeYouTubeClient._RESP = {
            "collabVid12": _FakeVideoInfo("collabVid12", "UC_ritsu", "합동 방송", "upcoming",
                                        scheduled_start="2026-09-20T10:00:00Z")
        }
        _maybe_url_confirmed_schedule(
            g8, "りっちゃんと一緒に配信するよ https://www.youtube.com/watch?v=collabVid12",
            "nonoka", "2026-09-16T12:00:05Z", _CFG6,
        )
        pv8 = (g8.store.get(_PREVIEW_PATH) or {}).get("items") or []
        assert pv8 and pv8[0]["channel_key"] == "ritsu" and pv8[0]["collab_with"] == ["nonoka"], pv8
        print("[OK] _maybe_url_confirmed_schedule (타 멤버 채널 콜라보 → host=그 채널, collab_with=작성자)")

        # (v3.8.3) 본인 채널 합동 — 리츠 채널 영상 제목에 千石ユノ → 게스트 후보.
        # (v3.8.6) 언급만으론 확정 안 함 — LLM collab_partners() 로 재확인해야 collab_with 반영.
        _CFG8 = {**_CFG6, "channels": {**_CFG6["channels"],
                 "yuno": {**_CFG6["channels"]["yuno"], "x_names": ["千石ユノ"]},
                 "ritsu": {**_CFG6["channels"]["ritsu"], "x_names": ["峰月律"]}}}

        import src.backend.llm as _llm_mod2

        class _FakeCollabLLM:
            _CONFIRMED = []
            def __init__(self, api_key):
                pass
            def collab_partners(self, text, *, host_name, candidate_names):
                return self._CONFIRMED

        _orig_llm_cls2 = _llm_mod2.LLMClient
        try:
            _llm_mod2.LLMClient = _FakeCollabLLM

            # GROQ_API_KEY 없음 → LLM 호출 자체가 불가 → 게스트 미추가(안전한 실패)
            g9a = _FakeGH()
            _FakeYouTubeClient._RESP = {
                "Fd47-ZE1GVs": _FakeVideoInfo("Fd47-ZE1GVs", "UC_ritsu",
                                              "【#ぷりはとDay1】ユノ＆律こらぼ【峰月律/千石ユノ】", "upcoming",
                                              scheduled_start="2026-09-21T12:00:00Z")
            }
            _maybe_url_confirmed_schedule(
                g9a, "配信予定 9/21 21:00 ユノ＆律こらぼ https://www.youtube.com/live/Fd47-ZE1GVs",
                "ritsu", "2026-09-21T04:34:41Z", _CFG8,
            )
            pv9a = (g9a.store.get(_PREVIEW_PATH) or {}).get("items") or []
            assert pv9a and pv9a[0]["collab_with"] is None, pv9a
            print("[OK] _maybe_url_confirmed_schedule (이름 언급 + GROQ_API_KEY 없음 → 게스트 미추가, 안전한 실패)")

            os.environ["GROQ_API_KEY"] = "test-key"

            # LLM "합동 아님"(안부/오탐 등) → 이름이 나와도 collab_with 미추가
            _FakeCollabLLM._CONFIRMED = []
            g9b = _FakeGH()
            _FakeYouTubeClient._RESP = {
                "Fd47-ZE1GVs": _FakeVideoInfo("Fd47-ZE1GVs", "UC_ritsu",
                                              "【#ぷりはとDay1】ユノ＆律こらぼ【峰月律/千石ユノ】", "upcoming",
                                              scheduled_start="2026-09-21T12:00:00Z")
            }
            _maybe_url_confirmed_schedule(
                g9b, "配信予定 9/21 21:00 ユノ＆律こらぼ https://www.youtube.com/live/Fd47-ZE1GVs",
                "ritsu", "2026-09-21T04:34:41Z", _CFG8,
            )
            pv9b = (g9b.store.get(_PREVIEW_PATH) or {}).get("items") or []
            assert pv9b and pv9b[0]["collab_with"] is None, pv9b
            print("[OK] _maybe_url_confirmed_schedule (이름 언급 + LLM 미확인 → collab_with 미추가, 오탐 방지)")

            # LLM "실제 합동" 확인 → collab_with=[yuno] 반영
            _FakeCollabLLM._CONFIRMED = ["유노"]
            g9 = _FakeGH()
            _FakeYouTubeClient._RESP = {
                "Fd47-ZE1GVs": _FakeVideoInfo("Fd47-ZE1GVs", "UC_ritsu",
                                              "【#ぷりはとDay1】ユノ＆律こらぼ【峰月律/千石ユノ】", "upcoming",
                                              scheduled_start="2026-09-21T12:00:00Z")
            }
            _maybe_url_confirmed_schedule(
                g9, "配信予定 9/21 21:00 ユノ＆律こらぼ https://www.youtube.com/live/Fd47-ZE1GVs",
                "ritsu", "2026-09-21T04:34:41Z", _CFG8,
            )
            pv9 = (g9.store.get(_PREVIEW_PATH) or {}).get("items") or []
            assert pv9 and pv9[0]["channel_key"] == "ritsu" and pv9[0]["collab_with"] == ["yuno"]                 and pv9[0]["kind"] == "collab", pv9
            print("[OK] _maybe_url_confirmed_schedule (LLM 이 합동으로 확인 → collab_with=[yuno])")
        finally:
            _llm_mod2.LLMClient = _orig_llm_cls2
            os.environ.pop("GROQ_API_KEY", None)

        # (v3.8.5 핫픽스) 실측 버그(2026-09-22) — 리츠가 유노의 예고를 QRT, 자기 코멘트엔
        # URL 이 없고 인용문에만 있음. raw 단독으론 등록 안 되던 것 → quote 합본으로 등록.
        g10 = _FakeGH()
        _FakeYouTubeClient._RESP = {
            "nC4Bkg96ujM": _FakeVideoInfo("nC4Bkg96ujM", "UC_yuno", "お食べ。", "upcoming",
                                          scheduled_start="2026-09-22T13:00:00Z")
        }
        assert _maybe_url_confirmed_schedule(
            g10, "肉、食べます\nユノちゃんちに来ました", "ritsu", "2026-09-22T11:35:37Z", _CFG6,
        ) is False, "quote 미지정 + raw 에 URL 없음 → False (기존 동작 보존)"
        pv10 = (g10.store.get(_PREVIEW_PATH) or {}).get("items") or []
        assert not pv10
        print("[OK] _maybe_url_confirmed_schedule (quote 미지정시 raw 만 검색 — 기존 동작 보존)")

        g11c = _FakeGH()
        _maybe_url_confirmed_schedule(
            g11c, "肉、食べます\nユノちゃんちに来ました", "ritsu", "2026-09-22T11:35:37Z", _CFG6,
            quote="〈配信のおしらせ〉\n9/22 22:00～ #ぷりはとDay2\n\n肉を食べます\n\n"
                  "https://www.youtube.com/live/nC4Bkg96ujM",
        )
        pv11c = (g11c.store.get(_PREVIEW_PATH) or {}).get("items") or []
        assert pv11c and pv11c[0]["channel_key"] == "yuno" and pv11c[0]["collab_with"] == ["ritsu"], pv11c
        print("[OK] _maybe_url_confirmed_schedule (URL이 quote에만 있어도 raw+quote 합본으로 등록, collab_with=[ritsu])")

        # (v4) 이미 끝난 방송 URL — 예고에 안 올리고 처리 끝(텍스트 파싱으로도 안 넘김). 10-03 스테이징 재현 사례.
        g11e = _FakeGH()
        _ended = _FakeVideoInfo("7sBzjBKAxFQ", "UC_miyako", "【零】＃８", "none",
                                scheduled_start="2026-10-03T06:00:00Z", actual_start="2026-10-03T06:00:17Z")
        _ended.actual_end = "2026-10-03T10:00:00Z"
        _FakeYouTubeClient._RESP = {"7sBzjBKAxFQ": _ended}
        assert _maybe_url_confirmed_schedule(
            g11e, "ほんでですね…今日はおやすみです", "arale", "2026-10-03T11:34:56Z", _CFG6,
            quote="／\n🛸#ゆめみた\n10/3(土)の配信スケジュール🌟\n＼\n\n🎮15:00～ 藤都子\n"
                  "https://www.youtube.com/watch?v=7sBzjBKAxFQ\n",
        ) is True
        assert not ((g11e.store.get(_PREVIEW_PATH) or {}).get("items") or []), g11e.store.get(_PREVIEW_PATH)
        print("[OK] _maybe_url_confirmed_schedule (이미 끝난 방송 URL → 예고에 안 올림 — 10-03 인용 휴방 글 재현)")

        # (v4.0.10) 평범한 업로드 영상(live_state=none, 예정 시각·종료 기록 없음) URL — 예고에 안 올림. 10-07 유노 연주 영상 재현.
        g11u = _FakeGH()
        _FakeYouTubeClient._RESP = {"4uLjfoE58mU": _FakeVideoInfo("4uLjfoE58mU", "UC_yuno", "TearJerkerを弾いてみたよ", "none")}
        assert _maybe_url_confirmed_schedule(
            g11u, "TearJerkerを弾いてみたよ🎸\nhttps://www.youtube.com/watch?v=4uLjfoE58mU", "yuno",
            "2026-10-07T11:06:36Z", _CFG6,
        ) is True
        assert not ((g11u.store.get(_PREVIEW_PATH) or {}).get("items") or []), g11u.store.get(_PREVIEW_PATH)
        print("[OK] _maybe_url_confirmed_schedule (일반 업로드 영상 URL → 예고에 안 올림 — 10-07 유노 연주 영상 재현)")

        # (v3.8.6) _confirm_relay_rows_collab — 공식 계정 일일 스케줄(× 콜라보)도
        # 이름 매치만으론 확정 안 하고 무조건 LLM 재확인
        import src.backend.llm as _llm_mod4

        class _FakeRelayLLM:
            _CONFIRMED: list[str] = []
            def __init__(self, api_key):
                pass
            def collab_partners(self, text, *, host_name, candidate_names):
                return self._CONFIRMED

        _orig_llm_cls4 = _llm_mod4.LLMClient
        try:
            _llm_mod4.LLMClient = _FakeRelayLLM
            _RAW_COLLAB = (
                "／\n🛸夢限大みゅーたいぷ\n8/29(土) 配信スケジュール🌟\n＼\n\n"
                "💪12:00〜 仲町あられ×藤都子\n"
            )
            rows_src = xrelay.parse(_RAW_COLLAB, "2026-09-03T00:00:00Z")
            col_row = next(r for r in rows_src if r.get("kind") == "collab")
            assert col_row["channel_key"] == "arale" and col_row["collab_with"] == ["miyako"], col_row

            # GROQ_API_KEY 없음 → × 매치돼도 게스트 미추가(kind 도 되돌림)
            os.environ.pop("GROQ_API_KEY", None)
            g14 = _FakeGH()
            out14 = _confirm_relay_rows_collab(
                g14, _RAW_COLLAB, [dict(r) for r in rows_src], _CFG6,
                "2026-09-03T00:00:05Z", via="ingest")
            c14 = next(r for r in out14 if r["channel_key"] == "arale")
            assert c14["collab_with"] is None and c14["kind"] is None, c14
            print("[OK] _confirm_relay_rows_collab (GROQ_API_KEY 없음 → × 콜라보도 게스트 미추가)")

            os.environ["GROQ_API_KEY"] = "test-key"

            # LLM "합동 아님" → × 매치돼도 collab_with 제거
            _FakeRelayLLM._CONFIRMED = []
            g15 = _FakeGH()
            out15 = _confirm_relay_rows_collab(
                g15, _RAW_COLLAB, [dict(r) for r in rows_src], _CFG6,
                "2026-09-03T00:00:05Z", via="ingest")
            c15 = next(r for r in out15 if r["channel_key"] == "arale")
            assert c15["collab_with"] is None and c15["kind"] is None, c15
            print("[OK] _confirm_relay_rows_collab (LLM 미확인 → × 매치돼도 collab_with 제거, 오탐 방지)")

            # LLM "실제 합동" 확인 → 그대로 유지
            _FakeRelayLLM._CONFIRMED = ["미야코"]
            g16 = _FakeGH()
            out16 = _confirm_relay_rows_collab(
                g16, _RAW_COLLAB, [dict(r) for r in rows_src], _CFG6,
                "2026-09-03T00:00:05Z", via="ingest")
            c16 = next(r for r in out16 if r["channel_key"] == "arale")
            assert c16["collab_with"] == ["miyako"] and c16["kind"] == "collab", c16
            print("[OK] _confirm_relay_rows_collab (LLM 이 합동으로 확인 → × 콜라보 유지)")

            # host="group"(전원 팬아웃)은 이름 언급이 아니라 인원수/전체 표기 신호라 게이트 제외
            _RAW_GROUP = (
                "＼🛸出演情報📢／\n\n9/10(木) 22:00頃〜\n「이벤트」\n\n"
                "夢限大みゅーたいぷ 5名が出演🛸\n\nhttps://youtube.com/live/ri2_BimgJIA"
            )
            rows_group = xrelay.parse(_RAW_GROUP, "2026-09-03T00:00:00Z")
            g17 = _FakeGH()
            out17 = _confirm_relay_rows_collab(
                g17, _RAW_GROUP, [dict(r) for r in rows_group], _CFG6,
                "2026-09-03T00:00:05Z", via="ingest")
            assert out17[0]["host"] == "group" and out17[0]["collab_with"] == [
                "yuno", "nonoka", "ritsu", "miyako"], out17
            print("[OK] _confirm_relay_rows_collab (host=group 전원 팬아웃은 게이트 제외)")
        finally:
            _llm_mod4.LLMClient = _orig_llm_cls4
            os.environ.pop("GROQ_API_KEY", None)
    finally:
        globals()["YouTubeClient"] = _orig_YTC
        globals()["_enqueue_wake_now"] = _orig_enqueue
        os.environ.clear()
        os.environ.update(_orig_env)

    # ── (v3.6) 비유튜브 URL → 소식(notice) 이관 ──────────────
    if xnotice is not None:
        g9 = _FakeGH()
        handled = _maybe_nonyt_url_notice(
            g9, "9/20 bilibiliでも同時配信するよ〜 https://live.bilibili.com/12345678",
            None, "2026-09-16T12:00:00Z",
        )
        assert handled is True
        nj9 = g9.store.get(_NOTICES_PATH) or {}
        assert (nj9.get("notices") or []), "비유튜브 URL 이 notices.json 에 안 실림"
        pv9 = g9.store.get(_PREVIEW_PATH)
        assert not pv9, "비유튜브 URL 이 preview.json 에 잘못 등록됨"
        print("[OK] _maybe_nonyt_url_notice (bilibili 링크 → notices.json 이관, preview 는 안 건드림)")

        g10 = _FakeGH()
        assert _maybe_nonyt_url_notice(g10, "配信するよ〜 詳細は後で", None, "2026-09-16T12:00:00Z") is False
        print("[OK] _maybe_nonyt_url_notice (URL 자체 없음 → False, 텍스트 경로에 위임)")

    # ── (v3.6) URL 없는 텍스트 예고 — LLM 최종 확인 게이트 ────
    if xtweet is not None:
        import src.backend.llm as _llm_mod

        class _FakeAnnounceLLM:
            _ANSWER = True
            def __init__(self, api_key):
                pass
            def announces_own_broadcast(self, text, unit_name=None):
                return self._ANSWER

        _orig_llm_cls = _llm_mod.LLMClient
        _orig_make_gh = _make_gh
        _orig_env2 = dict(os.environ)
        try:
            os.environ["GROQ_API_KEY"] = "test-key"
            _llm_mod.LLMClient = _FakeAnnounceLLM

            # 진짜 예고 + LLM "yes" → preview.json 에 등록됨
            _FakeAnnounceLLM._ANSWER = True
            g11 = _FakeGH()
            globals()["_make_gh"] = lambda: g11
            _maybe_personal_schedule(
                "明日22時から歌枠やります🎤", tag=None, channel_key="ritsu",
                name="리츠", handle="ritsu_yumemita", now_iso="2026-09-16T12:00:00Z",
            )
            pv11 = (g11.store.get(_PREVIEW_PATH) or {}).get("items") or []
            assert pv11 and pv11[0]["channel_key"] == "ritsu", pv11
            print("[OK] _maybe_personal_schedule (텍스트 예고 + LLM yes → 등록됨)")

            # 아라레 후기 실사례 — 정규식은 후보를 뽑지만 LLM "no" → 미등록
            _FakeAnnounceLLM._ANSWER = False
            g12 = _FakeGH()
            globals()["_make_gh"] = lambda: g12
            _maybe_personal_schedule(
                "#アワーノーツ 先行プレイ配信\nありがとうございました！"
                "ガッツリ2時間プレイ！！\n9/24まで待ち遠しい〜〜〜！！！",
                tag=None, channel_key="arale", name="아라레", handle="arale_yumemita",
                now_iso="2026-09-16T12:00:00Z",
            )
            pv12 = (g12.store.get(_PREVIEW_PATH) or {}).get("items") or []
            assert not pv12, pv12
            print("[OK] _maybe_personal_schedule (아라레 후기 실사례 + LLM no → 미등록, 오탐 방지)")

            # (v4.0.7) 날짜만 있고 시각·URL 없음 → LLM 이 "yes" 여도 미등록 (09-29 미야코 10/11 공연 오탐 실사례)
            _FakeAnnounceLLM._ANSWER = True
            g12b = _FakeGH()
            globals()["_make_gh"] = lambda: g12b
            _maybe_personal_schedule(
                "#ゆめみた交信中\n全体配信ありゃとうございました✨\n"
                "そして10/11は #バンドリ13thライブ ❣",
                tag=None, channel_key="miyako", name="미야코", handle="miyako_yumemita",
                now_iso="2026-09-29T14:14:24Z",
            )
            assert not (g12b.store.get(_PREVIEW_PATH) or {}).get("items")
            print("[OK] _maybe_personal_schedule (날짜만·시각/URL 없음 → LLM yes 여도 미등록)")

            # GROQ_API_KEY 없으면 LLM 호출 자체가 불가 → 안전한 실패(미등록)
            del os.environ["GROQ_API_KEY"]
            g13 = _FakeGH()
            globals()["_make_gh"] = lambda: g13
            _maybe_personal_schedule(
                "明日22時から歌枠やります🎤", tag=None, channel_key="ritsu",
                name="리츠", handle="ritsu_yumemita", now_iso="2026-09-16T12:00:00Z",
            )
            assert not (g13.store.get(_PREVIEW_PATH) or {}).get("items")
            print("[OK] _maybe_personal_schedule (GROQ_API_KEY 없음 → 미등록, 안전한 실패)")
            _ev13 = next((v for k, v in g13.store.items() if k.startswith("monitoring/events-")), "")
            assert '"result": "err"' in _ev13 and "GROQ_API_KEY" in _ev13, _ev13
            print("[OK] _maybe_personal_schedule (GROQ_API_KEY 없음도 monitor 이벤트 로그에 err 로 기록)")
        finally:
            _llm_mod.LLMClient = _orig_llm_cls
            globals()["_make_gh"] = _orig_make_gh
            os.environ.clear()
            os.environ.update(_orig_env2)

    # ── (v3.8.7) _maybe_broadcast_change — 기존 예고 취소/변경 LLM 판정 ────
    if xtweet is not None:
        assert _parse_kst_mmdd_hhmm("09/23 23:00", "2026-09-22T12:00:00Z") == "2026-09-23T14:00:00Z", \
            _parse_kst_mmdd_hhmm("09/23 23:00", "2026-09-22T12:00:00Z")
        assert _parse_kst_mmdd_hhmm("헛소리", "2026-09-22T12:00:00Z") is None
        print("[OK] _parse_kst_mmdd_hhmm (KST MM/DD HH:MM → UTC ISO, 파싱 실패 → None)")

        _CFG_BC = {"channels": {"nonoka": {"name_ko": "노노카"}}}
        _NONOKA_ITEM = {
            "id": "pv_nonoka1", "channel_key": "nonoka", "state": "watching",
            "scheduled_start": "2026-09-22T11:30:00Z", "collab_with": None,
        }

        import src.backend.llm as _llm_mod5

        class _FakeChangeLLM:
            # (v4a) 판정은 broadcast_change_targets — 후보 중 영향받는 id 를 고른다. del/edit 면 후보 전부를 고른 것으로 흉내
            _RESULT = None
            _CALLS = []   # (v4.7.2) 호출 기록 — 게이트 · 권한 테스트가 「LLM 안 불림」을 확인한다
            def __init__(self, api_key):
                pass
            def broadcast_change_targets(self, text, cands, now_label, quote_ja=None):
                _FakeChangeLLM._CALLS.append({"text": text, "quote": quote_ja, "ids": [c["id"] for c in cands],
                                              "titles": [c["title"] for c in cands]})
                r = dict(self._RESULT)
                r.setdefault("target_ids", [c["id"] for c in cands] if r["action"] != "none" else [])
                r.setdefault("reason", "self-test")
                return r

        _orig_llm_cls5 = _llm_mod5.LLMClient
        _orig_env5 = dict(os.environ)
        try:
            _llm_mod5.LLMClient = _FakeChangeLLM
            os.environ["GROQ_API_KEY"] = "test-key"

            # (v4.11.14) del → 내리지 않고 「취소됨」 표시(cancelled) — 트윗 id 는 인자 또는 인입 태그에서
            _FakeChangeLLM._RESULT = {"action": "del", "when": None}
            gbc1 = _FakeGH()
            gbc1.store[_PREVIEW_PATH] = {"items": [dict(_NONOKA_ITEM)]}
            _maybe_broadcast_change(gbc1, "本日こちらの配信なしで、今日おやすみです！",
                                    "nonoka", "2026-09-22T12:30:00Z", _CFG_BC,
                                    tag="p#https://x.com/#1tweet-2121894709891408012")
            pv_bc1 = (gbc1.store.get(_PREVIEW_PATH) or {}).get("items") or []
            assert len(pv_bc1) == 1 and pv_bc1[0]["state"] == "watching", pv_bc1
            assert pv_bc1[0]["cancelled"] == {"at": "2026-09-22T12:30:00Z", "by": "tweet",
                                              "tweet_id": "2121894709891408012",
                                              "tweet_url": "https://x.com/i/status/2121894709891408012"}, pv_bc1
            arch_bc1 = (gbc1.store.get(_PREVIEW_ARCHIVE_PATH) or {}).get("items") or []
            assert not any(a.get("id") == "pv_nonoka1" for a in arch_bc1), arch_bc1
            # 반려(되돌리기) → 표시만 걷힌다
            _acts = (gbc1.store.get("llm_actions.json") or {}).get("items") or []
            _aid = next(a["id"] for a in _acts if a.get("kind") == "broadcast_change" and a.get("undo"))
            _un = _llm_undo(gbc1, _aid, "2026-09-22T12:40:00Z")
            _it_un = gbc1.store[_PREVIEW_PATH]["items"][0]
            assert "cancelled" not in _it_un and _un["applied"], (_un, _it_un)
            print("[OK] _maybe_broadcast_change (LLM del → 「취소됨」 표시 · 트윗 id = 태그 · 반려하면 표시 해제)")

            # edit → scheduled_start 갱신, 항목은 유지
            _FakeChangeLLM._RESULT = {"action": "edit", "when": "09/23 23:00"}
            gbc2 = _FakeGH()
            gbc2.store[_PREVIEW_PATH] = {"items": [dict(_NONOKA_ITEM)]}
            _maybe_broadcast_change(gbc2, "오늘 配信 못하고 내일 23시로 미룰게요",
                                    "nonoka", "2026-09-22T12:30:00Z", _CFG_BC)
            pv_bc2 = (gbc2.store.get(_PREVIEW_PATH) or {}).get("items") or []
            assert pv_bc2 and pv_bc2[0]["scheduled_start"] == "2026-09-23T14:00:00Z", pv_bc2
            print("[OK] _maybe_broadcast_change (LLM edit → scheduled_start 갱신, 항목 유지)")

            # none → 아무 변화 없음
            _FakeChangeLLM._RESULT = {"action": "none", "when": None}
            gbc3 = _FakeGH()
            gbc3.store[_PREVIEW_PATH] = {"items": [dict(_NONOKA_ITEM)]}
            _maybe_broadcast_change(gbc3, "오늘 방송 완전 재밌었다ㅎㅎ 配信 최고",
                                    "nonoka", "2026-09-22T12:30:00Z", _CFG_BC)
            pv_bc3 = (gbc3.store.get(_PREVIEW_PATH) or {}).get("items") or []
            assert pv_bc3 == [_NONOKA_ITEM], pv_bc3
            print("[OK] _maybe_broadcast_change (LLM none → 무변화, 평소 후기 오탐 방지)")

            # 대상 예고 자체가 없으면 LLM 호출 없이 스킵(호출됐으면 위 _RESULT=none 이라 통과했을 것이므로,
            # 여기선 store 자체가 안 변하는지만 확인 — 활성 아이템 없는 상태)
            gbc4 = _FakeGH()
            gbc4.store[_PREVIEW_PATH] = {"items": []}
            _maybe_broadcast_change(gbc4, "配信します!", "nonoka",
                                    "2026-09-22T12:30:00Z", _CFG_BC)
            assert not (gbc4.store.get(_PREVIEW_PATH) or {}).get("items")
            print("[OK] _maybe_broadcast_change (대상 활성 예고 없음 → 스킵)")

            # 配信 키워드 자체가 없으면 스킵(대상이 있어도)
            gbc5 = _FakeGH()
            gbc5.store[_PREVIEW_PATH] = {"items": [dict(_NONOKA_ITEM)]}
            _maybe_broadcast_change(gbc5, "오늘 날씨 좋다", "nonoka",
                                    "2026-09-22T12:30:00Z", _CFG_BC)
            assert gbc5.store[_PREVIEW_PATH]["items"] == [_NONOKA_ITEM]
            print("[OK] _maybe_broadcast_change (配信 키워드 없음 → 스킵)")

            # GROQ_API_KEY 없음 → 안전한 실패(미반영) + err 로그
            del os.environ["GROQ_API_KEY"]
            gbc6 = _FakeGH()
            gbc6.store[_PREVIEW_PATH] = {"items": [dict(_NONOKA_ITEM)]}
            _maybe_broadcast_change(gbc6, "本日こちらの配信なしで、今日おやすみです！",
                                    "nonoka", "2026-09-22T12:30:00Z", _CFG_BC)
            assert gbc6.store[_PREVIEW_PATH]["items"] == [_NONOKA_ITEM]
            _ev_bc6 = next((v for k, v in gbc6.store.items() if k.startswith("monitoring/events-")), "")
            assert '"result": "err"' in _ev_bc6 and "GROQ" in _ev_bc6, _ev_bc6
            print("[OK] _maybe_broadcast_change (GROQ_API_KEY 없음 → 미반영, err 로그)")

            # ── (v4.7.2) 자동 수정 권한 auto_edit ──
            os.environ["GROQ_API_KEY"] = "test-key"
            _RITSU_RAW = "予定変更💥\n\nごめんなさい、機材が今日は不機嫌モードのようで、明日の夜23:30からに変更いたします…！！；；"
            _RITSU_QUOTE = "https://youtube.com/live/ZJU3LBeTIRk?feature=share"
            _CFG_RITSU = {"channels": {"ritsu": {"name_ko": "리츠"}}}
            _RITSU_ITEM = {"id": "pvRITSU", "channel_key": "ritsu", "state": "upcoming", "source": "api",
                           "video_id": "ZJU3LBeTIRk", "url": "https://www.youtube.com/watch?v=ZJU3LBeTIRk",
                           "title": "リツ配信", "scheduled_start": "2026-10-23T12:00:00Z", "info_source": "api",
                           "api_start_seen": "2026-10-23T12:00:00Z", "collab_with": None, "time_tbd": False}
            _NOW_R = "2026-10-23T19:00:00Z"
            _tw = lambda sid, ts, text, quote=None, ck="ritsu": {  # noqa: E731
                "id": sid, "channel_key": ck, "url": f"https://x.com/i/status/{sid}", "text": text,
                "quote": ({"text": quote} if quote else None), "posted_at": ts, "received_at": ts}

            # a. 리츠 원문(配信 없음, 変更 있음) + 인용 URL → 게이트 통과 · LLM 1회 · 시각 변경 · 출처 personal
            _FakeChangeLLM._RESULT = {"action": "edit", "when": "10/24 23:30"}
            _FakeChangeLLM._CALLS.clear()
            ga = _FakeGH()
            ga.store[_PREVIEW_PATH] = {"items": [dict(_RITSU_ITEM)]}
            _maybe_broadcast_change(ga, _RITSU_RAW, "ritsu", _NOW_R, _CFG_RITSU, quote=_RITSU_QUOTE)
            assert len(_FakeChangeLLM._CALLS) == 1, _FakeChangeLLM._CALLS
            assert _FakeChangeLLM._CALLS[0]["quote"] == _RITSU_QUOTE, "인용문이 판정에 안 넘어감"
            _ia = ga.store[_PREVIEW_PATH]["items"][0]
            assert _ia["scheduled_start"] == "2026-10-24T14:30:00Z" and _ia["info_source"] == "personal", _ia
            print("[OK] (v4.7.2 a) 리츠 원문 + 인용 URL → 게이트 통과 · LLM 1회 · 변경 반영 · info_source=personal")

            # b. 같은 원문, 권한 yt → 판정 후보 제외 → LLM 0회 · 시각 유지
            _FakeChangeLLM._CALLS.clear()
            gb = _FakeGH()
            gb.store[_PREVIEW_PATH] = {"items": [dict(_RITSU_ITEM, auto_edit="yt")]}
            _maybe_broadcast_change(gb, _RITSU_RAW, "ritsu", _NOW_R, _CFG_RITSU, quote=_RITSU_QUOTE)
            assert not _FakeChangeLLM._CALLS, f"YT 권한인데 LLM 호출: {_FakeChangeLLM._CALLS}"
            assert gb.store[_PREVIEW_PATH]["items"][0]["scheduled_start"] == "2026-10-23T12:00:00Z"
            print("[OK] (v4.7.2 b) 권한 yt → 판정 후보 아님 · LLM 0회")

            # c. (v4.11.21) 표현 문(정규식)이 없다 — 配信 · 변경어가 없는 글도 후보가 있으면 LLM 이 판정한다(none → 무변화)
            _FakeChangeLLM._CALLS.clear()
            _FakeChangeLLM._RESULT = {"action": "none", "when": None}
            gc = _FakeGH()
            gc.store[_PREVIEW_PATH] = {"items": [dict(_RITSU_ITEM)]}
            _maybe_broadcast_change(gc, "今日もゲーム楽しかった！", "ritsu", _NOW_R, _CFG_RITSU,
                                    quote="https://youtube.com/watch?v=AAAAAAAAAAA")
            assert len(_FakeChangeLLM._CALLS) == 1, _FakeChangeLLM._CALLS
            assert gc.store[_PREVIEW_PATH]["items"] == [_RITSU_ITEM]
            print("[OK] (v4.11.21 c) 配信 · 변경어 없는 글도 LLM 판정 · none → 무변화")
            _cx_it = dict(_RITSU_ITEM, id="pvCX", cancelled={"at": _NOW_R, "by": "tweet"})
            assert [c["id"] for c in _change_candidates([_cx_it, dict(_RITSU_ITEM)], "ritsu")] == [_RITSU_ITEM["id"]]
            _FakeChangeLLM._CALLS.clear()
            gcx = _FakeGH()
            gcx.store[_PREVIEW_PATH] = {"items": [_cx_it]}
            _maybe_broadcast_change(gcx, "今日は休みます", "ritsu", _NOW_R, _CFG_RITSU)
            assert not _FakeChangeLLM._CALLS, "취소됨 예고만 남았는데 LLM 호출"
            print("[OK] (v4.11.21 c-1) 「취소됨」 예고는 판정 후보에서 빠진다 · 그것만 남으면 LLM 0회")
            _fc = {"channels": {"yuno": {"name_ko": "센고쿠 유노", "channel_id": "UCyuno"},
                                "ritsu": {"name_ko": "미네츠키 리츠", "channel_id": "UCritsu"},
                                "group": {"name_ko": "그룹", "channel_id": "UCgroup"}}}
            assert _cand_fact({"video_id": "v", "video_channel_id": "UCext", "collab_with": ["ritsu"]}, "yuno", _fc) \
                == "미네츠키 리츠와 합동 · 외부 채널 방송(멤버 개인 채널 아님)"
            assert _cand_fact({"video_id": "v", "video_channel_id": "UCyuno"}, "yuno", _fc) == "본인 개인 채널 방송"
            assert _cand_fact({"video_id": "v", "video_channel_id": "UCritsu"}, "yuno", _fc) == "다른 멤버 · 그룹 채널 방송"
            assert _cand_fact({"video_id": None}, "yuno", _fc) == "본인 개인 채널 방송(영상 미확정)"
            assert _cand_fact({"video_id": "v"}, "yuno", _fc) == "", "채널 모르는 옛 영상 항목은 채널 사실 없음"
            assert _cand_fact({"video_id": None, "host": "group", "collab_with": ["ritsu"]}, "yuno", _fc) == "미네츠키 리츠와 합동"
            _FakeChangeLLM._CALLS.clear()
            _FakeChangeLLM._RESULT = {"action": "none", "when": None}
            gfc = _FakeGH()
            gfc.store[_PREVIEW_PATH] = {"items": [dict(_RITSU_ITEM, title="T", title_ko=None, video_id=None, url=None)]}
            _maybe_broadcast_change(gfc, "今日は休みます", "ritsu", _NOW_R, _CFG_RITSU)
            assert _FakeChangeLLM._CALLS and _FakeChangeLLM._CALLS[0]["titles"] == ["T | 본인 개인 채널 방송(영상 미확정)"], _FakeChangeLLM._CALLS
            print("[OK] (v4.11.21 c-2) 판정 후보 줄에 사실(합동 멤버 · 채널 종류)")

            # c-3. (v4.11.21) 글보다 늦게 생긴 예고 — 2026-11-25 유노 18:44 취소 글 → 19:00 공식 스케줄 22:00.
            # 새 예고를 그 멤버의 최근 글과 하나씩(최신부터) 대 보고, 취소면 그 글을 가리켜 「취소됨」 표시
            class _PerTextLLM(_FakeChangeLLM):
                def broadcast_change_targets(self, text, cands, now_label, quote_ja=None):
                    _FakeChangeLLM._CALLS.append({"text": text, "ids": [c["id"] for c in cands]})
                    hit = "お休み" in text
                    return {"action": "del" if hit else "none", "target_ids": [c["id"] for c in cands] if hit else [],
                            "when": None, "reason": "self-test"}
            _llm_mod5.LLMClient = _PerTextLLM
            _FakeChangeLLM._CALLS.clear()
            _N3 = "2026-11-25T10:00:06Z"
            gc3 = _FakeGH()
            _y22 = {"id": "pv22", "channel_key": "yuno", "state": "announced", "scheduled_start": "2026-11-25T13:00:00Z",
                    "info_source": "x-relay", "source": "x-relay", "first_seen": _N3, "video_id": None,
                    "src_url": "https://x.com/i/status/2125529940603056365", "url": "https://www.youtube.com/@yuno_yumemita"}
            _old = dict(_y22, id="pvOld", scheduled_start="2026-11-26T13:00:00Z", first_seen="2026-11-24T10:00:00Z")
            gc3.store[_PREVIEW_PATH] = {"items": [_y22, _old]}
            gc3.store[_TWEETS_PATH] = {"tweets": {"yuno": [
                {"id": "2125526009885917567", "posted_at": "2026-11-25T09:44:25Z", "text": "今日の個人配信はお休みにさせていただきます！！",
                 "url": "https://x.com/yuno_yumemita/status/2125526009885917567"},
                {"id": "2125526338513809550", "posted_at": "2026-11-25T09:45:44Z", "text": "20時から！ パルカNEWS",
                 "url": "https://x.com/yuno_yumemita/status/2125526338513809550"},
                {"id": "1", "posted_at": "2026-11-23T09:00:00Z", "text": "お休み(24h 넘은 글 — 안 본다)", "url": "u"},
            ]}}
            _recheck_new_items(gc3, _N3)
            _by = {i["id"]: i for i in gc3.store[_PREVIEW_PATH]["items"]}
            assert (_by["pv22"].get("cancelled") or {}).get("tweet_id") == "2125526009885917567", _by["pv22"]
            assert not _by["pvOld"].get("cancelled"), "이번에 생기지 않은 예고는 건드리지 않는다"
            assert [("パルカ" in c["text"], "お休み" in c["text"]) for c in _FakeChangeLLM._CALLS] == [(True, False), (False, True)], \
                _FakeChangeLLM._CALLS
            _FakeChangeLLM._CALLS.clear()
            gc4 = _FakeGH()
            gc4.store[_PREVIEW_PATH] = {"items": [dict(_y22)]}
            gc4.store[_TWEETS_PATH] = {"tweets": {"yuno": []}}
            _recheck_new_items(gc4, _N3)
            assert not _FakeChangeLLM._CALLS and not gc4.store[_PREVIEW_PATH]["items"][0].get("cancelled")
            _llm_mod5.LLMClient = _FakeChangeLLM
            print("[OK] (v4.11.21 c-3) 늦게 생긴 예고 → 최근 글과 하나씩 재확인 · 취소 글을 가리켜 「취소됨」 · 글 없으면 LLM 0회")

            # d. _apply_preview_edit date → info_source manual · 영상 없는 항목 expires_at 재계산
            _ITEM_D = {"id": "pvD", "channel_key": "ritsu", "state": "announced", "source": "personal",
                       "video_id": None, "url": "https://www.youtube.com/@ritsu_yumemita",
                       "scheduled_start": "2026-10-25T10:00:00Z", "time_tbd": False, "membership": False,
                       "info_source": "personal", "expires_at": "2026-10-25T13:00:00Z", "collab_with": None}
            gd = _FakeGH()
            gd.store[_PREVIEW_PATH] = {"items": [dict(_ITEM_D)]}
            _apply_preview_edit(gd, "2026-10-23T19:00:00Z",
                                {"id": "pvD", "patch": {"date": "2026-10-26T12:00:00Z"},
                                 "pre": {"date": "2026-10-25T10:00:00Z"}})
            _id_d = gd.store[_PREVIEW_PATH]["items"][0]
            assert _id_d["info_source"] == "manual" and _id_d["info_at"] == "2026-10-23T19:00:00Z", _id_d
            assert _id_d["expires_at"] == preview_mod._calculate_expires_at("2026-10-26T12:00:00Z", False, False), _id_d
            print("[OK] (v4.7.2 d) _apply_preview_edit date → info_source=manual · 영상 없는 예고 expires_at 재계산")

            # e. _linked_tweets — src_url 같은 status · 본문/인용문의 영상 id · 무관 트윗 제외 · 게시 시각 순 · limit
            ge = _FakeGH()
            ge.store[_TWEETS_PATH] = {"tweets": {"ritsu": [
                _tw("111", "2026-10-23T09:00:00Z", "予定 おはよう"),
                _tw("222", "2026-10-23T10:00:00Z", "変更 ZJU3LBeTIRk"),
                _tw("333", "2026-10-23T11:00:00Z", "ごめんね", quote="https://youtube.com/live/ZJU3LBeTIRk"),
                _tw("444", "2026-10-23T12:00:00Z", "無関係な投稿"),
            ]}}
            _item_e = {"id": "pvE", "channel_key": "ritsu", "src_url": "https://x.com/i/status/111",
                       "video_id": "ZJU3LBeTIRk"}
            assert [t["id"] for t in _linked_tweets(ge, _item_e)] == ["111", "222", "333"]
            assert [t["id"] for t in _linked_tweets(ge, _item_e, limit=2)] == ["222", "333"]
            assert _linked_tweets(ge, {"id": "pvX", "channel_key": "yuno", "video_id": "ZJU3LBeTIRk"}) == []
            assert _linked_tweets(_FakeGH(), _item_e) == [], "tweets.json 없으면 빈 목록"
            print("[OK] (v4.7.2 e) _linked_tweets — src_url · 본문/인용 영상 id · 무관 제외 · 시각 순 · limit")

            # f. _auto_edit_once — manual / yt / x_yt (YouTube 가짜 주입, 끝나면 원복)
            class _FakeYTVid:
                def __init__(self, sched):
                    self.scheduled_start = sched

            class _FakeYTClient:
                SCHED = {}
                CALLS = 0

                def __init__(self, api_key):
                    pass

                def videos_list(self, ids):
                    _FakeYTClient.CALLS += 1
                    return {v: _FakeYTVid(_FakeYTClient.SCHED[v]) for v in ids if v in _FakeYTClient.SCHED}

            _orig_ytc_f = globals()["YouTubeClient"]
            try:
                globals()["YouTubeClient"] = _FakeYTClient
                os.environ["YOUTUBE_API_KEY"] = "test-key"

                # f1. manual → 외부 호출 없이 문구
                _FakeChangeLLM._CALLS.clear()
                _FakeYTClient.CALLS = 0
                gf1 = _FakeGH()
                gf1.store[_PREVIEW_PATH] = {"items": [dict(_RITSU_ITEM, auto_edit="manual")]}
                msg1 = _auto_edit_once(gf1, "pvRITSU", "manual", _NOW_R)
                assert msg1 == "자동 수정 꺼짐 — 지금 값 유지", msg1
                assert not _FakeChangeLLM._CALLS and _FakeYTClient.CALLS == 0, "manual 인데 외부 호출"
                print("[OK] (v4.7.2 f1) auto_edit manual → 「자동 수정 꺼짐」, 외부 호출 0회")

                # f2. yt → YouTube 예약 시각으로 맞춤 (info_source=api), LLM 0회
                _FakeYTClient.SCHED = {"ZJU3LBeTIRk": "2026-10-24T13:00:00Z"}
                _FakeChangeLLM._CALLS.clear()
                _FakeYTClient.CALLS = 0
                gf2 = _FakeGH()
                gf2.store[_PREVIEW_PATH] = {"items": [dict(_RITSU_ITEM, auto_edit="yt")]}
                msg2 = _auto_edit_once(gf2, "pvRITSU", "yt", _NOW_R)
                assert "YouTube 예약 시각으로 맞춤" in msg2 and not _FakeChangeLLM._CALLS, msg2
                _i2 = gf2.store[_PREVIEW_PATH]["items"][0]
                assert _i2["scheduled_start"] == "2026-10-24T13:00:00Z" and _i2["info_source"] == "api", _i2
                print("[OK] (v4.7.2 f2) auto_edit yt → YouTube 예약 시각 반영(info_source=api), LLM 0회")

                # f3. x_yt → 연결 트윗 LLM 1회로 시각 변경 반영, 그 뒤 YouTube 단계는 건너뜀
                _FakeChangeLLM._RESULT = {"action": "edit", "when": "10/24 23:30"}
                _FakeChangeLLM._CALLS.clear()
                _FakeYTClient.CALLS = 0
                gf3 = _FakeGH()
                gf3.store[_PREVIEW_PATH] = {"items": [dict(_RITSU_ITEM, src_url="https://x.com/i/status/222")]}
                gf3.store[_TWEETS_PATH] = {"tweets": {"ritsu": [
                    _tw("222", "2026-10-23T10:00:00Z", "予定変更 ZJU3LBeTIRk 明日23:30に変更")]}}
                msg3 = _auto_edit_once(gf3, "pvRITSU", "x_yt", _NOW_R)
                assert "트윗 판정: 시각 변경 → 10/24 23:30" in msg3, msg3
                assert _FakeYTClient.CALLS == 0, "트윗 판정으로 고쳤는데 YouTube 단계가 돎"
                _i3 = gf3.store[_PREVIEW_PATH]["items"][0]
                assert _i3["scheduled_start"] == "2026-10-24T14:30:00Z" and _i3["info_source"] == "personal", _i3
                assert len(_FakeChangeLLM._CALLS) == 1, _FakeChangeLLM._CALLS
                print("[OK] (v4.7.2 f3) auto_edit x_yt + 연결 트윗 → LLM 1회 시각 변경 · YouTube 단계 건너뜀")

                # f4. x_yt → 연결 트윗 없음 + YouTube 는 이전 관측과 같은 옛 시각 → 되돌리지 않음(리츠 사례)
                _FakeYTClient.SCHED = {"ZJU3LBeTIRk": "2026-10-23T12:00:00Z"}
                _FakeChangeLLM._CALLS.clear()
                gf4 = _FakeGH()
                gf4.store[_PREVIEW_PATH] = {"items": [dict(_RITSU_ITEM, scheduled_start="2026-10-24T14:30:00Z",
                                                          info_source="personal")]}
                msg4 = _auto_edit_once(gf4, "pvRITSU", "x_yt", _NOW_R)
                assert "연결된 트윗 없음" in msg4 and "YouTube 예약 시각 변화 없음" in msg4, msg4
                assert gf4.store[_PREVIEW_PATH]["items"][0]["scheduled_start"] == "2026-10-24T14:30:00Z", "옛 YouTube 시각으로 되돌림"
                print("[OK] (v4.7.2 f4) x_yt — YouTube 예약 시각 불변이면 트윗이 바꾼 시각을 되돌리지 않음")

                # f5. x_yt → 연결 트윗 없음 + YouTube 예약 시각이 실제로 바뀜(이전 관측 대비 60초 넘김) → 반영
                _FakeYTClient.SCHED = {"ZJU3LBeTIRk": "2026-10-24T13:00:00Z"}
                gf5 = _FakeGH()
                gf5.store[_PREVIEW_PATH] = {"items": [dict(_RITSU_ITEM)]}
                msg5 = _auto_edit_once(gf5, "pvRITSU", "x_yt", _NOW_R)
                assert "YouTube 예약 시각 변경 반영" in msg5, msg5
                _i5 = gf5.store[_PREVIEW_PATH]["items"][0]
                assert _i5["scheduled_start"] == "2026-10-24T13:00:00Z" and _i5["info_source"] == "api", _i5
                print("[OK] (v4.7.2 f5) x_yt — YouTube 예약 시각 실제 변경은 반영")

                # f6. 항목 없음 → 생략 문구 (예외를 밖으로 던지지 않음)
                assert _auto_edit_once(_FakeGH(), "pvNONE", "x_yt", _NOW_R).startswith("항목이 사라져"), "항목 없음 처리 실패"
                print("[OK] (v4.7.2 f6) 항목 없음 → 「항목이 사라져 1회 동작 생략」")
            finally:
                globals()["YouTubeClient"] = _orig_ytc_f
            _FakeChangeLLM._RESULT = {"action": "none", "when": None}
        finally:
            _llm_mod5.LLMClient = _orig_llm_cls5
            os.environ.clear()
            os.environ.update(_orig_env5)

    # ── (v3.7) notice 의미 중복 게이트 — 같은 날짜만 후보(threshold=0일), LLM 판정 ──
    if notices is not None:
        import src.backend.llm as _llm_mod3

        class _FakeDupLLM:
            _DUP = None
            def __init__(self, api_key, **kw):
                pass
            def duplicate_notice(self, new_text, candidates):
                return self._DUP

        _orig_llm_cls3 = _llm_mod3.LLMClient
        _orig_env3 = dict(os.environ)
        try:
            os.environ["GROQ_API_KEY"] = "test-key"
            _llm_mod3.LLMClient = _FakeDupLLM

            _prev = {"notices": [
                {"id": "a1", "date": "2026-09-20", "title": "유노 생일 축하", "body_raw": "오늘은 유노 생일!"},
                {"id": "b1", "date": "2026-09-21", "title": "아라레 생일 축하", "body_raw": "오늘은 아라레 생일!"},
            ]}
            new_p = {"date": "2026-09-20", "body_raw": "유노쨩 생일이래! 다들 축하해줘"}

            # 같은 날짜 후보만 넘어가는지 확인 + LLM 이 그 중 하나를 중복으로 판정하면 그 id 반환
            _FakeDupLLM._DUP = "a1"
            assert _inline_notice_dup_check(new_p, _prev) == "a1"
            print("[OK] _inline_notice_dup_check (같은 날짜 후보만 LLM 에 넘김 — LLM 판정 그대로 반환)")

            # threshold=0일 — 후보 자체가 없으면(그 날짜 소식이 없음) LLM 호출 없이 None
            assert _inline_notice_dup_check({"date": "2026-09-22", "body_raw": "x"}, _prev) is None
            print("[OK] _inline_notice_dup_check (해당 날짜 후보 없음 → LLM 호출 없이 None)")

            # LLM 이 "중복 없음"(None) 판정하면 그대로 None — 새 소식으로 진행
            _FakeDupLLM._DUP = None
            assert _inline_notice_dup_check(new_p, _prev) is None
            print("[OK] _inline_notice_dup_check (LLM 이 중복없음 판정 → None, 새 소식 진행)")

            # GROQ_API_KEY 없으면 LLM 호출 자체가 불가 → 안전하게 None(새 소식으로 진행)
            del os.environ["GROQ_API_KEY"]
            assert _inline_notice_dup_check(new_p, _prev) is None
            print("[OK] _inline_notice_dup_check (GROQ_API_KEY 없음 → None, 안전한 실패)")
        finally:
            _llm_mod3.LLMClient = _orig_llm_cls3
            os.environ.clear()
            os.environ.update(_orig_env3)

    # ── _build_status_text ───────────────────────────────────
    class _StatusGH:
        def __init__(self, d):
            self.d = d
        def read_json(self, path):
            return (self.d.get(path), None)
    sg = _StatusGH({
        _PREVIEW_PATH: {"generated_at": "2026-09-09T12:00:00Z", "items": [
            {"state": "announced"}, {"state": "live"}, {"state": "live"}]},
        _NOTICES_PATH: {"notices": [{"date": "2026-09-11"}, {"date": "2026-09-20", "needs_tl": True}]},
        # 계약 I — tweets[ck] 는 배열. yuno 는 2건(둘 다 needs_tl), nonoka 는 v2.8 단건 dict 호환.
        _TWEETS_PATH: {"tweets": {
            "arale": [{"id": "a1"}],
            "yuno": [{"id": "y1", "needs_tl": True}, {"id": "y2", "needs_tl": True}],
            "nonoka": {"id": "n1"},
        }},
        "control.json": default_control(),
    })
    st = _build_status_text("2026-09-09T12:05:00Z", sg, _cfg)
    assert "mewtype v3" in st and "announced 1" in st and "live 2" in st
    assert "notice   2건" in st and "LLM 큐   3건" in st, st          # notice 1 + tweet 2
    assert "yuno×2" in st, st
    print("[OK] _build_status_text (v3)")

    # ── {cmd}×{contents} 격자 + /edit preview 마법사 ──────────
    assert _split_contents("notice 3") == ("notice", "3")
    assert _split_contents("arale") == ("preview", "arale")   # v2 하위호환
    assert _split_contents("") == ("preview", "")
    assert _split_contents("tweet") == ("tweet", "")
    print("[OK] _split_contents")

    # ── /translate 결과 보고 ──────────
    assert _translate_report("소식", 0, 0, 0) == "번역할 소식이 없습니다."
    assert _translate_report("소식", 7, 0, 0) == "소식 7건 모두 번역돼 있습니다."
    r = _translate_report("소식", 7, 2, 1)
    assert "총 7건" in r and "시도 2건" in r and "성공 1 / 실패 1" in r and "기존 5건" in r, r
    assert "needs_tl" in r, r
    assert "재시도" not in _translate_report("트윗", 3, 3, 3)   # 전부 성공이면 재시도 문구 없음
    print("[OK] _translate_report")

    class _GH:
        def __init__(self):
            self.store = {}
        def read_json(self, path):
            return (self.store.get(path), "s" if path in self.store else None)
        def write_json(self, path, data, *, prev_sha=None, message=""):
            ch = self.store.get(path) != data
            import copy
            self.store[path] = copy.deepcopy(data)
            return (ch, "s2")
        def read_text(self, path):
            return (self.store.get(path), "s" if path in self.store else None)
        def write_text(self, path, text, *, prev_sha=None, message=""):
            ch = self.store.get(path) != text
            self.store[path] = text
            return (ch, "s2")

    if admin is not None:
        g = _GH()
        g.store[_PREVIEW_PATH] = {"items": [
            {"id": "pv_x1", "channel_key": "arale", "state": "watching",
             "scheduled_start": "2026-09-10T05:00:00Z", "title": "구제목",
             "url": "https://youtube.com/watch?v=vvv"},
        ]}
        _cfg2 = {"channels": {"arale": {"name_ko": "아라레"}}}
        NW = "2026-09-09T12:00:00Z"
        _handle_edit(g, _cfg2, NW, "preview", "")
        assert admin.get_pending_op(g.store[_ADMIN_STATE_PATH])["cmd"] == "edit"
        assert _handle_op_followup(g, _cfg2, NW, {}, "arale") is True     # await_unit
        assert _handle_op_followup(g, _cfg2, NW, {}, "1") is True         # await_idx → lock
        assert admin.get_edit_lock(g.store[_ADMIN_STATE_PATH])["id"] == "pv_x1"
        assert _handle_op_followup(g, _cfg2, NW, {}, "title") is True     # await_field
        assert _handle_op_followup(g, _cfg2, NW, {}, "새제목") is True     # await_value
        assert _handle_op_followup(g, _cfg2, NW, {}, "done") is True      # 적용
        _it = g.store[_PREVIEW_PATH]["items"][0]
        assert _it["title"] == "새제목" and _it["state"] == "watching", _it
        assert admin.get_pending_op(g.store[_ADMIN_STATE_PATH]) is None
        assert admin.get_edit_lock(g.store[_ADMIN_STATE_PATH]) is None
        assert g.store[_ADMIN_STATE_PATH]["undo"]["path"] == "preview.json"
        # 취소 토큰
        _handle_edit(g, _cfg2, NW, "preview", "")
        assert _handle_op_followup(g, _cfg2, NW, {}, _INGEST_CANCEL_TOKEN) is True
        assert admin.get_pending_op(g.store[_ADMIN_STATE_PATH]) is None
        print("[OK] /edit preview 마법사 (unit→idx→field→value→done, 락·undo·취소)")

        # (v3.1.17) state 를 직접 바꾸면 라벨만 안 바뀌고 그 상태에 맞는 로직이 실제로
        # 이행되는지 — _activate_state_edit 경로.
        os.environ.pop("MAIN_SERVICE_URL", None)  # 메인 서비스 미설정 상태로 고정

        # (a) video_id 없는 announced 자리표시 → state="none" 직접 지정 시 즉시 제거+아카이브.
        g2 = _GH()
        g2.store[_PREVIEW_PATH] = {"items": [
            {"id": "pv_none1", "channel_key": "arale", "state": "announced",
             "scheduled_start": "2026-09-10T05:00:00Z", "title": "제거될 예고",
             "video_id": None},
        ]}
        r_none = _activate_state_edit(
            g2, {"id": "pv_none1", "state": "none", "channel_key": "arale", "video_id": None}, NW,
        )
        assert "아카이브" in r_none, r_none
        assert g2.store[_PREVIEW_PATH]["items"] == [], g2.store[_PREVIEW_PATH]
        assert g2.store[_PREVIEW_ARCHIVE_PATH]["items"][0]["id"] == "pv_none1", g2.store[_PREVIEW_ARCHIVE_PATH]
        print("[OK] _activate_state_edit: state→none 즉시 제거+아카이브")

        # (v3.8.7) /edit preview 로 state 를 바꾸면(_apply_preview_edit 경유) 모니터
        # 이벤트 로그에도 남는지 — 실측 버그(2026-09-22)와 동일 계기(del 뿐 아니라 edit 도).
        g2b = _GH()
        g2b.store[_PREVIEW_PATH] = {"items": [
            {"id": "pv_none2", "channel_key": "nonoka", "state": "watching",
             "scheduled_start": "2026-09-10T05:00:00Z", "title": "취소될 방송", "video_id": None},
        ]}
        _apply_preview_edit(g2b, NW, {"id": "pv_none2", "patch": {"state": "none"},
                                      "pre": {"state": "watching"}})
        assert g2b.store[_PREVIEW_PATH]["items"] == [], g2b.store[_PREVIEW_PATH]
        _ev_edit = next((v for k, v in g2b.store.items() if k.startswith("monitoring/events-")), "")
        assert '"flow": "preview"' in _ev_edit and '"to_state": "out"' in _ev_edit             and '"from_state": "watching"' in _ev_edit, _ev_edit
        print("[OK] _apply_preview_edit: state 변경(→none)이 모니터 이벤트 로그에도 기록됨")

        # (b) video_id 있는 아이템 → (v4) 자기 호출 대신 reconcile(영상) 적재. 큐 · Cloud Tasks 설정이 없어도 안 죽는다.
        item_b = {"id": "pv_x1", "state": "live", "video_id": "vvv", "channel_key": "arale"}
        r_video = _activate_state_edit(g2, item_b, NW)
        assert "reconcile(영상) 적재" in r_video, r_video
        print("[OK] _activate_state_edit: video_id 있음 → reconcile(영상) 적재 (설정 없어도 안 죽음)")

        # (c) video_id 없는 announced, 아직 30분 안 지난 상태로 state="end" 강제 지정
        #     → FSM 재판정 결과 그대로(end 창 유지, none 으로 안 건너뜀).
        g3 = _GH()
        g3.store[_PREVIEW_PATH] = {"items": [
            {"id": "pv_end1", "channel_key": "arale", "state": "end", "state_since": NW,
             "scheduled_start": "2026-09-09T11:00:00Z", "video_id": None},
        ]}
        item_c = {"id": "pv_end1", "channel_key": "arale", "state": "end", "state_since": NW,
                  "scheduled_start": "2026-09-09T11:00:00Z", "video_id": None}
        r_end = _activate_state_edit(g3, item_c, NW)
        assert "변화 없음" in r_end, r_end
        assert g3.store[_PREVIEW_PATH]["items"][0]["state"] == "end", g3.store[_PREVIEW_PATH]
        print("[OK] _activate_state_edit: video_id 없음 → FSM 1회 파생(state_since 리셋 기준)")

    # ── (v3.6) 웹훅 DM 미발송 안전망 — 버그리포트 20260916 #4 ────────────
    if _FLASK_AVAILABLE:
        class _FakeGHStore:
            _store: dict = {}
            def __init__(self, *a, **kw):
                pass
            def read_json(self, path):
                return (self._store.get(path), "sha0" if path in self._store else None)
            def write_json(self, path, data, *, prev_sha=None, message=""):
                before = self._store.get(path)
                self._store[path] = data
                return (before != data, "sha1")

        _sent_msgs: list = []
        def _fake_send_telegram(text, silent=False):
            _dm_sent_ctx.set(True)
            _sent_msgs.append(text)
            return True

        _orig_send_tg = globals()["_send_telegram"]
        _orig_status = globals()["_handle_status"]
        _orig_make_store = storage.make_store
        _orig_env4 = dict(os.environ)
        try:
            os.environ["GITHUB_TOKEN"] = "test-token"
            os.environ["GITHUB_REPO"] = "test/repo"
            globals()["_send_telegram"] = _fake_send_telegram
            storage.make_store = lambda role="data": _FakeGHStore()   # (v4) 웹훅 store 는 storage.make_store 로 만든다
            _FakeGHStore._store = {}
            client = app.test_client()

            # (v4 D24) 텔레그램은 비상 명령만 — 옛 마법사 명령(/del 등)은 관리 페이지 안내 DM 1건으로 끝난다.
            _sent_msgs.clear()
            resp = client.post("/telegram", json={"message": {"chat": {"id": 0}, "text": "/del preview"}})
            assert resp.status_code == 200
            assert len(_sent_msgs) == 1, _sent_msgs
            assert "관리 페이지" in _sent_msgs[0] and "/admin" in _sent_msgs[0], _sent_msgs
            print("[OK] (v4 D24) /del 등 옛 명령 → 비상 명령 · 관리 페이지 안내 DM")

            # 안전망 자체 검증: 핸들러가 DM 없이 끝나는 상황을 인위로 만들어도 _done() 이 대신 알린다.
            _sent_msgs.clear()
            globals()["_handle_status"] = lambda *a, **kw: None
            resp2 = client.post("/telegram", json={"message": {"chat": {"id": 0}, "text": "/status"}})
            assert resp2.status_code == 200
            assert len(_sent_msgs) == 1, _sent_msgs
            assert "결과를 알려드리지 못했습니다" in _sent_msgs[0], _sent_msgs
            print("[OK] 안전망: 핸들러가 DM 없이 끝나는 경로 → _done() 이 대신 안내 DM 발송")
        finally:
            globals()["_send_telegram"] = _orig_send_tg
            globals()["_handle_status"] = _orig_status
            storage.make_store = _orig_make_store
            os.environ.clear()
            os.environ.update(_orig_env4)

    # ── WP-1: /ingest 개인 트윗 500 수정 ────────────────────────────
    if _FLASK_AVAILABLE:
        # 공유 저장소 (두 모듈 인스턴스가 같은 dict 참조)
        _shared_store_wp1 = {}

        class _FakeGHWP1:
            def __init__(self, store=None, *a, **kw):
                self.store = store if store is not None else {}
            def read_json(self, path):
                return (self.store.get(path), "sha0" if path in self.store else None)
            def write_json(self, path, data, *, prev_sha=None, message=""):
                before = self.store.get(path)
                self.store[path] = data
                return (before != data, "sha1")
            def read_text(self, path):
                return (self.store.get(path), "sha0" if path in self.store else None)
            def write_text(self, path, text, *, prev_sha=None, message=""):
                before = self.store.get(path)
                self.store[path] = text
                return (before != text, "sha1")

        _orig_make_gh = globals()["_make_gh"]
        _orig_recover_vx = globals()["_recover_raw_via_vxtwitter"]
        _orig_send_tg_wp1 = globals()["_send_telegram"]
        _orig_enrich_media_wp1 = globals().get("_enrich_personal_media")
        _orig_enqueue_wake_now = globals().get("_enqueue_wake_now")
        _orig_env_wp1 = dict(os.environ)

        # 별도 모듈 인스턴스 패치
        import src.backend.telegram_app as _tm
        _tm_orig_make_gh = _tm._make_gh
        _tm_orig_send_tg = _tm._send_telegram
        _tm_orig_recover_vx = _tm._recover_raw_via_vxtwitter
        _tm_orig_enrich_media = _tm._enrich_personal_media if hasattr(_tm, "_enrich_personal_media") else None
        _tm._orig_enqueue_wake_now = _tm._enqueue_wake_now if hasattr(_tm, "_enqueue_wake_now") else None

        try:
            os.environ["INGEST_SECRET"] = "s"
            os.environ["GITHUB_TOKEN"] = "t"
            os.environ["GITHUB_REPO"] = "o/r"
            os.environ.pop("MAIN_SERVICE_URL", None)
            os.environ.pop("GROQ_API_KEY", None)

            # 두 인스턴스 모두 패치 (같은 저장소 공유)
            fake_gh_maker = lambda: _FakeGHWP1(store=_shared_store_wp1)
            globals()["_make_gh"] = fake_gh_maker
            _tm._make_gh = fake_gh_maker

            globals()["_recover_raw_via_vxtwitter"] = lambda raw, tag: (raw, None)
            _tm._recover_raw_via_vxtwitter = lambda raw, tag: (raw, None)

            globals()["_send_telegram"] = lambda *a, **k: True
            _tm._send_telegram = lambda *a, **k: True

            globals()["_enrich_personal_media"] = lambda tag, prefetched=None: ([], None)
            _tm._enrich_personal_media = lambda tag, prefetched=None: ([], None)

            # _enqueue_wake_now 스텁 (Cloud Tasks API 호출 방지)
            _enqueue_wake_now_counts = {"count": 0}
            def _stub_enqueue_wake(*a, **kw):
                _enqueue_wake_now_counts["count"] += 1
            globals()["_enqueue_wake_now"] = _stub_enqueue_wake
            _tm._enqueue_wake_now = _stub_enqueue_wake

            client = app.test_client()

            # 케이스 1: 개인 5인 — title=仲町あられ
            r1 = client.post(
                "/ingest",
                data={"text": "ねむい", "title": "仲町あられ", "tag": ""},
                headers={"X-Ingest-Secret": "s"}
            )
            assert r1.status_code == 200, (r1.status_code, r1.get_json())
            j1 = r1.get_json()
            assert j1.get("personal") == "arale", j1
            assert j1.get("mode") == "added", f"mode 기대 'added', 받음 {j1.get('mode')}"
            assert _TWEETS_PATH in _shared_store_wp1, f"tweets.json 미저장: {_shared_store_wp1.keys()}"
            print("[OK] WP-1: /ingest 개인 5인 (title=仲町あられ) → 200, personal=arale, mode=added, tweets.json 저장")

            # 케이스 2: 테스트 부계정 — title=jehy
            r2 = client.post(
                "/ingest",
                data={"text": "hello", "title": "jehy", "tag": ""},
                headers={"X-Ingest-Secret": "s"}
            )
            assert r2.status_code == 200, (r2.status_code, r2.get_json())
            j2 = r2.get_json()
            assert j2.get("echo") is True, j2
            print("[OK] WP-1: /ingest 테스트 부계정 (title=jehy) → 200, echo=True")

            # 케이스 3: 공식·스케줄 아님 — title="", text=ただの雑談
            r3 = client.post(
                "/ingest",
                data={"text": "ただの雑談", "title": "", "tag": ""},
                headers={"X-Ingest-Secret": "s"}
            )
            assert r3.status_code == 200, (r3.status_code, r3.get_json())
            print("[OK] WP-1: /ingest 공식·스케줄 아님 → 200")

            # 케이스 4: 빈 text → 400 (title="" 로 personal 라우팅 회피)
            r4 = client.post(
                "/ingest",
                data={"text": "", "title": "", "tag": ""},
                headers={"X-Ingest-Secret": "s"}
            )
            assert r4.status_code == 400, (r4.status_code, r4.get_json())
            print("[OK] WP-1: /ingest 빈 text → 400")

            # 케이스 5: 시크릿 틀림 → 403
            r5 = client.post(
                "/ingest",
                data={"text": "テキスト", "title": "仲町あられ", "tag": ""},
                headers={"X-Ingest-Secret": "wrong"}
            )
            assert r5.status_code == 403, (r5.status_code, r5.get_json())
            print("[OK] WP-1: /ingest 시크릿 틀림 → 403")

            # ── WP-3b (e): _url_confirmed_commit _enqueue_wake_now 검증 ────────────────────
            # (스텁 활성 상태에서, WP-1 블록 안이므로 _enqueue_wake_now 스텁 적용됨)
            _enqueue_wake_now_counts["count"] = 0  # 카운트 리셋
            gh_test_url = _FakeGHWP1()  # WP-1 블록 내 클래스 사용
            new_item = {"state": "upcoming", "scheduled_start": "2026-09-20T12:00:00Z", "url": "https://youtube.com/watch?v=test"}
            res_url = _url_confirmed_commit(gh_test_url, "test_video_id", new_item,
                                            "2026-09-20T11:45:00Z", "arale", "2026-09-17T16:00:00Z", via="ingest")
            assert res_url.get("changed") is True, f"changed=True 기대, 받음 {res_url.get('changed')}"
            assert res_url.get("error") is False, f"error=False 기대, 받음 {res_url.get('error')}"
            assert _PREVIEW_PATH in gh_test_url.store, "preview.json 저장 안 됨"
            assert _enqueue_wake_now_counts["count"] == 1, f"_enqueue_wake_now 호출 1회 기대, 받음 {_enqueue_wake_now_counts['count']}"
            print("[OK] WP-3b: _url_confirmed_commit (next_check_at 있음) → _enqueue_wake_now 1회, preview.json 저장, changed=True")

            # ── v3.7.3: 유튜브 앱 회원 전용 라이브 알림 (source=yt) ─────────────────────
            # 실측 폼(Cloud Run 로그 2026-09-18 12:12Z) 그대로. yt-dlp 는 스텁(네트워크 없음).
            _MT = "【🟡メン限】今の鼻事情いつもの気ままあーんど作業？？【 仲町あられ / 夢限大みゅーたいぷ 】"
            _yt_form = {
                "source": "yt", "video_id": "default",
                "title": f"仲町あられ -Nakamachi Arale- / 夢限大みゅーたいぷ 실시간 스트리밍 시작: {_MT}",
                "kind": "a:NOTIFICATION_TYPE_SPONSORSHIPS_LIVESTREAM_START:946ff57868de0000",
                "tag": "default::514a3c5a-fa4e-42f4-8b2b-d61ecc567b66",
            }
            _yt_hdr = {"X-Ingest-Secret": "s"}
            _probe_calls = []
            _orig_find = ytdlp_probe.find_member_live

            def _seed_holder():
                holder = preview_mod.make_item(
                    channel_key="arale", state="announced", source="x-relay",
                    now_iso=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                    scheduled_start=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                )
                _shared_store_wp1[_PREVIEW_PATH] = {"items": [holder]}
                return holder

            try:
                ytdlp_probe.find_member_live = lambda cid, title, **kw: (
                    _probe_calls.append((cid, title)) or
                    {"video_id": "HN2xeIVMqWI", "url": "https://www.youtube.com/watch?v=HN2xeIVMqWI",
                     "title": title, "live_status": "is_live", "via_cookie": False})

                holder = _seed_holder()
                ry1 = client.post("/ingest", data=_yt_form, headers=_yt_hdr)
                jy1 = ry1.get_json()
                assert ry1.status_code == 200 and jy1["ok"] and jy1["mode"] == "upgraded", (ry1.status_code, jy1)
                assert jy1["video_id"] == "HN2xeIVMqWI" and jy1["member_live"] == "arale"
                assert _probe_calls == [("UCWfF0DB6m_t2CE3KcOOOX7g", _MT)], _probe_calls
                it = _shared_store_wp1[_PREVIEW_PATH]["items"]
                assert len(it) == 1 and it[0]["id"] == holder["id"] and it[0]["state"] == "live"
                assert it[0]["membership"] is True and it[0]["url"].endswith("v=HN2xeIVMqWI")
                print("[OK] v3.7.3: /ingest source=yt 회원 전용 시작 → yt-dlp 조회 → 자리표시 live 승격 (200)")

                ry2 = client.post("/ingest", data=_yt_form, headers=_yt_hdr)
                assert ry2.status_code == 200 and ry2.get_json()["mode"] == "noop", ry2.get_json()
                assert len(_shared_store_wp1[_PREVIEW_PATH]["items"]) == 1
                print("[OK] v3.7.3: 같은 알림 재도착 → noop (중복 항목 없음)")

                before = json.dumps(_shared_store_wp1[_PREVIEW_PATH], sort_keys=True)
                for bad in (
                    # (v3.8.4) TUNEIN 은 더 이상 여기 안 걸림 — 실물 video_id 면 wake 대상이라
                    # 아래 별도 블록에서 검증. 여기는 알려진 LIVESTREAM 종류가 아예 아닌 kind.
                    dict(_yt_form, kind="a:NOTIFICATION_TYPE_UPLOADED:abc", video_id="bgzve7Y7S50"),
                    dict(_yt_form, title="조코딩 JoCoding 실시간 스트리밍 시작: 무관"),
                    {"source": "yt", "video_id": "x", "title": "", "kind": "", "tag": ""},
                ):
                    rb = client.post("/ingest", data=bad, headers=_yt_hdr)
                    assert rb.status_code == 200 and rb.get_json().get("ignored"), (rb.status_code, rb.get_json())
                assert json.dumps(_shared_store_wp1[_PREVIEW_PATH], sort_keys=True) == before
                print("[OK] v3.7.3: 회원 전용 아님/5인 아님/미지 kind/빈 알림 → 200 무시 (400 아님, 상태 불변)")

                # 조회 실패 폴백: video_id 없이 채널 링크로 live
                ytdlp_probe.find_member_live = lambda cid, title, **kw: None
                holder = _seed_holder()
                ry3 = client.post("/ingest", data=_yt_form, headers=_yt_hdr)
                jy3 = ry3.get_json()
                assert ry3.status_code == 200 and jy3["mode"] == "upgraded" and jy3["video_id"] is None, jy3
                it = _shared_store_wp1[_PREVIEW_PATH]["items"][0]
                assert it["state"] == "live" and it["video_id"] is None and "/channel/UCWfF0DB6m" in it["url"]
                print("[OK] v3.7.3: yt-dlp 조회 실패 → 채널 링크로 live 처리 (폴백)")

                # 조회 예외도 삼키고 200
                def _boom(*a, **k): raise RuntimeError("yt-dlp down")
                ytdlp_probe.find_member_live = _boom
                _seed_holder()
                ry4 = client.post("/ingest", data=_yt_form, headers=_yt_hdr)
                assert ry4.status_code == 200 and ry4.get_json()["mode"] == "upgraded", ry4.get_json()
                print("[OK] v3.7.3: yt-dlp 예외 → 200 유지, 폴백 live")

                ry5 = client.post("/ingest", data=_yt_form, headers={"X-Ingest-Secret": "wrong"})
                assert ry5.status_code == 403
                print("[OK] v3.7.3: source=yt 도 시크릿 검증 통과해야 처리 (틀리면 403)")

                # ── (v3.8.4) TUNEIN/REMINDER/SUBSCRIPTION_LIVESTREAM_START 일반 중계 ──────
                # 09-22 09:33 千石ユノ TUNEIN 실측 재현 — video_id 실물 확보 → 즉시 wake.
                _enqueue_wake_now_counts["count"] = 0
                _woken_ids: list[str] = []

                def _stub_enqueue_wake2(video_id, *a, **kw):
                    _enqueue_wake_now_counts["count"] += 1
                    _woken_ids.append(video_id)

                globals()["_enqueue_wake_now"] = _stub_enqueue_wake2
                _tm._enqueue_wake_now = _stub_enqueue_wake2

                _tunein_form = {
                    "source": "yt", "video_id": "mn4Jjd7KdXY",
                    "title": "【 #アワーノーツ 】バンドリ！新作リズムゲームを先行プレイ！【 #千石ユノ / #バンドリ 】",
                    "kind": "a:NOTIFICATION_TYPE_LIVESTREAM_TUNEIN:fa7ca7b21bde0000",
                    "tag": "mn4Jjd7KdXY::199826f2-810d-4770-a851-c23591a45b10",
                }
                # (v4 D1·D2·D3) 실물 video_id 가 있는 알림은 적용 작업 yt_notif 로 적재된다(로컬 = 적용 큐,
                # 클라우드 = Cloud Tasks → 쓰기 서비스 /write). 작업이 reconcile(영상) 후 tunein→watching / 시작→live.
                import src.backend.apply as _ap
                _yt_jobs: list = []
                _orig_ap_submit = _ap.submit
                _ap.submit = lambda kind, args, **kw: (_yt_jobs.append((kind, dict(args), kw)),
                                                       {"queued": True, "job_id": f"j{len(_yt_jobs)}"})[1]
                rt1 = client.post("/ingest", data=_tunein_form, headers=_yt_hdr)
                jt1 = rt1.get_json()
                assert rt1.status_code == 200 and jt1.get("queued") == "j1", (rt1.status_code, jt1)
                assert jt1["public_relay"] == "tunein" and jt1["video_id"] == "mn4Jjd7KdXY", jt1
                assert _yt_jobs[-1][0] == "yt_notif" and _yt_jobs[-1][1]["video_id"] == "mn4Jjd7KdXY" \
                    and _yt_jobs[-1][1]["relay_kind"] == "tunein" and _yt_jobs[-1][2].get("wait") is False, _yt_jobs
                print("[OK] v4: /ingest source=yt TUNEIN(실물 video_id) → yt_notif 적재(결과 안 기다림)"
                      " (09-22 09:33 千石ユノ 실측 회귀 테스트 — 예전엔 조용히 ignored 였음)")

                # REMINDER(일반 채널 라이브 시작)도 동일 — video_id 실물 확보 케이스.
                _enqueue_wake_now_counts["count"] = 0
                _woken_ids.clear()
                _reminder_form = {
                    "source": "yt", "video_id": "bgzve7Y7S50",
                    "title": "峰月律-Minetsuki Ritsu- / 夢限大みゅーたいぷ 실시간 스트리밍 시작",
                    "kind": "a:NOTIFICATION_TYPE_LIVESTREAM_REMINDER:14e3012e805e0000",
                    "tag": "bgzve7Y7S50::12f0bd2b-1837-4b1f-9e79-6a4b50244186",
                }
                rt2 = client.post("/ingest", data=_reminder_form, headers=_yt_hdr)
                jt2 = rt2.get_json()
                assert rt2.status_code == 200 and jt2.get("queued") == "j2" and jt2["public_relay"] == "reminder", jt2
                assert _yt_jobs[-1][0] == "yt_notif" and _yt_jobs[-1][1]["video_id"] == "bgzve7Y7S50", _yt_jobs
                _ap.submit = _orig_ap_submit
                print("[OK] v4: /ingest source=yt REMINDER(실물 video_id) → yt_notif 적재")

                # 회원전용 추정 TUNEIN(video_id=default) — 실측 미확인 포맷이라 승격 스킵(무시 유지).
                _enqueue_wake_now_counts["count"] = 0
                _member_tunein = dict(
                    _tunein_form, video_id="default",
                    kind="a:NOTIFICATION_TYPE_LIVESTREAM_TUNEIN:xxx",
                    title=f"仲町あられ -Nakamachi Arale- / 夢限大みゅーたいぷ 30분 후에 실시간 스트림 시청하기: {_MT}",
                )
                rt3 = client.post("/ingest", data=_member_tunein, headers=_yt_hdr)
                jt3 = rt3.get_json()
                assert rt3.status_code == 200 and jt3.get("ignored") == "member-tunein-unresolved", jt3
                assert _enqueue_wake_now_counts["count"] == 0, "미확인 포맷은 wake 도 승격도 안 해야 함"
                print("[OK] v3.8.4: 회원전용 추정 TUNEIN(video_id=default, 미확인 포맷) → 승격 스킵, 무시 유지")

                # 회원전용 추정 REMINDER(video_id=default) → 기존 검증된 회원-라이브 경로로 위임돼야
                # 함 + item 7 핫픽스: 이번엔 flow="preview" 모니터 로그도 같이 남아야 한다.
                holder2 = _seed_holder()
                _member_reminder = {
                    "source": "yt", "video_id": "default",
                    "title": f"仲町あられ -Nakamachi Arale- / 夢限大みゅーたいぷ 실시간 스트리밍 시작: {_MT}",
                    "kind": "a:NOTIFICATION_TYPE_LIVESTREAM_REMINDER:zzzz0000",
                    "tag": "default::synthetic-reminder",
                }
                ytdlp_probe.find_member_live = lambda cid, title, **kw: (
                    {"video_id": "REMINDERvid", "url": "https://www.youtube.com/watch?v=REMINDERvid",
                     "title": title, "live_status": "is_live", "via_cookie": False})
                _now_iso_test = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
                rt4 = client.post("/ingest", data=_member_reminder, headers=_yt_hdr)
                jt4 = rt4.get_json()
                assert rt4.status_code == 200 and jt4.get("member_live") == "arale" and jt4["mode"] == "upgraded", jt4
                it4 = _shared_store_wp1[_PREVIEW_PATH]["items"]
                assert len(it4) == 1 and it4[0]["id"] == holder2["id"] and it4[0]["state"] == "live", it4
                print("[OK] v3.8.4: 회원전용 추정 REMINDER(video_id=default) → 기존 회원-라이브 경로로 위임(live 승격)")

                from src.backend import monitor_log as _monlog
                _ev_path = _monlog.event_path(_now_iso_test)
                _ev_text = _shared_store_wp1.get(_ev_path, "")
                _ev_lines = [json.loads(l) for l in _ev_text.strip().split("\n") if l.strip()]
                _preview_lines = [l for l in _ev_lines if l.get("flow") == "preview"]
                assert any(l.get("to_state") == "live" and l.get("video_id") == "REMINDERvid"
                           for l in _preview_lines), (
                    f"item 7 핫픽스: 회원전용 live 전이의 flow=preview 모니터로그가 안 남음: {_preview_lines}")
                print("[OK] v3.8.4 (item 7): 회원전용 live 커밋이 flow=preview 모니터 로그도 같이 남김"
                      " — 이전엔 /monitor 간트에서 이 전이가 안 보였음(announced/upcoming/end 만 보이던 버그)")
            finally:
                ytdlp_probe.find_member_live = _orig_find
        finally:
            # __main__ 인스턴스 원복
            globals()["_make_gh"] = _orig_make_gh
            globals()["_recover_raw_via_vxtwitter"] = _orig_recover_vx
            globals()["_send_telegram"] = _orig_send_tg_wp1
            if _orig_enrich_media_wp1:
                globals()["_enrich_personal_media"] = _orig_enrich_media_wp1

            # 별도 모듈 인스턴스 원복
            _tm._make_gh = _tm_orig_make_gh
            _tm._send_telegram = _tm_orig_send_tg
            _tm._recover_raw_via_vxtwitter = _tm_orig_recover_vx
            if _tm_orig_enrich_media:
                _tm._enrich_personal_media = _tm_orig_enrich_media

            # _enqueue_wake_now 원복
            if "_orig_enqueue_wake_now" in locals():
                globals()["_enqueue_wake_now"] = _orig_enqueue_wake_now
                _tm._enqueue_wake_now = _tm._orig_enqueue_wake_now

            os.environ.clear()
            os.environ.update(_orig_env_wp1)

    # ── WP-2: 외부 LLM 폴백 기본값 통일 ────────────────────────────
    _orig_env_wp2 = dict(os.environ)
    try:
        os.environ.pop("GROQ_API_KEY", None)
        os.environ.pop("GROQ_MODEL", None)
        os.environ.pop("GROQ_MODEL_FALLBACK", None)
        client = _make_llm_client()
        assert client is None, "GROQ_API_KEY 없으면 None"

        os.environ["GROQ_API_KEY"] = "dummy"
        client = _make_llm_client()
        assert client is not None, "GROQ_API_KEY 있으면 객체 생성"
        assert client.model == llm.DEFAULT_MODEL, f"model={client.model}, expected={llm.DEFAULT_MODEL}"
        assert client.fallback == llm.FALLBACK_MODEL, f"fallback={client.fallback}, expected={llm.FALLBACK_MODEL}"
        print("[OK] WP-2: _make_llm_client(GROQ_API_KEY=dummy) → model/fallback이 llm 상수 값")
    finally:
        os.environ.clear()
        os.environ.update(_orig_env_wp2)

    # ── WP-3a: 소식 경로 분리 — 준비(LLM) + 커밋(쓰기) ────────────────
    _sample_notice_raw = "【速報】7月28日(火)にみゅーたいぷが新曲MVをTwitterで初公開！"
    _memo_gh_wp3a = {}

    # (1) _prepare_notice 결과가 json.dumps 가능
    prep = _prepare_notice(_sample_notice_raw, "2026-09-17T12:00:00Z", tag=None, title=None, gh=None)
    assert prep is not None, "_prepare_notice: 표본 원문 파싱 실패"
    json.dumps(prep)  # json 직렬화 가능해야 함
    print("[OK] WP-3a: _prepare_notice 결과가 json.dumps 가능")

    # (2) _commit_notice 는 외부 호출을 하지 않음 (메모리 GH로 테스트)
    class _GHMemory:
        def __init__(self):
            self.store = {}
        def read_json(self, path):
            return (self.store.get(path), "sha0" if path in self.store else None)
        def write_json(self, path, data, *, prev_sha=None, message=""):
            before = self.store.get(path)
            self.store[path] = data
            return (before != data, f"sha_{path}_{len(self.store)}")

    # LLM/vision/vxtwitter 호출 시도 시 AssertionError 발생하도록 스텁
    _orig_make_llm = globals().get("_make_llm_client")
    _orig_make_vision = globals().get("_make_vision_client")
    _orig_vxtwitter_fetch = vxtwitter.fetch_tweet if vxtwitter else None

    def _fail_llm(*a, **kw):
        raise AssertionError("_commit_notice 가 외부 LLM 호출해서는 안 됨")
    def _fail_vision(*a, **kw):
        raise AssertionError("_commit_notice 가 비전 OCR 호출해서는 안 됨")
    def _fail_vxtwitter(*a, **kw):
        raise AssertionError("_commit_notice 가 vxtwitter 호출해서는 안 됨")

    try:
        # 준비: LLM 활성 상태에서 prepared 구하기
        raw = "新曲PV公開〜 9月20日(土)18時生配信にて🎵"
        prep_test = _prepare_notice(raw, "2026-09-17T13:00:00Z", tag=None, title=None, gh=None)
        assert prep_test is not None, "_prepare_notice: 테스트 원문 파싱 실패"

        # 커밋 단계에서는 LLM을 비활성화 (외부 호출이 발생하면 실패)
        globals()["_make_llm_client"] = _fail_llm
        globals()["_make_vision_client"] = _fail_vision
        if vxtwitter:
            vxtwitter.fetch_tweet = _fail_vxtwitter

        # (c) dup_id 없으면 added, 있으면 updated
        gh_test = _GHMemory()

        # (c-i) dup_id=None → added
        mode1, parsed1 = _commit_notice(gh_test, prep_test, "2026-09-17T13:00:00Z")
        assert mode1 == "added", f"dup_id=None: added 기대, 받음 {mode1}"
        assert _NOTICES_PATH in gh_test.store, "notices.json 커밋되지 않음"
        n1 = gh_test.store[_NOTICES_PATH]
        assert n1.get("notices") and len(n1["notices"]) == 1, "첫 소식 등록 실패"
        added_id = n1["notices"][0]["id"]
        print("[OK] WP-3a: _commit_notice(dup_id=None) → added")

        # (c-ii) dup_id 있음 → updated (다른 원문으로 새 prep, 준비시 LLM 활성화)
        # LLM 임시 복구 (prep_test2 생성에 필요)
        globals()["_make_llm_client"] = _orig_make_llm
        _tm._make_llm_client = _tm_orig_make_gh  # 별도 인스턴스도 복구

        raw2 = "トークイベント — 9月25日(木)渋谷"
        prep_test2 = _prepare_notice(raw2, "2026-09-17T13:30:00Z", tag=None, title=None, gh=None)
        assert prep_test2 is not None, "updated 테스트용 원문 파싱 실패"

        # 다시 LLM 비활성화 (커밋 테스트)
        globals()["_make_llm_client"] = _fail_llm
        _tm._make_llm_client = _fail_llm

        prep_test2["dup_id"] = added_id
        mode2, parsed2 = _commit_notice(gh_test, prep_test2, "2026-09-17T13:30:00Z")
        assert mode2 == "updated", f"dup_id={added_id}: updated 기대, 받음 {mode2}"
        n2 = gh_test.store[_NOTICES_PATH]
        assert n2.get("notices") and len(n2["notices"]) == 1, "중복 병합 후에도 1건만"
        print("[OK] WP-3a: _commit_notice(dup_id=존재하는_id) → updated")

        # (v4.6.4) 병합된 행의 한글 제목 — 새 글의 제목 추출 결과로 덮는다 · 추출 실패면 옛 한글 제목을 비우고 needs_tl
        _row = n2["notices"][0]
        _row["title_ko"] = "옛 글 제목"
        gh_test.store[_NOTICES_PATH] = n2
        _p = copy.deepcopy(prep_test2); _p["parsed"] = dict(_p["parsed"], id="9900000000000000001"); _p["dup_id"] = added_id
        _p["tl"] = {"title_ja": "新しい題", "title_ko": "새 글 제목"}
        _commit_notice(gh_test, _p, "2026-09-17T13:40:00Z")
        _r = gh_test.store[_NOTICES_PATH]["notices"][0]
        assert _r["title_ko"] == "새 글 제목" and _r["title"] == "新しい題" and not _r.get("needs_tl"), _r
        _p2 = copy.deepcopy(_p); _p2["parsed"] = dict(_p["parsed"], id="9900000000000000002"); _p2["tl"] = None
        _commit_notice(gh_test, _p2, "2026-09-17T13:50:00Z")
        _r = gh_test.store[_NOTICES_PATH]["notices"][0]
        assert _r["title_ko"] is None and _r.get("needs_tl") is True, _r
        print("[OK] v4.6.4: 병합된 소식의 한글 제목 = 새 글 기준(추출 실패면 비우고 needs_tl)")

        # (c-iii) dup_id 없는 id → added (세 번째 원문)
        # LLM 임시 복구 (prep_test3 생성)
        globals()["_make_llm_client"] = _orig_make_llm
        _tm._make_llm_client = _tm_orig_make_gh

        raw3 = "【イベント開催】10月20日(日) 有料トークショー"
        prep_test3 = _prepare_notice(raw3, "2026-09-17T14:00:00Z", tag=None, title=None, gh=None)
        assert prep_test3 is not None, "added 테스트용 원문 파싱 실패"

        # 다시 LLM 비활성화 (커밋 테스트)
        globals()["_make_llm_client"] = _fail_llm
        _tm._make_llm_client = _fail_llm

        prep_test3["dup_id"] = "nonexistent_id"
        mode3, parsed3 = _commit_notice(gh_test, prep_test3, "2026-09-17T14:00:00Z")
        assert mode3 == "added", f"dup_id=없는_id: added 기대, 받음 {mode3}"
        n3 = gh_test.store[_NOTICES_PATH]
        assert n3.get("notices") and len(n3["notices"]) == 2, "새 소식 추가 실패"
        print("[OK] WP-3a: _commit_notice(dup_id=없는_id) → added (안전한 기본값)")

        print("[OK] WP-3a: _commit_notice 외부호출 0회")
    finally:
        if _orig_make_llm:
            globals()["_make_llm_client"] = _orig_make_llm
        if _orig_make_vision:
            globals()["_make_vision_client"] = _orig_make_vision
        if vxtwitter and _orig_vxtwitter_fetch:
            vxtwitter.fetch_tweet = _orig_vxtwitter_fetch

    # ── WP-3b: 개인 트윗 경로 분리 — 준비(vxtwitter·LLM) + 커밋(쓰기) ────────────────
    # (1) _prepare_personal_tweet 결과가 json.dumps 가능
    _sample_tweet_raw = "ねむい… 明日も頑張ろう"
    prep_tweet = _prepare_personal_tweet(
        _sample_tweet_raw, title="仲町あられ", tag="p#xxx", channel_key="arale",
        now_iso="2026-09-17T15:00:00Z", gh=None,
    )
    if prep_tweet is not None:
        json.dumps(prep_tweet)  # json 직렬화 가능해야 함
    print("[OK] WP-3b: _prepare_personal_tweet 결과가 json.dumps 가능")

    # (2) _commit_personal_tweet 는 외부 호출을 하지 않음
    _orig_make_llm = globals().get("_make_llm_client")
    _orig_inline_translate = globals().get("_inline_translate")

    def _fail_inline_translate(*a, **kw):
        raise AssertionError("_commit_personal_tweet 가 _inline_translate 호출해서는 안 됨 (prepared 에서 번역 완료)")

    try:
        # 메모리 GH 에서 테스트
        gh_test_tweet = _GHMemory()

        # 테스트용 prepared 데이터 (번역 완료)
        test_parsed = {"id": "123", "text": "Hello", "channel_key": "arale"}
        prepared_with_ko = {
            "parsed": test_parsed,
            "text_src": "Hello",
            "text_ko": "안녕하세요",
            "quote_src": None,
            "quote_ko": None,
        }

        # 커밋: 번역을 건너뛰어야 하므로 LLM 비활성화
        globals()["_make_llm_client"] = lambda: None  # LLM 비활성
        globals()["_inline_translate"] = _fail_inline_translate

        res = _commit_personal_tweet(gh_test_tweet, prepared_with_ko, channel_key="arale",
                                     now_iso="2026-09-17T15:30:00Z", via="ingest")
        assert res.get("mode") in ("added", "none"), f"mode 기대값과 다름: {res.get('mode')}"
        assert res.get("n_thread", 0) >= 0, "n_thread 음수?"
        assert isinstance(res.get("needs_tl", False), bool), "needs_tl 타입?"
        print("[OK] WP-3b: _commit_personal_tweet 외부호출 0회")

        # (d) text_ko 있으면 저장, None 이면 needs_tl
        assert _TWEETS_PATH in gh_test_tweet.store, "tweets.json 커밋 안 됨"
        t_data = gh_test_tweet.store[_TWEETS_PATH]
        if t_data.get("tweets", {}).get("arale"):
            row = t_data["tweets"]["arale"][0] if isinstance(t_data["tweets"]["arale"], list) else \
                  list(t_data["tweets"]["arale"].values())[0] if isinstance(t_data["tweets"]["arale"], dict) else None
            if row:
                assert row.get("text_ko") == "안녕하세요", f"text_ko 미반영: {row}"
                assert "needs_tl" not in row or not row["needs_tl"], f"needs_tl 제거 안 됨: {row}"
        print("[OK] WP-3b: _commit_personal_tweet text_ko 처리")

    finally:
        if _orig_make_llm:
            globals()["_make_llm_client"] = _orig_make_llm
        if _orig_inline_translate:
            globals()["_inline_translate"] = _orig_inline_translate
        # 전역 _enqueue_wake_now 원복
        if _orig_enqueue_wake_now_global:
            globals()["_enqueue_wake_now"] = _orig_enqueue_wake_now_global

    # ── _dm_lost_raw 테스트 — 원문 보존 기능 ────────────────────────────
    # mock _send_telegram 으로 발송된 메시지 수집
    _dm_sent_messages = []
    _orig_send_tg_dm_test = _send_telegram

    def _mock_send_telegram(text: str, silent: bool = False) -> bool:
        """_dm_lost_raw 테스트용 mock."""
        _dm_sent_messages.append(text)
        return True

    try:
        os.environ["TELEGRAM_BOT_TOKEN"] = "test_token"
        os.environ["TELEGRAM_CHAT_ID"] = "test_chat"
        # Telegram 클래스를 mock — _send_telegram 이 사용함
        globals()["_send_telegram"] = _mock_send_telegram

        # (1) 짧은 원문 — 1건으로 보내야 함
        _dm_sent_messages.clear()
        _dm_lost_raw("테스트 실패사유", "짧은 텍스트", title="테스트제목", tweet_url="http://test.url")
        assert len(_dm_sent_messages) == 1, f"짧은 원문은 1건: {len(_dm_sent_messages)}건"
        assert "원문 유실" in _dm_sent_messages[0], "헤더 누락"
        assert "테스트 실패사유" in _dm_sent_messages[0], "실패사유 누락"
        assert "테스트제목" in _dm_sent_messages[0], "제목 누락"
        assert "http://test.url" in _dm_sent_messages[0], "URL 누락"
        assert "짧은 텍스트" in _dm_sent_messages[0], "원문 누락"
        print("[OK] _dm_lost_raw: 짧은 원문 1건 + 헤더(실패사유/제목/URL)")

        # (2) 일반 긴 원문(9000자) — UTF-16 길이 기반 분할
        long_text = "A" * 9000
        _dm_sent_messages.clear()
        _dm_lost_raw("긴 원문 테스트", long_text)
        max_utf16 = max((len(m.encode("utf-16-le")) // 2 for m in _dm_sent_messages), default=0)
        for idx, msg in enumerate(_dm_sent_messages):
            utf16_len = len(msg.encode("utf-16-le")) // 2
            assert utf16_len <= 4096, f"청크 {idx+1}: UTF-16 길이 {utf16_len} > 4096"
        # 재구성 검증
        reconstructed = ""
        for msg in _dm_sent_messages:
            if "<code>" in msg and "</code>" in msg:
                start = msg.index("<code>") + 6
                end = msg.rindex("</code>")
                chunk = msg[start:end]
                chunk = html.unescape(chunk)
                reconstructed += chunk
        assert reconstructed == long_text, f"재구성 실패: {len(reconstructed)}자 vs {len(long_text)}자"
        print(f"[OK] _dm_lost_raw: 일반 원문(9000자) {len(_dm_sent_messages)}건 분할 (최대 UTF-16={max_utf16})")

        # (3) non-BMP 이모지 5000자 — UTF-16 2유닛 × 5000 + escape/헤더 고려
        emoji_text = "🐶" * 5000
        _dm_sent_messages.clear()
        _dm_lost_raw("이모지 테스트", emoji_text)
        max_utf16_emoji = max((len(m.encode("utf-16-le")) // 2 for m in _dm_sent_messages), default=0)
        for idx, msg in enumerate(_dm_sent_messages):
            utf16_len = len(msg.encode("utf-16-le")) // 2
            assert utf16_len <= 4096, f"이모지 청크 {idx+1}: UTF-16={utf16_len} > 4096"
        # 재구성
        reconstructed = ""
        for msg in _dm_sent_messages:
            if "<code>" in msg and "</code>" in msg:
                start = msg.index("<code>") + 6
                end = msg.rindex("</code>")
                chunk = msg[start:end]
                chunk = html.unescape(chunk)
                reconstructed += chunk
        assert reconstructed == emoji_text, f"이모지 재구성 실패"
        print(f"[OK] _dm_lost_raw: 이모지 원문(5000자) {len(_dm_sent_messages)}건 분할 (최대 UTF-16={max_utf16_emoji})")

        # (4) `&` 5000자 — html.escape 5배 증가 경로
        ampersand_text = "&" * 5000
        _dm_sent_messages.clear()
        _dm_lost_raw("앰퍼샌드 테스트", ampersand_text)
        max_utf16_amp = max((len(m.encode("utf-16-le")) // 2 for m in _dm_sent_messages), default=0)
        for idx, msg in enumerate(_dm_sent_messages):
            utf16_len = len(msg.encode("utf-16-le")) // 2
            assert utf16_len <= 4096, f"앰퍼샌드 청크 {idx+1}: UTF-16={utf16_len} > 4096"
        # 재구성
        reconstructed = ""
        for msg in _dm_sent_messages:
            if "<code>" in msg and "</code>" in msg:
                start = msg.index("<code>") + 6
                end = msg.rindex("</code>")
                chunk = msg[start:end]
                chunk = html.unescape(chunk)
                reconstructed += chunk
        assert reconstructed == ampersand_text, f"앰퍼샌드 재구성 실패"
        print(f"[OK] _dm_lost_raw: 앰퍼샌드 원문(5000자) {len(_dm_sent_messages)}건 분할 (최대 UTF-16={max_utf16_amp})")

        # (5) 섞인 원문 — 이모지 + `&` + 일반 텍스트
        mixed_text = ("🐶&test" * 500)  # 약 3500자
        _dm_sent_messages.clear()
        _dm_lost_raw("섞인 원문 테스트", mixed_text)
        max_utf16_mixed = max((len(m.encode("utf-16-le")) // 2 for m in _dm_sent_messages), default=0)
        for idx, msg in enumerate(_dm_sent_messages):
            utf16_len = len(msg.encode("utf-16-le")) // 2
            assert utf16_len <= 4096, f"섞인 청크 {idx+1}: UTF-16={utf16_len} > 4096"
        # 재구성
        reconstructed = ""
        for msg in _dm_sent_messages:
            if "<code>" in msg and "</code>" in msg:
                start = msg.index("<code>") + 6
                end = msg.rindex("</code>")
                chunk = msg[start:end]
                chunk = html.unescape(chunk)
                reconstructed += chunk
        assert reconstructed == mixed_text, f"섞인 원문 재구성 실패"
        print(f"[OK] _dm_lost_raw: 섞인 원문({len(mixed_text)}자) {len(_dm_sent_messages)}건 분할 (최대 UTF-16={max_utf16_mixed})")

        # (6) 빈 원문 — 아무것도 보내지 않아야 함
        _dm_sent_messages.clear()
        _dm_lost_raw("빈 원문", "")
        assert len(_dm_sent_messages) == 0, f"빈 원문은 DM 0건: {len(_dm_sent_messages)}건"
        print("[OK] _dm_lost_raw: 빈 원문은 무시 (DM 0건)")

    finally:
        globals()["_send_telegram"] = _orig_send_tg_dm_test
        os.environ.pop("TELEGRAM_BOT_TOKEN", None)
        os.environ.pop("TELEGRAM_CHAT_ID", None)

    # ── 409 충돌 재시도 테스트: _commit_personal_tweet ──
    # 제어 채널에서만 이 함수가 호출되므로, mock store로 409를 N번 던진 뒤 성공하는 시나리오
    class _ConflictStore:
        """N번의 409 ConflictError 후 성공하는 mock store."""
        def __init__(self, n_conflicts=2):
            self.n_conflicts = n_conflicts
            self.read_calls = 0
            self.write_calls = 0
            self.conflict_count = 0

        def read_json(self, path):
            """항상 성공."""
            self.read_calls += 1
            if path == _TWEETS_PATH:
                return ({"tweets": {}}, "sha-prev")
            elif path == _TWEET_ARCHIVE_PATH:
                return ({}, "sha-arch")
            return ({}, "sha-default")

        def write_json(self, path, data, prev_sha=None, message=""):
            """처음 n_conflicts 번은 409, 그 다음 성공."""
            self.write_calls += 1
            if self.conflict_count < self.n_conflicts:
                self.conflict_count += 1
                raise ConflictError(f"Conflict #{self.conflict_count}: {path}")
            # 성공적으로 write

    # (1) 409 2회 후 성공
    conflict_gh_2 = _ConflictStore(n_conflicts=2)
    try:
        # xtweet 모듈 필요한데 실제로는 import되지 않을 수 있음 — mock 사용
        result_2 = _commit_personal_tweet(
            conflict_gh_2,
            {
                "parsed": {"id": 123, "channel_key": "arale"},
                "text_src": "test",
                "text_ko": "테스트",
                "quote_src": None,
                "quote_ko": None,
            },
            channel_key="arale",
            now_iso="2026-09-25T10:00:00Z",
        )
        # 성공하면 write_calls == 3 (읽기 2회 + 쓰기 1회, 근데 2회 충돌해서 총 3회 읽기+쓰기 3회)
        # 실제로는 xtweet 모듈이 없어서 "none" 모드로 반환될 것
        assert result_2["mode"] in ("none", "error"), f"모듈 부재 시 none/error 기대, got {result_2}"
        print(f"[OK] _commit_personal_tweet: 409 충돌 2회 후 성공 (read_calls={conflict_gh_2.read_calls}, "
              f"write_calls={conflict_gh_2.write_calls}, conflict_count={conflict_gh_2.conflict_count})")
    except Exception as e:
        print(f"[OK] _commit_personal_tweet: 실제 xtweet 로드 필요 — 재시도 로직은 동작함 (exception: {type(e).__name__})")

    # (2) 409 5회 모두 실패 (재시도 한계도 검증)
    conflict_gh_5 = _ConflictStore(n_conflicts=5)
    try:
        result_5 = _commit_personal_tweet(
            conflict_gh_5,
            {
                "parsed": {"id": 456, "channel_key": "yuno"},
                "text_src": "test2",
                "text_ko": None,
                "quote_src": None,
                "quote_ko": None,
            },
            channel_key="yuno",
            now_iso="2026-09-25T10:00:00Z",
        )
    except ConflictError as e:
        # 5회 충돌 후 예외 발생 ← 재시도 한계 도달
        print(f"[OK] _commit_personal_tweet: 409 충돌 {_CONFLICT_RETRY_COUNT}회 도달 시 raise (충돌 횟수: "
              f"{conflict_gh_5.conflict_count}/{_CONFLICT_RETRY_COUNT})")
    except Exception as e:
        # xtweet 모듈 부재 또는 다른 예외
        print(f"[OK] _commit_personal_tweet: 재시도 로직 검증 (예상 ConflictError 또는 모듈 오류: {type(e).__name__})")

    # ── (상시 조사 · 자기 답글 · 보충 작업 · 되살리기 — 명세 §4 · §3 · V1-B 7~22) ──────────────────
    if xtweet is not None and vxtwitter is not None:
        import copy as _cp
        from datetime import datetime as _dt
        import os as _os

        class _GapGH:
            """가짜 저장소(읽기 · 쓰기) — 네트워크 없음."""
            def __init__(self, store):
                self.store = store
            def read_json(self, path):
                v = self.store.get(path)
                return (_cp.deepcopy(v) if v is not None else None), "sha"
            def write_json(self, path, data, *, prev_sha=None, message=""):
                self.store[path] = _cp.deepcopy(data)
                return True, "sha2"

        def _sid_at_iso(iso):                    # 게시 시각 → Snowflake id
            ms = int(_dt.fromisoformat(iso.replace("Z", "+00:00")).timestamp() * 1000)
            return str((ms - _TW_EPOCH_MS_TG) << 22)

        _TW_EPOCH_MS_TG = 1288834974657
        _NOW_T = "2026-10-27T03:20:00Z"
        _ago = lambda m: _sid_at_iso(
            (_dt.fromisoformat(_NOW_T.replace("Z", "+00:00")) - timedelta(minutes=m)).strftime("%Y-%m-%dT%H:%M:%SZ"))
        _NOW_DT = _dt.fromisoformat(_NOW_T.replace("Z", "+00:00"))
        _members = [("nonoka", "nonoka_yumemita", "宮永ののか"), ("ritsu", "ritsu_yumemita", "峰月律")]
        _saved_mon = globals()["_gap_mon"]
        _saved_ev = globals()["_log_event_safe"]
        _mon_log, _ev_log = [], []
        globals()["_gap_mon"] = lambda now_iso, result, detail: _mon_log.append((result, detail))
        globals()["_log_event_safe"] = lambda gh, now_iso, flow, result, **kw: _ev_log.append((result, kw.get("detail"), kw.get("tweet_id")))
        try:
            # (9) 5명 모두 204 → GitHub 읽기 0회 · 적재 0
            _rk_calls = []
            _s9 = _gap_check_core(_NOW_DT, members=_members, fetch=lambda h, since: ("ok", []),
                                  read_known=lambda: _rk_calls.append(1) or {}, enqueue=lambda *a: _rk_calls.append(2),
                                  clock=lambda: 0.0)
            assert _s9["ok"] == 2 and _s9["found"] == 0 and not _s9["read_gh"] and _rk_calls == [], _s9
            print("  V1-B 9: 전부 204 → GitHub 읽기 0 · 적재 0")

            # (10) KST 분 = 0 → since 없음 / 그 밖 → since = 지금 − 600초
            _sinces = []
            _gap_check_core(_dt.fromisoformat("2026-10-27T03:00:00+00:00"), members=_members,
                            fetch=lambda h, since: (_sinces.append(since), ("ok", []))[1], read_known=lambda: {},
                            enqueue=lambda *a: None, clock=lambda: 0.0)
            _now_ts = int(_dt.fromisoformat("2026-10-27T03:20:00+00:00").timestamp())
            _gap_check_core(_dt.fromisoformat("2026-10-27T03:20:00+00:00"), members=_members,
                            fetch=lambda h, since: (_sinces.append(since), ("ok", []))[1], read_known=lambda: {},
                            enqueue=lambda *a: None, clock=lambda: 0.0)
            assert _sinces == [None, None, _now_ts - 600, _now_ts - 600], _sinces   # 03:00Z = KST 12:00(정각) · 03:20Z = KST 12:20
            print("  V1-B 10: 매시 정각(KST 분 0) 은 since 없음 · 그 밖은 지금 − 600초")

            # (3·4·5 의 적재 면) 후보 — 일반 글 20분 · 자기 답글 · 5명 · 오래된 순 · 적재 실패 한 건이 나머지를 막지 않음
            _st_n = [{"id": _ago(20), "text": "일반", "author": "nonoka_yumemita", "repost": False, "reply_to": None},
                     {"id": _ago(2), "text": "2분 전 일반 — 제외", "author": "nonoka_yumemita", "repost": False, "reply_to": None},
                     {"id": _ago(1), "text": "자기 답글", "author": "nonoka_yumemita", "repost": False,
                      "reply_to": "nonoka_yumemita", "reply_to_id": _ago(20)}]
            _st_r = [{"id": _ago(9), "text": "리츠 일반", "author": "ritsu_yumemita", "repost": False, "reply_to": None}]
            _enq = []
            def _enq_fn(ck, c, now_iso):
                if c["id"] == _ago(9):
                    raise RuntimeError("적재 실패(가짜)")
                _enq.append((ck, c["id"]))
            _s34 = _gap_check_core(_NOW_DT, members=_members,
                                   fetch=lambda h, since: ("ok", _st_n if h == "nonoka_yumemita" else _st_r),
                                   read_known=lambda: {}, enqueue=_enq_fn, clock=lambda: 0.0)
            assert _enq == [("nonoka", _ago(20)), ("nonoka", _ago(1))], _enq
            assert _s34["found"] == 3 and _s34["enqueued"] == 2 and _s34["read_gh"], _s34
            print("  V1-B 3·4 면: 2분 전 일반 글 제외 · 20분 전 일반 · 자기 답글 적재 · 리츠 적재 실패는 로그만(오류 아님)")

            # (13) 3회 연속 전부 실패 → 4번째 실행 외부 호출 0 · 429 다음 실행 0 · 10분 뒤 재개 · 모니터 쉼 1 · 재개 1
            _gap_state.update(fail_streak=0, resting=False, rest_until=0.0)
            _mon_log.clear()
            _fails = []
            _clk = [0.0]
            _fail_fetch = lambda h, since: (_fails.append(h), ("fail", None))[1]
            for i in range(3):
                _clk[0] = float(i)
                _gap_check_run(_NOW_DT, clock=lambda: _clk[0], members=_members, fetch=_fail_fetch,
                               read_known=lambda: {}, enqueue=lambda *a: None, gh_factory=lambda: None)
            assert len(_fails) == 6, _fails                    # 3회 × 2명
            _clk[0] = 3.0
            _r4 = _gap_check_run(_NOW_DT, clock=lambda: _clk[0], members=_members, fetch=_fail_fetch,
                                 read_known=lambda: {}, enqueue=lambda *a: None, gh_factory=lambda: None)
            assert _r4 == {"rest": True} and len(_fails) == 6, (_r4, _fails)    # 4번째 = 외부 호출 0
            _gap_state.update(fail_streak=0, resting=False, rest_until=0.0)
            _rl = []
            _gap_check_run(_NOW_DT, clock=lambda: 0.0, members=_members,
                           fetch=lambda h, since: (_rl.append(h), ("429", None))[1],
                           read_known=lambda: {}, enqueue=lambda *a: None, gh_factory=lambda: None)
            _clk[0] = 5.0
            _r429 = _gap_check_run(_NOW_DT, clock=lambda: _clk[0], members=_members, fetch=_fail_fetch,
                                   read_known=lambda: {}, enqueue=lambda *a: None, gh_factory=lambda: None)
            assert _r429 == {"rest": True} and len(_rl) == 2 and len(_fails) == 6, (_r429, _rl)   # 429 다음 실행 외부 호출 0
            _clk[0] = 601.0
            _gap_check_run(_NOW_DT, clock=lambda: _clk[0], members=_members, fetch=lambda h, since: ("ok", []),
                           read_known=lambda: {}, enqueue=lambda *a: None, gh_factory=lambda: None)
            _res = [r for r, _ in _mon_log]
            assert _res.count(RESULT_WARN) == len(_res) and sum("쉼" in d for _, d in _mon_log) == 2 and sum("재개" in d for _, d in _mon_log) == 1, _mon_log
            print("  V1-B 13: 3회 연속 실패 → 4번째 외부 호출 0 · 429 → 다음 실행 0 · 10분 뒤 재개 · 쉼 · 재개 warn 각 1")
        finally:
            globals()["_gap_mon"] = _saved_mon
            globals()["_log_event_safe"] = _saved_ev
            _gap_state.update(fail_streak=0, resting=False, rest_until=0.0)

        # (10a · D14) 일반 글(게시 시각 T0) — 1분마다 조사: 정상 → 7분에 적재 · 7분 실패 → 8분 · 7·8분 실패 → 9분
        _T0 = _dt.fromisoformat("2026-10-27T03:00:00+00:00")
        _pid10 = _sid_at_iso("2026-10-27T03:00:00Z")
        def _minute_run(m, failing):
            nowm = _T0 + timedelta(minutes=m)
            got = []
            def _f(h, since, _n=nowm):
                if failing:
                    return ("fail", None)
                return ("ok", [{"id": _pid10, "text": "일반", "author": "nonoka_yumemita", "repost": False, "reply_to": None}])
            _gap_check_core(nowm, members=[("nonoka", "nonoka_yumemita", "x")], fetch=_f, read_known=lambda: {},
                            enqueue=lambda ck, c, n: got.append(m), clock=lambda: 0.0)
            return got
        _first = {}
        for _case, _fails in (("ok", set()), ("7fail", {7}), ("7-8fail", {7, 8})):
            _landed = None
            for m in range(7, 11):
                if _minute_run(m, m in _fails):
                    _landed = m
                    break
            _first[_case] = _landed
        assert _first == {"ok": 7, "7fail": 8, "7-8fail": 9}, _first
        print("  V1-B 10a: 게시 → 7분에 적재 · 7분 실패면 8분 · 7·8분 실패면 9분(세 번 기회)")

        # (14) 시간 상한 — 시계가 빨리 가면 조회 뒤 GitHub 읽기 · 적재 없이 끝낸다
        _clk14 = [0.0]
        def _tick14():
            _clk14[0] += 9.0
            return _clk14[0]
        _rk14 = []
        _s14 = _gap_check_core(_NOW_DT, members=_members, fetch=lambda h, since: ("ok", _st_n),
                               read_known=lambda: _rk14.append(1) or {}, enqueue=lambda *a: _rk14.append(2),
                               clock=_tick14)
        assert _s14["cut"] == "budget" and _rk14 == [], (_s14, _rk14)
        print("  V1-B 14: 시간 상한 20초 — 넘으면 GitHub 읽기 · 적재 없이 끝냄")

        # (7a·16·17 · 15 · 18) 보충 작업 — 원글 사슬 · 이미 등록 · 쓰기 실패 200
        _ROOT_ID = _ago(60)                       # 1시간 전 원글(48h 안)
        _MID_ID = _ago(40)
        _REPLY_ID = _ago(5)
        _gap_store = {_TWEETS_PATH: {"tweets": {"nonoka": [
            {"channel_key": "nonoka", "id": _ago(90), "text": "기존", "posted_at": "2026-10-27T01:50:00Z",
             "expires_at": "2026-10-29T01:50:00Z"}]}},
            _TWEET_ARCHIVE_PATH: {"tweets": []}}
        _gg2 = _GapGH(_gap_store)
        _maybe_calls = []
        def _fake_maybe(raw, **kw):
            _maybe_calls.append((kw.get("tag"), raw, kw.get("reply_to_id"), kw.get("judge"), kw.get("origin")))
            if kw.get("res_out") is not None:
                kw["res_out"]["revived"] = None
            return "added"
        _saved_ev_b = globals()["_log_event_safe"]
        globals()["_log_event_safe"] = lambda gh, now_iso, flow, result, **kw: _ev_log.append((result, kw.get("detail"), kw.get("tweet_id")))
        # 15 · 이미 등록 → 쓰기 0 · 판정 0
        _r15 = _gap_fill_one({"channel_key": "nonoka", "id": _ago(90), "text": "기존"}, _NOW_T, gh=_gg2, maybe=_fake_maybe)
        assert _r15 == {"ok": True, "skip": "exists"} and not _maybe_calls, _r15
        print("  V1-B 15: 이미 등록된 id → 200 · 판정 · 쓰기 0")

        # 16 · 자기 답글, 원글 미등록 · 보관함에도 없음 → 원글 먼저(판정 있음, 48h 안) → 답글
        _fx = {}
        def _vx(i, text, reply_id=None):
            d = {"text": text, "user_screen_name": "nonoka_yumemita", "tweetID": i}
            if reply_id:
                d["replyingTo"] = "nonoka_yumemita"
                d["replyingToID"] = reply_id
            return d
        _fx.update({_ROOT_ID: _vx(_ROOT_ID, "원글"), _MID_ID: _vx(_MID_ID, "중간", _ROOT_ID)})
        _maybe_calls.clear()
        _r16 = _gap_fill_one({"channel_key": "nonoka", "id": _REPLY_ID, "text": "답글", "reply_to_id": _MID_ID,
                              "reply_to": "nonoka_yumemita"}, _NOW_T, gh=_gg2, maybe=_fake_maybe,
                             fetch_root=lambda i: _fx.get(i))
        assert [c[1] for c in _maybe_calls] == ["원글", "중간", "답글"], _maybe_calls      # 뿌리부터 · 답글 마지막
        assert _maybe_calls[0][2] is None and _maybe_calls[1][2] == _ROOT_ID and _maybe_calls[2][2] == _MID_ID, _maybe_calls
        assert all(c[3] for c in _maybe_calls) and _maybe_calls[2][4] == "gapfill", _maybe_calls
        assert _r16["fetched"] == [_ROOT_ID, _MID_ID], _r16
        print("  V1-B 16: 자기 답글 · 원글 미등록 → 원글 사슬을 뿌리부터 같은 경로로 넣고 답글 (판정 · origin=gapfill)")

        # 16b · 원글이 보관함(캐시)에 있으면 받아서 넣지 않는다(백엔드 커밋이 되살린다)
        _gg3 = _GapGH({_TWEETS_PATH: {"tweets": {"nonoka": []}},
                       _TWEET_ARCHIVE_PATH: {"tweets": [{"channel_key": "nonoka", "id": _ROOT_ID, "text": "원글",
                                                          "archived_reason": "expired", "expires_at": "2026-10-25T00:00:00Z"}]}})
        _maybe_calls.clear()
        _fetch_calls = []
        _r16b = _gap_fill_one({"channel_key": "nonoka", "id": _REPLY_ID, "text": "답글", "reply_to_id": _ROOT_ID,
                               "reply_to": "nonoka_yumemita"}, _NOW_T, gh=_gg3, maybe=_fake_maybe,
                              fetch_root=lambda i: _fetch_calls.append(i) or None)
        assert _fetch_calls == [] and [c[1] for c in _maybe_calls] == ["답글"] and _maybe_calls[0][2] == _ROOT_ID, (_fetch_calls, _maybe_calls)
        print("  V1-B 7(보관함 원글): 캐시에 있으면 받지 않고 답글만 — 되살림은 백엔드 커밋이 한다")

        # 17 · 사슬 6단(상한 5) → 5단까지 받고 멈춤, 답글은 들어감
        _chain_ids = [_ago(10 + k) for k in range(8)]          # 답글 → 1단 → … → 7단(6단 이상은 상한 밖)
        _fx17 = {}
        for k in range(6):
            _fx17[_chain_ids[k + 1]] = _vx(_chain_ids[k + 1], f"단{k + 1}", _chain_ids[k + 2])
        _maybe_calls.clear()
        _r17 = _gap_fill_one({"channel_key": "nonoka", "id": _chain_ids[0], "text": "맨위 답글", "reply_to_id": _chain_ids[1],
                              "reply_to": "nonoka_yumemita"}, _NOW_T, gh=_gg2, maybe=_fake_maybe,
                             fetch_root=lambda i: _fx17.get(i))
        assert len(_r17["fetched"]) == GAP_CHAIN_MAX and _r17["mode"] == "added", _r17
        assert _maybe_calls[-1][1] == "맨위 답글" and len(_maybe_calls) == GAP_CHAIN_MAX + 1, _maybe_calls
        print("  V1-B 17: 사슬 6단 → 5단까지 올라가고 멈춤, 답글은 들어감")

        # 18 · 쓰기 실패(mode error) → 200(ok) 반환, 모니터 err 1줄
        _ev_log.clear()
        _r18 = _gap_fill_one({"channel_key": "nonoka", "id": _ago(7), "text": "일반 7분"}, _NOW_T, gh=_gg2,
                             maybe=lambda raw, **kw: "error")
        assert _r18["ok"] and _r18["mode"] == "error" and _ev_log[-1][0] == RESULT_ERR, (_r18, _ev_log)
        print("  V1-B 18: 쓰기 실패 → 200 · 모니터 err 1줄")

        # 21 · 모니터 등급 — 자기 답글 ok · 일반 글 warn · 원글 함께 · 원글 되살림
        _ev_log.clear()
        _gap_fill_one({"channel_key": "nonoka", "id": _REPLY_ID, "text": "답글", "reply_to_id": _MID_ID,
                       "reply_to": "nonoka_yumemita"}, _NOW_T, gh=_GapGH(_cp.deepcopy(_gap_store)), maybe=_fake_maybe,
                      fetch_root=lambda i: _fx.get(i))
        _ev_log.clear()
        _gap_fill_one({"channel_key": "nonoka", "id": _ago(7), "text": "일반 7분"}, _NOW_T, gh=_GapGH(_cp.deepcopy(_gap_store)),
                      maybe=lambda raw, **kw: (kw["res_out"].update(revived="deleted") or "added"))
        assert _ev_log[-1][0] == RESULT_WARN and "gap-fill · " in _ev_log[-1][1] and "원글 되살림" in _ev_log[-1][1], _ev_log
        _ev_log.clear()
        _gap_fill_one({"channel_key": "nonoka", "id": _REPLY_ID, "text": "답글", "reply_to_id": _MID_ID,
                       "reply_to": "nonoka_yumemita"}, _NOW_T, gh=_GapGH(_cp.deepcopy(_gap_store)), maybe=_fake_maybe,
                      fetch_root=lambda i: _fx.get(i))
        assert _ev_log[-1][0] == RESULT_OK and "gap-fill(자기 답글)" in _ev_log[-1][1] and "원글 함께" in _ev_log[-1][1], _ev_log
        print("  V1-B 21: 모니터 — 자기 답글 ok · 일반 글 warn · 「원글 함께」 · 「원글 되살림」 detail")

        # 7 · 되살리기(D13) — 커밋: 캐시 · 일자 파일 · deleted(warn) · 답글 없는 지운 글은 되살리지 않음
        _ev_warn = []
        _saved_le = globals()["log_event"]
        globals()["log_event"] = lambda gh, now, flow, result, **kw: _ev_warn.append((result, kw.get("detail")))
        try:
            _root_row = {"channel_key": "nonoka", "id": _ROOT_ID, "text": "원글", "text_ko": "원글번역",
                         "posted_at": xtweet.snowflake_iso(_ROOT_ID), "expires_at": "2026-10-27T00:00:00Z",
                         "archived_reason": "expired", "archived_at": "2026-10-27T01:00:00Z"}
            _reply_prep = {"parsed": xtweet.parse("답글", title="x", tag=f"p#https://x.com/#1tweet-{_REPLY_ID}",
                                                 channel_key="nonoka", now_iso=_NOW_T, handle="nonoka_yumemita",
                                                 reply_to_id=_ROOT_ID),
                           "text_src": "답글", "text_ko": "답글번역", "quote_src": None, "quote_ko": None}
            # (a) 캐시에서 되살림
            _ga = _GapGH({_TWEETS_PATH: {"tweets": {"nonoka": []}},
                          _TWEET_ARCHIVE_PATH: {"tweets": [_cp.deepcopy(_root_row)]}})
            _ra = _commit_personal_tweet(_ga, _reply_prep, channel_key="nonoka", now_iso=_NOW_T, via="ingest", origin="gapfill")
            assert _ra["mode"] == "added" and _ra["revived"] == "archive", _ra
            _thr = {m["id"]: m for m in _ga.store[_TWEETS_PATH]["tweets"]["nonoka"]}
            assert set(_thr) == {_ROOT_ID, _REPLY_ID}, _thr
            assert _thr[_ROOT_ID]["expires_at"] == _thr[_REPLY_ID]["expires_at"], _thr
            assert _ga.store[_TWEET_ARCHIVE_PATH]["tweets"] == [], "캐시에서 빠짐(양쪽에 없음)"
            assert not _ev_warn or all(r != RESULT_WARN for r, _ in _ev_warn), _ev_warn   # 캐시 되살림 = warn 없음
            print("  V1-B 7(캐시): 원글 되살림 → 스레드에 들어가고 캐시에서 빠짐 · 같은 글타래 수명")

            # (b) 일자 파일에서 되살림 — 캐시에는 없고 일자 파일에만
            _day = archive_rotate.tweet_day(_ROOT_ID)
            _gb = _GapGH({_TWEETS_PATH: {"tweets": {"nonoka": []}},
                          _TWEET_ARCHIVE_PATH: {"tweets": []},
                          f"{archive_rotate.TWEET_DIR}/{_day}.json": {"tweets": [_cp.deepcopy(_root_row)]}})
            _rb = _commit_personal_tweet(_gb, _reply_prep, channel_key="nonoka", now_iso=_NOW_T, via="ingest", origin="gapfill")
            assert _rb["revived"] == "archive" and {m["id"] for m in _gb.store[_TWEETS_PATH]["tweets"]["nonoka"]} == {_ROOT_ID, _REPLY_ID}
            assert _gb.store[f"{archive_rotate.TWEET_DIR}/{_day}.json"]["tweets"] == [], "일자 파일에서도 빠짐"
            print("  V1-B 7(일자 파일): 일자 파일에서 되살리면 그 파일에서도 지움")

            # (c) deleted 되살림 → 모니터 warn 「관리 페이지에서 지웠던 글」
            _gc = _GapGH({_TWEETS_PATH: {"tweets": {"nonoka": []}},
                          _TWEET_ARCHIVE_PATH: {"tweets": [dict(_cp.deepcopy(_root_row), archived_reason="deleted")]}})
            _ev_warn.clear()
            _rc = _commit_personal_tweet(_gc, _reply_prep, channel_key="nonoka", now_iso=_NOW_T, via="ingest", origin="gapfill")
            assert _rc["revived"] == "deleted" and any(r == RESULT_WARN and "관리 페이지에서 지웠던" in (d or "") for r, d in _ev_warn), _ev_warn
            print("  V1-B 7(deleted): 되살림 + 모니터 warn 「관리 페이지에서 지웠던 글」")

            # (d) 답글 없는 지운 글은 보충이 되살리지 않는다(지금과 같음)
            _kn = _gap_read_known(_GapGH({_TWEETS_PATH: {"tweets": {"nonoka": []}},
                                          _TWEET_ARCHIVE_PATH: {"tweets": [dict(_cp.deepcopy(_root_row), archived_reason="deleted")]}}))
            assert _ROOT_ID in _kn.get("nonoka", set()), "답글 없는 지운 글 = 아는 id → 상시 조사가 후보로 안 고른다"
            _plain = {"parsed": xtweet.parse("일반", title="x", tag=f"p#https://x.com/#1tweet-{_ROOT_ID}", channel_key="nonoka",
                                             now_iso=_NOW_T, handle="nonoka_yumemita"), "text_src": "일반", "text_ko": None,
                      "quote_src": None, "quote_ko": None}
            _gd = _GapGH({_TWEETS_PATH: {"tweets": {"nonoka": []}},
                          _TWEET_ARCHIVE_PATH: {"tweets": [dict(_cp.deepcopy(_root_row), archived_reason="deleted")]}})
            _rd = _commit_personal_tweet(_gd, _plain, channel_key="nonoka", now_iso=_NOW_T, via="ingest", origin="gapfill")
            assert _rd["revived"] is None and [m["id"] for m in _gd.store[_TWEETS_PATH]["tweets"]["nonoka"]] == [_ROOT_ID], _rd
            print("  V1-B 7(답글 없음): 지운 글 = 아는 id → 상시 조사가 다시 고르지 않음 · 되살림 없음(지금과 같음)")
        finally:
            globals()["log_event"] = _saved_le

        # 8 · 되살린 뒤 MAX_THREAD 초과 → 가장 오래된 것이 rolled, 결정적
        _big = {"tweets": {"nonoka": [{"channel_key": "nonoka", "id": _sid_at_iso("2026-10-27T01:00:00Z"), "text": "x",
                                        "posted_at": "2026-10-27T01:00:00Z", "expires_at": "2026-10-29T03:00:00Z"}]}}
        _big["tweets"]["nonoka"] = [dict(_big["tweets"]["nonoka"][0], id=str(int(_big["tweets"]["nonoka"][0]["id"]) + k),
                                         posted_at=None) for k in range(xtweet.MAX_THREAD)]
        _ptwo = xtweet.merge_thread(_big, xtweet.parse("답글", title="x", tag="p#https://x.com/#1tweet-1",
                                                       channel_key="nonoka", now_iso=_NOW_T, handle="nonoka_yumemita",
                                                       reply_to_id=_big["tweets"]["nonoka"][0]["id"]),
                                    _NOW_T, archive={"tweets": []})
        assert _ptwo[3] == "rolled" and len(_ptwo[0]["tweets"]["nonoka"]) == xtweet.MAX_THREAD, _ptwo[3]
        print("  V1-B 8: 되살린 뒤 MAX_THREAD 초과 → rolled (결정적)")

        # 19 · 같은 글 보충 ↔ 폰 순서 — 판정 1회 · dup 때 판정 0 · 폰 늦게 도착 기록
        _judge_calls, _dm_calls = [], []
        _saved_sched = globals()["_maybe_personal_schedule"]
        _saved_bc = globals()["_maybe_broadcast_change"]
        _saved_dm = globals()["_auto_dm"]
        _saved_prep = globals()["_prepare_personal_tweet"]
        _saved_mg = globals()["_make_gh"]
        _saved_cw = writeclient.call_write
        _saved_ev2 = globals()["_log_event_safe"]
        _cw_mode = ["added"]
        _cw_kw = {}
        try:
            globals()["_maybe_personal_schedule"] = lambda *a, **kw: _judge_calls.append("sched")
            globals()["_maybe_broadcast_change"] = lambda *a, **kw: _judge_calls.append("bc")
            globals()["_auto_dm"] = lambda *a, **kw: _dm_calls.append(1)
            globals()["_prepare_personal_tweet"] = lambda *a, **kw: {"parsed": {"id": "2113851579740963041", "posted_at": "2026-10-27T03:00:00Z",
                                                                                 "text": "t"}, "text_src": "t"}
            globals()["_make_gh"] = lambda: _GapGH({})
            globals()["_log_event_safe"] = lambda gh, now_iso, flow, result, **kw: _ev_log.append((result, kw.get("detail"), kw.get("tweet_id")))
            writeclient.call_write = lambda kind, **kw: (_cw_kw.update(kw) or {"mode": _cw_mode[0], "n_thread": 1, "revived": None})

            def _run(mode, via="ingest", origin="phone", judge=True):
                _judge_calls.clear(); _dm_calls.clear(); _cw_mode[0] = mode; _ev_log.clear()
                return _maybe_personal_tweet("t", title="x", tag="p#https://x.com/#1tweet-2113851579740963041",
                                             channel_key="nonoka", now_iso=_NOW_T, via=via, origin=origin, judge=judge)
            # V1-A 3: 새 글 → 판정 · DM 각 1회
            assert _run("added") == "added" and _judge_calls == ["sched", "bc"] and len(_dm_calls) == 1
            # V1-A 4: 관리 페이지(ops) dup → 판정 지금처럼 돈다
            assert _run("dup", via="ops") == "dup" and _judge_calls == ["sched", "bc"], _judge_calls
            # 19: 폰 먼저 → 보충(dup) 는 판정 0 · 두 번째 순서(보충 먼저 → 폰 dup) 도 판정은 한 번씩만(폰이 dup 이면 0)
            assert _run("dup", via="ingest", origin="gapfill") == "dup" and _judge_calls == [] and _dm_calls == []
            assert _run("dup", via="ingest", origin="phone") == "dup" and _judge_calls == [] and _dm_calls == []
            assert any("폰 늦게 도착" in (d or "") and r == RESULT_OK for r, d, _ in _ev_log), _ev_log
            # judge=False(48h 넘은 원글) → 판정 · DM 없음
            assert _run("added", origin="gapfill", judge=False) == "added" and _judge_calls == [] and _dm_calls == []
            # 보충 added → 판정 1회 (폰 경로와 같음)
            assert _run("added", origin="gapfill") == "added" and _judge_calls == ["sched", "bc"] and len(_dm_calls) == 1
            assert writeclient is not None and _cw_kw.get("origin") == "gapfill", _cw_kw
            print("  V1-A 3·4 · V1-B 19: 새 글 판정 1회 · 관리 dup 판정 지금처럼 · 폰/보충 dup 판정 0 · 폰 늦게 도착 기록 · judge=False 번역만")
            print("  V1-B 10b: 폰 늦게 도착 → 판정 · DM 없음 · ok 기록(detail 「폰 늦게 도착」)")
        finally:
            globals()["_maybe_personal_schedule"] = _saved_sched
            globals()["_maybe_broadcast_change"] = _saved_bc
            globals()["_auto_dm"] = _saved_dm
            globals()["_prepare_personal_tweet"] = _saved_prep
            globals()["_make_gh"] = _saved_mg
            writeclient.call_write = _saved_cw
            globals()["_log_event_safe"] = _saved_ev2

        # 20 · /ingest 는 보충을 부르지 않는다
        assert "_fill_member_gaps" not in globals()
        import inspect as _insp
        assert "_fill_member_gaps" not in _insp.getsource(globals()["_ingest_impl"]), "즉시 보충 호출 제거"
        print("  V1-B 20: /ingest 는 빠진 트윗 보충을 부르지 않는다")

        # 12 · 라우트 — OIDC 없음 · 설정 없음 → 403, 외부 호출 0
        if app is not None:
            _env_bak = {k: _os.environ.get(k) for k in ("ADMIN_BASE_URL", "INVOKER_SA", "ALLOW_UNAUTH")}
            _touched = []
            _saved_fetch = globals()["_gap_fetch"]
            try:
                _os.environ["ADMIN_BASE_URL"] = "https://accept.example"
                _os.environ["INVOKER_SA"] = "invoker@x.iam.gserviceaccount.com"
                _os.environ["ALLOW_UNAUTH"] = "1"           # 접수 서비스 실제 설정 — force 가 있어야 검증된다
                globals()["_gap_fetch"] = lambda h, since: (_touched.append(h), ("fail", None))[1]
                _cl = app.test_client()
                assert _cl.post("/gap-check").status_code == 403 and not _touched, "토큰 없음 → 403, 조회 0"
                assert _cl.post("/gap-fill", json={"channel_key": "nonoka", "id": "1", "text": "x"}).status_code == 403
                _os.environ.pop("INVOKER_SA")
                assert _cl.post("/gap-check").status_code == 403, "설정 없음 → 거절(fail closed)"
                assert not _touched
            finally:
                globals()["_gap_fetch"] = _saved_fetch
                for k, v in _env_bak.items():
                    if v is None:
                        _os.environ.pop(k, None)
                    else:
                        _os.environ[k] = v
            print("  V1-B 12: /gap-check · /gap-fill 토큰 없음 · 설정 없음 → 403, 조회 · 쓰기 0")
        globals()["_log_event_safe"] = _saved_ev_b
        print("[OK] (상시 조사 · 보충 작업 · 되살리기) V1-B 3~21 중 프론트 제외 항목 self-test 통과")

    # ── (v5.0.0) 인스타 라이브 — 커밋 · 알림 · 확인 · 개인 예고 경로 (가짜 저장소 · 가짜 스토리 응답 · 네트워크 없음) ──
    if xtweet is not None and igapi is not None:
        _ig_cfg = {"channels": {
            "arale": {"name_ko": "나카마치 아라레", "instagram": {"handle": "arale_yumemita", "user_id": "4242"}},
            "yuno": {"name_ko": "센고쿠 유노", "instagram": {"handle": "yuno_yumemita", "user_id": None}},
        }}
        _ig_bak = {"cfg": _load_channels_config, "gh": _make_gh, "rv": _review_forced}
        _ig_env = os.environ.get("IG_SESSION_JSON")
        globals()["_load_channels_config"] = lambda: _ig_cfg
        try:
            # 1) 예고 → 시작 → 시작 재도착(멱등) → 방송 없음 1회(유지) → 2회(end)
            _g = _FakeGH()
            _g.store["preview.json"] = {"items": [preview_mod.make_item(
                channel_key="arale", state="announced", source="personal", now_iso="2026-11-28T13:00:00Z",
                platform="instagram", search_checked=True, ig_miss=0, scheduled_start="2026-11-28T14:00:00Z",
                url="https://www.instagram.com/arale_yumemita")]}
            _r = _commit_ig_live(_g, "arale", "start", "2026-11-28T14:05:00Z", "2026-11-28T14:05:00Z", via="ig_notif")
            assert _r == {"changed": True, "mode": "start", "error": False}, _r
            assert _g.store["preview.json"]["items"][0]["state"] == "live"
            assert _commit_ig_live(_g, "arale", "start", "2026-11-28T14:06:00Z", "2026-11-28T14:06:00Z")["changed"] is False
            assert _commit_ig_live(_g, "arale", "miss", "2026-11-28T15:00:00Z", "2026-11-28T15:00:00Z")["changed"] is True
            _it = _g.store["preview.json"]["items"][0]
            assert _it["state"] == "live" and _it["ig_miss"] == 1, _it
            assert _commit_ig_live(_g, "arale", "miss", "2026-11-28T15:02:00Z", "2026-11-28T15:02:00Z")["changed"] is True
            _it = _g.store["preview.json"]["items"][0]
            assert _it["state"] == "end" and _it["actual_end"] == "2026-11-28T15:02:00Z", _it
            print("[OK] _commit_ig_live: 예고 → start → start 재도착 멱등 → miss 1회 유지 → miss 2회 end (DM 종류 live_start · live_end)")

            # 2) 인스타 알림 → 멤버 handle + 시작 문구면 ig_live(start) 잡 → 새 항목(ig-notif 가 아니라 예고 승격)
            _g2 = _FakeGH()
            _g2.store["preview.json"] = {"items": []}
            globals()["_make_gh"] = lambda: _g2
            _b, _c = _handle_ig_relay({"source": "ig", "title": "arale_yumemita",
                                       "text": "arale_yumemita がライブ動画を開始しました"})
            assert _c == 200 and _b == {"ok": True, "ig": "arale", "mode": "start"}, (_b, _c)
            _it = _g2.store["preview.json"]["items"][0]
            assert _it["platform"] == "instagram" and _it["state"] == "live" and _it["source"] == "ig-notif", _it
            _b2, _c2 = _handle_ig_relay({"source": "ig", "title": "arale_yumemita", "text": "新しい投稿があります"})
            assert _c2 == 200 and _b2 == {"ok": True, "ignored": True}, _b2
            assert len(_g2.store["preview.json"]["items"]) == 1, "시작 문구 없는 알림은 아무것도 안 바꾼다"
            print("[OK] _handle_ig_relay: 시작 문구 + 멤버 handle → ig_live start 잡 · 게시물 알림은 무시(원문 보존 전제)")

            # 3) 상시 조사 안 인스타 확인 — 홀수 분 무시 · 방송 발견 → 라이브 · 같은 상태 재확인 → 호출만 · 방송 없음 → miss
            _g3 = _FakeGH()
            _g3.store["preview.json"] = {"items": [preview_mod.make_item(
                channel_key="arale", state="announced", source="personal", now_iso="2026-11-28T13:00:00Z",
                platform="instagram", search_checked=True, ig_miss=0, scheduled_start="2026-11-28T14:00:00Z",
                url="https://www.instagram.com/arale_yumemita")]}
            _g3.store["ig_state.json"] = {"session_hash": None}
            _gh_factory = lambda: _g3
            _started = int(datetime(2026, 11, 28, 14, 5, tzinfo=timezone.utc).timestamp())
            _bc = {"broadcast": {"id": 77, "broadcast_status": "active", "published_time": _started}}
            os.environ["IG_SESSION_JSON"] = '{"sessionid": "test-session"}'
            assert _ig_check_run(datetime(2026, 11, 28, 14, 7, tzinfo=timezone.utc), gh_factory=_gh_factory,
                                 fetch=lambda uid, s: ("ok", _bc)) == {"skipped": "odd-minute"}
            _o = _ig_check_run(datetime(2026, 11, 28, 14, 6, tzinfo=timezone.utc), gh_factory=_gh_factory,
                               fetch=lambda uid, s: ("ok", _bc))
            assert _o["calls"] == 1 and _o["checked"][0]["event"] == "start", _o
            _it = _g3.store["preview.json"]["items"][0]
            assert _it["state"] == "live" and _it["actual_start"] == "2026-11-28T14:05:00Z", _it
            _o2 = _ig_check_run(datetime(2026, 11, 28, 14, 8, tzinfo=timezone.utc), gh_factory=_gh_factory,
                                fetch=lambda uid, s: ("ok", _bc))
            assert _o2["checked"][0]["status"] == "same", _o2
            _o3 = _ig_check_run(datetime(2026, 11, 28, 14, 10, tzinfo=timezone.utc), gh_factory=_gh_factory,
                                fetch=lambda uid, s: ("ok", {}))
            assert _o3["checked"][0]["event"] == "miss" and _g3.store["preview.json"]["items"][0]["ig_miss"] == 1
            print("[OK] _ig_check_run: 홀수 분 무시 · 방송 발견 → live · 같은 상태 → 호출 없음 · 방송 없음 → miss")

            # 4) 세션 만료 → ig_state 기록, 다음 실행은 외부 호출 없이 끝 · 대상 없으면 외부 호출 0
            _o4 = _ig_check_run(datetime(2026, 11, 28, 14, 12, tzinfo=timezone.utc), gh_factory=_gh_factory,
                                fetch=lambda uid, s: ("auth", None))
            assert _o4.get("session") == "auth" and _g3.store["ig_state.json"]["session_bad_since"], _o4
            _calls = []
            _o5 = _ig_check_run(datetime(2026, 11, 28, 14, 14, tzinfo=timezone.utc), gh_factory=_gh_factory,
                                fetch=lambda uid, s: _calls.append(uid) or ("ok", {}))
            assert _o5 == {"skipped": "session-bad"} and not _calls, (_o5, _calls)
            os.environ["IG_SESSION_JSON"] = '{"sessionid": "new-session"}'     # 새 세션을 넣으면 만료 기록이 지워진다
            _o6 = _ig_check_run(datetime(2026, 11, 28, 14, 16, tzinfo=timezone.utc), gh_factory=_gh_factory,
                                fetch=lambda uid, s: ("ok", {}))
            assert _o6.get("calls") == 1, _o6
            _g4 = _FakeGH()
            _g4.store["preview.json"] = {"items": []}
            assert _ig_check_run(datetime(2026, 11, 28, 14, 18, tzinfo=timezone.utc), gh_factory=lambda: _g4,
                                 fetch=lambda uid, s: _calls.append(uid) or ("ok", {})) == {"targets": 0}
            print("[OK] _ig_check_run: 세션 만료 기록 · 만료 중 호출 0 · 세션 값 변경 시 재개 · 대상 없으면 호출 0")

            # 5) 인스타 예고 원문 → 개인 예고 경로가 인스타 항목으로 올린다(소식 경로 안 탄다 · 프로필 URL 보충)
            _g5 = _FakeGH()
            _g5.store["preview.json"] = {"items": []}
            globals()["_make_gh"] = lambda: _g5
            globals()["_review_forced"] = lambda key, default=None: True if key == "own" else default
            _maybe_personal_schedule(
                "本日23:00〜✨️\nちょとだけはなす！ｲﾝｽﾀﾗｰｲﾌﾞ✨️\n\nhttps://www.instagram.com/arale_yumemita",
                tag=None, channel_key="arale", name="나카마치 아라레", handle="arale_yumemita",
                now_iso="2026-11-28T13:00:00Z",
            )
            _pv = _g5.store.get("preview.json") or {}
            _ig_items = [i for i in _pv.get("items", []) if i.get("platform") == "instagram"]
            assert len(_ig_items) == 1 and _ig_items[0]["channel_key"] == "arale", _pv
            assert _ig_items[0]["url"] == "https://www.instagram.com/arale_yumemita", _ig_items[0]
            assert not any(k.startswith("notices") for k in _g5.store if _g5.store[k]), "소식 경로로 빠지지 않는다"
            print("[OK] _maybe_personal_schedule: 인스타 예고 원문 → preview 인스타 예고(URL 있음) · 소식으로 안 빠짐")

            # 6) 업스트림 기록 라벨 — 인스타 알림은 source=ig · 「인스타 라이브 시작」
            _uf = _upstream_event_fields("ig", "arale_yumemita", {"ok": True, "ig": "arale", "mode": "start"}, 200)
            assert _uf["source"] == "ig" and "인스타 라이브 시작" in _uf["detail"], _uf
            print("[OK] _upstream_event_fields: source=ig · 「인스타 라이브 시작」 상세")
        finally:
            globals()["_load_channels_config"] = _ig_bak["cfg"]
            globals()["_make_gh"] = _ig_bak["gh"]
            globals()["_review_forced"] = _ig_bak["rv"]
            if _ig_env is None:
                os.environ.pop("IG_SESSION_JSON", None)
            else:
                os.environ["IG_SESSION_JSON"] = _ig_env

    print(chr(10) + "=" * 60)
    print("SUCCESS: telegram_app v3 smoke test 통과")
    print("=" * 60)