# VERSION

이 문서는 두 절이다 — **① 버전 태그 대조표**(태그 → 커밋 · 들어온 브랜치) **② 버전별 상세**(무엇이 추가 · 변경 · 제거됐는지). 둘 다 버전 내림차순.

## 버전 태그 대조표

버전마다 git 주석 태그 `vX.Y.Z`(후속 패치는 `vX.Y.Z[a-z]`)를 그 버전이 `main` 에 들어온 **병합 커밋**에 붙여 원격에 올리고,
**이 표 맨 위에 한 줄을 더한다**(2026-10-20 확정). 태그 메시지 = 아래 「버전별 상세」의 그 버전 첫 줄. 병합할 때 README 「현재 버전」 줄 ·
CLAUDE.md 상단 「현재 버전」 줄 · 이 문서 두 절을 **같이** 고친다(절차 = CLAUDE.md 「주의점」 **버전 올릴 때 할 일**).

- **들어온 브랜치**: 병합 커밋이면 커밋 제목의 브랜치 이름, 브랜치 안 커밋이면 그 커밋을 `main` 에 들인 병합의 브랜치, `main` 직접 커밋이면 `main`.
  원격 브랜치를 지워도 병합 커밋 제목에 이름이 남아 대조된다.
- **진입 방식**: 병합 커밋 = 브랜치 병합 / main 직접 커밋 = 브랜치 없이 `main` 에 바로 커밋(v3.1 ~ v3.4 무렵에 많음) /
  브랜치 안 커밋 = 한 병합에 두 버전이 섞여 앞 버전을 브랜치 안 커밋에 붙인 것.
- **판단 메모**: 커밋 제목의 번호와 다르게 붙였거나 위치를 고른 이유. 빈칸 = 병합 커밋 제목의 번호 그대로.
- v1.0.0 · v3.0.0 ~ v3.1.2 는 원래 있던 태그, 나머지 v2.0.0 ~ v4.6.0 120개는 v3.1.2 이후 태그가 끊겨 있어 **2026-10-20 에 소급**했다
  (소급 태그의 태그 시각 = 대상 커밋 시각, 판단은 운영자 확인).
- 태그가 없는 버전: **v1.1 · v1.2** — 기존 `v1.0.0` 태그(08-30 19:28)보다 v1.1 캐러셀(18:22) · v1.2 「오늘」 구간(19:09)이 먼저 들어가
  번호와 시간 순서가 꼬여 있다. 기존 태그를 옮기지 않기로 해 비워 둔다. **v3.8.2** 는 `main` 에 안 들어간 보류 브랜치(`deprecated/…`)라 없음.
  v3.4.3 · v3.4.4 · v3.4.8 ~ v3.4.14 는 아래 상세에 항목이 없지만 커밋 메시지 번호대로 태그가 있다.
- 표 없이 대조: `git describe --tags <커밋>`(커밋 → 버전. `v4.5.7` = 그 태그 커밋 자체, `v4.5.7-1-gf36ca0f` = v4.5.7 태그 뒤 커밋 1개째) ·
  `git log -1 --format=%s <태그>^{commit}`(태그 → 병합 제목의 브랜치) · `git tag --merged origin/<브랜치>`(브랜치에 든 태그).

| 태그 | 커밋 | 시각(KST) | 들어온 브랜치 | 진입 방식 | 판단 메모 |
|---|---|---|---|---|---|
| v4.11.25 | `f870399` | 2026-12-14 23:04 | `hotfix/own-stream-guest` | 병합 커밋 | PR #188 · 일반 패치 · 백엔드만 · backend 00204 · telegram 00135 · data 소급 `acbfcb1` |
| v4.11.24 | `0c32fae` | 2026-12-04 21:02 | `hotfix/recheck-used-tweet` | 병합 커밋 | PR #185 · 일반 패치 · 백엔드만 · backend 00202 · telegram 00134 |
| v4.11.23 | `3e1138c` | 2026-12-03 12:54 | `hotfix/late-platform` | 병합 커밋 | PR #183 · 일반 패치 · 백엔드 + 프론트 · backend 00200 · telegram 00133(v4.11.21 첫 배포 포함) · Vercel `mewtype-scheduler-4o6my97vv` success · 운영 config.js v4.11.23 · time.js `platformRel` 확인(curl) |
| v4.11.22 | `b4e7f36` | 2026-11-30 00:22 | `hotfix/donut-decimal` | 병합 커밋 | PR #181 · 일반 패치 · 프론트만 · Vercel `dpl_GgJDE6M1GvGS8XADPBbfyd2iKgxb` READY · 운영 config.js v4.11.22 · timetable.css `is-dec` 확인(curl) |
| v4.11.20 | `5d800d6` | 2026-11-24 23:03 | `feat/morning-tag` | 병합 커밋 | PR #178 · 일반 패치(운영자 결정 — 마이너 제안 반려) · 프론트만 · Vercel `dpl_9eFbvkvmLEQBHhGHPisJoEm3nKth` · 운영 config.js v4.11.20 · timetable.js `isMorning` 확인(curl) |
| v4.11.19 | `7e47860` | 2026-11-24 22:43 | `hotfix/tt-start-pos` | 병합 커밋 | PR #176 · 일반 패치(v4.1.0 부터 있던 문제라 v4.11.18 후속이 아닌 다음 번호) · 프론트만 · Vercel `dpl_CJpCD1X1Xkp8tQX8Xf9iQRwUXpNK` · 운영 config.js v4.11.19 · timetable.js/css `tt-blk--tight` 확인(curl) · 운영 테이블 보기에서 아라레 23:30 블록 위치 확인(Chrome) |
| v4.11.18b | `ba127a8` | 2026-11-24 22:08 | `hotfix/today-fold-open` | 병합 커밋 | PR #174 · 일반 패치(v4.11.18 후속, 운영자 지시로 18 번호에 포함) · 프론트만 · Vercel `dpl_5QbXBihQ3axmagqDBq8bRRfdPiKz` · 운영 config.js v4.11.18b · timetable.css `--slots` 반영 확인(curl). 운영 화면 브라우저 확인은 못 함 |
| v4.11.18a | `2bb4992` | 2026-11-24 22:00 | `hotfix/donut-ratio` | 병합 커밋 | PR #173 · 일반 패치(v4.11.18 후속) · 프론트만 · Vercel `dpl_5FNepQqkVdcwaPxQnxzGxnhsyMtA` · 운영 config.js v4.11.18a 확인(curl) |
| v4.11.18 | `d8b771b` | 2026-11-24 21:55 | `hotfix/donut-same-size` | 병합 커밋 | PR #172 · 일반 패치 · 프론트만(백엔드 배포 없음) · Vercel `dpl_CfzYjFzcBoxVAYx96nETPNDvtX8m` · 운영 config.js v4.11.18 · 운영 카드 보기 칸 격자 48 / 264 · 286px 확인 · **도넛이 1718px 화면에서 46px**(의도 54px) — 칸 격자 컨테이너 때문, v4.11.18a 로 고침 · PR #165 는 「접힌 종이」 보류로 열어 둠 |
| v4.11.17a | `fb0f7cd` | 2026-11-24 21:08 | `hotfix/search-focus-tint` | 병합 커밋 | PR #170 · 일반 패치(v4.11.17 후속, 알파벳 접미사 — 운영자 지정) · 프론트만(백엔드 배포 없음) · Vercel `dpl_HkNnoSCJK1cAyHVDGsa6rbnnY74U` · 운영 config.js v4.11.17a · 운영 검색창 포커스 바탕 rgb(16,16,21) → 보랏빛 확인 |
| v4.11.17 | `5a64b44` | 2026-11-24 20:41 | `hotfix/ui-polish` | 병합 커밋 | PR #168 · 일반 패치 · 프론트만(백엔드 배포 없음) · Vercel `dpl_BYiJX3wrMxh8sZ9cKhKYpaupcghQ` · 운영 config.js v4.11.17 · js/icons.js 200 · 운영 검색창 클릭 시 윤곽선 none · 소식 램프 animation none 확인 · 열린 PR #165 는 병합 시 v4.11.18 |
| v4.11.16 | `c57f22b` | 2026-11-23 23:55 | `hotfix/duration-nextrow` | 병합 커밋 | PR #166 · 일반 패치 · 백엔드 + 프론트 · Cloud Run `mewtype-backend-00198-4xg` · `mewtype-telegram-00132-z6p` · Vercel `dpl_HKsZi4kU2HrJEkLr4XVGZNE6HGBp` · 운영 config.js v4.11.16 확인 · 열린 PR #165(같은 v4.11.16 표기)는 운영자 결정으로 보류 — 병합 시 v4.11.17 |
| v4.11.15 | `3ad6ef5` | 2026-11-15 23:53 | `hotfix/cancel-glow-purple` | 병합 커밋 | PR #163 · 일반 패치 · 프론트만(백엔드 배포 없음) · Vercel `dpl_AbuQT7xfZbv8BPxv1nRMVirZYNPu` · 운영 config.js v4.11.15 · assets/cx/arale.webp 200 · 아라레 취소 도넛 이미지 · `--cx-hit` #8a2bff 확인 |
| v4.11.14 | `cc36c67` | 2026-11-15 23:06 | `hotfix/cancel-premiere` | 병합 커밋 | PR #161 · 일반 패치 · 프론트 Vercel `dpl_FTB7enGK1w5orFahzEigBH7a8Bc3`(운영 config.js v4.11.14 확인) · 백엔드 `mewtype-backend-00196-z8d`(이전 00194-99q) · 접수 `mewtype-telegram-00131-hf6`(이전 00130-lw6) · 아라레 11/15 22:00 취소 소급 표시(`restore_cancelled.py llm_b1fff50dcb`) |
| v4.11.13 | `e2f881c` | 2026-11-12 00:44 | `hotfix/premiere-card` | merge commit | PR #159; frontend production success; backend `mewtype-backend-00194-99q`; Nonoka `AG9NYiX3RzQ` confirmed `is_premiere=true`; previous backend `mewtype-backend-00192-4cc` |
| v4.11.12 | `9de29ab` | 2026-11-11 11:21 | `hotfix/player-first-tab` | 병합 커밋 | 프론트만 · 일반 패치 · PR #155 · 운영 config.js v4.11.12 · player.js `swapQTab` · `fitMarquee` 확인 · feat/bg-dome 시험 병합 충돌 없음 · **같은 번호 추가 병합** `834270d`(2026-11-11 12:54, `hotfix/player-group-meta`, PR #157 — 운영자 지시로 버전업 · 태그 이동 없음, 운영 songs.js · player.js 확인) |
| v4.11.11 | `766393e` | 2026-11-04 11:49 | `hotfix/player-upnext` | 병합 커밋 | 프론트만 · 일반 패치(운영자 판정 — 처음 v4.12.0 마이너로 제안했다가 정정) · PR #153 · 운영 config.js v4.11.11 · player.js `upNext` · birthday.css `z-index: -1` 확인 |
| v4.11.10 | `d871968` | 2026-11-04 10:38 | `hotfix/bday-rewarded-open` | 병합 커밋 | 프론트만 · 일반 패치 · PR #151 · Vercel 프로덕션 success(`8A9qWCUmkRcDh63oTCW1Ka4vqZAf`) · 운영 config.js v4.11.10 확인 |
| v4.11.9 | `849039b` | 2026-11-03 13:03 | `hotfix/yuno-story-arc` | 병합 커밋 | 프론트만 · 일반 패치 · PR #146(PR #145 문서도 같은 자리에서 병합) · Vercel 프로덕션 success(`Hrz2ZfdoKmiah9HAJRfqcogFzuQf`) · 운영 config.js v4.11.9 · bdaystorylogic.js 확인 · 실기기 미확인 · **같은 번호 추가 병합** `0f0f6f9`(2026-11-03 14:28, `hotfix/yuno-sky-effects`, PR #148 — 운영자 지시로 버전업 · 태그 이동 없음, Vercel 프로덕션 success `8NDVR6W1BqDXRKQj3dwVF6TRtpHM`, 운영 파일 4개 확인) |
| v4.11.8 | `2ab5f3a` | 2026-11-03 01:13 | `hotfix/yuno-birthday-script` | 병합 커밋 | 프론트만 · 운영자 지정 핫픽스 등급(일반 패치) · PR #143 · PR 미리보기 Vercel success · 운영 배포는 이 세션에서 확인 못 함(vercel.app 접속 차단) |
| v4.11.7 | `5574cc3` | 2026-11-02 17:19 | `patch/ui-ux-improvision` | 병합 커밋 | 프론트만 · 운영자 지정 일반 패치 · PR #141 · Vercel 프로덕션 success(`mewtype-scheduler-nvv1xwe4o-sbb2002`) · 운영 화면 확인 |
| v4.11.6 | `278cbc0` | 2026-11-02 10:46 | `hotfix/mobile-player-tabs` | 병합 커밋 | 프론트만 · 운영자 지정 일반 패치 · PR #139 · Vercel 프로덕션 success(`mewtype-scheduler-7l0wjsmqj-sbb2002`) · 운영 파일 3개 일치 |
| v4.11.5 | `5aa3cca` | 2026-11-02 01:50 | `feat/long-press-copy` | 병합 커밋 | 프론트만 · 새 기능이지만 운영자가 일반 패치로 지정 · PR #137 · Vercel 프로덕션 success(`mewtype-scheduler-k52kidvwa-sbb2002`) · 운영 파일 7개 일치 |
| v4.11.4 | `11c09c4` | 2026-11-01 21:34 | `hotfix/birthday-bottom-labels` | 병합 커밋 | 프론트만 · 운영자 지시 · PR #135 · Vercel 프로덕션 success(`mewtype-scheduler-o0fe3kq9f-sbb2002`) · 운영 파일 2개 일치 |
| v4.11.3 | `fa8acda` | 2026-11-01 21:15 | `feat/birthday-story` | 병합 커밋 | 프론트만 · 운영자 지정 일반 패치 · PR #133 · Vercel 프로덕션 success(`mewtype-scheduler-ch2dv56mp`) · 운영 파일 21개 일치 |
| v4.11.2 | `ba2b65b` | 2026-11-01 01:30 | `hotfix/birthday-greeting-motion` | 병합 커밋 | 프론트만 · 운영자 지정 핫픽스 · PR #131 · Vercel READY(`dpl_4JTKp22MjRpckyTmzU1S7pxysFqz`) |
| v4.11.1 | `779842c` | 2026-11-01 01:09 | `hotfix/birthday-player-controls` | 병합 커밋 | 프론트만 · 운영자 지정 핫픽스 · PR #129 · Vercel READY(`dpl_9cVxEymqjH2jGCfFtm8T2HMPbrKv`) |
| v4.11.0 | `6969df5` | 2026-11-01 00:30 | `feat/birthday-music-scene` | 병합 커밋 | 프론트만 · 마이너 · PR #127 · Vercel 프로덕션 READY(`dpl_HPj2rF2fAeJ8XMN5L8ootsZUKqLm`) · 실기기 후속 확인 |
| v4.10.0 | `e8c80a7` | 2026-10-31 01:59 | `feat/birthday-easteregg` | 병합 커밋 | 프론트만 · **마이너**(새 요소 — 생일 스킨) · 유노 장면만 켬 · 생일 5명 등록 · Vercel 프로덕션 success |
| v4.9.12 | `87f9b8b` | 2026-10-30 22:58 | `hotfix/miyako-name-translation` | 병합 커밋 | 백엔드만 · 일반 패치 · 번역 프롬프트 후지 미야코 |
| v4.9.11 | `812f45c` | 2026-10-30 20:19 | `hotfix/tweet-media-referrer` | 병합 커밋 | 프론트만 · 일반 패치 · 사진 `no-referrer` · 운영 config.js v4.9.11 · 번역 카드 9칸 로드 확인 |
| v4.9.10 | `df28599` | 2026-10-29 22:28 | `hotfix/theme-fade` | 병합 커밋 | 프론트만 · 일반 패치(운영자 판정) · Vercel 프로덕션 success(`3p8igQyY9KgdzVPfRPaWn62BD5js`) |
| v4.9.9 | `f772abb` | 2026-10-29 22:10 | `hotfix/tw-badge-border` | 병합 커밋 | 프론트만 · 버그 수정이라 일반 패치 · Vercel 프로덕션 success(`AA3s4FTnWHQrbAkdh3yvpoEan42g`) |
| v4.9.8 | `0ae3315` | 2026-10-29 21:34 | `hotfix/bg-deco` | 병합 커밋 | 프론트만 · 새 화면 요소지만 운영자가 일반 패치로 정함 · Vercel 프로덕션 success(`FF9p6RLaX8TDXd5T8U5SQCRC377m`) |
| v4.9.7 | `37962b7` | 2026-10-29 17:22 | `hotfix/dot-pop` | 병합 커밋 | 프론트만 · 버그 수정 + 작은 조정이라 일반 패치 · Vercel 프로덕션 success(`mewtype-scheduler-gfq3sft7e`) · 운영 config.js v4.9.7 확인 |
| v4.9.6 | `4c686e7` | 2026-10-29 17:02 | `hotfix/day-nav-live` | 병합 커밋 | 새 화면 부품(일 이동 버튼 · 이번주/먼 미래 테이블 · 모바일 표 버튼)이 있으나 기존 예고판 · 알림 보완 성격이라 운영자가 일반 패치로 정함(10-29) · 예고 보관함 분리도 같은 번호 · Vercel 프로덕션 READY(`dpl_Azs7tmcKMxCsfjHHLboyDXC55Ef4`) · backend `00190` · telegram `00128` · 운영 config.js v4.9.6 확인 |
| v4.9.5 | `9225e32` | 2026-10-28 14:56 | `hotfix/tws-header` | 병합 커밋 | 프론트만 · v4.9.4 위에 쌓은 브랜치(#107 다음 병합) · Vercel 프로덕션 success(`HkH7bLCBGAZsVzTyT6yMYfDCFwcu`) · 운영 config.js v4.9.5 확인 |
| v4.9.4 | `342a9ec` | 2026-10-28 14:56 | `hotfix/tws-card-swipe` | 병합 커밋 | 프론트만 · Vercel 프로덕션 success(곧이어 v4.9.5 가 덮음) |
| v4.9.3 | `5422e67` | 2026-10-28 14:24 | `hotfix/tweet-sheet-media` | 병합 커밋 | 프론트만 · 일반 패치(운영자 판정) · Vercel 프로덕션 success(`Hfh11dMzomC2o3JYefpUqVzGgwMX`) · 운영 config.js v4.9.3 확인 |
| v4.9.2 | `815db5b` | 2026-10-27 21:33 | `hotfix/player-amv` | 병합 커밋 | 곡 데이터 + 프론트 표기 · Vercel 프로덕션 success · 운영 config.js v4.9.2 확인 · data `3d1d5f7` |
| v4.9.1 | `0fe9dec` | 2026-10-27 20:37 | `hotfix/tws-pc-popup` | 병합 커밋 | 프론트만 · Vercel 프로덕션 READY(`dpl_HiNDBXVWusoRssAEJt88HvSLvsod`) · 운영 config.js v4.9.1 확인 |
| v4.9.0 | `2cad9f5` | 2026-10-27 17:45 | `hotfix/self-reply-fill` | 병합 커밋 | 마이너(새 등급 첫 적용) · 배포 backend 00188 · telegram 00127 · Scheduler 3잡 · 큐 mewtype-gapfill · mewtype-daily · Vercel(main 푸시) |
| v4.8.6 | `576ae34` | 2026-10-26 23:54 | `hotfix/archive-split` | 병합 커밋 | Cloud Run backend 00186 · telegram 00126 · 데이터 첫 이전 data `f33db54`+`fd46576` · ops `9260c86`+`5a83fed` |
| v4.8.5 | `8d96f1d` | 2026-10-26 16:29 | `hotfix/text-cursor` | 병합 커밋 | Vercel 배포 success 확인(프론트만) |
| v4.8.4 | `8e0bb69` | 2026-10-25 17:11 | `hotfix/footer-version-reset` | 병합 커밋 | Vercel 배포 READY 확인(프론트만) |
| v4.8.3 | `f5ac029` | 2026-10-25 16:38 | `hotfix/player-mv` | 병합 커밋 | Vercel 배포 READY · Cloud Run backend 00184 · telegram 00125 · data `37f5153` |
| v4.8.2 | `e1c3dc7` | 2026-10-25 15:08 | `hotfix/queue-focus` | 병합 커밋 | Vercel 배포 READY 확인 |
| v4.8.1 | `b7795fd` | 2026-10-25 02:35 | `hotfix/omakase-listened` | 병합 커밋 | Vercel 배포 READY 확인 |
| v4.8.0 | `120e6b8` | 2026-10-24 19:38 | `feat/micro-interactions` | 병합 커밋 | 기능(마이너) · Vercel 배포 READY 확인 |
| v4.7.6 | `957283f` | 2026-10-24 18:34 | `hotfix/player-edge-tuck` | 병합 커밋 | Vercel 배포 READY 확인 |
| v4.7.5 | `a919347` | 2026-10-24 17:49 | `hotfix/notice-bar-new` | 병합 커밋 | Vercel 배포 READY 확인 · 브랜치 작업이 커밋 안 된 채 남아 v4.7.2 ~ v4.7.4 에서 빠졌던 것 |
| v4.7.4 | `324ba4e` | 2026-10-24 16:13 | `hotfix/tweet-gap-fill` | 병합 커밋 | v4.7.3 과 함께 배포 |
| v4.7.3 | `839a606` | 2026-10-24 13:56 | `hotfix/live-info-date` | 병합 커밋 | PR #83 · `hotfix/live-name-solo` 커밋을 옮겨 와 함께 |
| v4.7.2 | `975b6a2` | 2026-10-24 12:21 | `hotfix/preview-auto-edit` | 병합 커밋 |  |
| v4.7.1 | `2b70451` | 2026-10-23 18:02 | `hotfix/live-group-keep` | 병합 커밋 |  |
| v4.7.0 | `1ed68a8` | 2026-10-23 12:57 | `feat/notice-categories` | 병합 커밋 |  |
| v4.6.4 | `334b239` | 2026-10-22 16:02 | `hotfix/notice-board` | 병합 커밋 |  |
| v4.6.0 | `477e35e` | 2026-10-19 19:14 | `feat/v4.6.0-theme` | 병합 커밋 |  |
| v4.6.3 | `1f1df50` | 2026-10-22 01:10 | `hotfix/notice-next-lines` | 병합 커밋 |  |
| v4.6.2 | `2d8f735` | 2026-10-22 00:56 | `hotfix/notice-timing` | 병합 커밋 | v4.6.1 브랜치 위에서 만듦 |
| v4.6.1 | `62c8527` | 2026-10-22 00:55 | `hotfix/groq-429` | 병합 커밋 | 핫픽스 번호 새 규칙(main 의 최근 기능 번호에 잇기) 첫 적용 — 브랜치 첫 커밋 제목은 v4.5.12 |
| v4.5.11 | `5cd1440` | 2026-10-22 00:13 | `hotfix/gacha-banner` | 병합 커밋 | 병합 커밋 제목에 PR 번호(#77)가 빠졌다 |
| v4.5.10 | `96a1e94` | 2026-10-21 21:59 | `hotfix/game-collab-notice` | 병합 커밋 | 브랜치에서 만들 때는 v4.5.9 — v4.5.9 를 `hotfix/ocr-fallback` 이 먼저 가져가 v4.5.10 으로 바꿈(`690ba3a`) |
| v4.5.9 | `685168f` | 2026-10-21 21:25 | `hotfix/ocr-fallback` | 병합 커밋 | 브랜치 커밋 제목은 v4.5.10(잠정) — 병합 직전 운영자 결정으로 v4.5.9 로 당김(작업 중인 `hotfix/game-collab-notice` 가 v4.5.10) |
| v4.5.8 | `bc05ec3` | 2026-10-20 21:36 | `hotfix/ring-minutes` | 병합 커밋 | 두 번에 나뉘어 들어옴(`hotfix/king-arrive` `a5fca00` → 추가분 `hotfix/ring-minutes`) — 태그를 처음 `a5fca00` 에 붙였다가 마지막 코드 병합으로 옮김 |
| v4.5.7 | `8d0b525` | 2026-10-19 21:09 | `hotfix/halfwidth-kana-disclaimer-hover` | 병합 커밋 |  |
| v4.5.6 | `3ffe69b` | 2026-10-19 20:45 | `hotfix/player-omakase-tt-countdown` | 병합 커밋 |  |
| v4.5.5 | `c275bbb` | 2026-10-19 15:37 | `hotfix/own-broadcast-reason` | 병합 커밋 |  |
| v4.5.4 | `6c5078c` | 2026-10-19 15:16 | `hotfix/web-analytics` | 병합 커밋 |  |
| v4.5.3 | `c0dbe1b` | 2026-10-19 14:53 | `hotfix/banner-date-evidence` | 병합 커밋 |  |
| v4.5.2 | `34da3f6` | 2026-10-19 14:17 | `hotfix/websub-burst` | 병합 커밋 |  |
| v4.5.1 | `3690693` | 2026-10-19 13:20 | `hotfix/king-leave-fade` | 병합 커밋 |  |
| v4.5.0 | `b1280ea` | 2026-10-19 13:05 | `feat/pubsub-websub` | 병합 커밋 |  |
| v4.4.0 | `d75a1e9` | 2026-10-18 00:56 | `feat/board-view-toggle` | 병합 커밋 |  |
| v4.3.6 | `a002b43` | 2026-10-18 00:34 | `hotfix/banner-tabs-mobile` | 병합 커밋 |  |
| v4.3.5 | `4ddfbbc` | 2026-10-17 23:04 | `hotfix/banner-tabs` | 병합 커밋 |  |
| v4.3.4 | `6a595cd` | 2026-10-17 22:04 | `hotfix/nameplate-bubble` | 병합 커밋 |  |
| v4.3.3 | `cfddbbc` | 2026-10-17 21:42 | `hotfix/banner-all-bands` | 병합 커밋 |  |
| v4.3.2 | `4622988` | 2026-10-17 02:08 | `hotfix/live-membership-probe` | 병합 커밋 |  |
| v4.3.1 | `f0ffa95` | 2026-10-16 11:22 | `feat/v4.3.1-nonoka-king` | 병합 커밋 |  |
| v4.3.0 | `0711017` | 2026-10-15 11:23 | `feat/v4.3.0-error-bus` | 병합 커밋 |  |
| v4.2.4 | `9731d0c` | 2026-10-14 16:40 | `fix/v4.2.4-translation-prompt` | 병합 커밋 |  |
| v4.2.3 | `41c81d4` | 2026-10-09 15:00 | `fix/v4.2.3-admin-src-link` | 병합 커밋 |  |
| v4.2.2 | `827c9f1` | 2026-10-09 00:14 | `feat/v4.2.2-pc-tabs` | 병합 커밋 |  |
| v4.2.1 | `d271ec5` | 2026-10-09 00:01 | `fix/v4.2.1-dock-queue` | 병합 커밋 |  |
| v4.2.0 | `60af093` | 2026-10-08 23:34 | `feat/v4.2.0-player-button` | 병합 커밋 |  |
| v4.1.0 | `3a5eb2b` | 2026-10-05 23:58 | `feat/v4.1.0-timetable` | 병합 커밋 |  |
| v4.0.11 | `c7328fc` | 2026-10-08 22:11 | `fix/v4.0.11-collapse-punct-runs` | 병합 커밋 |  |
| v4.0.10 | `554cff7` | 2026-10-08 00:31 | `fix/v4.0.10-skip-plain-upload` | 병합 커밋 |  |
| v4.0.9 | `c666314` | 2026-10-07 22:51 | `fix/v4.0.9-url-no-scheme` | 병합 커밋 |  |
| v4.0.8 | `c8ed48a` | 2026-10-06 19:36 | `fix/v4.0.8-membership-per-time` | 병합 커밋 | #58(기능 보강) + #62(핫픽스) 한 번호, 뒤의 #62 |
| v4.0.7 | `64893f4` | 2026-10-05 20:47 | `fix/v4.0.7-text-announce-gate` | 브랜치 안 커밋 (병합 `a928295`) | #58 에 v4.0.8 기능 보강이 섞여 브랜치 안 커밋 |
| v4.0.6 | `791526f` | 2026-10-04 13:05 | `fix/v4.0.6-notice-url-tilde` | 병합 커밋 |  |
| v4.0.5 | `1329eda` | 2026-10-04 10:13 | `fix/v4.0.5-popup-pin-notice-body-ko` | 병합 커밋 |  |
| v4.0.4 | `b598bd4` | 2026-10-04 01:40 | `fix/v4.0.4-report-popup` | 병합 커밋 |  |
| v4.0.3 | `cc2abe6` | 2026-10-04 01:12 | `fix/v4.0.3-timeline-drag` | 병합 커밋 |  |
| v4.0.2 | `93cc034` | 2026-10-04 01:05 | `fix/v4.0.2-report-now-shade` | 병합 커밋 |  |
| v4.0.1 | `a1e544a` | 2026-10-04 00:52 | `fix/v4.0.1-admin-login` | 병합 커밋 |  |
| v4.0.0 | `370ada1` | 2026-10-04 00:44 | `v4a` | 병합 커밋 |  |
| v3.9.0 | `285039c` | 2026-09-25 02:59 | `fix/v3.9-tweet-loss-defense` | 병합 커밋 |  |
| v3.8.10 | `6af6db7` | 2026-09-25 15:44 | `fix/v3.8.10-renumber` | 병합 커밋 | 코드는 #48(v3.9a 로 잘못 매겨 병합), #49 에서 번호 정정 — 정정 뒤 것 |
| v3.8.9a | `4b176e4` | 2026-09-23 13:41 | `fix/v3.8.9-followup-monitor-ui` | 브랜치 안 커밋 (병합 `01b8284`) | 아래 「후속 패치 표기」 대응표 |
| v3.8.9 | `13526d2` | 2026-09-23 12:12 | `fix/v3.8.9-monitor-all-period` | 병합 커밋 |  |
| v3.8.8 | `81cad17` | 2026-09-23 00:44 | `main` | main 직접 커밋 | 커밋에 번호 없음 — `e360962` 가 v3.8.8 로 기록 |
| v3.8.7a | `a557918` | 2026-09-22 23:36 | `fix/v3.8.7-monitor-live-fixes` | 브랜치 안 커밋 (병합 `9d57a4f`) | 아래 「후속 패치 표기」 대응표 |
| v3.8.7 | `0007d29` | 2026-09-22 23:32 | `fix/v3.8.7-monitor-live-fixes` | 브랜치 안 커밋 (병합 `9d57a4f`) | 병합 #41 에 v3.8.7a 가 같이 들어가 브랜치 안 커밋 |
| v3.8.6a | `12dd80e` | 2026-09-22 22:59 | `fix/v3.8.6-collab-llm-gate` | 브랜치 안 커밋 (병합 `b5930ad`) | 대응표 — v3.8.5a 와 같은 커밋 |
| v3.8.6 | `19e52e9` | 2026-09-22 21:36 | `fix/v3.8.6-collab-llm-gate` | 브랜치 안 커밋 (병합 `b5930ad`) | 병합 #40 에 v3.8.6a 가 같이 들어가 브랜치 안 커밋 |
| v3.8.5a | `12dd80e` | 2026-09-22 22:59 | `fix/v3.8.6-collab-llm-gate` | 브랜치 안 커밋 (병합 `b5930ad`) | 대응표 — v3.8.6a 와 같은 커밋 |
| v3.8.5 | `5783be4` | 2026-09-22 16:20 | `fix/v3.8.5-monitor-monthly-yearly` | 병합 커밋 |  |
| v3.8.4c | `652988d` | 2026-09-22 15:12 | `fix/v3.8.4-yt-push-relay` | 브랜치 안 커밋 (병합 `95fb687`) | 아래 「후속 패치 표기」 대응표 |
| v3.8.4b | `78bf871` | 2026-09-22 14:01 | `fix/v3.8.4-yt-push-relay` | 브랜치 안 커밋 (병합 `95fb687`) | 아래 「후속 패치 표기」 대응표 |
| v3.8.4a | `5400812` | 2026-09-22 13:42 | `fix/v3.8.4-yt-push-relay` | 브랜치 안 커밋 (병합 `95fb687`) | 아래 「후속 패치 표기」 대응표 |
| v3.8.4 | `5fbb299` | 2026-09-22 13:07 | `fix/v3.8.4-yt-push-relay` | 병합 커밋 |  |
| v3.8.3 | `354f9fe` | 2026-09-21 22:04 | `fix/v3.8.3-own-channel-collab` | 병합 커밋 |  |
| v3.8.1 | `817d217` | 2026-09-19 21:22 | `fix/v3.8.1-tweet-layout` | 병합 커밋 |  |
| v3.8.0 | `f1d95e9` | 2026-09-19 20:41 | `main` | main 직접 커밋 |  |
| v3.7.4 | `0721d50` | 2026-09-19 18:23 | `fix/v3.7.4-video-thumbnail` | 병합 커밋 |  |
| v3.7.3 | `47cd459` | 2026-09-19 18:14 | `fix/v3.7.3-yt-member-live` | 병합 커밋 |  |
| v3.7.2 | `dc80801` | 2026-09-19 16:16 | `fix/v3.7.2-tweet-24h-monitor-live` | 병합 커밋 |  |
| v3.7.1 | `3018df6` | 2026-09-17 15:26 | `feat/v3.7.1-improvisation` | 병합 커밋 |  |
| v3.7.0 | `b07d7b5` | 2026-09-17 11:27 | `main` | main 직접 커밋 | 이 문서 v3.7 항목이 가리키는 커밋(제목은 `fix(monitor)`) |
| v3.6.0 | `c30705c` | 2026-09-17 00:06 | `main` | main 직접 커밋 |  |
| v3.5.5 | `7ffd79c` | 2026-09-16 15:38 | `main` | main 직접 커밋 |  |
| v3.5.4 | `9d26efb` | 2026-09-16 15:30 | `main` | main 직접 커밋 |  |
| v3.5.3 | `15281ca` | 2026-09-16 11:12 | `main` | main 직접 커밋 | 커밋엔 v3.6.0 — 5분 뒤 v3.5.3 으로 정정(`8744124`) |
| v3.5.2 | `87d94f2` | 2026-09-15 20:52 | `main` | main 직접 커밋 |  |
| v3.5.1 | `17e190d` | 2026-09-15 17:42 | `feat/v3.5.1-monitor-full-and-daybound` | 병합 커밋 |  |
| v3.5.0 | `2d52afa` | 2026-09-15 16:50 | `feat/v3.5.0-monitor-log-step3` | 병합 커밋 |  |
| v3.4.14 | `6413073` | 2026-09-15 13:06 | `main` | main 직접 커밋 |  |
| v3.4.13 | `a674b81` | 2026-09-15 10:12 | `fix/v3.4.13-push-monitor-dashboard-accuracy` | 병합 커밋 |  |
| v3.4.12 | `5a79b22` | 2026-09-15 09:15 | `fix/v3.4.12-push-monitor-code-repo` | 병합 커밋 |  |
| v3.4.11 | `b62b4f9` | 2026-09-15 00:58 | `main` | main 직접 커밋 |  |
| v3.4.10 | `9ef4f58` | 2026-09-15 00:45 | `main` | main 직접 커밋 |  |
| v3.4.9 | `5c58ad5` | 2026-09-15 00:39 | `main` | main 직접 커밋 |  |
| v3.4.8 | `5602c5d` | 2026-09-15 00:34 | `main` | main 직접 커밋 |  |
| v3.4.7 | `e723c30` | 2026-09-14 23:45 | `main` | main 직접 커밋 |  |
| v3.4.6 | `5a8146c` | 2026-09-14 23:06 | `main` | main 직접 커밋 | v3.4.6 커밋 2개 중 뒤의 것 |
| v3.4.5 | `a0e8b7f` | 2026-09-14 21:12 | `fix/v3.4.5-ingest-personal-channel` | 병합 커밋 |  |
| v3.4.4 | `0b379c4` | 2026-09-14 20:30 | `main` | main 직접 커밋 |  |
| v3.4.3 | `d037bd7` | 2026-09-14 19:59 | `main` | main 직접 커밋 |  |
| v3.4.2 | `fd4f269` | 2026-09-14 17:10 | `fix/v3.4.2-push-monitor-followups` | 병합 커밋 |  |
| v3.4.1 | `2d9bcb2` | 2026-09-14 16:54 | `fix/v3.4.1-push-monitor-mobile-color` | 병합 커밋 |  |
| v3.4.0 | `3553603` | 2026-09-14 15:29 | `feat/v3.4-push-monitor-control` | 병합 커밋 |  |
| v3.3.0 | `06bbdc1` | 2026-09-14 00:25 | `main` | main 직접 커밋 |  |
| v3.2.2 | `01a4a46` | 2026-09-13 23:57 | `main` | main 직접 커밋 |  |
| v3.2.1 | `bf70e05` | 2026-09-13 23:03 | `main` | main 직접 커밋 |  |
| v3.2.0 | `6aa17d9` | 2026-09-13 22:51 | `feat/v3.2.0-cast-ocr` | 병합 커밋 | 크로스오버 OCR 병합(v3.1.4 와 별개) |
| v3.1.21 | `f133409` | 2026-09-13 22:35 | `main` | main 직접 커밋 |  |
| v3.1.20 | `4e0566c` | 2026-09-13 21:47 | `main` | main 직접 커밋 | 커밋에 번호 없음 — 이 문서 소급 기재(`53930f3`)와 내용 일치 |
| v3.1.19 | `fcd5bf5` | 2026-09-13 21:27 | `main` | main 직접 커밋 | 커밋에 번호 없음 — 이 문서 소급 기재(`53930f3`)와 내용 일치 |
| v3.1.18 | `48ac75a` | 2026-09-13 21:25 | `main` | main 직접 커밋 |  |
| v3.1.17 | `43fc657` | 2026-09-13 13:45 | `fix/v3.1.17-untracked-channel-drop` | 병합 커밋 |  |
| v3.1.16 | `4ee26fa` | 2026-09-13 13:29 | `fix/v3.1.16-glossary-simplify` | 병합 커밋 |  |
| v3.1.15 | `2851be5` | 2026-09-13 13:20 | `feat/v3.1.15-bandori-glossary` | 병합 커밋 |  |
| v3.1.14 | `549a1f3` | 2026-09-13 13:08 | `feat/v3.1.14-glossary-pinning` | 병합 커밋 |  |
| v3.1.13 | `d2936bb` | 2026-09-13 12:55 | `feat/v3.1.13-preview-title-translation` | 병합 커밋 |  |
| v3.1.12 | `8b3e658` | 2026-09-13 12:45 | `fix/v3.1.12-title-clip-mobile-marquee` | 병합 커밋 |  |
| v3.1.11 | `4c5e2b8` | 2026-09-13 12:36 | `fix/v3.1.11-collab-badge-squeeze` | 병합 커밋 |  |
| v3.1.10 | `c6d5a0a` | 2026-09-13 12:27 | `fix/v3.1.10-live-now-collab` | 병합 커밋 |  |
| v3.1.9 | `56662fa` | 2026-09-12 16:38 | `fix/v3.1.9-stretch-loop` | 병합 커밋 |  |
| v3.1.8 | `e873eb7` | 2026-09-12 01:56 | `fix/v3.1.8-translate-repeat-collapse` | 병합 커밋 |  |
| v3.1.7 | `8d7841b` | 2026-09-12 01:11 | `fix/v3.1.7-ingest-vxtwitter-priority` | 병합 커밋 |  |
| v3.1.6 | `172548e` | 2026-09-12 00:46 | `fix/v3.1.6-ingest-mojibake-recovery` | 병합 커밋 |  |
| v3.1.5 | `e701295` | 2026-09-12 00:25 | `fix/v3.1.5-mobile-visibility-refetch` | 병합 커밋 |  |
| v3.1.4 | `2a77f07` | 2026-09-11 23:54 | `feat/v3.2-group-channel` | 병합 커밋 | `feat/v3.2-group-channel` 병합 — 직후 v3.2.0 → v3.1.4 로 번호 정정(`6070f0e`) |
| v3.1.3 | `b9ddd9e` | 2026-09-10 17:23 | `main` | main 직접 커밋 |  |
| v3.1.2 | `866ebd6` | 2026-09-10 14:40 | `main` | main 직접 커밋 |  |
| v3.1.1 | `afa8a36` | 2026-09-10 13:48 | `main` | main 직접 커밋 |  |
| v3.1.0 | `5c06560` | 2026-09-10 13:23 | `feat/tweet-thread` | 병합 커밋 |  |
| v3.0.2 | `c8fd545` | 2026-09-10 11:17 | `feat/lane-header-nav` | 병합 커밋 |  |
| v3.0.1 | `500e85c` | 2026-09-10 10:25 | `fix/bugreport-20260910` | 병합 커밋 |  |
| v3.0.0 | `451d9a6` | 2026-09-10 01:42 | `main` | main 직접 커밋 |  |
| v2.8.5 | `070b47f` | 2026-09-07 23:18 | `feat/v2.8.5-notice-parser` | 병합 커밋 |  |
| v2.8.4 | `494a94f` | 2026-09-07 21:22 | `feat/v2.8.4-livewatch-early-10min` | 병합 커밋 |  |
| v2.8.3 | `9a06f26` | 2026-09-07 20:52 | `feat/v2.8.3-ingest-fallback-notice-edit` | 병합 커밋 |  |
| v2.8.2 | `4295936` | 2026-09-07 15:44 | `feat/v2.8.2-log-levels` | 병합 커밋 |  |
| v2.8.1 | `19fe57f` | 2026-09-07 15:27 | `feat/v2.8.1-personal-schedule` | 병합 커밋 |  |
| v2.8.0 | `bed2821` | 2026-09-07 14:13 | `feat/v2.8-personal-tweets` | 병합 커밋 |  |
| v2.7.1 | `4f71b5f` | 2026-09-07 01:52 | `docs/v2.7.1` | 병합 커밋 |  |
| v2.7.0 | `6d11bf0` | 2026-09-07 01:48 | `feat/v2.7-notice-outside-close` | 병합 커밋 | #21 ~ #25 로 나뉨(백엔드 · 프론트 · 수정 3건), 마지막 #25 |
| v2.6.1 | `dae247a` | 2026-09-06 23:05 | `feat/ingest-x-metadata` | 병합 커밋 | 커밋엔 `v2.3.x` — 이 문서 v2.6.1 항목(게시자 · 트윗 링크 수신)과 일치 |
| v2.6.0 | `fe3bc37` | 2026-09-06 22:58 | `feat/v2.6-collab-url` | 병합 커밋 |  |
| v2.5.2 | `0be4232` | 2026-09-06 19:56 | `feat/ingest-two-step` | 병합 커밋 |  |
| v2.5.1 | `52f40a6` | 2026-09-06 19:17 | `feat/ingest-two-step` | 브랜치 안 커밋 (병합 `0be4232`) | 한 PR(#15)에 v2.5.1 · v2.5.2 — 앞 버전은 브랜치 안 커밋 |
| v2.5.0 | `50eb380` | 2026-09-05 02:22 | `feat/v2.5-admin-commands` | 병합 커밋 | 같은 브랜치를 두 번 병합(#11 → #12), 뒤의 것 |
| v2.4.0 | `b0cceae` | 2026-09-03 22:28 | `feat/v2.4-collab-lane` | 병합 커밋 |  |
| v2.3.0 | `f3ee15e` | 2026-09-03 21:53 | `feat/x-relay-scheduled` | 병합 커밋 | 첫 병합 #5. 09-06 ECHO 수정(#13)은 v2.4 · v2.5 뒤라 제외 |
| v2.1.0 | `012609e` | 2026-08-31 23:25 | `v2.1` | 병합 커밋 |  |
| v2.0.0 | `02bb6b3` | 2026-08-31 20:37 | `v2.0` | 병합 커밋 |  |
| v1.0.0 | `6046c54` | 2026-08-30 19:28 | `main` | main 직접 커밋 |  |

## 버전별 상세

버전별로 무엇이 추가·변경·제거됐는지 내림차순으로 요약한다.

**번호 등급 (2026-10-27 확정 — 아래 「번호 올리는 기준」 · 「핫픽스 줄기 변경」 · 「브랜치 이름」 의 등급 부분을 대신한다)**: `vX.Y.Z` = **메이저 · 마이너 · 일반 패치**.
**일반 패치(Z)** = 버그 수정 · 작은 조정이고 **핫픽스는 일반 패치에 속한다**(`main` 의 가장 최근 X.Y 에 이어 붙임 — 2026-10-22 규칙 그대로).
**마이너(Y)** = **새 요소가 추가되는** 변경(새 화면 부품 · 새 기능) — 버그를 고치려다 새 요소가 들어가도 마이너. **메이저(X)** = **대규모 변화(인프라 포함)**.
등급은 브랜치 접두사가 아니라 들어간 내용으로 정한다(`hotfix/` 로 시작했어도 새 요소가 있으면 마이너). 애매하면 Claude 가 근거를 들어 제안하고 운영자가 정한다.
이미 붙인 번호 · 태그는 그대로 둔다. 첫 적용 = 자기 답글 보충 + 트윗 시트(`hotfix/self-reply-fill`) → 마이너(번호는 병합 때).

**후속 패치 표기 (2026-09-23 확정)**: vX.Y.Z 의 후속 패치는 **vX.Y.Z[a-z]** 로 붙인다(v3.8.9 → v3.8.9a →
v3.8.9b …). 커밋 메시지·PR 제목·코드 주석·문서 모두 같은 표기. 이 규칙 이전 표기 중 코드 주석 "v3.8.5 후속"은 v3.8.5a 로
바꿨고, "v3.8.7 후속" 주석 11곳은 실제로 v3.8.7 본 커밋(`0007d29`)·v3.8.8 커밋으로 올라간 코드라
"v3.8.7"로 바꿨다(사용자 결정). 이미 머지된 커밋 메시지는 그대로 둔다.

**번호 올리는 기준 (2026-09-25 확정)**: **핫픽스**(새 요소가 아닌 버그 수정)는 패치 번호 Z 만 올려 `v3.8.Z`
계열에 잇는다 — v3.9 배포 이후 핫픽스도 **v3.8.10**(v3.9a·v3.9.1 아님). **기능**(새 요소)일 때만 마이너 Y 를 올린다.
알파벳 접미사 `[a-z]` 는 **패치 분기가 발생할 때만** 쓴다(단순한 다음 핫픽스엔 안 붙임). v3.8.10 은 처음에
v3.9a 로 잘못 매겨 머지됐다가(`73d61dc`, 커밋 메시지는 그대로 둠) 이 기준으로 정정했다.

**핫픽스 줄기 변경 (2026-10-22 확정)**: 핫픽스는 **`main` 의 가장 최근 기능 번호에 이어** 패치 번호만 올린다(v4.6.0 뒤 = v4.6.1).
옛 규칙(옛 마이너 줄기에 잇기 — v3.8.10 · v4.5.6 ~ v4.5.11)은 번호 순서와 시간 순서가 어긋나 main 을 「v4.6.0 + 핫픽스 v4.5.11」 처럼 두 번호로 적어야 했다.
이미 붙인 번호 · 태그는 그대로 둔다. 첫 적용 = 429 핫픽스 v4.6.1(`hotfix/groq-429`).

**브랜치 이름 (2026-10-17 확정)**: 브랜치에는 **버전 번호를 쓰지 않는다**. 테스트 = `test/<이름>`, 핫픽스 = `hotfix/<이름>`.
접두사가 `hotfix/` 면 핫픽스 버전업(Z 만 올림), 그 외는 그때그때 사용자가 번호를 알려준다(2026-10-27 부터는 위 「번호 등급」 — 접두사가 아니라 내용으로). 이전에 만든 버전 번호 브랜치명(`feat/v4.3.0-…` 등)은 그대로 둔다.
첫 적용: `hotfix/live-membership-probe` = v4.3.2.

후속 순서는 **푸시된 시간순**. 이 규칙 이전 후속 패치의 대응(커밋 시각 기준, 이미 머지된 커밋 메시지는 그대로):

| 새 표기 | 커밋 | 시각(KST) | 원래 메시지 표기 |
|---|---|---|---|
| v3.8.4a | `5400812` | 09-22 13:42 | v3.8.4-후속 |
| v3.8.4b | `78bf871` | 09-22 14:01 | v3.8.4-후속2 |
| v3.8.4c | `652988d` | 09-22 15:12 | v3.8.4-후속3 |
| v3.8.5a | `12dd80e` | 09-22 22:59 | (코드 주석 "v3.8.5 후속" — 이 커밋에 함께 실림) |
| v3.8.6a | `12dd80e` | 09-22 22:59 | v3.8.6 후속 |
| v3.8.7a | `a557918` | 09-22 23:36 | v3.8.7 후속 |
| v3.8.9a | `4b176e4` | 09-23 13:41 | v3.8.9 후속 |

- **v4.11.25** (일반 패치, 2026-12-14, `hotfix/own-stream-guest`): 백엔드만(+ `config.js` 버전 표기). **배경.** 2026-12-14 22:30 KST 「BOMBANANA!」 3인(아라레 · 리츠 · 노노카) 콜라보를 셋이 각자 자기 채널에서 송출했는데, 노노카 레인에 카드가 둘 떴다 — 노노카 본인 영상(`_KY-FY0tVrc`)과 리츠 영상(`2fIxJpEiUfM`, `collab_with=["nonoka"]`). 원인: 16:21 노노카가 리츠 예고(「URL(律視点)」)를 인용해 「노노카도 방송 잡을 예정」이라 썼고, URL 확정 예고 경로의 `xtweet.resolve_url_host` 가 「다른 멤버 채널 영상 URL 을 올린 사람 = 게스트」로 LLM 확인 없이 넣었다(제목 이름 후보는 LLM 이 아라레 · 노노카 둘 다 「게스트 아님」 판정 — `llm_94c916fe5a`, 이 판정은 작성자 게스트에는 적용되지 않음). **변경.** `preview_build.drop_guests_with_own_stream`: 영상 카드의 게스트가 ±20분(`OWN_STREAM_GUEST_SEC`, 운영자 지정) 안에 자기 채널 영상이 있으면 게스트에서 뺀다(수집 · wake 마다, `build_preview` 섹션 3 뒤). **데이터 소급**: data `preview.json` 의 리츠 카드 `pv_36fa09fc` 에서 노노카를 뺌(아래 배포 기록). **검증**: `preview_build` self-test 추가(12-14 재현 · 21분 차 · URL 없는 자기 예고 · 다른 게스트 유지 · `build_preview` 경로) — 전체 통과, `handlers` · `xtweet` self-test 통과. **미확인**: `resolve_url_host` 의 작성자 게스트 자동 추가 자체는 그대로(자기 방송이 없으면 홍보 인용만으로 게스트가 된다). 코드는 백엔드 배포 뒤부터 동작. **배포 · 롤백**: 병합 `f870399`(PR #188, 2026-12-14 23:04 KST) · backend `mewtype-backend-00204-q59` · telegram `mewtype-telegram-00135-b4r`(2026-12-14 KST, webhook 재등록) · 롤백 대상 = backend `00202-wkn` · telegram `00134-5ph`(v4.11.24). 데이터 소급 = data 브랜치 `acbfcb1`(Contents API, `pv_36fa09fc` `collab_with` · `kind` → null).
- **v4.11.24** (일반 패치, 2026-12-04, `hotfix/recheck-used-tweet`): 백엔드만. **배경.** 2026-12-04 18:31 KST 리츠 오늘 23:00 예고(`pv_0e478cc1`, 공식 스케줄)가 생기자마자 「새 예고 재확인」(v4.11.21 `_recheck_new_items`)이 최근 24h 글을 다시 판정했고, 어제 12/03 21:11 「今日の配信はおやすみ」(이미 12/03 21:00 을 취소한 글, tweet `2128462227040776341`)를 LLM 이 「오늘(12/04)」로 읽어 23:00 예고를 「취소됨」으로 만들었다(ops `llm_actions.json` `llm_f3afc54c5c`). **변경.** `telegram_app._recheck_new_items`: ops `llm_actions.json` 의 `broadcast_change` 기록 중 실제로 예고를 취소 · 변경한 것(`undo` 있음, 반려 여부 무관)의 글 id(`input.tag` 의 tweet id · `input.tweet_ids`)는 재확인에서 뺀다. `_auto_edit_once_core` 의 취소 · 시각 변경 기록 `input` 에 판정한 글 id `tweet_ids` 를 남긴다. **검증**: `telegram_app` self-test 추가(tag · tweet_ids 두 형식, 기록에 tweet_ids 남음) — 전체 통과. **미확인**: 실제 Groq 경로 · 아직 취소에 쓰이지 않은 어제 글이 24h 안에 있으면 같은 날짜 오독은 남는다(프롬프트 기준 시각 보정은 보류). **배포 · 롤백**: 병합 `0c32fae`(PR #185, 2026-12-04 21:02 KST) · backend `mewtype-backend-00202-wkn` · telegram `mewtype-telegram-00134-5ph` · 롤백 대상 = backend `00200-67h` · telegram `00133-v2p`(v4.11.23).
- **v4.11.23** (일반 패치, 2026-12-03, `hotfix/late-platform`): 백엔드 + 프론트. **배경 사건 3건.** (1) 2026-12-03 아라레 06:30 예고(URL 없음)가 시작 +1시간(07:30 KST, `statemachine.NOURL_DROP_SEC`)에 out 되고, 07:44 에 시작한 방송(`xXMP1YCricM`, 74분 늦음)은 따로 카드가 생겼다. 운영자가 관리 페이지에서 예고를 다시 올렸으나 07:40 에 또 내려갔다. (2) 2026-11-28 아라레 인스타 라이브 예고(「本日23:00〜 … ｲﾝｽﾀﾗｰｲﾌﾞ」, `instagram.com/arale_yumemita`)가 YouTube 가 아니어서 소식 경로로 빠졌다. (3) 2026-12-02 유노 · 리츠 「パルカNEWS」 합동 방송이 검출되지 않았다 — 원인은 v4.11.21(fxtwitter 먼저) 이 병합 · 태그됐으나 **배포되지 않은 것**(Cloud Run 최신 = 11-23 v4.11.16 리비전 backend 00198 · telegram 00132). 이번 배포에 v4.11.21 이 함께 나간다. 로컬 재현(실제 fxtwitter · YouTube API · Groq): 리츠 호스트 + 유노 합동, upcoming → live 확인. **변경.** 백엔드: `preview.day_end` · `platform_until`(KST 03:50) · `hold_until` 신설, `cancel_until` 은 `day_end` 를 쓴다(동작 동일). `statemachine` 규칙 12: 시각 있는 URL 없는 예고는 `hold_until`(그날 끝 KST 04:00)에 out(로그 `nourl-dayend`), +1시간 out 폐지(`NOURL_DROP_SEC` 삭제). 플랫폼 예고는 검색 신호 없음, 03:50 out. `preview_build`: 늦게 시작한 같은 멤버 영상이 URL 없는 예고를 흡수(`_late_supersedes`: 영상 시각이 예정 −45분 ~ 그날 끝), 플랫폼 자리표시는 흡수 안 됨, 아카이브 기한 = `hold_until`(예전 `expires_at` ss+3h 대신). `handlers._scheduled_wake_times`: out 시각 = `hold_until`(플랫폼 예고는 검색 시각 없음). 플랫폼 예고: `xtweet.detect_platform`(URL 호스트 우선, 없으면 키워드 — instagram · bilibili · twitch · tiktok · twitcasting, 본문 YouTube URL 이 있으면 판정 안 함), `parse_schedule(platform_kw=True)`(11-28 원문엔 配信 이 없어 플랫폼을 찾았을 때만 키워드로 친다), `telegram_app._maybe_personal_schedule` 플랫폼 분기(소식 경로 건너뜀, DM 에 `(INSTAGRAM)`), `xtweet.merge_personal_schedule` 가 URL 없는 예고에 `platform`·`url` 을 붙임. 계약 A `platform` 필드 신설. 프론트: `time.PREP_MS` 10분 → **30분**(준비중 · 지각 기준 · 이후 예고 카드 공통), 도넛 **모래시계**(prep, 0~30분 · 「+n분」) → **지각 도넛**(30분 넘김: 멤버 이미지 + 「n분 / 지각」, 노노카는 옛 글자 그대로), PC 예고 블록 팝업 = 예고 카드(`todayCard`), 플랫폼 예고 = 시작 표시 없음(「HH:mm / 예고」 회색) · 태그 `INSTAGRAM` 등 · 주소로 링크 · 복사 말풍선 「주소를 복사했어요」. **등급**: 일반 패치(운영자 결정). **검증**: 모듈 self-test 추가 — `preview` · `statemachine` · `preview_build` · `xtweet` · `handlers`, 프론트 `time` · `timetable` · `longcopy` selfcheck. 아라레 12-03 재현(흡수 1개, 대조 3종), 11-28 인스타 원문 파싱 · 병합. 검증자(Claude) 재생: 백엔드 self-test 결과가 main 과 같음(`telegram_app` 후반 self-test 는 main 에서도 기존 테스트 코드 결함 `NameError: _tm_orig_make_gh` 로 멈춤 — 그래서 `_maybe_personal_schedule` 은 직접 재생), 12-03 실제 순서 `build_preview` 재생(22:30Z 에도 남음 → 22:50Z 영상 1개로 흡수, 아카이브 0) · 반례 5종, 11-28 원문 `_maybe_personal_schedule` 실제 Groq 1회 → 인스타 예고 등록 · 본인 예고 아님이면 소식 경로 · 플랫폼 아닌 비YouTube URL 은 소식 경로(회귀 없음), 로컬 서버 + Chrome 으로 가짜 데이터(−/+5 · +20 · +40 노노카 · +45 · 플랫폼) — PC 표 · 카드 보기 · 블록 팝업 카드 · 밝게 테마 · 390px 폭, 콘솔 오류 0. **미확인**: 실기기 iPhone 의 모래시계 · 지각 도넛, 노노카 PC 팝업 장식(카드의 `decorateCard` 로 바뀜), 실제 인스타 예고의 03:50 내림. **배포 · 롤백**: 병합 `3e1138c`(PR #183, 2026-12-03 12:54 KST) · backend `mewtype-backend-00200-67h` · telegram `mewtype-telegram-00133-v2p` · Vercel 프로덕션(main 푸시). 롤백 대상 = backend `00198-4xg` · telegram `00132-z6p`(v4.11.16 리비전 — v4.11.21 도 함께 되돌아간다) · 프론트 = v4.11.22 병합 `b4e7f36`.
- **v4.11.22** (일반 패치, 2026-11-29, `hotfix/donut-decimal`): 프론트만. 모바일 · 카드 보기 예고 도넛 타이머가 1시간 이상 남았을 때 시간을 내림(「7시간」)으로 보여 주던 것을 **소수 한 자리**(「7.2시간」, 정각이면 「7시간」)로 — 예고 블록 2번째 줄(`startsIn`)과 같은 규칙(`timetable.updateRing`). 「23.5시간」은 기본 글자 크기로 도넛 안쪽(46px)을 넘어(53px) 소수점이 있을 때만 글자를 한 단계 작게(`.is-dec`, `--rs` × 0.185 — 37.8px). 검증: 로컬(Playwright 390px, `tickTimetable` 에 시각을 넣어) 23.5 · 23 · 8.5 · 1.2시간 · 30분 글자 폭과 캡처 확인. 알려진 한계: 61분처럼 정각이 아닌데 반올림이 정수가 되면 「1.0시간」(예고 블록과 같음). 배포 · 롤백: 아래 태그 대조표 · 배포 기록.
- **v4.11.21** (일반 패치, 2026-11-26, `hotfix/cancel-judge`): 백엔드만(+ `config.js` 버전 표기). 2026-11-25 사건 — 유노가 개인 방송 22:00 을 쉬고 20:00 에 리츠와 외부 채널(파루월드 공식) 「パルカNEWS」 에 출연했는데, ① 합동 20:00 이 URL 이 있는데도 등록되지 않았고 ② 「今日の個人配信はお休み」 가 엉뚱하게 20:00(11-18 유노 출연 안내로 생긴 자리표시)을 취소했고 ③ 22:00 은 취소되지 않았다. 원인 · 수정: (1) vxtwitter 가 긴 글(note tweet)을 말없이 잘라 인용문 끝 YouTube URL 이 사라짐 → 트윗 조회를 **fxtwitter 먼저**(`vxtwitter.fetch_tweet`). (2) 외부 채널 참여 판정이 본문 · 한국어 이름만 봐 「참여 아님」 → 작성자 본인 글 · 일본어 정식 이름 · 인용문을 넘김(`llm.participation`). 외부 채널 영상도 게스트 이름 탐색, 같은 외부 영상을 다른 멤버가 올리면 합동으로 더함(`merge_video_confirmed`). (3) 영상 게스트 멤버의 자리표시도 흡수(`preview_build._supersedes` · `absorb_placeholders`, URL 예고 커밋 때 그 자리에서). (4) 새로 생긴 예고를 그 멤버의 최근 24h 글과 하나씩 대 보는 재확인(`_recheck_new_items`) — 취소 글보다 늦게 생긴 22:00. (5) 취소 · 변경 판정 후보 줄에 데이터 사실(합동 멤버 · 채널 종류, 새 필드 `video_channel_id`)을 붙임(`_cand_fact`). (6) 판정 앞 정규식 문(配信 · 변경어) 제거 — 후보가 있으면 글은 전부 판정(Groq 호출 증가). (7) 「취소됨」 예고는 판정 후보에서 뺌. 검증: self-test(vxtwitter · xtweet · preview_build · telegram_app · llm · admin_api · handlers · apply · writers), 실제 Groq 로 로컬 재생(실제 순서 11-18 → 11-25, 21회) — 20:00 유노 호스트 + 리츠 합동 · 18:44 취소 글이 20:00 유지 · 22:00 「취소됨」. 판정 실험(`_local/cancel-judge-discussion/`, Codex · agy 의논 포함): 사실 표시 없이 유노 호스트 20:00 오취소 8/8 → 사실 표시 0/8, 진짜 취소 · 변경 3건 6/6 유지. 알려진 한계: 새 시각 없는 연기 미반영(정책 미정) · 출연 안내 때 방송 프레임이 없으면 텍스트 예고(게스트 없음) · 같은 입력에도 판정 흔들림(low). 배포 · 롤백: 아래 태그 대조표 · 배포 기록.
- **v4.11.20** (일반 패치, 2026-11-24, `feat/morning-tag`): 프론트만(`timetable.js` · `timetable.css`). 예고 시작(`scheduled_start`, 없으면 실제 시작)이 KST 05:00~10:59 인 방송에 **아침방송 태그**(하늘색 알약 + 노란 해, 글자 없음, `timetable.isMorning` · `.morning`)를 붙인다 — 오늘 카드 = 이미지 우하단 `[🔒] [☀] [종료 | PREMIERE | LIVE]`(상태 알약 항상 맨 오른쪽), PC 타임테이블 블록 = 썸네일 우하단 `[PREMIERE] [☀]`(상태 태그 항상 왼쪽). 시각 미정 제외, 늦게 시작해도 예고 시각 기준, 종료 시 회색 필터에 같이 흐려짐(운영자 결정). 해 색은 SVG 속성으로 직접(CSS 로 칠하면 검게 나와 시안에서 고침). 함께: `tt-blk--tight` 블록은 썸네일 PREMIERE 가 넘쳐 제목을 덮어 숨김(시각 옆 「프리미어」 유지), 썸네일(98px)보다 짧은 블록은 썸네일을 `max-width: 100%` 로 줄여 우하단 태그가 잘리지 않게. 등급: 새 화면 요소라 마이너를 제안했으나 운영자가 일반 패치로 결정. 검증: `timetable.selfcheck.mjs` 66/66(8건 추가), 로컬 Chrome(운영 데이터 일부를 아침 시각으로 바꾼 서버, PC 어둡게) — 해 노란색 · 순서 · 좁은/짧은 블록 안 태그 · 콘솔 오류 없음. PR #178. 배포(2026-11-24 23:04 KST): Vercel `dpl_9eFbvkvmLEQBHhGHPisJoEm3nKth`. 롤백: 프론트 이전 main `1e8bfb1`(v4.11.19). 미확인: 밝게 테마 · 모바일 · 실기기.
- **v4.11.19** (일반 패치, 2026-11-24, `hotfix/tt-start-pos`): 프론트만(`timetable.js` · `timetable.css`). PC 테이블 보기에서 종료 시각을 모르는 블록(예정 · 방송 중)은 고정 폭 250(트랙 888 기준 ≈ 6.75시간)이라, 21:15 이후 시작하면 익일 04:00 끝을 넘는다는 이유로 `layoutRow` 가 블록 전체를 왼쪽으로 당겼다(v4.1.0 부터). 운영자 제보 — 아라레 23:30 예고가 21시대, 유노 22:03 · 노노카 21:30 LIVE 도 실제보다 앞에 그려짐. 시작 위치는 항상 실제 시각, 끝에 걸리면 폭만 04:00 까지로 줄이고, 고정 폭보다 좁아진 블록은 `tt-blk--tight`(썸네일 98 → 36px)로 시각 · 카운트다운 글자 칸을 남긴다. 검증: `timetable.selfcheck.mjs` 58/58(4건 추가), 로컬 Chrome(운영 데이터) — 아라레 23:30 · 유노 22:03 · 노노카 21:30 블록이 시간축과 일치. PR #176. 배포(2026-11-24 22:43 KST): Vercel `dpl_CJpCD1X1Xkp8tQX8Xf9iQRwUXpNK`. 롤백: 프론트 이전 main `6948c41`(v4.11.18b). 미확인: 실기기.
- **v4.11.18b** (일반 패치, 2026-11-24, `hotfix/today-fold-open`): 프론트만(`render.js` · CSS). PC 카드 보기에서 칸이 3개 이상인 레인의 셋째 카드가 오늘 예고 고정 높이(칸 2개 + 다음 카드 30px, 나머지는 레인 안 스크롤 — v4.4.0 부터)에서 잘려 보였다. 접힌 상태 · 「이후 예고」 펼친 상태 모두(운영자 로컬 확인). 오늘 예고 영역을 5레인 모두 보드에서 가장 많은 칸 수(`--slots`, `render.js`)만큼 늘려 잘림 · 레인 안 스크롤을 없앰 — 펼친 목록 시작 높이도 5레인 같다. 스크롤 막대가 없어져 v4.11.18 의 `scrollbar-gutter: stable` 도 뺌(카드가 다시 레인 폭만큼). 대가: 한 레인이라도 칸이 많으면 보드 전체가 그만큼 길어진다. 검증: 로컬 Chrome 경우 주입(칸 3개 레인 2개) — 1254 · 1600px 접힘 · 펼침에서 5레인 잘림 0, 오늘 예고 영역 663 / 770px 일치, 펼친 목록 시작도 같은 높이. 운영자 지시로 18 번호에 포함. 배포(2026-11-24 22:08 KST): Vercel `dpl_5QbXBihQ3axmagqDBq8bRRfdPiKz`. 롤백: 프론트 이전 main `2bb4992`(v4.11.18a). 미확인: 운영 화면 브라우저 확인 · 실기기 iPhone Safari.
- **v4.11.18a** (일반 패치, 2026-11-24, `hotfix/donut-ratio`): 프론트만(CSS 한 줄). v4.11.18 도넛 비율 바로잡기 — PC 카드 보기 도넛을 카드 폭(`.tt-today__stack` 컨테이너)의 23% 로(`clamp(40px, 23cqi, 54px)`). 로컬 실측: 모바일 400 = 54 · 카드 보기 1050 = 40 · 1254 = 40 · 1400 = 46.5 · 1600 / 1718 / 1920 = 54px(카드 폭 236px), 한 화면 안에서는 모두 같은 크기. 배포(2026-11-24 22:00 KST): Vercel `dpl_5FNepQqkVdcwaPxQnxzGxnhsyMtA`. 롤백: 프론트 이전 main `d8b771b`(v4.11.18).
- **v4.11.18** (일반 패치, 2026-11-24, `hotfix/donut-same-size`): 프론트만(CSS · `timetable.js`). ① 도넛 타이머 크기 — 레인의 끝나지 않은 첫 카드(큰 카드)만 54px, 나머지 46px(PC 카드 보기 1100px 이하 44 / 40px)라 취소 카드가 첫 자리면 그 도넛만 커 보였다(운영자 제보 11-15, PR #165 의 「큰 카드 자리 옮기기」는 일반 도넛이 대신 커져 의도와 달라 대체). 운영자 결정: 한 화면 안에서는 모든 도넛이 같은 크기, 화면에 따라 자동 조절 — 기준 54px, PC 카드 보기는 레인 폭의 19.5%(`clamp(40px, 19.5cqi, 54px)`: 1600px 이상 54 · 1400 ≈ 48 · 1254 ≈ 42 · 1100 이하 40px), 모바일은 늘 54px, 도넛 안 글자도 비례. 큰 카드는 이제 제목 글자만 키운다. ② PC 카드 보기 「오늘 예고」 칸 격자(운영자 B안) — 내일 구분선(17px)과 낮은 안내 상자(61px)가 줄을 따로 차지해 둘째 카드가 레인마다 150 / 242 / 271px 로 어긋났다. 카드 · 빈 칸 = 카드 한 장 높이 칸, 칸 사이 26px, 구분선은 첫 내일 칸 위 간격 안에, 오늘이 비면 카드 크기 빈 칸, 3칸째부터 레인 안 스크롤. 스크롤 막대가 생긴 레인만 카드가 좁아져(182 → 176px) 줄이 어긋나던 것도 `scrollbar-gutter: stable` 로 막음. 모바일은 그대로. 검증: 프론트 self-check 전부 · 로컬 Chrome(운영 데이터 + 주입) — 도넛 모바일 400 · PC 카드 보기 1050 / 1254 / 1400 / 1600px 실측, 칸 격자 경우 4가지(오늘 2 · 내일 1 · 내일 2 · 오늘 2 + 내일 1) + 없음을 5레인에 주입해 칸 시작 48 / 250 / 452px 일치, 모바일 5경우 캡처(아티팩트 「오늘 예고 B안 경우별」). 보류: PR #165 의 「접힌 종이」(이후 예고 펼친 칸) — 운영자 보류 결정. 배포(2026-11-24 21:56 KST): Vercel `dpl_CfzYjFzcBoxVAYx96nETPNDvtX8m`. 운영 확인에서 도넛이 넓은 화면(1718px)에서도 46px — 칸 격자용 `.tt-today__stack` 컨테이너가 레인보다 가까워 cqi 가 카드 폭(236px)으로 재졌다(로컬 도넛 실측은 칸 격자 넣기 전에 했다). → v4.11.18a. 롤백: 프론트 이전 main `443bffc`(v4.11.17a). 미확인: 실기기 iPhone Safari.
- **v4.11.17a** (일반 패치, 2026-11-24, `hotfix/search-focus-tint`): 프론트만(CSS). v4.11.17 ⑤ 검색창의 후속 — 누르면 커서 깜박임과 함께 검색 상자 바탕이 0.22초 동안 부드럽게 바뀌어 입력 중임을 알린다(마이크로 인터랙션, 운영자 요청). 테두리 · 윤곽선은 v4.11.17 대로 없음. 색 토큰 `--mp-search-on`: 어둡게 = `color-mix(--mp-accent 10%, --color-bg)`(≈#1f1e2a — 처음엔 #08080b 로 더 짙게 했으나 바탕 #101015 와 차이가 안 보여 운영자가 보랏빛으로 결정), 밝게 = `#e7e4f3`(바탕 #f5f4fb 보다 짙게). `prefers-reduced-motion` 이면 전환 없음. 검증: 로컬 Chrome 실제 클릭 · computed style(어둡게 rgb(16,16,21) → 보랏빛, 밝게 rgb(245,244,251) → rgb(231,228,243), 윤곽선 none). 배포(2026-11-24 KST): Vercel `dpl_HkNnoSCJK1cAyHVDGsa6rbnnY74U`(운영 config.js v4.11.17a · 검색창 포커스 색 확인). 롤백: 프론트 이전 main `185450f`(v4.11.17). 미확인: 실기기 iPhone Safari.
- **v4.11.17** (일반 패치, 2026-11-24, `hotfix/ui-polish`): 프론트만. 「AI 가 만든 티」 정리(unslop 스킬 감사 → 운영자가 5가지 골라 적용) + 플레이어 검색창. ① 썸네일 자리 · 회원 전용 칩 · 회원 전용 알약의 이모지(📺 🔒)를 선 아이콘으로(`js/icons.js` 새 파일 `lineIcon`, 굵기 1.5 · 글자색 — `render.js` · `timetable.js` · `card.css` · `timetable.css`). ② 타임테이블 「지금」 선의 붉은 번짐 제거. ③ 소식 램프 — 깜빡임 · 번짐 제거, 켜진 점만. 램프 조건은 그대로 「날짜가 오늘(D-0)인 소식 있음」(새 소식은 분류 칩 점이 따로 알림). ④ 재생 불가 안내 끝 느낌표 제거. ⑤ 플레이어 곡 검색창을 눌러도 윤곽선(`.mp-pop :focus-visible` 2px)과 테두리 보라 강조 없이 커서만(PC · 모바일 공통, 운영자 요청). 감사에서 함께 찾았지만 운영자가 빼기로 한 것: NEW 알약 광택 · 트윗 배지 점프 · LIVE 알약/배지 번짐 · 모바일 라이브 점 번짐(그대로). 검증: 프론트 self-check 16개 · 로컬 Chrome — 데이터 사본(회원 전용 · 오늘 소식 · 썸네일 없는 이후 예고를 넣음)으로 원본/수정본 같은 자리 캡처(PC 1440 · 모바일 400 iframe), 검색창 PC · 모바일 실제 클릭(윤곽선 none · 테두리 #34343f, 모바일 검색 모드 유지). 열린 PR #165(취소 도넛 크기)는 이 번호를 먼저 썼으므로 병합 시 v4.11.18. 배포(2026-11-24 20:41~ KST): Vercel `dpl_BYiJX3wrMxh8sZ9cKhKYpaupcghQ`(운영 config.js v4.11.17 · 검색창 · 램프 확인). 롤백: 프론트 이전 main `f0ab9a8`(v4.11.16, Vercel `dpl_8QiSdyvSkqUyoiMbK79sNFe81kGP`). 미확인: 실기기 iPhone Safari.
- **v4.11.16** (일반 패치, 2026-11-23, `hotfix/duration-nextrow`): 백엔드 + 프론트. ① 방송 길이가 길게 보이던 버그 — 끝난 시각을 저장하지 않아 프론트가 「end 로 바꾼 시각」(감지 지연) · 「보관 시각」(end 창 30분 뒤)으로 쟀다. 노노카 11-23 방송(실제 8시간 11분, YouTube actualEndTime 10:26:14Z)이 「525분」으로 보였다. 예고에 `actual_end` 를 붙이고(`preview.mark_end` — YouTube actualEndTime 우선, 없으면 end 로 바꾼 시각, 다시 live 면 지움; `preview_build` 세 곳 · `xtweet` 한 곳) 타임테이블 · 오늘 카드가 먼저 쓴다(옛 기록은 예전처럼). 도넛 글자 형식은 「N분」 그대로(운영자 결정 — 「H시간 / M분」 두 줄 시안은 반려). ② 플레이어 다음 곡 칸 높이가 첫 입장 · 재생목록 1곡 · 여러 곡마다 102 / 107 / 103.5px 로 달랐다 → 줄 높이 고정 · 첫 줄 보조 줄 자리 상시 · 점선 border → outline 으로 같은 높이(141.8px, 셔플 · 반복 포함). 데이터 소급(2026-11-23 23:3x KST, data 브랜치 직접 커밋): 오늘 끝난 방송 3건에 YouTube actualEndTime 을 `actual_end` 로 — `preview_archive.json` 노노카 · 미야코(`ab9f840`), `preview.json` 유노(`eb81b16`). 검증: 백엔드 self-test(preview · preview_build · xtweet · statemachine · handlers) · 프론트 self-check · 로컬 Chrome(500px 모바일 폭, 다음 곡 칸 6가지 상태). 배포(2026-11-23 23:55~ KST): 쓰기 `mewtype-backend-00198-4xg` · 접수 `mewtype-telegram-00132-z6p`(webhook 재등록) · Vercel `dpl_HKsZi4kU2HrJEkLr4XVGZNE6HGBp`. 롤백: 이전 리비전 `mewtype-backend-00196-z8d` · `mewtype-telegram-00131-hf6`, 프론트 이전 main `0a5551d`(v4.11.15). ③ 지각 규칙(운영자 결정) — 예정 시각 + 10분까지 「준비중」(노랑 · 느린 점멸), 그 뒤 「n분 지각」. 오늘 보드(도넛 · PC 블록)는 지나자마자 「지각」, 이후 예고 카드는 5분 유예였던 것을 `time.latePhase` 하나로 맞춤. 노노카 이스터에그(도넛 「행차 / 준비 중」 · 블록 「행차 준비」 · 「대기 +mm:ss」 · 단계 · 대신의 말)는 그대로 — 블록에 붙는 점멸만 끔. 검증: 로컬 Chrome 시각 당겨(+5분 · +12분, 시험용 노노카 예고 주입) 모바일 도넛 · PC 블록(1400px). 미확인: 실기기 iPhone Safari.
- **v4.11.15** (일반 패치, 2026-11-15, `hotfix/cancel-glow-purple`): 프론트만. ① 취소 글 글로우 색 민트 → 진보라(어둡게 #8A2BFF · 밝게 #5B0FD6 — 미야코 연보라 #8C69CE · 합동 보라와 채도 · 진하기로 구별), 1.5초 → 2.2초(0.26초에 가장 밝고 0.88초까지 유지 뒤 사라짐). ② 취소된 예고 도넛 원 안쪽에 레인 멤버 이미지(운영자가 준 디시콘 5장 → `src/frontend/assets/cx/<키>.webp` 112px, 각 3~9KB)를 42% 반투명으로, 링 밖으로 안 나가게 원형으로 자르고 글자 뒤에 깐다. 처음 볼 때 0.35초부터 나타남. 검증: 프론트 self-check 전부 · 로컬(운영 데이터 + 멤버별 시험 취소 카드) Chrome — PC 카드 보기 · 모바일 420px · 어둡게/밝게, 멤버 5명 트윗 시트 글로우 최대 순간. 시안 아티팩트: 글로우 · 도넛 이미지. 배포: Vercel `dpl_AbuQT7xfZbv8BPxv1nRMVirZYNPu`(2026-11-15 23:54 KST) — 운영 사이트에서 아라레 취소 도넛 이미지 · 진보라 색 확인. 롤백: 이전 main `3e045f1`(v4.11.14). 미확인: 실기기 iPhone Safari.

- **v4.11.14** (일반 패치, 2026-11-15, `hotfix/cancel-premiere`): ① 프리미어 오판정 수정 — 일반 라이브가 끝나는 순간 API 가 아직 live 인데 녹화본이 processed 라 프리미어로 잡혀 종료 카드에 노란 테두리가 남았다(11/14 리츠 `S6goI8Oatd8` · 미야코 `y_cKqP1zp64` · 아라레 `xBZHYX6-bFw`). 판정을 방송 전(upcoming)으로 한정. ② 프리미어 표시를 노란 테두리 → 금색 프리미어 태그(빛줄기는 태그 안에서만, `clip-path`)로 — 「1시간 이내」 호박색 테두리와 헷갈렸다. ③ 취소된 예고: 트윗으로 감지한 취소는 내리지 않고 `cancelled` 를 붙여 그날 끝(KST 04:00)까지 「취소됨」(도넛 회색 원 · 시각 취소선 · PC 블록 점선) — 누르면 트윗 시트에서 취소 글로 이동해 카드 안쪽이 민트 글로우(#19E3B1 — 멤버 5명 · 사이트 상태색과 겹치지 않는 색)로 한 번 크게 번쩍이고(카드 밖으로는 안 번짐) 원래대로 돌아간다. 관리 페이지 예고 내리기 · 내용 감지 취소에 「취소됨 표시하기 / 조용히 내리기」 선택(기본 조용히). 반려 = 표시 해제. 소급 = `scripts/restore_cancelled.py`(배포 뒤, 11/15 아라레 22:00 = `llm_b1fff50dcb`). 검증: self-test(preview · preview_build · youtube · telegram_app · admin_api · writers · xtweet · handlers · apply) · 프론트 self-check 전부 · 로컬 서버(운영 데이터 + 아라레 취소 · 유노 프리미어 덧입힘) Chrome 확인 — PC 블록 · 카드 보기 · 트윗 시트 이동 · 금색 태그. 미확인: 실기기 iPhone Safari, 실제 트윗 인입으로 취소 표시가 붙는 흐름(운영 Groq 호출 필요). 배포(2026-11-15 23:1x KST): 프론트 `cc36c67` · 백엔드 `mewtype-backend-00196-z8d`(이전 `00194-99q`) · 접수 `mewtype-telegram-00131-hf6`(이전 `00130-lw6`) · 웹훅 재등록. 배포 뒤 아라레 11/15 22:00 예고를 `scripts/restore_cancelled.py llm_b1fff50dcb --apply` 로 소급 표시(11/16 04:00 KST 까지). 확인: 14:20Z 수집 틱(새 리비전, 200 · 오류 없음)이 취소 카드를 그대로 유지(preview 변경 커밋 없음), 운영 사이트에서 블록 「✕ 취소됨」 · 누르면 트윗 시트 취소 글 · 안내 줄 확인. 롤백: 이전 main `5143b88`, 리비전은 위 이전 값.

- **v4.11.13** (hotfix, 2026-11-12, `hotfix/premiere-card`): Premiere previews use yellow borders and a yellow `PREMIERE` thumbnail badge on PC/mobile cards; timetable blocks use yellow borders. Backend carries `is_premiere` from YouTube into preview items and retains confirmed metadata. Validation: preview_build 17 scenarios; timetable 54 checks; render 16 checks; Chromium with actual Nonoka preview `AG9NYiX3RzQ`. Frontend production success (`BsETBc6DQysfLAyZuBb6NqVo3FAS`); backend deployed `mewtype-backend-00194-99q` (previous `mewtype-backend-00192-4cc`); shared preview schema also deployed to `mewtype-telegram-00130-lw6` (previous `mewtype-telegram-00129-48h`). Production light tick confirmed Nonoka `AG9NYiX3RzQ` as `is_premiere=true` on 2026-11-12 00:46 KST. Rollback: previous main `474a0f7`. Merge commit: see tag table.

- **v4.11.12** (일반 패치, 2026-11-11 — 브랜치 `hotfix/player-first-tab`, 프론트만, 운영자 지시 · 비교 아티팩트로 결정): **유메미타 플레이어 — 첫 탭 · 스크롤 없는 재생 바 · 오마카세 🎁 버튼 · 재생목록 탭 순번.** 기존 플레이어 UI 를 고친 정도라 일반 패치. 머지 커밋 `9de29ab`(PR #155, 2026-11-11 11:21) · Vercel 자동 배포 · 운영 `config.js` v4.11.12 · `player.js` `swapQTab` · `fitMarquee` 확인. 롤백 대상 = v4.11.11 병합 `766393e`. 병합 뒤 `feat/bg-dome` 을 시험 병합(푸시 안 함) — 충돌 없음 · selfcheck 27종 통과 · 폰 390 · PC 1280 헤드리스 스모크(페이지 오류 0, 플레이어 첫 탭 · 탭 배지 · 재생 바 스크롤 없음 · `#bgdeco` 있음).
  - 첫 진입 탭 = 1번째 탭(모바일 「재생 바」, PC 「곡 찾기」). 전엔 `st.tab` 초기값이 `songs` 라 모바일이 2번째 탭으로 시작했다.
  - 모바일 재생 바 탭은 스크롤하지 않는다(`.mp-play` `overflow:hidden`). 다음 곡은 화면 높이에 맞춰 3 → 1줄(`fitNext`), 1줄로도 넘치면 여백 · 간격만 줄인다(`.is-tight`, 글자 크기 그대로). 첫 줄 제목이 길면 무한 marquee(`fitMarquee`), 둘째 줄부터는 말줄임. 다음 곡 머리줄(「다음 곡 · 재생목록 n/m」)은 없앴다.
  - 모바일 재생 바 곡 정보: 오리지널은 밴드명 없이 「오리지널 · 날짜」, 한글 독음은 표시하지 않는다(PC 재생부는 그대로). 데이터는 그대로.
  - 오마카세: 기기와 상관없이 컨트롤 줄 끝의 🎁 동그란 버튼(40px). 말풍선은 PC = 버튼 아래 · 모바일 = 버튼 왼쪽. 말풍선 안 칩은 말풍선과 같은 계통의 진한 바탕 + 대비 글자(`--mp-chip-*`, 밝게 = theme.css).
  - 재생목록 탭: 비었으면 「(아이콘) 재생목록」, 1곡 이상이면 글자 대신 배지 「# n/M」(n = 현재곡 번호, 재생목록 밖 곡이면 –). 바뀔 때 짧은 움직임(`swapQTab`, 동작 줄이기면 바로).
  - 확인: 프론트 selfcheck 16종 · `node --check player.js` · Chrome(로컬 서버) 390×844 · 375×667 · 375×548 · 360×640 · 360×480 · 320×568 · PC 1100 ~ 1280 — 첫 탭, 다음 곡 줄 수(390 3줄 · 375×667 2줄 · 375×548 1줄 넘침 0), 긴 제목 marquee · 말줄임, 말풍선 위치(재생 바 칸 안), 칩 글자색(밝게 · 어둡게), 탭 배지(0곡 · 오마카세 · 다음 곡 · 마지막 곡 · 비우기 · 되돌리기 · 1곡 빼기), 320 폭까지 탭 한 줄. 헤드리스 Chromium 으로 탭 전환 움직임 캡처. **360×480 은 여전히 54px 넘침**(영상 칸이 큼) · 「# –/M」 상태와 **실기기(iPhone Safari 등) 미확인.** 구현 = 명세를 Haiku 에 맡기고 Claude 가 검토 · 수정(칩 글자색 우선순위 · 말풍선 위치).
  - **같은 번호 추가 병합**(2026-11-11, 브랜치 `hotfix/player-group-meta`, 운영자 지시로 버전업 없이 · 태그 이동 없음): 그룹 명의 곡(부른 멤버가 그룹뿐 — 오리지널 23곡 · 그룹 커버 5곡)은 모바일 재생 바 · 다음 곡 줄 · 곡 찾기 세부정보에서 그룹명을 숨긴다(`groupOnly`). 제목이 같은 곡은 표시 제목 뒤에 발매 연도(`disambiguateTitles` — 「唱(2024)」 · 「唱(2026)」, 데이터 그대로). 곡 찾기 세부정보는 열 맞춤 **발매일(YYYY-MM-DD) | 종류 | MV | 멤버**, 모바일 독음은 제목 줄 끝. v4.11.12 본 병합 때 SPEC 에서 빠졌던 「모바일 재생 바 곡 정보 줄임」 문장 복구. 확인: selfcheck(songs 76개 포함) · 헤드리스 Chromium 320 · 360 · 390 · PC 1280 — 열 x 좌표가 모든 줄에서 같음, 재생목록 번호와 겹침 없음, 페이지 오류 0. 병합 커밋 `834270d`(PR #157, 2026-11-11 12:54) · Vercel 자동 배포 · 운영 `songs.js` `disambiguateTitles` · `player.js` `groupOnly` 확인 · `config.js` v4.11.12 그대로.
- **v4.11.11** (일반 패치, 2026-11-04 — 브랜치 `hotfix/player-upnext`, 프론트만, 운영자 지시 · 초안 아티팩트 코멘트로 결정): **유메미타 플레이어 탭 정리 · 다음 곡 칸 · 생일 문구가 방송 예고를 덮던 문제.** 다음 곡 칸이 새로 생겼지만 기존 메인 콘텐츠(플레이어) UI 를 고친 정도라 일반 패치(운영자 판정 2026-11-04). 머지 커밋 `766393e`(PR #153, 2026-11-04 11:49) · Vercel 자동 배포 · 운영 `config.js` v4.11.11 확인. 롤백 대상 = v4.11.10 병합 `d871968`.
  - 탭 이름: 모바일 「재생」 → **「재생 바」**, PC 「곡 목록」 → **「곡 찾기」**(모바일과 같게). 고른 탭은 탭마다 다른 색(재생 바 분홍 · 곡 찾기 파랑 · 재생목록 보라), 곡 찾기 · 재생목록 탭에 아이콘.
  - 랜덤플리 오마카세로 곡을 뽑으면 모바일은 **재생 바 탭으로 이동**(전엔 재생목록 탭). PC 는 그대로.
  - **다음 곡 칸**(모바일 재생 바 탭, 컨트롤 아래): 이어서 재생될 3곡, 바로 다음 곡은 크게. 누르면 그 곡으로 이동. 셔플이면 「?????」(셔플 로직은 그대로).
  - 재생목록: 비어 있어도 머리줄(「0곡」 · 흐린 「비우기」)과 자리 줄 3개로 곡이 있을 때와 같은 모양. 재생목록 우물에만 보라 색조를 입혀 곡 찾기와 구별(PC · 모바일).
  - 생일: 보상을 받은 방문자의 일반 화면에서 「Happy Birthday. / 센고쿠 유노 · 11.04」 문구(`#bday-greet`, z-index 55)가 페이지를 연 지 4.8초 뒤 나타나 방송 예고 위를 덮었다 → `z-index: -1` 로 화면 요소 뒤(장면 바로 위). 온전히 보기에서는 화면 요소가 숨어 그대로 보인다.
  - 확인: 프론트 selfcheck 16종 통과 · `node --check player.js` · 헤드리스 Chromium(Playwright, 로컬 서버, 폰 390×844 어둡게 · 밝게 각 10항목 + PC 1440×900) — 탭 이름 · 빈 재생목록 모양(0곡 · 흐린 비우기 · 자리 줄 3개, 자리 줄에 밀어 빼기 대상 없음) · 다음 곡 순서 · 줄 눌러 이동 · 셔플 「?????」 · 마지막 곡 「이 곡이 끝나면 멈춥니다」 · 오마카세 → 재생 바 탭 · 탭 선택 색 · PC 탭 「곡 찾기 | 재생목록」 · PC 다음 곡 칸 숨김, 콘솔 오류 0. Chrome(PC 1920 폭, 보상 방문자)에서 문구 애니메이션을 불투명도 0.99 시점에 멈춰 타임테이블 · 예고 카드가 문구 위에 그려지는 것 확인. 보상 없는 첫 방문의 온전히 보기 인트로 뒤 문구는 수정 전(main)과 같은 화면. **실기기(iPhone Safari 등) 미확인.** 구현 = 명세를 Haiku 에 맡기고 Claude 가 검토 · 수정(재생목록 곡 줄 바탕 색조 · 「다음」 딱지 줄바꿈).
- **v4.11.10** (일반 패치, 2026-11-04 — 브랜치 `hotfix/bday-rewarded-open`, 프론트만, 운영자 지시): **보상을 받은 방문자는 유노 생일 인트로 없이 화면을 바로 연다.** 전엔 보상 여부와 상관없이 방문마다 19초 인트로(암전 → 첫 드럼 → 공개)를 온전히 보기로 봐야 스케줄 화면에 닿았다. 머지 커밋 `d871968`(PR #151, 2026-11-04 10:38) · Vercel 프로덕션 success · 운영 `config.js` v4.11.10 확인. 롤백 대상 = v4.11.9 추가 병합 `0f0f6f9`.
  - `birthdayui.js setup` 이 생일 장면을 불러오기 전에 보상 기억(`localStorage "bday-yuno-controls-unlocked-v1"`)을 읽어, 있으면 `data-bday-intro` · 온전히 보기를 걸지 않고 `bdayplayer.js` 에 `skipIntro` 를 넘긴다 → 처음부터 `data-bday-revealed` · 밝기 1 · 보상 패널 열림. 판정을 장면 로드 전에 하려고 `REWARD_KEY` · `loadUnlocked` 를 평일에도 로드되는 `birthday.js` 로 옮겼다(`bdayreward.js` 는 다시 내보냄).
  - 음악: 곡 0초부터 자동재생 시도. 막히면 「탭하여 시작 ♪」 없이 첫 조작(`pointerdown` · `pointerup` · `keydown`, 캡처 단계)에서 재생을 시도하고 그 조작은 막지 않는다. 🎂 → 보상 패널이 열린 온전히 보기.
  - 같이 고침: `localStorage` 는 이름을 읽는 순간 예외가 날 수 있는데(사이트 데이터 차단) `loadUnlocked(localStorage)` 가 try 밖에서 읽어, 그런 브라우저에서는 플레이어 마운트가 실패해 생일 장면 전체가 내려갔다. `browserStorage()` 로 감싸 보상 없음으로 본다.
  - 확인: 프론트 selfcheck 16종 통과 · 헤드리스 Chromium(Playwright 1.61, `?bday=yuno` · 로컬 서버) 5경우 — 보상 없음 = 기존 인트로 그대로 · 보상 있음 PC 1440×900 / 폰 390×844 = 3초 시점 일반 화면(보드 보임 · inert 없음 · 🎂 보임 · 음악 재생 중) → 🎂 로 보상 패널 · 자동재생 차단 = 시작 안내 없음, 첫 클릭에 재생 + 클릭이 페이지까지 전달 · 저장소 차단 = 장면 · 인트로 정상. 콘솔 오류 0. **실기기(iPhone Safari 등) 미확인.**
  - **확인 필요 — 기존 검증 스크립트**: 보상 기억을 미리 넣고 시작하는 `scripts/verify_birthday_{beat_design,grand,player_ui,round2,service}.py` 는 첫 화면이 온전히 보기라고 가정한다. 이제는 일반 화면으로 열리므로 🎂(`#bday-ui .bday-btn`)를 먼저 눌러야 플레이바 · 효과 버튼이 보인다. 이 PC 에 Python Playwright 가 없어 고치거나 돌리지 못했다.
- **v4.11.9** (일반 패치, 2026-11-03 — 브랜치 `hotfix/yuno-story-arc`, 프론트만, 운영자 지시): **유노 생일 대사 서사 재배치 · 사인 중 낮은 대사 · YMMT 별 테두리 제거 · 곡 제목 한 줄.** 목표 = 두 곡을 끝까지 듣게 해 보상(감사 카드)을 받게 하는 것. 서사 = 축하는 받아 두고 대답은 노래로 → 곡마다 별 하나 → 곡은 둘인데 별은 셋 → 셋째는 끝까지 있어 준 사람의 몫 → 「이 순간」 → 감사 카드. Codex 와 초안을 만들고 운영자가 문구를 정했다(전체 대본 = devpapers `ref/birthday-script/YUNO_SCRIPT.md`). 머지 커밋 · 배포 = 태그 대조표.
  - 1곡(`bdaystorylogic.js`): `floor` 0:52 「그루브에 몸을 맡겨봐. / 오늘 밤, 턴테이블은 내가 돌리니까.」 · `night` 1:14 「잠깐 쉬었지. / ......곡 얘기야.」 · `volume` 1:36 「볼륨은 네 마음대로 해. / ......그렇다고 끄지는 마.」(음소거 · 0 으로 두지 말라는 무언의 힌트) · `early` 1:54 → 1:50 「오늘도 요란하네, 저 UFO...... / 난 여기 있을 거지만.」 · 새 `still` 2:13 「듣고...... 있는 거지? / ......그래.」 · 새 `wait` 2:25 「밤하늘을 수놓는 별. / ......좋은 악상이 떠올랐어.」 · `one` 2:14 → 2:46 「첫 곡의 몫. 별빛 하나. / ......여기 남겨 두자.」 · 옛 `count`(2:24 「왜 별을 세냐고?」)는 2곡의 새 문구로 대체 · `ending`(3:12) 삭제 · `next` 3:23.8 「이번 곡은 여기서 끝. / 그래도 한 곡 더 남아있어.」. 인트로 3문구 · `invitation` 0:30 · `talk` 2:54 는 그대로.
  - 2곡: 0:26 `two`(별 둘) 자리 → 새 `moving` 「손이 먼저 움직이네. / 플로우를 느껴볼까.」 · `focus` 2:16 「쟤 또 왔네. / ......UFO 말야.」 · 새 `back` 2:33 「잠깐 조용했지. / ......이제 다시 간다.」 · `two` 2:42 「별빛 둘. / ......곡 몫은 이걸로 끝.」 · `count` 2:50 「곡은 둘인데 별은 셋. / ......이상하지?」 · `last` 2:36 → 2:58 「셋째는 네 몫. / ......기억하려고. 됐어.」 · `three` 2:55 → 3:06(문구 그대로). `second` · `birthday` · `late` · `mood` · `level` · `stay` 는 그대로.
  - **사인 중 낮은 대사**: UFO 사인이 그려지는 동안(1곡 1:49.9~2:05.3 · 2곡 2:14.5~2:29.9, 방문마다 둘 중 한 곡에만) 다른 대사는 계속 쉬고, `sign` 문구가 있는 `early` · `focus` 만 사인을 피해 낮게 뜬다 — 세로 화면은 오로라 아래 · 유노 머리 위, 가로 화면은 유노 왼쪽 하늘(`lowStoryBox` · `scene.signBusy` · `bdaystory.js placeLow`). 사인 중 `focus` 문구 = 「저 녀석들...... 또 왔네. / ......그래도 싫지는 않아.」(사인이 없는 곡에서는 위 문구). 문구 안 「 // 」 = 좁은 화면에서만 줄을 나눌 자리(운영자 지정, 3줄까지 — 넓으면 한 줄).
  - 문구 사이 15초 공백 검사(`bdaystory.selfcheck.mjs`)에 예외 `GAP_EXEMPT = next` — 3:12 를 지워 생긴 1곡 `talk` → `next` 22.8초 공백은 운영자가 그대로 두기로 했다.
  - **YMMT 별자리 별**(`bdayscene-yuno.js`): 꼭짓점의 푸른 별이 번쩍일 때 보이던 두꺼운 번짐 테두리 · 외곽선을 없애 면만 칠한다(`skyStar(..., clean)`). 별이 투명하게 사라지는 후반부터 점이 0.45초에 걸쳐 서서히 나타난다(`ymmtDotIn` — 전엔 0.2초 뒤 0.125초 만에 켜짐). 곡 안 고정 별자리 · 별자리 버튼 · 유노 버튼 밤 풍경 모두 같은 그리기. 헤드리스 Chromium 에서 별자리 버튼 경로만 화면으로 확인, 나머지 두 경로는 같은 코드.
  - **곡 제목 한 줄**(`bdayplayer.css`): 모바일에서 우하단 곡 제목을 디스클레이머와 같은 줄(오른쪽, 아래끝 맞춤)에 둔다. 380px 이하는 이퀄라이저를 숨기고 디스클레이머가 두 줄로 나뉜다. `scripts/verify_birthday_player_ui.py` 모바일 검사도 같은 줄 기준으로 바꿨다.
  - 확인: 프론트 selfcheck 16종 통과 · 헤드리스 Chromium 에서 새 대사 시각 · 사인 중 낮은 대사 위치(폰 360~412 · 태블릿 · 폰 가로 · PC 3종, 유노와 겹침 없음) · 곡 제목 줄. **실기기(iPhone Safari 등) 미확인.**
  - **추가 병합(같은 번호, 2026-11-03 — 브랜치 `hotfix/yuno-sky-effects`, 운영자 지시 「핫픽스지만 버전업 없이 머지 · 배포」)**: 버전 표기(`APP_VERSION` · README · CLAUDE.md)와 태그는 그대로 v4.11.9. 수정 전후 영상 = 아티팩트 「유노 밤하늘 효과」(운영자 계정 비공개).
    - **일반 유성우**(`bdayscene-yuno.js skyExtra('shower')`): 위쪽 띠(높이 2~27%)에 몰리던 시작점을 하늘 전체에 고르게 흩고(R2 저불일치 수열, 회차마다 다른 자리), 생성 간격 30% 늘림(PC 0.19 → 0.25초 · 폰 0.23 → 0.3초, 유성우 버튼 회차 1.6 → 2.08초). 무지개 유성은 그대로.
    - **밤 풍경**(감사 카드 「이 순간 간직하기」 · 유노 얼굴 버튼, `grandShow`): 사인 긋기 30% 빠르게(6.2 → 4.8초, 완성 7.6 → 6.1초), YMMT 별 간격 · 선 시점 같은 비율. 폭죽 = 시작부터 작은 폭죽 0.9초 간격(`fireworkPopcorn`) → 완성 순간 큰 폭죽 1.6배 · PC 5발 · 폰 3발(`fireworkBig`, 이 장면만 보통 14발 대신) → 사인 · YMMT 가 사라지기 시작하면(완성 4.4초 뒤) 새 폭죽 멈춤, 터진 것은 끝까지. 장면 15.6 → 14.2초.
    - **UFO 가장자리 빛**(모든 UFO, `skyHalo`): 일반 이동 = 궤적 색 `#8ae3e2`, 사인 = `#ff488d`. UFO 실루엣을 흐리게 구워 더하기 합성. 사라질 때 그 자리에서 exp(-경과/0.35초)로 옅어짐(`HALO_TAU`, 1.75초 뒤 끝). 옛 분홍 그림자(`shadowBlur 7`)는 뺐다.
    - **보상 패널 확장**(`bdayplayer.js` · `bdaystory.js`): 감사 카드 흐름이면 「너의 턴이야」 대사가 뜬 1초 뒤 확장(카드 · 밤 풍경 · 대사 대기 중엔 보류). 카드 없이 해제 = 즉시, 대사가 못 나오면 밤 풍경 끝 7초 뒤(Claude 가 정한 값). 연출 = 신스웨이브 네온관 점등(분홍 깜빡임 → 하늘색) · 분홍/하늘색 주사선 · 새 버튼 색수차 번쩍임. 모션 줄이기는 연출 없음.
    - 확인: selfcheck 16종 통과 · 헤드리스 Chromium 프레임 렌더링(폰 390×844)으로 수정 전후 비교 · 확장 시점 = 대사 표시 1.02초 뒤(완곡 판정만 강제). 카드를 닫지 않으면 패널도 넓어지지 않는다(카드 버튼이 유일한 다음 단계). **실기기 미확인.**
- **v4.11.8** (일반 패치 · 운영자 지정 핫픽스 등급, 2026-11-02 — 브랜치 `hotfix/yuno-birthday-script`, 프론트만, 운영자 지시): **유노 생일 대사 — 「YUNO's party Lv. 3」 를 「내 생일 파티」 로 · 가려지던 「왜 별을 세냐고?」 살리기.** YUNO's PARTY Lv.3 는 유노 생일(11월 4일)이 아니라 12월 5일 행사여서 생일 장면 대사에서 뺐다(`bdaystorylogic.js`).
  - 첫 인트로 `welcome`(0.8~7.2초): 「......왔네. / YUNO's party Lv. 3, 와 줘서 고마워.」 → 「......왔네. / 내 생일 파티, 와 줘서 고마워.」
  - 2번째 곡 `level`(1:54~2:01): 「Lv. 3까지 왔네. / 의외로 오래 가잖아, 이 파티.」 → 「생각보다 잘 따라오는걸. / 그루브가 살아있잖아.」(운영자 지정 문구)
  - 감사 카드(보상 팝업) 본문 끝에 한 줄 추가(운영자 지시): 「…오늘은 의외로 나쁘지 않았어. / 나중에 YUNO's PARTY Lv.3도 와줘. 기다릴게.」(`bdaystory.js`). 카드 버튼 문구 「밤 풍경 더 보기」 → 「이 순간 간직하기」(운영자 지시 — 누르면 카드가 터지고 큰 밤 풍경이 시작되는 동작은 그대로. 제어 패널 유노 얼굴 버튼의 이름 「밤 풍경 더 보기」 는 그대로). 제목 「......고마워」 · 서명은 그대로.
  - 생일 제어 패널(음악 플레이바 · 하늘 효과 버튼)에 마우스를 올리면 뜨던 브라우저 기본 도움말(`title`)을 없앴다(운영자 지시 — 「촌스럽다」). 버튼 이름(`aria-label`)은 그대로, 길게 누르기 안내(폭죽 · 태양 펄스 · 별자리 · 플레이바 이동)는 화면 낭독기용 `aria-description` 으로 옮겼다(`bdayplayer.js`). 패널 밖 🎂/✕ 버튼(`birthdayui.js`)도 같이 없앴다(「0.5초 꾹 누르면 위치 이동」 은 `aria-description`). 유노 얼굴 버튼의 이름(`aria-label`)도 카드 버튼과 같은 「이 순간 간직하기」 로 맞췄다.
  - **1곡 0:30 ~ 2곡 3:25 문구를 서사에 맞춰 다시 짰다**(운영자 검토 · 허락 후). 흐름 = 축하를 받아 두고 대답은 노래로 → 별을 세는 이유는 「다 모이면 알려 줄게」 → 2곡은 「아껴 둔」 곡 → 별 셋 「네가 있어 준 덕분에」 → 「지금 이 순간은 두 번 다시 안 오지만...... 부디 간직해 줘」 → 감사 카드 「......고마워」 · 버튼 「이 순간 간직하기」. 바꾼 문구: invitation · floor · night · count · second · two(Claude 안, 운영자 승인), birthday · late · mood · three · stay(운영자 지정, 띄어쓰기 · 「......」 표기만 다른 대사와 맞춤). 그대로: volume · early · one · talk · ending · next · level · focus · last. 「끝까지」 5회 → 0회, 「그래그래」 2회 → 1회. 표시 시각은 그대로.
  - 줄바꿈은 운영자가 「/」 · 「\n」 으로 지정한 곳에만 둔다(운영자 지시 — Claude 가 late · stay 에 임의로 넣었던 줄바꿈은 되돌렸다). 다만 대사창 폭(최대 34rem)보다 긴 줄은 브라우저가 자동으로 넘긴다: late 둘째 줄 · stay 첫 줄은 320 ~ 1400px 모든 폭에서 3줄로 보이고, 340px 이하에서는 three, 320px 에서는 one · two · birthday 도 넘어간다(320px birthday 는 「좋아 / 할까」 처럼 단어 중간). 운영자가 PC · 모바일 대사 캡처 26장면을 보고 이대로 적용하기로 했다(자동 줄넘김 그대로, 글자 크기 · 대사창 폭은 바꾸지 않음).
  - 무음 대사 맞춤법: 「... 안듣고 있는거.」 → 「......안 듣고 있는 거.」
  - 1번째 곡 `talk`(「파티라더니 말이 많아졌네.」)는 생일 파티로도 뜻이 통해 그대로 둔다(운영자 확인). 표시 시각은 바꾸지 않았다.
  - 검증: 헤드리스 Chromium `?bday=yuno` 로 첫 인트로를 재생해 바뀐 `welcome` 이 뜨는 것을 확인. `level` 은 `birthdayStoryCue(1,117)` 로 문구만 확인(곡 2 의 1:54 까지 재생하는 브라우저 시험은 안 함). `count` 는 실제 화면을 헤드리스 Chromium 으로 1곡 0:00 부터 건너뛰지 않고 재생 · 녹화해 2:24 에 뜨고 별자리(2:36) 전에 사라지는 것을 확인. 2:08~3:03 을 잘라 원본 음원을 맞춰(파형 대조로 0.0초 차) 운영자 검토용 아티팩트로 전달. 처음엔 인트로 직후 2:08 로 건너뛰어 녹화해 0:19~0:27 의 「Happy Birthday.」 인사가 2:08 에 찍힌 잘못된 영상을 보냈고, 운영자 지적으로 다시 녹화했다. 감사 카드는 곡을 끝까지 듣는 대신 카드를 강제로 펼쳐 1200×800 · 390×844 · 844×390 에서 세 줄이 스크롤 없이 들어가는 것을 확인. 프론트 selfcheck 16종 중 15종 통과 — 제어 패널은 헤드리스 Chromium 에서 해금 상태로 띄워 패널 안 모든 요소에 `title` 이 없음을 확인(버튼 11개). `bdayscene-yuno.selfcheck.mjs` 는 수정 전 `main` 에서도 같은 소수점 끝자리 차이(spectrum at 11.245)로 실패한다(이번 변경과 무관, 별도 확인 필요).
  - 1번째 곡 `count`(「왜 별을 세냐고? / ......끝까지 들으면 알아.」) 2:36~2:43 → **2:24~2:31**(운영자 확인 A안). 그 곡의 YMMT 별자리(2:36~2:45)와 겹쳐 하늘 장면 동안 문구가 쉬는 규칙(`skyBusy`)에 가려 자동 재생에서 한 번도 나오지 않던 것을 고쳤다. 이제 「별빛 하나」(2:14) → 「왜 별을 세냐고?」(2:24) → 별자리(2:36) → 「파티라더니…」(2:54) 순서.
  - 곡마다 시각이 고정된 별자리 구간을 `STORY_SKY_SHOWS` 로 적고, `bdaystory.selfcheck.mjs` 가 문구와 겹치면 실패하게 했다(공백 15초 계산에서는 별자리를 화면이 찬 시간으로 친다). 별자리 시각은 박 지도 · 장면 예약 규칙에서 나오므로 그쪽을 바꾸면 다시 재야 한다.
  - 남은 것(의도대로 둠): UFO 사인은 방문마다 두 곡 중 한 곡에 무작위로 나와 `early`(1곡 1:54) 또는 `focus`(2곡 2:16) 중 하나가 가려진다.
  - 병합: PR #143 병합 커밋 `2ab5f3a`(2026-11-03 01:13 KST, 운영자 지시로 Claude 가 병합). 프론트만이라 백엔드 배포 없음 — `main` 푸시로 Vercel 이 자동 배포한다. PR 머리 커밋 `7c280be` 의 Vercel 미리보기는 success. 운영 배포 · 운영 화면은 이 세션의 네트워크 정책이 vercel.app 접속을 막아 **확인 못 함**.
  - 태그: `v4.11.8` 주석 태그는 클라우드 세션에서 원격 푸시가 막혀(remote hung up), 2026-11-03 운영자 PC 에서 `2ab5f3a` 에 다시 만들어 올렸다.
  - 롤백 대상: v4.11.7(`5574cc3`). 되돌리려면 `git revert -m 1 2ab5f3a` 를 `main` 에 넣는다.
  - 미확인: 실제 폰 · iPhone Safari 에서의 대사 표시와 줄넘김 · 운영 사이트 반영.
- **v4.11.7** (일반 패치, 2026-11-02 — 브랜치 `patch/ui-ux-improvision`, 프론트만, 운영자 지정 등급): **조회 실패 복구 · 이후 예고 점 멤버 색 · 보던 멤버 기억 · 폰 시트 닫기 정리.** 디자인 점검 뒤 운영자 코멘트를 반영한 묶음. 명세 = Claude, 구현 = Haiku 5.5, 검증 = Claude. 세부 = `docs/SPEC.md` js/main.js 「조회 실패 복구」 · 「점 색」.
  - **조회 실패 복구**: 조회가 한 번 실패하면 소식 목록이 비고(22건 → 0건), 읽던 시트가 닫히고, 트윗 배지가 사라지고, 푸터 「업데이트 지연」이 세로로 깨지던 것을 고쳤다. 소식 · 트윗 · 배너는 실패해도 지난 데이터를 유지한다. 앱 복귀 직후의 일시 실패를 걸러 내려고 3초 · 8초 뒤 다시 조회하고, 그래도 실패하면 화면 중앙에 안내한다(연결 실패 · 시간 초과 약 11초 뒤). 연결이 돌아오면 5초 뒤 데이터만 다시 불러온다. 「업데이트 지연」 표시는 없앴다.
  - **이후 예고 점 색**: 유노 · 노노카 · 리츠 · 미야코를 멤버 고정색(`MEMBER_DOT_COLORS`, 나무위키 이미지 컬러 기준)으로 바꿨다. 아라레는 예전 아바타 평균색, 지난 방송은 예전과 같은 불투명도 0.5(운영자 결정). 레인 헤더 · 하단 멤버 점의 `--lane-color` 는 그대로다.
  - **트윗 시트 「URL 복사」**: 번역 면 머리 줄 오른쪽 「번역」 표시를 원문 트윗 주소 복사 버튼으로 바꿨다.
  - **보던 멤버 기억**: `localStorage` `mew.lane.last`.
  - **폰 시트 닫기**: 손잡이와 겹치는 소식 ✕ · 플레이어 「내리기 ▾」 · 이후 예고 「닫기」를 뺐다. PC 소식 팝업 ✕ 는 유지.
  - **터치 영역**(보이는 크기 그대로): 멤버 점 40×44 · 플레이어 · 표 버튼 세로 44 · YouTube · X 44×32 · 트윗 배지 32×32 · 소식 칩 세로 34.
  - **어둡게 패널 색**: 패널 · 바탕 · 테두리를 약한 청보라로(`--color-bg-secondary` #1b1b22 등). 운영자에게 추천한 안이다.
  - **행사 배너 표시 탭**(운영자 지시): 행사 · 가챠 배너는 전체 · Our Notes 탭에서만 보인다.
  - **글자 크기**: 근접한 `rem` 값을 묶었다(0.74 · 0.76 → 0.75, 0.82 · 0.84 · 0.86 → 0.85, 0.66 → 0.68). `px` 값과 `tweets.css` 는 그대로. PC `.tt__title` = 1rem.
  - 조작 요소 높이를 묶는 크기 정리를 시도했으나 「너무 두툼하다」는 운영자 확인으로 전부 되돌렸다(`5cdd0b0` 의 크기 변경). 어둡게 패널 색 · 배너 표시 탭만 남겼다.
  - 운영자가 정하지 않아 Claude 가 정한 것: 재시도 간격 3초 · 8초 · 서버 오류 응답의 문구(「최신정보를 업데이트하지 못했어요.」, 네트워크 문제로 단정하지 않음) · 첫 로드 실패의 소식 막대 문구 · 안내를 띄울 때 화면 조작을 막지 않음 · 리츠 · 미야코 어둡게 예고 색의 명도 조정.
  - 검증: selfcheck 8종 통과(`netrecover` 신규). 재현 = `scripts/serve_local.py` + `scripts/verify_ui_refine.cjs`. 헤드리스 Chromium 390폭(320폭 일부) · 1440폭, 어둡게 · 밝게에서 브라우저 시험 통과 — 요청을 끊어 재현한 일시 실패 · 지속 실패 · 서버 오류 · 첫 로드 실패 · 복구, 점 색 대조, 시트 닫기(터치 · 끌기 · Esc), 멤버 복원(새로고침 4회 · 잘못된 값 · 저장소 차단), 터치 영역 실측, 가로 넘침.
  - **배포 완료**: 병합 `5574cc3`(PR #141, 17:19 KST), 태그 `v4.11.7` 원격 게시. Vercel 프로덕션 배포 success(`mewtype-scheduler-nvv1xwe4o-sbb2002`, GitHub deployment 7487422472). 운영 페이지(`?va=claude`, 헤드리스, 폰 · PC)에서 버전 표시 v4.11.7 · 소식 23건 · 안내 숨김 · 페이지 오류 0건 · 4xx/5xx 0건을 확인했다. 롤백 = `ec10a34`(v4.11.6 완료 표기 병합 커밋). 백엔드 변경 없음 — Cloud Run 배포 불필요.
  - 미확인: 실제 폰의 터치 · iPhone Safari · 실제 회선 차단 · 앱 복귀 때 실제 실패 빈도 · 유튜브 재생 중 복구(페이지가 새로 고쳐지지 않는 것만 확인) · 멤버 색이 공식 색과 같은지(공식 발표로 확인 못 함).
- **v4.11.6** (일반 패치, 2026-11-02 — 브랜치 `hotfix/mobile-player-tabs`, 프론트만, 운영자 지정 등급): **모바일 플레이어 3탭 + 재생 종료 후 곡을 담으면 바로 재생.** 곡 목록이 좁아 찾기 불편하던 것을 고쳤다 — 390×844 에서 온전히 보이는 곡이 1곡 → 8곡, 360×640 에서 0곡 → 4곡. 시제품 5안 중 운영자가 고른 4안(3탭 분리)에서 곡 찾기 · 재생목록 탭의 미니 조작 줄을 뺀 것이다. 세부 = `docs/SPEC.md` 「모바일 3탭」 · 「재생목록」.
  - 재생 로직(모바일 · PC 공통): 재생목록이 1곡 이상이고 재생이 끝나 멈춘 뒤 곡을 담으면 그 곡을 바로 재생한다(`st.ended`). 재생 중 · 일시정지 중에는 전처럼 쌓기만 한다.
  - 운영자가 정하지 않아 Claude 가 정한 것: 시트를 다시 열면 마지막 탭 유지(기존 동작) · 검색 모드(시제품에서 키보드가 올라오면 결과가 1줄만 보여 추가) · 빈 재생목록 안내에서 「오른쪽 목록」 문구 삭제.
  - 검증: 가짜 YouTube 플레이어 + 운영 곡 75개로 실제 코드를 헤드리스 Chrome 에서 — 재생 로직 8건 · 재생 불가 뒤 추가 · 다섯 화면 크기 · 탭 전환 시 프레임 자리 고정 · 검색 모드 · 오마카세 · PC 배치 main 과 동일.
  - **배포 완료**: 병합 `278cbc0`(PR #139, 10:46 KST), 태그 `v4.11.6` 원격 게시. Vercel 프로덕션 배포 success(`mewtype-scheduler-7l0wjsmqj-sbb2002`, GitHub deployment 7482329868). 운영 도메인의 `config.js` · `player.js` · `playerpop.css` 가 병합 코드와 일치한다. 운영 페이지(`?va=claude`, 헤드리스, 390×844, 어둡게)에서 세 탭 · 곡 75개 · 온전히 보이는 곡 8곡 · 실제 YouTube 프레임 표시 · 페이지 오류 0건 · 4xx/5xx 0건을 확인했다(곡 재생은 안 함). 롤백 = `04abc17`(v4.11.5 완료 표기 병합 커밋). 백엔드 변경 없음 — Cloud Run 배포 불필요.
  - 미확인: 실제 폰의 터치 · 키보드(`--mp-kb` 동작) · iPhone Safari · 실제 YouTube 프레임에서의 자동 재생(재생 로직 검사는 가짜 플레이어).
- **v4.11.5** (일반 패치, 2026-11-02 — 브랜치 `feat/long-press-copy`, 프론트만, 운영자 지정 등급): **예고를 길게 눌러 주소 복사 + 첫 안내 말풍선.** 오늘 카드 · 이후 예고 카드 · 타임테이블 블록 · 표의 점을 PC · 모바일에서 500ms 누르면 영상 주소(없으면 채널 주소)를 복사한다. 누름 애니메이션은 시안 1안, 알림은 Codex 가 디자인한 2안을 운영자가 합치라고 정했다. 처음 온 사람에게는 화면에 보이는 카드 중 아라레 쪽 · 지금에 가까운 카드 하나에 말풍선을 한 번 띄운다(`mew.tip.long-copy`, 사이트 기록 초기화 전까지). 세부 = `docs/SPEC.md` 「길게 눌러 주소 복사」.
  - **배포 완료**: 병합 `5aa3cca`(PR #137, 01:50 KST), 태그 `v4.11.5` 원격 게시. Vercel 프로덕션 배포 success(`mewtype-scheduler-k52kidvwa-sbb2002`, GitHub deployment 7476023793). 운영 도메인의 변경 파일 7개가 병합 코드와 일치하고, 운영 페이지(`?va=claude`, 헤드리스)에서 v4.11.5 · 대상 부품 14개 · 말풍선 · 페이지 오류 0건을 확인했다(4xx 는 기존 favicon 404 뿐). 롤백 = `2250b4c`(v4.11.4 완료 표기 병합 커밋).
  - 변경 파일: 새 `js/longcopy.js` · `css/longcopy.css` · `longcopy.selfcheck.mjs`, `timetable.js` · `render.js` · `main.js` · `index.html` · 범례 문구.
  - 검증: selfcheck 3종 통과. 헤드리스 Chrome 에 가짜 preview 를 넣은 실제 화면 시험 — 마우스 · 터치 입력으로 복사 · 클립보드 내용 · click 차단 · 이동 취소 · 채널 문구 · 점 링 · 말풍선(첫 방문 · 재방문 · 기록 삭제 · 6초 닫힘 · 모바일 슬라이드 힌트 중 유지) · 390px 가로 넘침 없음 · 페이지 오류 없음. 시험 중 모바일 슬라이드 힌트의 스크롤에 말풍선이 바로 닫히는 문제를 찾아, 카드를 따라가게 고쳤다.
  - 미확인: 실제 iPhone Safari 의 손 뗄 때 복사 경로 · 실제 휴대폰 터치와 진동 · 저사양 기기 · 생일 유리 스킨 위 채움 · 실제 아바타 색이 점 링에 들어가는 것(시험에서는 값이 비어 보라색 기본값).
- **v4.11.4** (일반 패치, 2026-11-01 — 브랜치 `hotfix/birthday-bottom-labels`, 프론트만, 운영자 지시): **생일 화면 하단 문구 위치.** SUNO 안내를 가운데에서 좌하단으로, 곡 제목을 우하단 모서리로 옮겼다. 좁은 화면은 한 줄에 안 들어가 곡 제목을 안내 한 칸 위에 둔다.
  - **배포 완료**: 병합 `11c09c4`(PR #135, 21:34 KST), 태그 `v4.11.4` 원격 게시. Vercel 프로덕션 배포 success(`mewtype-scheduler-o0fe3kq9f-sbb2002`, GitHub deployment 7473074122). 운영 도메인의 변경 파일 2개가 병합 코드와 일치하고 config.js v4.11.4 를 확인했다. 운영 주소 평소 화면과 `?bday=yuno` 화면 모두 페이지 오류 · 4xx 없음. 롤백 = `2f6212f`(v4.11.3 완료 표기 커밋).
- **v4.11.3** (일반 패치, 2026-11-01 — 브랜치 `feat/birthday-story`, 프론트만, 운영자 지정 등급): **생일 감상 이야기·두 곡 완곡 보상·수동 하늘 효과.** 효과가 겹칠 때의 렉은 GPU 그림자 · 입자별 그리기가 원인이라 겹쳐 긋기 · 구운 빛점 · 품질 자동 조절로 줄였다(이 PC 측정 1440×900 27→66fps, 390×844 43→110fps, 실기기 미측정). 렉 주범이던 오로라는 절반 해상도 층에 초당 20번만 그리고, 장면은 60fps 로 제한한다. 운영 데이터 · 75초 폴링 · 버스트 · 장애 응답 시험은 `scripts/verify_birthday_service.py`.
  - **배포 완료**: 병합 `fa8acda`(PR #133, 21:15 KST), 태그 `v4.11.3` 원격 게시. Vercel 프로덕션 배포 success(`mewtype-scheduler-ch2dv56mp`, GitHub deployment 7472852091). 운영 도메인의 변경 파일 21개가 병합 코드와 일치하고 config.js v4.11.3 을 확인했다. 운영 주소 평소 화면(생일 파일 요청 0)과 `?bday=yuno` 화면 모두 페이지 오류 · 4xx 없음. 롤백 = `11ef3b5`(v4.11.2 완료 표기 커밋).
  - **미확인**: 실기기 iPhone Safari · 삼성 브라우저, 실제 YouTube 재생에서의 자정 페이드(대역으로 검증), 운영자 화면의 렉 · 우측 쏠림(이 PC 측정에서 재현 안 됨, `&perf` 로 확인 예정). 유노 글자색 `#ffb4d2` 는 임시값 그대로 배포했다.
  - 추가: YUNO's party Lv. 3 환영 인트로 문구 · 곡 시각별 유노 말투 문구(공백 15초 이하, 글자별 등장) · 감사 카드 · 강화된 피날레 · 완곡 판정과 브라우저 기억(`bdayreward.js`) · 해제 후 이전/다음 곡과 폭죽 · UFO · 사인 · 유성우 버튼 · 3초 복귀 · 유성우 · 곡 회차당 1회 YMMT 별자리. 세부 = `docs/BIRTHDAY_MUSIC_SCENE_SPEC.md` 맨 끝 절.
  - 추가(이어서): 폭죽 · 유성우 토글 · UFO · 사인 버튼의 원래 이벤트 재생 · 유노 얼굴 버튼(밤 풍경 다시 보기) · 무지개 유성우 · 파란 별 반짝임과 푸른 번쩍임 · UFO 궤적 3종 · 폴리곤 산(`bdaybackdrop.js`) · 볼륨 0% `-_-` 표정(`head_flat.webp`).
  - 변경: 곡 제목에서 `BGM` 삭제 · 일시정지 아이콘을 CSS 막대로 · 유노 사인을 PC/모바일 하늘에 맞춰 축소 · UFO 스캔 빛 조정. 해제 전에는 이전/다음 곡과 방향키 선곡이 없다.
  - 유노 문구는 bdon.moe 한국어 번역 스토리의 말투에 맞춘 창작이며 실제 대사가 아니다. 팬에게 말하는 장면과 생일 대사는 자료에서 찾지 못했다.
  - 검증: 실제 두 곡 약 7분 완주 → 해제 → 재방문 기억 → 다른 브라우저 미해제(`verify_birthday_reward.py`) · story/player_ui/lifecycle/round2 · selfcheck 통과. story 검증은 완주 검증과 동시에 돌렸을 때 시간 초과 1회, 단독 재실행 통과.
  - 미확인: 실제 iPhone Safari · 삼성 브라우저, GPU 성능. 작은 가로 화면에서 확장 바가 캐릭터 일부를 가린다. 배포 리비전 · 롤백 대상은 병합 뒤 기입.
- **v4.11.2** (일반 패치·핫픽스, 2026-11-01 — 브랜치 `hotfix/birthday-greeting-motion`, 프론트만): **생일 인사말 등장·느린 퇴장, 모바일 배치와 하늘 효과, 유메미타 재생 우선권 보완.** 운영자 지정 핫픽스.
  - 영문/이름·날짜의 시차 등장과 금빛·분홍빛 글로우, 2.8초 페이드아웃. 모바일 BGM 제목 우하단 고정·안내/이동 플레이바와 겹침 방지.
  - 곡 시각에 따라 작은 별 여러 개와 간헐적 폭죽. 모션 줄이기에서 생략. 모바일 태양 펄스 상단 잘림과 UFO 경로 개선.
  - 유메미타 플레이어 재생/버퍼링 우선, 생일 BGM 일시정지·재시작 차단, 자동 재개 없음. 생일 제어 버튼으로 수동 재개.
  - 검증 결과는 `ref/easteregg-yuno/docs/BIRTHDAY_GREETING_HOTFIX_VERIFICATION.md`(devpapers). 배포 완료: PR #131 병합 `ba2b65b`, 태그 `v4.11.2` 원격 게시. Vercel `dpl_4JTKp22MjRpckyTmzU1S7pxysFqz` READY. 운영 도메인의 변경 파일 9개가 병합 코드와 일치하고 버전 v4.11.2를 확인했다. 롤백 = `d77667b`(v4.11.1 완료 main). 백엔드·음원 자산 변경 없음.

- **v4.11.1** (일반 패치·핫픽스, 2026-11-01 — 브랜치 `hotfix/birthday-player-controls`, 프론트만): **생일 인사말·플레이바와 모바일 모니터 입력 보완.** 운영자가 이번 수정을 핫픽스 등급으로 지정했다.
  - 인사말 영문/이름·날짜를 확대·굵게 하고 대비를 높였다. 플레이바 마우스 호버 중 불투명, 그 외에는 기존 반투명이다.
  - 왼쪽 6점 손잡이로 마우스·터치 이동한다. 화면 경계/안전영역/하단 안내를 피하고 모바일 곡 제목도 따라간다. 방향키 이동·Home 복원, 화면 회전 후 재제한, 방문 내 위치 유지와 정리를 지원한다.
  - 일반 화면의 작은 재생 버튼을 제거하고 생일 단축키를 전체 화면으로 제한했다. 일반 화면에서도 음악은 이어진다.
  - 모니터의 방향 완료 뒤 APP=A, EXT=B로 잠시 바꾸고 두 탭과 다음 입력을 강조한다. B→A로 진입하며 만료/취소 시 원래 이름·스타일을 복원한다. 모바일은 팝업 안에서 36px 스와이프로 네 방향을 입력하므로 좁은 좌우 여백의 영향을 받지 않는다.
  - **검증**: self-check 11개, 새 플레이바 UI 검사(1440×900 PC, 390×844·360×800·320×740 터치, 회전·호버 유지·일반 화면 조작 차단), PC/Android 모니터 명령·A/B 이름 복원·팝업 안쪽 입력, 기존 자동재생·곡 경계·자정/정리 검사 통과. 실제 삼성/iPhone은 운영자 확인 대상. 상세: `ref/easteregg-yuno/docs/BIRTHDAY_PLAYER_HOTFIX_VERIFICATION.md`(devpapers).
  - **배포 완료**: PR #129 병합 `779842c`, 태그 `v4.11.1` 원격 게시. Vercel 프로덕션 `dpl_9cVxEymqjH2jGCfFtm8T2HMPbrKv` READY. 운영 도메인의 변경 파일 8개가 병합 코드와 일치하고 config.js v4.11.1을 확인했다. 롤백 = `2ee9cc7`(v4.11.0 완료 main). 백엔드·음원·장면 Canvas 수식 변경 없음.
- **v4.11.0** (마이너, 2026-11-01 — 브랜치 `feat/birthday-music-scene`, 프론트만): **유노 생일 음악 장면·일출/조명 인트로·플레이어·모니터 숨은 진입.**
  - v12 Canvas 장면과 원본 음악 2곡, 태양 일출·유노 스포트라이트·17.14초 태양 중심 점등 전파, 기기별 배치·음악 컨트롤·인코딩 사인·복사 억제를 추가했다.
  - 첫 스트리밍 뒤 Web Audio 예약 재생으로 연결한다. 스테레오 3경계 샘플 비교·메인 스레드 1초 정지에서도 추가 공백 0. GPU 가속 600프레임은 평균 0.83~3.24ms, 최대 4.8ms. 소프트웨어는 평균 17.38~32.81ms로 8ms를 넘는다.
  - 모니터 초기화 확인창에서 ↑↑↓↓←→←→를 드래그/터치하면 입력한 변이 빛나고 초기화 버튼이 빛나며 창이 닫힌다. EXT → APP으로 생일 화면에 진입하며 저장값을 지우지 않는다.
  - **검증**: self-check 11개, PC 정본 7시점 변경 픽셀 0%(최대 차이 1/255), 자연 곡 전환·정리·자동재생, PC/Android 터치 명령·가장자리 빛·시간 만료·iframe 교체 검사 통과. 상세는 `ref/easteregg-yuno/docs/BIRTHDAY_MUSIC_SCENE_VERIFICATION.md`(devpapers).
  - **배포 완료(2026-11-01)**: 병합 `6969df5`(PR #127, 00:30 KST) → 주석 태그 `v4.11.0` → Vercel 프로덕션 READY(`dpl_HPj2rF2fAeJ8XMN5L8ootsZUKqLm`). 운영 버전·모니터/장면/음악 모듈 8개가 배포 소스와 일치하며 두 mp3 Range 응답 206을 확인했다. 롤백 = `fc6f8ca`(v4.10.0 배포 완료 main). 백엔드 변경 없음.
  - **미확인**: 실제 삼성 브라우저·iPhone Safari의 음향·터치·주소창/안전영역·메모리·성능. 운영자가 모니터 페이지를 통해 후속 확인한다. 번호가 확정되지 않아 보류했던 이전 문서의 배포 금지는 이번 운영자 지시로 해제됐다.
- **v4.10.0** (마이너, 2026-10-31 — 브랜치 `feat/birthday-easteregg`, 프론트만): **멤버 생일 스킨 — 생일 당일(KST 00:00~24:00) 배경을 그 멤버의 생일 장면으로.** 새 화면 요소라 마이너(CLAUDE.md 번호 등급).
  - 5명 생일 등록(`config.js` `BIRTHDAYS` — 아라레 08-16 · 노노카 04-17 · 리츠 02-07 · 미야코 09-19 · 유노 11-04), **장면은 유노만 켬**(`BIRTHDAY_SCENES_ENABLED`) — 나머지는 날짜만 등록, 보강 뒤 한 줄로 켠다. 시험용 `?bday=<켜진 멤버>`.
  - 판정 `birthday.js`(순수, KST 경계 self-check) · 화면 `birthdayui.js`(생일 당일에만 장면 모듈 `import()`, 자정 · 탭 복귀 때 재판정) · 장면 `bdayscene-yuno.js` + `bdaybeat.js`(100 BPM 박 시계 · 스윙/2·4박 액센트 · 스펙트럼 이퀄라이저 · 폭죽, WebP 9개 약 154KB).
  - 기존 화면은 반투명 **유리 패널**(`css/birthday.css`)로 장면 위에 얹는다. **🎂 버튼 하나**: 누르면 「온전히 보기」(화려한 폭죽과 함께 UI 숨김, Esc · 빈 곳 · 버튼으로 복귀), 방문마다 첫 4.5초 자동 전체 노출(폭죽 포함, 저장 안 함), 0.5초 꾹 누르면 끌어서 옮기기(가장자리 스프링 안착, 위치만 localStorage `bday-btn`, 기본 = 오른쪽 세로 73%).
  - 문서: `docs/SPEC.md` 「생일 스킨」 · `docs/TERMINOLOGY.md` 「생일 스킨 용어」 · **`docs/BIRTHDAY_SKIN.md`**(나머지 멤버 이식 절차 · Codex 협업 · 운영자 결정). 제작 원본 · 시제품 v2~v16 = 브랜치 `easteregg/birthday-skin`.
  - **배포 완료(2026-10-31)**: 병합 `e8c80a7`(PR #125, 01:59 KST) → Vercel 프로덕션 success · 운영 config.js v4.10.0 · 운영 Chrome 확인(`?bday=yuno` — 장면 · 🎂 온전히 보기 · 유리 패널 · 폭죽, 생일이 아닌 평소 화면은 장면 이미지를 불러오지 않고 배경 장식 그대로).
  - **미확인**: 실기기(폰 터치 · 진동) · KST 자정 실제 전환(판정만 self-check) · PC 큰 화면(이 PC 창 폭 제한으로 약 500px 폭까지만 확인) · 장면 로드 실패 폴백 실기. 롤백 = 프론트 직전 `87f9b8b`(v4.9.12).
- **v4.9.12** (일반 패치, 2026-10-30 — 브랜치 `hotfix/miyako-name-translation`, 백엔드만): **한자 이름 「藤都子」 오역 수정.** 번역 프롬프트(`llm._translate_prompt`)가 「藤都子」를 후지토코 · 토코 · 후지츠 등으로 읽는 일이 있었다(소식 `2104794883966005392` 「넨드로이드 후지토코」 · 제목 「토우코」). 공용 규칙 `llm._MIYAKO_RULE` 를 번역 프롬프트와 소식 제목 프롬프트(`notice_title`)에 넣었다 — 「藤都子」=후지 미야코, 「都子」=미야코, 「みゃちゃん」「みゃーちゃん」=먀쨩. 번역 호출은 전부 `translate()` 를 지나므로 트윗 · 소식 · 영상 제목 · 관리 페이지 재번역에 모두 적용된다. 소급 처리 없음(이미 저장된 번역은 그대로). **확인**: 실 Groq 로 예시 6문장 + 실제 오역 소식 본문 재번역 → 모두 의도대로.
  - **배포 완료(2026-10-30)**: 병합 `87f9b8b`(PR #123, 22:58 KST) → 백엔드 `mewtype-backend-00192-4cc` · 접수 `mewtype-telegram-00129-48h`. 롤백 = 직전 리비전 백엔드 `mewtype-backend-00190-zjh` · 접수 `mewtype-telegram-00128-9qz`(2026-11-04 `gcloud run revisions list` 로 확인 — 그 사이 `00191-d7p` 는 같은 배포 중 14초 먼저 생긴 리비전). **남은 확인**: 새 번역에서 「藤都子」 실제 출력(운영 트윗).
- **v4.9.11** (일반 패치, 2026-10-30 — 브랜치 `hotfix/tweet-media-referrer`, 프론트만): **트윗 번역 면 사진이 안 나오던 것 수정.** 원인 = `pbs.twimg.com` 이 `Referer` 가 X 계열이 아닌 요청을 `351 Forbidden` 으로 거부(curl 실측: Referer 없음 · `x.com` · `twitter.com` = 200, 우리 도메인 · `example.com` · `google.com` = 351 — `tweets.json` 사진 12장 전부, 10-28 게시분 포함). 번역 면 사진이 CSS 배경 그림이라 Referer 정책을 줄 수 없었다 → `_paintGrid` 가 칸마다 `<img referrerpolicy="no-referrer" draggable="false">`(`.tws-md__cell > img`, `object-fit: cover`)를 넣고, 1칸 비율을 읽는 `new Image()` 에도 `referrerPolicy = "no-referrer"`. 영상 ▶ 는 `position: relative` 로 그림 위. **확인**: 운영 사이트에서 `no-referrer` 로 사진 27장 중 확인된 전부 로드(마지막 1장은 출력 잘림) · 임시 주입 9칸 모두 로드 · 수정본을 로컬(운영 data 사본)에서 열어 9칸 모두 로드 · 비율 7건 계산 · selfcheck tweetlogic 85 · render 16 · timetable 54 통과. **미확인**: 폰 실기기 · X 가 앞으로 `no-referrer` 까지 막을 가능성 · 규칙이 시작된 시각(운영자 관찰: 17시 전엔 보였음 — 폰 캐시 때문으로 추정, 미검증) · 영상 칸(데이터에 영상 없어 렌더 미확인).
  - **배포 완료(2026-10-30)**: 병합 `812f45c`(PR #120, 20:19 KST) → 운영 config.js v4.9.11 · tweets.js 반영 · 운영 번역 카드 사진 9/9 로드 확인(Chrome PC). 롤백 = 프론트 `904793e`(v4.9.10). **남은 확인**: 폰 실기기.
- **v4.9.10** (일반 패치, 2026-10-29 — 브랜치 `hotfix/theme-fade`, 프론트만): **밝게 · 어둡게 전환을 더 부드럽게.** 운영자 요청. 요소마다 색을 따로 바꾸는 방식이 요소별로 끊겨 보여서, **View Transitions** 로 화면 전체를 한 장으로 찍어 두고 새 테마 화면을 위에 0.9초 동안 서서히 드러내게 했다(`document.startViewTransition` — `theme.js` `_apply` · `html.theme-vt` · `theme.css` `::view-transition-*`). 전환 중엔 요소별 `transition`(0.15~0.3s)을 꺼서 페이드 한 가지만 남긴다(새 화면은 살아 있는 화면이라 요소별 전환이 겹치면 두 번 바뀌는 것처럼 끊겨 보였다 — 실제 Chrome 에서 전환 중 15개가 도는 것을 확인). 못 쓰는 브라우저는 예전 방식(요소별 색 전환)으로 돌아가되 0.3s → 0.7s 감속 곡선(`--theme-ease`) · 그림자 · 외곽선 · 밑줄 색 · 배경 장식(`#bgdeco`) 투명도 · 톤도 포함, 유지 시간 350 → 800ms. 움직임 줄이기 설정이면 전환 없음(그대로).
  - **배포 완료(2026-10-29)**: 병합 `df28599`(PR #118, 22:28 KST) → Vercel 프로덕션 success(`3p8igQyY9KgdzVPfRPaWn62BD5js`) · 운영 config.js v4.9.10 · theme.css 반영 확인. 롤백 = 프론트 `f772abb`(v4.9.9). **남은 확인**: 운영자 눈으로 본 전환 체감(로컬에서는 승인).
- **v4.9.9** (일반 패치, 2026-10-29 — 브랜치 `hotfix/tw-badge-border`, 프론트만): **안 읽은 트윗 배지 테두리를 어둡게 · 밝게 모두 흰색으로.** 운영자 요청 — 어둡게에서 테두리가 카드 바탕색(`--color-bg-secondary` #1a1a1a)이라 까맣게 보였다. `.lane__tw` 의 `border` 색을 `#ffffff` 로 고정(밝게 값과 같음).
  - **배포 완료(2026-10-29)**: 병합 `f772abb`(PR #116, 22:10 KST) → Vercel 프로덕션 success(`AA3s4FTnWHQrbAkdh3yvpoEan42g`) · 운영 config.js v4.9.9 · tweets.css 반영 확인. 롤백 = 프론트 `0fa3836`(v4.9.8 문서 커밋, 코드는 `0ae3315`).
- **v4.9.8** (일반 패치, 2026-10-29 — 브랜치 `hotfix/bg-deco`, 프론트만): **배경 장식 — 분홍 → 파랑 그라데이션 톤 · 떠다니는 로고 도형 · 폰을 흔들면 흩어짐.** 판단 메모: 새 화면 요소지만 운영자가 일반 패치로 정함(10-29).
  - 화면 뒤 고정 그림 한 장(`#bgdeco`, z-index −1) — 바탕 그라데이션(위 약 60% 분홍 → 아래 파랑, 로고 비율) 위에 로고 도형(동그라미 · 삼각형 · 물결 · 점 · 마름모) 11개를 가장자리에 흩뿌리고, 아래에 긴 지그재그 낙서 선(굵기 5)을 둔다. 도형마다 같은 비율의 그라데이션이 걸려 있고 돌아도 위 분홍 · 아래 파랑이 유지된다(`gradientTransform` 반대 회전). 투명도는 테마별 CSS 토큰(`--bgd-tone` · `--bgd-shape`, 다크 0.16 · 0.7 / 라이트 0.13 · 0.75)이라 다크 · 라이트 바탕색이 그대로 읽힌다.
  - 평소엔 장식마다 방향 · 거리 · 주기(9~16초)가 달라 느리게 떠다닌다(CSS 애니메이션). 폰을 흔들면(`devicemotion`, 중력 뺀 가속도 14m/s² 초과) 장식마다 무작위 방향 · 속도 · 마찰로 튀어 나가 벽 · 다른 장식에 부딪히며 회전한다(속도 · 마찰 적분, 연속으로 흔들면 속도가 쌓이되 상한 = 화면 짧은 변 × 6/초). 흩어진 자리는 새로고침 전까지 유지. iOS 는 첫 터치 때 센서 권한을 물어 거절하면 흔들기만 없다. 움직임 줄이기 설정이면 떠다님 · 흔들기 모두 꺼진다.
  - 새 파일: `js/bglogic.js`(순수 로직 + `bglogic.selfcheck.mjs` 23개) · `js/bgdeco.js`(그리기 · 센서) · `css/bgdeco.css`. 시안 · 실제 크기 캡처 = devpapers `ref/bg-patch-2026-10-29/`.
  - **배포 완료(2026-10-29)**: 병합 `0ae3315`(PR #114, 21:34 KST) → Vercel 프로덕션 success(`FF9p6RLaX8TDXd5T8U5SQCRC377m`) · 운영 config.js v4.9.8 확인.
  - **미확인**: 실기기에서 센서 흔들기 감도(임계값 14 · 세기 0.6~1.6) · iOS 권한 흐름. 롤백 = 직전 프론트 `37962b7`(v4.9.7).
- **v4.9.7** (일반 패치, 2026-10-29 — 브랜치 `hotfix/dot-pop`, 프론트만): **이후 예고 점 팝업 — 제목 한글 · 원문 한 줄씩 marquee, 바깥 누르면 닫힘.** 운영자 핫픽스 요청(v4.9.6 이번주 · 먼 미래 표의 점 팝업).
  - 제목이 길면 팝업이 세로로 비대해지던 것 → 점에서 연 팝업만 한글(`title_ko`) · 원문(`title`, 흐린 작은 글자)을 한 줄씩(`.tt-pop__ln`), 넘치는 줄만 무한히 흐른다(`applyPopMarquees`). 움직임 줄이기면 줄바꿈. 블록 팝업 제목은 그대로.
  - 모바일 표 시트에서 바깥을 눌러도 안 닫히던 것 — 원인: 바깥 닫기 리스너(`wirePopOnce`)가 `buildTimetable`(PC 표 보기)에서만 붙어 모바일에선 없었다 → `wirePop` 이 붙인다. 이벤트 `click` → `pointerdown`(고정 팝업이 있을 때 다른 점 · 블록 클릭이 무시되던 것도 같이). 시트 바깥(어둠)을 누르면 팝업이 떠 있을 땐 팝업만 닫는다(Esc 와 같다). 팝업 폭을 붙이기 전에 정해 높이를 최종 폭에서 잰다.
  - **배포 완료(2026-10-29)**: 병합 `37962b7`(PR #112, 17:22 KST) → Vercel 프로덕션 success(`mewtype-scheduler-gfq3sft7e`) · 운영 config.js v4.9.7 확인. 확인 = self-check timetable 54/54 · render 16/16, 로컬(운영 데이터) PC 표 · 390px 폭 시트에서 마우스로. **남은 확인**: 실기기 터치. 롤백 = 프론트 `4c686e7`(v4.9.6).
- **v4.9.6** (일반 패치, 2026-10-29 — 브랜치 `hotfix/day-nav-live`, 프론트 + 백엔드 두 서비스): **예고보드 하루 04:00 · 오늘 · 내일 예고 넘기기 · 알림 뱃지 빨강 · 라이브 아바타 · 탭 제목 라이브 표시 · 예고 보관함 일자 분리.** 판단 메모: 새 화면 부품(일 이동 버튼 · 화면 넘기기)이 있으나 기존 예고판 · 알림을 보완하는 성격이라 운영자가 일반 패치로 정함(10-29). 보관함 분리도 같은 번호(운영자 — 보관함 분리만 따로 번호를 받는 것은 사용자에게 납득할 만한 번호가 아님). 계기: 자정 무렵 보면 익일 06:00 아침 방송이 「이후 예고」 접힘 안에 있어 내일 아무것도 없는 것처럼 보였다(`classify` 의 `s >= de` 가 경계 뒤를 전부 접음). 명세 devpapers `ref/day-nav/SPEC_DRAFT.md`(3판 보완) · 구현 지시 `ref/day-nav/IMPL.md` · 비교 모형 아티팩트 「예고보드 날짜 구간 비교」 안 4.
  - **프론트**: 예고보드의 하루 06:00 → **04:00**(`timetable.DAY_START_HOUR`, 모니터링 하루 06:00 과 별개). 「오늘 예고」 = 지금 시각이 들어 있는 04:00 하루, 「내일 예고」 = 그다음(`classify().tomorrow`), 「이후 예고」 = 그 뒤 · 시각 미정. PC 표 = 두 화면(`.tt__rail` · `.tt__strip` · `.tt__pane`, 멤버 칸 고정)을 일 이동 버튼(내일 0건 비활성 · 건수 알약)과 마우스 끌기로 넘김, 4시간 축, 자정 점선 → 익일 새벽 칸(`--color-dawn`). 보는 화면은 저장 안 함(첫 입장 = 오늘), 재렌더에 유지, 내일 0건 · 04:00 에 오늘로. 카드 보기 · 모바일 = 오늘 카드 뒤 내일 구분선 + 내일 카드. 종료 카드는 04:00 에 빠짐. 트윗 뱃지 청록 → 빨강(`var(--color-live)`) · 아바타 청록 링 삭제, 라이브 멤버 예고판(레인) 테두리 빨강 · 글로우(`.lane--live`, 카드 보기 · 모바일만 — 테이블 보기는 없음, 모바일 점 `.dot--live`), 탭 제목 `🔴 LIVE n · …`.
  - **백엔드**: `preview_archive.json` 을 캐시(보관 7일) + `preview_archive/YYYY-MM-DD.json` 으로 나눔(`archive_rotate.PREVIEWS`, 열쇠 = id + 보관 시각). 웹 모니터 지난 날짜 예고 팝업은 그날~사흘 뒤 일자 파일에서(`monitor_report.extend_lookup_for_day`). 첫 이전 = `scripts/split_archives.py`(dry-run: 예고 136건 → 캐시 18건 + 일자 파일 41개, 잃음 · 중복 0).
  - **검증**: selfcheck timetable 37 · render 16 · king 48 · time · tweetlogic 85 · songs 72, `python -m src.backend.archive_rotate` · `monitor_report` · `telegram_app` 통과. 로컬(시각을 옮기는 fixture 서버, PC Chrome 1920 · 900px · 390px iframe): 10/30 01:00 오늘 예고 = 10/29 04:00 ~, 버튼 · 끌기 넘기기, 끝 쪽 · 내일 0건 고무줄, 재렌더 유지, 내일 0건 → 오늘 복귀, 0 → 2건 알약 튐 · 처음 까딱임, 04:00 넘어갈 때 내일 → 오늘 복귀 · 종료 블록 제거, 내일 화면 블록 팝업, 카드 보기 · 모바일 내일 구분선, 라이브 아바타 · 점, 탭 제목, 넘치는 폭에서 끌기 꺼짐, 밝게 테마, 콘솔 오류 없음. **미확인**: 실기기 · 움직임 줄이기 설정 · 실제 창 390px(창 크기 조절 불가로 iframe). 운영자 화면 확인(10-29) 뒤: 익일 새벽 칸 진하게(어둡게 4.5 → 8.5% · 밝게 5 → 11%), 라이브 효과를 아바타 → 레인 테두리로 옮기고 테이블 보기에선 뺌. 라이브 레인 효과는 실선 테두리 → 위쪽에서 사라지는 그라데이션 테두리 + 바깥 글로우(안쪽 LIVE 카드 테두리와 겹쳐 보이지 않게). 테이블 보기 「이후 예고」 = **운영자 안 3**: 이번주 테이블(KST 달력 일 ~ 토, 멤버 색 점 · 합동은 한 점에 색 나눔 · 지난 방송 흐림 · 점 호버 · 클릭 = 카드 팝업) + 먼 미래 테이블(날짜 줄 · D-n · 날짜 미정), `planLater` selfcheck. 이어서(운영자 10-29): 점 색 = 네임플레이트와 같은 `--lane-color`, 합동 = 멤버 색 알약 + 보라 테두리, 회원 전용 = 자물쇠, 날짜 칸 고정 폭, 접기 버튼과 두 표를 한 상자로 + 점 범례. **모바일 「표」 버튼**(하단 줄 오른쪽 끝, 플레이어 버튼과 같은 모양) → 이번주 · 먼 미래 테이블 바텀 시트(`js/weekpop.js`) — 어느 환경에서든 같은 요소를 보게. **남은 것**: 뱃지 색.
  - **배포 순서**: 데이터 첫 이전(스크립트 → data 브랜치 커밋 1개) → `deploy.sh` + `deploy_telegram.sh` → 다음 06:10 정리 `flow="archive"` 확인. 프론트는 병합 = Vercel 배포(파일 이름이 같아 백엔드와 서로 기다리지 않음). 롤백 = 프론트 v4.9.5 판(`d814157`), 백엔드 직전 리비전(일자 파일은 남아도 운영 경로는 안 읽음).
  - **배포 완료(2026-10-29)**: ① 예고 보관함 첫 이전 = data `225a331`(예고만 — `preview_archive.json` 136건 → 캐시 18건 + `preview_archive/` 41개 118건, 잃음 · 중복 0. 같은 실행에서 함께 나뉜 트윗 · 소식 · LLM 판단 몇 건은 커밋하지 않고 다음 06:10 정기 정리에 맡김) ② 병합 `4c686e7`(PR #110, 17:02 KST) → Vercel 프로덕션 READY `dpl_Azs7tmcKMxCsfjHHLboyDXC55Ef4` ③ `mewtype-backend-00190-zjh` · `mewtype-telegram-00128-9qz`. 텔레그램 웹훅 재등록 단계는 이 PC `deploy/env.sh` 에 봇 토큰이 없어 404 였으나 서비스 주소가 그대로라 기존 웹훅이 유지됨(getWebhookInfo: 같은 URL · 대기 0 · 오류 없음). 운영 사이트(`?va=claude`) config.js v4.9.6 · 「오늘 예고 10/29(목) 04:00 ~ 익일 04:00」 · 이번주 10 · 먼 미래 2 · 콘솔 오류 없음 확인. **남은 확인**: 다음 06:10 `flow="archive"` 기록(예고 대상) · 실기기(모바일 표 시트 끌어 내리기) · 트윗 뱃지 색 결정. 롤백 = 프론트 `d814157`(v4.9.5) · 직전 리비전 `mewtype-backend-00189-54x` · `mewtype-telegram-00127-lsb`.
- **v4.9.5** (일반 패치, 2026-10-28 — 브랜치 `hotfix/tws-header`(v4.9.4 위), 프론트만): **트윗 시트 — 머리 줄 정리(운영자 D안).** 한 화면에 같은 멤버 얼굴이 시트 머리 줄 · 선택된 칩 · 글마다 겹쳐 3번 넘게 보여 난잡했다. 머리 부분 정리안 A · B · C(디자인 캔버스)에서 운영자가 B안 머리 줄 + 번역 카드 안 아바타 · 이름 · 핸들 유지 = D안으로 정함. 이어서 운영자: 「멤버 탭 · 번역/원문 · 닫기를 가능하면 한 줄로, 닫기는 없어도 된다」 → 머리 줄 **한 줄** = 멤버 칩 줄(지금 멤버만 얼굴 + 짧은 이름 알약, 다른 멤버는 얼굴 32px + 새 글 수만) + 번역 · 원문. ✕ 단추 · 「@핸들 · 최근 48시간」 줄 · 시트 머리 줄 아바타 · 이름은 없앰(닫기 = 바깥 누르기 · Esc · 폰 끌어 내리기, 시트 이름 `#tws-nm` 은 화면 낭독용, 핸들은 번역 카드마다 + 지금 멤버 칩 `title`), 칩 이름은 `aria-label` · `title` 로. 검증: 로컬 폰 틀 320 · 360 · 390 · 430px · PC — 머리 높이 폰 50px(트윗 칸이 약 36px 넓어짐), 번역 · 원문 단추가 늘 오른쪽 안(360px 이하는 칩 줄이 옆으로 밀림), Esc 로 닫힘, 지금 멤버 알약 위치 = 칩(0px), 칩 화면 낭독 이름 「미야나가 노노카, 새 글 3개」. 롤백 = 프론트를 v4.9.4 판(`342a9ec`)으로. 미확인: 실기기 · 밝게 테마. 병합 `9225e32`(PR #108, 2026-10-28 14:56 KST) · Vercel 프로덕션 배포 success, 운영 사이트 `config.js` v4.9.5 · 트윗 시트 머리 줄 한 줄(칩 + 번역 · 원문, ✕ 없음) · 원문 카드 덮개 10개 모두 표시 · Esc 닫힘 · 맨 아래로 열림 · 스크립트 오류 없음 확인.
- **v4.9.4** (일반 패치, 2026-10-28 — 브랜치 `hotfix/tws-card-swipe`, 프론트만): **트윗 시트 — 폰에서 원문 카드 위 좌우 밀기.** 운영자 폰 확인: 원문(X) 카드에서 좌우로 밀리지 않았다. 원인 = X 카드는 iframe 이라 손가락을 가져가고, 그 위 투명 덮개(`.tws-xcover`, v4.9.1)는 PC · 마우스에만 있었다. v4.9.1 까지는 글 위 시각 줄이 손가락 손잡이였지만 v4.9.3 에서 그 줄을 없애 폰 원문 면에서는 아래 점 줄(20px)만 남았다. PC 는 정상(마우스 끌기로 양쪽 확인). 고침: 덮개를 모든 기기에 씌움(`touch-action: pan-y` — 세로로 밀면 피드 스크롤), 「카드 조작 중」은 카드 밖을 누르거나 번역 면으로 돌아오면 풀림(폰은 mouseleave 가 없어서), 영상 칸으로 넘어올 때 폰도 덮개를 미리 비킴, 안내 문구 하나로. 검증: 로컬 390px 틀에서 덮개가 X 카드 위 맨 앞(`elementFromPoint`) · 터치 pointer 끌기로 원문 → 번역 · 한 번 누름 → 카드 조작 중 → 카드 밖 누름 → 풀림, PC 실제 마우스 끌기 양쪽. 미확인: 실기기 터치(운영자 폰 확인 필요). 롤백 = 프론트를 v4.9.3 판(`5422e67`)으로. 병합 `342a9ec`(PR #107, 2026-10-28 14:56 KST) · Vercel 프로덕션 배포 success(같은 분에 v4.9.5 가 이어 배포됨).
- **v4.9.3** (일반 패치, 2026-10-28 — 브랜치 `hotfix/tweet-sheet-media`, 프론트만): **트윗 시트 — 맨 아래로 열기 · 두 면 겹쳐 밀기 · 번역 면 사진 · 영상.** 등급은 운영자 판정(10-27 트윗 시트 수정의 연장선 → 새 요소가 들어갔지만 일반 패치). ① 열면 맨 아래 — 시트를 열 때 · 연 뒤 멤버에 처음 들어갈 때 최신 글, 연 동안 멤버별 자리 기억(돌아오면 그 자리), 「여기부터 새 글」 선은 표시만. ② ↓ 동그라미 — 맨 아래에서 160px 넘게 올리면 새 글이 없어도 「맨 아래로」(숫자 · 흔들기는 새 글이 있을 때만), 누르면 바닥까지(내려가며 카드가 커져도 끝에서 다시 맞춤). ③ 두 면 겹쳐 밀기 — 번역 · 원문 면을 같은 칸에 겹치고 뒤 면은 투명하게 제자리: 옆으로 밀어 둔 X 카드는 브라우저가 그리지 않아 높이 신호가 없었다(운영 실측 410 → 647px, 넘길 때 커짐). 끌기 · 터치 · 트랙패드 가로 · ←/→ 직접 처리. ④ 번역 면 = X 카드와 같은 뼈대 · 치수(10-28 X embed 실측 — 폭과 무관: 머리 48 · 본문 20/24 · 미디어 · 인용 · 시각 · 아래 100) — 본문 · 인용 본문 칸을 원문 높이만큼 잡아 넘겨도 같은 자리(숨은 칸으로 잼 → 카드 높이 신호가 오면 `xTextH` 로 거꾸로 계산). ⑤ 번역 면 사진 · 영상(썸네일) · 인용 미디어 — 10-28 운영자 법률 재검토(X 카드 함께 · 이름/핸들/시각/링크 · 내려받기 막기)로 v3.8.0 「원문 미디어는 그리지 않는다」를 바꿈. X 규칙(2~4칸 16:9 · 1칸 원래 비율 · 세로 1:1 · 2px · 인용 안은 아래에 붙임), 배경 그림 + 우클릭 · 끌기 · iOS 길게 누르기 막기, 사진은 보기만 · 영상 칸만 원문 카드로 + 같은 칸 멤버 색 글로우. ⑥ 메신저처럼 — 글 위 시각 줄 · 첨부 줄 없앰, 시각은 바닥 줄 한 번 + 날짜 구분선. `tweetlogic` 새 함수(XM · mediaItems · smallUrl · gridOf · singleRatio · mediaBoxH · predictCardH · xTextH · restoreTarget · fabMode · swipeTo · dayLabel · fullLabel) · selfcheck C10~C15(85건) · SPEC 「트윗 시트」 · TERMINOLOGY(겹쳐 밀기 · 미디어 격자). 검증: 로컬(운영 data 사본 + 실제 X 글 7개) — 카드 높이 어림 8개 중 7개 0~3px, 두 면 반투명 겹침 비교로 머리 줄 · 본문 · 격자 · 인용 · 시각 일치(PC 502 · 폰 348px), 영상 글로우 자리 0px, 우클릭 막힘. 자료 = devpapers `ref/tweet-sheet-v493/`(명세 · 시제품 · 실측 · 로컬 확인 도구). Cloud Run 배포 없음. 롤백 = 프론트를 v4.9.2 판(`815db5b`)으로. 미확인: 실기기 터치 · 진동 · iOS 길게 누르기 · 트랙패드 · 밝게 테마 · 움직임 줄이기 · 파노라마 사진 · 인용 본문 줄바꿈 차이 · 긴 URL 줄임. 병합 `5422e67`(PR #105, 2026-10-28 14:24 KST) · Vercel 프로덕션 배포 success, 운영 사이트 `config.js` v4.9.3 · 트윗 시트(맨 아래로 열림 · 날짜 구분선 · 미디어 격자 · 옛 시각 줄 없음 · 스크립트 오류 없음) 확인.
- **v4.9.2** (핫픽스, 2026-10-27 — 브랜치 `hotfix/player-amv`, 곡 데이터 + 프론트 버전 표기): **유메미타 플레이어 — AMV 를 MV 로.** MV 모드인데 愛は衝動 등이 음원으로 나오던 것 — 코드가 아니라 데이터 누락. v4.8.3 조사가 그룹 공식 채널 「Official Music Video」 만 봐서 BanG Dream Channel☆ 의 애니 영상이 빠졌다. 2026-10-27 yt-dlp 재조사 뒤 운영자 확정: TV 애니 「バンドリ！ ゆめ∞みた」 삽입곡 영상 5곡(愛は衝動 · in my words · Face The Next · 一番のひかり · TearJerker(잘린 버전 143초)) + 그룹 채널 미니 애니 5곡(✞animaるパーティ✞ · エンプティパペット · 限界現実サバイブ天使 · ビッグマウス · 夢現妄想世界 — 기존 MV 와 함께) = 10곡 MV 15개 추가(MV 있는 곡 25 → 30). TV 사이즈(90초) OP · ED · にこいちミライ(30초)는 넣지 않음. MV 가 여럿이면 고를 때마다 무작위 — v4.8.3 `mediaCandidates` 그대로(코드 변경 없음). `scripts/apply_song_media.py` 표 · 시드(`assets/songs.json` · `config/songs_seed.json`, 시드에 있는 5곡만) · SPEC 「AMV 기준」 · TERMINOLOGY 「AMV」. 검증: 운영 `songs.json` 사본에 스크립트를 적용해 10곡 `mv` 만 바뀐 것 확인 → 로컬 서버 + Chrome MV 모드에서 愛は衝動 → `5NZp6NKhhlQ` 임베드 재생(애니 화면), 곡 목록 MV 표시 30곡. 운영 data 브랜치 `songs.json` 반영 = data `3d1d5f7`(Contents API, sha 대조 — 75곡 · MV 30곡). Cloud Run 배포 없음(백엔드 코드 변경 없음). 롤백 = data `songs.json` 을 직전 `fd46576` 내용으로 되돌림(프론트는 v4.9.1 판). 병합 `815db5b`(PR #103, 2026-10-27 21:33 KST) · Vercel 프로덕션 배포 success, 운영 사이트 `config.js` v4.9.2 확인. 실기기 미확인.
- **v4.9.1** (핫픽스, 2026-10-27 — 브랜치 `hotfix/tws-pc-popup`, 프론트만): **트윗 시트 — PC 팝업 배경 밀림 · 옮기기 · 대칭 높이 조절 · X 카드 위 밀기, 새 글 도착(PC · 폰), 멤버 칩 아바타.** ① PC 에서 열고 닫을 때 배경이 스크롤바 폭만큼 오른쪽 · 왼쪽으로 움직이던 것 — 잠그는 동안 `html.tw-gutter`(`scrollbar-gutter: stable`)로 자리를 비워 둠(비운 자리는 어둠과 같은 색). ② PC 팝업: 높이 = 창의 90%(전 최대 660px) · 머리 줄을 잡아 옮기기(열 때마다 가운데) · 위 · 아래 가장자리를 끌면 위아래 대칭으로 높이 조절(`mew:twh` 에 기억, 더블클릭 = 90%) · 끄는 동안 「높이 Npx · 창의 N%」. ③ PC 원문 면: X 카드(iframe) 위에서는 옆으로 밀 수 없던 것 — 작성자 줄 아래를 투명한 카드 덮개(`.tws-xcover`)로 덮어 밀기 손잡이로, 한 번 누르면 덮개가 비켜 카드 조작(영상 · 링크), 카드 밖으로 나가면 다시 덮임(마우스 · PC 폭만). ④ 새 글 도착(PC · 폰): 열린 시트의 다른 멤버 칩 새 글 수가 폴링 때 안 바뀌던 것(보고 있는 멤버 글이 그대로면 갱신을 건너뜀)을 고침 · 새 글이 오면 목록을 다시 그리지 않고 새 글만 끼움(`_patchFeed` + `tweetlogic.reconcileUnits` — 기존 X 카드가 다시 불러와지며 깜빡이던 것) · 맨 아래였으면 새 글이 아래에서 떠오르고 따라 내려감, 아니면 오른쪽 아래 ↓ 동그라미(새 글 수 · 약하게 흔들림 · 누르면 맨 아래 + 새 글 테두리 한 번 빛남) · 화면 낭독기 알림 한 문장. ⑤ 멤버 칩 왼쪽 원 = 예고판 네임플레이트 아바타 이미지 + 레인 색 테두리(전엔 레인 색 동그라미). 시안 = Artifact 「트윗 팝업 시안 v4.9.1」(마이크로인터랙션은 ui-ux-pro-max 가이드 — 접근성 상태 알림 · 움직임 줄이기 · 들어올 때보다 짧은 나가기). selfcheck tweetlogic 56건(C9 9건 추가). 확인 · 미확인은 SPEC 「트윗 시트」 절 「v4.9.1 확인 · 미확인」. 병합 `0fe9dec`(PR #102, 2026-10-27 20:37 KST) · Vercel 프로덕션 배포 READY(`dpl_HiNDBXVWusoRssAEJt88HvSLvsod`), 운영 사이트 `config.js` v4.9.1 · `tweets.js` · `tweets.css` 새 판 확인. 롤백 = v4.9.0 `2cad9f5` 판으로 되돌림(프론트만). 운영 화면에서 눈으로 본 확인은 아직.
- **v4.9.0** (마이너, 2026-10-27 — 브랜치 `hotfix/self-reply-fill`, 백엔드 + 프론트 + 배포 구성): **자기 답글 보충 · 빠진 트윗 상시 조사 · 트윗 시트.** 새 번호 등급(메이저 · 마이너 · 일반 패치, 새 요소 = 마이너)의 첫 적용. ① **상시 조사**(접수 서비스 `/gap-check`, Scheduler `mewtype-gapcheck` 매분): fxtwitter 최근 글 목록(새 글 창 10분, KST 정각만 전체 조회)으로 폰 알림이 빠진 본인 글 · 자기 답글을 찾아 **보충 작업**(`/gap-fill`, 큐 `mewtype-gapfill` 동시 1)으로 넣는다 — 자기 답글은 바로, 일반 글은 게시 7분 뒤(최대 10분 목표). 조사 1회 20초 상한 · 5명 전부 실패 3회 연속이나 429 면 10분 쉼. `/ingest` 의 즉시 보충(`_fill_member_gaps`)은 없앰. 폰 · 보충이 겹치면 판정 · DM 한 번(`dup` 이면 생략, 「폰 늦게 도착」 기록). ② **자기 답글 · 글타래**: `reply_to_id`(계약 I) · 글타래 수명 = 가장 늦은 글 + 48h · 원글이 빠졌으면 글타래째 다시 올림(보관함 캐시 → 일자 파일, 관리 페이지에서 지운 글 포함 — 모니터 warn). ③ **일일 묶음 잡**(쓰기 서비스 `/daily`, Scheduler `mewtype-daily` 06:00 KST): 06:10 `/monitor` · 06:20 `/websub-renew` 를 큐 `mewtype-daily`(4회)로 예약하고 baseline tick — Scheduler 잡 4 → 3개(무료 범위). 스테이징은 Scheduler 를 만들지 않음 · KST 05:50~06:30 에는 `scheduler.sh` 거부. ④ **트윗 시트**(프론트, 말풍선 · 모바일 토스트 대체): 폰 = 아래 시트, PC = 가운데 팝업 보드 · 글마다 한 면(번역 / X 원문 카드)을 칸 전체 폭으로, 옆으로 밀어 그 글만 전환 · 머리 줄 탭 = 모든 글 · 첨부 줄 · 사진 버튼 · 두 면 같은 높이 · 멤버 색 바탕(글자색 = 대비 큰 쪽) · 멤버 칩 · 글타래 끌어올리기 · 「여기부터 새 글」 · 마이크로인터랙션. 순수 로직 `tweetlogic.js`(+ selfcheck 47건). 번역 글자 폭 폰 390px 110 → 322px. 명세 · 검증 = devpapers `ref/self-reply/`(patch_spec · ui_spec · verify_spec · verify_result_20261027 · ui_prototype). 구현은 Haiku 5.5, 검토 · 점검은 Opus. 검증: 백엔드 self-test 46/46 · 프론트 selfcheck 6종 · 실제 fxtwitter/vxtwitter 응답 해석 · 로컬 화면(PC · 폰 틀) · 스테이징(인증 · `/daily` 중복 방지 · 보충 작업). **미확인 · 주의**: Cloud Run 에서 fxtwitter 최근 글 목록이 간헐적으로 404(10-27 17:00 KST 5명 전부 → 17:26 정상) — 실패하면 다음 회차가 다시 찾음, 시간대별 실패율 관찰 필요. 정각 전체 조회 → 후보 적재 → 보충의 운영 연속 흐름 · 자기 답글 실보충은 배포 뒤 관찰. 키보드 포커스 복귀 개선은 보류. 배포 `mewtype-backend` 00188 · `mewtype-telegram` 00127(롤백 = 00186 · 00126, Scheduler 는 main v4.8.6 판 `scheduler.sh` 로 옛 잡 3개 복구 후 `mewtype-daily` · `mewtype-gapcheck` 삭제). 웹훅 재등록 스크립트는 이 PC 의 `env.sh` 봇 토큰이 유효하지 않아 404 — 서비스 주소가 그대로라 기존 등록 유지(확인 필요).
- **v4.8.6** (핫픽스, 2026-10-26 — 브랜치 `hotfix/archive-split`, 백엔드 + 관리 페이지): **보관함 캐시 · 일자 분리 — GitHub 1MB 읽기 한계 대비.** `tweet_archive.json` 이 888,969B(10-26)로 11-03 전후 1MB 를 넘으면 Contents API 가 내용을 비워 줘 개인 트윗 저장이 전부 막힐 참이었다. 트윗 · 소식 · LLM 판단 기록 보관함을 **캐시 보관함**(파일 이름 그대로 — 트윗 게시 7일 · 소식 보관/행사 날짜 중 늦은 것 30일 · LLM 판단 21일) + **일자 보관함**(`tweet_archive/` · `notice_archive/`(+ `index.json`) · ops `llm_actions/` 의 `YYYY-MM-DD.json`)으로 나누고, 매일 KST 06:10 `/monitor` 의 **보관함 정리**(`archive_rotate.py`, 대상마다 한 번에 일자 파일 3개 · 캐시 800KB 안전장치 · 모니터 `flow="archive"`)가 옮긴다. 소식 「이미 본 트윗」은 색인 id 까지 봐 옛 트윗을 다시 넣어도 영구히 안 올라가고, 30일 지난 행사와 같은 URL · 제목의 새 글(앞날짜)은 새 소식으로 올라간다. LLM 판단 기록은 300건 자르기를 없애고(넘는 판단이 사라지던 것) 판단 후 21일만 반려 · 재판단 · 사용자 판단 가능(서버 거절 + 관리 페이지 판단마다 기한 · 안내 문구). 웹 모니터 지난 날짜 팝업은 일자 파일 · 색인에서 찾는다. 밀린 분량은 `scripts/split_archives.py` 로 1회 이전(git 커밋 1개/브랜치). 상세 SPEC §8.18 · 계약 H · I, 용어 「보관함 용어」. 구현 일부(LLM 기록 · 관리 페이지 · 소식 색인 · 웹 모니터)는 Haiku 5.5 가 하고 Opus 가 검토. 병합 `576ae34`(PR #98), **배포 완료** `mewtype-backend` 00186 · `mewtype-telegram` 00126(롤백 = 00184 · 00125). **첫 이전 완료**(10-26) — data `f33db54`(트윗 794건 → 캐시 91건 104KB + 일자 파일 40개 · 소식 115건 → 캐시 66건 148KB + 일자 파일 15개 + 색인) · ops `9260c86`(LLM 판단 209건 → 캐시 207건 + 일자 파일 1개), 잃은 항목 · 중복 0. 이전 커밋이 이 PC 의 git autocrlf 로 브랜치 전체 파일을 CRLF 로 바꿔 넣어 바로 LF 로 되돌렸다(data `fd46576` · ops `5a83fed`, JSON 이라 그동안 읽기는 정상). 미확인: 첫 보관함 정리(10-27 06:10) 실동작 · 관리 페이지 기한 표시 실화면 · 웹 모니터 지난 날짜 팝업(일자 파일).
- **v4.8.5** (핫픽스, 2026-10-26 — 브랜치 `hotfix/text-cursor`, 프론트만): **화면 크롬 글자 위에서 텍스트 커서(I-빔) 제거.** `css/reset.css` 에 `body { cursor: default }`(cursor 는 상속) — 직접 cursor 를 지정한 버튼 · 링크 · 손잡이와 input/textarea 는 그대로, 글자 선택(user-select)은 안 건드림. 상세 내용(소식 팝업 카드 제목 · 본문 `.ntc-card__tt/__body`, 트윗 번역 말풍선 `.lane__thread__msg/__quote`, 타임테이블 팝업 `.tt-pop__body`, 하단 디스클레이머 `.fdisc__list`)은 `cursor: auto` 로 복원. `monitor.html` 제외. PC Chrome 에서 계산된 cursor 값 실측 확인(모바일 · 밝게 테마 · 운영 데이터 미확인). 병합 `8d96f1d`(PR #95), Vercel 배포 완료.
- **v4.8.4** (핫픽스, 2026-10-25 — 브랜치 `hotfix/footer-version-reset`, 프론트만(+ 문서), 병합 `8e0bb69`(PR #94), **Vercel 배포 완료**(production `8e0bb69` READY), 실기기 미확인): **음원 · MV 스위치 + 하단 버전 버튼 + 모니터 사이트 기록 초기화 + 모바일 멤버 점 튀어오름이 보드를 덮지 않게.** 운영자가 확정한 시안 3건(`Main` · `Footer` · `Monitor`)대로 구현.
  ① 플레이어 [음원 | MV] 전환을 두 칸 버튼에서 **버튼 하나의 스위치**로(`button.mp-media[role=switch]`, 어디를 눌러도 반대 모드, 손잡이가 옮겨 가며 라벨을 가린다). 동작(재생 중 전환 = 지금 영상 유지 + 「다음 영상부터 …」 · 아니면 바로 다시 불러 둠 · MV 첫 안내)은 그대로. 움직임 줄이기면 없음.
  ② 하단 「ver. ♾️」가 **버튼**이 됐다: 마우스 2초 · 터치 0.6초 길게 누르기 · 키보드 포커스 2초 → 현재 버전 · 날짜 말풍선(`js/config.js APP_VERSION · APP_DATE`, `main.js initVersionButton`). 빠른 탭 15번 모니터 이스터에그는 그대로이고, 길게 눌러 말풍선이 뜬 뒤의 click 1회만 카운트에서 뺀다. 글자 선택 · 길게 누르기 메뉴는 막음.
  ④ 모바일 하단 멤버 점 튀어오름(v4.8.0)이 점 띠(44px) 밖으로 나가 보드를 덮던 것 — 1.35배 + 위로 4px(최대 약 42px + 들림) → 1.1배 + 링 2px → 3px 한 번(최대 약 40px, 들림 없음). `css/timetable.css dot-pop`. 확인: 400px 폭, 넘길 때 점 최대 범위 621.8~662.2px ⊂ 띠 620~664px(보드 아래 끝 620.4px).
  ③ `monitor.html` 맨 위 막대(44px) 「사이트 기록 초기화」 → 확인 창 → `localStorage.clear()`. 지우는 키 목록은 `docs/SPEC.md` 「운영 모니터 `monitor.html`」 절. 저장소를 못 쓰면 「이 브라우저에서는 기록을 지울 수 없어요.」.
  상세 `docs/SPEC.md` 「음원 · MV 전환」 · 「프론트 풋터 — 버전 버튼」 · 「운영 모니터 `monitor.html`」, 용어 `docs/TERMINOLOGY.md` 「프론트 풋터 · 모니터 용어」.
  검증(로컬 서버 + Chrome): 스위치 — 같은 칸을 눌러도 반대 모드 · 손잡이 0.34s · 저장값 · 「다음 영상부터」 안내 유지. 버전 버튼 — 마우스 2초 말풍선 · 벗어나면 숨김, 터치(PointerEvent 시뮬레이션) 0.2초 탭은 무반응 · 0.7초 길게 누르기 말풍선 · 뗀 뒤 3초에 숨김 · 길게 누른 뒤 click 은 이스터에그에서 제외 · 15px 움직이면 취소, 빠른 탭 15번 → `monitor.html`. 하단 막대 높이 45px 유지(구현 첫 판은 53px 로 커져 `.foot-ver-wrap` 음수 여백으로 고침) · 디스클레이머 팝업 폭 = 업데이트 시각 ~ 버전 사이. 초기화 확인 창(왼쪽 칸 줄바꿈 → `max-content` 로 고침) · 되돌리기 → 저장값 0개 · 알림. 밝게 테마. 미확인: 실기기 터치 길게 누르기(복사 메뉴 · 글자 선택 막힘).
- **v4.8.3** (핫픽스, 2026-10-25 — 브랜치 `hotfix/player-mv`, 프론트 + 백엔드 · 관리 페이지, 병합 `f5ac029`(PR #93), **배포 완료**(Vercel production `f5ac029` READY · `mewtype-backend` 00184 · `mewtype-telegram` 00125, 롤백 = 00182 · 00124), **data 브랜치 `songs.json` 반영 `37f5153`**(75곡 · MV 25곡 · 唱 2024 추가), 실기기 미확인): **플레이어 음원 · MV 전환 + 곡 데이터 `alt` · `mv` · `singers` + 그룹 표시 이름 「夢限大みゅーたいぷ」.** 곡마다 「음원 영상」(대표 `id` · `alt`)과 「MV」(`mv`)를 두고, 재생부 곡 정보 줄 오른쪽 [음원 | MV] 전환(localStorage `mew.player.media`). 음원 · MV 가 여럿이면 고를 때마다 무작위. MV 모드는 MV 가 있으면 MV, 없거나 재생 불가면 음원으로 조용히 폴백. 재생 중에 전환하면 지금 영상은 그대로 두고 「다음 영상부터 MV로 / 음원으로 재생됩니다.」 안내(운영자 결정). 재생 불가(오류 · 감시 — 프리미어 대기 2초, 그 밖 8초)는 남은 후보로 먼저 넘기고, 다 떨어지면 「이 곡은 지금 재생이 불가능해요… 다음 곡으로 넘어갈게요!」 3초 뒤 다음 곡(넘어갈 곡 없으면 「이 곡은 지금 재생이 불가능해요.」만) — `player.js onUnplayable · nextInQueue`, 안내는 플로팅 창이면 창 바로 위에 뜬다. 歌ってみた 표시 영상은 MV 로 묶지 않고 별개 곡(唱 2024, 「아라레, 리츠」 — `singers`). 곡 목록 줄 「MV」 표시. 부른 사람 표시는 `singers` 가 있으면 그 멤버들을 **쉼표로**(「아라레, 리츠」). **그룹(`who: "group"`) 표시 이름이 「그룹」 → 「夢限大みゅーたいぷ」**(점 색은 그대로, 팬 화면 `memberOf` 전부 — 관리 페이지 멤버 선택 칸은 그대로).
  백엔드 · 관리 페이지: `songs.py EDITABLE` 에 `alt` · `mv` · `normalize_media`(URL → ID, 잘못된 ID · 중복 · 음원/MV 겹침 오류), `admin.html` 곡 수정 창에 두 textarea. `telegram_app._song_edit_commit` 은 그대로. `scripts/apply_song_media.py` 로 시드(`src/frontend/assets/songs.json` · `config/songs_seed.json`) 갱신 — 65곡 · alt/mv 23곡 · 唱 추가(표의 4곡은 시드에 없어 건너뜀).
  **운영 반영 방법(운영자 승인 뒤, 코드 저장소 밖에서)**: 데이터 저장소에서 data 브랜치 `songs.json` 을 받아 `python scripts/apply_song_media.py <받은 songs.json>` 으로 갱신한 뒤 같은 파일을 data 브랜치에 커밋한다 — 이 코드 커밋은 운영 data 를 바꾸지 않는다. 운영 songs.json 이 시드와 다르면(신곡 자동 등록분) 스크립트는 표에 있는 id 만 건드린다.
  검증: `python -m src.backend.songs` · `python -m src.backend.admin_api` · `node src/frontend/js/songs.selfcheck.mjs` 통과, `node --check player.js`. 로컬 서버 + Chrome 으로 실제 YouTube 재생 확인(PC 도크 · 모바일 시트 · 플로팅 창 · 밝게 테마 — 프리미어 대기 2초 폴백 · 재생 중 전환 · 재생 불가 안내 · MV 모드 + 오마카세, 상세 SPEC 「음원 · MV 전환」 검증 줄). 실기기 · 관리 페이지 저장 end-to-end 미확인.
- **v4.8.2** (핫픽스, 2026-10-25 — 브랜치 `hotfix/queue-focus`, 프론트만, 병합 `e1c3dc7`(PR #92), **Vercel 배포 완료**(production `e1c3dc7` READY)): **플레이어 재생목록 — 곡이 바뀌면 지금 곡 줄로 스크롤.** 재생 중인 곡이 바뀌면(다음 곡 · 이전 · 셔플 · 오마카세 · 재생목록 탭 열기) 재생목록 안에서 그 줄이 보이는 영역의 위 1/3 지점에 오도록 부드럽게 스크롤한다. 이미 위 12% ~ 아래 88% 안에 보이면 움직이지 않고, 사용자가 목록을 직접 스크롤(휠 · 터치)한 뒤 4초는 건너뛴다(곡을 눌러 바꾼 경우는 즉시). 목록 안에서만 스크롤하고 움직임 줄이기면 즉시 이동. 위치는 화면에 보이는 기준(`getBoundingClientRect`)으로 잰다. `player.js focusQueueCur`. 시안 아티팩트 「재생목록 자동 포커스 시연」. 실기기 미확인.
- **v4.8.1** (핫픽스, 2026-10-25 — 브랜치 `hotfix/omakase-listened`, 프론트만, 병합 `b7795fd`(PR #91), **Vercel 배포 완료**(production `b7795fd` READY)): **랜덤플리 오마카세 — 최근에 들은 곡은 조금만 섞기.**
  - 계기: 퇴근길 40분(약 10곡)처럼 매일 앞쪽 몇 곡만 들으면, 누를 때마다 전체를 새로 섞는 방식은 날이 갈수록 들어 본 곡이 많이 나온다(하루 10곡 중 7일 이내에 들었던 곡 평균 5.2곡 · 첫 곡이 그런 곡인 날 52% — 시안 모의 실험).
    섞기 자체(Fisher–Yates)는 정상이었다(100만 회 카이제곱 검정 통과).
  - **들은 곡 기록**: 곡이 재생되는 시점(YouTube `PLAYING`, 곡을 고를 때마다 한 번)에 localStorage `ymmt_listened` = {곡 id: KST 날짜}에 적는다. 오마카세 곡뿐 아니라 플레이어에서 재생한 모든 곡. 이 브라우저에만 남는다.
  - **순서**(`songs.js omakaseOrder`): A = 7일 동안 안 들은 곡(기록 없음 · 7일 이상 전 · 날짜가 이상한 기록), B = 7일 이내에 들었던 곡(오늘 = 0일 ~ 6일 전). 둘 다 Fisher–Yates 로 섞고,
    A 곡 사이 틈(n−1칸)마다 B 의 다음 곡이 50% 확률로 들어간다 — 떨어지면 그 곡은 건너뛰고(다음 틈엔 B 의 다음 곡), 틈을 다 봤거나 B 를 다 쓰면 끼워지지 못한 B 는 섞인 순서대로 맨 뒤. 첫 곡은 A 가 있으면 늘 A, A 가 없으면 예전과 같은 완전 무작위.
    x = 50% · N = 7일(운영자 결정 2026-10-25). 기록 초기화는 없음(날이 지나면 B 가 A 로 돌아옴).
  - 시안: 아티팩트 「골고루 오마카세」(claude.ai/artifact/8dsTprvFqux9mC1R2KdjXC) — 1판 바퀴 방식 → 운영자 설계(A/B 끼워 넣기) 2판 → 재생 시 기록 · 초기화 시점 3판. 시안 모의 실험(전체 74곡 · 하루 10곡 · 28일 평균, 1,000회): 하루 10곡 중 7일 이내에 들었던 곡 5.2곡 → 3.0곡(x 50% · 7일), 첫 곡이 그런 곡인 날 52% → 0%.
  - 확인: `songs.selfcheck.mjs` 60개 통과(오마카세 10개 추가 — 곡 빠짐 · 겹침 없음, 첫 곡 A, 틈마다 B 한 곡, B 30곡이면 평균 15곡 끼움, x 0 · 100%, 7일 경계) · 자체 점검 5종 통과.
    로컬 Chrome PC 도크: 기록 30곡을 미리 넣고 「전체」 → A 34 · B 30, 첫 곡 A, 틈 33칸 중 14칸에 B, 남은 B 16곡은 뒤 · 곡 목록에서 고른 곡 · 다음 곡 버튼도 재생 시 기록 ·
    「커버」 → 방금 들은 곡이 2번째 틈에 끼워짐. 모바일 폭(390px iframe, 운영 데이터 사본 74곡): 오리지널 12곡을 어제 · 4곡을 7일 전으로 기록해 두고 「오리지널」 → 32곡, 첫 곡 A, B 12곡 중 5곡 끼움 · 7곡 뒤,
    7일 전 곡은 A, 재생목록 탭으로 이동 · 재생 시 기록. 콘솔 오류 없음. 실기기 미확인. 재생할 수 없는 곡(임베드 불가)은 재생되지 않아 기록도 안 된다 — 계속 A 로 남는다.
- **v4.8.0** (기능, 2026-10-24 — 브랜치 `feat/micro-interactions`, 프론트만, 병합 `120e6b8`(PR #90), **Vercel 배포 완료**(production `120e6b8` READY)): **마이크로 인터랙션 — 직관성이 떨어지는 조작 9곳에 붙인 보조 동작.**
  - 시안: 아티팩트 「유메미타 마이크로 인터랙션」(claude.ai/artifact/TUtSrJjBmNjxYJEFNQoxq3) — 1판 14곳 → 운영자 검토로 곡 담기 날아가기 · 하단 디스클레이머 2초 표시 · 행사 배너 끌기 단서를 빼고,
    타임테이블 넘침 표시를 다시 그림(그림자 → 끝 흐림 + 화살표) · 멤버 슬라이드 놓은 뒤 「툭」 수정 · 손잡이 안내 1회 · 시트 손잡이 줄 고정을 더한 2판.
  - **끌어 닫기**(공용 `js/sheetdrag.js`): 소식 시트 · 플레이어 시트(모바일)는 아래로, 트윗 토스트는 위로(실제로는 위에서 내려오는 토스트 — 시안과 다름). 닫힘 선(높이 30% · 최대 150px)을 넘으면 손잡이가 길어지며 진동, 빠르게 튕겨도 닫힘, 덜 끌면 튕겨 돌아감. 소식 시트는 손잡이 줄 고정 · 내용만 스크롤(전엔 손잡이도 같이 스크롤됐다).
  - **트윗 없는 네임플레이트**(`tweets.js _noTweet`): 흔들림 + 「(이름)의 새 트윗이 아직 없어요」.
  - **플레이어**(`player.js`): 반복 · 셔플 상태 말풍선(`sayCtl`) · ✕ 접혀 빠지기 · 비우기 뒤 5초 되돌리기(`.mp-undo`) · 모바일 밀어서 빼기(`initQueueSwipe`) · 손가락 위치 막대 시간 말풍선 + 1분마다 진동 · PC 손잡이 더블클릭 첫 안내(`localStorage` `mew.tip.grip-dblclick`, 이 브라우저에서 1회).
  - **PC 타임테이블 넘침 표시**(`timetable.js wireOverflow`) · **모바일 멤버 슬라이드**(`render.js`): 점 튀어오름 + 진동 · 첫 방문 힌트(`mew.tip.lane-swipe`, 1회) · 마우스로 놓은 뒤 감속하며 이어 미끄러지기(스냅을 미끄러짐 뒤에 켬).
  - 확인: 로컬 서버 + 운영 데이터 사본, 데스크톱 Chrome 980px · 500px 에서 전 항목 동작(모바일은 가짜 터치 이벤트) · 자체 점검 5종 통과. 실기기 터치 · 진동 · iOS · 밝게 테마 · 움직임 줄이기 미확인.
    테스트 중 플레이어 시트가 한 번 저절로 열려 있었는데 재현 안 됨(원인 확인 필요). 상세 `docs/SPEC.md` 「마이크로 인터랙션」, 용어 `docs/TERMINOLOGY.md`.
- **v4.7.6** (핫픽스, 2026-10-24 — 브랜치 `hotfix/player-edge-tuck`, 프론트만, 병합 `957283f`(PR #89), **Vercel 배포 완료**(production `957283f` READY)): **모바일 플로팅 플레이어 가장자리 넣기.**
  - 손잡이 줄을 잡고 화면 좌우 끝 너머로 밀면 빛 띠 · 저항 · 진동이 차오르고, 다 찬 채 놓으면 가장자리에 들어가 영상 끝 14px + 손잡이 탭 24px 만 남는다. 탭을 누르거나 바깥으로 끌면 다시 나온다. 넣은 동안 재생은 계속, 손잡이 줄 버튼은 잠김.
  - `player.js`(`tuckFrame` · `untuckFrame` · `pullStart/Move/End` · `initGripDrag`, 프레임 = [탭 · 본체 · 탭] 가로 구조) · `css/playerpop.css`(`.mp-ftab` · `.mp-edge`). PC 는 변경 없음. 상세 `docs/SPEC.md` 「플레이어」 가장자리 넣기, 용어 `docs/TERMINOLOGY.md`.
  - 진행: 시안을 아티팩트로 만들어 운영자와 조정(안내 문구 없앰 · 영상 일부 보이게 · 56 → 28 → 14px · 넣은 동안 버튼 잠금) → 명세를 써서 Haiku 가 구현 → Claude 가 코드 검토 · 브라우저 확인.
  - 확인: 로컬 Chrome 모바일 폭(390px iframe)에서 재생 중 왼쪽으로 밀어 넣기 · 넣은 위치 · 탭 · 빛 띠 · 재생 유지(값 56px 일 때). 14px · 버튼 잠금 · 꺼내기 · 오른쪽 넣기 · 실기기 터치 · 진동은 미확인.
  - 정책: 넣은 동안 보이는 영상이 200×200 보다 작다 — 운영자 판단, YouTube 정책 위반 여부 미확인.
- **v4.7.5** (핫픽스, 2026-10-24 — 브랜치 `hotfix/notice-bar-new`, 프론트만, 병합 `a919347`(PR #88), **Vercel 배포 완료**(production `a919347` READY)): **PC 소식 막대에도 분류 칩 + 새 소식 점.**
  - PC 접힌 막대 = [램프] [분류별 건수 칩] [오늘 n · 7일 안 n] [티커] [▾] [테마] — 모바일에만 있던 분류 칩(아이콘 + 건수, 누르면 그 분류로 펼침)을 PC 에도. 「소식」 글자는 PC 에서도 숨김.
  - **새 소식 점**(PC · 모바일): 오늘(KST) 들어온 소식(`first_seen`)이 있는 분류 칩 오른쪽 위에 빨간 점, 자정에 꺼짐. 칩 폭을 안 늘리게 겹쳐 둠.
  - 경위: 10-24 오전 작업이 워크트리에 커밋되지 않은 채 남아 v4.7.2 ~ v4.7.4 병합 때 빠졌다(코드 주석은 v4.7.3 으로 적혀 있던 것을 v4.7.5 로).
  - 확인: 로컬(운영 데이터 사본)에서 PC 1400px · 모바일 폭 — 칩 6개 · 칩 클릭 → 그 분류 탭 · 점 표시(시험용으로 한 건 `first_seen` 을 오늘로) · 콘솔 오류 없음. 밝게 테마 · 실기기 미확인.
- **v4.7.4** (핫픽스, 2026-10-24 — 브랜치 `hotfix/tweet-gap-fill`, 백엔드만, 병합 `324ba4e`(PR #87), **배포 완료 `mewtype-backend` 00182 · `mewtype-telegram` 00124, 롤백 = 00180 · 00123**): **빠진 트윗 보충 — 폰 알림이 빠진 멤버 트윗을 서버가 최근 글 목록에서 찾아 넣는다.**
  계기(10-24): 13:34:24 노노카 한글 트윗(「♡🐰릴리스 이벤트🩹♡ 2027.01.24(일) 서울에서 유메미타의 첫! 한국 릴리스 이벤트」) · 13:34:25 자기 답글이 서버에 오지 않았다 —
  2분 뒤 13:36 글은 왔고, 13:15 ~ 13:26 서버엔 요청 자체가 없었다(폰 Automate · X 웹푸시 쪽, 원인 미확정). 운영자가 한글 글을 관리 페이지로, 답글은 /ingest 로 넣었다.
  ① `vxtwitter.fetch_profile_statuses(handle)` — fxtwitter API v2 `/2/profile/<핸들>/statuses`(최근 약 20건 · 리트윗 섞임). 한도 IP 당 분당 1,000회(docs.fxembed.com) — A안 추가 호출은 멤버 트윗 1건당 1회(최근 7일 하루 12 ~ 30건).
  목록 API 의 `replying_to` 는 객체(`{screen_name, status, …}`) — 단건 조회의 문자열과 달라 핸들만 꺼낸다(실데이터 시험에서 찾은 버그, 고침).
  ② `xtweet.gap_candidates` — 본인 작성 · 리트윗 아님 · 남에게 단 답글 아님(자기 답글 포함) · 48h 안 · 스레드 + 보관함에 없음 · 방금 받은 글 아님, 오래된 것부터 최대 3건.
  ③ `telegram_app._fill_member_gaps` — `/ingest` 의 멤버 갈래가 개인 트윗 처리를 마친 뒤 호출, 고른 트윗을 `_maybe_personal_tweet` 로(번역 · 예고 · 취소 · 변경 판정 그대로) · 모니터 WARN `gap-fill` · 실패는 0.
  ④ `_tweet_del_commit` — 지운 트윗을 `tweet_archive.json` 에 `archived_reason: deleted` 로(보충이 되살리지 않게, 스레드 병합은 보관함을 안 봐 다른 동작 그대로).
  운영자 결정: 확인 시점 = A안(멤버 트윗이 들어올 때만, 정기 수집에서는 안 함) · 자기 답글 포함.
  실측(10-24, 쓰기 없음): 5명 목록의 일반 글 66건 중 서버가 못 받은 것 3건(오늘 노노카 · 10-19 유노 「千石ユノ主催DJイベント」 공지 · 10-19 리츠) — 약 5%. 자기 답글 6건 중 폰으로 온 것 0건
  (1건은 운영자 요청으로 손으로 넣은 것). 오늘 상황 재현(13:34 두 건을 모르는 것으로, 13:36 알림 시점) → 두 건 모두 보충 대상.
  배포 직후 48h 안의 자기 답글 3건(아라레 10-23 21:54 · 노노카 10-22 14:27 · 미야코 10-22 22:39)이 그 멤버의 다음 알림 때 올라간다.
  검증: `python -m src.backend.vxtwitter` · `xtweet` · `telegram_app`(보충 · 삭제 기록 · 조회 실패) 통과 · 전체 모듈 self-test 27개 통과(v4.7.3 위).
  운영 첫 동작(10-24 16:16 KST, 배포 직후): 이미 받은 미야코 15:20 글을 `/ingest` 로 다시 보냄 → 원래 글 `dup` · `gap_filled: 1` — 10-22 22:39 미야코 자기 답글(`2113264023919865890`, 코미컬라이즈 안내)이
  원문 · 번역 · 링크 카드 이미지와 함께 저장되고 모니터 WARN `gap-fill` 1건. 응답 21.3초(보충 1건 포함 — 폰 Automate 는 재시도 없이 기다림, 원래 글은 먼저 저장돼 늦어도 유실 없음).
  남은 보충 대상(배포 시점): 아라레 10-23 21:54 자기 답글 — 아라레의 다음 트윗 알림 때.
  배포 뒤 첫 정기 수집(16:20 KST, 00182) 200 · 두 리비전 WARNING 이상 로그 없음.
- **v4.7.3** (핫픽스, 2026-10-24 — 브랜치 `hotfix/live-info-date`, 백엔드만, 병합 `839a606`(PR #86), **v4.7.4 와 함께 배포 완료 `mewtype-backend` 00182 · `mewtype-telegram` 00124, 롤백 = 00180 · 00123**): **라이브공연 공연일 판정 — 원문 입력 + 공연일 = 유메미타 출연일 + 근거 검사 완화 + 공연 이름에 멤버 솔로 공연.**
  계기(10-23): KIMCHIKURA×ANISAMA SEOUL 2027 소식(「2027年1月23日(土)・24日(日)開催」 · 「#ゆめみた はDAY1に出演いたします」)이 라이브공연 탭에서 「공연일 미정」.
  원인: `_notice_categories` 가 공연 판정(`llm.live_info`)에 `body_for_llm`(정규식으로 「M月D日」 · 「M/D」 · 시각 · URL 을 지운 본문, 원래 제목 추출용)을 줘 LLM 이 「1月23日」 을 못 봤고,
  공연일 근거 검사(`_md_in_evidence`)가 날짜를 버렸다. 「2026.10.27」 처럼 점으로 쓴 날짜만 살아남았다. 이 수정(PR #83 `hotfix/live-info-raw`)은 10-23 16:29 KST 에 열렸지만 병합되지 않은 채
  v4.7.1 · v4.7.2 가 배포됐다 — 같은 판정의 공연 이름 프롬프트 수정 `hotfix/live-name-solo`(PR 없음, 120b 미확인)도 함께 묻혀 있었다.
  ① 공연 판정 입력 = 원문(`body_raw`, PR #83 커밋을 옮김). ② 공연 이름 = 멤버 솔로 공연 · 투어 · 프리 라이브 · 합동 공연도 공연(`hotfix/live-name-solo` 커밋을 옮김).
  ③ 공연일 = 유메미타 출연일 — 여러 날이면 글의 「DAY1」 · 「DAY2」 · 「○日に出演」(DAY 번호 = 적힌 개최일 순서, 운영자 확인), 없을 때만 첫날 · 월이 빠진 뒤 날짜는 앞 날짜의 월(전엔 「여러 날이면 첫날」).
  ④ 근거 `date_evidence` = 줄 목록(날짜 줄 + 출연일 줄), 줄마다 원문에 그대로 있어야 하고 고른 날의 「일」 숫자가 그 줄들에 있어야 함(`_day_in_evidence` — 전의 월 · 일 붙여 쓰기 검사는 「24日(日)」 을 버렸다, 실행 확인).
  ⑤ 라이브공연인데 공연일을 못 정하면 모니터 WARN(`live_info: 공연일 못 정함`, 운영자 지정 분류 제외) — 관리 페이지 「확인 필요」 연결은 안 함.
  ⑥ 절차: CLAUDE.md 「버전 올릴 때 할 일」 0단계(병합 전 열린 PR · 병합 안 된 브랜치 확인).
  검증: `python -m src.backend.llm`(여러 줄 근거 · 월 없는 둘째 날 · 근거 없는 날 · 원문에 없는 근거 줄) · `python -m src.backend.telegram_app` 통과 ·
  실제 Groq 120b 3회(다시 묻기 0): KIMCHIKURA 원문 → 2027-01-23(DAY1) · 같은 글 DAY2 변형 → 2027-01-24 · RESONEXT 원문 → 이름 RESONEXT · 2026-12-24 ·
  가짜 LLM 으로 `_prepare_notice` — 공연일 없음 = WARN 1건 · 있음 · 운영자 지정 분류 = 없음, 공연 판정 입력에 「1月23日」 이 들어감.
  소급(10-24, 운영 데이터): KIMCHIKURA 소식 `2113589627122761929` live_date → 2027-01-23(위 120b 판정 결과, data `93a7eb9`). 같은 버그로 공연일 · 이름이 빈 「할로윈 파티 생방송」(`2113601342438785499`, 라이브공연 · 방송)은 운영자 결정 전이라 그대로.
  미확인: 배포판에서 새 라이브공연 소식의 첫 판정 · 원문 입력으로 늘어나는 토큰(이번 실측 공연 판정 입력 약 1,340 토큰/회).
- **v4.7.2** (핫픽스, 2026-10-24 — 브랜치 `hotfix/preview-auto-edit`, 백엔드 + 관리 페이지, 병합 `975b6a2`(PR #85), **배포 완료** `mewtype-backend` 00180 · `mewtype-telegram` 00123, 롤백 = 00178 · 00122): **예고 자동 수정 권한 [수동 · YT · X&YT] + 운영자 지정 시각 보호 + 변경 트윗 감지 게이트 확장.**
  계기(10-23 리츠): 「予定変更💥 …明日の夜23:30からに変更」(자기 21:00 예고 인용)가 본문에 `配信` 이 없어 변경 판정이 불리지 않았고, 운영자가 관리 페이지에서 23:30 으로 고친 시각을
  3분 뒤 수집이 YouTube 예약 시각(옛 21:00 그대로)으로 덮었다(`preview_build` 이 `info_source` personal · x-relay 만 보호). D27(「YouTube API 가 진실」)을 바꾼다.
  ① 운영자 · LLM 이 고친 시각에 출처(`manual` · `personal`)를 남기고, 수집 · 트윗 URL 확정은 YouTube 예약 시각이 실제로 바뀔 때만 따른다(`preview.PROTECTED_TIME_SOURCES`, `xtweet.merge_video_confirmed` 출처별 규칙).
  영상 없는 예고는 수정 때 `expires_at` 재계산. ② 예고마다 자동 수정 권한 `auto_edit`(기본 X&YT) — 관리 페이지 예고 편집 팝업 맨 아래 구역(캔버스 D안), 바꿔 저장하면 1회 동작(X&YT = 연결된 트윗 Groq 1회 판정).
  YT · 수동 예고는 트윗 변경 판정 후보에서 빠진다. ③ 변경 판정 게이트 = `配信` · 변경어(`_CHANGE_WORD_RE`) · 인용문의 후보 영상 URL, 인용문을 LLM 에 참고로 넘김.
  상세 `docs/SPEC.md` 「예고 자동 수정 권한 · 운영자 지정 시각」, 용어 `docs/TERMINOLOGY.md`. 구현 = 명세를 써서 Haiku 5.5 가 코딩 → 검증 중 `merge_video_confirmed` 의 personal 덮어쓰기 구멍을 고침.
  검증: self-test 10개 모듈(preview · preview_build · xtweet · xrelay · llm · telegram_app · admin_api · admin_web · handlers · writers) · 10-23 운영 스냅샷 재현(main = 23:30 → 21:00 되돌아감, 새 코드 = 유지) ·
  실제 Groq 1회(리츠 원문 + 인용 → `edit 10/24 23:30`, 출처 personal) · 관리 페이지 팝업 브라우저 렌더링(PC · 390px).
  미확인: 저장 시 1회 동작의 실제 Groq · YouTube 호출(mock 만) · 변경어로 늘어나는 Groq 호출량(X&YT 예고가 있는 멤버의 트윗만).
  운영 첫 동작(10-24 KST): 배포 뒤 리츠 「予定変更」 트윗(`2113562943396966404`)을 `/ingest` 로 다시 넣음 → 12:44 변경 판정 `edit`(대상 1건) → 예고 10/23 21:00 → **10/24 23:30**(출처 personal),
  12:50 수집(00180) 뒤에도 유지(YouTube 예약은 아직 10/23 21:00). 이미 받은 트윗(`mode: dup`)이어도 변경 판정은 돈다.
- **v4.7.1** (핫픽스, 2026-10-23 — 브랜치 `hotfix/live-group-keep`, 백엔드 + 프론트, 병합 `2b70451`(PR #84), **배포 완료** `mewtype-backend` 00178 · `mewtype-telegram` 00122, 롤백 = 00176 · 00121, 프론트 Vercel main): **라이브공연 공연별 묶음 = 공연일 + 7일 24:00(KST)까지 유지 + 지난 하위 소식은 어둡게.**
  배포판엔 「공연일 + 7일」이 없었다(그 규칙은 보류된 `test/notice-r5` 에만 있었다) — 하위 소식이 각자 기간에 내려가 묶음이 마지막 소식과 함께 사라졌다(실측: RESONEXT 12-24 공연 → 12-24 24:00 에 사라질 예정).
  백엔드 `notices.live_holds` + `sweep_expired`: 묶음(라이브공연 + 공연 이름)마다 유지 끝 = max(공연일 + 7일 24:00, 하위 소식 기간 중 가장 늦은 것), 그 전엔 하위 소식을 옮기지 않고 끝나면 묶음째 보관함으로(`expires_at` 은 그대로).
  프론트 `notices.js` `_liveHolds` · `_visible`(→ `{list, held}`): 기간 지난 묶음 하위 소식(held)은 공연별 묶음에서만 어둡게(`.ntc__lrow.is-past`) · 팝업 「지난 소식」, 다른 탭 · 날짜순 · 티커 · 숫자에는 안 넣음.
  검증: `python -m src.backend.notices`(묶음 유지 시나리오 추가) · 운영 notices.json 으로 RESONEXT 12-31 15:00Z 까지 유지 확인 · 로컬 fixture 브라우저(PC · 모바일 폭 · 밝게/어둡게 · 지난 소식만 남은 경우 · 콘솔 오류 없음).
  미확인: 운영 화면의 실제 지난 소식(첫 사례 = RESONEXT 의 12-24 이전 소식). 공연일이 비어 들어오는 버그(PR #83 `hotfix/live-info-raw`)가 남아 있어, 그 전까지 새 공연 소식은 「공연일 미정」 묶음(+7일 규칙 안 걸림)이 될 수 있다.
- **v4.7.0** (기능, 2026-10-23 — 브랜치 `feat/notice-categories`, 백엔드 + 프론트 + 관리 페이지, 병합 `1ed68a8`(PR #82), **배포 완료** `mewtype-backend` 00176 · `mewtype-telegram` 00121, 롤백 = 00174 · 00120, 프론트 Vercel main): **소식 분류 6종(LLM 판정) + 라이브공연 탭 공연별 묶음.**
  - **분류** = 라이브공연(`live`) · 오프라인행사(`event`) · 음원·굿즈(`goods`) · 방송(`broadcast`)은 한 소식에 여럿, Our Notes(`game`) · 기타(`etc`)는 단독(10-22 ~ 23 운영자 확정).
    소식마다 `categories`(목록)를 저장하고, 한 소식은 자기 분류 탭 모두에 나온다. 옛 `category`(정규식 4종)는 그대로 남긴다(옛 호환).
  - **판정** = `llm.notice_categories` — 분류 시험 4차 A 안 프롬프트(`NOTICE_CAT_PROMPT = "r4"`, 시험은 9건 묶음 · 구현은 글 하나씩)를 그대로 옮김. 근거 구절 필수(원문에 없으면 다시 묻기 3회).
    코드 규칙(운영자 결정): 게임 계정 글 = Our Notes · 리포스트(본문이 「RT @…:」 / 「@…:」) = 기타 · LLM 이 아무것도 안 고름 = 기타 · 판정 실패 = `categories` 없음(화면은 옛 분류를 바꿔 읽음). 이미 본 트윗은 부르지 않는다. 개량은 핫픽스로 프롬프트 문자열만 바꾼다(운영자 결정 — 4차로 먼저 배포).
  - **공연 이름** = 라이브공연으로 판정된 글만 `llm.live_info` 를 한 번 더 불러 `live_name`(원문 표기) · `live_date`(공연 당일)를 뽑는다. 이름 · 근거 줄이 원문에 있어야 하고, 공연일의 월 · 일이 근거 줄에 적혀 있어야 한다(아니면 날짜만 비움).
  - **프론트**(`js/notices.js` · `css/notices.css` · `css/theme.css`): 분류 탭 이름 변경 · 복수 분류(건수 · 거르기 · 분류 이름 「라이브공연 · 음원·굿즈」) · 라이브공연 탭 [공연별 | 날짜순](`localStorage` `mew.notice.liveview`).
    공연별 = 공연 이름으로 묶고 머리에 공연일 타일 · 공연일 기준 D-day(지난 공연 「종료 · D+n」, 날짜 없으면 「공연일 미정」), 하위 소식은 들여 쓴 어두운 칸. 다가오는 공연 → 공연일 미정 → 지난 공연(접힘) → 「그 밖의 공연 소식」. 시안 = claude.ai 아티팩트 「라이브공연 탭 공연별 묶음」(10-23 운영자 확인).
  - **관리 페이지**: 소식 목록 분류 칩 · 표시 6분류, 수동 입력 · 수정 창에서 분류(여럿) · 공연 이름 · 공연일 지정(`edit_notice` · `ingest_notice_manual` 의 `categories` · `live_name` · `live_date`). 원문 투입은 미리보기의 판정을 확정 때 그대로 올린다(LLM 다시 안 부름).
  - **기존 소식은 다시 판정하지 않는다**(운영자 결정 — 새 글부터, 옛 줄은 바꿔 읽기). 출처가 틀린 옛 줄(게임 계정 글 38건이 `@BDP_yumemita` 로 적힘)은 그대로라 옛 줄의 Our Notes 는 출처가 맞는 줄만 잡힌다.
  - Groq 사용: 새 소식 1건마다 분류 1회(+ 라이브공연이면 공연 이름 1회). 확인: 각 모듈 self-test · 가짜 LLM 으로 준비 → 저장 경로 · 시험 데이터로 PC · 모바일 · 밝게 화면(10-23). 실제 호출은 운영 예비 모델 `gpt-oss-20b` 로 한 번(10-23, 운영자 지시 — 120b 일일 토큰을 아끼려고): 분류 `['live']`(근거 포함) · 공연 이름 `RESONEXT · 2026-12-24`, 분류 1,379 · 공연 이름 781 토큰. **미확인**: 주 모델 120b 의 실제 응답(배포 뒤 첫 소식) · 관리 페이지 화면(로그인 필요, 스크립트 문법 · API 시험만).
  - **늘어나는 Groq 토큰**(어림): 분류 판정 대상 소식 글 = 10-01 ~ 10-22 에 48건(하루 평균 약 2.2건, 최다 10-11 16건) · 그중 라이브공연 약 42% → 하루 평균 약 **3.8천 토큰**(분류 약 1.4천 × 2.2 + 공연 이름 약 0.8천 × 0.9) — 10월 하루 평균 약 9.0만 대비 **약 4%**, 몰리는 날(16건) 최대 약 3.5만.
  - **같이 한 데이터 수정**(10-23 운영자 지시): 출처(`src_handle`)가 실제 작성 계정과 다른 지난 소식 41줄을 바로잡음(게임 계정 38 · 멤버 2 · 리포스트 1, fxtwitter 확인) — data `b67b123`. (같이 나간 `a75a32e` 는 바뀐 줄 없는 빈 커밋.)

- **v4.6.4** (핫픽스, 2026-10-22 — 브랜치 `hotfix/notice-board`, 프론트 + 백엔드 버그 수정 2건, 병합 `334b239`(PR #81), **배포 완료** `mewtype-backend` 00174 · `mewtype-telegram` 00120, 롤백 = 00172 · 00119, 프론트 Vercel main): **소식판 개편(분류 탭 · 제목 한 줄 · 소식 팝업 카드) + 행사 배너 드래그.**
  - 소식판(`notices.js` · `notices.css` · `theme.css`): PC = 날짜별 묶음, 모바일 = 분류 칩 + 카드. [전체] + 6분류 탭(0건 숨김) · [한글 | 원문] 전환(`mew.notice.lang` 저장).
    제목은 15.5px 한 줄 + 말줄임(marquee · 링크 사이트 아이콘 제거). 소식을 가리키거나(PC 호버) 누르면(PC 클릭 고정 · 모바일 아래 시트) **소식 팝업 카드** — 전체 제목 · 번역 본문 · X 공식 카드 · 링크
    (트윗 말풍선과 같은 동작, 원문 본문은 우리가 그리지 않음). X 카드는 `tweets.js` 에 export 3개를 더해 재사용. 펼친 목록 z-index 30 → 42(PC 플레이어 도크 밑으로 들어가던 것).
    저장된 분류는 아직 옛 4종이라 화면에서 바꿔 읽는다(live → 방송출연 · release → 음원·굿즈·출판 · 그 밖 → 기타).
  - 행사 배너(`banners.js` · `banners.css`): 카드 영역 좌우 드래그로 옆 배너.
  - 백엔드(`telegram_app.py`): ① 소식이 기존 소식에 합쳐질 때 한글 제목이 옛 글 것으로 남던 버그(원문 · 본문은 새 글, 한글 제목만 옛 글 — 10-22 실측 약 15건) — 새 글의 제목 추출 결과로 덮고, 추출 실패면 비우고 `needs_tl`.
    ② 게임 계정 글이 소식이 될 때 출처가 `@BDP_yumemita` 로 적히던 것 → 그 계정. 이미 남아 있는 운영 행은 바뀌지 않는다.
  - `render.js` `initMobileCarousel`: PC → 모바일로 창 폭을 줄일 때 콘솔에 나던 `insertBefore` NotFoundError(`render.js:707`, 화면은 정상) — 레인이 모두 보드 직속일 때만 캐러셀을 만든다. 로컬에서 1100 ↔ 375px 전환 2회: 오류 0건, 모바일 캐러셀(레인 7 = 실제 5 + 복제 2 · 점 5) 그대로.
  - 운영 데이터 정리(10-22, 코드 아님): 병합 오판 소식 1줄 `nd9f0821858f4ac9`(RESONEXT 티켓 글 + 筋トレ部 티켓 글이 한 줄로 합쳐져 날짜 09-21 · 「TODAY」로 보이던 것)을 `notice_archive.json` 으로 옮김(`archived_reason: merge_error`, data 커밋 `93925b4` · `8cb6e66`). 두 행사는 각자의 소식 줄(`2110656938530717890` 筋トレ部 11-21 · `2105243763694244096` RESONEXT 12-24)이 그대로 있다. 오판 원인(`notices._same_group` 의 제목 일치 — 「チケット一般発売開始」 같은 흔한 제목)은 다음 패치.
  - 같은 날 시험했지만 **넣지 않은 것**: LLM 짧은 제목 · 6분류 판정(Groq gpt-oss-120b) — 128건 실측 분류는 허용 포함 87~94% 였지만 짧은 제목 번역 품질이 배포 수준에 못 미쳐(配信 → 「배송」 등) 다음 핫픽스로. 시험 중 Groq 일일 토큰 한도에 닿음(198,872/200,000, 운영은 20b 폴백).
  - 확인: 백엔드 self-test(telegram_app 병합 제목 시험 추가) · 로컬 Chrome 으로 PC · 모바일(375px iframe) · 밝게/어둡게 · 팝업/시트 · X 카드 · 폴링 재그리기 · 배너 드래그. 미확인: 실기기 터치(iOS Safari 포함) · 움직임 줄이기 화면 · 운영 화면.
- **v4.6.3** (핫픽스, 2026-10-22 — 브랜치 `hotfix/notice-next-lines`, 백엔드만, 병합 `1f1df50`(PR #80), **배포 완료** `mewtype-backend` 00172 · `mewtype-telegram` 00119, 롤백 = 00170 · 00118): **소감 글에 다음 일정이 있으면 그 일의 날짜와 상관없이 다음 일정만 올린다.**
  * 계기: v4.6.2 배포 뒤 실측(실제 글 6건 · 요청 6회 · 429 없음)에서 「5th 싱글 릴리즈 이벤트 감사 + 次回は10/4 ヨドバシ…」가 판정은 맞았는데(보고 · 다음 일정 줄 뽑음, 그 일의 날짜 모름)
    `timing_decision` 이 「오늘 일 → 오늘 자정까지」를 먼저 골라 글 전체가 그날 밤 내려가 다음 회차 안내까지 사라졌다. 운영자 결정: 다음 일정을 남긴다.
  * `notices.timing_decision`: report + `next_lines` → 날짜와 상관없이 `next`(다음 일정 줄만 소식으로). 그 줄이 소식 형식이 아니면 오늘 일은 전처럼 오늘 자정까지, 지난 일은 안 올림(`_apply_notice_timing`).
  * 같은 실측의 나머지 5건은 기대대로: FM802 출연 감사 · 13th 라이브 DAY2 감사 = 보고 → 그날 자정까지, 유노 생일 기념 방송 · 아카이브 티켓 「本日21時まで」 · 시리얼 코드 기한 = 알림 → 올림.
  * 확인: notices · telegram_app 셀프테스트(가짜 응답) 통과.
- **v4.6.2** (핫픽스, 2026-10-22 — 브랜치 `hotfix/notice-timing`, v4.6.1 위, 백엔드만, 병합 `2d8f735`(PR #79), **배포 완료** `mewtype-backend` 00170 · `mewtype-telegram` 00118, 롤백 = 00168 · 00117 — v4.6.1 과 한 번에 배포): **소식 시점 판정(지난 행사의 감사 · 소감 글은 소식으로 안 올림) · 상시 가챠는 배너로 안 올림.**
  * **소식 시점 판정**(운영자 결정 — 규칙이 아니라 LLM): `llm.notice_timing` 이 알림(announce) / 보고(report) · 그 일의 날짜 · 다음 일정 줄을 원문에서 옮겨 적고, `notices.timing_decision` 이 정한다 —
    지난 일의 보고 = 안 올림 · 오늘 일 = 오늘 자정(KST)까지 · 지난 일 + 다음 일정 = 다음 일정만 · 판정 실패 = 올림(관리 페이지 「LLM 판단」에 실패 기록, 반려하면 내림). 옛 정규식 후기 판정(`_RE_RECAP` · `_RE_RETRO`)은 없앰.
    계기: FM802 출연 감사(09-12) 글이 만료 2027-02-20 으로 계속 보였다(10-22 data 브랜치에서 보관함으로 옮김 — 소급 대상은 이 1건).
  * 미병합 `hotfix/notice-recap`(잠정 v4.5.12)의 판정 · 프롬프트를 가져와 고친 것: 이미 본 트윗이면 판정을 부르지 않음(같은 글이 다시 와도 Groq 를 안 씀) · 관리 페이지 원문 투입은 미리보기에서만 판정(확정 땐 안 부름) ·
    텔레그램 수동 소식은 판정 안 함 · 판정도 v4.6.1 처럼 429 · 호출 실패면 다시 묻지 않음 · 소급 기능(`notice_recap_archive` 등)은 넣지 않음.
  * **상시 가챠 제외**(운영자 결정 — 행사 배너는 한정 기간의 이벤트 + 가챠를 보여 주는 곳): 가챠 단독 배너는 시작 시각 + 종료가 둘 다 적힌 글에서만 새로 만든다(`banners.plan_post`). 이벤트 배너 · 딸린 가챠는 그대로(시작만으로).
  * 확인: 셀프테스트(가짜 응답) — notices · telegram_app(소감 안 올림 · 오늘 일 자정까지 · 다음 일정만 · 실패 올림 · 반려 · 이미 본 트윗 · 수동 확정은 LLM 0회) · banners(종료 없는 가챠 버림 · 있는 가챠 올림) ·
    llm · xnotice · writers · apply · admin_api · handlers · enrich 통과. 실제 Groq 호출은 하지 않음. 프롬프트는 `hotfix/notice-recap` 의 마지막 것(`a4a6ab4`) 그대로 — 정확도 근거는 10-21 실측뿐이고, 그 실측은 429 실패가 섞여 불완전하다(어느 회차가 어느 프롬프트였는지도 기록 없음, 경위 devpapers `ref/v4.5.12/progress_20261021.md`).
    남은 오판 1건(마치★아소비 「…スタッフトークショーがスタートしました … お届けします」, 게임 계정 10-17 11:30 KST — 현장 보고인데 알림으로 봄)은 영향 없음을 확인(10-22):
    이 글은 날짜 · 시각이 없어 `xnotice.parse` 가 None — 소식 후보가 되지 않아 시점 판정까지 가지 않는다(게임 밖 → 소식 경로 → 파싱 단계에서 끝). 원문 devpapers `ref/v4.5.9/bj_cases.json`.
- **v4.6.1** (핫픽스, 2026-10-22 — 브랜치 `hotfix/groq-429`, 백엔드만, 병합 `62c8527`(PR #78), **배포 완료** `mewtype-backend` 00170 · `mewtype-telegram` 00118, 롤백 = 00168 · 00117 — v4.6.2 와 한 번에 배포): **Groq 429 — 다시 보내지 않고 그 모델을 한동안 막는다.**
  * **계기**: 판정 함수가 429 에도 다시 묻기 5회 × (주 · 폴백 모델) × `_call_groq` 3번 = 판정 1건에 최대 30요청을 보냈다. 분당 · 일일 한도는 1 · 2 · 4초 뒤에 풀리지 않아
    한도에 걸린 동안 429 를 키웠다(10-21 실측 스크립트와 겹쳐 운영 번역이 429 로 실패 — 경위 devpapers `ref/v4.5.12/progress_20261021.md`).
  * `_call_groq`: 429 = 재시도 없이 None + 그 모델을 막음 — 일일 한도(`per day` · TPD · RPD)면 1시간, 분당이면 `retry-after` · 「try again in …」(없으면 60초, 1~600초).
    막힌 모델은 요청을 보내지 않고 바로 None. 5xx · 타임아웃 재시도(3번)는 그대로. 모델별로 막아 주 모델이 막혀도 폴백은 한 번 불러 본다(한도가 모델별인지 미확인).
  * 판정 7개(participation · announces_own_broadcast · collab_partners · broadcast_change_targets · duplicate_notice · banner_scope · banner_extract): 호출 실패면 다시 묻지 않고 바로 None
    (다시 묻기는 답이 틀렸을 때만). 실패 뒤 처리는 그대로(번역 = 다음 수집 때 다시, 판정 = 호출부의 실패 처리).
  * 확인: `python -m src.backend.llm` 셀프테스트(가짜 응답 — 분당 429 1회 · sleep 없음 · 차단 중 요청 0회 · 일일 1시간 · 판정 요청 2회로 끝 · 차단 해제 · 대기 시간 읽기 · 5xx 3회),
    handlers · telegram_app · enrich · banners · notices · xnotice · vision · songs · writers · admin_api 셀프테스트 통과. **실제 Groq 호출로는 확인하지 않음**(한도를 쓰지 않기 위해).
  * 번호: 핫픽스 번호를 main 의 최근 기능 번호에 잇는 새 규칙(2026-10-22, 위 머리말)의 첫 적용. 미병합 `hotfix/notice-recap`(소식 시점 판정)이 잠정으로 쓰던 v4.5.12 는 쓰지 않는다 — 다시 만들 때 그때의 다음 번호.
- **v4.6.0** (기능, 2026-10-19, 프론트만 — 브랜치 `feat/v4.6.0-theme`, 머지 `477e35e`, **배포 = Vercel main 자동 배포(10-19, 운영 사이트에서 `js/theme.js` · 전환 버튼 · `?va=claude` 제외 확인)**, 롤백 = main 을 `dcb205e` 로 되돌리는 커밋) — **밝게 / 어둡게 전환 + 행사 배너 진행 막대 개선 + Claude 접속 통계 제외**. 디자인 = 목업 아티팩트 「v4.6.0 테마 목업」.
  * **밝게 / 어둡게 테마**: 그동안 어둡게 전용이던 사이트에 밝게 테마(BPM 톤 — 배경 #f5f4fb · 카드 #fff · 글자 #232436)를 더했다. 전환 버튼은 **소식 막대의 마지막 칸**(▾ 오른쪽) —
    소식 막대 · 펼친 목록 폭은 그대로. 처음 테마 = 저장된 선택 → 없으면 기기 설정(밝게 설정이면 밝게, 그 밖은 어둡게). 누르면 그 선택을 저장해 다음 방문에도 유지,
    직접 고른 적 없으면 기기 설정이 바뀔 때 따라간다. BPM(`bandori-playlist-maker`)의 head 인라인 스크립트 · 해/달 겹쳐 바꾸기 방식을 재활용했고, 기기 설정 따르기를 더했다.
    CSS 의 직접 적힌 색을 공통 토큰(`layout.css` 등 `:root`)으로 바꾸고 밝게 값은 새 `css/theme.css` 에 모았다. X 공식 카드도 같은 테마로 불러온다. `docs/SPEC.md` §9.
  * **행사 배너 — 점선 뒤 문구**: 먼저 끝나는 쪽(점선)을 넘은 빨강 구간의 남은 시간이 항상 「n시간」이라, 가챠가 먼저 끝나는 영화 「prima aurora」 공개 기념(가챠 10/25 · 행사 11/19)은
    10/26 부터 「이벤트 종료까지 588시간」이 될 참이었다 → 보통 카드처럼 「행사 종료까지 D-24」(당일만 시간 · 분). 빨강(점선 뒤) · 노랑(점선 3일 전)은 그대로. 「이벤트」 표기는 「행사」로 통일.
    배너 데이터 자체는 공식 이미지(10/16 15:00~11/19 23:59 미션 · 로그인 보너스, 가챠 10/16 15:00~10/25 23:59)와 같아 소급할 것 없음(10-19 확인).
  * **행사 배너 — 진행 막대 모양**: 막대 위 동그란 손잡이(스크롤 버튼처럼 보였다)를 없애고 둥근 막대(12px) 하나로 — 채움 끝이 현재 위치. `///` 무늬는 대비를 올리고 지난 구간 위에도 보이게,
    점선은 막대 위아래로 삐져나오지 않으면서 밝은 칸 / 어두운 칸이 번갈아 어느 바탕(채움 · 빈칸 · 무늬)에서도 보이게(모바일 어둡게에서 안 보이던 것).
  * **Claude 접속 통계 제외**: 주소에 `?va=claude` 가 붙은 탭은 Vercel Web Analytics 로 보내지 않는다(공식 `beforeSend` · 탭 단위 `sessionStorage`). Claude 가 운영 사이트를 열 때 붙인다(CLAUDE.md).
  * 확인: 로컬(현재 데이터)에서 PC · 모바일 폭 × 밝게 · 어둡게 화면, 시계를 10/26 로 옮긴 빨강 배너, 전환 저장 · 다시 불러오기, `?va=claude` 탭만 제외(새 탭은 집계)를 Chrome 으로 직접 확인. 프론트 selfcheck 5종 통과.
  * 보류: 「오래 켜둔 뒤 다시 보면 옛 화면이 남는」 현상은 발동 조건을 재현하지 못해 이번에 넣지 않았다(10-06 화면이 남은 사례 — 옛 코드가 새 데이터를 그리다 멈추는 경로는 실험으로 배제, 페이지 JS 가 복귀 뒤 돌지 않는 경로가 남음).
- **v4.5.11** (핫픽스, 2026-10-21 — 브랜치 `hotfix/gacha-banner`, 백엔드 + 프론트, 병합 `5cd1440`(PR #77), **배포 완료** `mewtype-backend` 00168 · `mewtype-telegram` 00117, 롤백 = 00166 · 00116): **가챠 단독 배너 = 「가챠」 표시 · 종류 배지 · 가챠 이미지 사용.**
  * **프론트(운영자 요청)**: 가챠 단독 배너(`gacha_only`)는 「행사」가 아니라 「가챠」 — 카드 머리 · 종료 박스(「가챠 종료」) · 말풍선 · 탭(「가챠 D-n 종료」). 카드 · 탭 이름 앞 · 딸린 가챠 블록에 **종류 배지**(행사 = 하늘색 · 가챠 = 분홍, 상태 색과 안 겹침),
    카드 왼쪽 4px 띠도 종류 색, 가챠 단독 카드 머리에 「이벤트 없이 열린 한정 가챠」. 밝게 테마 값은 `theme.css`. `banners.js` · `banners.css`.
  * **종류 색(A안, 운영자 선택 — 시안 아티팩트 「행사 배너 이벤트·가챠 구분 시안」)**: 카드 테두리 · 진행 막대 채움 · 종료 박스 윗선 · 딸린 가챠 패널 · 고른 탭을 종류 색으로
    (행사 = 하늘, 가챠 = 분홍). 점선 뒤 /// 무늬는 늦게 끝나는 쪽 색. 진행 상태 색(청록 · 노랑 · 빨강)은 이미지 위 상태 표시 · 말풍선 · 탭 머리 글자에 그대로, 보류 · 종료 카드는 상태 색 유지.
  * **이미지(운영자 결정)**: 가챠 단독 배너도 이미지를 쓴다 — `plan_post` 가 이벤트 단계가 없으면 이미지 용도를 가챠 단독 단계에 넘기고, `apply_judgement` 는 가챠 단독 배너에 이미지가 아직 없을 때만
    용도 none(소개 카드 · 캡처)을 뺀 이미지를 붙인다(용도 판정이 없으면 걸린 이미지 그대로). 이벤트 배너는 그대로 키비주얼(event)만.
  * **데이터**: 운영 `bn_5d03e77a`(Ave Mujica 픽업 가챠)에 가챠 개최 글의 이미지(`HUrGkyYbUAAUne0.jpg`)를 관리 페이지 행사 수정과 같은 경로로 붙임 — 옛 영화 배너 이미지(`HUrGsTlbAAAzR-v.jpg`)는 한정 미션(ステッカー交換所) 그림이라 쓰지 않음.
  * **수동 행사 등록(운영자 결정)**: 관리 페이지 「LLM 판단 반려 → 사용자 판단 → 행사로 올림(직접 입력)」도 자동 판정처럼 **시작만으로** 올린다(시작 · 종료 중 하나는 필요). 종료는 뒤이은 글이
    같은 배너(이름 또는 같은 시작 시각)를 찾아 채운다 — 셀프테스트로 확인. 화면 규칙은 그대로: 시작이 지났는데 종료가 없는 배너는 종료가 채워질 때까지 안 보인다(개최 전이면 「종료일 미정」으로 보임).
  * 확인: 셀프테스트(banners · telegram_app · 프론트 selfcheck 5종) 통과, 로컬(운영 데이터)에서 PC 어둡게 · 밝게를 Chrome 으로. 미확인: 모바일 폭.
- **v4.5.10** (핫픽스, 2026-10-21 — 브랜치 `hotfix/game-collab-notice`, 백엔드만, 병합 `96a1e94`(PR #76), **배포 완료** `mewtype-backend` 00166 · `mewtype-telegram` 00116, 롤백 = 00164 · 00115): **행사 판정을 기준부터 다시 — LLM 은 「게임 안/밖」 · 「이벤트 · 가챠 옮겨 적기」만, 배너 처리는 코드.**
  * **계기**: 10-20 JR 도카이 × Our Notes 「推し旅」(게임 밖 콜라보)가 행사 배너로 올라감. 판정 프롬프트에 「행사 = 게임 안 이벤트 스토리 · 가챠」를 넣는 1차 패치는 실제 배너 5건 재현에서
    영화 기념 Ave Mujica 가챠를 기간이 겹치는 サイドスロー 에 붙여 배너가 하나 모자랐다(경위 · 측정 = devpapers `ref/v4.5.9/`). 판정 1회에 여러 결정을 몰아 묻는 구조가 문제라 기준부터 다시 정함.
  * **기준(2026-10-21 운영자 확정)**: ① **인게임 이벤트**(게임 속 인물들의 스토리가 있는 이벤트) + 가챠 = 행사 배너 1순위 — 시작 일자만 확정되면 올림(종료는 나중 글 · 이미지로) ·
    ② **가챠** = 2순위 — 인게임 이벤트 없이 다른 행사로 열린 한시 가챠(가챠 단독 배너) · ③ **게임 밖 행사** = 일반 소식 · 미션 · 로그인 보너스 · 캠페인 = 버림(앱 목적이 유메미타 활동 소식).
    같은 이벤트를 오해해 별도 배너로 올리지 않을 것.
  * **구조**: `llm.banner_judge` 삭제 → `llm.banner_scope`(게임 안/밖, 근거 구절 목록 필수) + `llm.banner_extract`(이벤트 · 가챠 · 상태 · 날짜를 적힌 그대로, 날짜마다 자기 근거 구절) →
    `banners.plan_post`(이름 · 같은 시작 시각으로 기존 배너 찾기 → 갱신 / 새 배너 / 시작이 같은 이벤트에 가챠 붙이기 / 가챠 단독 / 버림) → `banners.apply_post`(여러 단계 반영 · 묶음 되돌리기).
    반영 계획은 커밋 때 그 순간의 배너로 세운다. 이미지 글자는 본문이 정본 · 보조(운영자 지시), 제목은 「…」 안쪽 · 본문 표기.
  * **비전**: 요청당 이미지 3장으로 묶어 읽기(`vision.read_cards` — qwen3.8-27b 한도), 예비 모델 `qwen/qwen3.6-27b` 제거(Groq 문서상 비전 모델은 qwen3.8-27b 와 제한 프리뷰뿐 · 3.6 은 404 —
    10-02 부터 예비가 사실상 없었다). 게임 안 글에 이미지가 있으면 항상 읽는다(전엔 1차 판정이 행사 정보를 줬을 때만).
  * 게임 밖 글 → 소식(1차 패치의 `_banner_ingest_core` notice 분기 · 관리 페이지 사용자 판단 「소식으로 올림」은 그대로 유지).
  * **소급(2026-10-21 운영자 결정)**: 옛 판정으로 올라가 있던 배너 2개를 LLM 판단 반려 → 새 판정 재판단으로 다시 — JR 「推し旅」(`bn_b1f2b1e8`) = 게임 밖 → 배너에서 내리고 소식 「JR東海×『BanG Dream! Our Notes』 コラボ開催決定！」(11-30) · 영화 Ave Mujica 公開記念(`bn_935879aa`) = 인게임 이벤트 아님 → 가챠 단독 배너 「Ave Mujicaピックアップガチャ」(`bn_5d03e77a`, 10/16 15:00 ~ 10/25 23:59 KST), 같은 영화 기념 한정 미션 글은 버림. Shake Your 魂, Baby!! 는 그대로. 반려 기록 `llm_129da55056` · `llm_e3b96157f3` · `llm_1cef1cba59` → 새 기록 `llm_95b43ff0d1` · `llm_3ef500ee00` · `llm_bcf415131f`. 로컬 사본 드라이런(실제 Groq)으로 같은 결과를 먼저 확인.
  * **v4.5.9(이미지 판독 예비)와 합침**: v4.5.9 가 먼저 배포돼 이 브랜치에 병합하면서, 지운 옛 흐름(`banner_judge` → OCR → 재판정)에 붙어 있던 v4.5.9 연결을 새 흐름으로 옮겼다 —
    `_prepare_banner` 의 이미지 읽기를 `_ocr_banner_images_ex`(→ `vision.read_cards`)로(호출 실패면 `ocr_failed` → 커밋 뒤 「이미지 판독 대기」 · 허가된 판독 글자 `_OCR_OVERRIDE` 면 비전 대신 그 글자 ·
    판정 근거 앞에 「[이미지 판독 엔진]」) · 다시 반영(`_OCR_RECHECK`)은 `banners.apply_post(check_dup=False)`(새 인자) · `read_cards` 도 일일 한도 429 는 기다리지 않고 실패 + `last_failed`.
    차이: 이제 게임 안 글은 이미지가 있으면 항상 읽으므로(전엔 1차 판정이 행사 정보를 줬을 때만) Groq 비전 실패 → 「이미지 판독 대기」도 그만큼 자주 생길 수 있다.
  * 데이터: `banners.json` 항목에 `gacha_only?` 추가(프론트 변경 없음). 상세 `docs/SPEC.md` 계약 J 「행사 판정」, 용어 `docs/TERMINOLOGY.md` 인게임 이벤트 · 가챠 단독 배너 · 게임 밖 행사.
- **v4.5.9** (핫픽스, 2026-10-21 — 브랜치 `hotfix/ocr-fallback`, 백엔드 + 관리 페이지, 병합 `685168f`(PR #75), **배포 완료** `mewtype-backend` 00164 · `mewtype-telegram` 00115 — 롤백 = 00162 · 00114. 번호는 v4.5.10(잠정)에서 운영자 결정으로 당김): **이미지 판독 예비 — Groq 비전이 못 읽으면 운영자 허가로 Cloud Vision.**
  * **계기**: 10-21 행사 판정 실험(같은 Groq 키 · 조직 단위 한도)이 비전 일일 토큰 200,000 중 193,767 을 써 운영 OCR(행사 카드 · 그룹 영상 출연진)이 막힐 뻔했다. Groq 비전 모델은 qwen3.8-27b 하나뿐이라(제한 프리뷰 제외)
    같은 서비스 안의 예비가 없다 — 옛 폴백 qwen3.6-27b 는 10-02 부터 404 였다.
  * **흐름(운영자 결정)**: 비전이 실패하면 지금처럼 본문만으로 처리 → ops `ocr_pending.json` 「이미지 판독 대기」 + DM(1시간에 한 번) → 관리 페이지 작업 탭 「확인 필요」에서 허가(이번에 쓰는 건수 · 이번 달 누계 확인 팝업)
    → Google Cloud Vision 텍스트 감지로 읽어 다시 처리(행사 배너 = 재판정 · 반려 가능 / 그룹 영상 = 확인 대기의 제안 멤버). 「Groq 로 다시」 · 「무시」, 48시간 뒤 정리. **Cloud Vision 은 자동으로 부르지 않는다.**
  * **비용 · 상한**: Cloud Vision 월 1,000건 무료(넘으면 1,000건당 $1.50), 월 할당량 기능이 없어 앱이 세고 900건에서 막는다. 시험 9건(10-21) — 행사 키비주얼의 개최기간 9/9 정확, 꾸민 글씨 제목은 일부 누락(제목은 본문을 쓰므로 영향 작음).
  * **관리 페이지(운영자 요청)**: ① 첫 입장 팝업 — 허가가 필요한 작업이 있으면 알리고 「지금 확인하기」로 작업 탭 「확인 필요」를 연다. 「다시 보지 않기」는 다음 로그인 전까지(배지는 그대로).
    ② **작업 탭 재구성** — 시안 A(대시보드) · B(하위 탭) · C(타임라인)의 장점을 합친 D: 요약 카드 3장 · 하위 탭 4개 · 흐름 · 자동 처리 · 내 조작을 합친 시간순 타임라인(시간대 머리줄 · 실패만 칩) · PC 오른쪽 상세 / 모바일 줄 아래 펼침.
    시안 아티팩트 「작업 탭 재구성 시안」. 로컬 서버(예시 흐름 · 자동 처리 기록)로 PC · 모바일 폭을 Chrome 으로 확인.
  * **같이 고친 것**: 비전 일일 한도 429 는 재시도 · 대기 없이 실패하고 1시간 호출 중단(`vision.groq_vision_state`), 「글자 없음」과 「호출 실패」 구분(`last_failed`), 기본 폴백 제거.
  * 코드: `cloudvision.py`(신규) · `vision.py` · `telegram_app.py`(`_ocr_pending_*` · `_ocr_fallback_apply` · `_ocr_banner_images_ex` · `_cast_keys_from_texts`) · `admin_api.py` · `admin_web.py` · `admin.html` · `banners.apply_judgement(check_dup)` ·
    `writers.py`(`ocr_pending`) · `storage.py`(ops 경로) · `deploy/setup.sh`. 상세 `docs/SPEC.md` §8.17.
  * 확인: 모듈 셀프테스트(vision · cloudvision · banners · writers · admin_api · apply · storage · telegram_app) 통과, 관리 페이지는 로컬 서버(예시 데이터)로 PC · 모바일 폭 · 허가 팝업을 Chrome 으로 확인.
    미확인: 운영 서비스 계정으로 Cloud Vision 실제 호출(배포 뒤) · 실제 비전 실패 때의 DM · 출연진 패널 이미지 판독.
- **v4.5.8** (핫픽스, 2026-10-20 — 브랜치 `hotfix/king-arrive`, 백엔드 + 프론트): **노노카 지각 이스터에그 — 라이브 입장 연출이 안 나오던 것 + PC 카드 보기에서 대신의 말이 안 보이던 것.**
  * **원인(10-20 실측)**: 17:29 KST 트윗 예고 20:00(영상 없는 자리표시 `pv_74b7a3c4`) → 지각 연출 → 20:26 에 바로 시작한 쇼츠 라이브(`dqMd3swZP-k`)가 **별개 항목**으로 들어와 자리표시를 흡수했고, 실물 `scheduled_start` 가 YouTube 값 20:26:26 이라
    지각이 17초(1분 미만)로 계산돼 입장 연출 대상에서 빠졌다. 또 입장 연출은 `actual_start + 1분` 안에서만 켜졌는데, 화면이 라이브를 아는 건 백엔드 감지(10-14~10-20 16건 0.3~6분) + raw CDN 캐시(최대 5분) + 폴링(75초) 뒤라 거의 늘 지나 있었다.
  * **백엔드**: 자리표시가 실물에 흡수될 때 예고 시각을 실물 `announced_start` 로 남긴다(`preview_build._carry_collab`, 합동이 아니어도 · 시각 미정 예고 제외 · 여럿이면 가장 이른 것). 셀프테스트 Test 6 · 6c.
  * **프론트(운영자 결정)**: 지각한 방송이 라이브인 동안은 **시각 제한 없이** 페이지가 그 방송을 라이브로 처음 그릴 때 입장 연출(3.8초)을 한 번 보이고 바로 1.2초에 걸쳐 평소 라이브 카드로. 「입장 후 1분 유지」와 그 말은 없앴다.
    지각 = `actual_start − 약속 시각`(`scheduled_start` 와 `announced_start` 중 이른 것). 탭이 숨겨져 있으면 기다렸다가 보일 때 재생. `king.js` · `king.selfcheck.mjs`(48개).
  * **PC 카드 보기**: 카드 본문 고정 높이(78px)에 대신의 말이 잘려 날짜 · 제목까지 밀려 안 보였다 → 노노카 카드만 본문이 늘어나고 글자를 줄임(`king.css`).
  * **(추가, 브랜치 `hotfix/ring-minutes`) 오늘 카드 도넛 타이머 1시간 이내 = 분 단위** — 가득 찬 노랑 링이 남은 분에 맞춰 12시부터 시계방향으로 비워져 0분에 빈 링, 시작 시각이 지나면 빈 링 + 노랑 「지각」
    (전엔 24시간 기준이라 1시간 남았을 때 이미 약 96% 차 있었다). 노노카 지각 이스터에그 카드는 「지각」 대신 「행차 / 준비 중」. 디자인 = 아티팩트 「카드 도넛 타이머 — 1시간 이내 분 단위」(시계방향안). `timetable.js updateRing` · `timetable.css .is-min/.is-late`.
  * **(추가) 밝게 테마에서 대신의 말이 안 보이던 것** — 은빛 · 연금색 글자가 밝은 바탕에 묻혔다 → 본문 글자 · 단계 테두리를 테마 토큰으로(`king.css` `--k-ink*` · `--k-edge*`, 밝게 값 `theme.css`). 무대 그림은 그대로.
    확인(로컬 Chrome, 카드 보기): 밝게 5단계 문구 · 입장 연출 금색 글자, 어둡게 40분(노랑 3분의 2) · 70분(24시간 기준) 링, 노노카 지각 링 「행차 / 준비 중」.
  * 확인(로컬 Chrome, 지각 25분 · 20:00 예고 → 26분 뒤 라이브를 흉내 낸 데이터): 카드 보기 5단계 문구 전부 보임 · 열어 둔 화면이 라이브를 받으면 「+26:00 기다린 끝에」 입장 연출 → 약 5초 뒤 평소 라이브 카드 · 다시 그려져도 재생 안 함 · 새로고침하면 다시 재생 · 테이블 보기 블록 동일 · 숨긴 탭은 보일 때 재생.
    미확인: 모바일 실기기 · 밝게 테마 · 모션 줄이기 화면 · 실서비스 첫 동작(다음 노노카 지각 방송).
  **배포 2026-10-20**: 추가분(도넛 타이머 · 밝게 글자색, 프론트만) = 머지 `bc05ec3`(PR #74, Vercel 자동). 첫 부분 = 머지 `a5fca00`(PR #73) · `mewtype-backend-00162-gjs` · `mewtype-telegram-00114-2g5`(롤백 = `00160-7pj` · `00113-zfj`), 프론트 = main 푸시(Vercel 자동 — 운영 `king.js` · `king.css` 반영 확인).
  **소급(운영자 승인)**: 10-20 노노카 라이브 `pv_0f86fc35` 는 흡수(20:27)가 배포(21:15)보다 먼저라 `announced_start` 가 없었다 → 데이터 저장소 data 커밋 `56f813c` 로 `2026-10-20T11:00:00Z`(20:00 예고) 추가. 12:20Z 정기 수집(새 리비전) 뒤에도 유지 · raw CDN 반영 확인, 운영 사이트(`?va=claude`)를 새로 열어 카드 보기에서 「+26:43 기다린 끝에 납시었소!」 입장 연출 → 몇 초 뒤 평소 라이브 카드를 직접 확인.
- **v4.5.7** (핫픽스, 2026-10-19 — 브랜치 `hotfix/halfwidth-kana-disclaimer-hover`, 백엔드 + 프론트): **① 반각 가타카나 번역** — 미야코 트윗 「🍭ﾍﾟﾛｷｬﾝ」 이 그대로 남던 문제. 번역 전 반각 가나 구간만 전각화(NFKC) + 프롬프트에 「이모지 옆 짧은 가타카나 · 말장난 · 줄임말도 뜻 또는 독음(ペロキャン→페로캔)」 + 잔존 검사 `_KANA_RE` 를 반각 가나까지 확대 + 가나가 남으면 1회 재요청(`llm.py`). 실측 수정 전 3/3 잔존 → 수정 후 4/4 「페로캔」. 셀프테스트 `python -m src.backend.llm` 에 반각 · 재요청 케이스 추가.
  **② 디스클레이머 팝업은 마우스 호버 2초 유지 시에만 열림**(`main.js` · `css/layout.css`) — 포커스(클릭 · 키보드 · 터치)는 바로. 벗어나면 0.3초 뒤 닫힘(링크로 이동 가능). 기존 저장 트윗은 소급하지 않되, 미야코 트윗 `2112122719752045022` 한 건만 운영자 승인 아래 재번역(「…🍭페로캔」, 원문은 그대로 · undo 스냅샷 있음).
  **배포 2026-10-19**: `mewtype-backend-00160-7pj` · `mewtype-telegram-00113-zfj`(롤백 = `00158-5zz` · `00112-8sz`), 프론트 = main 푸시(`8d0b525`, Vercel 자동 — 운영 `main.js` 에 반영 확인). 동봉: `README.md` 를 v4.6.0 + 핫픽스 v4.5.7 구조로 최신화.
  백엔드(`llm.py`)는 두 서비스 공통 코드라 `deploy.sh` + `deploy_telegram.sh` 둘 다 필요. 미확인: 실서비스 첫 동작 · 모바일 실기기.
- **v4.5.6** (핫픽스, 2026-10-19, 프론트만 — 브랜치 `hotfix/player-omakase-tt-countdown`): **① 플레이어 「🎁 랜덤플리 오마카세」** — 컨트롤(셔플 · 이전 · 재생 · 다음 · 반복) 오른쪽 버튼 → 말풍선 [전체 / 오리지널 / 커버] (칩에 곡 수) → 고른 종류의 **모든 곡을 무작위 순서로 재생목록에 넣어(기존 재생목록 덮어씀) 1번부터 재생**. 칩을 누르면 버튼이 0.62초 흔들리며 🎁 가 구르고 글자 순서가 섞인 뒤, 5초 쿨타임(반투명 막이 오른쪽 → 왼쪽으로 걷힘, 그동안 비활성).
  재생 시작은 클릭 직후(자동 재생 정책)이고 연출은 그와 동시에 진행. BPM 프로젝트 `omakase.js` 는 날씨 · 시간대 프롬프트 생성이라 **5초 쿨타임 방식만** 재활용(막이 걷히는 모양은 이 사이트용으로 오른쪽 → 왼쪽). 좁은 화면(≤480px)은 컨트롤 아래 줄 전체 폭.
  `player.js` · `css/playerpop.css`. **② 타임테이블 예고 블록 문구** — 「22:30 1.5h」 → 시각 줄 아래 2번째 줄 「방송시작까지 1.5시간」(60분 미만 「n분」 정수 · 정각 「2시간」 · 시각 지남 「지각」, 카드 도넛 타이머 규칙) + 블록 안 3줄(시각·태그 / 카운트다운 / 제목) 고정 높이로 줄 위치 정렬. 라이브 · 종료 블록은 빈 줄(`.tt-blk__sp`). 예정 블록 고정 폭 `W_FIXED` 210 → 250(글자가 들어가는 폭). `timetable.js` · `css/timetable.css`.
  검증: 실제 사이트(로컬)에서 클릭 → 재생목록 32곡(오리지널) · 쿨타임 후 재활성 확인, `king.selfcheck.mjs` 46/46 · `songs.selfcheck.mjs` 50개. 미확인: 모바일 실기기 · 밝게 테마 · 노노카 지각 중 블록. 목업 `ref/hotfix_mockup.html`.

- **v4.5.5** (핫픽스, 2026-10-19, 백엔드 — 브랜치 `hotfix/own-broadcast-reason`, 머지 `c275bbb`, **배포 `mewtype-backend-00158-5zz` · `mewtype-telegram-00112-8sz`**, 롤백 = `00156-vw2` · `00111-zd7`) — **URL 없는 본인 예고 판정: 근거 필수 + 프롬프트 재작성**.
  * **사고**: 10-19 KST 15:16 유노 「〈配信のおしらせ〉 10/19 22:30～ #おしらせ (うれしいやつ) … 30分くらいの予定です！」가 트윗으로는 들어왔지만 예고로 안 올라갔다 — 등록 직전 LLM 최종 확인(`announces_own_broadcast`)이 「본인 방송 예고 아님」, 근거는 빈칸.
    운영 판정 기록 10건(10-06~19)을 보니 **9건이 틀렸다**: 진짜 예고 8건(유노 「セルフネイル」 「#APEX」 「グッズ紹介」 「13thライブ振り返り」, 미야코 「雑談」, 노노카 「13thライブ振り返り」, 아라레 「朝活」, 오늘 유노)을 「아님」으로,
    아라레 「【配信延期します】 本日22:00~予定していた歌枠を延期 … 10/23㈮ 22:00~に変更予定です」(연기 공지)를 「등록」으로 — 날짜 추출이 연기된 本日22:00 을 잡아 잘못된 시각이 끼었다. 이 방송들이 사이트에 떴다면 YouTube 프레임 뒤 다른 경로(RSS · YouTube 알림)로 잡힌 것.
  * **원인**: 프롬프트의 「게임/애니 소식 · 굿즈 · 공연 날짜 · 타 플랫폼이면 false」 「애매하면 false」 규칙이 방송 **주제**(APEX · 굿즈 소개 · 13th 라이브 회고)와 플랫폼 미기재에 걸렸고, 판정 근거를 받지 않아 오판이 드러나지 않았다.
  * **수정**: ① 출력에 `evidence`(원문 그대로 복사한 구절) · `reason`(한 문장)을 필수로 받고, 근거가 비었거나 원문에 없는 구절이면 **그 판정을 받지 않고 다시 묻는다**(최대 5회, 기호 · 장식 문자는 비교에서 뺌 — `llm.evidence_in_text`).
    통과한 근거는 LLM 판단 기록(`own_broadcast`)의 reason 에 남는다. ② 프롬프트 재작성 — 주제는 따지지 않음 · 플랫폼 없으면 본인 유튜브 방송 · 「URLは直前」 「縦型配信」 「サムネなし」는 예고의 일부 · 연기 · 취소 · 휴방은 새 날짜가 있어도 false(일정 변경은 방송 변경 판정이 처리).
    ③ 재판단 힌트가 재시도마다 프롬프트 앞에 겹쳐 붙던 것(`prompt = _with_hint(prompt)` 를 반복문 안에서) — 이 판정은 한 번만 붙인다.
  * **실제 LLM 회귀(Groq, 같은 모델)**: 운영 판정 기록 10건 + 후기 실사례 1건 × 2회 = **22/22**(수정 전 프롬프트 기준 운영 실적 1/10). 처음 시도에서 장식 문자가 많은 아라레 글이 근거 대조에 5회 떨어져(None) 대조를 글자 · 숫자만으로 완화, 연기 글이 새 날짜 때문에 true 로 나와 프롬프트에 명시 — 그 뒤 22/22.
  * 이번 유노 15:16 예고는 운영자가 직접 올린다(데이터 미변경). 관리 페이지 원문 투입(자동 · 수동)은 「운영자 확정이라 LLM 최종 확인 생략」이라 이 판정을 거치지 않는다 — 수정된 판정을 실제로 확인하려면 작업 탭 「LLM 판단」에서 그 판단(`llm_514f49977c`)을 반려 → 「LLM 재판단」.
    지난 오판 9건은 소급하지 않는다(10-15 이전 방송은 이미 지났고, 아라레 연기 건의 10/23 방송은 YouTube 프레임으로 이미 예고에 있음 — 10-19 확인). 다른 LLM 판정(`participation` · `collab_partners` 등)은 아직 근거를 받지 않는다 — 필요하면 같은 방식으로 확장.
  * 코드: `llm.py`(`_ANNOUNCE_SCHEMA` · `evidence_in_text` · `announces_own_broadcast`) · `telegram_app._maybe_personal_schedule` 쪽 호출부(근거를 판단 기록에). 회귀: 모듈 self-test 43개 · 하네스 80/117/52 통과.
- **v4.5.4** (핫픽스, 2026-10-19, 프론트만 — Vercel `main` 자동 배포, 브랜치 `hotfix/web-analytics`) — **방문 통계: Vercel Web Analytics + 디스클레이머 고지**.
  * `index.html` `<head>` 에 정적 HTML 방식 스크립트 두 줄(`window.va` 큐 + `<script defer src="/_vercel/insights/script.js">`) — 패키지 설치 · 빌드 없음. 페이지를 열 때 1건(단일 페이지라 사실상 방문 수), 75초 데이터 폴링은 집계 안 됨.
  * Vercel 프로젝트(`mewtype-scheduler`)의 Web Analytics 는 **2026-09-07 15:48 KST 에 이미 켜져 있었고**(API `webAnalytics.enabledAt`), `/_vercel/insights/script.js` 도 200 이었지만 페이지에 스크립트가 없어 수집되지 않았다.
  * 수집(Vercel 문서 「Privacy and Compliance」): 쿠키 없음, 요청으로 만든 해시로 방문자 구분(24시간 뒤 폐기), 시각 · 페이지 · 유입 경로 · 국가/지역 · OS · 브라우저 · 기기 종류 — 항목은 Vercel 이 고정(사이트 쪽에서 줄일 수 없음).
    무료(Hobby) 플랜: 계정 전체 월 50,000건 포함 · 넘으면 과금 없이 3일 유예 뒤 수집 중지 · 보고 기간 1개월 · 사용자 지정 이벤트 없음.
  * 하단 디스클레이머에 한 줄 추가(운영자 선택 문구): 「서비스 개선을 위해 Vercel Web Analytics로 익명 방문 통계(방문 페이지·유입 경로·국가·기기 및 브라우저 종류)를 수집합니다. 쿠키를 사용하지 않으며 개인을 식별할 수 있는 정보는 저장하지 않습니다.」 — 쿠키 동의 배너는 두지 않는다(쿠키 · 개인 식별 없음).
  * 운영자 전용 `monitor.html`(이스터에그)은 넣지 않는다(방문 수 왜곡 방지). 광고 차단기 사용자는 집계에서 빠질 수 있다.
  * 버전: 새 요소라 처음엔 v4.6.0 으로 잡았으나 운영자 지시로 핫픽스(v4.5.4). 같이 고친 문서: `CLAUDE.md` 의 「Vercel 프로젝트 이름도 옛 오타」 서술 정정(프로젝트는 `mewtype-scheduler`, 도메인만 옛 오타).
- **v4.5.3** (핫픽스, 2026-10-19, 백엔드 — 브랜치 `hotfix/banner-date-evidence`, 머지 `c0dbe1b`, **배포 `mewtype-backend-00156-vw2` · `mewtype-telegram-00111-zd7`**) — **행사 배너: 근거 없는 날짜로 기존 일정을 덮지 않게**.
  * **사고**: 10-19 KST 12:05 · 12:33 게임 계정의 가챠 소개 글 3건(「10月18日より開催中🎉「はじめてを奏でる光彩讃歌ガチャ」 … SSR … 紹介」, 본문 · 이미지에 기간 없음)이
    「Shake Your 魂, Baby!!」 배너의 가챠 기간을 10/18 15:00 ~ **10/28** 14:59 → 10/18 **00:00** ~ **10/26** 14:59(JST)로 바꿨다. 정답은 공식 키비주얼 두 장의 「10月18日 15:00 ~ 10月28日 14:59」(행사는 10/18 15:00 ~ 10/26 14:59, 그대로였음).
  * **원인**: ① 판정 규칙 「가챠 글은 반드시 upsert」로 날짜 없는 소개 글도 갱신 판정 ② 판정 LLM 에게 보여 주는 현재 배너 목록(`banners.for_llm`)에 가챠는 제목만 있고 기간이 없어, LLM 이 행사 종료를 가챠 종료로 · 「10月18日」을 00:00 으로 채움
    ③ 반영 코드(`banners.apply_judgement`)가 LLM 이 준 가챠 날짜를 근거 확인 없이 덮어씀(시각까지 아는 값을 날짜만 아는 값으로도).
  * **수정**: ③ 이미 있는 날짜를 바꿀 때 새 날짜가 글 본문 · 이미지 OCR 글자에 적혀 있어야 반영(`banners.date_evidenced`), 날짜만 값은 같은 날의 시각 값을 덮지 않음 — 막힌 변경은 상세 「근거 없는 날짜 변경 무시: …」.
    ② 판정 목록에 가챠 기간 표시(`gacha_periods`). ① 프롬프트에 「날짜는 이 글(이미지 포함)에 적힌 것만 · 소개만 하는 글은 gacha 날짜 null」 추가(「반드시 upsert」는 새 가챠를 놓치지 않으려 유지).
    실제 LLM 재판정(같은 3건, 수정 프롬프트): 가챠 날짜를 비우거나 기존 값 그대로 — 행사 기간을 옮겨 적지 않음.
  * **운영자 규칙 확인**: 「가챠 종료 = 행사 종료 다음날」은 이번 행사에 맞지 않아(가챠가 이틀 늦게 끝남) 규칙으로 넣지 않고, 날짜는 공지 · 이미지에 적힌 것만 쓰게 했다(10-19 운영자 확인).
  * **데이터 복구(10-19 KST 14:4x, 운영자 요청)**: `data` 브랜치 `banners.json` 의 가챠 `gc_e33a9595` 기간을 `banners.edit_banner`(관리 페이지 수정과 같은 함수)로 10-18T06:00Z ~ 10-28T05:59Z 로 되돌림(커밋 `90c9f031`). 다른 배너 · 행사 기간은 그대로.
  * 코드: `banners.py`(`date_evidenced` · `apply_judgement` 의 `change_ok` · `_times` 의 `end_date_only` · `for_llm` 의 `gacha_periods`) · `llm.py`(판정 프롬프트 · 목록 표시) · `telegram_app._prepare_banner`(근거 글자 전달). 회귀: 모듈 self-test 43개 · 하네스 80/117/52 통과.
  * 배포(10-19 KST 14:5x): `deploy.sh` → `deploy_telegram.sh`. 롤백 = `mewtype-backend-00154-zrr` · `mewtype-telegram-00110-cxj`(v4.5.2 상태, 명령은 `deploy/README.md` 「롤백」). 배포 후 ERROR 없음 · 복구한 가챠 기간 유지 확인.
  * 같이 올라가는 문서: `deploy/README.md` 「롤백」 정정(리비전 이름으로 `update-traffic`, `59c8529` — v4.5.2 배포 직후 먼저 `main` 에 들어감).
- **v4.5.2** (핫픽스, 2026-10-19, 백엔드 — 브랜치 `hotfix/websub-burst`, 머지 `34da3f6`, **배포 `mewtype-backend` 00154 · `mewtype-telegram` 00110**) — **PubSub 알림 버스트 때의 경합 제거**. 운영자 질문 「같은 시간에 10개 이상 들어오면 버티나」에 대해 v4.5.0 구조를 스테이징에서 실측해 약한 곳 두 군데를 확인하고 고쳤다.
  * **문제(v4.5.0)**: ① 접수 서비스가 알림마다 `monitoring` 브랜치의 같은 이벤트 파일에 바로 커밋 → 동시 커밋이 충돌(409)하며 재시도(최대 5회)로 응답이 늦어지고, 다 실패하면 기록이 빠졌다. ② 알림마다 확인을 「즉시 + 2분 뒤」 두 번 무조건 걸어, 한 번에 하나만 처리하는 쓰기 서비스를 두 배로 붙잡았다 → 그 사이 접수 서비스의 동기 쓰기(트윗 저장)가 거절(429)됐다. 데이터 손상 · 중복 카드는 없었다(확인 예약 이름 = 영상 + 분 · 예고는 영상 ID 기준 갱신 · 변화 없으면 커밋 안 함).
  * **수정**: ① 접수 서비스는 알림을 받으면 **예약만 하고 커밋 없이 응답**한다. 수신 기록 `notify` 는 그 확인(또는 신곡 등록)을 처리하는 **쓰기 서비스**가 남긴다(한 줄로 처리 → 충돌 없음). 같은 영상이 10분 안에 또 오면 새 줄 대신 기존 줄의 `count` 를 올린다(`monitor_log` `merge_key` · `_apply_merges`). 삭제 알림은 서비스 로그로만.
    ② 예약은 **PubSub 전용 큐** `mewtype-websub`(env `WEBSUB_QUEUE` — 동시 1건 · 초당 0.2건 · 거절 시 5초부터 재시도)로. ③ 「2분 뒤 재확인」은 첫 확인에서 `videos.list` 가 그 영상을 아직 모를 때만 쓰기 서비스가 건다(`handlers._websub_followup`, 두 번째도 없으면 warn). 예고 삭제 시 예약 취소는 이 큐도 지운다.
  * **스테이징 실측(10-19, `mewtype-*-stage`, 실제 지난 방송 영상 12개로 서명한 알림 동시 발송 + 1 · 6 · 12초 뒤 멤버 트윗 3건 `/ingest`)**:

    | 항목 | v4.5.1(수정 전) | v4.5.2 |
    |---|---|---|
    | 알림 수신 기록 | 12건 중 10건(2건 유실, 5회 충돌 끝 ERROR) | 12건 전부 |
    | 접수 응답(서버 기준) | 최대 약 25초 | 1.4~2.0초 |
    | 쓰기 서비스 확인 | 24회 | 12회(모두 API 가 알던 영상이라 재확인 없음) |
    | 트윗 저장 거절(429) · 트윗 처리 | 1회 · 30~33초 | 0회 · 5~15초 |
    | 유실 큐 | 0 | 0 |

    중복 시험(리츠 실제 예정 방송: 같은 알림 동시 3회 + 트윗 URL 경로 + 65초 뒤 1회): 양쪽 모두 카드 1장 · 같은 분 알림은 확인 1회로 합쳐짐. v4.5.2 는 수신 기록이 1줄 `count: 2`(같은 분 3건 = 1 + 다음 분 1).
  * **한계 · 남은 경합**: Cloud Tasks 가 PubSub 큐의 순간 허용량(burst)을 10 으로 자동 설정해 처음 10건 정도는 「5초에 1건」 없이 연달아 나간다(실측 약 3.5초 간격) — 개선의 대부분은 큐 속도보다 ①·③에서 왔다. 쓰기 서비스는 설계상 한 번에 하나만 처리하므로 정기 틱 등과 동기 쓰기의 거절 · 재시도는 v4.4 와 같은 수준으로 남는다. 업스트림 알림 로그(`flow=upstream` · `tweet`)는 여전히 접수 서비스가 직접 커밋한다(위 시험의 남은 충돌 3건은 트윗 3건끼리).
  * 코드: `websub.py`(POST 커밋 제거 · `task_queue` · `notify_event`) · `handlers.py`(`_websub_followup` · `wake(websub=)` · 푸시 신곡의 수신 기록) · `monitor_log.py`(`merge_key`) · `tasks.py`(`from_env(queue)` · `enqueue_wake(extra)`) · `app.py` `/wake` 본문 · `telegram_app.py` 연결 · `apply.cancel_video_checks` · `deploy/*`(큐 · env). 회귀: 모듈 self-test 43개 · 프론트 selfcheck 5개 · 검증 하네스 80/80 · 117/117 · 52/52 통과.
  * 배포 순서: PubSub 전용 큐 생성 → `deploy.sh`(쓰기 서비스 먼저) → `deploy_telegram.sh`. 롤백 = 두 서비스 이전 리비전(`mewtype-backend-00152-x42` · `mewtype-telegram-00109-m2b`) — 명령은 `deploy/README.md` 「롤백」.
  * **배포 기록(10-19 KST 14:1x~14:21)**: 운영 큐 `mewtype-websub` 생성(동시 1 · 초당 0.2) → `deploy.sh`(00154, `WEBSUB_QUEUE=mewtype-websub`) → `deploy_telegram.sh`(00110). 확인: 운영 접수 서비스에 서명된 알림 1건(리츠 예정 방송 `JnJlOf2NEVs`, 이미 예고에 있는 영상) → 204 → PubSub 큐 → 쓰기 서비스 `/wake` 200 → 이벤트 `notify` `count 1` 「예고 upcoming」. **05:21:12Z 의 `reject`(서명 헤더 없음) 1건은 배포 확인용으로 서명 없이 보낸 시험 요청이다(허브 문제 아님).** 배포 후 ERROR 없음.
- **v4.5.1** (핫픽스, 2026-10-19, 프론트만 — Vercel `main` 자동 배포, 브랜치 `hotfix/king-leave-fade`) — **노노카 지각 이스터에그(v4.3.1) 입장 후 유지 3분 → 1분 + 서서히 복귀**.
  - 라이브 전환 후 `actual_start + 1분`(`HOLD_MS`, 전 3분)까지 입장 연출 장식을 유지하고, 그 뒤 1.2초(`LEAVE_MS` = `king.css` `--k-leave`)에 걸쳐 서서히 평소 라이브 모습으로 돌아간 다음 장식을 지운다(전엔 3분 뒤 즉시 제거). 복귀 연출 `.k-leave`: 무대(썸네일 위에 겹친 `.kg-scene`)가 투명해져 평소 썸네일이 드러나고, 대신의 말 칸(`.king-msg`)은 옅어진 뒤 접히며, 블록의 왕관 · 카펫 띠도 옅어진다. 모션 줄이기 설정이면 복귀 연출 없이 바로 제거. 1분 안에 접속한 사람은 접속 시점에 입장 연출을 처음부터 보고 남은 시간만큼 유지된다.
  - PC 블록 위쪽에 놓인 팝업은 말 칸이 접혀 줄어드는 동안 블록에 붙어 있도록 `timetable.js` 가 아래 가장자리(`data-anchor-bottom`)를 적고 `king.js repin()` 이 위치를 다시 맞춘다.
  - 경위: 2026-10-16 v4.3.1 배포 직후 운영자 요청으로 만든 조정(`b70adeb`, 「버전 번호 유지」)이 로컬 `main` 에만 병합(`f0f6e38`)되고 원격에 푸시되지 않아 배포되지 않았다(10-19 v4.5.0 병합 때 발견). 그 사이 v4.3.2~v4.5.0 이 쌓여 핫픽스 번호 규칙대로 **v4.5.1** 로 최신 `main` 위에 옮겼다(충돌 없음). 위 v4.3.1 항목은 배포됐던 당시(3분 · 즉시 제거) 그대로 둔다.
  - 코드: `king.js`(`HOLD_MS` · `LEAVE_MS` · `leave()` · `repin()`) · `css/king.css`(`.k-leave`) · `king.selfcheck.mjs`(44 → 46개) · `timetable.js`(1줄). 백엔드 · 데이터 변경 없음. 롤백 = 이 머지 커밋 revert. 확인한 것: 10-16 조정 당시 브라우저 실측(PC 블록 · 팝업 · 모바일 400px iframe — 클릭 · 도넛 위치 · 콘솔 오류 없음, 그때 세션 기록), 10-19 프론트 selfcheck 5개 전부 통과 · 배포 후 운영 사이트가 새 `king.js`(`HOLD_MS = MIN` · `LEAVE_MS`) · `king.css`(`.k-leave`)를 제공하는 것 확인. **미확인: 모션 줄이기 설정에서의 모습 · 실제 지각 방송에서의 복귀 연출.**
- **v4.5.0** (기능, 2026-10-19, 백엔드 — 브랜치 `feat/pubsub-websub`, 머지 `b1280ea`, **배포 `mewtype-backend` 00152 · `mewtype-telegram` 00109**) — **PubSub(WebSub*) 수신: 방송 발견 · 신곡 등록을 RSS 폴링에서 푸시로**.
  * PubSub(WebSub) = 허브가 채널 피드 변경을 우리 주소로 POST 해 주는 푸시 방식(웹소켓 아님, GCP Cloud Pub/Sub 과 다른 서비스). 2026-10-13~19 시험(`ref/pubsub_probe/`): 신규 영상 알림이 게시 후 약 64초(폴링 104초~15분), 누락 0건, 낮(KST 10시대) 수신 확인. 종료 신호는 안 와서 종료 감지는 wake(`videos.list`) 그대로.
  * **방송 발견**: 멤버 5채널 알림 → 영상 ID 만 뽑아 즉시 + 2분 뒤 wake 예약(판정은 `videos.list`). **신곡**: 뮤타입 음원 채널(YouTube 가 음원 배포로 자동 만든 「Mugendai MewType - Topic」 채널)의 알림 본문(영상 ID · 곡명 · 공개 시각)을 그대로 `find_new_songs` 에 넣어 등록(`song_push` 작업, 충돌 · 독음 실패는 재시도).
  * **인증**: 구독 때 `hub.secret`(Secret `WEBSUB_SECRET`)을 허브에 주고 알림의 `X-Hub-Signature` HMAC 을 검증한다. 틀리거나 없으면 2xx 로 받고 무시(WebSub 규약) + 이벤트 `reject`.
  * **구독 유지**: 쓰기 서비스 `POST /websub-renew`(Cloud Scheduler 매일 KST 06:20)가 6개 구독(멤버 5 + 뮤타입 음원 채널)을 임대 5일로 갱신. 허브 검증 GET 을 이벤트 `flow=websub action=verify` 로 남기고, 36시간 넘게 검증이 없거나 요청이 실패한 구독이 있으면 DM.
  * **RSS 대체 스위치 `WEBSUB_REPLACE_RSS`**(기본 0 = 알림 + 폴링 이중 운영): 1 이면 10분 light 틱이 RSS · 신곡 감지를 생략, **일일 baseline 만 안전망**. 켠 상태에서 baseline 이 곡을 새로 등록하면(`via=baseline`) 푸시가 못 잡은 것이라 warn 이벤트로 남는다.
  * 용어 정리: 「토픽 채널」 → **뮤타입 음원 채널**(운영자 확정, `docs/TERMINOLOGY.md`). 새 용어는 쓰되 그 자리에서 뜻을 적는 규칙을 TERMINOLOGY.md · CLAUDE.md 에 추가.
  * 코드: `websub.py`(파싱 · 서명 · 구독 · 갱신 · 콜백 라우트) · `handlers.py`(`_poll_plan` · `detect_songs_from_push` · `_detect_new_songs(via=)`) · `writers.py` `song_push` · `app.py` `/websub-renew` · `telegram_app.py` 콜백 등록 · `deploy/*`(Secret `WEBSUB_SECRET` · 콜백 주소 · 스케줄러 잡). 상세 `docs/SPEC.md` §8.16.
  * **배포 순서(운영자 결정)**: `setup.sh`(Secret) → `deploy_telegram.sh` → `deploy.sh`(콜백 주소 조회) → `scheduler.sh`(갱신 잡) → 갱신 잡 1회 실행해 `verify` 확인 → 알림 + 폴링 이중 운영 관찰 → `WEBSUB_REPLACE_RSS=1`. 롤백 = `WEBSUB_REPLACE_RSS=0` 재배포(폴링 복귀), 완전 철회 = 갱신 잡 삭제(5일 뒤 구독 자연 만료) + 콜백 무시.
  * **검증하지 못한 것**: ① 허브가 서명 헤더를 실제로 붙이는지(시험기는 서명 없이 구독) — 첫 실알림 때 `reject`(서명 헤더 없음)가 보이면 틀린 가정, ② 뮤타입 음원 채널이 푸시를 보내는지(시험 기간 신곡 없음 — baseline 안전망이 받아 주고 `via=baseline` warn 으로 드러남), ③ 허브 최대 임대 · 재시도 정책, ④ 실제 Cloud Run 콜드스타트에서 허브 검증 응답 시간. 자동 시험(`python -m src.backend.websub` · `handlers`)은 가짜 의존성으로 통과.
  * **같이 고친 것(핫픽스 — 신곡 감지 self-test)**: `python -m src.backend.songs` 가 v4.2.0 병합(10-08) 때부터 main 에서 실패하고 있었다. self-test 가 시드 `assets/songs.json` 을 「65곡」으로 고정해 확인하는데, 10-08 `7b48b49` 에서 두 번 들어 있던 「オリオンをなぞる」 1건(`ekZUC5KaJFw`)을 지워 64곡이 됐다(배포된 v4.2.0 도 64곡). 실제 기능(신곡 감지 · 등록 · 플레이어)은 문제없었지만, 이 단언에서 멈추느라 **뒤쪽 감지 규칙 검사(새 곡 감지 · 커버 구분 · 이미 있는 곡명 제외 · 병합 멱등 등)가 10-08 부터 한 번도 실행되지 않았다**. 기댓값을 64 로 고쳐 60개 전부 통과. 「65곡」 서술도 정정(`CLAUDE.md` · `docs/SPEC.md` · 이 문서 v4.2.0 항목 — 65곡은 조사 원본 `ref/player/songs_release.json` 의 수).
  * **배포 기록(10-19 KST 13:05~13:13)**: Secret `WEBSUB_SECRET` 생성(이 값만 — `setup.sh` 전체는 Cloud Tasks 큐 설정까지 다시 쓰므로 생략) → `deploy_telegram.sh`(00109) → `deploy.sh`(00152, `WEBSUB_REPLACE_RSS=0`) → `scheduler.sh`(기존 3잡 값 그대로 + `mewtype-websub-renew`) → 갱신 잡 수동 실행. 결과: `renew` 「구독 갱신 요청 6/6 수락」, 허브 검증 GET 6건 전부 200 · `verify` 이벤트 6건(멤버 5 + 뮤타입 음원 채널), 허브 진단 페이지(`subscription-details`)에서 `verified` · 만료 10-24 · 서명 키 등록 확인(키 없이 조회하면 「secret is incorrect」). 배포 중 13:10 light 틱 1건이 `deploy.sh` 의 1단계 리비전(00151, `SERVICE_URL` 임시값)에 걸려 403 → 30초 뒤 재시도가 00152 에서 200(두 단계 배포의 기존 동작). 그 뒤 정규 틱 · 실알림은 세션 종료로 확인하지 못했다. **롤백 리비전**: `mewtype-backend` 00150 · `mewtype-telegram` 00108.
  * **회귀 확인(10-19)**: main(`d75a1e9`)과 이 브랜치에 같은 검사를 돌려 비교 — 모듈 self-test 42개(위 `songs` 외 전부 양쪽 통과, 이 브랜치는 `websub` 추가) · 프론트 selfcheck 5개 · 검증 하네스 `ref/v4a/verify/harness.py` 80/80 · `harness_b.py` 117/117 · `harness_c.py` 52/52 양쪽 동일, 서비스 라우트는 기존 13개 그대로 + 새 3개. `WEBSUB_REPLACE_RSS` 미설정이면 틱의 RSS · 신곡 감지 동작이 이전과 같다(달라진 점은 신곡 등록 이벤트의 `via` 필드뿐). `banner_scenarios.py` 는 실제 Groq 키가 필요해 돌리지 않았다.
- **v4.4.0** (기능, 2026-10-18, 프론트만 — Vercel `main` 자동 배포, 브랜치 `feat/board-view-toggle`) — **PC 보기 방식 선택: [테이블 | 카드] 탭**. 「오늘 예고」 머리줄 오른쪽 끝의 탭으로 PC 화면을 기존 **오늘 타임테이블**(기본) 또는 **카드 보기**로 바꾼다. 선택은 브라우저 `localStorage` 키 `mew.board.view`(`table` | `cards`)에 저장돼 다음 방문에도 유지된다(저장소를 못 쓰면 이번 세션만 유지, 기본은 테이블). 모바일(<768px)은 탭 없이 기존 1명씩 슬라이드 그대로.
  - **카드 보기** = 모바일 레인(네임플레이트 + 오늘 카드)을 **5열로 나란히**(5인 전원이 한 화면). 오늘 카드(`todayCard` — 썸네일 · 합동 아이콘 · LIVE/종료/🔒 알약 · 카운트다운 링 · 제목 marquee) 그대로 재사용. 레인 안 날짜 · 구간 문구는 보드 머리줄과 중복이라 건수만(`buildTodayCards(ctx, key, {compact:true})`).
  - **펼치기 전 5인 레인 세로 길이 고정**: 오늘 카드 영역 높이 = 카드 2장 + 다음 카드가 살짝 보이는 값(넘치면 영역 안 스크롤), 카드 높이 = 썸네일 16:9(레인 폭 기준 `cqw`) + 본문 고정 높이(`--bh` 78px, ≤1100px 에서 72px). 한 레인만 카드가 많거나 적어도 5열 높이가 같다.
  - **이후 예고 펼치기 = 보드 아래 단일 버튼**(테이블 보기와 같은 모양 · 멤버별 건수) — 누르면 5인 전원의 이후 예고 목록(`.lane__later`)이 동시에 펼쳐지고 접힌다. 기존 `toggleLater` 애니메이션(높이 · 여백 · 투명도 280ms, 움직임 줄이기 설정이면 즉시) 그대로. 펼친 뒤에는 레인마다 이후 예고 수만큼 길이가 달라진다.
  - 소식 막대(`#notice`) · 플레이어 도크(`#player-dock`) 위치는 두 보기 모두 그대로. 편지 배지 · 트윗 말풍선 · 노노카 이스터에그는 모바일 레인과 같은 경로로 카드 보기에서도 동작.
  - 코드: `timetable.js`(`buildViewTabs` · `buildBoardHead` — 두 보기 공용 머리줄) · `render.js`(`getViewMode` · `VIEW_CHANGE_EVENT` · 카드 보기 조립 · `toggleLater` 대상 분기) · `main.js`(탭 이벤트 → 보드 재렌더) · `css/timetable.css`. 상세 `docs/SPEC.md` 「PC 보기 방식 · 카드 보기 (v4.4.0)」. 백엔드 · 데이터 변경 없음. 롤백 = 이 머지 커밋 revert(저장된 `cards` 값은 롤백 뒤에도 무해 — 읽는 코드가 없을 뿐).
  - 확인한 것: 로컬 서버 + 오늘 날짜 기준 임시 데이터(5인, 라이브 · 합동 · 회원 전용 · 종료 · 이후 예고)로 탭 전환 · 새로고침 후 복원 · 5레인 높이 동일(621px) · 펼치기/접기 애니메이션(높이 0↔468px, 약 280ms) · 아바타 클릭 말풍선 · 탭 클릭 뒤 포커스 유지. **미확인: 768~1100px 좁은 PC 폭 · 실제 데이터(썸네일 포함) · 시크릿 창 · 키보드 화살표 탭 이동의 실제 조작.**
- **v4.3.6** (핫픽스, 2026-10-18, 프론트만 — 브랜치 `hotfix/banner-tabs-mobile`) — **행사 배너 탭을 모바일(≤640px)에도 적용**. v4.3.5 에서 모바일은 카드 전부 세로로 남겨 뒀던 것을 PC 와 같은 탭 + 카드 1장으로 바꿨다. 화살표 대신 탭 줄 가로 스와이프(터치) · 드래그(마우스), 탭 폭 58% 로 다음 탭이 살짝 보이고 오른쪽 끝 흐림 · 점 표시로 "더 있음"을 알린다. 탭 순서 · 첫 탭 · 선택 유지는 PC 와 동일. `banners.js` · `banners.css`, 상세 `docs/SPEC.md` 계약 J 「탭 + 카드 1장」. **같은 버전에 모바일 오늘 카드의 예고(upcoming) 타이머 링 표기 변경**: 「6.5h」→ 큰 글자 「n시간」(1시간 이상, 소수점 내림) 또는 「n분」(1시간 미만) + 작은 글자 「시작까지」, live 링(「180분 / 방송중」)과 같은 2단 구조 · 글꼴(`timetable.js` `updateRing` · `timetable.css` `.tcard__ring--up`). 시작 시각이 지나면 「지각」. PC 블록의 남은 시간 표기(`relShort`)는 그대로. 남은 분은 반올림해 계산하므로 59분 30초 이상은 「1시간」으로 보인다(기존 노랑 링 기준 `min < 60` 과 같은 값). 백엔드 · 데이터 변경 없음. 롤백 = 이 머지 커밋 revert. 확인한 것: 390px iframe 에서 타이머 링 6종(40분 · 1시간 · 2시간 · 6시간 · live) 렌더 · 레이아웃 · 마우스 드래그(스냅) · 탭 클릭 · 점 표시(임시 데이터 4건). **미확인: 실기기 터치 스와이프 · 실제 행사 데이터.**
- **v4.3.5** (핫픽스, 2026-10-17, 프론트만 — Vercel `main` 자동 배포, 브랜치 `hotfix/banner-tabs`) — **행사 배너 = 탭 + 카드 1장(PC)**. 행사가 동시에 여러 개 떠 있으면 PC 에서 지저분해 보이던 것을, 위에 탭 줄(상태 · 남은 시간 · 이름) · 아래에 선택한 카드 1장만 보이게 바꿨다(시안 비교 후 E안 확정). 탭 순서 = 시작 시각순, 처음 열리는 탭 = 가장 급한 행사. 탭 3개까지는 화살표 없이, 4개 이상이면 좌우 화살표로 한 칸씩 이동(←/→ 키 지원). 행사 1개면 탭 줄 없음. 선택은 폴링 재렌더에도 유지. 모바일(≤640px)은 탭 없이 카드 전부 세로(변경 없음). 이미지 칸 `min(44%,300px)`→`min(42%,440px)`. `banners.js` · `banners.css` · `notices.js`(탭 전환 시 펼침 높이 재측정), 상세 `docs/SPEC.md` 계약 J 「탭 + 카드 1장」. 백엔드 · 데이터 변경 없음. 롤백 = 이 머지 커밋 revert. 미확인: 실제 행사 데이터 · 실기기 모바일(임시 데이터 · 400px iframe 으로만 확인).
- **v4.3.4** (핫픽스, 2026-10-17, 프론트만 — Vercel `main` 자동 배포, 브랜치 `hotfix/nameplate-bubble`) — **네임플레이트 클릭 = 트윗 말풍선**. 아바타 · 편지 배지 · 멤버 이름(PC `tt__nm` 포함)이 YouTube 채널 이동 대신 말풍선(PC 고정 패널 / 모바일 토스트)을 연다. 우측 레일의 YT · X 버튼이 이동을 맡으므로 중복 제거. 트윗이 없는 멤버는 눌러도 반응 없음, 이후 예고 열 헤더는 말풍선 대상 아님. `render.js` `.lane__link` `<a>`→`<div role=button>`, `tweets.js` 클릭 위임 대상 확장, `layout.css` 커서. 백엔드 · 데이터 변경 없음. 롤백 = 이 머지 커밋 revert. 미확인: 실제 브라우저 클릭 동작(배포 후 확인).
- **v4.3.3** (핫픽스, 2026-10-17 배포 — `mewtype-backend` 리비전 00150 · `mewtype-telegram` 00108, 롤백 리비전 00148 · 00107, 실서비스 첫 동작은 다음 행사 · 가챠 글에서 확인, 브랜치 `hotfix/banner-all-bands`) — **행사 배너 · 가챠를 밴드와 무관하게 전부 올린다**. 계기: millsage 첫 이벤트 「お願い、サイドスロー」의 가챠 「差し込む光、始まりのとき」(10-08 · 10-09 두 번 올라옴)가 두 번 다 "대상 멤버 미출연"으로 `none` 판단돼, 배너가 가챠 종료(10-18 11:59 KST)가 아니라 행사 종료 기준(10-18 00:00 KST)으로 내려갈 뻔했다. 게임 계정 이벤트 3번째 「Shake Your 魂, Baby!!」(10-18 개최)도 같은 이유로 인입되지 않았다.
  - `llm.banner_judge` 프롬프트: 「대상 = 夢限大みゅーたいぷ 가 직접 나오는 행사 · 가챠뿐」 삭제 → 「이 게임의 행사 · 가챠 전부, 밴드 · 멤버 무관」. 점검 · 사과 · 보상 · 로그인 보너스 · 생방송 · 곡 추가 · 업데이트 같은 일반 공지만 `none`. 가챠 글은 반드시 upsert.
  - `banners.apply_judgement`: 판정이 가챠만 주고 행사 칸 · `banner_ref` 를 비운 경우(실측 — 같은 글을 3번 돌리면 2번은 가챠 제목을 행사 칸에도 넣음)를 결정적으로 처리 — 가챠 시작이 기간 안(시작 1시간 전 허용)인 행사에 딸리고(`_gacha_host`), 어느 행사에도 안 맞는 단독 가챠는 **가챠 제목을 이름으로 한 새 행사**(하위 가챠 블록 없음)로 올린다. 단독 가챠의 종료일이 뒤늦게 들어오면 카드 기간에 반영. 시작도 종료도 모르면 `invalid`.
  - **소급 적용**: data 브랜치 `banners.json` 에 사이드스로 가챠(10-09 15:00 ~ 10-18 11:59, 이미지 개최기간) 추가 + 「Shake Your 魂, Baby!!」 행사(10-18 15:00 ~ 10-26 14:59)와 가챠 「はじめてを奏でる光彩讃歌ガチャ」(~10-28 14:59) 신규(커밋 `57642f0`). 번역(한글 제목)은 수동 입력.
  - 알려진 한계: 가챠 종료일이 글 본문에 없고 이미지에만 있으면 이미지 OCR 2단계(upsert 판정일 때만 실행)에 의존. 밴드 무관 확대로 일반 공지가 행사로 잘못 올라가는 오탐은 첫 며칠 `monitor` · 작업 탭 「LLM 판단」에서 확인 필요.
- **v4.3.2** (핫픽스, 2026-10-17 배포 — `mewtype-backend` 리비전 00148, 브랜치 `hotfix/live-membership-probe`, 실서비스 첫 동작은 다음 live 방송에서 확인) — **방송 중 회원 전용 전환 감지**. 계기: 2026-10-16 아라레가 일반 공개로 시작한 영상(`NETX7vJNdW8`)을 방송 중 회원 전용으로 바꿨는데, `videos.list` 에 회원 전용 필드가 없고 시작 알림이 일반 `sub_start` 라 `membership=False` 로 남았다(이벤트 로그 13:34:55Z 로 확인).
  - `handlers._probe_live_membership`: **wake** 가 깨운 영상이 `live` 이고 `membership=False` 일 때만 그 채널 streams 탭을 `ytdlp_probe.list_streams`(쿠키 불필요)로 읽어 같은 `video_id` 의 `availability == subscriber_only` 면 `membership=True`. tick 에서는 안 부른다. 올리기만 하고 내리지 않는다(풀림 미반영 — 표본 부족). 조회 실패 · 목록에 영상 없음은 무영향(`try/except` 격리), 외부 호출은 커밋 재시도 루프 밖 1회, 올리면 monitor 이벤트 1건. 라이브 종료 판정은 그대로 API.
  - 실측(2026-10-16): 같은 영상이 flat 목록에서 `live_status=is_live` · `availability=subscriber_only`. 단일 영상 조회(`watch?v=`)는 회원 전용이라 쿠키 없이 실패 → 목록 방식만 쓴다.
  - 검증: `python -m src.backend.handlers` self-test(조회 조건 · 격리). 실서비스 동작은 미확인 — 아라레 방송 종료 관찰 뒤 배포 예정.
- **v4.3.1** (기능 — 번호는 운영자 결정으로 v4.3 의 핫픽스 자리, 2026-10-16 배포) — **노노카 지각 이스터에그 「국왕 납시오」**. 프론트만 변경(백엔드 · 데이터 저장소 변경 없음).
  노노카 본인 방송이 예정 시각을 넘기면 왕이 자리를 비운 궁이 차려지고, 대신이 신하(시청자)들에게 사정을 대신 고한다. 라이브가 되면 입장 연출을 하고, 입장 후 3분이 지나면 평소 모습으로 돌아간다.
  - 새 파일: `js/king.js`(로직 · DOM · 1초 틱) · `css/king.css` · `js/king.selfcheck.mjs`(44개). 기존 수정: `timetable.js`(3곳 연결, 16줄) · `index.html`(css 링크 1줄). 화면 구성 · DOM · 판정 규칙은 `docs/SPEC.md` 「노노카 지각 이스터에그 (v4.3.1)」.
  - **지각 5단계**(예정 시각 + 지각 시간): 1단계 ~3분 · 2단계 3~5분 · 3단계 5~10분 · 4단계 10~20분 · 5단계 20분~. 예정 시각 + 3시간을 넘기면 연출하지 않는다. 단계마다 은빛 장식이 하나씩 쌓인다 — 1 왕관 · 장막 → 2 신하 · 광선 → 3 레드카펫 + 대기 시간 카운터 → 4 단상 빛 · 먼지 → 5 졸음.
  - **입장**: 라이브 전환 때 `actual_start − scheduled_start ≥ 1분`이면(「지각 후 입장」) 입장 연출 — 화면이 어두워짐 → 장막 열림 → 왕관이 **은빛에서 금빛으로** 바뀌며 내리침 → 빛 폭발 · 파티클 → 후광 · 궤도 별 · 금빛 광선이 움직이고 신하는 부복. 입장 전에는 모든 장식이 은빛이고 왕관은 움직이지 않는다. 1분 미만 지각은 입장 연출 없이 평소대로(몇 초 늦는 건 흔해서 뺌).
  - **유지**: 입장 연출 뒤에도 `actual_start + 3분`까지 장식을 유지하고, 그 뒤엔 장식을 모두 걷어 평소 라이브 모습(카드 · 블록 · 팝업)으로 돌아간다. 이 3분 안에 접속한 사람은 접속 시점에 입장 연출을 처음부터 한 번 보고 남은 시간만큼 유지된다(운영자 요청: 입장 후 접속자도 입장 연출을 볼 수 있게).
  - **표시 위치**(노노카 본인 방송 · 노노카 행/레인에만): 모바일 오늘 카드(썸네일 자리에 무대 + 대신의 말) · PC 블록 팝업(무대 + 대신의 말) · PC 타임테이블 블록(은빛 왕관 · 카펫 띠 · 「지각」 자리의 상태 글자 — 아바타가 주인공이라 후광 · 발광은 아주 약하게).
  - **말**: 말하는 이는 대신(왕보다 낮고 신하보다 높은 신분) — 왕은 「전하」, 시청자는 「그대들」, 하오체. 1단계 「전하께서 곧 납시오~」 · 2단계 「전하께서 곧 행차할 것이오! / 잠시 대기들 하시오!」는 운영자 작성, 나머지는 같은 말투로 작성. 이 호칭은 연출 속 문구이며 시스템 용어가 아니다(`docs/TERMINOLOGY.md` 에 넣지 않음).
  - **구현 메모**: 보드를 다시 그릴 때마다(데이터 폴링 75초 · 오늘 구간 전환 · 창 폭 전환) 장식 DOM 이 새로 만들어지므로, 상태는 DOM 이 아니라 시각(`scheduled_start` · `actual_start`)으로 매번 계산한다. 입장 연출을 이미 봤는지는 페이지 단위(`played` Map)로만 기억하므로 새로고침하면 3분 안에서 입장 연출을 다시 본다. 데이터는 `textContent`/`createElement`(SVG 는 `createElementNS`)로만 주입(`innerHTML` 금지).
  - **설계 경위**: 옛 브랜치 `easteregg/nonoka-lateshow`(`gungye.js` — 국왕 90% · 궁예 10% 변형)는 폐기하고 아티팩트 「국왕 행차 연출」 시안으로 새로 구현했다(국왕 단일, 변형 확률 없음). 이 옛 브랜치의 문서 변경은 과거 버전 기준이라 가져오지 않았다.
  - **검증 범위(2026-10-16)**: 단위 44개 + 기존 selfcheck 전부 통과, 임시 데이터 서버(시각 조절)로 크롬에서 PC · 모바일(400px iframe) 직접 확인, 운영 배포 후 콘솔 에러 없음. **확인하지 못한 것**: 입장 연출의 중간 프레임 · 모션 줄이기 설정에서의 실제 모습 · 운영의 실제 지각 방송(배포 시점엔 해당 상황이 없었음 — 첫 실사용 때 확인 필요).
- **v4.3.0** (기능, 2026-10-15 배포) — **에러 버스 발신기 + 로그 등급 5단계 재분류 + 이벤트 결과값 `degraded` → `warn`**. 이번 패치에 실린 것: ① 에러 버스 발신기(`src/bus/`) ② 로그 등급 5단계 재분류 ③ `degraded` → `warn` 치환(저장된 옛 이벤트 · 옛 스냅샷은 읽을 때 치환). 테스트판(`v4.3-fullauto`)에서
  **자동 대응 수신기(`src/busrx/`)를 제외한** 부분만 배포판으로 가져왔다. 수신기는 이 코드에서 import 하지 않으므로 나중에 붙여도 된다.
  - `src/bus/` — 발신기. 환경변수 `MEW_BUS_DIR` 이 **없으면 `install()` 이 `None` 을 돌려주고 아무것도 붙이지 않는다**(배포판은 설정하지 않음 = 동작 변화 없음).
    있으면 루트 로거 핸들러 · 미처리 예외 훅 · 모니터 이벤트(`monitor_log.log_events` 의 `on_events` 훅)를 폴더 스풀 봉투(`mew.err/1` 등)로 내보낸다.
    봉투 스키마 · 예시는 `docs/bus/`(발신기 self-test · 제어 메시지 검증이 읽는다 — Docker 이미지에는 `docs/` 가 없어 배포 서비스에서 버스를 켜려면 이미지 변경이 필요).
  - 로그 등급 5단계(CRITICAL · ERROR · WARN · INFO · DEBUG)로 `warning`/`error` 재분류 — 폴백이 정의된 실패 · 재시도 중인 실패는 INFO, 사람이 봐야 하는 것만 WARN 이상.
    같은 사건을 이벤트와 예외 로그가 둘 다 남기는 곳은 `no_bus=True` 로 중복 발신을 막는다. 기능 동작은 바꾸지 않는다(로그 · 이벤트 기록만).
  - 이벤트 `result` 값 `degraded` → **`warn`**. 쓰기: `RESULT_DEGRADED` 제거 → `RESULT_WARN`, `log_events` 가 옛 값을 받아도 `warn` 으로 저장.
    읽기: 저장된 옛 줄(`monitoring` 브랜치)은 **고치지 않고** `monitor_log.normalize_event` 로 읽을 때 치환 — `monitor_report.parse_events`(웹 monitor · 일별 스냅샷 공용),
    `admin_api._cloud_events`(관리 페이지). 프론트(웹 monitor JS · 관리 페이지 CSS · 칩 · 집계 라벨 「부분 실패」 → 「경고」)도 `warn` 기준.
  - **옛 스냅샷도 같은 방식으로 치환**: 지난 날짜 화면은 `monitoring/days/*.json` 스냅샷을 로그를 거치지 않고 그대로 읽어 `tone`/구간 `q` 값 `degraded` 가 남는다(실제 데이터 기준 신곡·트윗·소식 36곳, 방치하면 점이 색 없이 흐리게 보임). `monitor_report.normalize_day`(← `monitor_snapshot.read_day`)가 읽을 때 `warn` 으로 바꾸고, 웹 monitor JS `normDegraded` 가 방어로 한 번 더 바꾼다. 저장된 스냅샷 파일은 고치지 않는다.
  - 같이 바뀐 동작 둘: `/ingest` 「사용법」 안내 명령 로그가 `degraded` → `ok`(잘못된 입력에 대한 정상 응답), 뮤타입 음원 채널 RSS 가 비면 이벤트 `warn`(시간당 1회, 이름만 바뀜).
  - **이번 버전에 넣지 않은 것**: RSS 재시도 · 지속 실패 휴지 · 시차 폴러(`collector/rss.py`, `songs.py` 의 `fetch_feed_result`) — 검증 전이라 보류.

- **v4.2.4** (핫픽스, 2026-10-14) — **트윗 · 영상 제목 번역 프롬프트 교체 + 부분 번역 WARN**. 계기: 유노 트윗 「なんで万バズしてるんですか」가
  `왜 万バズ하고 있는 건가요`로 일본어가 섞인 채 반영됐는데 로그가 INFO(`Groq ok`) 뿐이었다. 배포판 데이터 975쌍 점검에서 같은 부분 번역 약 40건,
  `配信`→`배송` 오역 27건, 멤버 이름 반쪽 한글화(`仲町あ라레`) 6건이 확인됐다(점검 · 시험 기록은 devpapers 브랜치 `ref/translation_*`).
  원인: 옛 프롬프트의 「고유명사는 보존」 한 줄을 모델이 万バズ · ラーメン · リリース 같은 일반어 · 외래어에까지 적용했고, `_is_hallucination` 은 빈 응답 ·
  입력 3배 초과만 봐서 부분 번역은 정상 성공으로 저장됐다(`temperature=0` 이라 재시도해도 같은 결과).
  - `llm.py` `_translate_prompt()` — 규칙 6개: 번역문만 출력 / 일본어 글자를 남기지 않음(은어 · 외래어 · 음식명 · 의성어 포함, 예시 포함) /
    URL · @멘션 · #해시태그 · 「」『』 · `@@GLOSSARY` 토큰은 원문 유지 / 방송 용어(配信=방송 등) / 멤버 이름 표 + 그 밖 이름은 독음 /
    **`ゆめみた` 는 항상 `유메미타`**(`ゆめ∞みた`=`유메∞미타`). 멤버 이름 표는 `config/channels.json` 에서 만든다(읽기 실패 시 이름 표 없이 진행).
  - `config/channels.json` — 5명에 짧은 호칭 `call_names`(あられ · ユノ · ののか · りつ/りっちゃん · みやこ) 추가. 호칭을 안 주면 `みやこ` 를 다른 멤버로 오역했다.
  - `_clean_translation()` — 모델이 섞는 특수 공백(U+202F · U+00A0 · U+2007 · U+2009)을 일반 공백으로.
  - `_residual_kana()` + WARN `translate: 부분 번역 의심 — 번역문에 일본어 가나 N자 잔존 …` — 번역문에 가나가 남으면 남기고 **저장은 그대로** 한다.
    해시태그 · 「」『』 안 · 괄호(이모티콘) 안 · 멤버 이름/호칭 · 용어집 원문 · `ゆめみた` · `ー〜・ｰヮ゜` 는 검사에서 뺀다(의도된 보존).
  - 시험(실제 `translate()` 경로, 120b): 과거 실패 28건 중 불량 21 → 3, 대조군 12건 불량 0 → 0, WARN 3건(전부 실제 부분 번역, 오탐 0).
    Groq 한도(분당 토큰 8,000 · 일일 요청 1,000)의 10% 를 항상 남기며 진행(최소 잔량 22% · 86%).
  - **알려진 한계(이번에 안 고침)**: 지명 · 말버릇 오역(`二郎`→이조계, `はじまりやす`, `おはぽんこつ` 등), 일부 트윗에서 줄이 통째로 빠지는 현상(검사 없음),
    `アワーノーツ` 표기가 `아워노트`↔`아워노츠`로 흔들림, 해시태그 `#バンドリ13thライブ` 가 용어집 마스킹 공백으로 쪼개짐. 이미 저장된 번역은 바뀌지 않는다.
    호출당 입력 프롬프트가 약 890자로 길어져 트윗이 몰릴 때 분당 토큰 한도에 더 빨리 닿을 수 있다(증가량 미측정).
- **v4.2.3** (핫픽스, 2026-10-09) — 관리 페이지 예고 상세에 **「출처 트윗」 링크** 추가. 출처가 `x-relay` 로만 보여 어느 트윗으로 올라왔는지 알 수 없던 것 —
  예고 항목에 v4.0.4 부터 저장돼 있던 `src_url`(처음 알린 트윗)을 「트윗 열기 ↗」 새 탭 링크로 표시(http/https 만). `admin.html` 만 변경(`cxBody` 가 `{href,text}` 값 지원).
  v4.0.4 이전 항목 · RSS/API/수동 등록분 · 트윗 태그 없는 `/ingest` 는 `src_url` 이 없어 줄이 안 나온다(소급 불가).
- **v4.2.2** (기능, 2026-10-09) — 플레이어 **PC 도 재생목록을 오른쪽 탭**(곡 목록 | 재생목록)으로. 재생부가 칸 폭 가득(최대 720px)으로 커지고 도크 높이 640 → 700px. 프론트만(`js/player.js` · `css/playerpop.css`).
  모바일과 같은 탭 구조를 공유(PC 전용 `placeQueue` 이동 코드 제거). 상세 `docs/SPEC.md` 「곡 목록 | 재생목록 탭」.
- **v4.2.1** (핫픽스, 2026-10-09) — PC 도크에서 곡을 추가하면 재생목록 칸이 14px 로 찌그러져 쓸 수 없던 것 수정(도크 폭이 모달보다 넓어 16:9 재생부가 칸을 다 차지). v4.2.2 에서 탭 구조로 대체.
- **v4.2.0** (기능, 2026-10-06 개발 · 2026-10-08 main 머지 `60af093` — 브랜치 `feat/v4.2.0-player-button`) — **「CD + 음표 >」 아이콘 버튼** 추가. 프론트만 변경(`js/playerbtn.js` · `css/player.css` 신규,
  `render.js` · `main.js` · `index.html` 수정).
  - **모바일**: 하단 멤버 아이콘 줄(`#pager-dots`)의 **화면 왼쪽 끝**(가장자리 여백 1rem)에 알약형 버튼(`.player-btn--dock`, 높이 26px, 절대 위치 — 멤버 아이콘은 그대로 가운데).
  - **디스클레이머 팝업**: `#foot` z-index 20 → 50. 하단 도트 띠(25) · 플레이어 버튼(40) 위에 팝업이 항상 맨 위로 뜬다(트윗 시트 900 보다는 아래).
  - **PC**: 버튼 없음 — 플레이어 팝업을 모달로 띄우지 않고 **메인 화면 맨 아래 도크**(`#player-dock`)에 상시 표시(도크가 화면 근처에 올 때 지연 로드). 재생부가 화면 밖이면 재생 중 프레임은 플로팅으로 남는다. (초기 안은 소식 막대 위 `#player-bar` 버튼이었으나 폐기)
  - 아이콘은 같은 SVG(`createElementNS`, `currentColor`): CD(바깥 원 · 가운데 구멍 · 빛 반사) + 음표 + `>`.
  - **플레이어 구현**: 버튼 클릭(`mew:player-open`) → `main.js` 가 `player.js` 를 처음 눌렀을 때만 import → 팝업. 상세는 `docs/SPEC.md` 「플레이어 (v4.2.0)」.
    - 곡 목록 `assets/songs.json`(64곡 — 조사 원본 65곡에서 중복 1건 제거, 프론트 정적 배포. 2026-10-19 v4.5.0 에서 「65곡」 표기 정정) · 순수 로직 `js/songs.js`(검색 정규화 · 가나→한글 독음 · 필터/정렬) · UI `js/player.js` · 스타일 `css/playerpop.css`. selfcheck `songs.selfcheck.mjs`.
    - **YouTube 임베드 재생만**(IFrame Player API). 광고 건너뛰기는 만들지 않는다 — 개발자 정책(III.I.5 광고 수정·차단 금지, III.I.9 백그라운드 플레이어 금지)과 필수 최소 기능(200×200, 프레임 앞 오버레이 금지)을 따른다.
    - **한 곡 재생**: 끝나면 다음 곡으로 넘어가지 않고 멈춤, 반복(한 곡)을 켜면 다시 재생. 이전·다음은 현재 검색·정렬 순서(셔플 가능).
    - **팝업을 내려도 재생 유지**: 같은 프레임을 옮기지 않고 CSS 로 팝업 자리 ↔ 오른쪽 아래 플로팅(356×200)으로 바꾼다. 프레임 바깥 위 손잡이 줄에 끌기 · 더블클릭(팝업으로) · 이전/다음 · 열기 · ✕(정지).
    - **신곡 자동 감지**(백엔드 `src/backend/songs.py` + `handlers._detect_new_songs`, `config/channels.json` `song_feeds`): tick 마다 뮤타입 음원 채널 RSS(쿼터 0)에서 새 곡을 찾아 data 브랜치 `songs.json` 에 등록.
      곡명이 이미 있으면 건너뜀 · 제목 끝 「(Cover)」=cover, 아니면 original(솔로 규칙 없음) · `feat.` 제외. 프론트는 data 브랜치 `songs.json` 을 먼저 읽고 없으면 `assets/songs.json` 폴백.
      **독음은 외부 LLM(Groq)이 작성**(`llm.song_reading`, 실패하면 `needs_reading` → 다음 tick 재시도, 운영자가 직접 고치면 LLM 이 덮지 않음). 삭제 · 반려한 곡은 `rejected` 로 **재등록 차단**(차단 해제 가능).
      **백엔드 구현**: 어드민 API `list_songs` · `songs_status`(지금 RSS 조회 · dry-run) · `edit_song` · `delete_song` · `add_song`(직접 추가) · `unblock_song` · `regenerate_song_reading`(독음 다시 만들기) — 계약 `ref/v4.2_admin_api_contract.md`.
      **어드민 화면**(`admin_static/admin.html`): ① **탭 재편** — 예고 · 소식 · 트윗을 **「현황」 탭**(세부 탭 예고 | 소식(행사 배너 포함) | 트윗, 기존 `#preview-tab` · `#content-tab` id · 렌더 함수 유지)으로 묶고
      **「음반」 탭** 신설(탭은 7개 유지) ② 음반 탭: 신곡 감지 상태 카드(시드 · 곡 수 · 독음 없음 · RSS · 최근 기록, 「지금 확인」 = 등록 예정 · 건너뜀 미리보기, 쓰기 없음) · 곡 목록(검색 가나 · 한글 독음 · 종류/독음 없음 필터 · 정렬) ·
      수정(독음 가나 + 한글 미리보기 + 「독음 다시 만들기」) · 삭제(차단 목록으로) · 곡 직접 추가(URL만, 곡명 중복은 한 번 더 확인) · 차단 목록과 차단 해제 — 넓은 화면은 우측 상세창, 좁은 화면은 바닥 시트
      ③ 작업 탭: 신곡 판단 두 종류 표시 · 반려 · 사용자 판단 양식 · 「내가 한 조작」 라벨 5개. 시드 전에는 쓰기 버튼을 비활성화하고 안내.
      작업 탭: 신곡 판단 기록 `song_register`(반려 = 지움 + 재등록 차단 → 사용자 판단으로 다른 값 재등록) · `song_skip`(곡명 중복 건너뜀 → 강제 등록), 규칙 판단이라 LLM 재판단 없음. 리포트: 타임라인 「🎵 신곡 감지」 레인(`flow="song"` 이벤트, 옛 스냅샷 호환).
      **구분은 original / cover 둘뿐**(기존 「(Solo)」 표기는 cover 로 옮김, 솔로 필터 제거). **미배포 · 시드 필요**: data 브랜치에 `songs.json` 이 없으면 자동 등록은 동작하지 않는다.
    - **검색**: 곡명 · 독음(가나·한글) · 사용자 별칭 부분 일치(대소문자·전각 무시, 가타카나=히라가나, 한글 초성 평음화). 정렬 이름순/날짜순, 종류 필터. 별칭은 이 브라우저 `localStorage` 에만 저장.
    - **확인 필요**: 독음은 15곡만 채워져 있고(운영자 검수 전 예시), 나머지 곡은 독음 검색이 안 된다. 곡명 한글 해석 검색은 보류. 신곡 반영 경로(BPM 프로젝트 `/update-new-songs` → 이 저장소) · 실영상 재생 / 모바일 터치 미검증 등
      전체 목록은 `docs/SPEC.md` 「플레이어 (v4.2.0)」의 「확인 필요 · 미정」.
    - 곡 목록 생성: `python scripts/build_songs_json.py`(`ref/player/songs_release.json` → `assets/songs.json`).
- **v4.1.0** (기능, 2026-10-05 — 운영자 확정 디자인) — **예고판을 오늘 타임테이블로 대체**. 프론트만 변경(`timetable.js` · `css/timetable.css` 신규, `render.js` ·
  `tweets.js` · `main.js` · `config.js` · `layout.css` 수정). 백엔드 · 저장 데이터 · 계약 A′ 는 그대로.
  - **PC**: 예고판 5열 레인(ON-AIR 존 · 오늘 / 7일 이내 / 7일 이후 버킷)을 없애고 **오늘 타임테이블**(가로 축 항상 KST 06:00 ~ 익일 06:00, 자정 강조 + 익일 날짜,
    지금 선 · 지난 구간 음영)을 넣음. 멤버 5행에 방송 블록(썸네일 · 시각 · 제목 한 줄 무한 marquee). 방송 중은 LIVE, **오늘 이미 끝난 방송은 회색**(실제 시작~종료 길이,
    `preview_archive.json` 도 읽음), 종료 시각을 모르는 예고는 고정 폭. 블록은 클릭해도 이동하지 않고 **호버/클릭 = 카드 팝업**, 영상 이동은 팝업의 이미지 · 버튼으로만.
    왼쪽 멤버 칸에 레인 헤더와 같은 그라데이션 + **편지 배지**(`tweets.js` 말풍선 그대로).
  - **트윗 알림 배지**: 봉투(메일) 아이콘을 없애고 **동그라미만** — 같은 크기의 원 — 안 읽음 1건 = 빈 원, 2건 이상 = 숫자 원, 모두 읽음 = 표시 없음(테두리도 안 남김). 요소가 늘어 지저분해진 화면 정리(`tweets.js` · `tweets.css`).
  - **이후 예고**: 구간 밖(익일 06:00 이후) · 시각 미정 예고를 기간 구분 없이 모아 타임테이블 아래 ▼ 버튼으로 펼침 — **기존 네임플레이트(우측 세로 YT·X) + 기존 카드** 5열.
    이 열에는 편지 배지가 없다(`data-no-badge`) — 배지는 타임테이블 왼쪽 칸에만 두어 중복을 없앰.
  - **모바일**: 현행 1명씩 가로 슬라이드(스냅 · 무한 회전) 유지. 레인 = 네임플레이트(편지 배지) + **오늘 카드**(카운트다운 링은 이미지가 아니라 제목 영역 오른쪽 · LIVE · 종료 회색) + ▼ 이후 예고 펼치기.
    모바일은 **지금 보는 레인만 동작**(옆에 비쳐 보이는 레인은 inert 로 동작만 막음, 겉모양 · 스크롤바 표시는 그대로 — 스크롤 · 카드 · 배지 클릭이 의도치 않게 반응하지 않음).
    하단 페이지 도트가 멤버 프로필 이미지로 바뀌고 레인 아래 끝 ~ 푸터 사이 정중앙에 옴(위아래 간격 동일, `--m-notice` 3.6px 보정). 펼침 상태는 `#board` 클래스라 캐러셀 클론에도 적용.
    방송 중 카드의 링은 **경과 링**: 12시부터 시계방향으로 60분 채움 → 다음 60분 같은 방향으로 비움(반복), 글자 "N분" + "방송중".
    합동 카드: 이미지 왼쪽 위에 참여 멤버 아바타만(아라레-유노-노노카-리츠-미야코 고정 순서, 보고 있는 레인의 본인은 제외, 이름 글자 없음, 참여자를 모르면 알약 자체를 안 만듦), "합동" 은 날짜 옆 태그.
    회원 전용 카드는 이미지의 LIVE · 종료 알약 왼쪽에 🔒 알약(예정 카드는 🔒 만).
    종료 카드의 날짜 줄은 `[날짜] [시작~종료]`, 방송 시간은 오른쪽 회색 링(경과 링이 끝난 순간에 멈춘 모양, "N분" + "방송").
    오늘 카드 날짜 줄은 모든 상태에서 같은 굵은 글씨, 태그는 합동 · 회원 전용만(종료 · 예고 태그와 "N분 후" · "LIVE · 방송 중" 글자 없음 — 알약 · 링이 대신함).
    오늘 카드 제목은 한 줄이고 길면 기존 카드와 같은 무한 marquee(`applyMarquees` 가 `.tcard__ti` 도 처리).
    이후 예고가 0건이면 펼치기 버튼도 목록도 숨김(PC = 전체 0건일 때, 모바일 = 그 멤버가 0건일 때).
    **마우스 드래그로도 넘김**(터치 스와이프만 되던 것에 추가 — 5px 넘게 끌면 카드 클릭으로 안 침, 놓으면 가장 가까운 유닛으로 정렬).
  - **제거**: `buildLive` · `buildBuckets` · `BUCKET_DEFS` 와 `.lane__live*` · `.lane__bucket*` CSS · `--live-*` 변수(`bucketOf` 순수 헬퍼는 selfcheck 용으로 유지).
  - **알아둘 점**: 오늘 구간(06:00 경계)이 지나면 1분 틱이 재렌더. 시각 미정 예고는 타임테이블에 놓을 수 없어 이후 예고로 감. 예정 방송의 종료 시각은 데이터에 없어 고정 폭.
  - 검증: `timetable.selfcheck.mjs`(12) · `render.selfcheck.mjs`(16) · `time.selfcheck.mjs` 통과, 로컬(`/data` 를 실데이터로 프록시)에서 PC 타임테이블 · 펼치기 · 팝업 · 편지 말풍선,
    390px 모바일 슬라이드 · 오늘 카드 · 펼치기 확인.
- **v4.0.11** (핫픽스, 2026-10-08) — **`！` 를 길게 이어 쓴 트윗의 번역이 계속 실패하던 것**. 리츠 `2107837300260712809`(「ゲットしました！×80 …」)가
  `needs_tl` 로 남아 매 수집마다 재시도해도 실패했다 — 모델이 `!` 를 `max_tokens` 끝까지 찍는 반복 루프에 빠져(87자 입력 → 7493자 출력) 환각 가드(입력 3배
  초과)에 매번 걸렸고, `temperature=0` 이라 재시도도 같은 결과였다. 기존 방어 `_REPEAT_RE` 는 **맨 앞** 반복만, `_normalize_stretch` 는 장음부호만 다뤄 문장 중간의
  `！` 는 못 잡았다. `llm.translate` 가 번역 전에 `！`/`？` 4회+ 연속을 3개로 접고(`_collapse_punct_runs`) 번역 뒤 원래 개수로 되펼친다(`_restore_punct_runs` —
  번역문의 군집 수·종류 순서가 입력과 안 맞으면 추측하지 않고 접힌 채 둔다). 같은 폭주가 가나·한자 1글자 8회+ 연속(`ぁ`×40 → 7715자)에도 재현돼 `_KANA_RUN_RE` 로 5개까지 접는다(글자가 번역으로 바뀌어 개수 복원은 안 함 — 번역문에 `ㅏㅏㅏㅏㅏ` 같은 단독 모음 자모 군집이 나오면 `~` 로 치환 — 개수는 원문 연속 개수 그대로(ぁ×20 → ~×20), 군집 수가 접은 구간 수와 다르면 `~` 하나씩, 구분선 `･`·이모지·영문은 대상 아님). 실호출로 위 트윗 번역 성공 확인. `needs_tl` 로 남은 기존 트윗은 다음 수집에서 자동 재번역.
- **v4.0.10** (핫픽스, 2026-10-08) — **평범한 업로드 영상 URL 이 예고(시간 미정 카드)로 올라오던 것**. 멤버 트윗의 영상 URL 을 `videos.list` 로 확정하는 경로(`telegram_app._maybe_url_confirmed_schedule`)가 「이미 끝난 방송」·「그룹 프리미어」만 거르고 `live_state=none`(라이브·예정이 아닌 일반 업로드)은 통과시켜, 예정 시각 없는 `announced` 항목이 만들어졌다(2026-10-07 유노 「TearJerkerを弾いてみたよ」 연주 영상 — 수집은 `live_state=none` 을 처리하지 않고 `expires_at` 도 없어 이튿날까지 남음). 이제 `live_state=none` 이면 예고에 안 올리고 이벤트 로그만 남긴다(`url-schedule skip: 일반 업로드 영상`). 소식으로 올리는 동작은 추가하지 않음(운영자 결정). self-test 추가. 이미 올라간 항목은 관리 페이지에서 삭제.
- **v4.0.9** (핫픽스, 2026-10-07) — **관리 페이지 URL 투입이 `https://` 없는 트윗 주소를 거부하던 것**. 원문 투입에 `x.com/i/status/2107667244830372262` 를 넣으면
  「트윗 URL 또는 YouTube 영상 URL 이 아닙니다」로 거부됐다 — 서버 정규식 `_TWEET_URL_RE`(`admin_api.py`)가 `^https?://` 를 요구했기 때문.
  스킴을 선택 사항으로(`(?:https?://)?`) 바꿨다 — 자동 · 예고 / 자동 · 트윗 / 수동 · 트윗 공통. 프론트 「내용 감지」 체크박스 판별(`admin.html`
  `previewUrlTakesDetect`)도 같게. 작성자(멤버) 판별은 URL 의 `i` 가 아니라 트윗 번호 조회 결과(`user_screen_name`)를 쓰므로 `/i/status/` 주소도 멤버가 맞게 판별된다
  (5인 트윗 번호로 실조회 확인). 같은 날 조사한 노노카 대기 영상(`2Q5A9SWgHtA`) 재등록 건은 코드 변경 없음 — 09-07 에 v2 구조가 등록한 먼 미래 wake(29일 상한 클램프)가
  10-06 에 실행된 것이고, 먼 미래 wake 등록은 v3.7.3 에서 이미 막혔다(현재 Cloud Tasks 큐에 같은 종류 없음 확인).

- **v4.0.8** (기능 보강 2026-10-05 + 핫픽스 2026-10-06 — 배포 전이라 같은 번호에 실음, 운영자 결정) — **관리 페이지 목록 UI 개편(스크롤 줄이기)**. `admin.html` 한 파일.
  - **소식 · 트윗 탭**: 행사 / 소식 / 트윗을 위아래로 쌓지 않고 상단 **구분 탭**(건수 표시)으로 나눔. 소식은 분류 칩 · 트윗은 멤버 칩 + 🔍 검색.
    도구줄은 스크롤해도 위에 붙는다. 소식은 오늘 / 이번 주 / 그 이후 / 날짜 없음으로 묶고 **지난 소식은 접기**, 8건씩 「더 보기」.
    트윗은 멤버별 소제목 대신 한 목록(게시 시각 최신순) + 멤버 칩.
  - **예고 탭**: 멤버 칩 + 검색, 상태별(라이브 중 · 곧 시작 · 방송 예정 · 예고 · 종료) 묶음. 상태 배지는 메타 줄로.
  - **한 줄 요약 행**: 제목 2줄 + 작은 메타만 보이고, 누르면(좁은 화면) 그 자리에서 펼쳐져 원문 · 상세 · 수정 · 삭제가 나온다(한 번에 한 행).
    **≥960px 는 2단** — 왼쪽 목록, 오른쪽 상세창(행을 고르면 열림). 화면 폭이 경계를 넘나들면 다시 그린다. 맨 위로 버튼(모바일).
  - **바뀌지 않은 것**: 수정 팝업(`editXxx`) · 삭제 확인 팝업(`confirmModal`) · API · 저장 데이터. 삭제를 「실행취소」로 바꾸는 안은 서버 삭제가 되돌릴 수 없어
    (예고 삭제는 재등록 차단 선택까지 있음) 채택하지 않았다. 코드: `cx*` 메서드 · `ui` 상태 · `.cx-*` CSS.
  - 검증: jsdom 으로 좁음/넓음 두 모드의 렌더 · 필터 · 펼침/상세 · 구분 탭 전환, 실제 브라우저로 PC 2단 · 390px 모바일 펼침 화면 확인(실데이터 사본).
  - **핫픽스(2026-10-06) — 공식 스케줄 한 줄의 「メン限」이 같은 줄의 다른 시각에 번지고, 회원 전용 예고가 실물로 이어지지 않던 것**.
    10-06 리츠 — 공식 일일 스케줄 `【メン限】20:00～／🎮21:00～ 峰月律`(한 줄에 시각 둘)로 ① 20:00 회원 방송에 회원 태그가 없고
    ② 이미 있던 21:00 일반 방송(8番出口)이 회원 전용이 돼 팬 화면에서 썸네일 대신 자물쇠가 나왔다(`timetable.js` 는 `!membership` 일 때만 썸네일, 데이터의 썸네일 URL 은 그대로).
    - 경과(KST): 18:04 스케줄 반영 — 21:00 행이 기존 8番出口(영상 有)에 매칭돼 `membership` False→True, 20:00 행은 영상 없는 자리표시(True)로 등록
      (데이터 커밋 `99feb033`). 18:40 tick — 20:00 실제 영상(`【メン限】りっちゃんズ集会`)이 API 로 등록(`membership=False`)되고 **같은 tick** 의 2-b 가
      자리표시를 흡수했지만 회원 전용은 안 넘어감(`15a07cf9`). 19:17~19:18 운영자가 관리 페이지에서 두 항목을 수동 정정.
    - 원인 ①: `xrelay.parse_bdp_schedule` 이 `メン限` 을 줄 단위로 판정해 두 시각 행이 모두 `membership=True` → `merge_announced` 의 상위 티어
      보조 필드 보강이 21:00 기존 항목에 `membership` 을 채웠다. 원인 ②: 2-b 의 `_carry_collab` 이 `collab_with` 만 이어받았다.
    - 수정: ① 시각 직전 구간에 `メン限` 이 있는 시각만 회원 전용(한 시각 줄, `メン限` 이 마지막 시각 뒤에만 있는 줄은 종전대로 줄 전체).
      ② `_carry_collab` 이 자리표시의 `membership=True` 를 실물에 이어받음(이미 True 면 불변). ③ 2-b 흡수 대상을 창(±45분) 안에서 **처음 만난**
      실물이 아니라 **시각이 가장 가까운** 실물로 — ② 만 하면 영상 처리 순서에 따라 회원 전용이 옆 방송(예: 20:00 회원 자리표시 → 20:30 일반 영상)으로
      넘어갔다(재현 확인). 합동 이관도 같은 선택을 쓴다.
    - 검증: 사고 직전 데이터(`99feb033~1`) + 보존 원문 재생 — main 은 사고 재현, 패치는 20:00 True / 21:00 False. 수동 정정 뒤 같은 스케줄 재전송 시
      main 은 21:00 을 다시 True 로 바꾸고 패치는 안 바꿈. 보존 원문(10-05 · 10-06, 공식 스케줄 2건)에서 결과가 달라진 행은 리츠 21:00 하나.
      **기존 × 신규 4조합**(일반+회원 · 회원+일반 · 회원+회원 · 일반+일반) × 신규가 앞/뒤(60분 간격) × 유입 순서(스케줄→영상 / 영상→스케줄) ×
      서식(한 줄 두 시각 / 시각마다 한 줄) 32건 — 패치 32건 모두 기대대로, main 은 한 줄 서식 9건 · 줄 나눈 서식 4건 틀림. 한 줄 서식 16건은
      `preview_build` self-test 로 고정.
    - 남은 한계(main 과 동일, 이번 범위 밖): 같은 멤버의 회원 · 일반 방송이 45분 이내 간격이면 `match_item` ±45분 규칙으로 회원 전용이 엉뚱한 방송에 붙거나 빠진다.
      스케줄 · 트윗에 회원 표시 없이 API 로만 올라온 회원 방송은 태그가 없다(`preview_build` 에 membership 판정 없음).
- **v4.0.7** (핫픽스, 2026-10-05) — **텍스트 예고 오탐 방지**. 09-29 미야코 트윗(방송 후기 + 「10/11は #バンドリ13thライブ」)이 시각 · URL 없는
  시각 미정 예고로 등록된 사고(당시 프로덕션 v3.9, LLM 최종 확인은 `announces:true` 로 통과)의 대응.
  - **A**: URL 없는 텍스트 예고(`_maybe_personal_schedule` 3단)는 `time_tbd`(날짜만)면 LLM 확인 **전에** 미등록 — 5인 공통.
    운영자가 확정하는 경로(관리 페이지 URL 투입 폴백 · 텔레그램 수동 `/ingest`)는 그대로.
  - **B**: `llm.announces_own_broadcast(text, unit_name)` — 「<유닛>의 유튜브 방송(라이브·프리미어)을 앞으로 진행하겠다는 예고가 아니면 false」로 후기 ·
    라이브 공연/이벤트/발매/굿즈/게임·애니 소식/타 플랫폼 · 방송 일정이 아닌 날짜 · 막연한 언급을 스크리닝, 애매하면 false. 유닛 이름은 호출 시 `name_ko`(5인 공통).
    실제 Groq 호출로는 아직 검증 안 함(self-test 는 가짜 LLM).
- **v4.0.6** (핫픽스, 2026-10-04) — **소식 URL 의 `~` 가 `〜` 로 바뀌어 저장되던 것 · 관리 페이지 소식 목록이 긴 URL 로 늘어나던 것**.
  - `xnotice.parse` 가 일본어 시각 표기 통일용 `normalize`(`~`·`～` → `〜`)를 거친 본문에서 URL 을 뽑아, URL 안의 `~` 까지 바뀌었다
    (예: 텍스트 조각 링크 `#:~:text=…` → `#:〜:text=…` — 페이지는 열리지만 그 문장 위치로 가지 않음). 이제 URL · `anchor_a` 는 normalize 전
    원문에서 뽑는다. `anchor_a`(URL 꼬리)는 조각(`#…`)을 빼고 만든다(전엔 조각이 꼬리가 돼 `:〜:text=%E2…` 같은 값이 됐다).
  - 관리 페이지 「소식 · 트윗」 탭 소식 목록: URL 을 `%XX` 를 푼 글자 · 조각/쿼리 뗀 주소 · 48자 말줄임으로 표시(전체 주소는 마우스 올림),
    띄어쓰기 없는 긴 문자열이 칸을 밀지 않게 `overflow-wrap: anywhere`. 저장값은 그대로.
  - 데이터: 이 버그로 깨진 소식 1건(`2100002155935760874`, 09-15 bushiroad 리트윗 — v4 에서는 리트윗이라 올라가지 않는 글)의 `url` · `body_raw` ·
    `body_ko` 의 `#:〜:text=` 를 `#:~:text=` 로, `anchor_a` 를 `5728` 로 고쳤다(data 저장소 `d477b52`). 보관함 포함 다른 건 없음.
- **v4.0.5** (기능 보강, 2026-10-04 — 운영자 요청 2건) — **리포트 팝업 고정 · 소식 본문 번역 저장**.
  - **리포트 팝업**(`monitor_report.py` 템플릿): 점 · 막대를 빗나간 클릭도 **위아래 레인까지 포함해 가장 가까운 팝업 요소**
    (예고 구간 · 전이 점 · 소식/트윗 점 · 업스트림 아이콘 · 명령 점 · 백엔드 상태 막대 · 트리거 막대)의 팝업을 고정한다
    (`tipTargets` · `findNearestTip`, 요소 상자까지 직선 거리 22px · 모바일/터치 44px). 찾을 게 없을 때만 예전처럼 세로선 고정.
    트리거 레인 안은 예전 보정(가장 가까운 트리거 막대, x 거리) 그대로. 고정한 팝업은 **팝업 바깥 클릭**(다른 요소 클릭 포함 —
    전엔 다른 요소 클릭은 무시됐다)까지 유지, 팝업 안 클릭 · 링크는 닫지 않는다. **고정한 요소는 호버 때의 흰 테두리를 유지 + 발광**
    (`.picked`, 트리거 막대는 기존 흰 실선 · 발광). 팝업은 화면 밖으로 나가면 반대쪽으로 뒤집고, 화면보다 크면 안에서 스크롤.
    고정 중 안내 문구 「팝업 바깥을 누르면 닫힙니다」. **팝업을 고정할 때 아래 「원본 이벤트 로그」 표로 페이지를 스크롤하지 않는다**
    (행 반짝임만 — 스크롤하면 고정 팝업이 타임라인에서 떨어져 표 위에 떠 버렸다).
  - **소식 본문 한글 번역 `body_ko`**(계약 H, `docs/SPEC.md` §6-2): 접수 단계 `_prepare_notice` 가 올라가거나 본문이 바뀌는 소식만 번역,
    커밋이 같은 본문일 때 저장. 실패분 · 지난 소식(활성 32 · 보관 78건, 10-04 기준)은 번역 sweep(`enrich.collect`)이 수집 1회에 10건씩
    채운다(활성 먼저). 관리 페이지 소식 수정 창에 「본문 번역」(원문 읽기 전용 · 번역 버튼 · 한글 수정, 비우면 다시 자동 번역).
    리포트 팝업 소식 「한글」 = `body_ko`(없으면 지금처럼 `title_ko`). 수정 창 「번역」 버튼 입력 상한 500 → 1000자.
- **v4.0.4** (기능 보강, 2026-10-04 — 운영자 요청, 리포트 팝업) — **리포트 타임라인 팝업을 자세히**. 예고 구간: `title · start at ·
  YT url · announced at · X url`(구 「video: 제목」), 소식 · 개인 트윗 점: `원문 · 한글 · X url`(구 「mode: updated」). 링크는 클릭으로 고정한
  팝업에서 새 창으로 열린다. 소식은 본문 한글 번역이 없어 원문 = 트윗 원문(`body_raw`), 한글 = 팬 화면 소식 줄의 한글 제목(`title_ko`).
  - 리포트를 **보여줄 때** 예고 · 소식 · 트윗 파일(보관함 포함)과 맞춰 붙인다(`monitor_report.attach_details`) — 지난 날짜에도 적용
    (옛 스냅샷은 이벤트 로그로 그 부분을 다시 만든다). 열쇠: 예고 = 이벤트 item_id, 트윗 = tweet_id 또는 (멤버, 받은 시각),
    소식 = notice_id 또는 시각. 이 버전부터 트윗 · 소식 이벤트에 `tweet_id` · `notice_id` 를 남긴다.
  - 예고에 **출처 트윗 `src_url`** 필드 추가(계약 A′, `docs/SPEC.md`) — 공식 스케줄 · 본인 예고 · URL 확정이 처음 알린 트윗을 남기고,
    announced at 은 그 트윗 ID 의 게시 시각. **이 버전 이전에 생긴 예고는 출처가 없어 X url · announced at 이 「-」**.
  - 예고 팝업 정보가 구간마다 정해진다(구: 그 멤버 줄의 마지막 제목을 모든 구간이 같이 씀).
- **v4.0.3** (핫픽스, 2026-10-04) — **리포트 타임라인 드래그 이동**: 가로 스크롤바가 드래그 중 생겼다 사라지며 깜빡이던 것(스크롤바 숨김 —
  이동은 드래그 · 확대 버튼), 마우스 드래그가 텍스트 선택으로 번져 아래 x축 시각 라벨이 긁힌 것처럼 보이던 것(플롯 영역 선택 막음 ·
  마우스 pointerdown 기본 동작 막음, 클릭 고정은 그대로). 같은 날 데이터 복원: 10-03 아라레 22:00 예고 생성 기록을 monitoring 로그에
  「[복원]」으로 추가(v4.0.2 이전 누락분, data 커밋 f4500885) — 리포트가 06:00~ 대신 13:08~20:34 로 그린다.
- **v4.0.2** (핫픽스, 2026-10-04) — **리포트 타임라인의 「현재 시각까지」 옅은 흰 배경이 배포판에서 안 나옴**. v4a 때 로컬 러너에서만
  켜지게(`monitor_report` `REPORT.runMark` = `V4A_RUNTIME=local`) 만들어 둔 표시라, v4.0 배포판(Cloud Run)에서는 꺼져 있었다.
  배포판에서도 켠다(칠하는 건 여전히 오늘 — 현재 시각이 있는 날 — 만).
  - **같은 버전: 예고 상태 표기 `none` → `out`** — 리포트 상태 표에 현행 용어 `out`(TERMINOLOGY · v4a D7)이 없어 v4 가 남기는 `out` 전이가
    「상태 미상」으로 색 없이 그려질 수 있었다. 「사라짐(out)」 추가, 옛 로그의 `none` 도 같은 이름(범례엔 한 번).
  - **같은 버전: 예고가 생길 때 상태 기록이 없어 리포트가 「06:00 부터」로 채우던 것** — 10-03 아라레 22:00 예고(13:08 공식 스케줄로 생성)가
    리포트에 06:00~20:34 announced 로 보였다. 공식 스케줄 · 본인 예고 · URL 확정 · 수동 예고 경로는 /tick 밖에서 preview.json 을 써서
    생성 전이를 안 남겼고, 리포트는 그날 첫 기록(20:34 announced→out)의 from_state 를 06:00 부터로 거꾸로 채운다(`carried`).
    이 경로들도 `_log_preview_diff`(handlers 와 같은 diff)로 전이를 남긴다 — 새 예고는 from_state=null→announced. **이미 지난 10-03 기록은 그대로**
    (생성 시각이 로그에 없음 — 데이터 커밋으로는 13:08 확인).
- **v4.0.1** (핫픽스, 2026-10-04) — **관리 페이지 로그인 링크가 「로그인 실패」**. 배포판에서 텔레그램 서버가 링크 미리보기를
  만들려고 일회용 로그인 링크를 먼저 열어(User-Agent `TelegramBot (like TwitterBot)`, 00:41 · 00:46 KST 두 번 모두) nonce 가
  소모되고 운영자 클릭이 403 이 됐다. 로컬 시험판은 Tailscale 주소라 텔레그램 서버가 닿지 않아 드러나지 않았다.
  수정: `GET /admin/login` 은 확인 화면만(소모 안 함), 「로그인」 버튼 `POST` 에서 소모 + 세션 발급 · 로그인 링크 DM 의 링크 미리보기 끔.
  `mewtype-telegram-00090-tg5`. 운영 재현 확인(봇 GET 2회 뒤에도 POST 303 · 재사용 403).
- **v4.0** (기능, 2026-10-04 00:37 KST 배포) — **v4a 로컬 시험판을 정식 배포**. 계획 · 진행 기록 `ref/v4a/v4_release_plan.md`.
  1. **계기** — 10-03 배포판(v3.8.10)에서 아라레 휴방 글(공식 일일 스케줄 인용)이 인용문의 미야코 영상 URL 로 작성자를
     게스트로 묶어 가짜 합동 카드를 만들었고(운영자가 `/del` 로 정리), 같은 입력을 받은 v4a 는 합동으로 안 묶고(D28)
     아라레 22:00 예고만 내렸다. main 핫픽스 대신 v4a 를 정식화(운영자 결정).
  2. **처리 로직 = v4a 그대로** — 결정 D1~D34(`ref/v4a/v4a_decisions.md`) · 이벤트 배너 · LLM 판단 반려/재판단/사용자 판단.
     운영 조작은 관리 페이지(`/admin`, 텔레그램 `/admin` 일회용 링크), 텔레그램은 `/status /pause /resume /list /admin` 만.
  3. **연결부(로컬 → Cloud Run)** — 로직은 그대로 두고 v4a 가 `V4A_RUNTIME=local` 일 때만 켜던 지점을 배포판에서도 켰다.
     - 쓰기 서비스 `/write` 가 `apply.handle`(콘텐츠 반영 + v4 전용 작업 `yt_notif` · `reconcile` 등)을 부른다. 접수 서비스는
       결과가 필요한 쓰기를 `/write` 동기 호출(v3 와 같은 전송, 429/503 백오프), 결과가 필요 없는 작업은 Cloud Tasks 로
       `/write` 에 적재(5번째 시도에서 유실 큐 + DM 후 중단). 큐 비동기화(설계 §12-3)는 v4.0 범위 밖.
     - 접수 서비스에 Cloud Tasks 설정 · 권한 추가 — 즉시 확인(`/wake`) 예약이 처음으로 동작(v3 의 「YouTube 알림 즉시 확인 불발」 해소),
       예고 삭제 시 그 영상의 예약된 확인을 Cloud Tasks 에서 지운다.
     - 운영 상태 = 데이터 저장소 **`ops` 브랜치**(control · admin_state · LLM 판단 기록 · 그룹 대기 · 프리미어 기록 · 작업 이력 · 로그인 nonce).
     - 관리 페이지는 접수 서비스가 서빙(ProxyFix — HTTPS 세션 쿠키 `Secure`). 작업 탭은 Cloud Tasks 예약 · 이벤트 로그 · LLM 판단 기록으로
       (경로 재생 흐름 기록 `flowtrace` 는 로컬 전용 유지).
     - 원문 보존(D19) = `monitoring` 브랜치 `raw/YYYY-MM-DD.jsonl`(KST 06:00 경계, 하루 한 파일).
  4. **배포 중 발견 · 수정** — 스테이징에서 같은 인용 휴방 글이 **이미 끝난 미야코 방송을 upcoming 카드로 되살리는** 문제 재현 →
     `actual_end` 있는 영상은 URL 확정 예고에 올리지 않음(`_maybe_url_confirmed_schedule`).
  5. **데이터 이관** — `ops` 브랜치 신설(data 의 control.json · admin_state.json 에서 시작), 운영 `data` 에 `banners.json`(로컬 시험판 1건).
     리포트 기록은 같은 `monitoring` 브랜치를 그대로 쓴다(09-09~ 유지). 배포 사이 알림 1건(게임 계정 생일 글)은 로컬 시험판과 대조해 누락 없음.
  6. **배포** — 서비스 이름 · URL 그대로(폰 · webhook · Scheduler 변경 없음). `mewtype-backend-00124-wj5` · `mewtype-telegram-00089-q2d`.
     롤백 기준 `mewtype-backend-00122-4qx` · `mewtype-telegram-00088-mn7`. 스테이징 `STAGE=1`(`deploy/env.stage.sh`).

- **v3.9** (기능, 2026-09-25 배포) — **트윗 유실 방어 4겹**. 2026-09-24 19:50 KST 버스트에서
  미야코 2건·리츠 1건·공식 릴레이 1건이 영구 유실된 사고 대응.
  1. **원인 규명** — 모니터 이벤트 로그와 Cloud Run 로그를 대조해 **두 고장이 동시에** 터진 것을 확인.
     ① `mewtype-backend` 가 `--max-instances=1` 이라 처리 중일 때 Cloud Run 이 초과 요청을
     **버퍼링하지 않고 429 로 거절**(`The request was aborted because there was no available instance`)
     하는데 `writeclient.call_write` 에 재시도가 없어 그대로 버려졌다(미야코 2건·릴레이 1건).
     ② 직렬화 창구 밖에서 제어 채널(인스턴스 최대 20)이 직접 커밋하는 **모니터 로그가 `data` 브랜치
     HEAD 를 흔들어** 백엔드의 `tweets.json` PUT 을 409 로 밀어냈다(리츠 1건). GitHub Contents API 의
     PUT 은 파일이 아니라 **브랜치 HEAD 단위로 충돌**하기 때문. `data` 최근 100커밋 중 **65개가
     모니터 로그**였다(데이터 쓰기 전부를 합친 34개의 약 2배).
     `writers.py` 의 "Cloud Run 이 초과 요청을 자체 버퍼링 — 별도 큐 프로덕트 불필요" 주석이 실제와
     **반대**였던 것이 핵심이며, `deploy/scheduler.sh` 는 이미 "429 가능 → 재시도"를 알고
     `--max-retry-attempts=3` 을 걸어둔 상태였다(같은 대응이 `/write` 경로에만 빠져 있었다).
  2. **방어 1 — 429 백오프 재시도** (`writeclient.py`) — `resp.status_code in (429, 503)` **일 때만**
     지수 백오프 재시도(1.5→3→6→12→20초 + 지터, 총 45초). 실측 경합 구간 30초를 덮는 값으로 잡았다.
     429 는 요청이 컨테이너에 **닿기 전** 거절이라 재시도해도 중복 커밋이 없다. 반대로 네트워크 예외는
     서버가 이미 처리 중일 수 있어 **재시도하지 않는다**(중복 커밋 방지, 기존 동작 유지).
     대기/완료 DM 짝 로직(2초 타이머)은 그대로 — 상태 판정·DM·return 을 `finally: timer.cancel()`
     **뒤에** 두는 원본 구조를 유지해야 완료 DM 누락 레이스가 안 생긴다.
  3. **방어 2 — 409 재시도 강화** (`telegram_app._commit_personal_tweet`, `monitor_log.log_events`) —
     둘 다 "백오프 없이 즉시 2회"라 경합에 구조적으로 취약했다(리츠 건이 이 경로). **5회 +
     0.5→1→2→4초 백오프 + 지터 300ms**. 재시도마다 반드시 **다시 읽어 머지**한다(낡은 payload 를
     새 sha 로 재-PUT 하면 남의 커밋을 조용히 덮어쓴다 — `gh_store.ConflictError` docstring 참고).
  4. **방어 3 — `monitoring` 브랜치 분리** (`monitor_log.py`, `monitor_report.py`, `app.py`,
     `config.py`, `deploy/*.sh`, `src/frontend/monitor.html`) — 이벤트 로그·
     `latest.html`·유실 큐를 `data` 가 아닌 전용 브랜치에 쓴다. 충돌 단위가 브랜치이므로
     **구조적으로 경합이 불가능**해진다. `monitor_log._monitor_gh(gh)` 가 넘겨받은 `GitHubStore` 의
     브랜치만 바꾼 복제본을 돌려주는 방식이라 **`log_event` 호출부 49곳(handlers 11 + telegram_app 38)은
     한 줄도 안 고쳤다**. env `MONITOR_BRANCH`(기본 `monitoring`). 브랜치는 `data` 에서 **분기**해
     만들어 기존 `monitoring/events-*.jsonl` 이 히스토리째 승계되므로 `/monitor --monthly|--yearly`
     의 과거 조회가 그대로 동작한다(이관 스크립트 없음).
  5. **방어 4 — 유실 원문 보존 + 재투입** (`telegram_app._dm_lost_raw`, `monitor_log.push_lost`,
     `/ingest --retroactive`) — 종전에는 실패 시 에러 메시지만 DM 으로 가고 **원문이 사라져 수동
     재투입조차 불가능**했다. 이제 유실 확정 4지점(`/write` 호출 예외 · 백엔드가 `mode:"error"` 반환 ·
     auto notice 실패 · `/ingest` 라우트 예외)에서 원문을 **DM 전량 회신** + **`monitoring/lost_queue.json`
     적재**(최대 50건, 오래된 것부터 제거)를 함께 한다. 유실은 쓰기가 막혀서 생기는데 그 기록을 또
     막힌 곳에 쓰면 같이 실패하므로 **반드시 monitoring 브랜치**여야 한다. 큐 항목에 `tag`(트윗 태그)를
     보관해 재투입 때 vxtwitter 원문·미디어를 복원한다. DM 분할은 텔레그램 4096 제한이 **UTF-16 코드
     유닛** 기준이고 이모지가 2유닛·`html.escape` 가 길이를 늘리므로, 조립된 **최종 메시지 길이를 재서**
     초과하면 더 쪼갠다(실측 최대 2581유닛). `/ingest --retroactive` 는 큐를 **한 건씩 순차** 재투입
     (동시 발사가 애초 유실 원인) — `kind` 별 분기, 개별 try/except, **성공한 항목만 큐에서 제거**.
  6. **같이 고친 버그** — (a) `app.py _monitor()` 에서 함수 내 `from .gh_store import GitHubStore` 가
     그 이름을 함수 전체의 지역 변수로 만들어, 함수 앞부분의 `gh = GitHubStore(...)` 가
     `UnboundLocalError` 로 죽던 문제. **self-test 는 못 잡았고 배포 후 `/monitor` 실동작 검증에서
     발견**했다(모든 백엔드 모듈을 AST 로 훑어 같은 섀도잉이 더 없는지 확인 완료).
     (b) `monitor_report` self-test 가 기대값을 벽시계 날짜로 만들어 **00:00~05:59 KST 에 항상 실패**하던
     기존 버그 — `build_report` 는 `bucket_date_kst`(06:00 경계)를 쓰므로 테스트도 같은 기준으로 수정
     (프로덕션 동작은 그대로).
  7. **검증** — 관련 모듈 self-test 10개 통과. 배포 후 `mewtype-light` 수동 트리거로 무변화 tick 이
     로그를 안 남기는 정상 동작 확인, `mewtype-monitor` 수동 트리거로 `data: monitor latest` 커밋이
     **`monitoring` 브랜치에만** 생기고 `data` 브랜치는 그대로인 것 확인, 프론트가 보는
     `raw.githubusercontent.com/.../monitoring/monitoring/latest.html` HTTP 200 확인.
     **미확인**: 실제 버스트 재현은 불가 — 다음 버스트에서 429/409 재시도 로그가 실제로 찍히는지
     관찰 필요.
- **v3.8.10** (핫픽스, 2026-09-25) — **같은 방송 판정 시각 창 ±4h → ±45분** (두 상수 모두).
  1. **사고** — 09-25 12:30 KST 공식 일일 스케줄 트윗(`22:30～ 仲町あられ` / `23:00～ 千石ユノ`)이 정상
     파싱(2건)됐지만 유노만 반영되고 아라레는 사라졌다. 14:36 수동 `/ingest` 도 동일.
  2. **원인** — 그룹 공식 채널 방송은 `channel_key=channel_order[0]`(=`arale`) + `collab_with`=나머지 4인으로
     저장된다(v3.1.4). `preview.match_item` 은 `channel_key` 만 비교하고 `collab_with` 는 안 보므로,
     아라레 22:30 예고가 같은 `channel_key` 의 그룹 DAY2(19:30, `video_id` 有)와 **±4h 시각 근접**으로
     "같은 방송" 판정됐다. `video_id`·`url` 조건은 둘 다 false(예고엔 채널 URL 뿐). 매칭 항목이 상위
     티어라 `xrelay.merge_announced` 는 보조 필드만 채우고 예고 시각을 버렸다(로그는 `mode: added`).
     유노는 그룹 항목의 `channel_key` 가 아니라 비교 대상에서 빠져 정상 추가.
  3. **수정** — `preview.match_item` 기본 `superscede_sec` 와 `preview_build.SCHEDULED_SUPERSEDE_SEC` 를 둘 다
     45분으로. 후자를 그대로 두면 `match_item` 이 받아준 예고를 다음 tick 의 2-b(자리표시 supersede)가
     같은 이유로 archive 없이 다시 지운다(현재 데이터로 재현 확인).
  4. **45분 근거** (09-01~09-25 종료 라이브 47건, YouTube API `actualStartTime`/`actualEndTime`) — 같은
     채널 종료→다음 시작 최소 6.7h(리츠 09-09 00:17→07:00), 라이브 길이 최단 14.6분·중앙값 약 96분·
     최장 208분. 같은 채널 4h 안 재시작 사례 0건(삭제·비공개 영상은 조사 불가).
  5. **부작용(수용)** — 실물 영상 예정 시각이 예고와 45분 넘게 다르면 자리표시가 `expires_at`(예고+3h)까지
     카드 2장으로 남는다. 같은 방송 시각 변경을 45분 넘게 재공지하면 갱신 대신 새 항목이 생긴다.
  6. self-test — `preview` Test 4b(30분 차 매칭 / 3h 차 미매칭), `preview_build` Test 6b(그룹 19:30 + 아라레
     22:30 announced 가 tick 후에도 유지 — 상수를 4h 로 되돌리면 실패). 미변경: `merge_member_live` ±3h,
     v1 `collector/reconcile.py` 4h.
- **v3.8.9a** (v3.8.9 의 후속 패치 — 웹 monitor UI·과거 소급)
  1. **모바일 전체 추이 가로 스크롤 제거** — 잔디+주간 막대를 한 줄에 그리면 약 490px 라 폰에서 가로 스크롤이
     생겼다. 640px 이하에선 잔디 칸 크기를 화면 폭에 맞추고(390px 폭 실측: 262px/영역 291px), "📊 주간요약 보기"
     버튼(타임라인 "요약 보기"와 같은 모양·모바일 전용)으로 잔디 ↔ 주차별 막대(주 날짜 범위 라벨)를 토글. 선택은
     60초 자가갱신·월 탭 전환 뒤에도 유지. PC 는 그대로.
  2. **데이터 0건인 월 탭 비활성** — 요약/상세 어디에도 그 달 날짜가 없으면 disabled(보고 있는 달은 예외).
  3. **업스트림 감지 아이콘 = 메인 화면 preview 네임플레이트의 X·YouTube 아이콘**(`render.js` `X_ICON_D`·
     `YT_ICON_D` 그대로, 13px, 밝은 글자색)을 결과색(정상 초록/에러 빨강) **둥근 네모 테두리**(20px) 안에 —
     결과색 채움은 없앴다(사용자 결정). 네모 안쪽은 타임라인 바탕색(`--panel`)으로 채운다 — 투명이면 먼저 깔린 트리거
     세로선·행 가로선이 네모 안으로 비쳐 선이 아이콘 위에 올라간 것처럼 보였다(그리기 순서는 원래 선이 먼저).
  3-1. **트리거 우측 요약** — `트리거 N건 (실패 M)` 한 줄 → 백엔드 상태 요약과 같은 줄 스타일 두 줄:
     `[초록 네모] 정상 n건` / `[빨강 네모] 실패 m건`(실패 0건이어도 표시, 호버 시 전체 건수). 기준선 위(막대 쪽)에 배치.
  3-2. **소식·개인 트윗 우측 요약 막대에 `N건` 라벨** — 이 막대는 누적이 아니라 그날 전체 건수 단색 막대(초록).
     패널 폭은 그대로 두고 막대 최대 길이에서 라벨 자리(46px)를 빼 가장 긴 막대+라벨도 패널 안에(0건은 흐린 `0건`만).
     모바일("요약 보기")은 패널 폭을 행 라벨 옆 남은 폭에 맞춤 — 고정 234px 라 390px 폰에서 10px 가로 넘침이 원래
     있었다(라벨 64 + 패널 235 > 289). 실측: PC 텍스트 끝 196/234px, 모바일 185/223px, 넘침 0.
  3-3. **타임라인 시간 틱 세로 그리드선(`.tl-hour`) 제거** — 시간 라벨만 남김(트리거 위치 점선 가이드는 유지).
  4. **과거 소급** (`monitor_report._derive_upstream` / `_derive_cmd`) — 실제 기록이 없던 시각(그날 첫 실제 기록 이전)의
     알림·명령을 기존 로그에서 복원해 같은 행에 그리고 팝업·표에 "(이전 로그에서 복원)" 표시:
     - 업스트림: `/ingest` 한 요청이 남기는 기록 규칙대로 — 개인 트윗은 (ts, 멤버) 하나 = 1건(부가 기록 포함), 공식은
       최종 relay 1줄(`mode: …`) = 1건(같은 초 소식은 거기 붙임), `mode: yt-member-live` = YouTube 1건. 같은 초에 여러
       알림이 몰리는 실례(2026-09-20 01:29:53Z, 멤버 4명 + 공식)가 있어 "같은 ts = 한 요청"으로는 묶지 않는다.
     - 운영자 명령: `/pause`·`/resume`(ops), `/del`·`/edit` 로 생긴 preview 기록, 수동 `/ingest`(via=ops). 응답 DM 은 기록이
       없어 비움.
     - 생략(복원 불가): via 없는 옛 소식(자동/수동 구분 불가), `[백필]` 기록(사후 복원, 실제 알림 아님), 로그를 안 남긴
       요청(무시·ECHO·조회성 명령).
     트리거 📥·잔디 숫자도 이 업스트림 건수 기준(복원 못 한 건 세지 않음).
  5. **실시간 기록 이전 날짜** — 2026-09-09~09-14 로그는 전부 `[백필]`(실시간 모니터링은 09-15 부터). 트리거 수를
     알 수 없어 잔디에 숫자 대신 `?`, 툴팁 "실시간 기록 이전(사후 복원 기록만)"(`backfillOnly` / 요약
     `{backfill_only:true}`). v3.8.9 로 보면 이 날들이 2~58건으로 보였는데 전부 백필 기록을 센 값이었다.
  6. **검증** — self-test(복원 규칙: 같은 초 분리·부가/백필 제외·실제 기록 이후 미복원) 통과, 공개 data 저장소 실데이터로
     복원 결과 확인(9/20 알림 51건·YouTube 1건, 9/22 30건·명령 1건), 390px 폭 iframe 에서 잔디/주간요약 토글·가로 스크롤
     없음, PC 에서 아이콘·복원 팝업 확인.
  7. **배포 순서 주의** — 모니터링 스냅샷은 한 번 찍으면 다시 안 만든다(`run_daily` 는 요약에 없는 날짜만). 첫 06:10
     실행 전에 이 버전을 배포해야 과거 날짜 스냅샷에 복원분·`backfillOnly` 가 들어간다.
  8. **과거 모니터링 스냅샷 수동 백필 (2026-09-23 15:24 KST)** — 06:10 첫 실행을 기다리면 그때까지 웹 monitor 에
     지난 날짜가 전혀 안 보여서(summary.json 없음 → 잔디에 오늘만), 배포된 것과 같은 `monitor_snapshot.run_daily` 를
     로컬에서 운영 비밀값(Secret Manager, 출력 안 함)으로 2회 실행해 채웠다. 스케줄러 잡을 수동 실행하지 않은 이유:
     `monitor_auto` 가 켜져 있어 실행마다 멤버 현황 DM 이 나간다. 결과: 이벤트 로그가 있는 09-09~09-22 14일 전부
     스냅샷(09-09~09-14 는 `backfill_only`), `backfill_complete: true`. 로그 파일이 없는 날짜는 만들지 않았다.
     `monitoring/latest.html`(웹 monitor 폴백)은 다음 06:10 실행 때 갱신된다.
- **v3.8.9** (핫픽스) — 웹 monitor(버전태그 이스터에그)를 **전 기간 리포트**로 전환하고, KST 06:10 자동 실행을
  "HTML 리포트 DM" → "전일 모니터링 스냅샷 + 멤버 현황 텍스트 DM"으로 바꿈. 이스터에그로 언제든 볼 수 있어 일간 HTML DM 이
  불필요해졌고, 월간/연간도 페이지 안 잔디로 흡수.
  1. **모니터링 스냅샷** (`monitor_snapshot.py` 신규, `app.py` `_monitor()`, 용어집 등재) — 지난 날짜 이벤트 로그는 06:00 경계 뒤로 더
     안 늘어나므로 하루가 끝나면 한 번 계산해 `monitoring/days/YYYY-MM-DD.json` 에 굳히고, 잔디용 요약을
     `monitoring/summary.json` 에 쌓는다. **monitor_auto 와 무관하게 매일** 찍힌다(`/monitor --off` 는 DM 만 끔).
     최초 실행은 `monitoring/` 의 기존 `events-*.jsonl` 로 과거 날짜를 백필(로그 파일이 있는 날만, 실행당 10일 —
     실데이터 기준 2026-09-09~ 이라 첫 실행 뒤 한 번 더 돌아야 다 채워짐), 이후엔 스케줄러 누락분만 메운다.
  2. **추측 금지** (`monitor_report.py`) — healthchecks.io 다운 구간·Vercel 수치 조회 실패/키 없음을 예전엔
     `[]`/`0` 으로 채워 조회 여부가 데이터에 안 남았다. 이제 `None` 으로 저장·전달한다. 표시: Vercel 은
     `? / 100 확인 불가`. 백엔드 상태는 **기존 합의대로 정상으로 그린다**(healthchecks.io 를 날짜마다 몰아 부르지
     않기 위한 근사 — v3.5 설계·v3.8.5 연간 리포트) — 막대 툴팁에만 "미조회 — 다운 없음으로 간주"를 밝힌다.
     그날 이벤트 로그 파일이 없으면 `hasLog:false` / 요약 `{no_log:true}` — 잔디는 숫자 대신 `?`(0건인지 기록
     누락인지 구분 불가).
  3. **웹 monitor 전 기간화** (`telegram_app.py`, 템플릿 JS) — `/monitor-live(.json)` 은 오늘 상세 + 전 기간 요약
     (잔디 제목 "전체 추이", 연도 2개 이상이면 연도 탭). 지난 날짜 칸을 누르면 `/monitor-live/day.json` 으로 그날만
     불러온다(스냅샷 없으면 이벤트 로그에서 즉석 계산, 페이지 상단에 출처 표시). 60초 자가갱신은 여전히 오늘치만
     다시 계산 — 지난 날짜 파일을 반복해서 읽지 않는다. `latest.html` 폴백도 같은 형식(전날 상세 + 잔디).
  4. **DM** — 전일 "오늘의 멤버 현황"(멤버별 트윗 ✓/✕ · 라이브 구간 · 소식 등록 성공/실패) 텍스트만. 하루 경계를
     넘긴 라이브는 `익일 06:00 넘어서까지`, 06:00 이전부터 이어진 라이브는 `06:00 이전부터`로 표기(경계에서
     끝/시작했다고 단정하지 않음 — 선행 세그먼트에 `carried` 표시 추가).
  5. **버그 수정: 자정 넘긴 라이브 시간** — 멤버 현황의 라이브 구간이 `23:33 ~ 01:15` 를 `0분`·"익일" 없이
     표시하던 것(`hmToMin` 이 실제 시각을 06:00 기준으로 안 바꿈)을 `minutesOf` 기준으로 고침(실데이터 2026-09-22
     아라레 방송 → `23:33 ~ 익일 01:15 (102분)`).
  6. **Vercel 한도 수치 = Vercel REST API 실제 배포 시도 수** (`monitor_report._vercel_deploys`) — v3.8.8 까지는
     GitHub `main` 커밋 수로 근사했다(`push_monitor.fetch_commits`). push 1회에 커밋이 여러 개면 부풀고, 다른
     브랜치 preview·실패 배포는 못 셌다 — 2026-09-22 실측 커밋 16 / 실제 `main` push 7 / Vercel 배포 시도 18
     (production 7 · preview 11 · ERROR 2). 이제 `/v6/deployments` 를 그날 06:00~익일 06:00 KST 로 조회해
     `vercelDeploys = {total, production, preview, error}` 로 저장(구 `vercelPush` 숫자 필드 대체), EXT 탭은
     "배포 시도 N / 100"(타일 툴팁에 내역). Hobby 한도엔 브랜치·성공 여부 무관하게 다 잡히므로 total 기준.
     토큰 = 새 Secret `VERCEL_TOKEN`(두 서비스, Secret 있을 때만 마운트 — `deploy.sh`·`deploy_telegram.sh`·
     `setup.sh`). 프로젝트/팀 ID 는 비밀값 아니라 코드 상수. API 한도 실측 약 1분당 1,000회(응답 헤더) —
     웹 monitor 60초 갱신 1회는 무시 가능. `push_monitor.py` 는 이제 어디서도 안 쓰인다(삭제 후보, 이번엔 유지).
     GCP Secret Manager 에 `VERCEL_TOKEN` 등록 완료(2026-09-23, 저장값으로 조회 검증) — 두 서비스는 다음 배포부터 연결.
     EXT 패널 설명문도 "push 카운트" → "Vercel API 실제 배포 시도 수"로 교체.
  6-1. **타임라인 "💬 운영자 명령" 행** (트리거와 백엔드 상태 사이) — 제어 채널(텔레그램 DM)로 온 요청 1건 = 점 1개.
     그전엔 `/pause`·`/resume` 만 트리거 레인(🎛️)에 찍히고 나머지 명령(`/list /del /edit /ingest /monitor` …)은
     기록 자체가 없었다. `telegram_app` 웹훅의 모든 반환이 지나는 `_done()` 에서 `flow="cmd"` 이벤트 1줄
     (`who`=명령어, `detail`=명령 원문 120자, `reply`=마지막 응답 DM 첫 줄 100자). 점 색/팝업의 결과는 **응답 DM
     문구로 판정한 근사**(핸들러가 결과를 반환하지 않고 DM 으로만 알려서): 처리 중 예외·⚠️/❌ 응답 = 에러,
     "사용법" 안내·안전망(응답 누락) = 부분 실패, 그 외 정상. 이벤트 로그는 공개 data 저장소라 `/` 로 시작하지 않는
     후속 입력(y/N·마법사 답·원문 붙여넣기)은 12자 이하 한 줄만 그대로, 나머지는 글자 수만 남긴다. 명령 원문·응답
     요약은 툴팁/표에 escape 해서 넣는다. 트리거 수(잔디)엔 안 넣음. `/pause`·`/resume` 은 기존 🎛️ 트리거와 이 행
     양쪽에 찍힌다(백엔드 동작 트리거 vs 명령 요청 — 역할이 달라 유지). 로그 기록 실패는 웹훅 응답에 영향 없음.
     트리거 행은 막대가 기준선에서 위로만 자라 기준선 아래 절반이 늘 비어 있었는데, 기준선을 행 높이의 80% 지점으로
     내리고(`baseFrac`) 행 높이를 96→60(좁은 화면 88→56)으로 줄여 그 빈 공간에 이 행을 넣었다(막대 최대 높이 영역은 동일).
  6-3. **"📣 X 예고 릴레이" 행 → "🛰️ 업스트림 감지" 행** (운영자 명령 아래, 백엔드 상태 바로 위) — relay 행은
     preview·소식·개인 트윗과 역할이 겹쳐 주는 정보가 애매했다. 이제 업스트림(`POST /ingest`) 알림 1건 = 점 1개
     (`flow="upstream"`, `source` x|yt): X 알림은 X 로고, YouTube 알림은 ▶ 로고, 색 = 수신 처리 결과(빈 본문·처리 중
     예외 = 에러, 무시·일시정지 = 정상 수신). 팝업 = 발신자(`android.title`)·보낸 갈래(공식 스케줄 N건·개인 트윗·회원 방송
     시작·유튜브 TUNEIN 등). **콘텐츠가 어떻게 바뀌었는지는 담지 않는다**(요청 단위 묶음·preview 변화 추적은 범위 밖,
     사용자 합의) — 같은 시각의 preview·소식·개인 트윗 행을 함께 본다. 구현: `/ingest` 라우트를 `_ingest_impl` 로
     감싸 응답 본문에서 갈래를 읽어 기록(핸들러 무변경, 403 은 기록 안 함, 기록 실패는 응답 무영향). relay 파싱
     결과는 타임라인 행에선 빠지고 이벤트 표엔 남는다. 🎯 트리거의 📥 도 업스트림 이벤트 기준으로 — 그전엔
     relay·notice·tweet 로그에서 역산해 운영자 수동 `/ingest`(via=ops)까지 인입으로 셌다. 업스트림 기록이 없는
     옛 날짜는 역산을 유지하되 via=ops 는 제외(잔디 숫자도 같은 정의, `day_trigger_count`).
  6-2. **EXT YouTube quota 그래프에 일일 한도(10,000) 빨간 점선** — 한도선이 항상 보이도록 y 축 상한을
     max(누적, 10,000)×1.08 로(평소 누적은 수백 units 라 곡선이 바닥에 붙어 보이는 게 실제 비율).
  7. **잔디 주간 막대 색** — 초록(OK) → 잔디 칸과 같은 청록(hsl 175) 계통, 이 달 주간 합계 최대값 대비 명도.
  8. **검증** — `monitor_report`·`monitor_snapshot`(신규)·`gh_store`·`telegram_app` self-test 통과.
     `_vercel_deploys` 실토큰 조회: 9/22 = 18(같은 API 로 먼저 뽑아 건별로 본 배포 목록 18건과 일치 — Vercel 대시보드와는 직접 대조 안 함), 9/21 = 6, 9/13(사고일) = 75,
     잘못된 토큰 → None(확인 불가). 공개 data
     저장소 실데이터를 읽기 전용으로 쓰고 쓰기는 메모리에만 받는 로컬 서버로 `run_daily` 백필(10일)·DM 텍스트·
     `/monitor-live`·`day.json`(스냅샷/즉석 계산 양쪽)·`latest.html` 폴백을 브라우저에서 직접 확인. Flask 테스트
     클라이언트로 `/monitor` 라우트를 monitor_auto on/off 로 돌려 스냅샷은 둘 다, DM 은 on 일 때만 나가는 것 확인.
     **미확인**: 실 healthchecks 키로 과거 날짜 flips 가 얼마나 거슬러 조회되는지(보관 기간) — 조회 실패면
     "확인 불가"로 남을 뿐 틀린 값은 안 들어감. 배포 후 첫 06:10 실행 결과 확인 필요.- **v3.8.8** (핫픽스) — 웹 monitor(`/monitor-live`)에서 타임라인을 클릭해 팝업을 고정(pin)하면
  60초 self-refresh 자체가 통째로 건너뛰어져, 오늘의 멤버 현황·우측 요약·표 등 타임라인과 무관한
  패널까지 같이 멎어 보이던 문제 수정. 사용자가 실배포판을 버전태그 이스터에그로 열어보다가
  발견("타임플롯 우측 요약이나 오늘의 멤버 현황이 업데이트 안되는 것 같다").
  1. **원인** (`monitor_report.py`) — self-refresh `setInterval`이 `if (... || isPinned()) return;`로
     tick 자체를 건너뛰었다. `isPinned()`는 타임라인 아무 곳이나 한 번 클릭하면 true가 되므로(팝업/
     흰 실선을 고정해서 찬찬히 보라는 의도), 그 순간부터 고정 해제 전까지 `loadDay()`가 아예 안 불려
     페이지 전체가 멈춰 보였다.
  2. **수정** — `loadDay(dateStr, opts)`에 `skipTimeline` 옵션 추가. self-refresh tick은 고정 여부와
     무관하게 항상 `REPORT`를 새로 받아 `loadDay(currentDate, { skipTimeline: isPinned() })`를 호출 —
     고정 중엔 `renderTimeline()`(SVG를 `innerHTML=""`로 통째로 새로 그려 고정해둔 팝업 위치가
     어긋나는 원인)만 건너뛰고, `renderStats()`/`renderRightPanel()`/`renderTable()`/`renderGrass()`
     등 나머지는 계속 최신화. 타임라인 그림 자체는 고정 해제할 때까지 그 시점 스냅샷으로 유지.
  3. **검증** — `python -m src.backend.monitor_report` 정상 실행(기존에도 있던 날짜 의존 assert
     실패 1건은 이 변경과 무관 — 변경 전 커밋으로 stash 대조해 동일 재현 확인). `render_html()`을
     최소 REPORT로 직접 호출해 HTML 생성 확인 후 내장 `<script>`를 `node --check`로 문법 검증.
     **미확인**: 브라우저 확장 미연결로 실제 클릭→고정→60초 대기→갱신 흐름은 직접 못 봄 — 배포 후
     실물 확인 필요.
- **v3.8.5** (핫픽스, v3.8.4 후속) - `/monitor --full` → `--monthly`로 개명 + `--yearly`
  (연간보고서) 신규 + 자동 실행(KST 06:00) 월간/연간 자동 대체.
  1. **개명(`monitor_report.py`, `telegram_app.py`)** - `--full`은 "이번 달 전체"라는 의미가
     이름에서 드러나지 않아 `--monthly`로 바꿨다(하위호환 없음 - 명시적 개명 요청). 내부
     `build_report(full=..., ...)`/`REPORT.full`/`REPORT.month`도 각각 `monthly`/`REPORT.
     monthly`/`REPORT.dates`로 맞춰 바꿨다(프론트 JS 포함).
  2. **`--yearly` 신규** (`_year_dates`, `build_report(yearly=True)`) - 올해(또는 `date_kst`가
     속한 해) 1월 1일~해당 날짜 전부를 "연간 추이" 그리드(월간의 잔디 그리드와 같은 구조,
     최대 366칸)로 담는다. 날짜당 healthchecks.io/Vercel 조회까지 366번 부르면 부하가 커
     `_build_day(fetch_external=False)`를 추가해 `date_kst`로 지정한 날짜 외엔 그 두 외부
     API를 건너뛴다(잔디 색은 이벤트 로그만으로 계산되므로 영향 없음 - 다른 날짜를 클릭해
     열면 그 날의 downRanges/vercelPush만 비어 보이는 게 알려진 한계).
  3. **자동 실행 월간/연간 대체** (`app.py` `_monitor()`) - 기존엔 매일 KST 06:10에 전일자
     하루치만 보냈다. 이제 그날이 **매월 1일**이면 하루치 대신 **전월** `--monthly`(anchor를
     전날=전월 마지막 날로 줘서 `_month_dates`가 그 달 전체를 계산), **1월 1일**이면 하루치
     대신 **전년** `--yearly`(anchor를 `전년-12-31`로 줘서 `_year_dates`가 그 해 전체를
     계산)를 대신 보낸다. DM 캡션에 `(월간)`/`(연간)`/`(일간)` 라벨을 붙여 구분.
  4. **타임아웃 상향** (`Dockerfile`, `deploy/deploy_telegram.sh`) - 자동 `/monitor`가 붙는
     백엔드(`mewtype-scheduler`) gunicorn `--timeout`을 120→300s로, 수동 `/monitor --yearly`
     명령을 받는 `mewtype-telegram`은 60→240s로 올렸다 - 날짜당 GitHub 읽기가 최대 366회로
     늘어 기존 값으로는 리포트 생성 도중 워커가 죽을 위험이 있어서(기존 `--monthly`도 최대
     31회라 60s에 근접하던 걸 이번에 같이 여유를 뒀다).
  5. **첨부 파일명** (`monitor_report.report_filename`) - 텔레그램 DM 첨부 파일명이 항상
     `monitor.html`로 고정이라 여러 건을 받으면 구분이 안 됐다. `monitor_YYYYMMDD.html`
     (daily) / `monitor_YYYYMM.html`(monthly) / `monitor_YYYY.html`(yearly)로 기간에 맞는
     자릿수만 남기도록 바꿨다. `run()`이 `{"html","date","events","filename"}`을 반환하도록
     확장(`telegram_app._handle_monitor`/`app.py _monitor()` 둘 다 이 filename으로 전송).
     `monitoring/latest.html`(내부 커밋 경로)·프론트 `monitor.html`(이스터에그 정적 페이지,
     `src/frontend/monitor.html`)은 별개라 안 건드림.
  6. **검증** - `python -m src.backend.monitor_report`(`_year_dates`/`build_report(yearly=True)`/
     `_build_day(fetch_external=False)`/`report_filename` 신규 케이스 포함)·`telegram_app`
     self-test 전부 통과. `bash -n deploy/deploy_telegram.sh`·`deploy/deploy.sh` 문법 확인.
     날짜/네트워크를 동결·모킹한 스크립트로 `/monitor`(무인자)·`--monthly`·`--yearly`·특정
     날짜·`--auto`/`--off`·잘못된 인자를 `telegram_app._handle_monitor`에 직접 통과시켜
     `monitor_report.run`에 넘어가는 kwargs·DM 캡션·첨부 파일명을 실측 확인, `app.py
     _monitor()`도 평일/매월1일/1월1일 세 날짜를 얼려 같은 방식으로 확인(모두 기대값과
     일치: 매월1일→전월 `--monthly`, 1월1일→전년 `--yearly`, 나머지→일간). 실배포 후 확인
     필요: 1월 1일/매월 1일 실제 자동 발사(다음 기회는 2026-10-01), `--yearly` 실측 소요 시간.
- **v3.8.4** (핫픽스) - 유튜브 앱 푸시(30분전·라이브 시작)가 `/ingest`에서 조용히 무시되던 문제 수정 +
  DM 가독성 + `/monitor` 타임라인 버그 2건. 2026-09-22 09:33 千石ユノ TUNEIN(30분전) 알림에 처리
  DM 이 안 왔고, 09:40 정기 tick 이 대신 주운 것이 계기.
  1. **원인** - `_handle_yt_relay`(`source=yt` 중계)가 `ytnotif.parse_member_live_relay` 한 함수만
     썼고, 이건 회원전용 라이브 시작(`SPONSORSHIPS_LIVESTREAM_START`) kind 만 처리한다. TUNEIN(30분
     전)·REMINDER·SUBSCRIPTION_LIVESTREAM_START(일반 채널 시작) 는 전부 `parsed is None` →
     `{"ok": True, "ignored": True}` 로 버려졌다 - DM 도, preview.json 반영도, 예약도 없이. 결과만
     10분 간격 `mewtype-light` tick 이 뒤늦게 주워담아 "이유 없이 늦게 반영"된 것처럼 보였다.
  2. **수정(1·2)** - `ytnotif.parse_public_live_relay`(신규): TUNEIN/REMINDER/SUBSCRIPTION_
     LIVESTREAM_START 를 폰이 이미 보내오던 폼(`source=yt&video_id&title&kind&tag`, 폰 쪽 변경
     없음)에서 파싱. `video_id` 가 실제 11자 ID 면(공개 채널 - 실측상 전부 해당) 새 GitHub 쓰기 없이
     `_enqueue_wake_now(video_id, now)` 하나만 호출 - 승격(announced/upcoming 자동 판정, live_state
     가 이미 live 면 곧장 live)·DM·모니터로그·다음 wake 예약은 기존 `/wake`(`handlers._run`) 파이프
     라인이 그대로 처리한다(새 병합 로직 없음). `video_id="default"`(회원전용 추정, 미확인 포맷)면
     TUNEIN 은 오판 위험이 커서 승격을 보류(기존처럼 무시, 정기 tick 안전망에 맡김)하고, REMINDER/
     SUB_START 는 기존에 검증된 회원-라이브(`SPONSORSHIPS_LIVESTREAM_START`) 경로로 위임한다.
     레이스(즉시-wake 대 정기 tick/wake)는 기존 `gh.write_json` 낙관적 동시성 재시도 + Cloud Tasks
     `wake-{video_id}-{분버킷}` dedupe + `build_preview`/FSM 의 멱등성으로 이미 방어돼 새 코드 없음.
  3. **수정(3·4)** - `writeclient.call_write(kind, *, label=None, ...)`: 대기 DM 에 내용 태그를 붙인다
     (`"⏳ 처리 대기 중… [千石ユノ 예고]merge_rows"`, `label` 생략 시 기존 `action=` 인자를 폴백으로
     재사용). 대기 DM 이 실제로 나간 경우에만 처리 종료 시 짝이 되는 완료(`✅`)/실패(`⚠️`) DM 을
     보낸다 - 예전엔 "처리 대기 중…"만 오고 끝났는지 알 길이 없었다. 2초 안에 끝나는 빠른 경로는
     기존과 동일(DM 없음, 각 핸들러의 자체 완료 DM 그대로).
  4. **수정(5·6·7, `/monitor`)** - 조사 중 원인 2건을 코드로 확정: (A) `handlers.py` 가 모니터 로그에
     `flow:"preview"` 이벤트를 쓸 때 `from_state`/`to_state` 를 `detail` 문자열에만 담고 top-level
     키로는 안 넣던 버그(간트 생성기 `monitor_report._preview_json` 은 top-level 키를 전제) - 추가.
     (B) 회원전용 라이브 커밋(`_commit_yt_member_live`)이 `flow:"relay"` 로그만 남기고 `flow:"preview"`
     전이 로그를 아예 안 남겨서, 알림으로 live 전환되는 순간이 간트에서 통째로 빠지고 다음 정기
     tick 이 잡는 "→end" 로 바로 건너뛰던 것(item 7: "announced/upcoming/end 만 보이고 live 안 보임"
     과 일치) - `handlers._preview_log_events` 를 재사용해 같은 모양의 `flow:"preview"` 이벤트를
     추가로 남기도록 수정. "end 가 무한정 유지되는 것처럼 보임"(item 5)·"줌에 따라 상태가 달라
     보임"(item 6)은 정적 리뷰로는 FSM 버그를 못 찾았고(위 두 로그 버그의 표시 부작용일 가능성이
     높음), 실배포 로그로 확정 필요 - 후속 확인 과제로 남김.
  5. **추가(8·9·10, `/monitor` 타임라인 UI)** - 같은 세션에서 추가 요청.
     - **item 8** - 트리거 레인(🎛️🕒📡📥)이 같은 시각에 여러 건 겹치면 종류별로 세로로 늘어놓아
       겹쳐 보이던 것 → 같은 시각(t)은 무조건 점 하나로 합치고 반지름을 건수(1~4단계, 5건↑는
       고정)로 표현. 대표 아이콘은 `TRIGGER_PRIORITY`(ops>ingest>tick/wake) 상 1순위. 상세 목록은
       호버/클릭(`wireLegend` 재사용 - 범례와 같은 pin 메커니즘). 반지름 상한(호버 확대 포함 최대
       35px)이 트리거 레인 높이(rowH=110, 중심 기준 ±55px) 안에 항상 들어가도록 계산해 다른 레인을
       침범하지 않는다.
     - **item 9** - preview 막대 클릭 시 상태 라벨이 `null` 로 뜨던 것 - item 5·6·7(A)에서 고친
       `from_state`/`to_state` 누락 버그와 동일 원인. 이번 배포 이후 새로 쌓이는 이벤트는 정상
       표시되고, 그 버그가 고쳐지기 전에 쌓인 과거 날짜 데이터는 여전히 `null` 일 수 있어
       `stateLabel()` 헬퍼로 방어적 기본 표시("상태 미상")를 추가.
     - **item 10** - live 미만 등급 색을 노랑 계열로: `announced`=어두운 노랑(`#8a6d1a`),
       `upcoming`=노랑(`#f5c344`), `watching`=같은 노랑 바탕에 빗금(패턴 배경색만 흰색→노랑으로
       교체). 신규: `assumed_live`(FSM 의 "확신도 낮은 추정 live" 플래그, 기존엔 간트에 전혀 안
       실리던 값) 가 true 인 구간은 상태색과 무관하게 빨강 빗금(`liveAssumedHatch`)으로 덮어
       그린다 - `handlers._preview_log_events`/`_commit_yt_member_live`/`monitor_report._preview_json`
       세 곳에 필드를 새로 실어 보냄.
  6. **검증** - `python -m src.backend.ytnotif`·`writeclient`·`handlers`·`telegram_app`·`monitor_report`
     self-test 전부 통과(신규 케이스 포함, 09-22 09:33 실측 payload 회귀 테스트 포함). 모니터
     타임라인 JS 는 `node --check` 로 문법 검증(브라우저 실제 렌더링 확인은 배포 후 별도 필요).
     item 5·6 은 코드 리뷰만으로 최종 검증 불가 - 배포 후 `monitoring/events-*.jsonl` 실측 확인 필요.
- **v3.8.3** (핫픽스) - 본인 채널에서 열린 합동방송(예: 리츠 채널에 유노 게스트)이 합동으로 감지되지 않던 것 수정. 2026-09-21 리츠×유노 `#ぷりはとDay1` 이 계기.
  1. **원인** - URL 우선 ingest(v3.6)의 `xtweet.resolve_url_host` 는 영상 채널 ≠ 트윗 작성자일 때만 `collab_with` 를 채웠다. 본인 채널 영상이면 게스트가
     제목(`【峰月律/千石ユノ】`)·본문(`ユノ＆律こらぼ`)에 있어도 `collab_with=null` 이었고, 이후 `merge_video_confirmed`·`preview_build` 가 최초 값을 보존해 유노 레인에 안 떴다.
  2. **수정** - `xtweet.find_guest_members`(신규): 영상 제목·트윗 원문에서 다른 개인 멤버의 **정식 표기**(`x_names`·`name_ko`)를 찾아 `collab_with` 에 합친다
     (호스트 본인·그룹 제외, `channel_order` 순). `_maybe_url_confirmed_schedule` 이 본인/타멤버 채널(host 없음) 경로에서 호출. 별칭(`ユノ` 단독 등)은 오탐 위험이라 안 본다.
     `merge_video_confirmed` 는 `collab_with` 를 **추가만** 한다(기존 값 삭제 없음) - 같은 트윗 재-`/ingest` 로 이미 등록된 아이템도 보정된다.
  3. **한계** - 제목·본문에 정식 이름이 없고 별칭만 있는 합동은 못 잡는다. 유튜브 URL 없는 텍스트 예고 경로는 영상 제목이 없어 미적용.
  4. **검증** - `python -m src.backend.xtweet`·`telegram_app` self-test 통과(신규 케이스 포함). 실제 config·트윗·제목으로 재현: 수정 전 운영 리츠 아이템 `collab_with=null` -> 재-ingest 머지 후 `["yuno"]`, `kind=collab`.
- **v3.8.1** (핫픽스) - v3.8.0 배포본 확인 후 트윗 말풍선 UI 수정. 프론트만(`tweets.css`·`tweets.js`·`layout.css`), 백엔드·데이터 변경 없음.
  1. **2열 배치** - 좌 = X 카드, 우 = 번역 말풍선(PC 패널 540px = 카드 300 + 번역, 모바일 토스트 = 카드 250(X 카드 최소 폭) + 번역 최소 110px,
     모자라면 목록이 가로로 밀림). 한 트윗의 두 열은 더 긴 쪽 높이로 같다. 번역 OFF 면 번역 열이 접혀 카드만(PC 패널 330px, 모바일은 카드가 가득 참).
  2. **번역 ON/OFF 애니메이션** - OFF: 번역 페이드아웃(0.18s) -> 열 접힘(0.25s) -> 카드 크기 변경은 그 끝(0.43s)에 한 번에. ON: 카드 즉시 원위치 ->
     열 펼침(0.25s) -> 번역 페이드인. 카드 iframe 이 매 프레임 다시 그려지지 않게 한 것. 모션 줄이기 설정이면 애니메이션 없음.
  3. **스크롤** - 카드 자체엔 스크롤 없음(전체 높이). PC 말풍선은 화면 높이 1/2 를 넘으면 말풍선이 세로 스크롤. 모바일 토스트는 기존 상한 유지.
  4. **꼬리 위치** - PC 말풍선 꼬리를 캐릭터 아바타(동그라미)의 x축 중앙 바로 아래로(가장자리 보정으로 패널이 밀려도 유지, 열린 뒤 0.3s 후 재보정).
  5. **디스클레이머** - 말풍선(PC 패널·모바일 토스트)에서는 제거하고 사이트 하단 디스클레이머만 유지. 하단 팝업의 "GitHub Issues" 링크에 밑줄.
     (v3.8.0 항목 5의 "패널·시트 하단" 서술은 이 버전에서 바뀜 - 모바일은 하단 푸터만 남음)
  6. **검증** - 실제 저장 데이터 픽스처로 로컬 Chrome 확인: 좌우 열 높이 일치(PC 5건), 꼬리 중심 = 아바타 중심(x 87), 스크롤 영역 안 스크롤바 없음, 애니메이션
     타이밍 등록 확인, 모바일 360px 폭 2열·OFF 시 카드 324px. 미확인: 백그라운드 탭이 아닌 실제 재생 모습(사용자 확인), Safari·실기기.
- **v3.8.0** (기능) - 말풍선 트윗을 **번역 말풍선 + X 공식 트윗 카드**로만 구성한다. 트윗의 요소(원문 텍스트·이미지·영상·참조 트윗 미디어)를
  우리가 다시 조립해 그리지 않는다. 프론트만 바뀌었다(`tweets.js`, `tweets.css`, `index.html`).
  1. **방침(2026-09-19 자문)** - 일본 최고재판소가 트윗 이미지를 UI 에서 재조립해(잘라 표시해 저자 표기가 사라짐) 성명표시권 침해로 본 사례가
     있어, 재조립을 없애고 "X 트윗카드 + 원문 번역"만 남긴다. 이 형태는 디스클레이머(비공식 팬 번역·비영리·삭제 요청 시 예고 없이 중단 가능·
     문의 창구)를 갖추면 위험이 낮다는 자문. notice(텍스트 요약·번역)는 자문상 위험이 낮아 변경 없음.
  2. **UI (번역 위, 카드 아래)** - 트윗 하나 = `번역 말풍선`(원문 트윗의 `text_ko`; 참조 트윗이 있으면 그 번역 `quote.text_ko` 를 안쪽 말풍선으로,
     미디어는 없음) + `X 공식 카드`(iframe). 번역이 없으면 원문 대신 "번역 준비 중…" 을 보여 준다(재조립 금지). 번역은 즉시 보이고 카드는 뒤늦게
     붙는다. 기존 日/한 전환은 "번역 ON/OFF"(카드는 재로드하지 않고 CSS 로 번역만 숨김)로 바뀌었다. 합성 id(숫자 아님) 트윗은 카드를 만들 수 없어
     "X에서 원문 보기" 링크만.
  3. **저장 데이터는 유지** - `tweets.json` 의 `text/media/quote`(모두 URL·텍스트, 파일 아님)는 유지보수용으로 그대로 두되 화면에는 쓰지 않는다
     (화면이 쓰는 것은 `id`·`text_ko`·`quote.text_ko`·`received_at`). 백엔드 변경 없음.
  4. **X 카드 제약(모두 실측)** - ① 폭 250px 이상이어야 렌더링·자동 높이 메시지가 온다 -> PC 패널 폭 268 -> **320px**(모바일 시트는 폭 400px 에서 카드
     340px 로 충분). ② 높이는 카드가 `twttr.private.resize` 로 알려주는 값을 상한 없이 적용(폭 285px 기준 짧은 텍스트 230, 긴 글 422, 이미지 611, 영상+참조
     1,053, 참조 트윗 1,110px) - 패널 스크롤에 맡김. ③ 영상 카드 5개를 동시에 띄우자 브라우저가 멈춤 -> **화면에 들어올 때만**(IntersectionObserver,
     rootMargin 300px) 로드하고 나머지는 자리표시(230px). ④ 첫 로딩 4~10초 이상 - iframe `load` 후에도 신호가 늦을 뿐이면 오류로 보지 않고, 로드 자체가
     안 될 때만(15초) "카드가 열리지 않아요 · X에서 보기". 패널·시트를 닫으면 카드를 지운다.
  5. **디스클레이머** - 패널·시트 하단 "비공식 팬 번역 · 비영리 운영 · 삭제 요청 시 예고 없이 서비스가 중단될 수 있습니다 · 문의·삭제 요청 (GitHub
     Issues)" + 사이트 푸터 안내에 두 항목 추가. 창구는 이 저장소의 GitHub Issues.
  6. **폴링 재렌더 가드** - 75초 폴링마다 열린 패널이 다시 채워져 X 카드가 계속 재로드되던 문제를, 표시 내용(id·번역)이 바뀔 때만 다시 그리게 수정.
  7. **검증** - 실제 저장 데이터 픽스처(번역·참조 트윗 번역·번역 누락·합성 id·영상 카드)로 로컬 프론트를 Chrome 에서 확인: 번역 말풍선·안쪽 참조 번역·
     번역 ON/OFF·지연 로딩·자동 높이(441·1,048px)·재렌더 시 iframe 유지·닫으면 정리·모바일 시트(400px). 이미지·영상 요소 0개. 미확인(배포 후 확인):
     Safari·실기기 모바일, 번역이 여러 건 동시에 갱신되는 폴링.
  8. **기각된 방식(기록)** - 영상을 `<video src>` 로 X 서버 mp4 주소에서 직접 재생하는 안(X 서버 mp4 주소 저장 + `no-referrer` 메타)은 위 자문으로 기각했다.
     이 저장소(main)에는 그 코드가 없고, 브랜치 `feat/v3.8.0a-tweet-video` 에만 보존한다(배포·병합 금지).
- **v3.7.4** (핫픽스) — 영상 첨부 트윗의 말풍선 미디어가 깨지던 버그.
  1. **원인** — 프론트(`tweets.js` `_mediaGrid`)는 `media` 의 모든 URL 을 `<img src>` 로 그리는데(v2.8 설계: 본인 트윗
     첨부 "이미지"), `vxtwitter` 응답은 영상 트윗의 `mediaURLs`/`media_extended[].url` 이 mp4 이고 썸네일은
     `thumbnail_url` 에 따로 있다. `extract()` 가 mp4 를 그대로 `media` 에 넣어 깨진 이미지로 표시됐다(2026-09-19 18:07 KST
     아라레: 약 85MB mp4). v3.7.3 의 폴백과 무관한 기존 문제. 저장된 트윗 187건 중 영상 URL 포함 3건이었다(9/17 21:34 KST 미야코
     참조 미디어, 9/19 00:08 KST 미야코, 9/19 18:07 KST 아라레).
  2. **수정** (`vxtwitter._media_urls`) — 영상·GIF(`video`/`gif`/`animated_gif`)는 `thumbnail_url` 을 쓰고 썸네일이 없으면 넣지
     않는다. `media_extended` 없이 `mediaURLs` 만 있을 때도 mp4/m3u8/`video.twimg.com` 은 거른다. 참조 트윗(`qrt`) 미디어에도 같이
     적용. `fxtwitter` 변환도 `vxtwitter` 와 같은 형식(`url`=원본, `thumbnail_url`)으로 맞춰 두 경로가 같은 썸네일을 낸다.
  3. **복구** — 저장된 3건(9/19 18:07 KST 아라레, 00:08·18:19 KST 미야코[아라레 영상 참조])의 `media` 를 썸네일로 교체(본문·번역 유지).
- **v3.7.3** (핫픽스) — 유튜브 앱 "회원 전용 실시간 스트림" 알림으로 회원 전용 방송을 live 로 전환.
  1. **업스트림 유튜브 알림이 전부 400 이던 문제** — 업스트림이 유튜브 알림을 `source=yt&video_id&title&kind&tag`
     폼으로 `/ingest` 에 중계하는데 `/ingest` 는 `text` 만 읽어 5ms 만에 `400 empty text` 를 반환했다
     (Cloud Run 로그 2026-09-09~18, 32건 전부. 타임아웃이 아니었다 — flow-11 로그에서 유튜브 알림 HTTP 31건은
     모두 0.2~4.2초에 응답을 받았고 HTTP 실패 148건은 전부 X 트윗 중계). `source=yt` 를 별도 분기로 빼
     항상 200 으로 응답하고, 회원 전용 시작(`SPONSORSHIPS_LIVESTREAM_START`)+5인만 처리, 나머지는 무시.
  2. **회원 전용 방송 live 전환** — 알림의 `video_id` 는 `default` 라 영상을 알 수 없다. 알림 즉시 그 멤버
     채널 streams 탭을 yt-dlp 로 읽어(`ytdlp_probe.py`, `--flat-playlist`) `subscriber_only` 라이브의
     video_id/URL 을 얻는다(제목 일치 → 없으면 is_live 1건). 쿠키 없이 Cloud Run(데이터센터 IP)에서 동작함을
     임시 Job 으로 실측(2026-09-19). 쿠키(`YT_COOKIES_FILE`, Secret `YT_COOKIES`)가 있으면 먼저 쿠키로 시도하고
     실패하면 쿠키 없이 재시도. 상한 6초(Automate HTTP 타임아웃 약 10초 대응) + 목록 반영 지연 대비 1회 재시도.
  3. **반영** — 커밋은 `/write` 잡 `yt_member_live_commit` → `xtweet.merge_member_live`(순수): 같은 채널의
     video_id 없는 예고 자리표시(±3h)를 제자리 live 로 승격(membership=True, video_id/url/title 채움) /
     없으면 새 live 항목 생성 / 같은 알림 재도착은 noop. 조회 실패 시 채널 링크로 live 처리하고 운영자 DM.
     video_id 가 없는 자리표시는 API 가 조회할 방법이 없어 live 로 확정되지 못했다(9/18 아라레). video_id 를
     알게 되면 이후 live→end 는 기존 API 경로(`videos.list`, 회원 전용 영상도 조회됨을 2026-09-19 실측 —
     종료된 영상 기준)가 처리한다. 9/18 의 `watching↔announced` 왕복은 별개 문제로 이번에 안 고침.
  4. **보정** — `render.js`: live 카드 링크 폴백(`channel_url`).
  5. **예고 자리표시 왕복 차단** (`statemachine`) — 규칙 3(예정 후 120분 뒤 `watching→announced`)과 규칙 1
     (예정 시각이 지났으면 `announced→watching`)이 실행마다 서로를 되돌려 TTL 까지 왕복했다(9/18 아라레 자리표시
     `pv_c181ee4c`: 22:57 KST `watching` 진입 → 2시간 조용 → 23:00~00:00 KST 140회 왕복, 분당 평균 2.3회·최대 5회 →
     00:00 KST TTL 로 소멸). 예정 후 120분이 지난 예고는 `announced` 로 두고(`late-hold`) 재진입시키지 않는다.
  6. **웨이크 체인 증식 차단** — 상대 체크 시각(`now + 3분/5분/10분`)이 실행 시각마다 달라, 정기 tick·다른
     방송의 wake 가 돌 때마다 위상이 다른 체인이 하나씩 추가됐다(wake 태스크 이름은 (영상, 분)이라 dedupe 안 됨).
     `DWMQTpDQ1fc` 3분 주기가 위상 3개로 분당 1회가 되어 9/17 17:13 KST~ 48시간 3,331회. `statemachine._after` 가
     상대 시각을 주기 격자의 다음 눈금으로 맞춰(지연 [주기/2, 1.5×주기)) 같은 구간의 모든 실행이 같은 시각·같은
     이름으로 dedupe 되게 했다. 절대 시각(예정 3분 전 예약)은 대상 아님.
  7. **먼 미래 웨이크 미등록** (`handlers._wakes_within_horizon`) — 시작이 24시간 넘게 남은 방송의 wake 는 등록하지
     않는다(창 안으로 들어오면 다음 light tick 이 등록). 29일 상한으로 잘린 시각("지금+29일")이 실행마다 새 이름으로
     쌓여 12/24 라이브(`h31Mi6AS7a0`) wake 가 큐에 3,319건 누적됐다(기존 누적분은 별도 정리).
  8. **미래로 밀린 `watching` 되돌림** (`statemachine`) — 예정 시각이 3분보다 미래로 정정된 `watching` 항목은
     `upcoming`(video_id 있음)/`announced` 로 되돌리고 예정 3분 전 재진입을 예약한다. 9/17 17:03 KST 에 예정 시각이
     수신 시각으로 잡혀 `watching` 이 된 항목이 9/25 로 정정된 뒤에도 유지돼 위 3,331회의 원인이 됐다. 규칙 2 테스트의
     시각(주석 의도는 "ss-3분 이후"인데 실제 값은 ss-60분)을 의도대로 수정.
  9. **`vxtwitter` → `fxtwitter` 폴백** (`vxtwitter.py`) — vxtwitter 가 특정 트윗을 HTTP 500 으로 영구히 못 줘(9/14~19
     고유 트윗 12건이 며칠 뒤에도 500) 첨부 이미지·참조 트윗(QRT)이 유실됐다(9/18 19:32 KST 아라레 "2年半前…💛💙":
     참조 트윗 단독 조회도 500). 실패(HTTP 오류·예외·JSON 오류) 시 fxtwitter 로 폴백해 vxtwitter 형식으로 변환
     (영상·GIF 는 썸네일). 응답에 실린 참조 트윗을 그대로 쓰고(`extract()["qrt"]`), 없을 때만 id 로 재조회.
     타임아웃 8초→vx 5초/fx 4초(순차로 돌아도 업스트림 HTTP 타임아웃 약 10초 안).
  10. **배포·운영 조치 (2026-09-19 KST)** — `mewtype-backend` 리비전 `00094-vdp`, `mewtype-telegram` `00073-chr` 배포
     (17:40~18:15 KST). 유튜브 멤버십 쿠키를 Secret `YT_COOKIES` 로 올려 `/secrets/yt-cookies.txt` 마운트
     (`YT_COOKIES_FILE`). 첫 쿠키(01:08 KST 내보냄)는 서버 쪽에서 이미 무효(로그인 필요 페이지 접근 불가)라 올리지
     않았고, 새 쿠키(18:07 KST)는 로그인·회원 영상 접근을 확인해 올렸다. 쿠키는 저장소 밖(`~/.secrets/`)에 보관하고
     `.gitignore` 에 패턴을 넣었다. 쿠키 없이도 streams 탭 조회 결과는 같았다(실익 미확인). Cloud Tasks 큐에 쌓인
     `h31Mi6AS7a0` 웨이크 3,345건을 삭제(정상 웨이크 5건 유지)했고, 17:50 KST 정기 tick 이 전체를 재계산한 뒤에도
     재적재가 없음을 확인했다.
  - 배포 주의: `writers.py` 를 건드렸으므로 `mewtype-telegram`·`mewtype-backend` 둘 다 재배포. `.gitignore` 에
    쿠키 파일 패턴 추가(자격증명).
- **v3.7.2** (핫픽스) — 트윗 24시간 노출 복구 + 웹 monitor 접속 시각 기준 리포트.
  1. **개인 트윗이 다음날 전부 사라지던 버그** — v3.5.3 이 프론트 `tweets.js`(`_visible`)에 얹은
     `VISIBLE_WINDOW_MS=12h` 필터가 원인. 백엔드(`tweets.json`, 메시지별 `expires_at`=+24h, sweep)는 정상이라
     저장은 24시간 유지됐지만 화면은 12시간만 보였다(멤버들이 밤에 올리고 낮엔 조용해 다음날 낮이면 거의 전부
     사라짐. 실데이터 시뮬레이션: 9/18 12:00 KST 12h 창 1건 vs 24h 창 16건). 12시간 필터를 제거해
     `expires_at`(24h) + 상한 50건만 남김.
  2. **웹 monitor 가 06:00 스냅샷을 보여주던 버그** — `monitor.html` 이 미리 커밋된 `monitoring/latest.html`
     (06:00 자동 실행=전일치, 또는 마지막 `/monitor` 수동 실행분)만 읽었다. 제어 채널에 읽기 전용
     `GET /monitor-live`(60초 캐시, CORS 허용)를 추가해 접속 시각 기준 — 가장 최근 06:00 KST~지금 — 리포트를
     즉석 생성하고, `monitor.html` 은 이걸 먼저 부른 뒤 실패하면 `latest.html` 로 폴백. 06:00 자동 DM 리포트는 그대로.
- **v3.7.1** (2026-09-17) — v3.7 운영 점검(`ref/v3_improvisation.md`) 후속 개선. 구현 명세:
  `docs/plan/v3_improvisation.md`. 결정 근거·사고 재현 애니메이션은 명세 §0 참고.
  1. **[P0] `/ingest` 개인 트윗 500 수정** — v3.7 배포(2026-09-17 11:29 KST)부터 `_ingest` 가 지역변수
     `gh` 를 대입 전에 써서 `UnboundLocalError` → 멤버 5인 트윗이 전부 500 으로 유실되던 버그.
     `gh = _make_gh()` 를 라우팅 전으로 옮기고, `/ingest` 라우트를 실제로 치는 self-test 5케이스 추가
     (기존 self-test 는 라우트 함수를 안 불러서 못 잡았다).
  2. **write-queue A-1 — 외부 호출은 제어 채널, `/write` 잡은 커밋만.** v3.7 은 외부 LLM·`videos.list`·
     vxtwitter·비전 OCR 까지 백엔드(`concurrency=1`) 잡 안에서 돌려, 외부 장애 때 `/tick`·`/wake` 가 뒤에서
     같이 막히는 구조였다(최악 수백 초). 소식(`_prepare_notice`/`_commit_notice`)·개인 트윗
     (`_prepare_personal_tweet`/`_commit_personal_tweet`)·URL 확정 예고(`_url_confirmed_commit`, kind
     `url_confirmed_schedule` → `url_confirmed_commit`)를 준비/커밋으로 분리. Cloud Tasks 즉시 wake 등록은
     제어 채널에 env 가 없어 백엔드 잡 안에 남김. 상세: `docs/SPEC.md` §8.14.
     - 큐 폐기안(B안)은 기각 — 2026-09-16 노노카 트윗 유실의 충돌 상대가 백엔드가 아니라 같은 초에
       들어온 다른 `/ingest` 요청들의 커밋이었음을 커밋 이력·Cloud Logging 으로 확인.
     - 남는 한계: 모니터 로그·`admin_state.json` 마법사·`control.json` 은 여전히 제어 채널 직접 커밋.
  3. **모니터 로그 커밋 축소** — `data` 저장소 커밋의 약 95% 가 `data: monitor` 였다. 백엔드 실행 1회당
     이벤트를 모아 `monitor_log.log_events` 로 커밋 최대 1개, 변화 없는 tick/wake 는 기록 안 함
     (`handlers._should_log_run`). `/monitor` 의 quota·호출 수 표기를 "기록된 실행" 기준으로 변경.
  4. **외부 LLM 폴백 기본값 통일** — 제어 채널 `_make_llm_client()` 의 폴백 기본값이 이 계정에서 404 나는
     `llama-3.3-70b-versatile` 이었다 → `llm.FALLBACK_MODEL`(`openai/gpt-oss-20b`).
  5. **라이브 후기 wake 3분 → 5분** (`LIVE_TIGHT_SEC=300`) — 프론트가 읽는 raw CDN 캐시가 `max-age=300` 이라
     3분 간격은 화면에 반영되지 않았다.
  6. **`xtweet.apply_overrides` v3 재작성 + 연결** — 문서엔 "tick 이 호출"로 적혀 있었지만 실제로는
     어디서도 호출되지 않았고, 로직도 v2 형태(`info_source="bdp_schedule"` 등)를 가정해 그대로 연결하면
     오작동. `api_start_seen` 이 직전 tick 대비 60초 넘게 바뀌면(스트림 예약 실제 수정) API 시각이
     트윗/릴레이 시각을 이기도록 고쳐 `handlers._run` 의 `build_preview` 직후에 연결.
  7. **배포 재현성** — `deploy.sh`·`deploy_telegram.sh` 가 `HEALTHCHECKS_IO_READONLEY_TOKEN` Secret 을
     무조건 마운트해 `setup.sh` 로 새로 세운 프로젝트에선 첫 배포가 실패 → Secret 있을 때만 마운트 +
     `setup.sh` 생성 목록에 추가, `env.example.sh` 갱신(데이터 저장소 `GITHUB_REPO` 등).
  8. 3h tick 시절 주석 정정(`handlers.py`·`preview_build.py`, 동작 변경 없음) + `SPEC.md`·`CLAUDE.md`·
     `INGEST_FLOW.md` 현행화.

- **v3.7** (2026-09-17, 커밋 `b07d7b5` — 기록 누락분 소급) — 세 기능이 한 커밋에 들어갔다.
  1. **write-queue** (`POST /write`, `writers.py`, `writeclient.py`) — GitHub Contents API PUT 이 브랜치 HEAD
     단위로 충돌하는 탓에 제어 채널의 동시 처리 요청끼리 409 를 내 트윗이 유실된 사고(2026-09-16 20:12 KST
     노노카 트윗) 대응. 제어 채널의 콘텐츠 쓰기 14종을 `concurrency=1 · max-instances=1` 인 백엔드의
     `/write` 로 동기 호출해 직렬화. 마법사형 명령(`/del` `/undo` `/notice-edit` `/edit preview`)은 처음 캡처한
     스냅샷/sha 만 근거로 커밋. (이 배포에 v3.7.1 의 P0 버그가 포함돼 있었다.)
  2. **소식 LLM 의미 중복판정** (`llm.duplicate_notice`, `notices.merge_into`) — url/title 정확 일치로 못 잡는
     같은 행사를, **같은 날짜**(threshold=0일) 기존 소식이 있을 때만 등록 직전 LLM 에 물어 병합. 날짜가 다른
     연속 행사는 비교 대상에서 제외, 실패·미설정이면 새 소식으로 등록(정보 손실 방지 우선).
  3. **상시 모니터 페이지** — `/monitor` 리포트를 `monitoring/latest.html` 로도 커밋하고
     `src/frontend/monitor.html` 이 raw URL 로 불러와 표시. 메인 예고판과 링크 없이 이스터에그로 진입:
     PC 는 `y` 입력 후 10초 안에 `umewapower`, 모바일은 풋터 버전 표시를 5초 안에 15번 탭(탭마다 멤버
     아이콘 풍선). 데이터 저장소가 public 이라 raw URL 을 알면 누구나 열람 가능하다.
  4. 자동 리포트(`mewtype-monitor`, KST 06:10)가 막 시작된 당일 대신 **전일** 버킷을 보도록 수정.

- **v3.6** — 개인 5인 트윗 예고 판정 URL 우선 재설계 + `/telegram` 웹훅 DM 안전망 + light tick
  3h→10분. 실사례 2건이 계기: (1) 노노카 쇼츠 라이브가 `配信` 키워드 없이 시작해 light tick
  텀(당시 3h)만큼 감지가 늦었던 버그, (2) 아라레 후기 트윗("先行プレイ配信 ありがとうございました
  …ガッツリ**2時間**プレイ…**9/24**まで待ち遠しい")의 "2時間"(플레이 시간)·"9/24"(게임
  출시일)가 정규식에 각각 시각·날짜로 오합성돼 9/24 02:00 방송 예고로 둔갑한 오탐.
  1. **light tick 3h → 10분** (`deploy/scheduler.sh` `mewtype-light` cron). 자원 재확인: YouTube
     쿼터 10분×144회/일=288 units(무료 한도 1만의 3%), GitHub API·Cloud Run 무료 티어 전부 여유
     — 실질적으로 소모되는 유상 자원 없음.
  2. **URL 우선 ingest** (`telegram_app._maybe_url_confirmed_schedule`, `xtweet.resolve_url_host`/
     `build_item_from_video`/`merge_video_confirmed`) — 개인 트윗 원문에 완결된 유튜브 URL이
     있으면 `配信` 키워드 유무와 무관하게 `videos.list` 로 즉시 사실관계(제목·실제 상태
     live/watching/upcoming·시각) 확정. 채널별 분기:
     - 본인 채널 → 바로 등록, state 는 API 실제값으로 직결(고정값 아님 — 이미 라이브 중이면
       곧장 `live`).
     - 5인 중 다른 멤버/그룹 공식 채널(`@BDP_yumemita`) → 그 채널이 host, 작성자는
       `collab_with`(그룹 채널이면 v3.1.4 팬아웃과 동일하게 5인 전원).
     - 외부 채널(우리 5인도 공식도 아님) → `LLMClient.participation()` 으로 "이 멤버가
       참여하는 콘텐츠인가" 확인 후에만 작성자 레인에 등록.
     - **API 로 확정 실패**(`YOUTUBE_API_KEY` 미설정·`videos.list` 예외·영상 조회 실패)는
       조용히 드롭하지 않고 **텍스트 파싱(3번)으로 폴백** — v3.6 이전 신뢰도 밑으로는 안
       떨어짐(`_maybe_nonyt_url_notice` 도 유튜브 URL 을 비유튜브로 오분류하지 않도록 가드).
     - 등록되면 Cloud Tasks wake 를 그 자리에서 즉시 enqueue(`_enqueue_wake_now`) — light
       tick 을 안 기다리고 live/watching 전이를 실시간에 가깝게 반영. undo 스냅샷도 기록
       (LLM 오판 시 `/undo` 로 되돌릴 수 있게).
  3. **비유튜브 URL → 소식 이관** (`telegram_app._maybe_nonyt_url_notice`) — bilibili 등은
     라이브/종료를 API 로 확인할 방법이 없어 "등록은 되는데 절대 안 끝나는" 반쪽 preview
     카드를 만드는 대신, 기존 공식 계정 소식 경로(`_apply_notice`)를 그대로 재사용해
     `notices.json` 으로 보낸다(번역·undo 전부 그대로 딸려옴).
  4. **URL 없는 텍스트 예고 — LLM 최종 확인** (`xtweet.parse_schedule` 후보 + `llm.
     announces_own_broadcast()`) — 정규식 게이트(`配信` 키워드)+날짜/시각 추출까지 통과한
     후보도, 등록 직전 "작성자는 추후 진행할 방송을 예고하는 글을 썼니?"를 LLM 에게 물어
     최종 확인한다. 아라레 실사례로 실제 Groq 호출 검증 — 정규식은 "配信"·"2時間"·"9/24"를
     문맥 없이 각각 캐치하지만 LLM 은 "이건 후기지 예고가 아니다"를 정확히 판정. 동시에
     `xtweet._RECAP_RE` 가드 자체도 고침 — "추출된 날짜가 과거일 때만 후기로 인정"하던
     조건이 오합성된 미래 날짜엔 무력화되던 버그를 없애고 `_RECAP_RE`+"오늘 마커 없음"만으로
     판정하도록 단순화.
  5. **모니터링 — 조용한 폴백 근절.** LLM/API 인프라 문제로 등록을 못 한 경우(키 미설정·
     API/LLM 호출 실패·5회 재시도 소진)만 `monitor_log.log_event(flow="tweet",
     result="degraded")` 로 기록(`_log_event_safe` — 기록 실패가 원 로직을 안 죽임). LLM 이
     명확히 "아니오"라고 판정한 정상 케이스는 노이즈라 기록 안 함 — "판단 자체를 못 내린 것"과
     "판단해서 아니라고 한 것"을 구분. 기존 `/monitor` 개인 트윗 레인에 그대로 잡힘, UI 변경 없음.
  6. **`/telegram` 웹훅 DM 안전망** (`_dm_sent_ctx` `ContextVar` + `_done()`) — 버그리포트:
     `/del preview`(유닛/번호 누락) 명령이 응답 DM 없이 조용히 끝났다는 보고(코드 추적으론
     재현 안 됨 — 배포 지연 가능성). 개별 핸들러를 하나하나 감사하는 대신, 웹훅의 모든 반환
     지점을 `_done()` 하나로 통일해 명령 처리 후 DM 이 한 건도 안 나가면 자동으로 안내 DM을
     보내도록 일반화 — 앞으로 어떤 새 명령/경로에 이런 누락이 생겨도 자동으로 잡힌다.
  상세 설계 대화·흐름도: `docs/v3_pamphlet.html`(devpapers) "개인 트윗 예고 판정" 섹션(8개
  트윗 유형별 애니메이션 경로).

- **v3.5.5** (핫픽스) — `/monitor` 상단 요약에 "오늘의 멤버 현황" 패널 추가.
  기존 4개 요약 카드(총 이벤트/에러/부분 실패/quota)만 있던 자리에, 멤버별 개인 트윗
  수집 결과(건수 · ✓성공/✕실패)와 이 날짜 안 라이브(live) 진입 여부를 함께 보여준다.
  - 왼쪽: 멤버 5행 — 타임라인 라벨과 동일한 `MEMBER_ICON` 얼굴 아이콘 + `TWEET`을
    `member` 기준으로 집계(성공은 `tone!=="err"`, 기존 통계 집계 관례와 동일하게 degraded
    도 성공 쪽에 포함) + 그 날 `PREVIEW[member].segs`에 `s:"live"` 세그먼트가 하나라도
    있으면 라이브 점 on.
  - 소식은 멤버 구분이 없는 계정 단위 이벤트라 표에 넣지 않고, 표 아래 한 줄로
    성공/실패/총계만 별도 집계(`NOTICE` tone 기준).
  - 오른쪽: 기존 4개 요약 카드를 세로 목록으로 압축해 왼쪽과 같은 높이로 배치, 전체가
    하나의 직사각형 패널이 되도록 구성(`.combo`/`.combo-left`/`.combo-right`).
  - 배포 전 사용자에게 아티팩트로 배치를 먼저 보여주고(멤버 2열 접기 → 최종 5행 세로로
    확정) 승인받은 뒤 구현.

- **v3.5.4** (핫픽스) — `/monitor` 타임라인 라벨 서브칸 겹침 수정 + 멤버 얼굴 아이콘 도입.
  1) **그룹 아이콘/멤버 이름 라벨 겹침 수정** (`monitor_report.py`). v3.5.3 에서 홀수 행
     그룹(preview/개인 트윗, 멤버 5명)의 그룹 아이콘을 `groupTop - 14`로 밀어 겹침을
     피하려 했으나, 실측 스크린샷 결과 여전히 데이터에 따라 옆 그룹 아이콘이나 멤버
     라벨과 겹치는 경우가 남아 있었음(버그리포트: `ref/timeline_uibug.png`). 세로
     오프셋으로 피하는 방식 대신 라벨 칸을 아이콘 서브칸(왼쪽 28px)/이름 서브칸(오른쪽)
     으로 좌우 분리 — 세로 위치가 뭐든 물리적으로 겹칠 수 없는 구조로 바꾸고, 관련
     특수 케이스 코드(`g._labelY` 홀짝 분기)를 삭제.
  2) **멤버 얼굴 도트 아이콘 도입.** 이름 서브칸의 텍스트("아라레" 등)를 유닛 공식
     굿즈(ぷちぷれ゛ドリーミーピクセルヘッドアイコン) 도트 그림에서 얼굴만 누끼 딴
     16×16 아이콘으로 교체 — 텍스트보다 폭이 좁아 라벨 칸 전체 폭을 64px→50px 로 줄여
     플롯 영역을 넓혔다. 원본 PNG(40×40, 배경 제거)는 `assets/member_icons/` 에 보관,
     `monitor_report.py` 에는 base64 로 임베드(`MEMBER_ICON`, 텔레그램 DM 전송 시
     외부 리소스 의존 없이 단일 HTML로 완결). 아라레는 트윈테일이, 미야코는 단발
     실루엣이 되도록 크롭 경계를 캐릭터별로 맞춰 잘랐다.

- **v3.5.3** (핫픽스) — 개인 트윗 노출 정책 변경 + `/monitor` 타임라인 인터랙션 개편 + 번역
  파이프라인 버그 수정.
  1) **개인 트윗 노출: 유닛당 최근 5개 고정 → 최근 12시간 전부.** 활발한 멤버가 12시간
     안에 5건을 넘기면 더 오래된 트윗이 이미 밀려나 있던 문제 — 저장 상한
     `xtweet.MAX_THREAD` 를 5에서 50(안전 상한, 실제로 걸릴 일은 거의 없음)으로 올리고,
     프론트 `tweets.js`(`_visible`)에 `VISIBLE_WINDOW_MS=12h` 필터를 새로 얹었다. 배포
     직전 실데이터(`tweet_archive.json`) 대조 확인 결과 12시간 안에서 이미 밀려난 항목은
     없어 별도 백필 불필요. 메시지 수가 늘어도 말풍선(`.lane__bubble`/`.tw-toast`)이
     화면 세로 2/3(`calc(66.6vh - 44px)`)을 넘지 않도록 내부 스크롤로 흡수(`tweets.css`).
  2) **`/monitor` 타임라인 UI/인터랙션 개편** (`monitor_report.py`).
     - 플롯 좌측에 05:30~06:00 여유 공백(`AXIS_LEAD_MIN=30`)을 얹어 06:00 라인이
       컨테이너 왼쪽 가장자리에서 잘려 보이던 문제 수정.
     - 트리거(🎯) 점·아이콘이 평소엔 오밀조밀 모여 있다가, 마우스가 그 시간대에 오면
       애니메이션으로 커지며 퍼지고 벗어나면 원상복구(쉬는 상태 반지름도 7→9로 확대).
     - preview/개인 트윗처럼 멤버 5명(홀수) 라인의 그룹 아이콘이 가운데 멤버 라벨과
       겹치던 문제 — 그룹 바로 위 여백으로 이동해 해결.
     - 인터랙션을 Pointer Events 로 통합해 PC/모바일 공통화: 드래그(모바일은 터치
       드래그)로 좌우 이동, PC는 ctrl+휠(macOS 트랙패드 핀치도 동일)·모바일은 두 손가락
       핀치로 현재 크로스헤어 기준 확대/축소, 클릭(탭)으로 크로스헤어 고정/해제.
     - `mewtype-monitor` 스케줄러를 baseline tick 과 같은 06:00 KST 에서 **06:10** 으로
       늦춤 — 두 Cloud Scheduler 잡이 동시 발사되면(Cloud Run concurrency=1) `/monitor`
       가 그날 첫 이벤트 로그가 쓰이기 전에 먼저 처리돼 완전히 빈 리포트가 DM 발송되던
       레이스 실측 수정(`deploy/scheduler.sh`).
  3) **번역(Groq) 파이프라인 버그** (`llm.py`) — 메인 모델이 HTTP 200 + 빈 `content`("
     reasoning_effort=low" 짧은 프롬프트에서 추론 토큰이 답변 예산을 다 써버림)를 반환해도
     폴백 모델 전환 조건이 `is None`만 체크해 빈 문자열(`''`)을 걸러내지 못하고 곧장
     환각 가드로 떨어져 실패하던 버그 수정(`not response` 로 변경) + `max_tokens` 하한
     200→500. 실측: 같은 짧은 입력에서 `/translate` 재시도까지 포함해 4회 결정적으로
     실패(`in=155/out=''`)하던 것 확인 후 수정.

- **v3.5.2** (핫픽스) — 프론트 트윗 말풍선/하단 디스클레이머 UI 버그 2건.
  1) 트윗 편지 배지를 호버로 열고 있는 도중 다시 호버하거나 클릭하면 말풍선이 두 번
     뜨고, 그중 하나(호버로 열린 쪽)가 이후 어떻게 해도 안 닫히는 "좀비" 버그 수정
     (특정 멤버 한정 아님 — 재현 조건은 "열리는 애니메이션 도중 재상호작용"). 원인은
     `_closeBubble`의 비동기 제거 예약(`transitionend`/260ms 타임아웃)이 예약 시점
     상태만 보고, 실행 시점에 그새 다시 열렸는지 재검증을 안 하던 것 — `tweets.js`에
     ⓐ `pointerover`/클릭이 이미 열려있는(peek/pinned) 채널에는 재진입하지 않도록
     트리거 자체를 잠그고, ⓑ `_showBubble`의 `requestAnimationFrame` 콜백과
     `_closeBubble`의 지연 제거 콜백 양쪽에 실행 시점 재검증을 추가해 이중으로 막음.
     겸사겸사 발견한 별개 버그도 같이 수정: 말풍선 패널(`.lane__bubble`)이 레인의
     DOM 자식이 아니라 `#board`의 형제 노드라, 호버 중 마우스를 배지에서 패널 쪽으로
     옮기면 `pointerout`이 "레인을 벗어났다"고 오판해 바로 닫혀버려 패널 위에서
     스크롤·번역 토글이 사실상 불가능했던 것 — 패널로의 이동도 "안에 있음"으로 인정.
  2) 하단 디스클레이머가 문구 5건을 4초 간격으로 하나씩 끊어 전환하던 것 → 끊김 없이
     이어붙여 천천히 흐르는 연속 marquee로 변경(속도 하향, 문구 사이 간격도 넓힘 —
     일반 스페이스는 CSS상 연속 공백이 collapse 되므로 NBSP로 교체). 호버/클릭 시
     펼쳐지는 팝오버 폭도 "업데이트 시각 오른쪽 끝 ~ `ver.♾️` 왼쪽 끝"에 정확히
     맞추도록 JS에서 동적 계산(`main.js` `positionDisclaimerPopup`).
- **v3.5.1** (`/monitor` 후속 보강 — 핫픽스 + 기능 추가) — v3.5.0 배포 직후 모바일 실사용
  피드백 반영.
  1) (핫픽스) 타임라인 좌측 라벨 컬럼(168px)이 모바일 폭을 너무 많이 잡아먹어 플롯이
     작게 보이던 것 — 레인 그룹 라벨(🎯 트리거 등)을 텍스트 대신 이모지 아이콘 하나로
     줄이고(클릭 시 뜨는 팝업은 그대로) 컬럼을 46px로 축소, 확보한 폭만큼 플롯이 넓어짐.
     폭 640px 이하에서는 트리거 레인(옵셋 겹침 방지 계산 때문에 고정)을 뺀 나머지 레인의
     행 높이·그룹 간격도 줄여 세로로 더 밀집시킴.
  2) (기능 추가) "하루" 경계를 KST 00:00 → **06:00~익일 06:00 KST**로 변경 — 멤버들이
     자정을 넘겨 방송하는 경우가 흔해 하루를 정확히 쪼개지 못하던 문제. `monitor_log.py`
     에 `bucket_date_kst`/`DAY_START_HOUR=6` 추가(`event_path`가 이걸로 파일명 결정),
     `monitor_report.py`의 healthchecks/Vercel 조회 창(`_day_bounds`)과 프론트 타임라인
     x축 원점(`minutesOf`/`fmtHM`의 `DAY_START_MIN=360` 앵커 변환)도 같은 경계로 맞춤.
     리포트 안 날짜 표시기(제목·부제) 옆에 "(06:00~익일 06:00 KST 기준)"을 항상 병기.
     프로덕션에 쌓인 이벤트가 아직 0건이라 마이그레이션 없이 그대로 적용.
  3) (기능 추가) **`/monitor --full`** — 이번 달 1일~오늘 전체를 한 리포트에 담는다.
     `build_report(full=True)`가 날짜별로 `monitoring/events-*.jsonl`을 각각 읽어
     `REPORT.days[날짜]`에 저장하고, 리포트 상단에 "월간 추이" 그리드(잔디, 날짜별 최악
     톤으로 색칠)가 나타나 클릭하면 그 날짜로 전체(통계·타임라인·표·EXT 탭)가 즉시
     전환된다(`loadDay()` — 서버 재요청 없이 이미 임베드된 데이터 안에서 전환).
     실측 방송 패턴 기준 한 달치 페이로드는 대략 1MB 안팎으로 추정 — Telegram 문서
     전송 한도·브라우저 파싱 모두 문제 없는 크기라 클라이언트 재조회 없이 서버에서
     통째로 만드는 쪽을 선택(잔디 클릭마다 GitHub raw를 다시 fetch하는 구조는 healthchecks/
     Vercel 조회에 필요한 키를 클라이언트에 노출해야 해서 기각). 인자 없는 `/monitor`·
     `--auto` 자동 실행은 계속 하루치만(가벼움 유지).
- **v3.5.0** (기능 교체) — `/push-monitor`(git 커밋 기반 Vercel 배포 한도 감시)를
  `/monitor`(실제 파이프라인 이벤트 기반 운영 모니터링)로 완전 교체.
  1) `src/backend/monitor_log.py` 신규 — tick/wake/preview 전이/notice/tweet/relay/
     운영자 `/pause`·`/resume` 마다 `monitoring/events-YYYY-MM-DD.jsonl`(data 저장소,
     KST 날짜)에 한 줄씩 append. 공통 필드 `ts/flow/result/who/detail` + 흐름별 추가
     필드, `result`는 `ok`/`degraded`/`err` 3톤(성공/실패로 미리 뭉치지 않음). tweet/relay는
     `via`(`ingest`|`ops`)로 X 웹훅 자동 인입과 `/edit` 수동 교체를 구분해서 남긴다.
  2) `src/backend/monitor_report.py` 신규 — 하루치 이벤트 로그 + healthchecks.io
     읽기 전용 API(백엔드 상태 4색) + 코드 저장소 커밋 수(Vercel push 요약)를 모아
     대시보드 html 생성. 트리거(운영자 제어/정기수집·라이브감지/X 웹훅 인입) → preview
     생애주기·릴레이·소식·개인 트윗을 한 시간축에 그린다(2026-09-16 세션에서 Artifact
     목업으로 먼저 검증한 UI). 실데이터라 목업에 있던 여러 날짜 브라우징(잔디)·인과관계
     점선·트윗 말풍선/썸네일은 뺐다 — 재현 근거 데이터가 없어서. 다른 날짜는
     `/monitor YYYY-MM-DD`로 재요청.
  3) `control.json`의 `push_monitor_auto` → `monitor_auto`로 개명(기존 값은 리셋되니
     배포 후 `/monitor --auto` 재실행 필요). Cloud Scheduler 잡도
     `mewtype-push-monitor`(`/push-monitor`) → `mewtype-monitor`(`/monitor`)로 교체.
  4) `src/backend/push_monitor.py`는 대시보드 코드를 걷어내고 `fetch_commits`/
     `list_branches`(Vercel push 요약이 재사용)만 남김 — 옛 대시보드 배경(2026-09-13
     Vercel 100/일 한도 사고)은 이 문서의 v3.2.2~v3.4.x 항목 참고.
- **v3.4.7** (기능 추가) — 하단 푸터에 비공식 팬 메이드 프로젝트 안내 문구.
  구글 검색 노출을 검토하다 "커뮤니티 공개 수준을 유지하되, 비공식·비영리임은 명시해두자"로
  결론 — `#foot-updated` 옆에 `#foot-disclaimer`(`.fdisc`) 추가. 기본 문구(비공식 팬 메이드
  프로젝트임을 밝히는 문장)는 항상 노출되고, 나머지 4건(비영리·저작권 귀속·정보 출처 한정·
  AI 번역 서비스 안내)은 `소식` 티커처럼 4초 간격으로 1개씩 순환 표시하다가 마우스
  호버/포커스 시 4건 전체가 펼쳐지는 팝오버로 보인다. 순환 문구가 폭을 넘치면(길이가 길어
  2줄로 꺾이려 할 때) `notices.js`의 marquee 기법(세그먼트 2개를 이어붙여 `translateX(-50%)`
  무한 루프)을 그대로 재사용해 항상 한 줄을 유지한다. 모바일(≤767px)은 순환 문구를 숨기고
  짧은 라벨만 보이되, 탭하면(포커스) 같은 팝오버가 화면 중앙에 고정폭으로 뜬다.
- **v3.4.6** (기능 보강, 핫픽스 1건 포함) — 인용(QRT) 카드 번역.
  (핫픽스) `/translate tweet` 수동 명령이 트윗 본인 텍스트(`text_ko`)만 확인하고 인용문
  (`quote.text_ko`)은 아예 안 봐서, 인용문이 미번역인 채로 남아 있어도 "모두 번역돼
  있습니다"로 잘못 보고하고 아무 것도 안 하던 것 수정 — `_handle_translate` 가 이제
  각 트윗의 `quote` 도 같은 재사용 우선 로직(`xtweet.find_reused_ko`)으로 확인·번역한다.
  v3.4.5 에서 인용 트윗 텍스트·이미지를 말풍선에 표시하게 됐지만 번역이 안 붙어 원문(일본어)
  그대로만 보이던 것 — `quote`에 `text_ko` 필드를 추가하고, `xtweet.find_reused_ko`로 같은
  원문이 tweets.json/tweet_archive.json/notices.json 어디든 이미 번역된 적 있으면 그 번역을
  재사용, 없을 때만 LLM 을 새로 호출(실패 시 `quote.needs_tl` 로 큐잉해 다음 tick 재시도).
  같은 인용 원본이 여러 멤버·트윗에 반복 등장해도(오탈자 정정 재게시 등) 매번 재번역하지
  않는다. `tweets.js`는 번역 토글이 한국어일 때 `quote.text_ko`를 표시.
- **v3.4.5** (핫픽스) — 개인 트윗 ingest 3건.
  1) `xtweet.parse_schedule` 게이트가 `明日`(내일) 류 상대날짜를 못 읽어, "次回の配信予定は
     明日22:00！" 처럼 명시 날짜 없이 `明日`+시각만 있는 예고 트윗이 배지로만 남고
     preview(예고판)로 안 올라가던 것 수정 — `今日`류(당일)와 같은 자리에서 `xrelay._TOMORROW_WORD`
     를 재사용해 +1일로 반영.
  2) 개인 트윗이 남의 글을 인용(QRT)하면서 이미지를 실었을 때, 인용된 글의 텍스트·이미지가
     말풍선에 전혀 안 보이던 것 — `telegram_app._enrich_personal_media` 가 vxtwitter 로 본인
     첨부 미디어 + 인용 트윗(있으면)을 재조회해 `tweets.json` 행에 `media`/`quote` 로 채우고,
     `tweets.js` 가 말풍선 안에 썸네일/인용카드로 표시한다. 인용된 글 자체는 표시만 하고
     예고 파싱 등 ingest 대상엔 넣지 않는다.
  3) 짧은 간격으로 개인 트윗이 연달아 여러 건 ingest 돼도(각각 `data` 브랜치 커밋 1회) Vercel
     배포 예산은 안 먹는다 — `src/frontend/vercel.json` 이 `main` 외 전 브랜치 배포를 이미
     막고 있고(v3.4.2 정정에서 확정), Push Monitor 한도 판정도 `code_main`(main 브랜치 push)만
     본다. 코드 변경 없음 — 기존 설정으로 이미 충족돼 있음을 확인.
- **v3.4.2** (버그 수정) — 실제 모바일 캡처로 발견된 v3.4.1 회귀 3건 수정.
  1) 상세 SVG 차트가 `viewBox`만으로 좁은 화면에 과도하게 축소돼(144개 10분bin
     막대가 2~3px로 뭉개짐) 육안 확인 불가 — `#chart{min-width:760px}` 추가해
     넓은 화면에선 그대로 유연하게 줄고, 그 아래로는 `.chart-wrap`의 기존
     `overflow-x:auto`로 가로 스크롤(막대 폭 확보, 실측 5.3px/막대로 개선)하도록.
  2) v3.4.1에서 "한도 초과" 판정을 `code_main`(실제 배포 대상인 main 브랜치 push)
     단독 → 그날 총 push 건수로 바꿨던 게 잘못이었음. `vercel.json`이 data/
     devpapers 브랜치를 배포 트리거에서 제외해서, 실제 Vercel 배포 시도는
     `code_main`만 카운트된다 — total 은 data 브랜치 봇 커밋까지 섞여 한도와
     무관. 실측(2026-09-08~13): total 100+ 인 날에도 code_main 은 최대 30이었고
     실제로 배포는 정상 동작했음(운영자 기억과 일치). `code_main` 기준으로 원복,
     라벨도 "Vercel 배포 한도(100/일) 초과일"로 되돌림.
  3) 상단 스탯 카드 "마지막 한도초과 이후"(도움 안 되는 정보) → "이번달 한도초과
     일수"로 교체.
- **v3.4.1** (모바일 대응 + 버그 수정) — Push Monitor UI/로직 정리.
  1) 잔디 그리드를 연간 전체 → 한 달만(`◀ YYYY-MM ▶`) 보여주도록 축소, 년월
     버튼을 누르면 스크롤 스냅 기반 년/월 다이얼 팝업으로 바로 이동(라이브러리 없이
     네이티브 스크롤 스냅만 사용). 옆 월별 추이 차트·분기 비교·요약 표는 계속
     연 단위(currentYear)로 동작.
  2) 상세 SVG 차트를 고정폭(1040px) → `viewBox` 기반 반응형으로 바꿔 모바일에서
     가로 스크롤 없이 화면 폭에 맞게 축소되게 함.
  3) 범례를 자동화/수동제어/코드/기타 4그룹으로 묶어 표시, 이벤트 표는 640px
     이하에서 카드형 레이아웃으로 전환, 날짜 셀·연도 이동 버튼 터치 타깃 확대.
  4) 상단에 "오늘 총 커밋 / 최다 카테고리 / 마지막 한도초과 이후" 요약 스탯 카드 추가.
  5) `notice` 범례 색(#2E9E5C)이 `tweet`(#43A047)과 정상 시력에서도 구분이 거의
     안 되던 문제(델타E 2.8) 수정 — 청록 쪽(#00806B)으로 이동, 델타E 16.5로 개선.
  6) 잔디 그리드·요약 표의 "한도 초과" 판정 기준을 `code_main`(코드 push)만 세던
     것 → 그날 전체 push 총건수(`total`) 기준으로 변경. 아울러 이 한도값이
     Vercel Hobby 플랜 실제 한도(하루 100회)와 다르게 200으로 잘못 박혀 있던
     것도 100으로 정정 — 안내 문구(`Hobby 플랜 하루 100건`)와도 이제 일치.
- **v3.4.0** (변경) — Push Monitor 범례 색을 작업 성격별로 재배정(자동화=녹색계 /
  수동제어=노란계 / 코드 push=회색 / 기타·예외=빨강, 배경 대비 시인성 확보) +
  실행 방식 전면 개편: html을 더 이상 GitHub에 커밋하지 않고 텔레그램 DM으로만
  전송(`Telegram.send_document()` 신설). 매시간 자동 커밋(Cloud Scheduler
  `mewtype-push-monitor`)을 없애고, 텔레그램 `/push-monitor` 명령으로 대체 —
  인자 없이 치면 즉시 1회 tick+DM, `--auto`면 매일 KST 06:00 자동 tick+DM 켬,
  `--off`면 끔(`control.json` `push_monitor_auto` 플래그, Cloud Scheduler는
  1일 1회 가볍게 깨워 플래그만 확인). `monitoring/push_monitor_history.json`(집계
  수치만) 은 계속 devpapers에 누적 커밋하되, 조회 기간을 고정값 대신
  `_backfill_days()`로 history 마지막 기록일 대비 자동 확장 — `--auto`를
  며칠~몇 달 꺼뒀다 켜도 그 사이 날짜가 누락되지 않는다.
- **v3.3.0** (기능 추가) — Push Monitor 대시보드(`docs/PUSH_MONITOR.html`, `devpapers`
  브랜치) + 문서 브랜치 분리. 새 모듈 `src/backend/push_monitor.py` — GitHub REST API
  로 `data`/`main` 브랜치 최근 7일 커밋 이력을 읽어 카테고리별(preview/tweet/notice/
  undo_snapshot/personal_schedule/xrelay/manual/기타/코드) 10분 단위 누적 막대로
  집계, 날짜별 히트맵(총 push 건수, 클릭 시 그 날 상세로 드릴다운) + 인터랙티브 SVG
  차트(호버 시 시간대·카테고리별 건수 툴팁)로 렌더링해 1시간마다 `POST /push-monitor`
  (Cloud Scheduler `mewtype-push-monitor`)가 자동 커밋. Vercel 배포 quota 재소진
  조기 감지용(v3.2.2 사고 재발 방지). `gh_store.py` 에 `read_text`/`write_text`
  추가(HTML 등 비-JSON 파일용, PUT 로직은 `write_json` 과 공유).
  겸사겸사 `docs/` 를 정리 — 개발 중 상시 참조하는 4개(SPEC.md·TERMINOLOGY.md·
  VERSION.md·INGEST_FLOW.md)만 `main`에 남기고, 나머지(배경자료·구버전 기록·
  운영자용 설명자료 등)를 새 `devpapers` 브랜치로 이전. `data` 브랜치와 같은 이유로
  Vercel 배포 트리거 밖(`vercel.json`)에 둔다.
- **v3.2.2** (핫픽스) — `handlers.py` 의 v3.1.17 "wake 하트비트"(상태 변화가 없어도
  `/wake` 마다 `generated_at` 을 무조건 지금 시각으로 갱신)를 완전히 제거. 방송이
  여러 건 겹치면 각자 3~10분 간격인 wake 들이 서로 어긋나며 겹쳐서, 상태 변화가
  전혀 없어도(심지어 수 초 간격으로) 커밋이 발생하고 있었다. 실측(2026-09-13):
  24시간 `preview.json` 커밋 118건 중 92건(78%)이 `generated_at` 한 줄만 다른
  순수 하트비트였고, `data` 브랜치 커밋이 (vercel.json 위치 버그로 인해) 전부
  Vercel 배포 시도로도 잡히는 바람에 이 하트비트 폭증이 Hobby 플랜 "하루 100회
  배포" 한도를 소진시켜 실제 배포가 막히는 사고로 이어졌다. 이제 실질 변화가
  없으면(`_stable_view` 동일) `generated_at` 도 prev 값 그대로 두어, `gh.write_json`
  이 완전한 무변화로 보고 **커밋 자체를 생략**한다 — 프론트 "업데이트" 표시는 실제
  데이터가 바뀔 때만 움직인다(요청사항). self-test 로 동결 동작 회귀 고정.
- **v3.2.1** (핫픽스) — 비전 OCR 프롬프트가 "출연진 패널이 아니면 없다고 답하라"는
  탈출구 없이 무조건 이름을 뽑으라고만 지시해서, 캐스트 패널이 아닌 이미지(게임/
  일러스트 썸네일 등)에 대해서도 두 모델 다 장식 텍스트를 이름인 것처럼 지어내
  형식만 맞춰 출력했다(실측: "歌枠"라는 장식 문구를 "1. 歌枠"로 답함). `_CAST_PROMPT`
  에 `NONE` 마커를 추가해 패널이 아니면 그것만 출력하도록 하고, `cast_names()`가
  `NONE` 을 확정 실패로 처리해 폴백 모델로 재시도하지 않도록(낭비 방지) 수정.
  실측 재검증: 실제 캐스트 이미지는 여전히 정답과 일치, 무관한 썸네일은 두 모델
  다 `NONE` 응답.
- **v3.2.0** (기능 추가) — 크로스오버 공식 계정(`@bang_dream_on`) 팔로잉 + 비전 OCR
  출연진 판독. 새 모듈 `src/backend/vision.py`(Groq 비전, `qwen/qwen3.8-27b` 주
  + `qwen/qwen3.6-27b` 폴백 — 무료 티어 RPM 30/RPD 1,000/TPM 8,000 공유, 실측상
  이 두 모델은 일반 텍스트 LLM보다 OTPM 이 훨씬 낮아 지수 백오프 대신 즉시 폴백
  1회 전환 방식 채택). `_apply_notice`가 `src_handle`이 대상 계정이면 vxtwitter 로
  첨부 이미지를 얻어 좁은 프롬프트("보이는 글자만 그대로, 지어내지 마라")로 OCR →
  `xrelay.NAME_TO_KEY` 로 5인 매칭 → `notices.json` `participants` 필드에 기록.
  실측(2026-09-13, "アワーノーツ" 특번 이미지): 열린 질문 프롬프트는 발음·번역을
  지어내는 할루시네이션이 섞였으나, 범위를 좁히자 두 모델 다 정답과 완전히 일치.
  프론트 표시는 아직 없음(백엔드 데이터만 축적, 추후 UI 확장 여지).
- **v3.1.21** (핫픽스) — 예고 영역의 "오늘" 버킷이 `scheduled_start - now < 24시간`
  으로만 판정돼, KST 밤에 다음날 새벽 방송이 24시간 이내라는 이유만으로 "오늘"에
  잘못 들어가던 버그 수정(실측: 미야코 9/14 아침 예정 방송이 9/13 밤에 오늘로 노출).
  `render.js bucketKey()` 가 이제 KST 캘린더 날짜 문자열이 정확히 같을 때만 "오늘"로
  판정.
- **v3.1.20** (핫픽스) — 업스트림 알림 축약본 잘림으로 소식(notice) 의 `url` 이
  `"https://…"` 처럼 완결되지 않은 문자열로 남아, 클릭해도 아무 데도 못 가는 깨진
  링크가 그대로 노출되던 버그 수정(실측: `@bang_dream_on` 리트윗). `xnotice.py` 가
  "…"/"..." 포함 URL 후보를 버려 `url=None`으로 떨어뜨리면, 프론트가 이미 갖고 있던
  `tweet_url`(트윗 id 로 구성돼 항상 온전함) 폴백이 자동으로 동작한다.
- **v3.1.19** — `end`(방송 종료) 카드에 배지가 없어 한눈에 파악하기 어렵던 것을 개선.
  live/watching 과 동일하게 썸네일 우상단에 회색 "종료" 배지 추가.
- **v3.1.18** (핫픽스) — `xrelay.merge_announced()` 가 `preview.match_item()` 의
  시각 근접(±4h) 매칭만 보고 기존 항목을 통째로 교체해, 이미 `video_id`/제목/썸네일
  까지 확보된 실물 `upcoming` 항목을 그룹 공식 채널(`@BDP_yumemita`) 일일 스케줄
  재공지가 `video_id` 없는 `announced` 자리표시자로 되돌려버리던 버그 수정(실측:
  2026-09-13 미야코·리츠의 API 확정 upcoming 이 재공지에 덮어써져 watching/live
  전이가 다음 정기 tick 전까지 전혀 일어나지 못함). 매칭된 기존 항목이 이미 상위
  티어(video_id 보유 또는 state != announced)면 핵심 필드는 보존하고 빈 보조 필드만
  채우도록 변경.
- **v3.1.17** (핫픽스) — `preview_build.build_preview` 가 `config/channels.json` 미등록
  채널(외부 굿즈 판매사 등) 영상을 무조건 스킵하던 것 → 이미 추적 중이던 아이템(video_id
  매칭)이면 enrich 를 계속하도록 수정. 예전엔 이미 반영해둔 외부 채널 합동방송이 다음
  tick 에 후보로 다시 잡히자마자 통째로 사라지고(archive 도 안 됨) end 판정도 못 받는
  버그가 실측됨(신규 발견인데 채널 미상인 경우만 계속 스킵).
  같이 보강: 텔레그램 `/edit preview` 로 `state` 를 직접 바꿔도(예: 긴급 종료 처리)
  라벨만 바뀌고 FSM/Cloud Tasks wake/archive 가 전혀 안 따라가던 것 → `_activate_state_edit`
  가 목표 상태에 맞는 실제 로직을 그 자리에서 이행(`none`→즉시 제거+아카이브, video_id
  있으면 메인 서비스 `/wake` 호출로 API 재검증+wake 재예약, 없으면 로컬 FSM 1회 파생).
  `state_since` 도 편집 시점으로 리셋.
  또 하나: `generated_at` heartbeat 이 tick/wake 구분 없이 20분 스로틀이라, live/end 를
  몇 분 간격으로 계속 확인 중이어도 프론트 하단 "업데이트" 시각이 tick 주기로만 움직이는
  것처럼 보이던 것 → `/wake` 는 스로틀 없이 매번 즉시 갱신, `/tick` 만 20분 스로틀 유지.
- **v3.1.16** — v3.1.15 에서 "バンドリ！"/"バンドリ!"/"バンドリ" 세 변형 + 강제 느낌표로
  등록했던 것을 단순화: 등록값은 "뱅드림"(구두점 없이 용어만) 하나로 충분 — 원문에 느낌표가
  있으면 번역에도 그대로 남으므로 굳이 고정할 필요가 없었다. 토큰-영숫자 들러붙음 방지
  로직은 유지. notices.json 에서 원문에 느낌표가 없던 1건("バンドリ13thライブ")의 과잉
  느낌표도 제거.
- **v3.1.15** — 용어집(`GLOSSARY`)에 "バンドリ"("밴드리"로 오역되던 것) 추가. 토큰이
  영숫자에 바로 들러붙어(예: "バンドリ13th") LLM 이 뒤 문장을 통째로 미번역으로 남기던
  부작용을 그 경우에만 공백을 끼워 넣어 수정. 이미 커밋돼 있던 notices.json 4건의 "밴드리"
  표기도 소급 정정(세부 등록 방식은 v3.1.16 에서 단순화됨).
- **v3.1.14** — `llm.py`에 용어집(`GLOSSARY`) 도입: 그룹명 "夢限大みゅーたいぷ"가 호출마다
  "꿈한계대 뮤타입"/"꿈꾸다"/"유메미타" 등으로 제각각 번역되던 것을 "무겐다이 뮤타입"으로
  고정. 프롬프트 지시만으론 불충분해(실측상 무시하고 의역) 입력에서 원문을 자리표시자로
  가려 LLM 이 못 건드리게 하고 응답에서 고정값으로 복원하는 마스킹 방식 채택 — preview
  제목·notice 제목·tweet 번역 전부 이 경로(`translate`/`notice_title`)를 거치므로 세
  파이프라인 어디서든 동일하게 적용됨. 이미 커밋돼 있던 preview·notice·tweet 데이터의
  기존 변형 표기도 소급 정정.
- **v3.1.13** — preview(방송 예고) 제목도 notice/tweet 처럼 LLM 한국어 번역. 계약 A′ 에
  `title_ko`/`needs_tl` 추가 — `preview_build.build_preview` 가 제목 신규·변경 시
  `needs_tl=true` 로 표시하고, `handlers._translate_sweep` 이 (tick 마다) `notices.json`/
  `tweets.json` 과 같은 방식으로 `llm.translate()` 재시도. 프론트 `render.js` 는
  `title_ko` 있으면 `[번역]　—　[원문]` 한 줄(marquee)로 표시(없으면 원문만) — notices.js 와
  동일 포맷. 배포 시점에 이미 떠 있던 preview 4건 제목도 번역해 `data` 브랜치에 소급 반영.
- **v3.1.12** (핫픽스) — v3.1.11 로 배지는 옮겼지만 PC 카드 제목이 여전히 살짝 잘렸던 것
  마저 수정: `card__body`(title+meta 고정 높이)의 padding/gap 이 살짝 커서 두 자연 높이
  합이 가용 공간을 초과 → flexbox 가 근소하게 눌러 글자 아랫부분이 잘렸다. padding/gap
  을 줄여 자연 높이가 가용 공간에 딱 맞도록(잘림 0px, 실측 확인) 조정.
  겸사겸사 모바일에도 marquee 적용: 예전엔 제목을 2줄 클램프(길면 끝 "..." 로 잘림)했는데,
  PC 와 동일하게 한 줄 + 흐르는 marquee 로 바꿔 전체 텍스트가 다 보이게 함
  (`applyMarquees()` 는 이미 화면 크기 무관하게 동작해서 모바일 전용 줄바꿈 CSS만 제거하면 됨).
- **v3.1.11** (핫픽스) — v3.1.10 이 실물 확정 카드(upcoming/watching/live/end)에도 "합동"
  표시를 넣으려고 `card__body`(title+meta 2줄 높이로 고정)에 참여자 라벨을 3번째 줄로
  더했는데, 그 결과 flexbox 가 세 줄을 전부 짓눌러 제목이 점(...)처럼 뭉개지는 화면 깨짐이
  실배포 직후 발견됨(실사례: 리미스타 합동 생중계 카드). 라벨을 body 밖으로 빼서 썸네일
  좌측 상단에 독립 배지("합동")로 대신 — 우측 상단의 상태 배지(LIVE/대기 중)와 안 겹침.
- **v3.1.10** (핫픽스) — `xrelay.parse_live_now` 가 "生配信中"처럼 종결형 어미가 붙은 경우만
  즉시개시 공지로 인식하던 것 → "生配信"(생중계) 단독으로도 인식. 그룹 멤버 전원이 실제로
  콜라보 생중계 중인데도, 그 영상이 `config/channels.json` 미등록 채널(굿즈 판매사 등) 소유란
  이유만으로 놓치던 실사례(5th Single 발매 기념 사인회 생중계, 리미스타 채널)를 계기로 수정.
  `video_id` 기반 enrich(`videos.list`)는 원래 채널 제한이 없으므로 텍스트만 잡아내면 된다.
  같은 계기로 `scheduled_start` 도 종전엔 무조건 ingest 시각을 박았는데, 텍스트에 `本日12時〜`
  같은 당일 시각, `明日20時〜`/`明日朝7:00〜` 같은 익일 시각(`parse_bdp_schedule` 의 `明日`
  +1일 관례와 동일 어휘 확장)이 있으면 그걸 우선하도록 보강 — x-relay 로 찍힌
  `scheduled_start` 는 이후 API 재구성이 못 덮으므로(§1-3-1) 최초 값이 정확해야 함.
  같이 발견된 프론트 회귀도 수정: `render.js` 의 "합동" 배지/좌측 색띠(`card--collab`)가
  `state=="announced"` 카드에만 붙고 실물 확정 이후(`upcoming`/`watching`/`live`/`end`)에는
  전혀 안 붙던 것 — v3.0(6상태 전환) 리팩터링 때 예고 분기로만 옮겨지고 나머지 분기엔
  누락됐던 것으로 보임(v2.4 도입 당시엔 CSS 상 상태 무관 범용 클래스로 설계됨). 이제 실물
  분기에도 참여자 라벨/배지가 뜬다.
- **v3.1.9** (핫픽스) — v3.1.8과 다른 패턴으로 또 `/translate`가 특정 트윗 1건에서 항상
  실패하던 것 수정. 이번엔 의성어 반복이 아니라 "おーまーーたーーせー…"처럼 장음부호를
  글자마다 다른 길이로 끼워 늘려쓰는 강조체 — `_REPEAT_RE`(맨 앞 단일 유닛 반복만 잡음)로는
  못 잡아 LLM이 똑같이 반복 루프에 빠짐(204자 입력 → 2035자 응답, 환각 가드에 매번 걸림).
  장음부호류 연속만 표적으로 접는 정규화를 번역 전에 추가(멤버명·단어·URL의 정상적인
  글자 반복은 건드리지 않도록 표적 축소 후 실 API 검증 완료), `max_tokens` 상한도 추가로
  걸어 미지 패턴 재발 시 방어선을 이중화.
- **v3.1.8** (핫픽스) — `/translate`가 특정 트윗 1건에서 항상 실패하던 것 수정. 의성어가
  8회 이상 연속 반복되는 입력("もぐもぐもぐ…")을 LLM에 그대로 보내면 반복 루프에 빠져
  환각 가드에 매번 걸림(`temperature=0`이라 재시도해도 항상 같은 실패). 반복 구간을
  압축해 단위만 문맥과 함께 번역한 뒤 다시 펼치는 방식으로 회피.
- **v3.1.7** (핫픽스) — v3.1.6 이 대응한 "인코딩 손상"은 조사 도구의 콘솔 인코딩 버그로 인한
  오진단이었음(실제 저장 데이터엔 손상 이력 없음, `data` 브랜치 전 구간 재확인 완료). 대신
  **진짜 원인**을 찾음: 안드로이드 알림 축약본(`contentText`)만 읽히는 경우가 있어 긴 트윗이
  말줄임표도 없이 조용히 잘려서 온다(실측: 9문단 트윗이 앞 3문단·125자만 ingest됨 — 텍스트
  패턴으로 감지 불가능한 잘림). `/ingest`를 "손상 감지 시 복구"에서 "**tweet id 있으면 vxtwitter
  정본을 항상 우선, 실패시만 폰 원문 폴백**"으로 우선순위 자체를 뒤집음. 발견 계기가 된 트윗도
  원문으로 교정.
- **v3.1.6** (핫픽스, v3.1.7 참고) — 폰(Automate)이 이모지 처리 중 트윗 원문 바이트를 깨뜨려
  보내는 걸로 보여 vxtwitter 재조회 복구 로직을 추가했으나, 그 진단 자체가 오진이었음(v3.1.7).
  로직은 무해하게 유지, 실제 문제 해결은 v3.1.7.
- **v3.1.5** (핫픽스) — 모바일에서 다른 앱 갔다가 돌아오면 이미 끝난 방송이 "OOO시간 지각"으로
  잘못 보이던 것 수정. 백그라운드 중 폴링 타이머가 멈춰 화면이 아주 오래된 데이터로 멈춰
  있었던 게 원인 — 포그라운드 복귀를 감지해 즉시 재조회하도록 함(새로고침 없이도 해결).
- **v3.1.4** — 5인 동시시청 등 그룹 공식 채널(`@BDP_yumemita`) 방송이 예고판에 안 뜨던 것 수정.
  이 채널을 RSS/API 폴링 대상에 추가해 실물 영상이 뜨면 자동으로 5인 레인 팬아웃. 더불어
  "配信開始" 같은 즉시개시 트윗도 감지해 폴링을 기다리지 않고 바로 반영.
- **v3.1.3** (핫픽스) — 소식 티커가 번역·원문을 `[번역] — [원문]` 순으로 함께 흐르도록(그동안 원문만 보였고, 제목을 길게 눌러야 번역이 떴음). 수동 번역 명령이 번역문만 채우고 제목은 정규식 결과 그대로 두던 것 → 제목도 LLM 정제본으로 갱신(자동 재시도와 동일). 번역 명령 결과 보고를 총건수·시도·성공·실패·기존 유지로 상세화.
- **v3.1.2** — 자동 수집된 소식도 제목을 LLM 으로 정제·한국어 번역(그동안 정규식 헤드라인 그대로였음). 실패 시 다음 수집 때 재시도. 소식 원문과 정규식 결과를 함께 기록해 두어 이후 파싱·번역 품질 개선에 쓸 수 있게 함(트윗과 동일).
- **v3.1.1** — 기기 다크 모드에서 브라우저의 자동 어둡게 처리가 이미 다크인 화면에 겹쳐, 트윗 말풍선 구분과 예고판 헤더의 유닛별 그라데이션이 뭉개지던 것 수정(사이트가 다크 전용임을 선언).
- **v3.1.0** — 유닛별 개인 트윗을 최근 1건 → 최근 5건 메신저형 스레드로 표시. 연속 메시지 묶음, 안 읽은 개수 배지, 열면 표시분 전부 읽음 처리. 번역 토글은 스레드 단위. 예고성 트윗도 본인 글이면 스레드에 표시하고(예고판 반영은 그대로), 리트윗·타인 글만 제외.
- **v3.0.2** — 예고 목록을 PC에서도 모바일과 같은 3구간(오늘 / 7일 이내 / 그 이후)으로 통합. 레인 헤더 우측에 유튜브·X 바로가기 아이콘 추가.
- **v3.0.1** — 개인 트윗 3건 수정: 다른 유닛 트윗을 열면 번역 토글이 앞 유닛 내용으로 오염되던 것, 알림에서 잘린 유튜브 링크 탓에 예고가 방송 중으로 잘못 승격되던 것, 자동 수집된 트윗이 번역되지 않던 것.
- **v3.0.0** — 방송 상태를 3단계 → 6단계(예고·예정·대기·방송 중·종료)로 확장, 상태 판정을 상시 저장 없이 그때그때 파생. 소식 제목 추출과 개인 트윗 번역에 외부 LLM 도입. 예고 정보를 출처 신뢰도 순으로 병합. 텔레그램 관리 명령을 명령×대상 격자로 재편.
- **v2.8.5** — 소식 파서 정밀화: 지난 이벤트 회고글을 오늘 이벤트로 잘못 등록하던 것 차단, 제목 추출 규칙 개선.
- **v2.8.4** — 라이브 시작 직후 폴링 간격을 좁혀 짧은 방송의 종료 감지 지연 축소.
- **v2.8.3** — 텔레그램 수동 등록이 본문 유튜브 링크로 채널을 자동 판별(실패 시 유닛 되묻기). 소식 편집 명령(제목→날짜→링크 순) 추가.
- **v2.8.2** — 알림 로그 레벨을 알림 종류 기준으로 재정의(간단 / 보통 / 상세).
- **v2.8.1** — 개인 트윗이 방송 예고면 예고판에 자동 반영. 트윗이 알린 시각을 정기 수집이 덮지 않도록 하고, 스트림이 실제로 수정됐을 때만 수집값을 우선.
- **v2.8** — 멤버 5인 개인 트윗 수집 → 예고판 상단 편지 배지(PC 말풍선 / 모바일 토스트), 24시간 수명.
- **v2.7.1** — 소식 티커 마감: 0건도 막대 유지, 펼침을 예고판 위 오버레이로, 모바일 레이아웃 정리.
- **v2.7** — 방송 외 이벤트(라이브 예고·음반/굿즈·타 플랫폼) 자동 수집 → 예고판 상단 소식 티커.
- **v2.6.1** — 알림에서 게시자 이름·트윗 링크도 수신(소식 게시판 준비 단계).
- **v2.6** — 합동방송이 참여 멤버 개인 채널에서 열려도 실물 확정 후 참여자 전원 레인에 표시.
- **v2.5.2** — 되돌리기를 2단계 확인으로 전환, 되돌릴 시점과 대상 목록을 먼저 표시.
- **v2.5.1** — 수동 등록을 2단계 대기(텍스트 / 파일 첨부)로 전환, 인식 실패 줄 수 표시.
- **v2.5** — 텔레그램 수동 관리 명령(목록·삭제·등록·되돌리기).
- **v2.4** — 합동방송을 참여 멤버 전원 레인에 표시, 외부 이벤트 출연 트윗 파서 추가.
- **v2.3** — 공식 일일 스케줄 트윗을 폰이 중계 → 유튜브 영상이 아직 없는 예고 행으로 반영.
- **v2.1** — 텔레그램 봇 상태 모니터링·원격 제어 + 상태 전이 알림.
- **v2.0** — 상시 가동 없는 스케일-투-제로 백엔드 + 방송별 정밀 wake.
- **v1.2** — '오늘'(24시간 이내) 구간 + 분 단위 카운트다운 + 예정 방송 지각 표시.
- **v1.1** — 모바일 1인 1화면 무한 캐러셀 + 레인 헤더·버킷 피드 영역 재디자인.
- **v1.0** — 5채널 RSS+YouTube API 수집 → 시간순 방송 예고판, 반응형 정적 사이트.
