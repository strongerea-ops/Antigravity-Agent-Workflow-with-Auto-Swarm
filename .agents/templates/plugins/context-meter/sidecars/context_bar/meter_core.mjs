import { execFile } from 'node:child_process';
import { closeSync, existsSync, openSync, readdirSync, readFileSync, readSync, realpathSync, statSync } from 'node:fs';
import { homedir } from 'node:os';
import { isAbsolute, join, resolve as resolvePath, sep } from 'node:path';

export const DEFAULT_CAPACITY = 1_000_000;
export const WARN_TOKENS = 450_000;
export const YELLOW_PCT = 45.0;
export const ORANGE_PCT = 60.0;
export const RED_PCT = 80.0;
export const TRANSCRIPT_TAIL_BYTES = 262_144;
export const TRANSCRIPT_MAX_SCAN_BYTES = 4 * 1024 * 1024;
export const TRANSCRIPT_FULL_MAX_BYTES = 16 * 1024 * 1024;

const ID_RE = /^[0-9a-f-]{8,}$/i;
const SAFE_CONV_RE = /^[A-Za-z0-9._-]{1,128}$/;
const BYTES_PER_TOKEN = 3.5;
const MEDIA_ESTIMATE_BYTES = 1200;
const SUBAGENT_TOOLS = new Set([
  'invoke_subagent',
  'send_message',
  'manage_subagents',
  'define_subagent',
  'swarm',
  'run_workflow',
]);
const WINDOW_DURATION_MIN = {
  '5h': 5 * 60,
  weekly: 7 * 24 * 60,
};
const CONTEXT_CACHE_MAX = 16;
const contextCache = new Map();

export function isValidConversationId(id) {
  return typeof id === 'string' && id !== '.' && !id.includes('..') && (ID_RE.test(id) || SAFE_CONV_RE.test(id));
}

export function resolveUiLanguage(rawLang = '') {
  const low = String(rawLang || '').trim().toLowerCase();
  if (!low || low.includes('{{')) return 'en';
  if (low === 'th' || low === 'th-th' || low === 'thai' || low.includes('thai') || low.includes('ไทย')) {
    return 'th';
  }
  return 'en';
}

export function readPluginUiLanguage(pluginRootDir) {
  if (!pluginRootDir || typeof pluginRootDir !== 'string') return 'en';
  try {
    const cfgPath = join(pluginRootDir, 'ui_config.json');
    if (!existsSync(cfgPath)) return 'en';
    const parsed = JSON.parse(readFileSync(cfgPath, 'utf-8'));
    return resolveUiLanguage(parsed?.language);
  } catch {
    return 'en';
  }
}

function loadCapacityMap(repoRoot = null) {
  const merged = {};
  const addEntries = (obj) => {
    if (!obj || typeof obj !== 'object' || Array.isArray(obj)) return;
    for (const [k, v] of Object.entries(obj)) {
      const key = String(k || '').trim().toLowerCase();
      const num = Number(v);
      if (key && Number.isFinite(num) && num > 0) merged[key] = Math.floor(num);
    }
  };
  const cfgRoot = repoRoot || process.cwd();
  if (cfgRoot && typeof cfgRoot === 'string') {
    const cfgPath = join(cfgRoot, '.agents', 'ck', 'context_capacity.json');
    if (existsSync(cfgPath)) {
      try {
        addEntries(JSON.parse(readFileSync(cfgPath, 'utf-8')));
      } catch (err) {
        console.warn('[context-meter] Invalid context_capacity.json:', err?.message || err);
      }
    }
  }
  const envRaw = String(process.env.CONTEXT_METER_CAPACITY_MAP || '').trim();
  if (envRaw) {
    try {
      addEntries(JSON.parse(envRaw));
    } catch (err) {
      console.warn('[context-meter] Invalid CONTEXT_METER_CAPACITY_MAP:', err?.message || err);
    }
  }
  return merged;
}

export function inferCapacity(modelName = '', explicitCapacity = null, options = {}) {
  const num = Number(explicitCapacity);
  if (Number.isFinite(num) && num > 0) return Math.floor(num);
  const envCap = Number(process.env.CONTEXT_METER_CAPACITY);
  if (Number.isFinite(envCap) && envCap > 0) return Math.floor(envCap);
  const low = String(modelName || '').trim().toLowerCase();
  if (!low || low === 'auto') return DEFAULT_CAPACITY;
  const capMap = loadCapacityMap(options?.repoRoot || null);
  if (Object.prototype.hasOwnProperty.call(capMap, low)) return capMap[low];
  let bestKey = '';
  for (const key of Object.keys(capMap)) {
    if (low.includes(key) && key.length > bestKey.length) bestKey = key;
  }
  if (bestKey) return capMap[bestKey];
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
  let labelEn = 'Normal';
  let labelTh = 'ปกติ';
  let adviceEn = 'Context normal • warns at 450K/45% → high 60% → critical 80%';
  let adviceTh = 'บริบทปกติ • เตือนที่ 450K/45% → มาก 60% → วิกฤต 80%';
  if (rawPct >= RED_PCT) {
    level = 'red';
    label = 'Critical (≥80%)';
    labelEn = 'Critical';
    labelTh = 'วิกฤต';
    adviceEn = 'Critical context usage (≥80%). Pause heavy tasks and run /handoff now';
    adviceTh = 'บริบทวิกฤต แนะนำหยุดงานใหญ่และรัน /handoff ทันที';
  } else if (rawPct >= ORANGE_PCT) {
    level = 'orange';
    label = 'High (≥60%)';
    labelEn = 'High';
    labelTh = 'มาก';
    adviceEn = 'High context usage (≥60%). Consider /handoff or /compact';
    adviceTh = 'ใช้ความจำมากแล้ว (≥60%) แนะนำเริ่ม /handoff หรือพิมพ์ /compact';
  } else if (rawPct >= YELLOW_PCT || safeUsed >= WARN_TOKENS) {
    level = 'yellow';
    label = 'Warning (≥450K / 45%)';
    labelEn = 'Warning';
    labelTh = 'เตือน';
    adviceEn = 'Warning: passed 450K/45%, approaching high (60%). Prepare /handoff';
    adviceTh = 'เตือน: ผ่าน 450K/45% กำลังเข้าใกล้ระดับมาก (60%) แนะนำเตรียม /handoff';
  }

  return {
    usedTokens: safeUsed,
    capacity: safeCap,
    percent,
    level,
    label,
    labelEn,
    labelTh,
    adviceEn,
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

export function resolveWindowDurationMin(windowName = '') {
  const key = String(windowName || '').trim().toLowerCase();
  if (Object.prototype.hasOwnProperty.call(WINDOW_DURATION_MIN, key)) {
    return WINDOW_DURATION_MIN[key];
  }
  const hMatch = /^(\d+(?:\.\d+)?)h$/.exec(key);
  if (hMatch) return Math.max(1, Math.round(Number(hMatch[1]) * 60));
  const dMatch = /^(\d+(?:\.\d+)?)d$/.exec(key);
  if (dMatch) return Math.max(1, Math.round(Number(dMatch[1]) * 24 * 60));
  return 24 * 60;
}

export function classifyResetCountdown(resetTimeIso, windowName = '', nowMs = Date.now()) {
  if (!resetTimeIso || typeof resetTimeIso !== 'string') {
    return { remainingMin: 0, ratioPct: 0, level: 'green' };
  }
  const ts = Date.parse(resetTimeIso);
  if (!Number.isFinite(ts)) {
    return { remainingMin: 0, ratioPct: 0, level: 'green' };
  }
  const remainingMin = Math.max(0, Math.round((ts - nowMs) / 60000));
  if (remainingMin <= 0) {
    return { remainingMin: 0, ratioPct: 0, level: 'green' };
  }
  const totalMin = resolveWindowDurationMin(windowName);
  const ratioPct = Math.round(Math.min(100, (remainingMin / totalMin) * 100) * 10) / 10;
  let level = 'red';
  if (ratioPct < 25) level = 'green';
  else if (ratioPct <= 50) level = 'orange';
  return { remainingMin, ratioPct, level };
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
          const resetMeta = classifyResetCountdown(resetTime, win, nowMs);
          return {
            id: String(b?.id || win),
            window: win,
            windowLabel: win === '5h' ? '5h' : win === 'weekly' ? 'Weekly' : win,
            remainingPct,
            level: classifyRemainingQuota(remainingPct),
            resetTime,
            resetIn: formatResetCountdown(resetTime, nowMs),
            resetLevel: resetMeta.level,
            resetRatioPct: resetMeta.ratioPct,
            resetRemainingMin: resetMeta.remainingMin,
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

function resolveSafeTranscriptCandidate(brainRoot, conversationId, fileName) {
  let realBrain;
  try { realBrain = realpathSync(brainRoot); } catch { return null; }
  const prefix = realBrain.endsWith(sep) ? realBrain : realBrain + sep;
  const candidate = resolvePath(brainRoot, conversationId, '.system_generated', 'logs', fileName);
  try {
    const realFile = realpathSync(candidate);
    const cmpFile = process.platform === 'win32' ? realFile.toLowerCase() : realFile;
    const cmpPrefix = process.platform === 'win32' ? prefix.toLowerCase() : prefix;
    if (!cmpFile.startsWith(cmpPrefix)) return null;
    const st = statSync(realFile);
    if (st.isFile()) return { path: realFile, mtimeMs: st.mtimeMs, size: st.size };
  } catch { return null; }
  return null;
}

export function findTranscriptFile(conversationId, appDataDirs = resolveAppDataDirs()) {
  if (!isValidConversationId(conversationId)) return null;
  for (const appData of appDataDirs) {
    const brainRoot = resolvePath(appData, 'brain');
    const compact = resolveSafeTranscriptCandidate(brainRoot, conversationId, 'transcript.jsonl');
    if (compact) {
      const full = resolveSafeTranscriptCandidate(brainRoot, conversationId, 'transcript_full.jsonl');
      return { ...compact, fullPath: full?.path || null, fullMtimeMs: full?.mtimeMs || 0, fullSize: full?.size || 0 };
    }
  }
  return null;
}

function utf8BytesOf(val) {
  if (val == null || val === '') return 0;
  return Buffer.byteLength(typeof val === 'string' ? val : JSON.stringify(val), 'utf-8');
}

function normalizeBreakdown(estimates, totalTokens, truncatedHead = false) {
  const keys = ['conversation', 'tools', 'subagents', 'thinking', 'system'];
  const out = { conversation: 0, tools: 0, subagents: 0, thinking: 0, system: 0 };
  const safeTotal = Math.max(0, Math.floor(Number(totalTokens) || 0));
  const rawSum = keys.reduce((acc, k) => acc + Math.max(0, Number(estimates[k]) || 0), 0);
  if (safeTotal > 0 && rawSum > 0) {
    let allocated = 0;
    let maxKey = 'system';
    let maxVal = -1;
    for (const k of keys) {
      const rawVal = Math.max(0, Number(estimates[k]) || 0);
      const scaled = Math.round((rawVal / rawSum) * safeTotal);
      out[k] = scaled;
      allocated += scaled;
      if (rawVal > maxVal) {
        maxVal = rawVal;
        maxKey = k;
      }
    }
    const diff = safeTotal - allocated;
    if (diff !== 0) out[maxKey] = Math.max(0, out[maxKey] + diff);
  } else if (safeTotal > 0) {
    out.system = safeTotal;
  }
  return {
    ...out,
    total: safeTotal,
    estimated: true,
    truncatedHead: Boolean(truncatedHead),
  };
}

export function parseTranscriptText(text, explicitCapacity = null, maxHistory = 30, options = {}) {
  const history = [];
  let latest = null;
  let pendingQueue = [];
  let firstUsed = null;
  let preFirstBytes = 0;
  let rawBytes = { conversation: 0, tools: 0, subagents: 0, thinking: 0, system: 0 };

  for (const rawLine of String(text || '').split(/\r?\n/)) {
    const line = rawLine.trim();
    if (!line || !line.startsWith('{')) continue;
    let rec;
    try { rec = JSON.parse(line); } catch { continue; }
    if (!rec || typeof rec !== 'object') continue;

    const recType = String(rec.type || '');
    if (recType === 'CHECKPOINT') {
      const cpBytes = utf8BytesOf(rec.content);
      rawBytes = { conversation: 0, tools: 0, subagents: 0, thinking: 0, system: cpBytes };
      pendingQueue = [];
      firstUsed = null;
      preFirstBytes = cpBytes;
      continue;
    }

    if (recType === 'USER_INPUT') {
      const mediaBytes = Array.isArray(rec.media) ? rec.media.length * MEDIA_ESTIMATE_BYTES : 0;
      const b = utf8BytesOf(rec.content) + mediaBytes;
      rawBytes.conversation += b;
      if (firstUsed === null) preFirstBytes += b;
    } else if (recType === 'PLANNER_RESPONSE') {
      rawBytes.conversation += utf8BytesOf(rec.content);
      rawBytes.thinking += utf8BytesOf(rec.thinking);
      pendingQueue = [];
      if (Array.isArray(rec.tool_calls)) {
        for (const tc of rec.tool_calls) {
          const name = String(tc?.name || tc?.tool_name || tc?.function?.name || '');
          const isSub = SUBAGENT_TOOLS.has(name);
          const b = utf8BytesOf(tc);
          if (isSub) {
            rawBytes.subagents += b;
            pendingQueue.push('subagents');
          } else {
            rawBytes.tools += b;
            pendingQueue.push('tools');
          }
        }
      }
    } else if (recType === 'GENERIC') {
      const b = utf8BytesOf(rec.content) + utf8BytesOf(rec.error);
      const bucket = pendingQueue.shift() || 'tools';
      rawBytes[bucket] += b;
    } else if (recType === 'SYSTEM_MESSAGE') {
      const content = String(rec.content || '');
      const b = utf8BytesOf(content);
      if (firstUsed === null) preFirstBytes += b;
      if (/\[Message\][^\n]*sender=[^\s/]+(?:\s|$)/i.test(content) && !/sender=[^\s]+\/task-/i.test(content)) {
        rawBytes.subagents += b;
      } else if (/Task id\s+"[^"]+"|background task/i.test(content)) {
        rawBytes.tools += b;
      } else {
        rawBytes.system += b;
      }
    } else if (recType) {
      rawBytes.system += utf8BytesOf(rec.content ?? rec);
    }

    if (recType && recType !== 'PLANNER_RESPONSE') continue;
    if (typeof rec.input_tokens !== 'number') continue;
    const inputTokens = Math.max(0, Math.floor(rec.input_tokens));
    const cacheReadTokens = typeof rec.cache_read_tokens === 'number' ? Math.max(0, Math.floor(rec.cache_read_tokens)) : 0;
    const outputTokens = typeof rec.output_tokens === 'number' ? Math.max(0, Math.floor(rec.output_tokens)) : 0;
    const usedTokens = inputTokens + cacheReadTokens;
    if (firstUsed === null && usedTokens > 0) firstUsed = usedTokens;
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
  const baseSystemTokens = !options.truncatedHead && firstUsed !== null
    ? Math.max(0, firstUsed - Math.round(preFirstBytes / BYTES_PER_TOKEN))
    : 0;
  const breakdown = normalizeBreakdown({
    conversation: rawBytes.conversation / BYTES_PER_TOKEN,
    tools: rawBytes.tools / BYTES_PER_TOKEN,
    subagents: rawBytes.subagents / BYTES_PER_TOKEN,
    thinking: rawBytes.thinking / BYTES_PER_TOKEN,
    system: (rawBytes.system / BYTES_PER_TOKEN) + baseSystemTokens,
  }, latest.usedTokens, Boolean(options.truncatedHead));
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
    breakdown,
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
  const useFull = Boolean(found.fullPath && found.fullSize > 0 && found.fullSize <= TRANSCRIPT_FULL_MAX_BYTES);
  const targetPath = useFull ? found.fullPath : found.path;
  const targetMtimeMs = useFull ? found.fullMtimeMs : found.mtimeMs;
  const targetSize = useFull ? found.fullSize : found.size;
  const cacheKey = `${targetPath}|${targetMtimeMs}|${targetSize}|${explicitCapacity || 'auto'}`;
  const cached = contextCache.get(cacheKey);
  if (cached) return cached;

  try {
    const scanLimit = useFull ? TRANSCRIPT_FULL_MAX_BYTES : TRANSCRIPT_MAX_SCAN_BYTES;
    const { text, truncatedHead } = readTailTextBounded(targetPath, targetSize, scanLimit);
    const parsed = parseTranscriptText(text, explicitCapacity, 30, { truncatedHead });
    const result = { conversationId, mtimeMs: targetMtimeMs, size: targetSize, ...parsed };
    if (contextCache.size >= CONTEXT_CACHE_MAX) {
      const oldestKey = contextCache.keys().next().value;
      if (oldestKey !== undefined) contextCache.delete(oldestKey);
    }
    contextCache.set(cacheKey, result);
    return result;
  } catch (err) {
    return { conversationId, available: false, reason: `Failed reading transcript: ${err?.message || 'unknown error'}`, mtimeMs: 0, size: 0 };
  }
}
