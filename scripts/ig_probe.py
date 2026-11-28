"""(v5.0.0, 명세 docs/INSTA_LIVE_SPEC.md §7) 인스타 확인 0단계 실측 — 로컬 전용, 운영자 세션에서 실행한다.

사용: IG_SESSION_JSON='{"sessionid": "...", "csrftoken": "...", "ds_user_id": "..."}' \
      python scripts/ig_probe.py <인스타 handle> [출력 폴더 = ref/ig-probe]
1) web_profile_info 로 user_id 조회 → 출력  (응답 모양 data.user.id 는 미검증)
2) 스토리 응답을 <출력 폴더>/<UTC 시각>.json 에 저장 → igapi.parse_broadcast 결과 출력
실행 결과는 devpapers 브랜치의 ref/ig-probe/ 로 옮겨 커밋한다(main 에는 ref 를 두지 않는다 — CLAUDE.md).
"""
import datetime
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import requests  # noqa: E402

from src.backend import igapi  # noqa: E402


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 1
    handle = sys.argv[1].strip().lstrip("@")
    out_dir = sys.argv[2] if len(sys.argv) > 2 else os.path.join("ref", "ig-probe")

    sess = igapi.load_session()
    if sess is None:
        print("IG_SESSION_JSON 이 없거나 깨졌다(sessionid 필요)")
        return 1
    cookies = {k: str(sess[k]) for k in ("sessionid", "csrftoken", "ds_user_id") if sess.get(k)}
    headers = {"User-Agent": igapi.UA, "X-IG-App-ID": igapi.APP_ID}

    # 1) 프로필 → user_id (미검증 경로 · 응답 모양)
    prof_url = f"https://i.instagram.com/api/v1/users/web_profile_info/?username={handle}"
    r = requests.get(prof_url, cookies=cookies, headers=headers, timeout=15)
    print(f"web_profile_info HTTP {r.status_code}")
    try:
        uid = (r.json().get("data") or {}).get("user", {}).get("id")
    except (ValueError, AttributeError):
        uid = None
    print(f"user_id: {uid}")
    if not uid:
        print("user_id 를 찾지 못했다 — 응답 본문을 확인할 것(실측 결과로 igapi 상수 · 경로를 고친다)")
        return 2

    # 2) 스토리 원 응답 저장 + 판정
    status, js = igapi.fetch_story(str(uid), sess)
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, f"{now}.json")
    rec = {"handle": handle, "user_id": str(uid), "profile_http": r.status_code, "story_status": status, "body": js}
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(rec, sort_keys=True, indent=2, ensure_ascii=False) + "\n")
    print(f"story status: {status} → {path}")
    print(f"parse_broadcast: {igapi.parse_broadcast(js)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
