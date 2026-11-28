#!/usr/bin/env bash
set -euo pipefail

source deploy/env.sh
# (v4) STAGE=1 이면 스테이징 서비스 · 큐 · 브랜치로 덮어쓴다 (deploy/env.stage.sh)
if [ "${STAGE:-0}" = 1 ]; then source deploy/env.stage.sh; fi

TELEGRAM_SERVICE="${TELEGRAM_SERVICE:-mewtype-telegram}"   # (v4) 스테이징은 다른 이름으로 덮어쓴다

echo "=== $SERVICE_NAME(쓰기 서비스) URL 조회 ==="
MAIN_URL=$(gcloud run services describe "$SERVICE_NAME" --region "$GCP_LOCATION" --format='value(status.url)')
# (v4) 관리 페이지 로그인 링크의 기준 주소 = 이 서비스 자신의 URL (없으면 첫 배포 — 배포 후 아래에서 다시 설정)
SELF_URL=$(gcloud run services describe "$TELEGRAM_SERVICE" --region "$GCP_LOCATION" --format='value(status.url)' 2>/dev/null || true)
# (v4) ADMIN_SECRET: 관리 페이지 로그인 링크 서명 키. setup.sh 가 만든다.
_ADMIN_SECRET=""
if gcloud secrets describe "${ADMIN_SECRET_NAME:-ADMIN_SECRET}" &>/dev/null; then
  _ADMIN_SECRET=",ADMIN_SECRET=${ADMIN_SECRET_NAME:-ADMIN_SECRET}:latest"
fi

echo "=== mewtype-telegram 배포 (webhook 서비스) ==="
# INVOKER_SA 로 실행한다. /resume 이 메인 /tick 을 OIDC 로 호출할 때 메인의
# oidc.verify_request 가 caller email == INVOKER_SA 를 요구하기 때문.
# YOUTUBE_API_KEY: 수동 /ingest 개인 예고 트윗에서 본문 YouTube URL → 채널 판별
#   (videos.list 1 quota). 메인 서비스와 같은 Secret 을 재사용한다.
# --command/--args: 값이 '-' 로 시작하면 gcloud 가 다음 플래그로 오인하므로 '=' 로 붙인다.
# (v3) GROQ_API_KEY: /translate + 자동 번역. setup.sh 가 만든 Secret 이 있을 때만 붙인다.
_GROQ_SECRET=""
if gcloud secrets describe GROQ_API_KEY &>/dev/null; then
  _GROQ_SECRET=",GROQ_API_KEY=GROQ_API_KEY:latest"
fi
# (v3.5) HEALTHCHECKS_IO_READONLEY_TOKEN: monitor_report 의 백엔드 상태(4색) 조회용.
# 오타지만 운영 Secret 이름 — 바꾸려면 Secret 재생성 + 두 서비스 재배포. Secret 있을 때만 붙인다.
_HC_SECRET=""
if gcloud secrets describe HEALTHCHECKS_IO_READONLEY_TOKEN &>/dev/null; then
  _HC_SECRET=",HEALTHCHECKS_IO_READONLEY_TOKEN=HEALTHCHECKS_IO_READONLEY_TOKEN:latest"
fi
# (v4.5.0) WEBSUB_SECRET: PubSub(WebSub) 알림의 X-Hub-Signature 검증 키. Secret 이 있을 때만 붙인다(없으면 /websub/* 는 503).
_WS_SECRET=""
if gcloud secrets describe WEBSUB_SECRET &>/dev/null; then
  _WS_SECRET=",WEBSUB_SECRET=WEBSUB_SECRET:latest"
fi
# (v5.0.0) IG_SESSION_JSON: 인스타 확인(비공식 API)용 전용 계정 로그인 쿠키 JSON. Secret 이 있을 때만 붙인다(없으면 인스타 확인만 꺼진다).
_IG_SECRET=""
if gcloud secrets describe IG_SESSION_JSON &>/dev/null; then
  _IG_SECRET=",IG_SESSION_JSON=IG_SESSION_JSON:latest"
fi
# (v3.8.9) VERCEL_TOKEN: monitor_report 의 Vercel 배포 시도 수(Hobby 하루 100회 한도) 조회용.
# Secret 있을 때만 붙인다(없으면 웹 monitor EXT 탭에 "확인 불가"). 만들기:
#   printf '%s' "<토큰>" | gcloud secrets create VERCEL_TOKEN --data-file=- --replication-policy=automatic
_VC_SECRET=""
if gcloud secrets describe VERCEL_TOKEN &>/dev/null; then
  _VC_SECRET=",VERCEL_TOKEN=VERCEL_TOKEN:latest"
fi
# (v3.7.3) YT_COOKIES: 회원 전용 라이브 조회(yt-dlp)에 쓰는 유튜브 멤버십 쿠키. Secret 이 있으면 파일로
# 마운트하고(YT_COOKIES_FILE), 없으면 쿠키 없이 동작한다(쿠키 없이도 streams 탭 조회는 됨 — 2026-09-19
# Cloud Run 실측). 만들기: gcloud secrets create YT_COOKIES --data-file=<쿠키파일(Netscape 형식)>
_YTC_SECRET=""
_YTC_ENV=""
if gcloud secrets describe YT_COOKIES &>/dev/null; then
  _YTC_SECRET=",/secrets/yt-cookies.txt=YT_COOKIES:latest"
  _YTC_ENV=",YT_COOKIES_FILE=/secrets/yt-cookies.txt"
fi
# --timeout=240: (v3.8.5 핫픽스) 수동 `/monitor --yearly`(최대 366일 조회)가 기존 60s로는
# 끝나기 전에 워커가 죽을 수 있어 상향(Cloud Run 기본 요청 타임아웃 300s 안쪽으로 유지).
# (v4) 접수 서비스 env 추가 — OPS_BRANCH(운영 상태) · RAW_BRANCH(원문 보존 = monitoring) · ADMIN_BASE_URL(로그인 링크) ·
#      Cloud Tasks(GCP_PROJECT · GCP_LOCATION · TASKS_QUEUE · INVOKER_SA): 즉시 확인 예약 · 비동기 적용 작업 · 예약 취소.
#      (v3 까지는 이 서비스에 큐 설정이 없어 YouTube 알림 즉시 확인이 예약되지 않았다 — 기능 점검 #12)
gcloud run deploy "$TELEGRAM_SERVICE" \
  --source . --region "$GCP_LOCATION" \
  --allow-unauthenticated \
  --service-account "$INVOKER_SA" \
  --command=gunicorn \
  --args="--bind=0.0.0.0:8080,--workers=1,--threads=4,--timeout=240,src.backend.telegram_app:app" \
  --set-secrets "GITHUB_TOKEN=GITHUB_TOKEN:latest,TELEGRAM_BOT_TOKEN=TELEGRAM_BOT_TOKEN:latest,TELEGRAM_WEBHOOK_SECRET=TELEGRAM_WEBHOOK_SECRET:latest,INGEST_SECRET=INGEST_SECRET:latest,YOUTUBE_API_KEY=YOUTUBE_API_KEY:latest${_HC_SECRET}${_GROQ_SECRET}${_YTC_SECRET}${_VC_SECRET}${_ADMIN_SECRET}${_WS_SECRET}${_IG_SECRET}" \
  --set-env-vars "GITHUB_REPO=$GITHUB_REPO,DATA_BRANCH=$DATA_BRANCH,MONITOR_BRANCH=${MONITOR_BRANCH:-monitoring},OPS_BRANCH=${OPS_BRANCH:-ops},RAW_BRANCH=${MONITOR_BRANCH:-monitoring},ADMIN_BASE_URL=${SELF_URL},GCP_PROJECT=$GCP_PROJECT,GCP_LOCATION=$GCP_LOCATION,TASKS_QUEUE=$TASKS_QUEUE,INVOKER_SA=$INVOKER_SA,TELEGRAM_CHAT_ID=$TELEGRAM_CHAT_ID,MAIN_SERVICE_URL=$MAIN_URL,HEALTHCHECK_URL=$HEALTHCHECK_URL,ALLOW_UNAUTH=1,INGEST_DRY_RUN=${INGEST_DRY_RUN:-0},INGEST_ECHO=${INGEST_ECHO:-0},INGEST_YT_ENABLED=${INGEST_YT_ENABLED:-0},WEBSUB_QUEUE=${WEBSUB_QUEUE:-mewtype-websub}${_YTC_ENV},GAPFILL_QUEUE=${GAPFILL_QUEUE:-mewtype-gapfill}"

# INGEST_DRY_RUN=1 이면 /ingest 가 schedule.json 을 안 쓰고 받은 원문·파싱결과만 DM 회신
# (푸시 알림 "Show more" 잘림 확인용). 확인 끝나면 env.sh 에서 0 으로 두고 재배포, 또는:
#   gcloud run services update mewtype-telegram --region "$GCP_LOCATION" --update-env-vars INGEST_DRY_RUN=1
# INGEST_ECHO=1 이면 파싱조차 안 하고 받은 텍스트 그대로만 DM 회신 (임시 테스트 훅).
# 실제 로직으로 복귀: --update-env-vars INGEST_ECHO=0

echo "=== 메인서비스 invoker 권한 부여 (telegram_app 의 /resume heal 호출용) ==="
gcloud run services add-iam-policy-binding "$SERVICE_NAME" \
  --region "$GCP_LOCATION" \
  --member "serviceAccount:$INVOKER_SA" \
  --role roles/run.invoker \
  --quiet 2>/dev/null || true

if [ -z "$SELF_URL" ]; then
  SELF_URL=$(gcloud run services describe "$TELEGRAM_SERVICE" --region "$GCP_LOCATION" --format='value(status.url)')
  gcloud run services update "$TELEGRAM_SERVICE" --region "$GCP_LOCATION" --update-env-vars "ADMIN_BASE_URL=$SELF_URL"
fi

echo "=== $TELEGRAM_SERVICE 배포 완료 ($SELF_URL) ==="
