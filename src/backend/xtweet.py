"""멤버 개인 트윗 — android.title 라우팅 + tweets.json 계약 + (v3) preview 병합 (순수 함수).

계약: docs/plan/v3_impl_spec.md §2 (WP-8) · docs/plan/v2_8_personal_tweets.md (v2 하위호환)
현행 ingest 경로: docs/INGEST_FLOW.md

외부 백엔드(폰 Automate)가 팔로우한 7계정(개인5 + 공식 + 테스트 부계정)의 푸시 알림이
지금과 **똑같이** POST /ingest 로 들어온다. android.title(게시자 표시 이름)로 갈래를 나눈다:
  - 공식(夢限大みゅーたいぷ) · 그 외      → "official"     (기존 소식/스케줄 경로 = INGEST_FLOW 4번)
  - 개인 5인 표시명                        → "<channel_key>" (이 모듈이 처리하고 종료)
  - 테스트 부계정(INGEST_TEST_TITLES)      → "test"          (4번 거치되 강제 ECHO — 헬스체크)

tweets.json
  { "generated_at": "...Z",
    "tweets": { "<ck>": { channel_key, id, text, url, handle, received_at, posted_at, expires_at } } }
  채널당 최대 1건. 48h(TTL_HOURS, v4a D18) 안에 트윗 없으면 키 자체가 없음.
  (v4a 10-01) expires_at = posted_at(X 게시 시각, Snowflake) + 48h — 게시 시각을 모르면 received_at + 48h.
tweet_archive.json
  { "tweets": [ <위 + archived_at + archived_reason("expired"|"replaced")> ] }  append-only, id dedupe

self-test: python -m src.backend.xtweet
"""
from __future__ import annotations

import hashlib
import re
import unicodedata
from datetime import datetime, timedelta, timezone

from .xrelay import JST, YT_VIDEO_RE, normalize, _TOMORROW_WORD
from .xnotice import _first_time, _pick_event_date
from . import preview  # ponytail: v3 preview 스키마 헬퍼
from . import statemachine  # v3.6 URL 우선 ingest — build_item_from_video 의 wake 시각 파생

UTC = timezone.utc

TTL_HOURS = 48  # (v4a D18)
_TEXT_CAP = 600

# android.title 매칭 폴백 (config/channels.json 에 x_names 가 없을 때).
_FALLBACK_X_NAMES: dict[str, list[str]] = {
    "arale": ["仲町あられ"],
    "yuno": ["千石ユノ"],
    "nonoka": ["宮永ののか"],
    "ritsu": ["峰月律"],
    "miyako": ["藤都子"],
}
_OFFICIAL_NAMES = ("夢限大みゅーたいぷ", "ゆめみた", "みゅーたいぷ")

_TWEET_ID_RE = re.compile(r"tweet-(\d{6,25})")
# 이름 비교용 — 히라가나·가타카나·한자·영숫자만 남기고 소문자화 (이모지·기호·공백 제거)
_KEEP_RE = re.compile(r"[0-9A-Za-z぀-ヿ㐀-鿿ｦ-ﾟ]+")
# 본문 앞뒤의 순수 장식 줄
_JUNK_LINE_RE = re.compile(r"^[\s＼／\\/|｜·・*—\-–＞>▼▽▶➡→]+$")


def _strip_decor(s: str) -> str:
    return "".join(_KEEP_RE.findall(normalize(s or ""))).lower()


def _x_names(channels_cfg: dict) -> dict[str, list[str]]:
    out = {k: list(v) for k, v in _FALLBACK_X_NAMES.items()}
    for ck, meta in (channels_cfg or {}).get("channels", {}).items():
        names = meta.get("x_names")
        if names:
            out[ck] = list(names)
    return out


def route_by_title(title: str, channels_cfg: dict, *,
                   test_titles: tuple[str, ...] = ()) -> str:
    """android.title → "official" | "<channel_key>" | "test"."""
    t = _strip_decor(title)
    if not t:
        return "official"                       # 빈 title(일부 RT/원글) → 기존 경로
    for tt in test_titles:
        s = _strip_decor(tt)
        if s and s in t:
            return "test"
    if any(_strip_decor(o) in t for o in _OFFICIAL_NAMES):
        return "official"
    for ck, names in _x_names(channels_cfg).items():
        for nm in names:
            base = _strip_decor(nm)
            if base and (t.startswith(base) or base in t):
                return ck
    return "official"


def _tweet_id(tag: str | None) -> str:
    m = _TWEET_ID_RE.search(tag or "")
    return m.group(1) if m else ""


def _clean_text(text: str) -> str:
    """normalize + 앞뒤 장식/빈 줄 제거 + 길이 제한. 표시용이라 VS16 은 보존."""
    lines = [ln.rstrip() for ln in normalize(text or "", strip_vs16=False).split("\n")]
    while lines and (not lines[0] or _JUNK_LINE_RE.match(lines[0])):
        lines.pop(0)
    while lines and (not lines[-1] or _JUNK_LINE_RE.match(lines[-1])):
        lines.pop()
    return "\n".join(lines).strip()[:_TEXT_CAP]


def _parse_iso(iso: str | None) -> datetime | None:
    try:
        return datetime.fromisoformat((iso or "").replace("Z", "+00:00"))
    except (ValueError, AttributeError):
        return None


def _reached(iso_when: str | None, now_iso: str) -> bool:
    a, b = _parse_iso(iso_when), _parse_iso(now_iso)
    return bool(a and b and a <= b)


def parse(text: str, *, title: str, tag: str | None, channel_key: str,
          now_iso: str, handle: str = "",
          media: list[str] | None = None, quote: dict | None = None,
          reply_to_id: str | None = None) -> dict | None:
    """개인 트윗 1건 dict. text 가 (장식 제거 후) 비면 None. 리트윗/타인글은 필터.

    media: 본인 트윗에 첨부된 이미지 URL 목록(표시용, 파싱엔 안 씀).
    quote: 인용(QRT)한 남의 트윗 {"text","media"} — 표시만 하고 ingest(파싱)는 안 함.
    reply_to_id: 같은 멤버 자기 글에 단 답글이면 원글 id(없으면 None — 옛 항목과 같은 뜻).
    """
    body = _clean_text(text)
    if not body:
        return None
    if _HANDLE_HEAD_RE.match(body):
        return None                          # 리트윗/타인글(@핸들: 패턴) 필터
    tid = _tweet_id(tag)
    synthetic = not tid
    if synthetic:
        tid = "p" + hashlib.sha1(
            (channel_key + "|" + body[:80]).encode("utf-8")
        ).hexdigest()[:15]
    now = _parse_iso(now_iso) or datetime.now(UTC)
    # (v4a, 10-01 운영자 결정) 수명 = **X 게시 시각 + 48h** — 팬이 보는 시각(카드 · 말풍선 아래)과 사라지는 시점을 맞춘다.
    # 게시 시각은 Snowflake id 에서 얻고, 못 얻으면(합성 id 등) 받은 시각 + 48h(그때 말풍선 아래는 「HH:MM 등록」).
    posted = None if synthetic else snowflake_iso(tid)
    base = _parse_iso(posted) or now
    exp = (base + timedelta(hours=TTL_HOURS)).astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    return {
        "channel_key": channel_key,
        "id": tid,
        "text": body,
        "text_ko": None,                     # handlers 가 llm.translate 로 채움 (v3)
        "url": None if synthetic else f"https://x.com/i/status/{tid}",
        "handle": handle or "",
        "received_at": now_iso,
        "posted_at": posted,                 # (v4a) X 게시 시각(Snowflake) — 없으면 None
        "expires_at": exp,
        "media": list(media) if media else [],
        "quote": ({"text": quote.get("text") or "", "media": list(quote.get("media") or []),
                    "text_ko": None} if quote else None),
        "reply_to_id": str(reply_to_id) if reply_to_id else None,   # (자기 답글) 원글 id — 글타래 묶음 · 수명 규칙
    }


def find_reused_ko(text: str, *, tweets_data: dict | None = None,
                    archive_data: dict | None = None,
                    notices_data: dict | None = None) -> str | None:
    """`text` 가 tweets/tweet_archive/notices 어디에서든 이미 번역된 적 있으면 그 번역을
    재사용 — 같은 인용(QRT) 원본이 여러 트윗에 반복 등장할 때 LLM 재호출을 피한다
    (v3.4.6). 못 찾으면 None → 호출부가 새로 번역."""
    if not text:
        return None

    def _scan_msgs(msgs):
        for m in msgs or []:
            if not isinstance(m, dict):
                continue
            if m.get("text") == text and m.get("text_ko"):
                return m["text_ko"]
            q = m.get("quote")
            if isinstance(q, dict) and q.get("text") == text and q.get("text_ko"):
                return q["text_ko"]
        return None

    if tweets_data:
        for lst in (tweets_data.get("tweets") or {}).values():
            hit = _scan_msgs(_as_list(lst))
            if hit:
                return hit
    if archive_data:
        hit = _scan_msgs(archive_data.get("tweets"))
        if hit:
            return hit
    if notices_data:
        for n in notices_data.get("notices") or []:
            if isinstance(n, dict) and n.get("title") == text and n.get("title_ko"):
                return n["title_ko"]
    return None


# ── tweets.json 계약 I (v3.1 — 유닛당 스레드) ─────────────────────────────
#   tweets[ck] = [ <메시지 dict> ]  최신이 뒤, 최대 MAX_THREAD 개.
#   v2.8 단건(dict) 데이터는 _as_list 가 [dict] 로 감싸 하위호환.

# ponytail: 유닛당 저장 개수의 안전 상한(폭주 방지용 그릇 크기) — 실제 노출 범위는
# 프론트(tweets.js)가 12시간 창으로 별도 제한한다. 5였을 때는 활발한 멤버가 12시간
# 안에 5건을 넘기면 더 오래된 트윗이 이미 사라져 있었다(버그리포트 20260916 #3).
MAX_THREAD = 50


def default_tweets() -> dict:
    return {"generated_at": None, "tweets": {}}


def default_archive() -> dict:
    return {"tweets": []}


_ROW_KEYS = ("channel_key", "id", "text", "text_ko", "url", "handle", "received_at", "posted_at", "expires_at",
             "media", "quote", "reply_to_id")


def _as_list(v) -> list:
    """계약 I 하위호환: tweets[ck] 가 dict(v2.8 단건)면 [dict], list 면 dict 만 추림, 그 외 []."""
    if isinstance(v, list):
        return [m for m in v if isinstance(m, dict)]
    if isinstance(v, dict):
        return [v]
    return []


def _sort_key(m: dict):
    """게시 시각(posted_at, 없으면 received_at) 오름차순 + Snowflake id tiebreak (합성 id 는 0).
    (v4a) 늦게 들어온 옛 트윗이 최신 글 뒤에 붙지 않게 — 전엔 received_at 순."""
    sid = str(m.get("id") or "")
    return (m.get("posted_at") or m.get("received_at") or "", int(sid) if sid.isdigit() else 0)


def _newer(inc: dict, cur: dict) -> bool:
    """inc 가 cur 보다 최신인가 — Snowflake id 우선(시간순 단조), 합성이면 received_at."""
    ai, bi = str(inc.get("id") or ""), str(cur.get("id") or "")
    if ai.isdigit() and bi.isdigit():
        return int(ai) > int(bi)
    return (inc.get("received_at") or "") > (cur.get("received_at") or "")


def _archive_push(archive: dict, row: dict, now_iso: str, reason: str) -> dict:
    have = {a.get("id") for a in archive.get("tweets", [])}
    if row.get("id") in have:
        return archive
    return {"tweets": list(archive.get("tweets", [])) + [
        dict({k: row.get(k) for k in _ROW_KEYS}, archived_at=now_iso, archived_reason=reason)
    ]}


def merge_thread(prev: dict, incoming: dict, now_iso: str, *,
                 archive: dict | None = None) -> tuple[dict, dict, bool, str]:
    """유닛 스레드에 incoming 1건 병합. (new_tweets, new_archive, changed, mode).

    mode ∈ added | rolled | dup | stale.
      dup    = 같은 id 이미 있음 (연타 중복 도착)
      rolled = 병합 후 MAX_THREAD 초과 → 가장 오래된 것(들)을 archive("rolled") 로
      stale  = incoming 이 이미 만료 / ck·id 없음
    """
    prev = prev or default_tweets()
    arch = archive if archive is not None else default_archive()
    ck = incoming.get("channel_key")
    if not ck or not incoming.get("id") or _reached(incoming.get("expires_at"), now_iso):
        return prev, arch, False, "stale"

    tweets = dict(prev.get("tweets", {}))
    lst = _as_list(tweets.get(ck))
    if any(str(m.get("id")) == str(incoming.get("id")) for m in lst):
        return prev, arch, False, "dup"

    row = {k: incoming.get(k) for k in _ROW_KEYS}
    lst = extend_threads(sorted(lst + [row], key=_sort_key))   # 최신이 뒤 · 글타래 수명(D12)

    mode = "added"
    while len(lst) > MAX_THREAD:
        arch = _archive_push(arch, lst.pop(0), now_iso, "rolled")   # 오래된 것부터
        mode = "rolled"

    tweets[ck] = lst
    out = dict(prev)
    out["tweets"] = tweets
    out["generated_at"] = now_iso
    return out, arch, True, mode


# v2.8 이름 하위호환 (단건 merge = 스레드 병합 1건).
merge_tweet = merge_thread


def _post_iso(m: dict) -> str:
    """글의 게시 시각(ISO) — posted_at → Snowflake → received_at 순. 없으면 ""."""
    return m.get("posted_at") or snowflake_iso(str(m.get("id") or "")) or m.get("received_at") or ""


def extend_threads(lst: list[dict]) -> list[dict]:
    """(자기 답글 D12) reply_to_id 로 이어진 글타래(뿌리 · 중간 답글 · 답글의 답글)마다 **모든 글**의
    expires_at = max(지금 값, 글타래에서 가장 늦은 글의 게시 + TTL_HOURS) 로 늘린다. 답글이 없는 글은 그대로.
    입력 dict 는 고치지 않고 바뀐 글만 복사해 새 리스트를 돌려준다(입력 순서 유지)."""
    ids = {str(m.get("id")): m for m in lst if m.get("id") is not None}
    adj: dict[str, set[str]] = {k: set() for k in ids}
    for m in lst:
        p, me = m.get("reply_to_id"), str(m.get("id"))
        if p and str(p) in ids and str(p) != me:
            adj[me].add(str(p))
            adj[str(p)].add(me)
    floors: dict[str, str] = {}
    seen: set[str] = set()
    for start in ids:
        if start in seen or not adj[start]:
            continue
        comp, stack = [], [start]
        seen.add(start)
        while stack:
            x = stack.pop()
            comp.append(x)
            for y in adj[x]:
                if y not in seen:
                    seen.add(y)
                    stack.append(y)
        latest = _parse_iso(max(_post_iso(ids[x]) for x in comp))
        if latest is None:
            continue
        floor = (latest + timedelta(hours=TTL_HOURS)).astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
        for x in comp:
            floors[x] = floor
    out = []
    for m in lst:
        f = floors.get(str(m.get("id")))
        cur = m.get("expires_at") or ""
        if f and (not cur or f > cur):          # 둘 다 같은 ISO-Z 모양이라 문자열 비교 = 시각 비교
            out.append(dict(m, expires_at=f))
        else:
            out.append(m)
    return out


# (자기 답글) 일반 글은 게시 후 이 시간이 지나야 보충 후보 — 폰 알림이 보통 2분 안에 와서 그 뒤에 본다(D14).
GAP_GENERAL_MIN_SEC = 7 * 60


def gap_candidates(statuses: list[dict] | None, handle: str, known_ids: set, now_iso: str, *,
                   exclude: str | None = None, max_age_h: int = 48,
                   general_min_sec: int = GAP_GENERAL_MIN_SEC) -> list[dict]:
    """(상시 조사, 명세 §4-1 ④) 멤버의 최근 글 목록(`vxtwitter.fetch_profile_statuses`)에서 아직 안 들어온 본인 글을 고른다.
    - 본인 작성 · 리트윗 아님 · 남에게 단 답글 아님(자기 글에 단 답글 = 자기 답글은 포함).
    - 게시 max_age_h 시간 안(트윗 수명 48h 와 같음). 원글이 48h 를 넘어도 자기 답글은 후보(원글은 보충 작업이 찾는다).
    - 일반 글은 게시 general_min_sec 뒤부터(폰이 제때 주면 그 전에 들어와 있다), 자기 답글은 바로.
    - known_ids(스레드 + 보관함 캐시 — 만료 · 밀려남 · 관리 페이지 삭제 포함)에 없음. exclude 는 호환용(지정 id 제외).
    - 상한 없음. 오래된 것부터 돌려준다. 계기: 10-24 노노카 한글 트윗 · 답글 2건이 폰에서 안 넘어옴(명세 §1)."""
    h = (handle or "").lstrip("@").lower()
    try:
        now_ms = datetime.fromisoformat(now_iso.replace("Z", "+00:00")).timestamp() * 1000
    except (AttributeError, ValueError):
        return []
    out = []
    for s in statuses or []:
        sid = str(s.get("id") or "")
        if not sid.isdigit() or sid in known_ids or sid == str(exclude or ""):
            continue
        if s.get("author") != h or s.get("repost") or s.get("reply_to") not in (None, h):
            continue
        posted_ms = (int(sid) >> 22) + _TW_EPOCH_MS
        age_ms = now_ms - posted_ms
        if age_ms > max_age_h * 3600 * 1000 or posted_ms > now_ms + 60_000:
            continue
        if s.get("reply_to") is None and age_ms < general_min_sec * 1000:
            continue                          # 일반 글: 7분 전엔 아직 — 폰 알림을 기다린다
        out.append(s)
    out.sort(key=lambda s: int(s["id"]))
    return out


def sweep_expired(prev: dict, archive: dict, now_iso: str
                  ) -> tuple[dict, dict, list[str]]:
    """스레드 안 expires_at 지난 메시지 → tweet_archive.json.
    (new_tweets, new_archive, touched_keys). 스레드가 비면 그 키도 제거된다."""
    prev = prev or default_tweets()
    archive = archive or default_archive()
    out_tweets, touched = {}, []
    for ck, v in (prev.get("tweets") or {}).items():
        lst = _as_list(v)
        kept = []
        for m in lst:
            if _reached(m.get("expires_at"), now_iso):
                archive = _archive_push(archive, m, now_iso, "expired")
            else:
                kept.append(m)
        if len(kept) != len(lst):
            touched.append(ck)
        if kept:
            out_tweets[ck] = kept
    if not touched:
        return prev, archive, []
    out = dict(prev)
    out["tweets"] = out_tweets
    out["generated_at"] = now_iso
    return out, archive, touched


def summary_line(t: dict) -> str:
    txt = (t.get("text") or "").replace("\n", " ")
    return f"{t.get('channel_key', '?')} · {txt[:70]}"


# ═══ v2.8.1 — 개인 트윗 예고 → schedule.json 의 scheduled 행 ═══════════════
#   계약·규칙: docs/plan/v2_8_1_personal_schedule.md
#   단계 필수조건: scheduled ⇒ date  /  upcoming ⇒ date+time+url+thumbnail+video_id
#   최신 정보(트윗 Snowflake 시각 vs API tick 시각)가 날짜·시각의 정본. override 는
#   더 나중 트윗 또는 API 값 자체의 변화(api_start_seen 불일치) 전까지 유지.

_TW_EPOCH_MS = 1288834974657          # X(Twitter) Snowflake epoch

_SCHED_KW_RE = re.compile(r"配信|生配信|生放送|プレミア公開|歌枠|放送|ライブ配信|同時配信|枠|インスタ\s*(?:ラー?イブ|LIVE)|インライ")
# (v5.0.0) 인스타 라이브 — 원문은 반각 가나(ｲﾝｽﾀﾗｰｲﾌﾞ)라 NFKC 뒤에 본다(normalize 는 반각 가나를 안 바꾼다)
_IG_LIVE_RE = re.compile(r"instagram\.com/|インスタ\s*(?:ラー?イブ|LIVE)|インライ|Instagram\s*LIVE|instalive", re.IGNORECASE)
_IG_URL_RE = re.compile(r"https?://(?:www\.)?instagram\.com/[\w.\-]+", re.IGNORECASE)
_IG_START_RE = re.compile(r"ライブ動画を開始|ライブ配信を開始|started a live video|is live now|라이브 방송을 시작|라이브를 시작",
                          re.IGNORECASE)
_RECAP_RE = re.compile(
    r"ありがとう(?:ございました)?|お疲れ(?:様|さま)?|無事終了|見てくれて|"
    r"来てくれて|ご視聴|お越しくださり|終わりました"
)
_FUTURE_WORD = ("本日", "今日", "きょう", "今夜", "今晩", "これから", "まもなく", "ただいま", "今から")
_MEMBERS_ONLY_RE = re.compile(r"メン限|メンバー限定|会員限定|🔒|限定配信")
_HANDLE_HEAD_RE = re.compile(r"^\s*(?:RT\s+)?@\w{1,15}\s*[:：]")
_KIND_KW = [
    (re.compile(r"歌枠|歌配信|うた枠"), "song"),
    (re.compile(r"ゲーム"), "game"),
    (re.compile(r"雑談|フリートーク|お喋り"), "talk"),
    (re.compile(r"朝活|モーニング"), "morning"),
    (re.compile(r"コラボ|合同|合作|×"), "collab"),
]
_STAGE = {"live": 3, "upcoming": 2, "scheduled": 1}
_SRC_RANK = {"bdp_schedule": 2, "appearance": 2, "personal": 1}
_SAME_BROADCAST_SEC = 90 * 60


def snowflake_iso(tid: str | None) -> str | None:
    """트윗 Snowflake id → 작성 시각 ISO-Z. 못 뽑으면 None."""
    if not tid or not str(tid).isdigit() or len(str(tid)) < 15:
        return None
    ms = (int(tid) >> 22) + _TW_EPOCH_MS
    return datetime.fromtimestamp(ms / 1000, tz=UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _epoch(iso: str | None) -> float:
    d = _parse_iso(iso)
    return d.timestamp() if d else 0.0


def _jst_date(iso: str | None) -> str:
    d = _parse_iso(iso)
    return d.astimezone(JST).strftime("%Y-%m-%d") if d else ""


def _kind_of(t: str) -> str:
    for rx, k in _KIND_KW:
        if rx.search(t):
            return k
    return "unknown"


def _start_from(date_iso: str, time_hm: str | None) -> datetime:
    """date(+time) → JST datetime. time 없으면 그 날 00:00. 심야표기 24:xx 는 +1일."""
    base = datetime.fromisoformat(date_iso).replace(tzinfo=JST)
    if not time_hm:
        return base
    hh, mm = int(time_hm.split(":")[0]), int(time_hm.split(":")[1])
    carry, hh = divmod(hh, 24)
    return (base + timedelta(days=carry)).replace(hour=hh, minute=mm)


def _expires_at(start_jst: datetime, *, time_tbd: bool, members_only: bool) -> str:
    if time_tbd:
        end = (start_jst + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
    else:
        end = start_jst.astimezone(UTC) + timedelta(hours=5 if members_only else 3)
    return end.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def is_ig_live_text(t: str | None) -> bool:
    """(v5.0.0) 인스타 라이브 예고 원문인가 — instagram.com URL 또는 インスタライブ · インライ 계열 키워드."""
    return bool(t) and bool(_IG_LIVE_RE.search(unicodedata.normalize("NFKC", t)))


def parse_schedule(text: str, *, channel_key: str, tag: str | None, now_iso: str,
                   handle: str = "") -> dict | None:
    """개인 트윗이 방송 예고면 preview 아이템 (v3 schema), 아니면 None (배지만).

    (v3) state="announced", source="personal" 로 설정.
    게이트: `配信` 계열 키워드 AND (구체 미래 날짜[시각 옵션] OR 온전한 YT URL).
    오탐 가드: 남의 리트윗 / 후기(과거 시각 + 미래마커 없음) / 날짜·URL 둘 다 없음.
    URL 만 있고 날짜 없음 → None (§3 특례 — RSS 가 그 영상을 잡는다).
    (v5.0.0) 인스타 라이브 원문이면 키워드 대신 is_ig_live_text 로 통과 — platform="instagram",
    url = 본문 instagram.com URL(없으면 None, 호출부가 channels 의 handle 로 채운다), video_id 없음.
    """
    if not text:
        return None
    t = normalize(text)
    if _HANDLE_HEAD_RE.match(t):
        return None
    ig = is_ig_live_text(text)
    if not (ig or _SCHED_KW_RE.search(t)):
        return None

    now = _parse_iso(now_iso) or datetime.now(UTC)
    now_jst = now.astimezone(JST)

    date_iso, _dl = _pick_event_date(t, now_jst)
    time_hm = _first_time(t)
    has_future = any(w in t for w in _FUTURE_WORD)
    has_tomorrow = any(w in t for w in _TOMORROW_WORD)
    if not date_iso and time_hm:
        if has_future:
            date_iso = now_jst.strftime("%Y-%m-%d")
        elif has_tomorrow:
            date_iso = (now_jst + timedelta(days=1)).strftime("%Y-%m-%d")

    m = YT_VIDEO_RE.search(t)
    video_id = m.group(1) if m else None
    url = None
    if m:
        u = m.group(0)
        url = u if u.startswith("http") else "https://" + u
    yt_fallback = f"https://www.youtube.com/@{handle}" if handle and not ig else None
    if ig:
        video_id = None
        m_ig = _IG_URL_RE.search(unicodedata.normalize("NFKC", text))
        url = m_ig.group(0) if m_ig else None

    if not date_iso:
        return None                       # URL만 / 아무 날짜도 없음 → 배지만

    time_tbd = time_hm is None
    start_jst = _start_from(date_iso, time_hm)

    # (버그리포트 20260916 #2) 예전엔 여기에 `start_jst < now_jst - 30분` 조건이 더
    # 있었다 — "추출된 날짜가 과거일 때만" 후기로 인정. 그런데 후기 트윗 본문에 우연히
    # 무관한 미래 숫자(예: "9/24까지 기다려지네요" — 게임 출시일 카운트다운)가 있으면
    # _DATE_RE/_TIME_RE 가 그걸 날짜/시각으로 잘못 뽑아 start_jst 가 미래가 돼버리고,
    # ありがとうございました 가 명백히 있는데도 이 조건에 막혀 통과해 버렸다(아라레
    # 실사례: "2時間プレイ…9/24まで待ち遠しい" → "2時間"의 "2時"를 시각으로, "9/24"를
    # 날짜로 오합성해 9/24 02:00 예고로 둔갑). 날짜 추출이 맞다는 전제 위에서만 도는
    # 재검증이라 추출 자체가 틀리면 무력화되는 구조라, 이 시각 비교를 없애고
    # _RECAP_RE + not has_future 만으로 판정한다.
    if _RECAP_RE.search(t) and not has_future:
        return None                       # 후기

    # time_tbd 는 "그 날짜" 자리표시자 — <date>T00:00:00Z 리터럴로 저장(계약 §2).
    start_z = (f"{date_iso}T00:00:00Z" if time_tbd
               else start_jst.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"))
    membership = bool(_MEMBERS_ONLY_RE.search(t))
    tid = _tweet_id(tag)
    info_at = snowflake_iso(tid) or now_iso

    # (v3) preview 아이템으로 반환 (make_item 이 id/state_since/expires_at 계산)
    return preview.make_item(
        channel_key=channel_key,
        state="announced",
        source="personal",
        now_iso=now_iso,
        video_id=video_id,
        title=None,
        url=url or yt_fallback,
        thumbnail=None,
        scheduled_start=start_z,
        time_tbd=time_tbd,
        kind=_kind_of(t),
        membership=membership,
        collab_with=[],
        info_source="personal",
        info_at=info_at,
        api_start_seen=None,
        first_seen=now_iso,
        assumed_live=False,
        **({"platform": "instagram", "search_checked": True} if ig else {}),
    )


# ═══ v3 — preview.json 아이템 머지 ═════════════════════════════════════
#   개인 트윗 예고를 preview 아이템으로 변환·병합.
#   계약: docs/plan/v3_impl_spec.md §2 (WP-8)


def merge_personal_schedule(prev_items: list[dict], inc: dict, now_iso: str) -> tuple[list[dict], bool]:
    """개인 트윗 예고 아이템을 preview.items 에 upsert.

    Args:
        prev_items: 이전 preview.json 의 items 배열 (또는 None)
        inc: parse_schedule() 의 결과 (preview 아이템)
        now_iso: 현재 시각 (UTC ISO)

    Returns:
        (new_items, changed) — new_items 는 정렬되지 않음 (호출부 책임)
    """
    prev = prev_items or []
    items = [dict(i) for i in prev]

    # 같은 방송 찾기
    matched = preview.match_item(items, inc)

    if matched is None:
        # 새로운 아이템
        items.append(inc)
        return items, True

    # 기존 아이템과 merge
    idx = items.index(matched)
    cur = items[idx]
    original = dict(cur)

    # video_id 우선 (없으면 새 값)
    if inc.get("video_id"):
        cur["video_id"] = inc["video_id"]

    # info_at 최신이면 시각 정보 업데이트
    # (v4.7.2) 자동 수정 권한이 X&YT 일 때만 — YT · 수동 권한의 예고는 트윗으로 시각을 바꾸지 않는다
    if preview.allows_tweet_edit(cur) and (inc.get("info_at") or "") > (cur.get("info_at") or ""):
        cur["scheduled_start"] = inc["scheduled_start"]
        cur["time_tbd"] = inc.get("time_tbd", False)
        cur["info_at"] = inc["info_at"]
        cur["info_source"] = inc.get("info_source", "personal")

    cur["last_updated"] = now_iso

    changed = (cur != original)
    return items, changed


# ═══ v3.6 — URL 우선 ingest ═══════════════════════════════════════════
#   개인 트윗 원문에 유튜브 URL 이 있으면 텍스트 정규식(날짜/시각) 대신 그 영상을
#   `videos.list` 로 직접 조회해 메타(제목/시각/실제 상태)를 확정하는 경로.
#   버그리포트 20260916: 아라레 9/24 오탐(후기 트윗의 "9/24"·"2時間"이 날짜/시각으로
#   오합성됨), 노노카 50분 지연(라이브 시작을 알리는 트윗에 `配信` 계열 키워드가 없어
#   게이트 자체를 못 넘음)이 계기. 네트워크 I/O(videos.list·LLM)는 telegram_app.py 가
#   담당 — 이 섹션은 그 결과를 preview 아이템으로 조립하는 순수 함수만 둔다.
#   계약: 대화 내 설계(2026-09-16), 문서화는 추후 docs/SPEC.md 반영 예정.

_STATE_ORDER = {"announced": 0, "upcoming": 1, "watching": 2, "live": 3, "end": 4}


def resolve_url_host(video_channel_id: str, author_channel_key: str, channels_cfg: dict
                      ) -> tuple[str | None, str | None, list[str] | None]:
    """유튜브 영상의 channel_id 로 등록할 레인(host)을 정한다.

    Returns:
        (channel_key, host, collab_with)
        - 우리 5인 개인 채널   → (그 채널 key, None, [author] 또는 None(본인 채널이면))
        - 그룹 공식 채널       → (channel_order[0], "group", channel_order[1:]) — v3.1.4 팬아웃과 동일.
        - 우리 채널 아님       → (None, None, None) — 호출부가 LLM 참여 확인 후 author 레인에 등록.
    """
    channel_id_to_key = {
        meta.get("channel_id"): key
        for key, meta in (channels_cfg.get("channels") or {}).items()
    }
    key = channel_id_to_key.get(video_channel_id)
    if key is None:
        return None, None, None
    if key == "group":
        order = list(channels_cfg.get("channel_order") or [])
        if not order:
            return None, None, None
        return order[0], "group", (order[1:] or None)
    collab = [author_channel_key] if author_channel_key and author_channel_key != key else None
    return key, None, collab


def find_guest_members(channels_cfg: dict, host_key: str, *texts: str | None) -> list[str]:
    """(v3.8.3) 본인 채널에서 열린 합동방송의 게스트를 텍스트에서 찾는다.

    `resolve_url_host` 는 영상 채널 ≠ 작성자일 때만 합동으로 본다 — 리츠 채널에서
    유노가 게스트로 나오는 방송(제목 `【峰月律/千石ユノ】`)은 놓친다. 영상 제목·트윗
    원문에 다른 개인 멤버의 정식 표기(`x_names`/`name_ko`)가 그대로 나오면 게스트로 본다.
    호스트 본인·그룹 채널은 제외, channel_order 순서로 반환. 별칭(`ユノ` 단독 등)은 오탐
    위험(1~2자)이라 일부러 안 본다 — 정식 표기만.
    """
    hay = normalize(" ".join(t for t in texts if t))
    order = list(channels_cfg.get("channel_order") or [])
    chans = channels_cfg.get("channels") or {}
    found = []
    for key in order:
        if key == host_key:
            continue
        meta = chans.get(key) or {}
        names = [*(meta.get("x_names") or []), meta.get("name_ko") or ""]
        if any(n and normalize(n) in hay for n in names):
            found.append(key)
    return found


def build_item_from_video(info, *, channel_key: str, host: str | None,
                          collab_with: list[str] | None, now_iso: str) -> tuple[dict, str | None]:
    """`videos.list` 로 확정된 영상(`info` — collector.youtube.VideoInfo)을 preview 아이템으로.

    build_preview 섹션 1(신규 아이템: 승격→live 반영→FSM derive)을 단일 영상에 그대로
    재현한다 — 나중에 정기 tick 이 같은 video_id 를 발견해도 동일한 결과가 나오도록
    일관성을 맞추기 위함. state 는 announced 로 시작해 API 가 알려주는 실제 상태
    (upcoming/watching/live)로 곧장 승격된다(고정값 아님 — 버그리포트 20260916 #1).

    Returns:
        (item, next_check_at) — next_check_at 은 Cloud Tasks 즉시 enqueue 용(None 이면 불필요).
    """
    url = f"https://www.youtube.com/watch?v={info.video_id}"
    item = preview.make_item(
        channel_key=channel_key,
        state="announced",
        source="personal",
        now_iso=now_iso,
        title=info.title,
        thumbnail=info.thumbnail,
        url=url,
        video_id=info.video_id,
        scheduled_start=info.scheduled_start,
        api_start_seen=info.scheduled_start,
        first_seen=now_iso,
        collab_with=collab_with,
        host=host,
        kind="collab" if (collab_with or host == "group") else None,
        info_source="personal",
        info_at=now_iso,
    )
    item["video_channel_id"] = info.channel_id   # (v4.11.21) 영상이 열리는 채널 — 외부 채널 합동을 취소 판정이 알아보게

    if item["state"] == "announced":
        promoted = preview.promote_state(item)
        if promoted != item["state"]:
            item = preview.set_state(item, promoted, now_iso)

    if info.live_state == "live":
        if item["state"] not in ("watching", "live", "end"):
            item = preview.set_state(item, "live", now_iso)
        item["actual_start"] = info.actual_start
        item["concurrent_viewers"] = info.concurrent_viewers

    tick = statemachine.derive(item, now_iso, live_seen=(info.live_state == "live"))
    if tick.next_state != item["state"]:
        item = preview.set_state(item, tick.next_state, now_iso)
    item = preview.mark_end(item, now_iso, getattr(info, "actual_end", None))   # (v4.11.16) 끝난 시각

    return item, tick.next_check_at


def merge_video_confirmed(prev_items: list[dict], video_id: str, new_item: dict, now_iso: str
                          ) -> tuple[list[dict], bool]:
    """video_id 로 기존 아이템을 찾아 API 확정 값으로 갱신(없으면 append).

    channel_key/host/collab_with 는 처음 만들어질 때 값을 그대로 유지 — 이미 추적 중인
    아이템이면 `new_item` 계산 시점에 넘겨준 host/collab_with 를 신뢰하지 않고 기존 값을
    보존한다(다른 경로가 이미 정확히 배정해 둔 레인을 이 경로가 실수로 바꾸지 않도록).
    상태는 뒷걸음치지 않는다 — 이미 live/watching 인데 지연 도착한 트윗이 announced/
    upcoming 판정을 들고 와도 강등되지 않는다(`_STATE_ORDER`).
    """
    items = [dict(i) for i in (prev_items or [])]
    idx = next((i for i, it in enumerate(items) if it.get("video_id") == video_id), None)
    if idx is None:
        items.append(new_item)
        return items, True

    cur = items[idx]
    original = dict(cur)

    if new_item.get("title") != cur.get("title") and not cur.get("title_manual"):  # (v4a) 운영자 제목 보호
        cur["title"] = new_item.get("title")
        cur["title_ko"] = None
        cur["needs_tl"] = bool(new_item.get("title"))
    cur["thumbnail"] = new_item.get("thumbnail") or cur.get("thumbnail")
    cur["url"] = new_item.get("url") or cur.get("url")
    if new_item.get("video_channel_id"):   # (v4.11.21)
        cur["video_channel_id"] = new_item["video_channel_id"]
    api_old, api_new = cur.get("api_start_seen"), new_item.get("api_start_seen")
    cur["api_start_seen"] = api_new
    # (v4.7.2) 자동 수정 권한이 YT · X&YT 일 때만 API 확정 시각으로 덮는다. 출처별:
    #   x-relay = 덮지 않음(기존) · manual(운영자) = YouTube 예약 시각이 실제로 바뀌었을 때만 ·
    #   personal(트윗) = 처음 API 를 보는 때(api_start_seen 없음) 또는 실제로 바뀌었을 때만 —
    #   리츠 10-23 처럼 트윗이 옮긴 시각을, 같은 영상 URL 을 담은 다음 트윗이 YouTube 의 옛 예약 시각으로 되돌리지 않게.
    api_moved = bool(api_old and api_new and abs(_epoch(api_new) - _epoch(api_old)) > 60)
    src = cur.get("info_source")
    if src == "x-relay":
        take_api = False
    elif src == "manual":
        take_api = api_moved
    elif src == "personal":
        take_api = api_old is None or api_moved
    else:
        take_api = True
    if preview.allows_api_time(cur) and take_api:
        cur["scheduled_start"] = new_item.get("scheduled_start") or cur.get("scheduled_start")
        if api_moved and src in ("manual", "personal"):
            cur["info_source"] = "api"   # apply_overrides 규칙 6 과 같게 — 이후로는 API 를 따른다
    if new_item.get("actual_start"):
        cur["actual_start"] = new_item["actual_start"]
    if new_item.get("concurrent_viewers") is not None:
        cur["concurrent_viewers"] = new_item["concurrent_viewers"]

    new_state = new_item.get("state")
    cur_state = cur.get("state", "announced")
    if new_state and _STATE_ORDER.get(new_state, 0) > _STATE_ORDER.get(cur_state, 0):
        cur["state"] = new_state
        cur["state_since"] = now_iso

    # (v3.8.3) 게스트 감지는 추가만 — 기존 collab_with 는 절대 안 줄인다(재-ingest 로 보정 가능)
    # (v4.11.21) 같은 영상을 다른 멤버가 자기 글로 올렸으면(외부 채널 — 각자 참여 판정을 통과) 그 멤버도 참여자다
    _new = [*(new_item.get("collab_with") or []), *([new_item["channel_key"]] if new_item.get("channel_key") else [])]
    added = [k for k in dict.fromkeys(_new) if k not in (cur.get("collab_with") or [])
             and k != cur.get("channel_key")]
    if added:
        cur["collab_with"] = [*(cur.get("collab_with") or []), *added]
        cur["kind"] = "collab"

    cur["last_updated"] = now_iso
    items[idx] = cur

    changed = (cur != original)
    return items, changed


_ACTIVE_STATES = {"announced", "upcoming", "watching", "live"}


def find_active_item(items: list[dict], channel_key: str) -> dict | None:
    """(v3.8.7) 방송 취소/변경 LLM 판정 대상 찾기 — channel_key 가 **호스트**인
    미종료(end/none 아님) 항목 중 scheduled_start 가장 이른 것.

    호스트 본인 트윗만 다룬다(2026-09-22 확정) — collab_with 로만 엮인(게스트) 항목은
    대상 아님. 그 멤버 소유 활성 항목이 여럿이면 가장 이른 것 하나만 고른다(LLM 에겐
    트윗 텍스트만 주고 "어떤 방송인지" 특정은 안 시키므로, 여러 후보 중 애매하게
    고르게 하는 대신 결정적 규칙 하나로 고정).
    """
    candidates = [it for it in (items or [])
                  if it.get("channel_key") == channel_key and it.get("state") in _ACTIVE_STATES]
    if not candidates:
        return None
    return min(candidates, key=lambda x: x.get("scheduled_start") or "9999-99-99T99:99:99Z")


MEMBER_LIVE_MATCH_SEC = 3 * 3600       # 알림 시각 ↔ 자리표시 scheduled_start 허용 오차
MEMBER_LIVE_TTL_HOURS = 5              # 회원 전용 하드 TTL (preview.make_item 규칙과 동일)


def merge_member_live(prev_items: list[dict], live: dict, now_iso: str
                      ) -> tuple[list[dict], bool, str]:
    """(v3.7.3) 회원 전용 라이브 시작 알림 → preview items 반영 (순수).

    live = {"channel_key", "title", "video_id"|None, "url"}  (video_id 는 yt-dlp 조회 성공 시만)
    반환 (items, changed, mode), mode ∈ updated | noop | upgraded | created.

    1) 같은 video_id 이미 있음(중복 알림)   → 상태만 live 로 끌어올림(뒷걸음 없음)
    2) 조회 실패 폴백으로 만든 live 항목이 있음 → 중복 흡수, video_id 를 이제 알면 채움
    3) 같은 채널의 video_id 없는 예고 자리표시(announced/upcoming/watching, ±3h) → 제자리 승격
       (API 가 회원 전용 영상을 못 봐서 이 자리표시가 영영 live 가 못 되던 것을 알림으로 해결)
    4) 없으면 새 live 항목 생성(예고 없이 시작한 방송)
    """
    items = [dict(i) for i in (prev_items or [])]
    ck = live["channel_key"]
    vid = live.get("video_id")
    title = live.get("title")
    url = live.get("url")
    now = _parse_iso(now_iso)

    def _iso(dt: datetime) -> str:
        return dt.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")

    def _set_title(it: dict) -> None:
        if title and title != it.get("title"):
            it["title"] = title
            it["title_ko"] = None
            it["needs_tl"] = True

    # 1) 같은 video_id
    if vid:
        idx = next((i for i, it in enumerate(items) if it.get("video_id") == vid), None)
        if idx is not None:
            cur = items[idx]
            before = dict(cur)
            cur["membership"] = True
            if _STATE_ORDER.get(cur.get("state", "announced"), 0) < _STATE_ORDER["live"]:
                cur["state"] = "live"
                cur["state_since"] = now_iso
                cur["actual_start"] = cur.get("actual_start") or now_iso
            changed = cur != before
            if changed:
                cur["last_updated"] = now_iso
            items[idx] = cur
            return items, changed, "updated" if changed else "noop"

    # 2) 조회 실패 폴백으로 이미 만든 live 항목 (video_id 없음)
    for idx, it in enumerate(items):
        if (it.get("channel_key") == ck and it.get("state") == "live" and it.get("membership")
                and not it.get("video_id")):
            at = _parse_iso(it.get("actual_start"))
            if at and now and abs((now - at).total_seconds()) <= MEMBER_LIVE_MATCH_SEC:
                if not vid:
                    return items, False, "noop"
                cur = dict(it)
                cur["video_id"] = vid
                cur["url"] = url or cur.get("url")
                _set_title(cur)
                cur["last_updated"] = now_iso
                items[idx] = cur
                return items, True, "updated"

    # 3) 예고 자리표시 제자리 승격 — 알림 시각과 가장 가까운 것
    best = None
    for idx, it in enumerate(items):
        if (it.get("channel_key") != ck or it.get("video_id") or it.get("platform") == "instagram"
                or it.get("state") not in ("announced", "upcoming", "watching")):
            continue
        ss = _parse_iso(it.get("scheduled_start"))
        if not (ss and now):
            continue
        d = abs((now - ss).total_seconds())
        if d <= MEMBER_LIVE_MATCH_SEC and (best is None or d < best[0]):
            best = (d, idx)
    if best is not None:
        cur = dict(items[best[1]])
        ss = _parse_iso(cur.get("scheduled_start")) or now
        cur["membership"] = True
        cur["state"] = "live"
        cur["state_since"] = now_iso
        cur["actual_start"] = now_iso
        cur["assumed_live"] = False
        cur["info_source"] = "yt-notif"
        if vid:
            cur["video_id"] = vid
        cur["url"] = url or cur.get("url")
        _set_title(cur)
        # 예고 시각 기준 +5h 이되, 늦게 시작한 방송이 곧바로 만료되지 않게 알림 시각 +3h 를 하한으로.
        cur["expires_at"] = _iso(max(ss + timedelta(hours=MEMBER_LIVE_TTL_HOURS), now + timedelta(hours=3)))
        cur["last_updated"] = now_iso
        items[best[1]] = cur
        return items, True, "upgraded"

    # 4) 새 항목 — 예고 없이 시작한 회원 전용 방송
    new_item = preview.make_item(
        channel_key=ck, state="live", source="yt-notif", now_iso=now_iso,
        membership=True, title=title, url=url, video_id=vid,
        scheduled_start=now_iso, actual_start=now_iso, info_source="yt-notif",
        expires_at=_iso(now + timedelta(hours=MEMBER_LIVE_TTL_HOURS)),
    )
    items.append(new_item)
    return items, True, "created"


# ═══ v5.0.0 — 인스타 라이브 (알림 · 확인 공용 머지) ═══════════════════
#   계약: docs/INSTA_LIVE_SPEC.md §3-3 · §3-5. 네트워크는 telegram_app.py 가 맡는다.

IG_MATCH_SEC = 3 * 3600   # 예고(announced · watching) 시각 ↔ 시작 알림 허용 오차


def parse_ig_notif(title: str | None, text: str | None, channels_cfg: dict) -> str | None:
    """(순수) 인스타 알림 문구 · 계정 → channel_key. 라이브 시작 문구가 없거나 멤버 handle 이 없으면 None."""
    blob = unicodedata.normalize("NFKC", f"{title or ''} {text or ''}")
    if not _IG_START_RE.search(blob):
        return None
    low = blob.lower()
    for ck, ch in (channels_cfg.get("channels") or {}).items():
        h = ((ch.get("instagram") or {}).get("handle") or "").lower()
        if h and h in low:
            return ck
    return None


def merge_ig_live(items: list[dict], channel_key: str, event: str, at: str, now_iso: str, *,
                  via: str | None = None, url: str | None = None) -> tuple[list[dict], bool]:
    """(순수) 인스타 시작(start) · 방송 없음(miss) → preview items 반영. 반환 (items, changed).

    대상 = 같은 channel_key · platform instagram · state ∈ announced·watching·live 중 시각이 가장 가까운 것.
    announced·watching 은 예정 시각 ±3h, live 는 실제 시작 ±4h(방송 중이니 예정 시각 창을 쓰면 miss 가 끊긴다).
    start: 대상 있으면 live 로 올린다(이미 live 면 그대로 · 멱등). 없으면 새 live 항목을 만든다.
    miss : 대상이 live 일 때만 ig_miss += 1, 2 이상이면 end. 그 밖은 아무것도 안 한다.
    """
    items = [dict(i) for i in (items or [])]
    at_dt = _parse_iso(at) or _parse_iso(now_iso)
    at_iso = at or now_iso
    max_sec = preview.IG_LIVE_MAX_HOURS * 3600
    ttl = timedelta(hours=preview.IG_LIVE_MAX_HOURS, minutes=30)   # expires_at 여유 30분 (FSM end 는 max_sec 에서)

    def _z(dt: datetime) -> str:
        return dt.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")

    best = None   # (거리, 인덱스)
    for idx, it in enumerate(items):
        if it.get("channel_key") != channel_key or it.get("platform") != "instagram":
            continue
        st = it.get("state")
        # end 는 start 에서만 후보 — 끝난 뒤 다시 방송이 보이거나 시작 알림이 늦게 와도 새 카드를 만들지 않고 되살린다
        if st not in ("announced", "watching", "live") and not (st == "end" and event == "start"):
            continue
        on_air = st in ("live", "end")
        ref = _parse_iso(it.get("scheduled_start") if not on_air else (it.get("actual_start") or it.get("scheduled_start")))
        if ref is None:
            if not on_air:
                continue
            d = float("inf")              # 시각 없는 live 는 마지막 후보
        else:
            d = abs((at_dt - ref).total_seconds())
            if d > (max_sec if on_air else IG_MATCH_SEC):
                continue
        if best is None or d < best[0]:
            best = (d, idx)

    if event == "start":
        if best is None:
            items.append(preview.make_item(
                channel_key=channel_key, state="live",
                source="ig-notif" if via == "ig_notif" else "ig-check", now_iso=now_iso,
                platform="instagram", url=url, scheduled_start=at_iso, actual_start=at_iso,
                search_checked=True, ig_miss=0,
                expires_at=_z(at_dt + ttl),
            ))
            return items, True
        idx = best[1]
        before = dict(items[idx])
        cur = preview.set_state(items[idx], "live", now_iso) if before.get("state") != "live" else dict(before)
        cur["actual_start"] = cur.get("actual_start") or at_iso
        cur["ig_miss"] = 0
        cur["expires_at"] = _z((_parse_iso(cur["actual_start"]) or at_dt) + ttl)
        cur = preview.mark_end(cur, now_iso)
        if cur == before:
            return items, False
        cur["last_updated"] = now_iso
        items[idx] = cur
        return items, True

    if event == "miss" and best is not None and items[best[1]].get("state") == "live":
        idx = best[1]
        cur = dict(items[idx])
        cur["ig_miss"] = int(cur.get("ig_miss") or 0) + 1
        if cur["ig_miss"] >= 2:
            cur = preview.mark_end(preview.set_state(cur, "end", now_iso), now_iso)
        cur["last_updated"] = now_iso
        items[idx] = cur
        return items, True

    return items, False


def apply_overrides(new_items: list[dict], prev_items: list[dict], now_iso: str) -> list[dict]:
    """(handlers 후처리) reconcile 의 API 재구성에 트윗·릴레이 유래 시각 override 재적용.

    v3 계약: `api_start_seen` 은 마지막 API scheduled_start. 이 값이 바뀌면(스트림 실수정)
    트윗값 대신 API 승.

    규칙 각 b 에 대해 pb = match_item(prev_items, b):
    1. pb 없음 → 그대로.
    2. b.info_source ∉ preview.PROTECTED_TIME_SOURCES (personal · x-relay · manual) → 그대로.
    2-b. (v4.7.2) auto_edit_level(b) == "manual" → 그대로(API 가 바뀌어도 시각 유지).
    3. b.time_tbd 또는 b.scheduled_start 없음 → 그대로.
    4. api_now = b.api_start_seen, api_prev = pb.api_start_seen.
       둘 중 하나라도 없음 → 그대로(처음 API 관측).
    5. abs(epoch(api_now) − epoch(api_prev)) <= 60 → 그대로(트윗 시각 유지).
    6. 60초 초과(스트림 실제 수정) → scheduled_start=api_now, info_source="api",
       info_at=now_iso (api_start_seen 은 api_now 유지).

    Args:
        new_items: build_preview 후 preview.json 의 items 배열
        prev_items: 이전 preview.json 의 items 배열
        now_iso: 현재 시각 (UTC ISO)

    Returns:
        override 적용된 new_items 사본 (입력 변형 없음)
    """
    prev = prev_items or []
    new = [dict(b) for b in (new_items or [])]

    for b in new:
        if b.get("cancelled"):   # (v4.11.14) 취소 표시로 남긴 예고는 시각을 건드리지 않는다
            continue
        # 규칙 1: 이전 아이템에서 같은 방송 찾기
        pb = preview.match_item(prev, b)
        if pb is None:
            continue

        # 규칙 2: 원래 info_source가 사람·트윗이 정한 출처만 (personal · x-relay · manual — v4.7.2)
        if b.get("info_source") not in preview.PROTECTED_TIME_SOURCES:
            continue

        # (v4.7.2) 규칙 2-b: 자동 수정 권한이 수동이면 API 가 바뀌어도 시각을 건드리지 않는다
        if preview.auto_edit_level(b) == "manual":
            continue

        # 규칙 3: time_tbd 또는 scheduled_start 없으면 패스
        if b.get("time_tbd") or not b.get("scheduled_start"):
            continue

        # 규칙 4: 양쪽 api_start_seen 비교 준비
        api_now = b.get("api_start_seen")
        api_prev = pb.get("api_start_seen")

        # 규칙 4: 둘 중 하나라도 없으면 그대로
        if api_now is None or api_prev is None:
            continue

        # 규칙 5~6: 60초 임계값으로 판정
        delta_sec = abs(_epoch(api_now) - _epoch(api_prev))
        if delta_sec <= 60:
            # 규칙 5: API 값 불변 → 트윗 시각 유지
            # (이미 b["scheduled_start"] 는 트윗값이므로 유지)
            pass
        else:
            # 규칙 6: API 값 변경 → API 승
            b["scheduled_start"] = api_now
            b["info_source"] = "api"
            b["info_at"] = now_iso

    return new


if __name__ == "__main__":
    import sys

    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

    CFG = {"channels": {
        "arale": {"x_names": ["仲町あられ"]},
        "yuno": {"x_names": ["千石ユノ"]},
        "nonoka": {"x_names": ["宮永ののか"]},
        "ritsu": {"x_names": ["峰月律"]},
        "miyako": {"x_names": ["藤都子"]},
    }}
    NOW = "2026-09-07T12:00:00Z"

    # ── route_by_title ───────────────────────────────────────────────
    assert route_by_title("仲町あられ", CFG) == "arale"
    assert route_by_title("宮永ののか🐰🩹", CFG) == "nonoka"          # 표시명 뒤 이모지 무시
    assert route_by_title("  藤都子 ", CFG) == "miyako"
    assert route_by_title("夢限大みゅーたいぷ", CFG) == "official"
    assert route_by_title("夢限大みゅーたいぷ公式", CFG) == "official"
    assert route_by_title("", CFG) == "official"                     # 빈 title
    assert route_by_title("だれか知らない人", CFG) == "official"      # 미매칭
    assert route_by_title("jehy", CFG, test_titles=("jehy",)) == "test"
    assert route_by_title("JEHY (sub)", CFG, test_titles=("jehy",)) == "test"
    # 폴백(x_names 없는 cfg)로도 매칭
    assert route_by_title("峰月律", {"channels": {}}) == "ritsu"
    print("[OK] route_by_title")

    # ── parse ───────────────────────────────────────────────────────
    TAG = "p#https://x.com/#1tweet-2096552878769152326"
    r = parse("＼\nおはよう！今日は22時から歌枠やります🎤\n／", title="仲町あられ",
              tag=TAG, channel_key="arale", now_iso=NOW, handle="arale_yumemita")
    assert r and r["id"] == "2096552878769152326", r
    assert r["text"] == "おはよう！今日は22時から歌枠やります🎤", repr(r["text"])   # 앞뒤 ＼／ 제거
    assert r["url"] == "https://x.com/i/status/2096552878769152326"
    assert r["handle"] == "arale_yumemita"
    # (v4a 10-01) 수명 = 게시 시각(Snowflake 2026-09-06T10:55:33Z) + 48h — 받은 시각(NOW) 기준 아님
    assert r["posted_at"] == "2026-09-06T10:55:33Z", r["posted_at"]
    assert r["expires_at"] == "2026-09-08T10:55:33Z", r["expires_at"]
    assert r["received_at"] == NOW
    assert r["text_ko"] is None                                       # (v3) text_ko 초기값
    assert parse("   \n＼／\n  ", title="峰月律", tag=None, channel_key="ritsu", now_iso=NOW) is None
    # 태그 없음 → 합성 id, url 없음 · 게시 시각 모름 → 받은 시각 + 48h
    r2 = parse("ねむい", title="峰月律", tag=None, channel_key="ritsu", now_iso=NOW)
    assert r2["id"].startswith("p") and r2["url"] is None, r2
    assert r2["posted_at"] is None and r2["expires_at"] == "2026-09-09T12:00:00Z", r2
    # 게시된 지 48h 넘은 트윗 → merge_thread 가 stale(올리지 않음)
    _old = parse("むかし", title="仲町あられ", tag=TAG, channel_key="arale", now_iso="2026-09-08T11:00:00Z")
    assert merge_thread(default_tweets(), _old, "2026-09-08T11:00:00Z")[3] == "stale"
    # 정렬은 게시 시각 순 — 늦게 받은 옛 트윗이 앞에
    _a = dict(r, id="2096552878769152326", posted_at="2026-09-06T10:55:33Z", received_at="2026-09-07T12:30:00Z")
    _b = dict(r, id="2096600000000000000", posted_at="2026-09-06T14:00:00Z", received_at="2026-09-06T14:00:20Z")
    assert [m["id"] for m in sorted([_b, _a], key=_sort_key)] == [_a["id"], _b["id"]]
    print("[OK] (v4a) 수명 = 게시 시각 + 48h · 게시 시각 없으면 받은 시각 · 정렬 게시 시각 순")
    # (v3) 리트윗/타인글 필터
    assert parse("@arale: 今日の配信楽しみ〜", title="峰月律", tag=None, channel_key="ritsu", now_iso=NOW) is None
    assert parse("@someone：話題です", title="峰月律", tag=None, channel_key="ritsu", now_iso=NOW) is None
    assert parse("RT @janesmith: 配信時間変更", title="峰月律", tag=None, channel_key="ritsu", now_iso=NOW) is None
    print("[OK] parse (+ v3 리트윗 필터)")

    # ── merge_thread (계약 I — 스레드) ─────────────────────────────
    T, A = default_tweets(), default_archive()
    T, A, ch, m = merge_thread(T, r, NOW, archive=A)
    assert ch and m == "added" and _as_list(T["tweets"]["arale"])[-1]["id"] == "2096552878769152326"
    # 같은 id 재도착 → dup
    _, _, ch, m = merge_thread(T, r, NOW, archive=A)
    assert not ch and m == "dup", m
    # 다른 id 3건 연타 → 스레드에 최신이 뒤로 쌓임 (received_at 정렬)
    base = datetime(2026, 9, 7, 12, 1, tzinfo=timezone.utc)
    for i, rid in enumerate(("2096600000000000000", "2096700000000000000", "2096800000000000000")):
        msg = dict(r, id=rid, text=f"연타{i}",
                   received_at=(base + timedelta(minutes=i)).strftime("%Y-%m-%dT%H:%M:00Z"),
                   expires_at="2026-09-08T13:00:00Z")
        T, A, ch, m = merge_thread(T, msg, "2026-09-07T12:05:00Z", archive=A)
        assert ch and m == "added", m
    thread = _as_list(T["tweets"]["arale"])
    assert [x["id"] for x in thread] == ["2096552878769152326", "2096600000000000000",
                                         "2096700000000000000", "2096800000000000000"], thread
    # cap(MAX_THREAD) 직전까지 채워도 added, cap 을 넘는 한 건이 와야 rolled(가장 오래된 것 archive)
    next_id = 2096900000000000000
    for i in range(MAX_THREAD - len(thread)):
        T, A, ch, m = merge_thread(T, dict(r, id=str(next_id + i), text=f"채움{i}",
                                           received_at=(base + timedelta(minutes=4 + i)).strftime("%Y-%m-%dT%H:%M:00Z"),
                                           expires_at="2026-09-08T13:00:00Z"),
                                   "2026-09-07T12:05:00Z", archive=A)
        assert ch and m == "added", m
    assert len(_as_list(T["tweets"]["arale"])) == MAX_THREAD
    T, A, ch, m = merge_thread(T, dict(r, id=str(next_id + MAX_THREAD), text="cap+1",
                                       received_at=(base + timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:00Z"),
                                       expires_at="2026-09-08T13:00:00Z"),
                               "2026-09-07T13:06:00Z", archive=A)
    assert ch and m == "rolled" and len(_as_list(T["tweets"]["arale"])) == MAX_THREAD
    assert any(x["archived_reason"] == "rolled" and x["id"] == "2096552878769152326"
               for x in A["tweets"]), A["tweets"]
    # 이미 만료된 트윗 인입 → stale
    _, _, ch, m = merge_thread(T, dict(r, id="2097200000000000000", channel_key="yuno",
                                       expires_at="2026-09-06T00:00:00Z"), NOW, archive=A)
    assert not ch and m == "stale", m
    # v2.8 단건(dict) 데이터 위에 병합 → [dict] 로 승계 후 append
    LEGACY = {"generated_at": None, "tweets": {"yuno": dict(r, channel_key="yuno",
              id="2098000000000000000", expires_at="2099-01-01T00:00:00Z")}}
    L2, _, ch, m = merge_thread(LEGACY, dict(r, channel_key="yuno", id="2098100000000000000",
                                             received_at="2026-09-07T13:00:00Z",
                                             expires_at="2099-01-01T00:00:00Z"),
                                "2026-09-07T13:00:00Z")
    assert ch and [x["id"] for x in _as_list(L2["tweets"]["yuno"])] == \
        ["2098000000000000000", "2098100000000000000"], L2["tweets"]["yuno"]
    print("[OK] merge_thread (added/dup/rolled/stale + 단건 하위호환)")

    # ── sweep_expired (메시지별) ───────────────────────────────────
    S = {"generated_at": None, "tweets": {
        "arale": [
            dict(r, id="a1", expires_at="2026-09-06T00:00:00Z"),   # 지남 → archive
            dict(r, id="a2", expires_at="2099-01-01T00:00:00Z"),   # 미래 → 유지
        ],
        "yuno": dict(r, channel_key="yuno", id="y1",
                     expires_at="2026-09-06T00:00:00Z"),           # 단건 dict + 지남 → 키 제거
    }}
    s_out, s_arch, touched = sweep_expired(S, default_archive(), NOW)
    assert sorted(touched) == ["arale", "yuno"], touched
    assert [x["id"] for x in _as_list(s_out["tweets"]["arale"])] == ["a2"]
    assert "yuno" not in s_out["tweets"]
    assert {x["archived_reason"] for x in s_arch["tweets"]} == {"expired"}
    assert sweep_expired(s_out, s_arch, NOW)[2] == []              # 두 번째 sweep 은 no-op
    print("[OK] sweep_expired (메시지별 · 빈 스레드 키 제거)")

    # ═══ v3 — parse_schedule / merge_personal_schedule / apply_overrides ═══
    SNOW = "2026-09-07T12:00:00Z"

    # S-A: 날짜+시각+키워드 → announced preview 아이템
    a = parse_schedule("今日22時から歌枠配信します！\nみんな来てね〜", channel_key="miyako",
                       tag="p#x#1tweet-2096795604856836521", now_iso=SNOW, handle="miyako_yumemita")
    assert a and a["state"] == "announced" and a["source"] == "personal", a
    assert a["scheduled_start"] == "2026-09-07T13:00:00Z" and a["time_tbd"] is False, a
    assert a["kind"] == "song" and a["info_source"] == "personal"
    assert a["id"].startswith("pv_") and a["first_seen"] == SNOW
    assert a["info_at"] == snowflake_iso("2096795604856836521")
    print("[OK] parse_schedule (v3)  (날짜+시각 → announced preview +3h TTL)")

    # S-A2: (v3.4.5 핫픽스) "明日" 계열 상대날짜 + 시각 → +1일 반영
    #   버그리포트: 19:43 JST 트윗 "次回の配信予定は明日22:00！" 이 게이트 통과 못 하던 것.
    a2 = parse_schedule("次回の配信予定は明日22:00！✨\nよろしくねぇ〜",
                        channel_key="arale", tag=None, now_iso=SNOW)
    assert a2 and a2["time_tbd"] is False, a2
    assert a2["scheduled_start"] == "2026-09-08T13:00:00Z", a2   # 明日(9/8) 22:00 JST = 9/8 13:00Z
    print("[OK] parse_schedule  (明日HH:MM → +1일 반영)")

    # S-B: 날짜만(시각 없음) → time_tbd, TTL 자정
    b1 = parse_schedule("9月13日に配信あります！詳細は後ほど", channel_key="yuno",
                        tag=None, now_iso=SNOW)
    assert b1 and b1["time_tbd"] is True and b1["scheduled_start"] == "2026-09-13T00:00:00Z", b1
    assert b1["state"] == "announced" and b1["expires_at"] == "2026-09-13T15:00:00Z"
    print("[OK] parse_schedule  (날짜만 → time_tbd, 자정 TTL)")

    # S-C: 게이트 미통과 / 오탐 가드
    assert parse_schedule("今日は天気がいいね", channel_key="ritsu", tag=None, now_iso=SNOW) is None
    assert parse_schedule("RT @someone: 22時から配信します 9/13", channel_key="ritsu",
                          tag=None, now_iso=SNOW) is None           # 남의 리트윗
    assert parse_schedule("昨日の配信ありがとうございました！20時まで楽しかった",
                          channel_key="ritsu", tag=None, now_iso=SNOW) is None  # 후기(날짜 없음)
    assert parse_schedule("配信URLはこちら https://youtube.com/live/abcdEFGH123",
                          channel_key="ritsu", tag=None, now_iso=SNOW) is None  # URL만 → None
    print("[OK] parse_schedule  (키워드 없음 / RT / 후기 / URL만 → None)")

    # S-C2: (버그리포트 20260916 #2) 후기 트윗 속 무관한 미래 숫자가 날짜/시각으로
    # 오합성돼도 ありがとうございました 가 있으면 후기로 걸러짐(아라레 실사례 재현)
    assert parse_schedule(
        "#アワーノーツ 先行プレイ配信\nありがとうございました！\n\n"
        "ガッツリ2時間プレイ！！\n9/24まで待ち遠しい〜〜〜！！！",
        channel_key="arale", tag=None, now_iso=SNOW,
    ) is None
    print("[OK] parse_schedule  (후기 속 무관한 미래 날짜/시각 오합성 → 후기로 걸러짐)")

    # S-D: URL 있는 예고 → video_id 추출
    d = parse_schedule("本日21:00〜 生配信！\nhttps://www.youtube.com/watch?v=dQw4w9WgXcQ",
                       channel_key="arale", tag=None, now_iso=SNOW)
    assert d and d["video_id"] == "dQw4w9WgXcQ" and d["state"] == "announced", d
    assert d["scheduled_start"] == "2026-09-07T12:00:00Z", d
    assert d["url"] == "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
    print("[OK] parse_schedule  (본문 YT URL → video_id)")

    # S-E: merge_personal_schedule — 신규 append, changed=True
    items, ch = merge_personal_schedule([], a, SNOW)
    assert ch and len(items) == 1 and items[0]["channel_key"] == "miyako"
    assert items[0]["id"] == a["id"]  # id 유지

    # S-F: 같은 방송에 다른 source 예고 → upsert (info_at 최신 우선)
    bdp = preview.make_item(
        channel_key="miyako", state="announced", source="bdp_schedule", now_iso="2026-09-07T13:00:00Z",
        scheduled_start="2026-09-07T13:15:00Z", time_tbd=False,
        info_source="bdp_schedule", info_at="2026-09-07T13:00:00Z"
    )
    items2, ch2 = merge_personal_schedule(items, bdp, SNOW)
    assert ch2 and len(items2) == 1, items2  # 하나로 merge
    surv = items2[0]
    # bdp info_at(13:00) > personal 트윗시각(SNOW 보다 먼저) → bdp 정보 우선
    assert surv["info_source"] == "bdp_schedule"
    print("[OK] merge_personal_schedule  (append + upsert)")

    # S-G: apply_overrides — API 불변(60초 이내) → 트윗 값 유지
    # build_preview 가 personal/x-relay 정보원의 scheduled_start 를 갱신하지 않으므로
    # new_item 도 prev 값 13:30Z 유지 (API 값 13:00Z가 아님)
    prev_item = preview.make_item(
        channel_key="arale", state="upcoming", source="personal", now_iso="2026-09-07T12:50:00Z",
        video_id="vidX", scheduled_start="2026-09-07T13:30:00Z",  # 트윗이 당겨놓음
        info_source="personal", info_at="2026-09-07T12:50:00Z",
        api_start_seen="2026-09-07T13:00:00Z"  # API 는 원래 13:00
    )
    new_item_g = preview.make_item(
        channel_key="arale", state="upcoming", source="personal", now_iso=SNOW,
        video_id="vidX", scheduled_start="2026-09-07T13:30:00Z",  # build_preview 가 안 건드림
        api_start_seen="2026-09-07T13:00:00Z",  # API 값이 이전 tick 과 같아 api_start_seen 이 그대로
        info_source="personal", info_at="2026-09-07T12:50:00Z"
    )
    out_g = apply_overrides([new_item_g], [prev_item], SNOW)
    # 규칙 5: api_start_seen 이 같으면 (60초 이내) 그대로 → scheduled_start 변경 없음
    assert out_g[0]["scheduled_start"] == "2026-09-07T13:30:00Z", out_g[0]
    assert out_g[0]["info_source"] == "personal"
    print("[OK] apply_overrides  (G: API 불변 60초 이내→트윗값 유지)")

    # S-H: API 값 변경(60초 초과) → API 승
    # build_preview 가 personal 정보원의 scheduled_start 를 갱신하지 않으므로
    # new_item 도 prev 값 13:30Z 유지. 하지만 api_start_seen 은 갱신된다.
    new_item_h = preview.make_item(
        channel_key="arale", state="upcoming", source="personal", now_iso=SNOW,
        video_id="vidX", scheduled_start="2026-09-07T13:30:00Z",  # build_preview 가 안 건드림
        api_start_seen="2026-09-07T14:00:00Z",  # api_start_seen 갱신됨 (60초 이상 차이)
        info_source="personal", info_at="2026-09-07T12:50:00Z"
    )
    out_h = apply_overrides([new_item_h], [prev_item], SNOW)
    # 규칙 6: api_start_seen 이 60초 이상 차이나면 API 승 → scheduled_start 를 api_start_seen 으로
    assert out_h[0]["scheduled_start"] == "2026-09-07T14:00:00Z", out_h[0]
    assert out_h[0]["info_source"] == "api" and out_h[0]["info_at"] == SNOW  # API 승
    print("[OK] apply_overrides  (H: API 변경 60초 초과→API승)")

    # S-I: 이전 api_start_seen 이 None → 처음 관측, override 작동 안 함
    prev_item_i = preview.make_item(
        channel_key="arale", state="announced", source="personal", now_iso="2026-09-07T12:50:00Z",
        video_id="vidY", scheduled_start="2026-09-07T13:30:00Z",
        info_source="personal", info_at="2026-09-07T12:50:00Z",
        api_start_seen=None  # 처음엔 API 관측 전
    )
    new_item_i = preview.make_item(
        channel_key="arale", state="upcoming", source="personal", now_iso=SNOW,
        video_id="vidY", scheduled_start="2026-09-07T13:30:00Z",  # build_preview 가 안 건드림
        api_start_seen="2026-09-07T13:00:00Z",  # 처음 관측됨
        info_source="personal", info_at="2026-09-07T12:50:00Z"
    )
    out_i = apply_overrides([new_item_i], [prev_item_i], SNOW)
    # 규칙 4: api_prev 가 None 이면 그대로 → override 작동 안 함
    assert out_i[0]["scheduled_start"] == "2026-09-07T13:30:00Z", out_i[0]
    assert out_i[0]["info_source"] == "personal"  # info_source 변경 없음
    print("[OK] apply_overrides  (I: 이전 api_start_seen=None→처음관측,override안함)")

    # S-J: info_source=x-relay 도 동일하게 동작 (H 와 같음)
    prev_item_j = preview.make_item(
        channel_key="yuno", state="upcoming", source="x-relay", now_iso="2026-09-07T12:50:00Z",
        video_id="vidZ", scheduled_start="2026-09-07T13:30:00Z",
        info_source="x-relay", info_at="2026-09-07T12:50:00Z",
        api_start_seen="2026-09-07T13:00:00Z"
    )
    new_item_j = preview.make_item(
        channel_key="yuno", state="upcoming", source="x-relay", now_iso=SNOW,
        video_id="vidZ", scheduled_start="2026-09-07T13:30:00Z",  # build_preview 가 안 건드림
        api_start_seen="2026-09-07T14:00:00Z",  # API 변경(60초 이상)
        info_source="x-relay", info_at="2026-09-07T12:50:00Z"
    )
    out_j = apply_overrides([new_item_j], [prev_item_j], SNOW)
    assert out_j[0]["scheduled_start"] == "2026-09-07T14:00:00Z", out_j[0]  # API 값
    assert out_j[0]["info_source"] == "api" and out_j[0]["info_at"] == SNOW  # API 승
    print("[OK] apply_overrides  (J: x-relay도동일(H처럼)→API승)")

    # S-K: info_source=api 아이템은 규칙 2 에서 패스, 손대지 않음
    prev_item_k = preview.make_item(
        channel_key="nonoka", state="upcoming", source="api", now_iso="2026-09-07T12:50:00Z",
        video_id="vidK", scheduled_start="2026-09-07T14:00:00Z",
        info_source="api", info_at="2026-09-07T12:50:00Z",
        api_start_seen="2026-09-07T14:00:00Z"
    )
    new_item_k = preview.make_item(
        channel_key="nonoka", state="upcoming", source="api", now_iso=SNOW,
        video_id="vidK", scheduled_start="2026-09-07T15:00:00Z",
        api_start_seen="2026-09-07T15:00:00Z",  # API 변경
        info_source="api", info_at=SNOW
    )
    out_k = apply_overrides([new_item_k], [prev_item_k], SNOW)
    assert out_k[0]["scheduled_start"] == "2026-09-07T15:00:00Z", out_k[0]  # 그대로 유지
    assert out_k[0]["info_source"] == "api"  # info_source 변경 없음
    print("[OK] apply_overrides  (K: info_source=api→규칙2패스,손대지않음)")

    # ── v3.6 URL 우선 ingest — resolve_url_host / build_item_from_video / merge_video_confirmed ──
    class _FakeVideo:
        def __init__(self, video_id, channel_id, title, live_state,
                     scheduled_start=None, actual_start=None, concurrent_viewers=None,
                     thumbnail="thumb.jpg"):
            self.video_id = video_id
            self.channel_id = channel_id
            self.title = title
            self.thumbnail = thumbnail
            self.live_state = live_state
            self.scheduled_start = scheduled_start
            self.actual_start = actual_start
            self.concurrent_viewers = concurrent_viewers

    CFG2 = {
        "channel_order": ["arale", "yuno", "nonoka", "ritsu", "miyako"],
        "channels": {
            "arale": {"channel_id": "UC_arale"},
            "yuno": {"channel_id": "UC_yuno"},
            "nonoka": {"channel_id": "UC_nonoka"},
            "ritsu": {"channel_id": "UC_ritsu"},
            "miyako": {"channel_id": "UC_miyako"},
            "group": {"channel_id": "UC_group"},
        },
    }

    # 본인 채널 — collab_with 없음
    assert resolve_url_host("UC_nonoka", "nonoka", CFG2) == ("nonoka", None, None)
    # 다른 멤버 채널에서 열린 콜라보 — 그 채널이 host, 작성자가 collab_with
    assert resolve_url_host("UC_nonoka", "arale", CFG2) == ("nonoka", None, ["arale"])
    # 그룹 공식 채널 — v3.1.4 팬아웃과 동일 (channel_order[0] + 나머지 4인)
    assert resolve_url_host("UC_group", "arale", CFG2) == (
        "arale", "group", ["yuno", "nonoka", "ritsu", "miyako"]
    )
    # 우리 채널 아님
    assert resolve_url_host("UC_someone_else", "arale", CFG2) == (None, None, None)
    print("[OK] resolve_url_host  (본인/타 멤버/그룹/외부 4갈래)")

    NOW6 = "2026-09-16T12:00:05Z"

    # 이미 라이브 중인 영상 — state 가 "upcoming" 으로 고정되지 않고 "live" 로 직행
    v_live = _FakeVideo("vidLive", "UC_nonoka", "방송중", "live",
                        scheduled_start="2026-09-16T11:06:58Z",
                        actual_start="2026-09-16T11:07:20Z", concurrent_viewers=627)
    item_live, wake_live = build_item_from_video(
        v_live, channel_key="nonoka", host=None, collab_with=None, now_iso=NOW6
    )
    assert item_live["state"] == "live", item_live
    assert item_live["actual_start"] == "2026-09-16T11:07:20Z"
    assert item_live["concurrent_viewers"] == 627
    assert wake_live is not None                                   # live cadence 재확인 예약됨
    print("[OK] build_item_from_video  (버그리포트 20260916 #1: live 로 직행, upcoming 고정 아님)")

    # 아직 시작 전 — upcoming 유지, precheck 시각으로 wake 예약
    v_future = _FakeVideo("vidFuture", "UC_arale", "다음주 방송", "upcoming",
                          scheduled_start="2026-09-23T05:00:00Z")
    item_future, wake_future = build_item_from_video(
        v_future, channel_key="arale", host=None, collab_with=None, now_iso=NOW6
    )
    assert item_future["state"] == "upcoming", item_future
    assert wake_future is not None
    print("[OK] build_item_from_video  (미래 예정 → upcoming + precheck wake)")

    # scheduled_start 는 지났는데 API 가 아직 upcoming(약간의 랙) → watching 으로 승격
    v_due = _FakeVideo("vidDue", "UC_yuno", "곧 시작", "upcoming",
                       scheduled_start="2026-09-16T11:58:00Z")   # NOW6 보다 2분 전
    item_due, wake_due = build_item_from_video(
        v_due, channel_key="yuno", host=None, collab_with=None, now_iso=NOW6
    )
    assert item_due["state"] == "watching", item_due
    print("[OK] build_item_from_video  (시작시각 도래+API 랙 → watching)")

    # merge_video_confirmed — 신규 append
    items_m, ch_m = merge_video_confirmed([], "vidLive", item_live, NOW6)
    assert ch_m and len(items_m) == 1
    print("[OK] merge_video_confirmed  (신규 append)")

    # merge_video_confirmed — 이미 watching 인 아이템에 뒤늦게 도착한 upcoming 판정은 강등 안 함
    watching_item = dict(item_due)
    stale_upcoming = dict(item_future)
    stale_upcoming["video_id"] = "vidDue"   # 같은 영상, 지연 도착한 재계산이라 가정
    items_m2, ch_m2 = merge_video_confirmed([watching_item], "vidDue", stale_upcoming, NOW6)
    assert items_m2[0]["state"] == "watching", items_m2[0]   # 강등되지 않음
    print("[OK] merge_video_confirmed  (상태 역행 방지)")

    # merge_video_confirmed — 제목 변경 시 title_ko/needs_tl 리셋
    tracked = dict(item_future)
    tracked["title_ko"] = "번역된 제목"
    tracked["needs_tl"] = False
    retitled = dict(item_future)
    retitled["title"] = "제목이 바뀜"
    items_m3, ch_m3 = merge_video_confirmed([tracked], "vidFuture", retitled, NOW6)
    assert items_m3[0]["title"] == "제목이 바뀜"
    assert items_m3[0]["title_ko"] is None and items_m3[0]["needs_tl"] is True
    print("[OK] merge_video_confirmed  (제목 변경 → 재번역 대상)")

    # ── merge_member_live (v3.7.3) — 실측 2026-09-18: arale x-relay 자리표시(12:00Z, video_id 없음,
    #    membership=False)가 있는 채로 12:12:01Z 에 회원 전용 시작 알림이 왔다 ──
    MT = "【🟡メン限】今の鼻事情いつもの気ままあーんど作業？？【 仲町あられ / 夢限大みゅーたいぷ 】"
    NOW_M = "2026-09-18T12:12:01Z"
    holder = preview.make_item(
        channel_key="arale", state="watching", source="x-relay", now_iso="2026-09-18T11:57:15Z",
        scheduled_start="2026-09-18T12:00:00Z", kind="unknown",
    )
    other = preview.make_item(  # 다른 채널·다른 방송 — 건드리면 안 됨
        channel_key="miyako", state="upcoming", source="personal", now_iso="2026-09-18T10:00:00Z",
        scheduled_start="2026-09-19T12:30:00Z", video_id="MNocXlK5P8s", title="생일 배신",
    )
    live_ok = {"channel_key": "arale", "title": MT, "video_id": "HN2xeIVMqWI",
               "url": "https://www.youtube.com/watch?v=HN2xeIVMqWI"}

    it_m, ch_m, md_m = merge_member_live([holder, other], live_ok, NOW_M)
    up = next(i for i in it_m if i["channel_key"] == "arale")
    assert (ch_m, md_m) == (True, "upgraded") and len(it_m) == 2
    assert up["id"] == holder["id"], "자리표시를 제자리 승격(새 항목 안 만듦)"
    assert up["state"] == "live" and up["membership"] is True and up["video_id"] == "HN2xeIVMqWI"
    assert up["url"].endswith("v=HN2xeIVMqWI") and up["title"] == MT and up["needs_tl"] is True
    assert up["actual_start"] == NOW_M and up["expires_at"] == "2026-09-18T17:00:00Z"  # ss+5h
    assert next(i for i in it_m if i["channel_key"] == "miyako") == other
    print("[OK] merge_member_live  (자리표시 제자리 승격 → live·membership·video_id·url, 타 채널 불변)")

    it_m2, ch_m2, md_m2 = merge_member_live(it_m, live_ok, "2026-09-18T12:12:09Z")
    assert (ch_m2, md_m2) == (False, "noop") and it_m2 == it_m
    print("[OK] merge_member_live  (같은 알림 재도착 → noop, 멱등)")

    it_m3, ch_m3, md_m3 = merge_member_live([other], live_ok, NOW_M)
    new = next(i for i in it_m3 if i["channel_key"] == "arale")
    assert (ch_m3, md_m3) == (True, "created") and len(it_m3) == 2
    assert new["state"] == "live" and new["membership"] and new["source"] == "yt-notif"
    assert new["expires_at"] == "2026-09-18T17:12:01Z" and new["video_id"] == "HN2xeIVMqWI"
    print("[OK] merge_member_live  (자리표시 없음 → 새 live 항목 생성, +5h TTL)")

    far = preview.make_item(  # 시각이 ±3h 밖(다른 방송의 자리표시) → 승격 대상 아님
        channel_key="arale", state="announced", source="x-relay", now_iso="2026-09-18T01:00:00Z",
        scheduled_start="2026-09-18T20:00:00Z",
    )
    it_m4, _, md_m4 = merge_member_live([far], live_ok, NOW_M)
    assert md_m4 == "created" and any(i["id"] == far["id"] and i["state"] == "announced" for i in it_m4)
    print("[OK] merge_member_live  (±3h 밖 자리표시는 그대로 두고 새로 생성)")

    fallback = {"channel_key": "arale", "title": MT, "video_id": None,
                "url": "https://www.youtube.com/channel/UCWfF0DB6m_t2CE3KcOOOX7g/streams"}
    it_f, _, md_f = merge_member_live([holder], fallback, NOW_M)
    fb = next(i for i in it_f if i["channel_key"] == "arale")
    assert md_f == "upgraded" and fb["state"] == "live" and fb["video_id"] is None and fb["membership"]
    it_f2, ch_f2, md_f2 = merge_member_live(it_f, fallback, "2026-09-18T12:12:30Z")
    assert (ch_f2, md_f2) == (False, "noop")
    it_f3, ch_f3, md_f3 = merge_member_live(it_f, live_ok, "2026-09-18T12:13:00Z")
    fb3 = next(i for i in it_f3 if i["channel_key"] == "arale")
    assert md_f3 == "updated" and fb3["video_id"] == "HN2xeIVMqWI" and len(it_f3) == 1
    print("[OK] merge_member_live  (조회 실패 폴백: video_id 없이 live → 중복 noop → 이후 video_id 채움)")

    it_v, ch_v, md_v = merge_member_live([dict(up, state="watching", actual_start=None)], live_ok, NOW_M)
    assert md_v == "updated" and it_v[0]["state"] == "live"
    it_e, ch_e, md_e = merge_member_live([dict(up, state="end")], live_ok, NOW_M)
    assert md_e == "noop" and it_e[0]["state"] == "end", "end 는 되돌리지 않음"
    print("[OK] merge_member_live  (같은 video_id: watching→live, end 는 뒷걸음 없음)")

    # ── v3.8.3 본인 채널 합동 게스트 감지 ──
    import json as _json
    from pathlib import Path as _P
    _cfg = _json.loads((_P(__file__).resolve().parents[2] / "config" / "channels.json").read_text(encoding="utf-8"))
    _t = "【#ぷりはとDay1】💖ユノ＆律こらぼ💙アイドル歌枠💙【峰月律/千石ユノ】"
    assert find_guest_members(_cfg, "ritsu", _t) == ["yuno"]                      # 실제 사례
    assert find_guest_members(_cfg, "ritsu", "【雑談】峰月律の朝活") == []          # 본인만 → 없음
    assert find_guest_members(_cfg, "arale", "仲町あられ×千石ユノ×宮永ののか") == ["yuno", "nonoka"]
    assert find_guest_members(_cfg, "ritsu", "ユノ＆律こらぼ") == []                # 별칭 단독은 안 봄(오탐 방지)
    print("[OK] find_guest_members  (정식 표기만, 호스트 제외, channel_order 순)")

    _prev = [{"id": "pv1", "channel_key": "ritsu", "video_id": "V1", "state": "live",
              "collab_with": None, "kind": None, "title": "t", "thumbnail": None, "url": "u"}]
    _new = dict(_prev[0], collab_with=["yuno"], kind="collab", state="upcoming")
    _out, _ch = merge_video_confirmed(_prev, "V1", _new, "2026-09-21T13:00:00Z")
    assert _ch and _out[0]["collab_with"] == ["yuno"] and _out[0]["kind"] == "collab" and _out[0]["state"] == "live"
    _out2, _ = merge_video_confirmed(_out, "V1", dict(_new, collab_with=None), "2026-09-21T13:01:00Z")
    assert _out2[0]["collab_with"] == ["yuno"], "재-ingest 가 기존 collab_with 를 지우면 안 됨"
    print("[OK] merge_video_confirmed  (collab_with 추가만, 기존 값 보존)")
    # (v4.11.21) 외부 채널 영상 — 리츠 글로 먼저 생긴 항목에 유노 글이 같은 영상으로 오면 유노가 합동으로 붙는다(2026-11-25 파루카NEWS)
    _ext = [{"id": "pv2", "channel_key": "ritsu", "video_id": "VX", "state": "upcoming", "collab_with": None, "kind": None}]
    _o3, _ = merge_video_confirmed(_ext, "VX", dict(_ext[0], channel_key="yuno"), "2026-11-25T09:45:46Z")
    assert _o3[0]["channel_key"] == "ritsu" and _o3[0]["collab_with"] == ["yuno"] and _o3[0]["kind"] == "collab", _o3
    _o4, _ch4 = merge_video_confirmed(_o3, "VX", dict(_ext[0], channel_key="ritsu"), "2026-11-25T09:50:00Z")
    assert _o4[0]["collab_with"] == ["yuno"], "호스트 본인 재-ingest 는 참여자를 바꾸지 않는다"
    print("[OK] merge_video_confirmed  (같은 외부 영상을 다른 멤버가 올리면 합동)")

    # find_active_item (v3.8.7) — 방송 취소/변경 LLM 판정 대상 찾기
    _items_fa = [
        {"id": "a1", "channel_key": "nonoka", "state": "watching",
         "scheduled_start": "2026-09-22T11:30:00Z"},
        {"id": "a2", "channel_key": "nonoka", "state": "announced",
         "scheduled_start": "2026-09-23T14:00:00Z"},
        {"id": "a3", "channel_key": "nonoka", "state": "end",
         "scheduled_start": "2026-09-21T10:00:00Z"},
        {"id": "a4", "channel_key": "yuno", "state": "upcoming",
         "collab_with": ["nonoka"], "scheduled_start": "2026-09-22T05:00:00Z"},
    ]
    assert find_active_item(_items_fa, "nonoka")["id"] == "a1", "가장 이른 활성 항목 선택(게스트인 a4·end인 a3 제외)"
    assert find_active_item(_items_fa, "yuno")["id"] == "a4", "본인이 호스트인 항목은 정상 매칭"
    assert find_active_item(_items_fa, "ritsu") is None, "channel_key 일치 없으면 None"
    assert find_active_item([], "nonoka") is None
    print("[OK] find_active_item  (호스트 소유 미종료 항목 중 가장 이른 것, 게스트/end 제외)")

    # (v4.7.2) 자동 수정 권한 auto_edit — 시각을 고치는 세 경로(트윗 upsert · 트윗 속 YouTube 확정 · API 실제 변화)가 권한대로 갈린다
    _AE_NOW = "2026-10-23T19:00:00Z"
    def _ae(**kw):
        d = {"id": "pvAE", "channel_key": "ritsu", "state": "upcoming", "source": "personal", "video_id": "VAE",
             "url": "https://www.youtube.com/watch?v=VAE", "scheduled_start": "2026-10-24T12:00:00Z",
             "info_source": "personal", "info_at": "2026-10-23T09:00:00Z", "title": "t", "thumbnail": "th",
             "time_tbd": False, "collab_with": None, "kind": None, "api_start_seen": "2026-10-24T12:00:00Z"}
        d.update(kw)
        return d
    _inc_tw = {"channel_key": "ritsu", "video_id": "VAE", "url": None, "scheduled_start": "2026-10-24T14:30:00Z",
               "time_tbd": False, "info_at": "2026-10-23T18:30:00Z", "info_source": "personal", "state": "announced",
               "source": "personal"}
    # merge_personal_schedule — 트윗 시각 upsert 는 X&YT 만
    _o, _ = merge_personal_schedule([_ae()], _inc_tw, _AE_NOW)
    assert _o[0]["scheduled_start"] == "2026-10-24T14:30:00Z", "기본(X&YT) 트윗 upsert 가 시각을 안 고침"
    _o, _ = merge_personal_schedule([_ae(auto_edit="yt")], _inc_tw, _AE_NOW)
    assert _o[0]["scheduled_start"] == "2026-10-24T12:00:00Z", "YT 권한인데 트윗이 시각을 고침"
    _o, _ = merge_personal_schedule([_ae(auto_edit="manual")], _inc_tw, _AE_NOW)
    assert _o[0]["scheduled_start"] == "2026-10-24T12:00:00Z", "수동 권한인데 트윗이 시각을 고침"
    print("[OK] merge_personal_schedule  (auto_edit: X&YT 만 트윗 시각 갱신, YT · 수동은 유지)")

    # merge_video_confirmed — 트윗 속 YouTube URL 확정 시각 덮기: 기본·YT 는 API 로, 수동·manual 출처는 유지
    _vnew = {"title": "t", "thumbnail": "th", "url": "u", "api_start_seen": "2026-10-24T14:30:00Z",
             "scheduled_start": "2026-10-24T14:30:00Z", "state": "upcoming", "collab_with": None}
    _o, _ = merge_video_confirmed([_ae()], "VAE", _vnew, _AE_NOW)
    assert _o[0]["scheduled_start"] == "2026-10-24T14:30:00Z", "기본 personal 은 API 확정 시각으로 덮어야 함"
    _o, _ = merge_video_confirmed([_ae(auto_edit="yt")], "VAE", _vnew, _AE_NOW)
    assert _o[0]["scheduled_start"] == "2026-10-24T14:30:00Z", "YT 권한은 API 확정 시각을 따라야 함"
    _o, _ = merge_video_confirmed([_ae(auto_edit="manual")], "VAE", _vnew, _AE_NOW)
    assert _o[0]["scheduled_start"] == "2026-10-24T12:00:00Z", "수동 권한인데 API 가 덮음"
    # manual 출처 — YouTube 예약 시각이 실제로 바뀌었으면(12:00→14:30) API 승, 그대로면 운영자 시각 유지
    _o, _ = merge_video_confirmed([_ae(info_source="manual")], "VAE", _vnew, _AE_NOW)
    assert _o[0]["scheduled_start"] == "2026-10-24T14:30:00Z" and _o[0]["info_source"] == "api", _o[0]
    _vsame = dict(_vnew, api_start_seen="2026-10-24T12:00:00Z", scheduled_start="2026-10-24T12:00:00Z")
    _o, _ = merge_video_confirmed([_ae(info_source="manual", scheduled_start="2026-10-24T14:30:00Z")], "VAE", _vsame, _AE_NOW)
    assert _o[0]["scheduled_start"] == "2026-10-24T14:30:00Z", "manual 출처 · API 불변인데 옛 시각으로 덮음"
    # 리츠 10-23 모양 — 트윗(LLM)이 23:30 으로 옮긴 personal 항목에, 같은 영상 URL 을 담은 다음 트윗이 옛 예약(21:00) 그대로 옴 → 유지
    _o, _ = merge_video_confirmed([_ae(scheduled_start="2026-10-24T14:30:00Z")], "VAE", _vsame, _AE_NOW)
    assert _o[0]["scheduled_start"] == "2026-10-24T14:30:00Z" and _o[0]["info_source"] == "personal", _o[0]
    # personal 인데 API 를 처음 보는 경우(api_start_seen 없음) — 지금처럼 API 확정 시각
    _o, _ = merge_video_confirmed([_ae(api_start_seen=None, scheduled_start="2026-10-24T13:00:00Z")], "VAE", _vsame, _AE_NOW)
    assert _o[0]["scheduled_start"] == "2026-10-24T12:00:00Z", "personal 첫 API 관측인데 API 시각을 안 씀"
    print("[OK] merge_video_confirmed  (수동 권한 유지 · manual/personal 출처는 YouTube 예약 시각이 실제로 바뀔 때만 API)")

    # apply_overrides — manual 출처 · manual 권한 (API 실제 변화 반영 여부)
    _prev_m = preview.make_item(channel_key="ritsu", state="upcoming", source="manual", now_iso=_AE_NOW,
                                video_id="VM", scheduled_start="2026-10-24T14:30:00Z",
                                info_source="manual", info_at="2026-10-23T18:00:00Z",
                                api_start_seen="2026-10-24T12:00:00Z")
    # (a) manual 출처, API 값 그대로 → 운영자 시각 유지
    _nm = dict(_prev_m, api_start_seen="2026-10-24T12:00:00Z")
    assert apply_overrides([_nm], [_prev_m], _AE_NOW)[0]["scheduled_start"] == "2026-10-24T14:30:00Z", "manual 출처 · API 불변인데 시각 바뀜"
    # (b) manual 출처, API 가 60초 넘게 바뀜 → API 승 (info_source=api)
    _nm2 = dict(_prev_m, api_start_seen="2026-10-24T13:00:00Z")
    _ob = apply_overrides([_nm2], [_prev_m], _AE_NOW)[0]
    assert _ob["scheduled_start"] == "2026-10-24T13:00:00Z" and _ob["info_source"] == "api", _ob
    # (c) 출처는 보호 대상(manual)인데 권한이 manual 이면 API 가 바뀌어도 유지 (규칙 2-b)
    _pm = dict(_prev_m, auto_edit="manual")
    _nm3 = dict(_pm, scheduled_start="2026-10-24T14:30:00Z", api_start_seen="2026-10-24T13:00:00Z")
    _oc = apply_overrides([_nm3], [_pm], _AE_NOW)[0]
    assert _oc["scheduled_start"] == "2026-10-24T14:30:00Z" and _oc["info_source"] == "manual", _oc
    # (d) personal 출처 · 기본 권한이면 기존 H 와 같이 API 승 (규칙 2 집합 변경의 회귀 확인)
    _pp = _ae(api_start_seen="2026-10-24T12:00:00Z")
    _np = dict(_pp, scheduled_start="2026-10-24T14:30:00Z", api_start_seen="2026-10-24T13:00:00Z")
    _od = apply_overrides([_np], [_pp], _AE_NOW)[0]
    assert _od["scheduled_start"] == "2026-10-24T13:00:00Z" and _od["info_source"] == "api", _od
    print("[OK] apply_overrides  (manual 출처 · manual 권한은 API 불변 시 유지 · 변화 시 API 승 / 권한 manual 은 변화해도 유지 / personal 회귀 없음)")

    # (누락 보충) 빠진 트윗 고르기 — 본인 · 리트윗 아님 · 자기 답글은 포함 · 48h · 아는 id · 방금 받은 글 제외 · 오래된 순 · 상한
    _G_NOW = "2026-10-24T04:45:00Z"       # (새 규칙: 일반 글 7분 뒤부터 — 13:34 글이 후보가 되려면 13:41 KST 이후)
    _st = [
        {"id": "2113852162069635159", "author": "nonoka_yumemita", "repost": False, "reply_to": None},              # 13:36 방금 받은 글
        {"id": "2113851579740963041", "author": "nonoka_yumemita", "repost": False, "reply_to": None},              # 13:34:24 한글 글
        {"id": "2113851584719561114", "author": "nonoka_yumemita", "repost": False, "reply_to": "nonoka_yumemita"}, # 13:34:25 자기 답글
        {"id": "2113847683337347370", "author": "nonoka_yumemita", "repost": False, "reply_to": None},              # 13:18 이미 받음
        {"id": "2113589627122761929", "author": "bdp_yumemita", "repost": True, "reply_to": None},                 # 공식 글 리트윗
        {"id": "2113600000000000000", "author": "nonoka_yumemita", "repost": False, "reply_to": "some_fan"},       # 팬에게 단 답글
        {"id": "2112000000000000000", "author": "nonoka_yumemita", "repost": False, "reply_to": None},              # 48h 넘음
    ]
    _g = gap_candidates(_st, "@nonoka_yumemita", {"2113847683337347370"}, _G_NOW, exclude="2113852162069635159")
    assert [x["id"] for x in _g] == ["2113851579740963041", "2113851584719561114"], _g
    assert gap_candidates(None, "nonoka_yumemita", set(), _G_NOW) == [] and gap_candidates(_st, "nonoka_yumemita", set(), "bad") == []
    print("[OK] gap_candidates  (본인 · 리트윗 제외 · 자기 답글 포함 · 남에게 단 답글 제외 · 48h · 아는 id · 오래된 순)")

    # ── (상시 조사 · 자기 답글, 명세 §4-1 ④ · §3 · V1-B 3~6) ──────────────────
    def _sid_at(iso):                       # 게시 시각 → Snowflake id (시각 → (ms - epoch) << 22)
        ms = int(datetime.fromisoformat(iso.replace("Z", "+00:00")).timestamp() * 1000)
        return str((ms - _TW_EPOCH_MS) << 22)
    import copy
    _NOW = "2026-10-27T03:00:00Z"
    # _at(m) = 지금부터 m분 전에 게시된 글의 id
    _at = lambda m: _sid_at((datetime.fromisoformat(_NOW.replace("Z", "+00:00")) - timedelta(minutes=m))
                            .strftime("%Y-%m-%dT%H:%M:%SZ"))
    _row3 = lambda sid, rt=None: {"id": sid, "text": "t", "author": "ritsu_yumemita", "repost": False, "reply_to": rt}
    # (3) 일반 글 6분 = 제외 · 7분 · 9분 = 후보 · 자기 답글 0분 = 후보 (오래된 순 = id 오름차순)
    _c3 = gap_candidates([_row3(_at(6)), _row3(_at(7)), _row3(_at(9)), _row3(_at(0), "ritsu_yumemita")],
                         "ritsu_yumemita", set(), _NOW)
    assert [x["id"] for x in _c3] == [_at(9), _at(7), _at(0)], [x["id"] for x in _c3]
    print("  V1-B 3: 일반 글 6분 제외 · 7분 · 9분 후보 · 자기 답글 0분 후보")
    # (4) 후보 5건 → 상한 없이 5건, 오래된 것부터
    _five = [_row3(_at(m)) for m in (30, 25, 20, 15, 10)]
    _c4 = gap_candidates(_five, "ritsu_yumemita", set(), _NOW)
    assert [x["id"] for x in _c4] == [_at(m) for m in (30, 25, 20, 15, 10)], "상한 없이 오래된 순"
    print("  V1-B 4: 후보 5건 전부 · 오래된 순")
    # (5) 원글 48h 넘은 자기 답글 = 후보 · 48h 넘은 일반 글 · 리트윗 · 남에게 단 답글 · 아는 id 제외
    # 자기 답글은 답글 자체의 게시 시각으로 48h 를 본다 — 원글이 48h 넘었어도(목록엔 원글 시각이 없다) 답글이 최근이면 후보
    _c5 = gap_candidates([_row3(_at(60 * 20), "ritsu_yumemita"), _row3(_at(60 * 50)),
                          dict(_row3(_at(20)), repost=True), _row3(_at(20), "some_fan"),
                          _row3(_at(20))], "ritsu_yumemita", {_at(20)}, _NOW)
    assert [x["id"] for x in _c5] == [_at(60 * 20)] and _c5[0].get("reply_to") == "ritsu_yumemita", _c5
    print("  V1-B 5: 자기 답글(원글 48h 넘어도 답글이 48h 안이면) 후보 · 48h 넘은 일반 글 · 리트윗 · 남에게 단 답글 · 아는 id 제외")

    # (V1-B 6 · D12) 글타래 수명 — 글타래 모든 글 = max(지금 값, 가장 늦은 글 게시 + 48h)
    _TN = "2026-10-01T02:00:00Z"
    _r = lambda i, p, posted, exp, rt=None: {"channel_key": "ritsu", "id": i, "text": "t", "posted_at": posted,
                                             "expires_at": exp, "reply_to_id": rt}
    _pt = {"tweets": {"ritsu": [_r("1", None, "2026-10-01T01:00:00Z", "2026-10-03T01:00:00Z")]}}
    _ans, _, _ch, _md = merge_thread(_pt, _r("2", None, "2026-10-01T01:05:00Z", "2026-10-03T01:05:00Z", "1"), _TN)
    _exp = {m["id"]: m["expires_at"] for m in _ans["tweets"]["ritsu"]}
    assert _exp == {"1": "2026-10-03T01:05:00Z", "2": "2026-10-03T01:05:00Z"}, _exp
    _ans2, _, _, _ = merge_thread(_pt, _r("2", None, "2026-10-04T03:00:00Z", "2026-10-06T03:00:00Z", "1"), _TN)
    assert {m["id"]: m["expires_at"] for m in _ans2["tweets"]["ritsu"]} == {"1": "2026-10-06T03:00:00Z", "2": "2026-10-06T03:00:00Z"}
    _chain = {"tweets": {"ritsu": [_r("1", None, "2026-10-01T01:00:00Z", "2026-10-03T01:00:00Z"),
                                   _r("2", None, "2026-10-01T01:05:00Z", "2026-10-03T01:05:00Z", "1")]}}
    _ans3, _, _, _ = merge_thread(_chain, _r("3", None, "2026-10-05T00:00:00Z", "2026-10-07T00:00:00Z", "2"), _TN)
    assert {m["id"]: m["expires_at"] for m in _ans3["tweets"]["ritsu"]} == {m: "2026-10-07T00:00:00Z" for m in ("1", "2", "3")}
    _solo = merge_thread(_pt, _r("9", None, "2026-10-01T05:00:00Z", "2026-10-03T05:00:00Z"), _TN)[0]
    assert {m["id"]: m["expires_at"] for m in _solo["tweets"]["ritsu"]}["9"] == "2026-10-03T05:00:00Z"   # 답글 없음 = 게시 + 48h
    assert {m["id"]: m["expires_at"] for m in _solo["tweets"]["ritsu"]}["1"] == "2026-10-03T01:00:00Z"
    _pt_before = copy.deepcopy(_pt)
    merge_thread(_pt, _r("2", None, "2026-10-04T03:00:00Z", "2026-10-06T03:00:00Z", "1"), _TN)
    assert _pt == _pt_before, "입력 prev 는 고치지 않는다"
    print("  V1-B 6: 답글 10-01 10:05 → 둘 다 10-03 10:05 · 답글 10-04 12:00(KST) → 둘 다 10-06 · 사슬 3단 셋 다 · 답글 없음 = 게시 + 48h · 입력 불변")
    # 같은 입력을 두 번 넣어도 같은 결과(결정적) · parse 가 reply_to_id 를 싣는다
    _pa = parse("返信です", title="x", tag="tweet-2113851584719561114", channel_key="ritsu",
                now_iso=_NOW, handle="ritsu_yumemita", reply_to_id="2113851579740963041")
    assert _pa["reply_to_id"] == "2113851579740963041"
    assert parse("일반", title="x", tag="tweet-2113851584719561114", channel_key="ritsu", now_iso=_NOW)["reply_to_id"] is None
    print("[OK] 자기 답글 · 글타래 수명(D12) · 상시 조사 후보 규칙(7분 · 자기 답글 즉시 · 상한 없음 · 48h)")

    # v5.0.0 인스타 라이브 — 실제 원문(반각 가나 「ｲﾝｽﾀﾗｰｲﾌﾞ」) · URL 뺀 판 · 키워드 판정
    _IG_RAW = "本日23:00〜✨️\nちょとだけはなす！ｲﾝｽﾀﾗｰｲﾌﾞ✨️\n\nhttps://www.instagram.com/arale_yumemita"
    _IG_NOURL = _IG_RAW.split("\n\nhttps")[0]
    assert is_ig_live_text(_IG_RAW) and is_ig_live_text(_IG_NOURL)
    assert is_ig_live_text("インスタLIVE やります") and is_ig_live_text("インライ") and not is_ig_live_text("ふつうの雑談")
    _INOW = "2026-11-28T13:00:00Z"   # KST 22:00
    _ig_item = parse_schedule(_IG_RAW, channel_key="arale", tag="tweet-2126667226321399996", now_iso=_INOW)
    assert _ig_item and _ig_item["platform"] == "instagram" and _ig_item["search_checked"] is True, _ig_item
    assert _ig_item["url"] == "https://www.instagram.com/arale_yumemita" and _ig_item["video_id"] is None
    assert _ig_item["scheduled_start"] == "2026-11-28T14:00:00Z" and _ig_item["state"] == "announced", _ig_item
    _ig_nourl = parse_schedule(_IG_NOURL, channel_key="arale", tag=None, now_iso=_INOW, handle="arale_yumemita")
    assert _ig_nourl and _ig_nourl["platform"] == "instagram" and _ig_nourl["url"] is None, _ig_nourl   # 호출부가 handle 로 채운다
    _yt_plain = parse_schedule("本日20時から配信！", channel_key="arale", tag=None, now_iso=_INOW, handle="arale_yumemita")
    assert _yt_plain and "platform" not in _yt_plain and "search_checked" not in _yt_plain
    print("  is_ig_live_text · 원문(URL 있음/없음) → platform=instagram · 시각 14:00Z · YouTube 항목 모양 불변")

    _CFG_IG = {"channels": {"arale": {"instagram": {"handle": "arale_yumemita"}},
                            "yuno": {"instagram": {"handle": "yuno_yumemita"}}, "group": {}}}
    assert parse_ig_notif("arale_yumemita", "arale_yumemita さんがライブ動画を開始しました", _CFG_IG) == "arale"
    assert parse_ig_notif("Instagram", "yuno_yumemita is live now", _CFG_IG) == "yuno"
    assert parse_ig_notif("arale_yumemita", "新しい投稿があります", _CFG_IG) is None   # 게시물 알림 = 시작 문구 없음
    assert parse_ig_notif("someone", "ライブ動画を開始", _CFG_IG) is None              # 멤버 아님
    print("  parse_ig_notif: 멤버 handle + 시작 문구 → channel_key · 게시물 · 비멤버 → None")

    _ann = preview.make_item(channel_key="arale", state="announced", source="personal", now_iso=_INOW,
                             platform="instagram", search_checked=True, ig_miss=0,
                             url="https://www.instagram.com/arale_yumemita", scheduled_start="2026-11-28T14:00:00Z")
    _ytv = preview.make_item(channel_key="arale", state="announced", source="personal", now_iso=_INOW,
                             video_id="vidYT0000001", scheduled_start="2026-11-28T14:00:00Z")
    _oth = preview.make_item(channel_key="yuno", state="announced", source="personal", now_iso=_INOW,
                             platform="instagram", search_checked=True, ig_miss=0, scheduled_start="2026-11-28T14:00:00Z")
    _base = [_ann, _ytv, _oth]
    _snap = copy.deepcopy(_base)
    _it, _c = merge_ig_live(_base, "arale", "start", "2026-11-28T14:05:00Z", "2026-11-28T14:05:00Z", via="ig_notif")
    assert _c and _base == _snap, "입력 불변"
    _by = {i["id"]: i for i in _it}
    assert _by[_ann["id"]]["state"] == "live" and _by[_ann["id"]]["actual_start"] == "2026-11-28T14:05:00Z", _by[_ann["id"]]
    assert _by[_ann["id"]]["expires_at"] == "2026-11-28T18:35:00Z" and _by[_ann["id"]]["ig_miss"] == 0
    assert _by[_ytv["id"]] == _ytv and _by[_oth["id"]] == _oth, "YouTube · 다른 멤버 항목은 안 건드림"
    _it2, _c2 = merge_ig_live(_it, "arale", "start", "2026-11-28T14:07:00Z", "2026-11-28T14:07:00Z")
    assert not _c2 and _it2 == _it, "start 두 번째는 멱등(변화 없음)"
    _m1, _c = merge_ig_live(_it, "arale", "miss", "2026-11-28T15:00:00Z", "2026-11-28T15:00:00Z")
    _l1 = {i["id"]: i for i in _m1}[_ann["id"]]
    assert _c and _l1["state"] == "live" and _l1["ig_miss"] == 1, _l1
    _m2, _c = merge_ig_live(_m1, "arale", "miss", "2026-11-28T15:10:00Z", "2026-11-28T15:10:00Z")
    _l2 = {i["id"]: i for i in _m2}[_ann["id"]]
    assert _c and _l2["state"] == "end" and _l2["ig_miss"] == 2 and _l2["actual_end"] == "2026-11-28T15:10:00Z", _l2
    assert merge_ig_live(_m2, "arale", "miss", "2026-11-28T15:20:00Z", "2026-11-28T15:20:00Z")[1] is False
    _rv, _c = merge_ig_live(_m2, "arale", "start", "2026-11-28T14:05:00Z", "2026-11-28T15:12:00Z")
    _lr = {i["id"]: i for i in _rv}[_ann["id"]]
    assert _c and len(_rv) == len(_m2) and _lr["state"] == "live" and _lr["ig_miss"] == 0 and not _lr.get("actual_end"), _lr
    _new, _c = merge_ig_live([_ytv], "ritsu", "start", "2026-11-28T16:00:00Z", "2026-11-28T16:00:00Z",
                             via="ig_check", url="https://www.instagram.com/ritsu_yumemita")
    _ng = [i for i in _new if i.get("platform") == "instagram"]
    assert _c and len(_ng) == 1 and _ng[0]["channel_key"] == "ritsu" and _ng[0]["state"] == "live", _ng
    assert _ng[0]["source"] == "ig-check" and _ng[0]["video_id"] is None and _ng[0]["expires_at"] == "2026-11-28T20:30:00Z"
    print("  merge_ig_live: 예고→start→live · start 멱등 · miss 1회 유지 · miss 2회 end · 없으면 새 항목 · YouTube 불변")

    # 플랫폼이 다르면 시각이 가까워도 다른 방송 — 개인 예고 머지(match_item) · YouTube 회원 라이브 알림(merge_member_live 3단계)
    _yt45 = dict(_ytv, video_id=None, id="pvYT45", scheduled_start="2026-11-28T14:10:00Z")
    assert preview.match_item([_yt45], _ann) is None and preview.match_item([_ann], _yt45) is None
    _ml, _c, _md = merge_member_live([_ann], {"channel_key": "arale", "title": "t", "video_id": None, "url": "u"},
                                     "2026-11-28T14:05:00Z")
    assert _md == "created" and {i["id"]: i for i in _ml}[_ann["id"]]["state"] == "announced", _md
    print("  플랫폼 간 합치기 없음 · end 뒤 start 는 같은 카드를 되살림")
    print("[OK] v5.0.0 인스타 라이브 — 판정 · 알림 파서 · 시작 · 방송 없음 머지")

    print("\nSUCCESS: xtweet self-test 통과")
