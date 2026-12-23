(() => {
  const POLL_MS = 1500;
  const HIDDEN_POLL_MS = 15000;
  const QUOTA_POLL_MS = 60000;
  const $ = (id) => document.getElementById(id);
  const params = new URLSearchParams(location.search);

  let etag = '';
  let ctxTimer = null;
  let quotaTimer = null;

  const currentConv = () => window.sidecar?.conversationId || params.get('conversationId') || '';

  function fmtTokens(n) {
    const v = Number(n) || 0;
    if (v >= 1_000_000) return `${(v / 1_000_000).toFixed(2).replace(/\.?0+$/, '')}M`;
    if (v >= 1_000) return `${(v / 1_000).toFixed(1).replace(/\.0$/, '')}K`;
    return String(v);
  }

  function setLevelClasses(el, level) {
    el.classList.remove('level-green', 'level-yellow', 'level-orange', 'level-red');
    el.classList.add(`level-${level}`);
  }

  function levelColor(level) {
    const map = { green: 'var(--c-green)', yellow: 'var(--c-yellow)', orange: 'var(--c-orange)', red: 'var(--c-red)' };
    return map[level] || map.green;
  }

  function escHtml(s) {
    return String(s || '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  }

  function tickCoords(cx, cy, rInner, rOuter, pct) {
    const rad = ((pct / 100) * 360 - 90) * (Math.PI / 180);
    return {
      x1: (cx + rInner * Math.cos(rad)).toFixed(2),
      y1: (cy + rInner * Math.sin(rad)).toFixed(2),
      x2: (cx + rOuter * Math.cos(rad)).toFixed(2),
      y2: (cy + rOuter * Math.sin(rad)).toFixed(2),
    };
  }

  function renderContextPie(pct, level, available) {
    const svg = $('ctxRingSvg');
    const r = 46;
    const c = 2 * Math.PI * r;
    const clamped = Math.max(0, Math.min(100, Number(pct) || 0));
    const dash = available ? (clamped / 100) * c : 0;
    const color = levelColor(level);

    const ticks = [
      { pct: 45, col: 'var(--c-yellow)' },
      { pct: 60, col: 'var(--c-orange)' },
      { pct: 80, col: 'var(--c-red)' },
    ].map((t) => {
      const p = tickCoords(60, 60, r - 8, r + 8, t.pct);
      return `<line x1="${p.x1}" y1="${p.y1}" x2="${p.x2}" y2="${p.y2}" stroke="${t.col}" stroke-width="2" stroke-linecap="round" opacity="0.9"/>`;
    }).join('');

    const pctLabel = available ? `${clamped.toFixed(1)}%` : '--%';
    svg.innerHTML = `
      <circle cx="60" cy="60" r="${r}" fill="none" stroke="var(--cm-track)" stroke-width="11"/>
      <circle cx="60" cy="60" r="${r}" fill="none" stroke="${color}" stroke-width="11"
        stroke-dasharray="${dash.toFixed(2)} ${c.toFixed(2)}"
        stroke-linecap="${clamped >= 99.5 ? 'butt' : 'round'}"
        transform="rotate(-90 60 60)"/>
      ${ticks}
      <text x="60" y="57" text-anchor="middle" fill="var(--cm-fg)" font-size="18" font-weight="700" font-family="var(--cm-font)">${pctLabel}</text>
      <text x="60" y="73" text-anchor="middle" fill="var(--cm-muted)" font-size="9.5" font-family="var(--cm-font)">used</text>
    `;
  }

  function renderQuotaPieSvg(pct, level) {
    const r = 28;
    const c = 2 * Math.PI * r;
    const clamped = Math.max(0, Math.min(100, Number(pct) || 0));
    const dash = (clamped / 100) * c;
    const color = levelColor(level);
    return `
      <svg class="q-pie-svg" viewBox="0 0 72 72" aria-label="${clamped}% left">
        <circle cx="36" cy="36" r="${r}" fill="none" stroke="var(--cm-track)" stroke-width="7.5"/>
        <circle cx="36" cy="36" r="${r}" fill="none" stroke="${color}" stroke-width="7.5"
          stroke-dasharray="${dash.toFixed(2)} ${c.toFixed(2)}"
          stroke-linecap="${clamped >= 99.5 ? 'butt' : 'round'}"
          transform="rotate(-90 36 36)"/>
        <text x="36" y="40" text-anchor="middle" fill="var(--cm-fg)" font-size="13.5" font-weight="700" font-family="var(--cm-font)">${clamped}%</text>
      </svg>
    `;
  }

  function renderContext(d) {
    $('convInfo').textContent = d.conversationId ? `Conv: ${d.conversationId.slice(0, 8)}` : 'Conv: --';
    if (!d.available) {
      $('tokText').textContent = 'Waiting...';
      $('badge').textContent = 'Idle';
      $('badge').title = '';
      setLevelClasses($('dot'), 'green');
      setLevelClasses($('badge'), 'green');
      $('statInput').textContent = '--';
      $('statCache').textContent = '--';
      $('statOutput').textContent = '--';
      $('statModel').textContent = '--';
      renderContextPie(0, 'green', false);
      return;
    }

    const lvl = d.level || 'green';
    const pct = Number(d.percent || 0);
    $('tokText').textContent = `${fmtTokens(d.usedTokens)} / ${fmtTokens(d.capacity)} tokens`;
    $('tokText').title = `${Number(d.usedTokens).toLocaleString()} / ${Number(d.capacity).toLocaleString()} tokens`;
    $('badge').textContent = d.labelTh || lvl;
    $('badge').title = d.adviceTh || d.label || '';
    setLevelClasses($('dot'), lvl);
    setLevelClasses($('badge'), lvl);

    $('barRole').setAttribute('aria-valuenow', String(pct));
    $('statInput').textContent = fmtTokens(d.inputTokens);
    $('statCache').textContent = fmtTokens(d.cacheReadTokens);
    $('statOutput').textContent = fmtTokens(d.outputTokens);
    $('statModel').textContent = d.model || 'auto';
    $('statModel').title = d.model || 'auto';
    renderContextPie(pct, lvl, true);
  }

  function renderQuota(q) {
    const list = $('quotaList');
    if (q.loading && !q.available) {
      $('quotaStatus').textContent = 'Loading...';
      return;
    }
    if (!q.available || !Array.isArray(q.groups) || q.groups.length === 0) {
      $('quotaStatus').textContent = 'Unavailable';
      list.innerHTML = `<div class="muted">${escHtml(q.reason || 'Quota data unavailable')}</div>`;
      return;
    }
    $('quotaStatus').textContent = q.refreshing ? 'Refreshing...' : 'Remaining';
    list.innerHTML = q.groups.map((g) => {
      const items = (g.buckets || []).map((b) => {
        const pct = Math.max(0, Math.min(100, Number(b.remainingPct) || 0));
        const lvl = b.level || 'green';
        const rst = b.resetIn ? escHtml(b.resetIn) : 'Full';
        return `
          <div class="q-pie-item" title="${escHtml(g.name)} ${escHtml(b.windowLabel)}: ${pct}% left${b.resetIn ? ` (resets in ${b.resetIn})` : ''}">
            ${renderQuotaPieSvg(pct, lvl)}
            <div class="q-pie-meta">
              <span class="q-pie-win">${escHtml(b.windowLabel)}</span>
              <span class="q-pie-reset">${rst}</span>
            </div>
          </div>
        `;
      }).join('');
      return `
        <div class="q-group">
          <div class="q-group-name">${escHtml(g.shortName || g.name)}</div>
          <div class="q-pies">${items}</div>
        </div>
      `;
    }).join('');
  }

  async function pollContext() {
    try {
      const q = new URLSearchParams();
      const conv = currentConv();
      if (conv) q.set('conversationId', conv);
      const cap = $('capSelect').value;
      if (cap) q.set('capacity', cap);
      if (etag) q.set('etag', etag);
      const res = await fetch(`/api/context?${q.toString()}`, { cache: 'no-store' });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      if (data.etag) etag = data.etag;
      if (!data.unchanged) renderContext(data);
      $('pollInfo').textContent = `Live • ${new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}`;
    } catch {
      $('pollInfo').textContent = 'Retry';
    } finally {
      clearTimeout(ctxTimer);
      ctxTimer = setTimeout(pollContext, document.hidden ? HIDDEN_POLL_MS : POLL_MS);
    }
  }

  async function pollQuota(force = false) {
    try {
      const url = force ? '/api/quota?force=1' : '/api/quota';
      const res = await fetch(url, { cache: 'no-store' });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      renderQuota(data);
      clearTimeout(quotaTimer);
      quotaTimer = setTimeout(() => pollQuota(false), data.loading || data.refreshing ? 1200 : QUOTA_POLL_MS);
    } catch {
      renderQuota({ available: false, reason: 'Restart Antigravity once to enable /api/quota' });
      clearTimeout(quotaTimer);
      quotaTimer = setTimeout(() => pollQuota(false), 15000);
    }
  }

  $('capSelect').addEventListener('change', () => { etag = ''; pollContext(); });
  $('refreshQuota').addEventListener('click', () => pollQuota(true));
  document.addEventListener('visibilitychange', () => { if (!document.hidden) { pollContext(); pollQuota(false); } });

  renderContextPie(0, 'green', false);
  pollContext();
  pollQuota(false);
})();
