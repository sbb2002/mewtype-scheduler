import { formatKST, relativeLabel, elapsedLabel, isLate, platformName, platformRel } from "./time.js";   // (v4.11.23) 플랫폼 예고
import { FALLBACK_CHANNEL_ORDER, FALLBACK_CHANNELS } from "./config.js";
import { createPlayerButton } from "./playerbtn.js";
import { vibrate } from "./sheetdrag.js";   // (마이크로 인터랙션) 멤버를 넘길 때 짧은 진동
import { markCopy } from "./longcopy.js";   // (v4.11.5) 길게 눌러 주소 복사
import { lineIcon } from "./icons.js";   // 이모지 대신 선 아이콘
import { createWeekButton, setWeekData } from "./weekpop.js";   // (v4.9.6) 모바일 「표」 버튼 · 이번주 · 먼 미래 시트
import {
  avatarSized, classify, itemKeys, buildTimetable, buildBoardHead, buildTodayCards, buildFoldButton,
  tickTimetable, applyTimetableMarquees, closeCardPop,
  planLater, laterCounts, buildLaterTables,   // (v4.9.6) PC 표 보기의 이후 예고 = 이번주 표 + 먼 미래 표
  openCancelTweet,   // (v4.11.14) 취소된 예고 → 취소 글(트윗 시트)
} from "./timetable.js";

/* ── 보기 방식 (v4.4.0, PC 전용) — "table"(오늘 타임테이블) | "cards"(5인 카드 열) ──────────────
   선택은 이 브라우저의 localStorage 에 저장돼 다음 방문에도 유지된다. 저장소를 못 쓰면(차단 · 시크릿 창) 기본값(테이블). */
const VIEW_KEY = "mew.board.view";
export const VIEW_CHANGE_EVENT = "mew:view-change";   // main.js 가 받아 보드를 다시 그린다
export function getViewMode() {
  try { return localStorage.getItem(VIEW_KEY) === "cards" ? "cards" : "table"; } catch { return "table"; }
}
function setViewMode(v) {
  try { localStorage.setItem(VIEW_KEY, v); } catch { /* 저장 실패해도 이번 세션에는 적용 */ }
  viewOverride = v;
  document.dispatchEvent(new CustomEvent(VIEW_CHANGE_EVENT));
}
let viewOverride = null;   // 저장소를 못 쓰는 환경에서도 이번 세션 동안은 선택이 유지되게
const currentView = () => viewOverride || getViewMode();

const DAY_MS = 86400000;

/* (v2.3) scheduled 카드 방송종류 라벨. unknown = 라벨 없이 아이콘만. */
const KIND_LABEL = {
  game: "게임",
  talk: "잡담",
  song: "노래",
  collab: "합동",
  morning: "아침",
  unknown: "",
};

/* (v3.1.13) 방송 제목 — notices.js 와 동일하게 "[번역]　—　[원문]" 순. 번역 없으면 원문만. */
function titleWithTranslation(item) {
  return item.title_ko ? `${item.title_ko}　—　${item.title || ""}`.trim() : item.title;
}

/* (v3.0.2) 레인 헤더 이동 레일 아이콘. innerHTML 금지 규칙 → createElementNS 로만. */
const YT_ICON_D =
  "M23 12s0-3.6-.46-5.3a2.78 2.78 0 0 0-1.95-1.96C18.9 4.28 12 4.28 12 4.28s-6.9 0-8.6.46A2.78 2.78 0 0 0 1.46 6.7C1 8.4 1 12 1 12s0 3.6.46 5.3a2.78 2.78 0 0 0 1.95 1.96c1.7.46 8.6.46 8.6.46s6.9 0 8.6-.46a2.78 2.78 0 0 0 1.95-1.96C23 15.6 23 12 23 12ZM9.75 15.5v-7l6 3.5-6 3.5Z";
const X_ICON_D =
  "M18.9 2.6h3.3l-7.2 8.2 8.5 11.3h-6.7l-5.2-6.8-6 6.8H1.3l7.7-8.8L.7 2.6h6.9l4.7 6.2 5.6-6.2Zm-1.2 17.7h1.9L7.2 4.4H5.2l12.5 15.9Z";

function svgIcon(d) {
  const NS = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(NS, "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("aria-hidden", "true");
  const path = document.createElementNS(NS, "path");
  path.setAttribute("fill", "currentColor");
  path.setAttribute("d", d);
  svg.appendChild(path);
  return svg;
}

/**
 * 아바타 평균색을 뽑아 lane 요소의 --lane-color 로 설정 (live-translator 방식).
 * CORS 읽기 실패(canvas taint) 시 조용히 무시 → CSS 폴백색 사용.
 */
function sampleLaneColor(url, laneEl) {
  if (!url) return;
  const img = new Image();
  img.crossOrigin = "anonymous";
  img.onload = () => {
    try {
      const c = document.createElement("canvas");
      c.width = c.height = 16;
      const ctx = c.getContext("2d");
      ctx.drawImage(img, 0, 0, 16, 16);
      const d = ctx.getImageData(0, 0, 16, 16).data;
      let r = 0, g = 0, b = 0, n = 0;
      for (let i = 0; i < d.length; i += 4) { r += d[i]; g += d[i + 1]; b += d[i + 2]; n++; }
      const rgb = `rgb(${(r / n) | 0} ${(g / n) | 0} ${(b / n) | 0})`;
      // 같은 방송인의 레인(캐러셀 클론 포함) · 타임테이블 행(v4.1.0) + 하단 페이지 도트에 반영
      const key = laneEl.dataset.channel;
      const sel = key
        ? `#board [data-channel="${CSS.escape(key)}"], #pager-dots .dot[data-channel="${CSS.escape(key)}"]`
        : null;
      const targets = sel ? document.querySelectorAll(sel) : [laneEl];
      targets.forEach((el) => el.style.setProperty("--lane-color", rgb));
    } catch {
      /* tainted canvas — 폴백색 유지 */
    }
  };
  img.src = url;
}

/**
 * v3 아이템을 카드로 렌더. 6상태 + membership/collab/assumed_live 조합 지원.
 * @param {Object} item
 * @param {number} nowMs
 * @param {Object} [channelData]  announced 카드의 채널 링크용
 * @param {string} [laneKey]      렌더 중인 레인의 channel_key (합동 카드 상대 표기용)
 * @returns {HTMLAnchorElement}
 */
function createCard(item, nowMs, channelData, laneKey) {
  const a = createCardBase(item, nowMs, channelData, laneKey);
  if (!item.cancelled || item.state === "live" || item.state === "end") return a;
  // (v4.11.14) 취소된 예고 — 상태 배지를 「취소됨」으로, 시각 취소선, 누르면 취소 글(트윗 시트 · 없으면 X 주소)
  a.classList.add("card--cx");
  a.classList.remove("card--premiere");
  for (const b of a.querySelectorAll(".card__badge:not(.card__badge--corner-left)")) b.remove();
  const tw = a.querySelector(".card__thumb-wrap");
  if (tw) {
    const badge = document.createElement("span");
    badge.className = "card__badge card__badge--cx";
    badge.textContent = "취소됨";
    tw.appendChild(badge);
  }
  const rel = a.querySelector(".card__rel");
  if (rel) { rel.textContent = "취소됨"; rel.classList.remove("card__rel--late"); }
  const cx = item.cancelled;
  a.addEventListener("click", (e) => {
    e.preventDefault();
    if (openCancelTweet(item.channel_key, cx.tweet_id, a, item)) return;
    if (cx.tweet_url) window.open(cx.tweet_url, "_blank", "noopener");
  });
  return a;
}

function createCardBase(item, nowMs, channelData, laneKey) {
  const a = document.createElement("a");
  a.target = "_blank";
  a.rel = "noopener";

  // ── announced (예고) — URL 있을 수도 없을 수도. 실물 영상 확정 아님 ──
  if (item.state === "announced") {
    // (v2.4~v3) kind=="collab" 또는 collab_with 존재 = 합동방송
    const isCollab = item.kind === "collab" || (Array.isArray(item.collab_with) && item.collab_with.length > 0);
    // ponytail: assumed_live 는 announced+upcoming 중 90분 지각 강등된 아이템 표시
    a.className = item.assumed_live
      ? "card card--announced card--sched-live"
      : "card card--announced";
    if (isCollab) a.classList.add("card--collab");
    if (item.platform) a.dataset.platform = String(item.platform);   // (v4.11.23) 플랫폼 예고 — 시각 줄 · 갱신(updateCountdowns) 분기
    a.href = item.url || (channelData && channelData.channel_url) || "#";
    markCopy(a, item, channelData && channelData.channel_url, "upcoming", Date.parse(item.scheduled_start));

    // 썸네일 자리 — membership 이면 자물쇠, 아니면 아이콘
    const thumbWrap = document.createElement("div");
    thumbWrap.className = "card__thumb-wrap";
    if (item.membership) {
      thumbWrap.appendChild(lineIcon("lock", "card__icon"));
    } else {
      thumbWrap.appendChild(lineIcon("tv", "card__icon"));
    }
    const badge = document.createElement("span");
    badge.className = isCollab ? "card__badge card__badge--collab" : "card__badge card__badge--announced";
    badge.textContent = isCollab ? "합동" : item.platform ? platformName(item.platform) : "예고";   // (v4.11.23) 플랫폼 예고는 플랫폼 태그 글자
    if (item.is_premiere) { badge.className = "card__badge card__badge--premiere gold"; badge.textContent = "PREMIERE"; }   // (v4.11.14) 금색
    thumbWrap.appendChild(badge);
    a.appendChild(thumbWrap);

    const body = document.createElement("div");
    body.className = "card__body";

    if (item.membership) {
      const chip = document.createElement("span");
      chip.className = "card__chip";
      chip.append(lineIcon("lock", "card__chip-ico"), "회원 전용 방송");
      body.appendChild(chip);
    }

    let label = KIND_LABEL[item.kind] || "";
    if (isCollab) {
      const participants = [item.channel_key, ...(Array.isArray(item.collab_with) ? item.collab_with : [])];
      const others = participants.filter((k) => k && k !== laneKey);
      if (item.title) {
        label = `합동 · ${titleWithTranslation(item)}`;
      } else if (others.length >= 4) {
        label = "합동 · 전원";
      } else {
        const names = others
          .map((k) => (FALLBACK_CHANNELS[k] || {}).name_ko)
          .filter(Boolean)
          .join(", ");
        label = names ? `합동 · ${names}` : "합동";
      }
    }
    if (label) {
      const title = document.createElement("p");
      title.className = "card__title card__title--label";
      title.textContent = label;
      body.appendChild(title);
    }

    const meta = document.createElement("p");
    meta.className = "card__meta";
    if (item.time_tbd && item.scheduled_start) {
      const dateEl = document.createElement("span");
      dateEl.className = "card__time";
      dateEl.textContent = item.scheduled_start.slice(5, 10).replace("-", "/");
      meta.appendChild(dateEl);
      const rel = document.createElement("span");
      rel.className = "card__rel";
      rel.textContent = item.assumed_live ? "방송 중 (추정)" : "시간 미정";
      meta.appendChild(rel);
    } else if (item.scheduled_start) {
      const timeEl = document.createElement("time");
      timeEl.className = "card__time";
      timeEl.dateTime = item.scheduled_start;
      timeEl.appendChild(document.createTextNode(formatKST(item.scheduled_start)));
      meta.appendChild(timeEl);
      const rel = document.createElement("span");
      rel.className = "card__rel";
      rel.textContent = item.assumed_live
        ? "방송 중 (추정)"
        : item.platform ? platformRel(item.scheduled_start, nowMs) : relativeLabel(item.scheduled_start, nowMs);   // (v4.11.23)
      rel.classList.toggle("card__rel--prep", rel.textContent === "준비중");   // (v4.11.16)
      meta.appendChild(rel);
    } else {
      const rel = document.createElement("span");
      rel.className = "card__rel";
      rel.textContent = "시간 미정";
      meta.appendChild(rel);
    }
    body.appendChild(meta);
    a.appendChild(body);
    return a;
  }

  // ── upcoming/watching (예정) / live (방송 중) / end (방송 종료) — 실물 영상 있음 ──
  const isWatching = item.state === "watching";
  const isLive = item.state === "live";
  const isEnd = item.state === "end";
  // (v2.4~v3) kind=="collab" 또는 collab_with 존재 = 합동방송 — announced 분기와 동일 판정.
  // v3.0(6상태) 리팩터링 때 이 분기엔 안 옮겨져 실물 확정 이후엔 합동 표시가 사라지던 회귀를
  // v3.1.10 에서 수정.
  const isCollab = item.kind === "collab" || (Array.isArray(item.collab_with) && item.collab_with.length > 0);

  a.className = "card";
  if (isLive) {
    a.classList.add("card--live");
  } else if (isEnd) {
    a.classList.add("card--end");
  } else if (isWatching) {
    a.classList.add("card--watching");
  } else {
    a.classList.add("card--upcoming");
  }
  if (isCollab) a.classList.add("card--collab");

  if (item.membership) a.classList.add("card--membership");

  // 회원 전용 live 는 영상 URL 조회에 실패하면 url 이 채널 링크이거나 비어 있을 수 있다.
  a.href = item.url || (channelData && channelData.channel_url) || "#";
  markCopy(a, item, channelData && channelData.channel_url, isLive ? "live" : isEnd ? "ended" : "upcoming", Date.parse(item.scheduled_start));

  // 썸네일 영역
  const thumbWrap = document.createElement("div");
  thumbWrap.className = "card__thumb-wrap";

  if (item.membership) {
    // membership 은 썸네일 자리에 자물쇠 + 배지
    thumbWrap.appendChild(lineIcon("lock", "card__icon"));
  } else if (item.thumbnail) {
    const img = document.createElement("img");
    img.className = "card__thumb";
    img.src = item.thumbnail;
    img.loading = "lazy";
    img.alt = "";
    img.onerror = function () {
      if (this.dataset.fallback) {
        this.classList.add("card__thumb--broken");
      } else {
        this.dataset.fallback = "1";
        this.src = this.src.replace("hqdefault", "mqdefault");
      }
    };
    thumbWrap.appendChild(img);
  }

  if (item.is_premiere && !isEnd) {
    const badge = document.createElement("span");
    badge.className = "card__badge card__badge--premiere gold";   // (v4.11.14) 테두리 대신 금색 배지
    badge.textContent = "PREMIERE";
    thumbWrap.appendChild(badge);
  } else if (isLive) {
    const badge = document.createElement("span");
    badge.className = "card__badge card__badge--live";
    badge.textContent = "LIVE";
    thumbWrap.appendChild(badge);
  } else if (isWatching) {
    const badge = document.createElement("span");
    badge.className = "card__badge card__badge--watching";
    badge.textContent = "대기 중";
    thumbWrap.appendChild(badge);
  } else if (isEnd) {
    const badge = document.createElement("span");
    badge.className = "card__badge card__badge--end";
    badge.textContent = "종료";
    thumbWrap.appendChild(badge);
  }

  // (v3.1.10) 합동 배지 — card__body 는 title+meta 2줄 높이로 고정돼 있어 거기에 3번째
  // 줄을 보태면 flexbox 가 전부 짓눌러 글자가 점처럼 뭉개진다(회귀 재발). 그래서 body
  // 플로우에 넣지 않고, 상태 배지(우측 상단)와 겹치지 않게 썸네일 좌측 상단에 별도 배지로.
  if (isCollab) {
    const collabBadge = document.createElement("span");
    collabBadge.className = "card__badge card__badge--collab card__badge--corner-left";
    collabBadge.textContent = "합동";
    thumbWrap.appendChild(collabBadge);
  }

  a.appendChild(thumbWrap);

  const body = document.createElement("div");
  body.className = "card__body";

  const title = document.createElement("p");
  title.className = "card__title";
  title.textContent = titleWithTranslation(item);
  body.appendChild(title);

  const meta = document.createElement("p");
  meta.className = "card__meta";

  // 시각 표시: live/end 는 actual_start, 나머지는 scheduled_start
  const timeStr = (isLive || isEnd)
    ? (item.actual_start || item.scheduled_start)
    : item.scheduled_start;
  if (timeStr) {
    const timeEl = document.createElement("time");
    timeEl.className = "card__time";
    timeEl.dateTime = timeStr;
    timeEl.textContent = formatKST(timeStr);
    meta.appendChild(timeEl);
  }

  const relSpan = document.createElement("span");
  relSpan.className = "card__rel";
  if (isLive) {
    // actual_start 가 있으면 경과 시간 표시
    relSpan.textContent = item.actual_start ? elapsedLabel(item.actual_start, nowMs) : "방송 중";
  } else if (isEnd) {
    relSpan.textContent = "방송 종료";
  } else if (isWatching) {
    // watching 도 relativeLabel 사용 (대기 중 배지가 상태 표시)
    relSpan.textContent = relativeLabel(item.scheduled_start, nowMs);
    relSpan.classList.toggle("card__rel--prep", relSpan.textContent === "준비중");   // (v4.11.16) 예정 + 30분(v4.11.23, 전 10분)까지 노란 점멸
    relSpan.classList.toggle("card__rel--late", isLate(item.scheduled_start, nowMs));
  } else if (item.scheduled_start) {
    // upcoming/announced
    relSpan.textContent = relativeLabel(item.scheduled_start, nowMs);
    relSpan.classList.toggle("card__rel--prep", relSpan.textContent === "준비중");   // (v4.11.16) 예정 + 30분(v4.11.23, 전 10분)까지 노란 점멸
    if (item.state === "upcoming") {
      relSpan.classList.toggle("card__rel--late", isLate(item.scheduled_start, nowMs));
    }
  } else {
    relSpan.textContent = "곧 시작";
  }
  meta.appendChild(relSpan);

  body.appendChild(meta);
  a.appendChild(body);
  return a;
}

/* ── 레인 헤더 (아바타 + 이름 + 핸들 + 우측 이동 레일) ────────────── */
function buildHeader(channelData) {
  const header = document.createElement("header");
  header.className = "lane__header";

  // .lane__link = 아바타 + 이름 (v4.3.4: 이동 링크가 아니라 트윗 말풍선 토글 — tweets.js 가
  // 클릭을 위임 처리한다. 트윗이 없으면 아무 일도 없다. YouTube/X 이동은 아래 우측 레일.)
  const link = document.createElement("div");
  link.className = "lane__link";
  link.setAttribute("role", "button");
  link.tabIndex = 0;
  link.addEventListener("keydown", (e) => {
    if (e.key === "Enter" || e.key === " ") { e.preventDefault(); link.click(); }
  });

  const avatar = document.createElement("span");
  avatar.className = "lane__avatar";
  if (channelData.avatar) {
    avatar.style.backgroundImage = `url("${avatarSized(channelData.avatar, 176)}")`;
  }
  link.appendChild(avatar);

  const metaWrap = document.createElement("span");
  metaWrap.className = "lane__meta";

  const nameLine = document.createElement("span");
  nameLine.className = "lane__name-line";
  const nameKo = document.createElement("span");
  nameKo.className = "lane__name-ko";
  nameKo.textContent = channelData.name_ko || "";
  const nameOrig = document.createElement("span");
  nameOrig.className = "lane__name-orig";
  nameOrig.textContent = channelData.name || "";
  nameLine.append(nameKo, nameOrig);

  const handle = document.createElement("span");
  handle.className = "lane__handle";
  handle.textContent = channelData.handle ? `@${channelData.handle}` : "";

  metaWrap.append(nameLine, handle);
  link.appendChild(metaWrap);
  header.appendChild(link);

  // (v3.0.2) 우측 세로 이동 레일 — YouTube 채널 · X 계정. 별도 앵커라
  // tweets.js 클릭 위임(.lane__tw/.lane__avatar 만 처리)은 그냥 통과한다.
  const nav = document.createElement("nav");
  nav.className = "lane__nav";
  nav.setAttribute("aria-label", `${channelData.name_ko || "채널"} 바로가기`);

  const ytLink = document.createElement("a");
  ytLink.className = "lane__nav-btn lane__nav-yt";
  ytLink.href = channelData.channel_url || "#";
  ytLink.target = "_blank";
  ytLink.rel = "noopener";
  ytLink.setAttribute("aria-label", "YouTube 채널");
  ytLink.appendChild(svgIcon(YT_ICON_D));

  const xLink = document.createElement("a");
  xLink.className = "lane__nav-btn lane__nav-x";
  // X 핸들 필드가 따로 없어 YouTube 핸들(*_yumemita)을 재사용 — tweets.js _setSrc 와 동일 규칙.
  xLink.href = channelData.handle ? `https://x.com/${channelData.handle}` : "#";
  xLink.target = "_blank";
  xLink.rel = "noopener";
  xLink.setAttribute("aria-label", "X 계정");
  xLink.appendChild(svgIcon(X_ICON_D));

  nav.append(ytLink, xLink);
  header.appendChild(nav);
  return header;
}

/* 예고 시간대 구간 판정(bucketOf 순수 헬퍼 — selfcheck 용). 화면 구성은 timetable.js. */
// KST 캘린더 날짜 문자열("YYYY-MM-DD") — bucketKey 가 "24시간 이내"가 아니라
// "오늘(KST 날짜 일치)"로 정확히 판정하도록. (v3.2 버그: 자정 근처 방송이 24시간
// 이내라는 이유로 다음날 새벽 예정인데도 "오늘"에 잡히던 문제 수정)
function kstDateStr(ms) {
  const f = new Intl.DateTimeFormat("ko-KR", {
    timeZone: "Asia/Seoul", year: "numeric", month: "2-digit", day: "2-digit",
  });
  const p = f.formatToParts(new Date(ms));
  const g = (t) => p.find((x) => x.type === t).value;
  return `${g("year")}-${g("month")}-${g("day")}`;
}

function bucketKey(item, nowMs) {
  if (!item.scheduled_start) return "rest";
  const nowDateStr = kstDateStr(nowMs);
  const startDateStr = kstDateStr(new Date(item.scheduled_start).getTime());
  if (nowDateStr === startDateStr) return "today";
  // 날짜 경계 기준 일수 차 — "Z" 고정 앵커는 두 날짜 모두 동일하게 적용되므로
  // 실제 타임존과 무관하게 캘린더 날짜 차이만 정확히 나온다(time.js relativeLabel 과 동일 기법).
  const nowMidMs = Date.parse(`${nowDateStr}T00:00:00Z`);
  const startMidMs = Date.parse(`${startDateStr}T00:00:00Z`);
  const daysDiff = Math.round((startMidMs - nowMidMs) / DAY_MS);
  if (daysDiff >= 1 && daysDiff <= 7) return "week";
  return "rest";
}

function byScheduledAsc(a, b) {
  if (a.scheduled_start === b.scheduled_start) return 0;
  if (!a.scheduled_start) return 1;
  if (!b.scheduled_start) return -1;
  return new Date(a.scheduled_start).getTime() - new Date(b.scheduled_start).getTime();
}

// (v4a) 레인 아이템 정렬 순수 헬퍼. live 우선순위 보장:
// - live 상태 아이템들 먼저 (ON-AIR zone)
// - 그 다음 end 상태 아이템들 (OFF-AIR zone 내)
// - 그 다음 announced/upcoming/watching (예고 영역)
// 호출부: renderBoard 에서 각 레인마다. 테스트용 export.
export function orderLaneItems(items) {
  const live = items.filter(i => i.state === 'live');
  const ended = items.filter(i => i.state === 'end');
  const pending = items
    .filter(i => i.state === 'announced' || i.state === 'upcoming' || i.state === 'watching')
    .sort(byScheduledAsc);
  // 반환: [live (선택), ended (선택), pending (정렬됨)]
  return { live, ended, pending };
}

// ponytail: bucketOf 순수 헬퍼. selfcheck 에서 테스트용.
export function bucketOf(item, nowMs) {
  return bucketKey(item, nowMs);
}

// ponytail: laneKeys 순수 헬퍼. selfcheck 에서 테스트용.
export function laneKeys(items, channelOrder) {
  const keys = new Set();
  for (const item of items) {
    if (item.channel_key) keys.add(item.channel_key);
    if (Array.isArray(item.collab_with)) item.collab_with.forEach(k => keys.add(k));
  }
  return Array.from(keys).filter(k => channelOrder.includes(k)).sort();
}

/* (v4.1.0) 이후 예고 목록 — 레인(PC 펼침 열 / 모바일 레인) 안의 카드들. 배포판 카드(createCard) 그대로. */
function buildLaterList(items, nowMs, channelData, laneKey) {
  const wrap = document.createElement("div");
  wrap.className = "lane__later";
  if (!items.length) {
    const none = document.createElement("p");
    none.className = "lane__later-none";
    none.textContent = "이후 예고 없음";
    wrap.appendChild(none);
    return wrap;
  }
  for (const it of items) {
    const li = document.createElement("div");
    li.className = "lane__item";
    li.appendChild(createCard(it, nowMs, channelData, laneKey));
    wrap.appendChild(li);
  }
  return wrap;
}

/* 이후 예고 펼침 상태는 #board 의 클래스(board--later-open)로 둔다 — CSS 가 보이기/숨기기를 하므로
   모바일 캐러셀 클론 레인도 자동으로 같이 열리고 닫히며, 재렌더 때도 유지된다. */
let foldWired = false;
function syncFold(boardEl) {
  const open = boardEl.classList.contains("board--later-open");
  boardEl.querySelectorAll(".tt-fold").forEach((b) => b.setAttribute("aria-expanded", String(open)));
}

/* 펼치기 · 접기 애니메이션 — 높이 · 위아래 여백 · 투명도를 0 ↔ 자연 높이로 움직인다.
   PC 는 목록 전체(.tt-later), 모바일은 각 레인의 목록(.lane__later, 캐러셀 클론 포함). 접을 땐 클래스가 빠져도 display 가
   유지되도록 is-closing 을 먼저 붙인다(안 그러면 높이를 재기 전에 사라진다). 움직임 줄이기 설정이면 애니메이션 없이 바로 전환. */
const FOLD_MS = 280;
const FOLD_PROPS = ["height", "marginTop", "paddingTop", "paddingBottom"];
function toggleLater(boardEl) {
  const opening = !boardEl.classList.contains("board--later-open");
  const reduced = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const sel = boardEl.classList.contains("board--tt") && !boardEl.classList.contains("board--cards") ? ".tt-later" : ".lane__later";
  const targets = reduced ? [] : [...boardEl.querySelectorAll(sel)];
  for (const t of targets) {
    if (t.__foldDone) t.__foldDone();   // 진행 중이던 애니메이션은 즉시 마무리
    if (!opening) t.classList.add("is-closing");
  }
  boardEl.classList.toggle("board--later-open");
  syncFold(boardEl);
  for (const t of targets) {
    const cs = getComputedStyle(t);
    const full = { height: t.offsetHeight, marginTop: parseFloat(cs.marginTop) || 0, paddingTop: parseFloat(cs.paddingTop) || 0, paddingBottom: parseFloat(cs.paddingBottom) || 0 };
    if (!full.height) { t.classList.remove("is-closing"); continue; }   // 화면에 안 그려지는 목록(빈 레인 등)은 건너뜀
    const set = (v, op) => { for (const p of FOLD_PROPS) t.style[p] = `${v ? full[p] : 0}px`; t.style.opacity = op; };
    t.style.boxSizing = "border-box";
    t.style.overflow = "hidden";
    set(!opening, opening ? "0" : "1");
    t.getBoundingClientRect();   // 시작 값 확정 (reflow)
    t.style.transition = [...FOLD_PROPS.map((p) => p.replace(/[A-Z]/g, (c) => "-" + c.toLowerCase())), "opacity"].map((p) => `${p} ${FOLD_MS}ms ease`).join(", ");
    set(opening, opening ? "1" : "0");
    const done = () => {
      clearTimeout(timer);
      t.style.cssText = "";
      t.classList.remove("is-closing");
      delete t.__foldDone;
    };
    const timer = setTimeout(done, FOLD_MS + 40);
    t.__foldDone = done;
  }
}
function wireFold(boardEl) {
  if (foldWired) return;
  foldWired = true;
  boardEl.addEventListener("click", (e) => {
    if (!e.target.closest(".tt-fold")) return;
    toggleLater(boardEl);
  });
}

/* (v4.9.6) 탭 제목 라이브 표시 — 라이브가 1건 이상이면 「🔴 LIVE n · 원래 제목」. n = 방송 수(합동 1건 = 1). 같은 값이면 쓰지 않는다 */
let baseTitle = null;
function applyLiveTitle(n) {
  if (baseTitle === null) baseTitle = document.title;
  const t = n > 0 ? `🔴 LIVE ${n} · ${baseTitle}` : baseTitle;
  if (document.title !== t) document.title = t;
}

/**
 * 보드 전체 재구성 (v4.1.0).
 *  PC(≥768px)   : 오늘 타임테이블 + "이후 예고" 펼치기(방송인별 네임플레이트 · 카드 5열)
 *  모바일(<768px): 방송인 1명씩 가로 슬라이드(현행) — 네임플레이트 · 오늘 카드 · 이후 예고 펼치기
 * @param {HTMLElement} boardEl
 * @param {Object} preview - {channel_order, channels, items}
 * @param {number} nowMs
 * @param {Object|null} archive - preview_archive.json (오늘 이미 끝난 방송 표시용, 없어도 됨)
 */
export function renderBoard(boardEl, preview, nowMs = Date.now(), archive = null) {
  closeCardPop();
  boardEl.innerHTML = "";

  const channelOrder = preview.channel_order || FALLBACK_CHANNEL_ORDER;
  const channels = {};
  for (const key of channelOrder) {
    const c = { ...(FALLBACK_CHANNELS[key] || {}), ...((preview.channels || {})[key] || {}) };
    if (c.name || c.name_ko) channels[key] = c;
  }
  const order = channelOrder.filter((k) => channels[k]);

  const cls = classify(preview.items, archive && archive.items, nowMs, order);
  const ctx = { ...cls, nowMs, order, channels };
  boardEl.__ttDe = cls.de;
  setWeekData({ ...cls, nowMs, order, channels }, preview.items, archive && archive.items);   // (v4.9.6) 모바일 표 시트가 쓸 마지막 데이터

  // 이후 예고 — 합동은 참여 멤버 전원 레인에 팬아웃 (v3 와 같은 규칙)
  const laterBy = {};
  for (const it of cls.later) for (const k of itemKeys(it, order)) (laterBy[k] ||= []).push(it);
  const counts = { total: cls.later.length, byKey: Object.fromEntries(order.map((k) => [k, (laterBy[k] || []).length])) };

  const phone = mqlPhone.matches;
  const cards = !phone && currentView() === "cards";
  boardEl.classList.toggle("board--tt", !phone);
  boardEl.classList.toggle("board--cards", cards);
  ctx.view = cards ? "cards" : "table";
  ctx.onViewChange = phone ? null : (v) => { boardEl.__focusTab = true; setViewMode(v); };

  if (cards) {
    // 카드 보기: 모바일 레인(네임플레이트 + 오늘 카드)을 5열로 나란히. 펼치기 버튼은 하나이고 5인 전원의 이후 예고를 함께 연다.
    const sec = document.createElement("section");
    sec.className = "tt tt--cards";
    sec.appendChild(buildBoardHead(ctx));
    const grid = document.createElement("div");
    grid.className = "cards-board";
    for (const key of order) {
      const lane = document.createElement("section");
      lane.className = "lane";
      lane.dataset.channel = key;
      lane.appendChild(buildHeader(channels[key]));
      lane.appendChild(buildTodayCards(ctx, key, { compact: true }));
      lane.appendChild(buildLaterList(laterBy[key] || [], nowMs, channels[key], key));
      grid.appendChild(lane);
    }
    // (v4.11.18b) 오늘 예고 영역을 5레인 모두 가장 많은 칸 수만큼 — 칸이 3개 이상인 레인의 카드가 잘려 보이지 않고(접힘 · 펼침 모두),
    // 펼친 목록도 5레인이 같은 높이에서 시작한다(timetable.css --slots)
    const slotsOf = (lane) => lane.querySelectorAll(".tt-today__stack > .tcard, .tt-today__stack > .tt-today__none, .tt-today__tmr > .tcard").length;
    grid.style.setProperty("--slots", String(Math.max(2, ...[...grid.children].map(slotsOf))));
    sec.appendChild(grid);
    if (counts.total) sec.appendChild(buildFoldButton(counts, ctx, { perMember: true }));
    boardEl.appendChild(sec);
  } else if (!phone) {
    boardEl.appendChild(buildTimetable(ctx));
    // (v4.9.6) 이후 예고 = 이번주 표 + 먼 미래 표 (표 보기만). 0건이면 버튼도 표도 없다. 카드 보기 · 모바일은 위의 목록 그대로
    const plan = planLater(preview.items, archive && archive.items, nowMs, order);
    const pc = laterCounts(plan);
    if (pc.total) {
      boardEl.appendChild(buildFoldButton({ total: pc.total }, ctx, { summary: `이번주 ${pc.week} · 먼 미래 ${pc.rest}` }));
      boardEl.appendChild(buildLaterTables(ctx, plan));
    }
  } else {
    for (const key of order) {
      const lane = document.createElement("section");
      lane.className = "lane";
      lane.dataset.channel = key;
      lane.appendChild(buildHeader(channels[key]));
      lane.appendChild(buildTodayCards(ctx, key));
      if ((laterBy[key] || []).length) {       // 이 멤버의 이후 예고가 0건이면 펼치기 버튼도 목록도 숨김
        lane.appendChild(buildFoldButton({ total: laterBy[key].length }, ctx));
        lane.appendChild(buildLaterList(laterBy[key], nowMs, channels[key], key));
      }
      boardEl.appendChild(lane);
    }
  }
  for (const key of order) sampleLaneColor(avatarSized(channels[key].avatar, 176), boardEl.querySelector(`.lane[data-channel="${key}"]`));
  // (v4.9.6) 라이브 레인 효과 — 지금 방송 중인 멤버(합동 참여자 포함)의 레인에 lane--live(테두리 글로우는 카드 보기 · 모바일만, timetable.css). 모바일 캐러셀 클론이 같이 복제하도록 initMobileCarousel 전에
  for (const e of cls.live) for (const k of itemKeys(e.item, order)) {
    boardEl.querySelectorAll(`.lane[data-channel="${CSS.escape(k)}"]`).forEach((l) => l.classList.add("lane--live"));
  }

  wireFold(boardEl);
  syncFold(boardEl);
  applyTimetableMarquees(boardEl);
  applyMarquees(boardEl);
  carouselBoard = boardEl;
  initMobileCarousel(boardEl);
  if (boardEl.__focusTab) {   // 탭을 눌러 다시 그렸다면 키보드 포커스를 새 탭으로 되돌린다
    boardEl.__focusTab = false;
    const t = boardEl.querySelector('.vt__btn[aria-selected="true"]');
    if (t) t.focus();
  }
  applyLiveTitle(cls.live.length);   // (v4.9.6) 탭 제목에 라이브 수 표시
}

/* 제목이 카드 폭을 넘치면 흐르는 marquee 로 전환 (PC). 줄바꿈되는 모바일은
   scrollWidth ≈ clientWidth 라 자동으로 건너뜀. */
function applyMarquees(boardEl) {
  for (const t of boardEl.querySelectorAll(".card__title, .tcard__ti")) {   // (v4.1.0) 모바일 오늘 카드 제목(.tcard__ti)도 같은 marquee
    if (t.classList.contains("card__title--marquee")) continue;
    if (t.scrollWidth - t.clientWidth <= 4) continue;   // 넘치지 않으면 그대로

    const text = t.textContent;
    t.textContent = "";
    const track = document.createElement("span");
    track.className = "card__title-track";
    const a = document.createElement("span");
    a.textContent = text;
    const b = document.createElement("span");
    b.textContent = text;
    b.setAttribute("aria-hidden", "true");
    track.append(a, b);
    t.appendChild(track);
    t.classList.add("card__title--marquee");

    // 한 벌 폭(+ padding-right 2.5rem ≈ 40px) 기준 ~55px/s 로 흐르게 → 길수록 오래
    const copyW = a.getBoundingClientRect().width + 40;
    t.style.setProperty("--marquee-dur", `${Math.max(6, Math.round(copyW / 55))}s`);
  }
}

/* ─── 모바일 캐러셀 (방송인 1명씩 가로 스와이프 · 5명 무한 회전) ───────────
   폰(<768px)에서만. 태블릿/데스크톱(≥768px)은 클론/도트 없이 5열 그리드 그대로.
   위치 계산은 폭이 아니라 실제 DOM 기하( getBoundingClientRect )로 해서
   좌우 패딩·옆 유닛 미리보기(peek)·gap 이 있어도 정확히 한 칸씩 스냅. */

let activeIdx = 0;                 // 마지막으로 보던 방송인 (재렌더/회전 넘어가도 유지)
// (v4.11.7) 보던 멤버 기억 — 키 mew.lane.last, 값 = 채널 키. 페이지를 새로 열면 그 멤버부터 연다(저장소를 못 쓰면 처음부터).
const LANE_LAST_KEY = "mew.lane.last";
let laneRestored = false;   // 페이지당 첫 initMobileCarousel 에서만 저장값을 읽는다
// (마이크로 인터랙션) 첫 방문 힌트 — 이 브라우저에서 처음 한 번만 레인들이 살짝 밀렸다 돌아오며 다음 멤버가 밝아진다.
// 직접 넘겨 본 뒤에도 기록한다. 저장소를 못 쓰면 이 페이지를 연 동안 한 번만.
const LANE_HINT_KEY = "mew.tip.lane-swipe";
let laneHintDone = false;
const calmMotion = () => !!(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);
function laneHintSeen() {
  if (laneHintDone) return true;
  try { return localStorage.getItem(LANE_HINT_KEY) === "1"; } catch { return false; }
}
function markLaneHint() {
  laneHintDone = true;
  try { localStorage.setItem(LANE_HINT_KEY, "1"); } catch { /* 이 페이지를 연 동안만 */ }
}
let carouselBoard = null;
const mqlPhone = window.matchMedia("(max-width: 767px)");
mqlPhone.addEventListener("change", () => {
  if (carouselBoard) initMobileCarousel(carouselBoard);
});

function clearCarousel(boardEl) {
  boardEl.querySelectorAll(".lane--clone").forEach((n) => n.remove());
  boardEl.querySelectorAll(".lane").forEach((l) => { l.classList.remove("lane--active"); l.inert = false; });
  boardEl.classList.remove("board--carousel");
  if (boardEl._carouselCleanup) { boardEl._carouselCleanup(); boardEl._carouselCleanup = null; }
  const dots = document.getElementById("pager-dots");
  if (dots) { dots.innerHTML = ""; dots.hidden = true; }
}

function initMobileCarousel(boardEl) {
  clearCarousel(boardEl);
  if (!mqlPhone.matches) return;

  const reals = [...boardEl.querySelectorAll(".lane")];
  const n = reals.length;
  if (n < 2) return;
  // (v4.6.4) 레인이 모두 보드 직속일 때만(= 모바일 구성) 만든다. PC → 모바일로 폭이 바뀌면 이 파일의 경계 리스너(mqlPhone)가
  // main.js 의 다시 그리기보다 먼저 돌아, 아직 PC 구성(레인이 .tt-later 등 안쪽)인 보드에 복제를 끼우다 insertBefore NotFoundError 가 났다.
  // 여기서 돌아가면 바로 뒤 main.js 의 paintBoard → renderBoard 가 모바일 구성으로 다시 그리며 이 함수를 다시 부른다.
  if (reals.some((l) => l.parentElement !== boardEl)) return;

  boardEl.classList.add("board--carousel");

  // 앞뒤에 클론 1개씩 → 끝에서 반대편으로 순간이동해 무한 회전
  const headClone = reals[n - 1].cloneNode(true);   // 맨 앞에 '마지막' 방송인
  const tailClone = reals[0].cloneNode(true);       // 맨 뒤에 '처음' 방송인
  for (const c of [headClone, tailClone]) {
    c.classList.add("lane--clone");
    c.setAttribute("aria-hidden", "true");
  }
  boardEl.insertBefore(headClone, reals[0]);
  boardEl.appendChild(tailClone);

  // DOM 순서: [headClone(=마지막), real0..real(n-1), tailClone(=처음)]
  const slides = () => [...boardEl.querySelectorAll(".lane")];
  const padLeft = () => {
    const v = parseFloat(getComputedStyle(boardEl).scrollPaddingLeft);
    return Number.isFinite(v) ? v : 42;   // CSS: calc(--m-pad 1rem + --m-peek 26px)
  };

  // 스냅 기준선(보드 왼쪽 + scroll-padding-left)에 슬라이드 di 의 왼쪽을 맞추는 scrollLeft
  const targetFor = (di) => {
    const s = slides()[di];
    if (!s) return boardEl.scrollLeft;
    const off = s.getBoundingClientRect().left - boardEl.getBoundingClientRect().left - padLeft();
    return boardEl.scrollLeft + off;
  };
  const goDom = (di, smooth) => {
    const left = targetFor(di);
    if (smooth) boardEl.scrollTo({ left, behavior: "smooth" });
    else boardEl.scrollLeft = left;
  };
  const jumpReal = (i) => goDom(i + 1, false);
  const glideReal = (i) => goDom(i + 1, true);

  // 현재 스냅된 슬라이드의 DOM 인덱스 (기준선에 가장 가까운 것)
  const currentDom = () => {
    const base = boardEl.getBoundingClientRect().left + padLeft();
    let bi = 0, bd = Infinity;
    slides().forEach((s, di) => {
      const d = Math.abs(s.getBoundingClientRect().left - base);
      if (d < bd) { bd = d; bi = di; }
    });
    return bi;
  };

  // (v4.1.0) 지금 보고 있는 레인만 동작한다 — 좌우에 비쳐 보이는 레인의 스크롤바 · 클릭(트윗 배지 · 카드 · 펼치기 버튼)이
  // 의도치 않게 반응하지 않게 inert 로 동작만 막는다(겉모양 · 스크롤바 표시는 그대로 — 바꾸면 카드 폭이 움찔거린다). 옆 레인은 드래그/스와이프의 시작점으로는 쓸 수 있다(보드가 받음).
  let markedDi = -1;
  const markActive = () => {
    const di = currentDom();
    if (di === markedDi) return;
    markedDi = di;
    slides().forEach((s, i) => { const on = i === di; s.classList.toggle("lane--active", on); s.inert = !on; });
  };

  // (v4.11.7) 저장된 멤버가 있으면 그 자리로 — 같은 채널 키를 못 찾으면 그대로 둔다
  if (!laneRestored) {
    laneRestored = true;
    try {
      const saved = localStorage.getItem(LANE_LAST_KEY);
      const idx = saved ? reals.findIndex((l) => l.dataset.channel === saved) : -1;
      if (idx >= 0) activeIdx = idx;
    } catch { /* 저장소를 못 쓰면 처음부터 */ }
  }
  activeIdx = ((activeIdx % n) + n) % n;
  jumpReal(activeIdx);                                  // 즉시
  markActive();
  requestAnimationFrame(() => { jumpReal(activeIdx); markActive(); });     // 레이아웃 후
  setTimeout(() => { jumpReal(activeIdx); markActive(); }, 60);            // 스냅 보정 후 (rAF 미실행 대비)

  // 도트 인디케이터
  const dots = document.getElementById("pager-dots");
  const setActiveDot = (i) => {
    dots?.querySelectorAll(".dot").forEach((d, di) => d.classList.toggle("dot--on", di === i));
  };
  if (dots) {
    dots.hidden = false;
    dots.innerHTML = "";
    dots.appendChild(createPlayerButton("player-btn--dock"));   // (v4.2.0) 멤버 아이콘 줄 맨 왼쪽
    dots.appendChild(createWeekButton());                       // (v4.9.6) 맨 오른쪽 = 이번주 · 먼 미래 표 시트
    reals.forEach((lane, i) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "dot";
      const key = lane.dataset.channel;
      if (key) btn.dataset.channel = key;
      if (lane.classList.contains("lane--live")) btn.classList.add("dot--live");   // (v4.9.6) 방송 중인 멤버 점 = 빨간 링
      // 아바타 색이 이미 샘플링됐으면 그 값, 아니면 나중에 sampleLaneColor 가 채움
      const c = getComputedStyle(lane).getPropertyValue("--lane-color").trim();
      if (c) btn.style.setProperty("--lane-color", c);
      // (v4.1.0) 도트도 멤버 프로필 이미지로 — 레인 헤더 아바타와 같은 이미지
      const av = lane.querySelector(".lane__avatar");
      if (av && av.style.backgroundImage) btn.style.backgroundImage = av.style.backgroundImage;
      btn.setAttribute(
        "aria-label",
        (lane.querySelector(".lane__name-ko")?.textContent || `${i + 1}번`) + " 보기"
      );
      btn.addEventListener("click", () => glideReal(i));
      dots.appendChild(btn);
    });
    setActiveDot(activeIdx);
  }

  // 스크롤: active 갱신 + 클론에 닿으면 멈춘 뒤 반대편 실제 슬라이드로 순간이동
  let settle = null;
  const onScroll = () => {
    markActive();
    const di = currentDom();
    let real = di - 1;
    if (real < 0) real = n - 1;
    else if (real > n - 1) real = 0;
    if (real !== activeIdx) {
      activeIdx = real;
      // (v4.11.7) 보던 멤버를 기억한다 — 저장소를 못 쓰면 무시
      try {
        const ch = reals[real] && reals[real].dataset.channel;
        if (ch) localStorage.setItem(LANE_LAST_KEY, ch);
      } catch { /* 이 페이지 동안만 */ }
      setActiveDot(real);
      // (마이크로 인터랙션) 다른 멤버로 넘어가면 그 점이 톡 튀어오르고 짧게 진동
      const dot = dots?.querySelectorAll(".dot")[real];
      if (dot && !calmMotion()) { dot.classList.remove("dot--pop"); void dot.offsetWidth; dot.classList.add("dot--pop"); }
      vibrate(6);
      markLaneHint();
    }

    clearTimeout(settle);
    settle = setTimeout(() => {
      if (drag || glideRaf) return;          // 드래그 · 놓은 뒤 미끄러지는 중에는 클론 → 실제 순간이동을 미룬다
      const d = currentDom();
      if (d <= 0) jumpReal(n - 1);
      else if (d >= n + 1) jumpReal(0);
    }, 90);
  };
  boardEl.addEventListener("scroll", onScroll, { passive: true });

  // (v4.1.0) 마우스 드래그로도 넘긴다 (터치는 기본 스크롤·스냅). 5px 이상 끌었으면 그 클릭은 카드·링크 이동으로 치지 않는다.
  // (마이크로 인터랙션) 놓으면 놓은 자리에서 감속하며 가장 가까운 유닛으로(빠르게 튕겼으면 다음 유닛으로) 이어서 미끄러진다.
  // 스냅(board--dragging 이 끄고 있음)은 미끄러짐이 끝난 뒤에 다시 켠다 — 놓자마자 켜면 브라우저 스냅이 툭 끌어당긴다.
  let drag = null, dragMoved = false, suppressClick = false, glideRaf = 0;
  const glideTo = (di) => {
    cancelAnimationFrame(glideRaf);
    const from = boardEl.scrollLeft, dist = targetFor(di) - from;
    const done = () => { glideRaf = 0; boardEl.classList.remove("board--dragging"); onScroll(); };
    if (calmMotion() || Math.abs(dist) < 1) { boardEl.scrollLeft = from + dist; done(); return; }
    const T = Math.min(420, Math.max(220, Math.abs(dist) * 1.2)), t0 = performance.now();
    const step = (now) => {
      const p = Math.min(1, (now - t0) / T);
      boardEl.scrollLeft = from + dist * (1 - Math.pow(1 - p, 3));
      if (p < 1) glideRaf = requestAnimationFrame(step); else done();
    };
    glideRaf = requestAnimationFrame(step);
  };
  const onDown = (e) => {
    if (e.pointerType !== "mouse" || e.button !== 0) return;
    if (glideRaf) { cancelAnimationFrame(glideRaf); glideRaf = 0; }
    drag = { x: e.clientX, s: boardEl.scrollLeft, di: currentDom(), pts: [{ x: e.clientX, t: e.timeStamp }] };
    dragMoved = false;
  };
  const onMove = (e) => {
    if (!drag) return;
    const dx = e.clientX - drag.x;
    if (!dragMoved && Math.abs(dx) > 5) { dragMoved = true; boardEl.classList.add("board--dragging"); }
    if (dragMoved) {
      e.preventDefault();
      boardEl.scrollLeft = drag.s - dx;
      drag.pts.push({ x: e.clientX, t: e.timeStamp });
      if (drag.pts.length > 5) drag.pts.shift();
    }
  };
  const onUp = (e) => {
    if (!drag) return;
    const moved = dragMoved, g = drag;
    drag = null;
    dragMoved = false;
    if (!moved) return;
    suppressClick = true;
    setTimeout(() => { suppressClick = false; }, 0);
    const p0 = g.pts[0], p1 = g.pts[g.pts.length - 1];
    const v = p1.t > p0.t && e.timeStamp - p1.t < 80 ? (p1.x - p0.x) / (p1.t - p0.t) : 0;   // px/ms. 멈췄다 놓았으면 0
    let di = currentDom();
    if (Math.abs(v) > 0.4 && di === g.di) di += v < 0 ? 1 : -1;   // 빠르게 튕겼는데 아직 옆 유닛에 못 미쳤으면 그쪽으로
    glideTo(Math.max(0, Math.min(n + 1, Math.max(g.di - 1, Math.min(g.di + 1, di)))));   // 클론에 닿으면 settle 이 실제로 옮김
  };
  const onClickCapture = (e) => { if (suppressClick) { e.preventDefault(); e.stopPropagation(); } };
  const onDragStart = (e) => e.preventDefault();   // 링크·이미지 기본 끌기 방지
  boardEl.addEventListener("pointerdown", onDown);
  boardEl.addEventListener("click", onClickCapture, true);
  boardEl.addEventListener("dragstart", onDragStart);
  window.addEventListener("pointermove", onMove);
  window.addEventListener("pointerup", onUp);
  window.addEventListener("pointercancel", onUp);

  const onResize = () => jumpReal(activeIdx);
  window.addEventListener("resize", onResize);

  // (마이크로 인터랙션) 첫 방문 힌트 — 이 브라우저에서 처음 한 번만. 레인 전체가 왼쪽으로 44px 밀렸다 돌아오고 다음 멤버 레인이 잠깐 밝아진다
  let hintT = 0;
  if (!laneHintSeen() && !calmMotion()) {
    hintT = setTimeout(() => {
      if (laneHintSeen() || document.hidden || drag || !boardEl.classList.contains("board--carousel")) return;
      markLaneHint();
      for (const s of slides()) s.animate([{ transform: "translateX(0)" }, { transform: "translateX(-44px)", offset: 0.4 }, { transform: "translateX(0)" }],
        { duration: 900, easing: "cubic-bezier(.4,0,.2,1)" });
      const next = slides()[currentDom() + 1];
      if (next) { next.classList.remove("lane--peek"); void next.offsetWidth; next.classList.add("lane--peek"); }
    }, 900);
  }

  boardEl._carouselCleanup = () => {
    boardEl.removeEventListener("scroll", onScroll);
    boardEl.removeEventListener("pointerdown", onDown);
    boardEl.removeEventListener("click", onClickCapture, true);
    boardEl.removeEventListener("dragstart", onDragStart);
    window.removeEventListener("pointermove", onMove);
    window.removeEventListener("pointerup", onUp);
    window.removeEventListener("pointercancel", onUp);
    boardEl.classList.remove("board--dragging");
    window.removeEventListener("resize", onResize);
    clearTimeout(settle);
    cancelAnimationFrame(glideRaf);
    clearTimeout(hintT);
  };
}

/**
 * (v4.11.7) 「업데이트 지연」 표기 삭제 — 실패 안내는 js/netrecover.js · main.js 의 #net-alert 가 맡는다.
 * @param {HTMLElement} footEl
 * @param {Object} schedule
 */
export function renderFooter(footEl, schedule) {
  const updatedSpan = footEl.querySelector("#foot-updated");

  if (updatedSpan) {
    const gen = schedule && schedule.generated_at;
    updatedSpan.textContent = gen ? `업데이트: ${formatKST(gen)}` : "업데이트: --/-- --:--";
  }
}

/**
 * v3 카운트다운 갱신 (재렌더 필요 시 true 반환 — v4.1.0: 오늘 구간이 끝났을 때).
 * @param {HTMLElement} boardEl
 * @param {number} nowMs
 */
export function updateCountdowns(boardEl, nowMs = Date.now()) {
  for (const cardEl of boardEl.querySelectorAll(".card")) {
    const relSpan = cardEl.querySelector(".card__rel");
    const timeEl = cardEl.querySelector(".card__time");
    if (!relSpan || !timeEl || !timeEl.dateTime) continue;

    // assumed_live 는 "방송 중 (추정)" 고정 · (v4.11.14) 취소된 예고는 「취소됨」 고정
    if (cardEl.classList.contains("card--sched-live") || cardEl.classList.contains("card--cx")) continue;

    // live: elapsedLabel / 나머지: relativeLabel
    if (cardEl.classList.contains("card--live")) {
      relSpan.textContent = elapsedLabel(timeEl.dateTime, nowMs);
    } else if (cardEl.classList.contains("card--end")) {
      relSpan.textContent = "방송 종료";
    } else {
      // announced/upcoming/watching — (v4.11.23) 플랫폼 예고는 지난 뒤 「HH:mm 예고」(지각 · 준비중 아님)
      relSpan.textContent = cardEl.dataset.platform ? platformRel(timeEl.dateTime, nowMs) : relativeLabel(timeEl.dateTime, nowMs);
      relSpan.classList.toggle("card__rel--prep", relSpan.textContent === "준비중");   // (v4.11.16) 예정 + 30분(v4.11.23, 전 10분)까지 노란 점멸
      // announced 는 late 토글 스킵, upcoming/watching 은 토글
      if (!cardEl.classList.contains("card--announced")) {
        relSpan.classList.toggle("card__rel--late", isLate(timeEl.dateTime, nowMs));
      }
    }
  }
  // 타임테이블: 지금 선 · 카운트다운 링 갱신. 오늘 구간(04:00)이 바뀌었으면 true → 호출부가 재렌더
  return tickTimetable(boardEl, nowMs);
}
