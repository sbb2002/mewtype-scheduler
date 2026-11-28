# 인스타 라이브 예고 · 시작 · 종료 감지 — 구현 명세 (v5.0.0 예정, 브랜치 `feat/insta-live`)

작성 2026-11-29. 계기: 2026-11-28 22:19 KST 아라레 트윗 「本日23:00〜✨️ ちょとだけはなす！ｲﾝｽﾀﾗｰｲﾌﾞ✨️ https://www.instagram.com/arale_yumemita」
(tweet `2126667226321399996`)가 보드 카드가 아니라 **소식판**(`notices.json`, 분류 broadcast)에만 올라갔다.

용어(새로 씀 — `docs/TERMINOLOGY.md` 에도 올린다)
- **인스타 예고*** = 보드에 올라가는 Instagram 라이브 방송 카드(preview 항목, `platform: "instagram"`).
- **인스타 확인*** = 접수 서비스가 Instagram 비공식 API 로 「그 멤버가 지금 라이브 중인가」를 묻는 것.
- **인스타 세션*** = 인스타 확인에 쓰는 전용 Instagram 계정의 로그인 쿠키(Secret `IG_SESSION_JSON`).
- **인스타 알림*** = 운영자 폰의 Instagram 앱 푸시 알림(「○○ 님이 라이브 방송을 시작했습니다」 류). Automate 가 `/ingest` 로 중계(`source=ig`).

---

## 0. 원인 (현재 코드, 확인함)

1. 개인 트윗 → `_maybe_personal_tweet` → `_maybe_personal_schedule` (`telegram_app.py`).
2. 본문에 YouTube 가 아닌 완결 URL(instagram.com)이 있으면 `_maybe_nonyt_url_notice` 가 **소식 경로로 보낸다** (v3.6 의도: preview 는 YouTube 만 추적 가능).
3. URL 이 없었어도 `xtweet.parse_schedule` 의 키워드 게이트 `_SCHED_KW_RE`(配信|生配信|…|枠)에 「インスタライブ」가 없어 후보가 안 됐고,
   LLM `announces_own_broadcast` 프롬프트는 「다른 플랫폼이 적힌 방송」을 false 로 지시한다.
4. 부수 버그: 이 소식의 `src_handle` 이 `@BDP_yumemita` 로 저장됨 — `xnotice._src_handle(t, title)` 에 title 이 안 넘어와 공식 계정으로 폴백.

## 1. 목표 동작

| 단계 | 신호 | 결과 |
|---|---|---|
| 예고 | 멤버 개인 트윗이 인스타 라이브를 예고 (instagram.com URL **또는** インスタライブ/インスタLIVE/インライ 키워드) + 날짜·시각 | 그 멤버 레인에 **인스타 예고** 카드(`state: announced`, `platform: instagram`, `url` = 인스타 프로필) |
| 시작 | ① 인스타 알림(`source=ig`) ② 인스타 확인이 방송 발견 | 카드 `live` (`actual_start` 채움). 예고가 없었으면 새 카드를 `live` 로 만든다 |
| 종료 | 인스타 확인이 **2회 연속** 방송 없음(또는 `broadcast_status` ∈ stopped·hard_stop) | 카드 `end` (`ended_at`) → 기존 규칙 8 로 30분 뒤 out |
| 안전망 | 인스타 세션 없음·만료·API 오류 | 예고는 시작+1시간까지 live 안 되면 out(기존 규칙 12) · live 는 `actual_start + 4h` 에 end(Instagram 라이브 최대 길이 4시간) |

트윗 시작 감지와 인스타 알림 시작 감지는 **같은 카드로 합쳐진다**(같은 멤버 · `platform: instagram` · 예정 시각 ±3h 안 announced/watching/live).

## 2. 데이터 계약 변경 (`docs/SPEC.md` 계약 A 에 반영)

preview 항목에 필드 추가(없으면 기존과 같음 = YouTube):
- `platform`: `"instagram"` | 없음(null). 인스타 예고만 `"instagram"`.
- 인스타 예고는 `video_id: null`, `thumbnail: null`, `search_checked: true`(시작+2분 YouTube `search.list` 를 하지 않게 — 기존 FSM 규칙 11 재사용), `kind` 는 기존 `_kind_of` 결과.
- `ig_miss`: 정수, 인스타 확인에서 「방송 없음」 연속 횟수(live 상태에서만 의미). 기본 0.

`config/channels.json` 멤버 항목에 선택 필드 `instagram`:
```json
"arale": { ..., "instagram": { "handle": "arale_yumemita", "user_id": null } }
```
- `user_id` 는 0단계 실험(§7)에서 `scripts/ig_probe.py` 로 알아내 채운다. null 이면 그 멤버는 인스타 확인을 하지 않는다(예고 · 알림 시작은 됨).
- 다른 4명의 인스타 계정은 **확인 필요** — 운영자가 알려주면 같은 방식으로 추가.

ops 브랜치(`storage.OPS_PATHS` 에 추가) `ig_state.json`:
```json
{ "last_check_at": "…Z", "session_bad_since": null | "…Z", "session_bad_dm_at": null | "…Z" }
```

## 3. 백엔드 변경

### 3-1. `src/backend/igapi.py` (신규, 순수 파서 + 얇은 HTTP)
- 상수: `STORY_URL = "https://i.instagram.com/api/v1/feed/user/{uid}/story/"`, `APP_ID = "936619743392459"`, `UA` = Instagram Android UA 문자열. **미검증 — 0단계에서 실측 후 확정**(바뀌면 이 상수만 고친다).
- `load_session() -> dict | None`: env `IG_SESSION_JSON`(JSON: `sessionid`, `csrftoken`, `ds_user_id`) 파싱. 없거나 깨졌으면 None.
- `fetch_story(uid, session, *, timeout=10) -> tuple[str, dict | None]`: `requests.get` 1회. 반환 `("ok", json)` · `("auth", None)`(401/403, 또는 응답에 `login_required`·`checkpoint_required`) · `("error", None)`(그 밖 — 네트워크, 5xx, 429, JSON 아님).
- `parse_broadcast(js) -> dict | None` (**순수**): `js.get("broadcast")`(없으면 `js.get("broadcasts")` 첫 항목)이 있고 `broadcast_status` 가 `active`(또는 없음)면 `{"id", "status", "published_at"(UTC ISO, `published_time` 초 → ISO), "viewer_count"}`. `stopped`·`hard_stop`·`interrupted`, 또는 broadcast 없음 → None.
  - `interrupted` 는 의미가 문서에 없어 **방송 없음과 같게** 본다(연속 2회 규칙이 일시 끊김을 흡수).
- self-test(`python -m src.backend.igapi`): parse_broadcast 의 active / stopped / 없음 / broadcasts 배열 / published_time 변환 / 깨진 입력.

### 3-2. 개인 트윗 경로 (`telegram_app._maybe_personal_schedule`)
- `_maybe_url_confirmed_schedule`(YouTube) 뒤, `_maybe_nonyt_url_notice` **앞에** 인스타 판정:
  `xtweet.is_ig_live_text(raw)` 가 참이면 → `_maybe_nonyt_url_notice` 를 건너뛰고 기존 텍스트 예고 경로(parse_schedule → time_tbd 거름 → LLM `announces_own_broadcast`)로 간다.
- `xtweet.is_ig_live_text(t)` (순수, 신규): `unicodedata.normalize("NFKC", t)` 후 `instagram\.com/` URL **또는** `インスタ\s*(?:ラー?イブ|LIVE)|インライ|Instagram\s*LIVE|instalive` (IGNORECASE).
  주의(확인함): `xrelay.normalize` 는 반각 가나를 바꾸지 **않는다**(「ｲﾝｽﾀﾗｰｲﾌﾞ」 그대로) — 그래서 이 함수가 직접 NFKC 한다. NFKC 결과는 장음이 섞인 「インスタラーイブ」 라서 `ラー?イブ` 로 받는다.
  실제 원문 「本日23:00〜✨️\nちょとだけはなす！ｲﾝｽﾀﾗｰｲﾌﾞ✨️\n\nhttps://www.instagram.com/arale_yumemita」 을 self-test 에 그대로 넣고, URL 을 뺀 판도 참이어야 한다.
  `parse_schedule` 의 키워드 게이트도 같은 NFKC 판정(`is_ig_live_text`)으로 통과시킨다(`_SCHED_KW_RE` 는 normalize 된 문자열을 보므로 반각 원문엔 안 걸린다).
- `xtweet.parse_schedule`: `_SCHED_KW_RE` 에 인스타 키워드를 더하고, `is_ig_live_text` 가 참이면 반환 항목에 `platform="instagram"`, `url` = 본문의 instagram.com URL(없으면 channels.json `instagram.handle` 로 `https://www.instagram.com/<handle>`; 그것도 없으면 None), `search_checked=True`.
  `parse_schedule` 은 channels 설정을 모르므로 handle 폴백은 호출부(`_maybe_personal_schedule`)에서 채운다.
- LLM 프롬프트(`llm.announces_own_broadcast`) — 「다른 플랫폼이 적힌 방송 → false」 목록에서 **Instagram 은 예외**로 한 줄 추가:
  「Instagram 라이브(インスタライブ · インスタLIVE · インライ)는 작성자 본인 방송으로 보고 true.」 self-test 시나리오 8c 옆에 인스타 예고 1건(가짜 LLM) 추가.
- `preview.make_item` 은 `**fields` 의 `platform` · `search_checked` · `ig_miss` 를 그대로 넣어야 한다(지금은 정해진 키만 복사 — 세 키 추가).
- 같은 트윗이 소식판에 중복으로 올라가지 않는다(인스타 판정이면 소식 경로를 안 탄다).

### 3-3. 인스타 알림 경로 (`/ingest`, `source=ig`)
- `_ingest_impl`: `source == "yt"` 분기 옆에 `source == "ig"` → `_handle_ig_relay(payload)`.
- 본문 키: `title`(nx android.title), `text`(android.text / bigText), `tag`. 원문은 `_preserve_raw("ig_notif", …)` 로 항상 보존(0단계 전에는 실제 문구를 모르므로).
- `xtweet.parse_ig_notif(title, text, channels_cfg) -> str | None` (순수, 신규): 제목+본문에 멤버 `instagram.handle` 이 있고, 라이브 시작 문구
  `ライブ動画を開始|ライブ配信を開始|started a live video|is live now|라이브 방송을 시작|라이브를 시작` 중 하나가 있으면 그 `channel_key`. 아니면 None(그냥 200 `ignored`).
  문구 목록은 모듈 상수 — 0단계에서 실제 알림 문구를 보고 고친다.
- 맞으면 쓰기 잡 `ig_live`(아래 3-5)를 `{"channel_key", "event": "start", "at": now_iso, "via": "ig_notif"}` 로 제출. 응답 `{"ok": true, "ig": channel_key, "mode": …}`.
- `_upstream_event_fields` · flowtrace 라벨에 `ig`(「인스타 알림」) 추가.

### 3-4. 인스타 확인 (접수 서비스 `/gap-check` 에 덧붙임 — 새 스케줄러 잡 없음)
- `_gap_check_route` 에서 `_gap_check_run` 뒤에 `_ig_check_run(now)` 호출(예외는 삼키고 로그만 — gap-check 결과를 막지 않는다).
- `_ig_check_run(now)`:
  1. **짝수 분**에만 돈다(2분 간격). `igapi.load_session()` 이 None 이면 끝.
  2. `preview.json` 을 읽어 `platform == "instagram"` 이고 다음 중 하나인 항목만 대상: `state == "live"`, 또는 `state ∈ {announced, watching}` 이고 `scheduled_start - 10분 ≤ now ≤ scheduled_start + 1시간`. 대상 없으면 끝(외부 호출 0).
  3. 대상의 `channel_key` 별 `instagram.user_id` 가 있으면 `igapi.fetch_story` 1회.
  4. `"auth"` → ops `ig_state.json` 의 `session_bad_since` 기록, **하루 1번만** 운영자 DM 「인스타 세션 만료 — 새 세션을 Secret IG_SESSION_JSON 에 넣어 주세요」. 이후 `session_bad_since` 가 있으면 1단계에서 바로 끝(세션을 바꿔 재배포하면 env 가 바뀌므로 `IG_SESSION_JSON` 해시가 달라지면 초기화).
  5. `"ok"` → `igapi.parse_broadcast` 결과로 쓰기 잡 `ig_live` 제출: 방송 있음 → `event: "start"`(`at` = published_at 또는 now) / 없음 → `event: "miss"`. `"error"` → 아무것도 안 함(다음 확인).
  6. 외부 호출은 접수 서비스에서, 커밋은 `/write` 잡에서(기존 원칙).
- 요청 상한: 대상이 있을 때만, 멤버당 2분에 1번. 방송 1회(예고 −10분 ~ 종료) ≈ 30~60회.

### 3-5. 쓰기 잡 `ig_live` (`writers.py` 매핑 → `telegram_app._commit_ig_live`)
`args = {"channel_key", "event": "start"|"miss", "at", "via"}`. preview.json 을 읽어 순수 함수 `xtweet.merge_ig_live(items, channel_key, event, at, now_iso)` 로 바꾸고 바뀌었으면 커밋.
- 찾는 대상: 같은 `channel_key` · `platform == "instagram"` · `state ∈ {announced, watching, live}` · `|scheduled_start − at| ≤ 3h`(scheduled_start 없으면 live 인 것) 중 시각이 가장 가까운 것.
- `start`: 대상이 있으면 → `live`(이미 live 면 그대로), `actual_start` 없으면 `at`, `ig_miss = 0`, `expires_at = actual_start + 4h30m`. `preview.mark_end` 로 끝난 시각 지움.
  대상이 없으면 새 항목(`make_item`, `state: live`, `source: "ig-notif"` 또는 `"ig-check"`, `platform: instagram`, `url` = 프로필, `scheduled_start = actual_start = at`, `search_checked: true`).
- `miss`: 대상이 `live` 일 때만 `ig_miss += 1`; 2 이상이면 `end`(`preview.set_state` + `preview.mark_end`). announced/watching 이면 아무것도 안 함.
- 상태가 바뀌면 기존 방식대로 모니터 이벤트 · 운영자 DM(「📸 아라레 인스타 라이브 시작 / 종료」, `_auto_dm(gh, "live_start", …)` · `_auto_dm(gh, "live_end", …)` — `notify._LEVEL_KINDS` 의 기존 종류(정정 2026-11-29: 처음엔 `live` 라고 적었으나 그런 종류는 없다). 새 레벨을 만들지 않는다.
- self-test: 예고 → start → live, start 두 번(멱등), miss 1회(유지) · 2회(end), 예고 없이 start(새 항목), 다른 멤버 · YouTube 항목은 안 건드림.

### 3-6. FSM · 재구성 (`statemachine.py` · `preview_build.py`)
- `statemachine.derive`: `live` 이고 `item.get("platform") == "instagram"` 이고 `actual_start` 가 4시간 넘게 지났으면 → `end`(로그 `ig-maxlen→end`). 나머지 규칙은 그대로(인스타 예고는 `search_checked: true` 라 규칙 11 검색 신호가 안 나고, 규칙 12 로 시작+1시간 out).
- **플랫폼이 다르면 같은 방송으로 합치지 않는다**(검수 때 추가): `preview.match_item`(개인 예고 머지)은 `platform` 이 다르면 건너뛰고, `xtweet.merge_member_live` 3단계(YouTube 회원 라이브 알림의 자리표시 승격)는 인스타 예고를 건너뛴다.
- `preview_build` 2-b(video_id 없는 자리표시)의 **supersede 판정에서 인스타 예고는 제외**(`host == "group"` 예외 옆에 `platform == "instagram"`) — 같은 시각에 YouTube 방송이 떠도 인스타 카드가 지워지지 않게.
- `handlers._scheduled_wake_times` 는 그대로(시작+1h out 판정 시각만 잡힌다 — `search_checked: true`).
- self-test: statemachine 에 인스타 4시간 규칙 1건, preview_build 에 「인스타 예고 + 같은 채널 ±45분 YouTube 실물 → 인스타 예고 살아남음」 1건.

### 3-7. 소식 출처 버그
- `_maybe_nonyt_url_notice` → `_prepare_notice` 경로에서 개인 트윗이면 `src_handle` 을 `@<그 멤버 handle>` 로 덮는다(인자 추가 `src_handle=None`, 개인 경로 호출부에서 `f"@{handle}"`). 공식 경로는 그대로.

## 4. 프론트 변경 (`src/frontend/js/timetable.js` · `render.js` · `css/timetable.css` · `card.css`)
- 인스타 예고(`item.platform === "instagram"`)는 링크를 `item.url`(인스타 프로필)로 — 지금 `hasVideo(it) ? it.url : channel_url` 인 곳(timetable.js 359 · 1028 부근, render.js 144 · 254)에서 인스타면 `it.url` 을 쓴다.
- 태그 「인스타」(`tt-tag--ig` · 블록 · 카드 알약)를 프리미어 태그 자리 옆에 붙인다. 색 = Instagram 계열 분홍(`--ig: #e1306c` 토큰, 밝게 테마는 `theme.css` 에 같은 값 또는 조금 진하게). 기존 태그 크기·모양 규칙을 따른다.
- 라벨: `kindLabel` 계열이 「방송 예고」 대신 「인스타 라이브 예고」.
- 상태 표시(방송 중 빨강 · 종료 회색)는 기존 `state` 규칙 그대로.
- 데이터는 textContent/createElement 로만(innerHTML 금지 — 기존 규칙).
- `timetable.selfcheck.mjs` 에 인스타 항목 링크 · 태그 확인 1건.

## 5. 폰 Automate (`docs/v4_AUTOMATE_WIRE.md` — 운영자가 이 패치에서 수정 허락)
최소 변경 — 블록 4개 추가 · 2곳 연결만 바꾼다.
- `[1]` go to `[35]` → **`[59]`**
- `[59] fork` (신규) — OK → `[35]`, NEW → `[55]`
- `[55] when notification` (신규) — package `com.instagram.android`, 출력 이름은 `[2]` 와 같다(pkg · ntitle · nmsg · nticker · nx) → `[56]`
- `[56] fork stop with` (신규) — OK → `[55]`, NEW → `[45]`
- `[36]` NO route: end → **`[57]`**
- `[57] expression true?` (신규) — `pkg = "com.instagram.android"` — YES → `[58]`, NO → end
- `[58] variable set` (신규) body = `urlEncode({"source": "ig", "title": coalesce(nx["android.title"], ntitle, ""), "text": coalesce(nx["android.bigText"], nx["android.text"], nmsg, nticker, ""), "tag": coalesce(nx["android.subText"], "")})` → `[48]`
- 폰 Instagram 앱: 아라레 계정 라이브 알림 켜기(운영자 완료). 서버가 라이브가 아닌 알림(게시물 · 스토리)은 걸러 무시한다 — 폰에서 거르지 않는다.

## 6. 배포 · 설정
- Secret `IG_SESSION_JSON` (전용 Instagram 계정 쿠키 JSON). `deploy/deploy_telegram.sh` 에 다른 Secret 처럼 「있을 때만 붙인다」 블록 추가. 없으면 인스타 확인만 꺼지고 나머지는 동작.
- `src/backend/requirements.txt` 변경 없음(`requests>=2.31` 이미 있음 — 확인함).
- 두 서비스 공통 코드(telegram_app · writers · preview · xtweet)를 바꾸므로 `deploy.sh` + `deploy_telegram.sh` 둘 다.

## 7. 0단계 실측 (코드와 별개 — 운영자 + Claude, 배포 전 필수)
`scripts/ig_probe.py` (신규, 로컬 전용): env `IG_SESSION_JSON` 으로
1. `https://i.instagram.com/api/v1/users/web_profile_info/?username=<handle>` 로 `user_id` 조회 → 출력.
2. `igapi.fetch_story(user_id)` 원 응답을 `ref/ig-probe/<시각>.json` 에 저장(devpapers 로 옮겨 커밋), `parse_broadcast` 결과 출력.
확인할 것(전부 **미검증**): ① 로컬 PC 에서 응답이 오는가 ② 방송 없을 때 `broadcast` 가 비는가 ③ 다음 라이브 때 방송 중 · 끝난 뒤 응답 차이 ④ Cloud Run(데이터센터 IP)에서도 같은 세션이 통하는가 ⑤ 인스타 알림의 실제 `android.title` · `android.text` 문구(→ `parse_ig_notif` 문구 목록 확정).

## 8. 위험 (운영자 확인함 — 2026-11-29 비공식 API 사용 결정)
- Instagram 약관 위반 · 전용 계정 정지 가능 · 문서 없는 API 라 바뀌면 조용히 깨짐 · 데이터센터 IP 차단 가능. → 실패해도 §1 안전망으로 「예고 카드 + 시간 종료」 까지는 항상 동작.

## 9. 작업 목록 (구현자용)
| # | 파일 | 내용 | 검증 |
|---|---|---|---|
| T1 | `src/backend/igapi.py` | §3-1 | `python -m src.backend.igapi` |
| T2 | `src/backend/xtweet.py` | `is_ig_live_text` · `parse_schedule` 인스타 · `parse_ig_notif` · `merge_ig_live` | `python -m src.backend.xtweet` |
| T3 | `src/backend/preview.py` | `make_item` 에 `platform` · `search_checked` · `ig_miss` | `python -m src.backend.preview` |
| T4 | `src/backend/llm.py` | 프롬프트 인스타 예외 + self-test | `python -m src.backend.llm` |
| T5 | `src/backend/telegram_app.py` | §3-2 분기 · §3-3 `_handle_ig_relay` · §3-4 `_ig_check_run` · §3-5 `_commit_ig_live` · §3-7 | `python -m src.backend.telegram_app` |
| T6 | `src/backend/writers.py` | `ig_live` 매핑 | `python -m src.backend.writers` |
| T7 | `src/backend/storage.py` | `OPS_PATHS` 에 `ig_state.json` | `python -m src.backend.storage` |
| T8 | `statemachine.py` · `preview_build.py` | §3-6 | 각 self-test |
| T9 | `config/channels.json` | 아라레 `instagram` | — |
| T10 | 프론트 §4 | | `node src/frontend/js/timetable.selfcheck.mjs` · `render.selfcheck.mjs` |
| T11 | `deploy/deploy_telegram.sh` | §6 Secret 블록 | 눈으로 |
| T12 | `scripts/ig_probe.py` | §7 | 실행은 운영자 세션으로 |
| T13 | 문서 | `docs/SPEC.md` 계약 A · §8 · `docs/INGEST_FLOW.md`(ig 분기) · `docs/TERMINOLOGY.md`(위 4용어) · `docs/v4_AUTOMATE_WIRE.md` §5 · `CLAUDE.md` 데이터 흐름 3번에 인스타 한 줄 | — |

버전 표기(VERSION.md · README · config.js `APP_VERSION`)는 병합 때 한다(CLAUDE.md 「버전 올릴 때 할 일」). 등급 = **메이저 v5.0.0**(운영자 지정 2026-11-29).
