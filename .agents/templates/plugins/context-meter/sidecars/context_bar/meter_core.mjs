import { execFile } from 'node:child_process';
import { closeSync, existsSync, openSync, readdirSync, readSync, realpathSync, statSync } from 'node:fs';
import { homedir } from 'node:os';
import { isAbsolute, join, resolve as resolvePath, sep } from 'node:path';

export const DEFAULT_CAPACITY = 1_000_000;
export const WARN_TOKENS = 450_000;
export const YELLOW_PCT = 45.0;
export const ORANGE_PCT = 60.0;
export const RED_PCT = 80.0;
export const TRANSCRIPT_TAIL_BYTES = 262_144;
export const TRANSCRIPT_MAX_SCAN_BYTES = 4 * 1024 * 1024;

const ID_RE = /^[0-9a-f-]{8,}$/i;
const SAFE_CONV_RE = /^[A-Za-z0-9._-]{1,128}$/;

export function isValidConversationId(id) {
  return typeof id === 'string' && id !== '.' && !id.includes('..') && (ID_RE.test(id) || SAFE_CONV_RE.test(id));
}

export function inferCapacity(modelName = '', explicitCapacity = null) {
  const num = Number(explicitCapacity);
  if (Number.isFinite(num) && num > 0) return Math.floor(num);
  const envCap = Number(process.env.CONTEXT_METER_CAPACITY);
  if (Number.isFinite(envCap) && envCap > 0) return Math.floor(envCap);
  const low = String(modelName || '').trim().toLowerCase();
  if (!low || low === 'auto') return DEFAULT_CAPACITY;
  if (low.includes('2m')) return 2_000_000;
  if (low.includes('1m')) return 1_000_000;
  if (low.includes('200k')) return 200_000;
  if (low.includes('claude')) return 200_000;
  return DEFAULT_CAPACITY;
}

export function classifyUsage(usedTokens, capacity = DEFAULT_CAPACITY) {
  const safeUsed = Math.max(0, Math.floor(Number(usedTokens) || 0));
  const safeCap = Math.max(1, Math.floor(Number(capacity) || DEFAULT_CAPACITY));
  const rawPct = (safeUsed / safeCap) * 100;
  const percent = Math.round(rawPct * 10) / 10;

  let level = 'green';
  let label = 'Normal';
  let labelTh = 'ปกติ';
  let adviceTh = 'บริบทปกติ • เตือนที่ 450K/45% → มาก 60% → วิกฤต 80%';
  if (rawPct >= RED_PCT) {
    level = 'red';
    label = 'Critical (≥80%)';
    labelTh = 'วิกฤต';
    adviceTh = 'บริบทวิกฤต แนะนำหยุดงานใหญ่และรัน /handoff ทันที';
  } else if (rawPct >= ORANGE_PCT) {
    level = 'orange';
    label = 'High (≥60%)';
    labelTh = 'มาก';
    adviceTh = 'ใช้ความจำมากแล้ว (≥60%) แนะนำเริ่ม /handoff หรือพิมพ์ /compact';
  } else if (rawPct >= YELLOW_PCT || safeUsed >= WARN_TOKENS) {
    level = 'yellow';
    label = 'Warning (≥450K / 45%)';
    labelTh = 'เตือน';
    adviceTh = 'เตือน: ผ่าน 450K/45% กำลังเข้าใกล้ระดับมาก (60%) แนะนำเตรียม /handoff';
  }

  return {
    usedTokens: safeUsed,
    capacity: safeCap,
    percent,
    level,
    label,
    labelTh,
    adviceTh,
    warning: level !== 'green',
    approachingOrange: level === 'yellow',
    thresholds: { warnTokens: WARN_TOKENS, yellowPct: YELLOW_PCT, orangePct: ORANGE_PCT, redPct: RED_PCT },
  };
}

export function classifyRemainingQuota(remainingPct) {
  const pct = Number(remainingPct);
  if (!Number.isFinite(pct)) return 'green';
  if (pct <= 10) return 'red';
  if (pct <= 20) return 'orange';
  if (pct <= 40) return 'yellow';
  return 'green';
}

export function formatResetCountdown(resetTimeIso, nowMs = Date.now()) {
  if (!resetTimeIso || typeof resetTimeIso !== 'string') return '';
  const ts = Date.parse(resetTimeIso);
  if (!Number.isFinite(ts)) return '';
  const diffMin = Math.max(0, Math.round((ts - nowMs) / 60000));
  if (diffMin <= 0) return 'now';
  const days = Math.floor(diffMin / (60 * 24));
  const hours = Math.floor((diffMin % (60 * 24)) / 60);
  const mins = diffMin % 60;
  if (days > 0) return `${days}d ${hours}h`;
  if (hours > 0) return `${hours}h ${mins}m`;
  return `${mins}m`;
}

export function parseAgyUsageJson(rawText, nowMs = Date.now()) {
  let payload;
  try {
    payload = JSON.parse(String(rawText || ''));
  } catch {
    return { available: false, reason: 'Invalid JSON from agy usage' };
  }
  const groupsRaw = payload?.command?.data?.groups;
  if (!Array.isArray(groupsRaw) || groupsRaw.length === 0) {
    return { available: false, reason: 'No quota groups returned by agy usage' };
  }
  const groups = groupsRaw.map((g) => {
    const rawName = String(g?.name || 'Models');
    const shortName = rawName.replace(/\s+models$/i, '');
    const buckets = Array.isArray(g?.buckets)
      ? g.buckets.map((b) => {
          const frac = typeof b?.remaining_fraction === 'number' ? b.remaining_fraction : 1;
          const remainingPct = Math.max(0, Math.min(100, Math.round(frac * 100)));
          const resetTime = typeof b?.reset_time === 'string' ? b.reset_time : '';
          const win = String(b?.window || b?.name || '').trim();
          return {
            id: String(b?.id || win),
            window: win,
            windowLabel: win === '5h' ? '5h' : win === 'weekly' ? 'Weekly' : win,
            remainingPct,
            level: classifyRemainingQuota(remainingPct),
            resetTime,
            resetIn: formatResetCountdown(resetTime, nowMs),
          };
        })
      : [];
    return { name: rawName, shortName, buckets };
  });
  return { available: true, groups, fetchedAt: new Date(nowMs).toISOString() };
}

export function resolveAgyBinary() {
  const home = homedir();
  const candidates = [];
  if (process.platform === 'win32') {
    const localApp = process.env.LOCALAPPDATA || join(home, 'AppData', 'Local');
    candidates.push(join(localApp, 'agy', 'bin', 'agy.exe'));
    candidates.push('agy.exe');
  } else {
    candidates.push(
      join(home, '.local', 'bin', 'agy'),
      join(home, '.agy', 'bin', 'agy'),
      '/usr/local/bin/agy',
      join(sep, 'opt', 'antigravity', 'bin', 'agy'),
    );
  }
  candidates.push('agy');
  for (const cand of candidates) {
    if (isAbsolute(cand)) {
      if (existsSync(cand)) return cand;
    } else {
      return cand;
    }
  }
  return 'agy';
}

export function fetchAgyQuota() {
  return new Promise((resolve) => {
    const bin = resolveAgyBinary();
    execFile(bin, ['usage', '--json'], { timeout: 10000, windowsHide: true, maxBuffer: 512 * 1024 }, (err, stdout) => {
      if (err) {
        resolve({ available: false, reason: 'agy CLI unavailable or signed out' });
        return;
      }
      resolve(parseAgyUsageJson(stdout));
    });
  });
}

export function resolveAppDataDirs() {
  const dirs = [];
  const normWin = (p) => (process.platform === 'win32' ? p.toLowerCase() : p);
  const seen = new Set();
  const pushUnique = (raw) => {
    if (!raw || typeof raw !== 'string') return;
    if (raw.trim() !== raw || /[\0,;]/.test(raw) || !isAbsolute(raw)) return;
    const resolved = resolvePath(raw);
    const key = normWin(resolved);
    if (!seen.has(key) && existsSync(join(resolved, 'brain'))) {
      seen.add(key);
      dirs.push(resolved);
    }
  };
  if (process.env.ANTIGRAVITY_SIDECAR_APP_DATA_DIR) {
    pushUnique(process.env.ANTIGRAVITY_SIDECAR_APP_DATA_DIR);
    if (dirs.length) return dirs;
  }
  if (process.env.ANTIGRAVITY_EXECUTABLE_DATA_DIR) pushUnique(process.env.ANTIGRAVITY_EXECUTABLE_DATA_DIR);
  const geminiRoot = join(homedir(), '.gemini');
  try {
    for (const entry of readdirSync(geminiRoot, { withFileTypes: true })) {
      if (entry.isDirectory()) pushUnique(join(geminiRoot, entry.name));
    }
  } catch {
    return dirs;
  }
  return dirs;
}

export function findTranscriptFile(conversationId, appDataDirs = resolveAppDataDirs()) {
  if (!isValidConversationId(conversationId)) return null;
  for (const appData of appDataDirs) {
    const brainRoot = resolvePath(appData, 'brain');
    let realBrain;
    try { realBrain = realpathSync(brainRoot); } catch { continue; }
    const prefix = realBrain.endsWith(sep) ? realBrain : realBrain + sep;
    const candidate = resolvePath(brainRoot, conversationId, '.system_generated', 'logs', 'transcript.jsonl');
    try {
      const realFile = realpathSync(candidate);
      const cmpFile = process.platform === 'win32' ? realFile.toLowerCase() : realFile;
      const cmpPrefix = process.platform === 'win32' ? prefix.toLowerCase() : prefix;
      if (!cmpFile.startsWith(cmpPrefix)) continue;
      const st = statSync(realFile);
      if (st.isFile()) return { path: realFile, mtimeMs: st.mtimeMs, size: st.size };
    } catch { continue; }
  }
  return null;
}

export function parseTranscriptText(text, explicitCapacity = null, maxHistory = 30) {
  const history = [];
  let latest = null;
  for (const rawLine of String(text || '').split(/\r?\n/)) {
    const line = rawLine.trim();
    if (!line || !line.includes('"input_tokens"')) continue;
    let rec;
    try { rec = JSON.parse(line); } catch { continue; }
    if (!rec || typeof rec !== 'object' || typeof rec.input_tokens !== 'number') continue;
    const inputTokens = Math.max(0, Math.floor(rec.input_tokens));
    const cacheReadTokens = typeof rec.cache_read_tokens === 'number' ? Math.max(0, Math.floor(rec.cache_read_tokens)) : 0;
    const outputTokens = typeof rec.output_tokens === 'number' ? Math.max(0, Math.floor(rec.output_tokens)) : 0;
    const usedTokens = inputTokens + cacheReadTokens;
    const model = typeof rec.model === 'string' ? rec.model.trim() : '';
    const stepIndex = typeof rec.step_index === 'number' ? rec.step_index : history.length;
    const createdAt = typeof rec.created_at === 'string' ? rec.created_at : '';
    const item = { inputTokens, cacheReadTokens, outputTokens, usedTokens, model, stepIndex, createdAt };
    latest = item;
    history.push(item);
  }
  if (!latest) return { available: false, reason: 'Waiting for first model response in this conversation.' };
  const capacity = inferCapacity(latest.model, explicitCapacity);
  const classified = classifyUsage(latest.usedTokens, capacity);
  const tail = history.slice(-maxHistory).map((h) => ({
    stepIndex: h.stepIndex,
    usedTokens: h.usedTokens,
    percent: Math.round((h.usedTokens / capacity) * 1000) / 10,
    level: classifyUsage(h.usedTokens, capacity).level,
  }));
  return {
    available: true,
    ...classified,
    inputTokens: latest.inputTokens,
    cacheReadTokens: latest.cacheReadTokens,
    outputTokens: latest.outputTokens,
    model: latest.model || 'auto',
    stepIndex: latest.stepIndex,
    createdAt: latest.createdAt,
    turnsRecorded: history.length,
    history: tail,
  };
}

export function readTailTextBounded(filePath, fileSize, maxBytes = TRANSCRIPT_MAX_SCAN_BYTES) {
  const safeSize = Math.max(0, Number(fileSize) || 0);
  if (safeSize === 0) return { text: '', truncatedHead: false };
  const readLen = Math.min(safeSize, Math.max(1, maxBytes));
  const startOffset = safeSize - readLen;
  const buf = Buffer.allocUnsafe(readLen);
  const fd = openSync(filePath, 'r');
  try {
    let total = 0;
    while (total < readLen) {
      const n = readSync(fd, buf, total, readLen - total, startOffset + total);
      if (n <= 0) break;
      total += n;
    }
    const raw = buf.subarray(0, total).toString('utf-8');
    if (startOffset > 0) {
      const firstNl = raw.indexOf('\n');
      return { text: firstNl >= 0 ? raw.slice(firstNl + 1) : '', truncatedHead: true };
    }
    return { text: raw, truncatedHead: false };
  } finally {
    closeSync(fd);
  }
}

export function readConversationContext(conversationId, explicitCapacity = null, appDataDirs = resolveAppDataDirs()) {
  const found = findTranscriptFile(conversationId, appDataDirs);
  if (!found) {
    return {
      conversationId: conversationId || null,
      available: false,
      reason: conversationId ? 'Transcript not created yet for this conversation.' : 'No active conversation selected.',
      mtimeMs: 0,
      size: 0,
    };
  }
  try {
    let parsed = { available: false, reason: 'Waiting for first model response in this conversation.' };
    if (found.size <= TRANSCRIPT_TAIL_BYTES) {
      const { text } = readTailTextBounded(found.path, found.size, TRANSCRIPT_TAIL_BYTES);
      parsed = parseTranscriptText(text, explicitCapacity);
    } else {
      const fast = readTailTextBounded(found.path, found.size, TRANSCRIPT_TAIL_BYTES);
      parsed = parseTranscriptText(fast.text, explicitCapacity);
      if (!parsed.available && found.size > TRANSCRIPT_TAIL_BYTES) {
        const wider = readTailTextBounded(found.path, found.size, TRANSCRIPT_MAX_SCAN_BYTES);
        parsed = parseTranscriptText(wider.text, explicitCapacity);
      }
    }
    return { conversationId, mtimeMs: found.mtimeMs, size: found.size, ...parsed };
  } catch (err) {
    return { conversationId, available: false, reason: `Failed reading transcript: ${err?.message || 'unknown error'}`, mtimeMs: 0, size: 0 };
  }
}
