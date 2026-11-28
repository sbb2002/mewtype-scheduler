# 인스타 라이브(v5.0.0) — 배포 전에 할 일

브랜치 `feat/insta-live` · 명세 `docs/INSTA_LIVE_SPEC.md`. 작성 2026-11-29.
순서대로 한다. **「미검증」은 아직 아무도 실제로 확인하지 않은 것**이다. 결과가 예상과 다르면 그 자리에서 멈추고 Claude 에게 결과를 넘긴다.

배포해도 되는 최소 조건 = 1 ~ 3 번. 4 ~ 6 번이 끝나기 전에 배포하면 **인스타 예고(트윗)와 인스타 알림의 시작 감지만** 동작하고,
인스타 확인(종료 감지)은 꺼진 채로 돈다(`user_id` 가 비어 있거나 Secret 이 없으면 아무 호출도 하지 않는다). 기존 YouTube 동작은 바뀌지 않는다.

## A. 코드 · 병합 (운영자 결정)

1. **PR 검토 · 병합 결정** — 아직 PR 을 만들지 않았다(2026-11-29 운영자 지시). 병합 전에 CLAUDE.md 「버전 올릴 때 할 일」 0번(열린 PR · 묻힌 브랜치 확인)부터.
2. **화면 확인** — 보드의 「인스타」 태그 · 「인스타 라이브 예고」 제목 · 인스타 프로필 링크를 브라우저로 직접 본 적이 없다(self-check 로 링크 · 제목 함수만 확인).
   병합 전에 로컬(`python scripts/serve_local.py 8099`)에서 인스타 예고 항목을 하나 넣은 데이터로 PC 타임테이블 · 모바일 카드 두 화면을 본다.
3. **버전 표기** — 병합 때 v5.0.0(메이저)으로: git 태그 · `docs/VERSION.md` · `README.md` · `CLAUDE.md` 맨 위 줄 · `src/frontend/js/config.js` `APP_VERSION` · `APP_DATE`.

## B. 인스타 세션 · 계정 (운영자)

4. **전용 Instagram 계정** — 운영자 본계정을 쓰지 않는다(정지 위험). 그 계정으로 **아라레(@arale_yumemita)를 팔로우**한다.
5. **세션 쿠키 꺼내기** — PC 브라우저로 instagram.com 에 전용 계정으로 로그인 → 개발자 도구 → Application(저장소) → Cookies → `https://www.instagram.com` 에서
   `sessionid` · `csrftoken` · `ds_user_id` 세 값을 복사해 JSON 으로 만든다.
   ```json
   {"sessionid": "…", "csrftoken": "…", "ds_user_id": "…"}
   ```
   - 미검증: 웹 로그인 쿠키가 `i.instagram.com` 앱 API(코드가 부르는 주소)에서도 통하는지 — 6 번에서 확인한다.
   - 이 값은 비밀번호와 같다. 채팅 · 커밋 · 문서에 붙이지 않는다.
6. **0단계 실측** — 로컬 PC 에서(Git Bash, 워크트리 폴더):
   ```bash
   IG_SESSION_JSON='{"sessionid": "…", "csrftoken": "…", "ds_user_id": "…"}' python scripts/ig_probe.py arale_yumemita
   ```
   확인할 것:
   - [ ] `web_profile_info HTTP 200` 이고 `user_id:` 에 숫자가 나온다 → 그 숫자를 `config/channels.json` 아라레 `instagram.user_id` 에 넣는다(문자열로).
   - [ ] `story status: ok` 가 나온다(`auth` 면 세션이 안 통함, `error` 면 주소 · 헤더가 다름 — `src/backend/igapi.py` 상수를 고쳐야 한다).
   - [ ] 방송이 없을 때 `parse_broadcast: None`.
   - [ ] **다음 인스타 라이브 때** 방송 중에 한 번, 끝난 뒤 5분 안에 한 번 더 실행 → 방송 중 = 값이 나옴 · 끝난 뒤 = `None`. 저장된 JSON(`ref/ig-probe/`)은 devpapers 브랜치 `ref/ig-probe/` 로 옮겨 커밋한다.
   - 다른 멤버 4명의 인스타 계정이 있으면 handle 을 알려준다(같은 방식으로 추가).

## C. Secret · 배포 (운영자 결정)

7. **Secret 만들기**(이름 고정 `IG_SESSION_JSON`):
   ```bash
   printf '%s' '{"sessionid": "…", "csrftoken": "…", "ds_user_id": "…"}' | gcloud secrets create IG_SESSION_JSON --data-file=- --replication-policy=automatic
   ```
   접근 권한은 따로 줄 필요 없다 — `deploy/setup.sh` 가 접수 서비스 실행 계정(INVOKER_SA)에 프로젝트 단위 `secretAccessor` 를 이미 준다.
   세션을 바꿀 때: `gcloud secrets versions add IG_SESSION_JSON --data-file=-` 뒤 `deploy_telegram.sh` 재배포(값이 바뀌면 「세션 만료」 기록이 저절로 지워진다).
8. **배포** — 두 서비스 공통 코드가 바뀌었으므로 둘 다: `bash deploy/deploy.sh` · `bash deploy/deploy_telegram.sh`. 배포 전 로컬 트리가 `origin/feat-insta-live` 병합본과 같은지 확인(로컬 트리를 그대로 올린다 — v3.9 사고).
9. **Cloud Run 에서 세션이 통하는지**(미검증 — 데이터센터 IP 차단 가능) — 배포 뒤 인스타 예고가 올라온 날, 예정 10분 전부터 Cloud Run 로그에서 `인스타` · `ig_check` 를 본다.
   `세션 만료` DM 이 오면 Cloud Run 에서는 막힌 것 — 그때는 종료 감지 없이(시간 안전망만) 운영할지 결정한다.

## D. 폰 Automate (운영자)

10. **블록 추가** — `docs/v4_AUTOMATE_WIRE.md` 의 `← 신규(v5.0.0)` · `← 변경(v5.0.0)` 줄만: `[59]` `[55]` `[56]` `[57]` `[58]` 추가, `[1]` → `[59]`, `[36]` NO → `[57]`.
11. **Instagram 앱 알림** — 폰 Instagram 앱에서 아라레 계정 라이브 알림 켜기(완료).
12. **알림 문구 확정**(미검증) — 배포 뒤 첫 인스타 알림이 오면 원문이 `ig_notif` 로 보존된다(monitoring 브랜치 `raw/`). 그 `title` · `text` 를 Claude 에게 넘겨
    `src/backend/xtweet.py` `_IG_START_RE`(지금은 추정 문구 6개)를 실제 문구로 맞춘다. 맞추기 전에는 알림이 와도 「인스타 라이브 시작 아님」으로 무시될 수 있다 — 그래도 트윗 예고 · 인스타 확인으로는 잡힌다.

## E. 위험 (운영자 확인함 2026-11-29)

- 비공식 API = Instagram 약관 위반 · 전용 계정 정지 가능 · 예고 없이 바뀌면 조용히 깨짐. 깨져도 「예고 카드 + 시작 1시간 뒤 미방송이면 내림 + 방송 중 4시간 뒤 종료」 안전망은 남는다.
- 요청 수: 인스타 예고가 살아 있을 때만, 멤버당 2분에 1번(방송 한 번에 약 30 ~ 60회).
