/**
 * Self-check for time.js v3 — run with: node src/frontend/js/time.selfcheck.mjs
 */
import assert from 'node:assert';
import { formatKST, relativeLabel, elapsedLabel, isLate, latePhase, platformName, kstHM, platformRel } from './time.js';

// 기준 시각: 2026-09-09T06:00:00Z (KST: 2026-09-09 15:00:00)
const baseNowMs = new Date('2026-09-09T06:00:00Z').getTime();

console.log('Testing formatKST...');
{
  // 기본: MM/DD HH:mm
  const result = formatKST('2026-09-09T06:00:00Z');
  assert(result === '09/09 15:00', `Expected '09/09 15:00', got '${result}'`);

  // full 옵션: YYYY-MM-DD HH:mm
  const fullResult = formatKST('2026-09-09T06:00:00Z', { full: true });
  assert(fullResult === '2026-09-09 15:00', `Expected '2026-09-09 15:00', got '${fullResult}'`);

  console.log('✓ formatKST passed');
}

console.log('Testing relativeLabel - 지각(> +30분) · 준비중(0~30분)...');
{
  // (v4.11.23) 31분 지난 시점: 2026-09-09T05:29:00Z → 지각
  const result = relativeLabel('2026-09-09T05:29:00Z', baseNowMs);
  assert(result === '31분 지각', `Expected '31분 지각', got '${result}'`);
  // (v4.11.23) 5분 · 20분 지남 → 준비중 · 정확히 30분 지남 → 준비중
  assert(relativeLabel('2026-09-09T05:55:00Z', baseNowMs) === '준비중', '+5분 = 준비중');
  assert(relativeLabel('2026-09-09T05:40:00Z', baseNowMs) === '준비중', '+20분 = 준비중');
  assert(relativeLabel('2026-09-09T05:30:00Z', baseNowMs) === '준비중', '정확히 30분 지남 = 준비중');
  const t0 = Date.parse('2026-09-09T06:00:00Z');
  assert(latePhase(t0, t0).phase === 'before', 'latePhase 정각 = before');
  assert(latePhase(t0, t0 + 1000).phase === 'prep', 'latePhase 1초 = prep');
  assert(latePhase(t0, t0 + 1800000).phase === 'prep', 'latePhase 30분 = prep');
  const L = latePhase(t0, t0 + 1800001 + 120000);
  assert(L.phase === 'late' && L.lateMin === 32, 'latePhase 32분 = late 32');

  console.log('✓ 지각 case passed');
}

console.log('Testing relativeLabel - < 60초...');
{
  // 30초 남은 시점: 2026-09-09T06:00:30Z
  const result = relativeLabel('2026-09-09T06:00:30Z', baseNowMs);
  assert(result === '곧 시작', `Expected '곧 시작', got '${result}'`);

  console.log('✓ < 60초 case passed');
}

console.log('Testing relativeLabel - 오늘(같은 KST 날짜)...');
{
  // 2시간 30분 후: 2026-09-09T08:30:00Z (KST: 2026-09-09 17:30)
  const result = relativeLabel('2026-09-09T08:30:00Z', baseNowMs);
  assert(result === '2시간 30분 후', `Expected '2시간 30분 후', got '${result}'`);

  // 5분만 남은 경우 (같은 날, h=0)
  const result2 = relativeLabel('2026-09-09T06:05:00Z', baseNowMs);
  assert(result2 === '5분 후', `Expected '5분 후', got '${result2}'`);

  // 1시간만 남은 경우 (같은 날, m=0)
  const result3 = relativeLabel('2026-09-09T07:00:00Z', baseNowMs);
  assert(result3 === '1시간 후', `Expected '1시간 후', got '${result3}'`);

  console.log('✓ 오늘 case passed');
}

console.log('Testing relativeLabel - 7일 이내(오늘 아님)...');
{
  // 2일 후: 2026-09-11T15:00:00Z (KST 기준)
  // UTC 로는 2026-09-11T06:00:00Z
  const result = relativeLabel('2026-09-11T06:00:00Z', baseNowMs);
  // 2026-09-11 06:00 UTC - 2026-09-09 06:00 UTC = 2일
  // D-n 에서 n = ceil(2일) = 2, 시각은 KST 15:00
  assert(result === 'D-2 15:00', `Expected 'D-2 15:00', got '${result}'`);

  console.log('✓ 7일 이내 case passed');
}

console.log('Testing relativeLabel - 그 외(7일 이상)...');
{
  // 30일 후: 2026-10-09T06:00:00Z
  const result = relativeLabel('2026-10-09T06:00:00Z', baseNowMs);
  assert(result === '2026-10-09 15:00', `Expected '2026-10-09 15:00', got '${result}'`);

  console.log('✓ 7일 이상 case passed');
}

console.log('Testing platformRel / platformName (v4.11.23)...');
{
  // 플랫폼 예고: 시작 전 = 카운트다운, +40분 = 「HH:mm 예고」(지각 아님). 2026-09-09T05:20:00Z = KST 14:20
  const ss = '2026-09-09T05:20:00Z';
  assert(platformRel(ss, Date.parse('2026-09-09T05:00:00Z')) === relativeLabel(ss, Date.parse('2026-09-09T05:00:00Z')), '시작 전 = 카운트다운');
  assert(platformRel(ss, Date.parse('2026-09-09T06:00:00Z')) === '14:20 예고', `+40분 = 14:20 예고, got ${platformRel(ss, Date.parse('2026-09-09T06:00:00Z'))}`);
  assert(platformRel(ss, Date.parse('2026-09-09T05:20:00Z')) === '14:20 예고', '정각 = 예고 표시');
  assert(kstHM(ss) === '14:20', `kstHM got ${kstHM(ss)}`);
  assert(platformName('instagram') === 'INSTAGRAM' && platformName('twitcasting') === 'TWITCASTING', 'platformName 대문자');
  console.log('✓ platformRel passed');
}

console.log('Testing elapsedLabel...');
{
  // actual_start 2026-09-09T05:45:00Z, now = baseNowMs (2026-09-09T06:00:00Z)
  // 경과: 15분
  const result = elapsedLabel('2026-09-09T05:45:00Z', baseNowMs);
  assert(result === '방송 중 (15분)', `Expected '방송 중 (15분)', got '${result}'`);

  console.log('✓ elapsedLabel passed');
}

console.log('Testing isLate...');
{
  // (v4.11.23) 31분 지남 → true (준비 30분 넘김)
  const isLate1 = isLate('2026-09-09T05:29:00Z', baseNowMs);
  assert(isLate1 === true, `Expected true, got ${isLate1}`);

  // 2분 지남 (30분 이내) → false
  const isLate2 = isLate('2026-09-09T05:58:00Z', baseNowMs);
  assert(isLate2 === false, `Expected false, got ${isLate2}`);

  console.log('✓ isLate passed');
}

console.log('\n✅ All tests passed!');
