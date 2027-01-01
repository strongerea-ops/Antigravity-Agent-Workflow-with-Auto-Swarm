import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { SidecarApp, Response } from 'sidecar_sdk';
import { fetchAgyQuota, isValidConversationId, readConversationContext, readPluginUiLanguage } from './meter_core.mjs';

const __dirname = dirname(fileURLToPath(import.meta.url));
const PLUGIN_ROOT = resolve(__dirname, '..', '..');
const STATIC_FILES = {
  '/styles.css': ['styles.css', 'text/css; charset=utf-8'],
  '/app.js': ['app.js', 'application/javascript; charset=utf-8'],
};
const NO_CACHE = { 'Cache-Control': 'no-store, no-cache, must-revalidate' };
const QUOTA_TTL_MS = 60_000;

let quotaState = { available: false, loading: true, reason: 'Loading quota...', fetchedAtMs: 0 };
let quotaInFlight = false;

function triggerQuotaRefresh(force = false) {
  const now = Date.now();
  if (quotaInFlight) return;
  if (!force && quotaState.fetchedAtMs > 0 && now - quotaState.fetchedAtMs < QUOTA_TTL_MS) return;
  quotaInFlight = true;
  fetchAgyQuota()
    .then((res) => { quotaState = { ...res, loading: false, fetchedAtMs: Date.now() }; })
    .catch(() => { quotaState = { available: false, loading: false, reason: 'Quota check failed', fetchedAtMs: Date.now() }; })
    .finally(() => { quotaInFlight = false; });
}

triggerQuotaRefresh(true);

const app = new SidecarApp();

app.page('/', () => readFileSync(join(__dirname, 'index.html'), 'utf-8'));

for (const [route, [file, contentType]] of Object.entries(STATIC_FILES)) {
  app.api(
    route,
    () => new Response(readFileSync(join(__dirname, file), 'utf-8'), { contentType, headers: NO_CACHE }),
    'GET',
  );
}

app.api('/api/context', (data) => {
  const conv = String(data.conversationId || app.config.conversationId || '').trim();
  const cap = data.capacity ? Number(data.capacity) : null;
  const uiLanguage = readPluginUiLanguage(PLUGIN_ROOT);
  if (!conv || !isValidConversationId(conv)) {
    return { conversationId: null, available: false, uiLanguage, reason: 'Open a conversation to monitor Context Memory Usage.', etag: `empty-${uiLanguage}` };
  }
  const snap = readConversationContext(conv, cap);
  const etag = createHash('sha256')
    .update(`v3|${uiLanguage}|${conv}|${cap || 'auto'}|${snap.mtimeMs || 0}|${snap.size || 0}|${snap.usedTokens || 0}|${snap.breakdown?.tools || 0}`)
    .digest('hex')
    .slice(0, 24);
  if (data.etag && data.etag === etag) return { conversationId: conv, unchanged: true, uiLanguage, etag };
  return { ...snap, uiLanguage, etag };
}, 'GET');

app.api('/api/quota', (data) => {
  const force = data.force === '1' || data.force === 'true';
  triggerQuotaRefresh(force);
  return { ...quotaState, refreshing: quotaInFlight };
}, 'GET');

app.run();
