(() => {
  const POLL_MS = 1500;
  const HIDDEN_POLL_MS = 15000;
  const QUOTA_POLL_MS = 60000;
  const RING_MODE_KEY = 'contextMeter.ringMode';
  const $ = (id) => document.getElementById(id);
  const params = new URLSearchParams(location.search);

  const CATEGORY_KEYS = [
    { key: 'conversation', color: 'var(--cat-conv)' },
    { key: 'tools', color: 'var(--cat-tools)' },
    { key: 'subagents', color: 'var(--cat-sub)' },
    { key: 'thinking', color: 'var(--cat-think)' },
    { key: 'system', color: 'var(--cat-sys)', fullRow: true },
  ];

  const I18N = {
    th: {
      ringTypeBtn: 'สี: ประเภท',
      ringLevelBtn: 'สี: เตือน',
      ringTypeTitle: 'โหมดปัจจุบัน: แยกสีวงแหวนตามประเภทการใช้งาน (คลิกเพื่อสลับเป็นสีตามระดับเตือน)',
      ringLevelTitle: 'โหมดปัจจุบัน: สีวงแหวนตามระดับแจ้งเตือน 4 สี (คลิกเพื่อสลับเป็นแยกสีตามประเภท)',
      idleBadge: 'ว่าง',
      waiting: 'รอข้อมูล...',
      categories: {
        conversation: { label: 'สนทนา', tip: 'ข้อความจากผู้ใช้และคำตอบของ AI' },
        tools: { label: 'เครื่องมือ', tip: 'การเรียกเครื่องมือ (อ่าน/แก้ไฟล์/รันคำสั่ง) และผลลัพธ์' },
        subagents: { label: 'ซับเอเจนต์', tip: 'การสั่งงานและรายงานกลับจาก Sub-agent / Swarm' },
        thinking: { label: 'การคิด AI', tip: 'กระบวนการคิดวิเคราะห์ภายใน (Thinking) ของโมเดล' },
        system: { label: 'ฐานระบบและกฎ', tip: 'System Prompt, กฎ AGENTS.md, สกิล, สกีมาเครื่องมือ, Hooks และสรุป /compact' },
      },
      quotaTip: (name, win, pct, resetIn, ratioPct) => {
        const wait = resetIn
          ? ` (รีเซ็ตใน ${resetIn}${typeof ratioPct === 'number' ? `, ${ratioPct}% ของรอบ` : ''})`
          : '';
        return `${name} ${win}: โควตาเหลือ ${pct}%${wait}`;
      },
    },
    en: {
      ringTypeBtn: 'Ring: Type',
      ringLevelBtn: 'Ring: Alert',
      ringTypeTitle: 'Current mode: color ring by usage type (click to switch to 4-level alert color)',
      ringLevelTitle: 'Current mode: color ring by 4-level alert threshold (click to switch to usage type)',
      idleBadge: 'Idle',
      waiting: 'Waiting...',
      categories: {
        conversation: { label: 'Conversation', tip: 'User prompts and assistant replies' },
        tools: { label: 'Tool Calls', tip: 'Tool invocations (file reads/edits, commands) and outputs' },
        subagents: { label: 'Sub-agents', tip: 'Sub-agent and Swarm delegations and reports' },
        thinking: { label: 'AI Thinking', tip: 'Internal model reasoning and thinking tokens' },
        system: { label: 'System & Rules', tip: 'System prompt, AGENTS.md rules, skills, tool schemas, hooks, and /compact summaries' },
      },
      quotaTip: (name, win, pct, resetIn, ratioPct) => {
        const wait = resetIn
          ? ` (resets in ${resetIn}${typeof ratioPct === 'number' ? `, ${ratioPct}% of window` : ''})`
          : '';
        return `${name} ${win}: ${pct}% left${wait}`;
      },
    },
  };

  let etag = '';
  let ctxTimer = null;
  let quotaTimer = null;
  let lastContextData = null;
  let lastQuotaData = null;
  let uiLang = 'en';
  let ringMode = 'type';
  try {
    const saved = localStorage.getItem(RING_MODE_KEY);
    if (saved === 'type' || saved === 'level') ringMode = saved;
  } catch (err) {
    console.warn('[context-meter] Failed to read ring mode from localStorage:', err);
  }

  const currentConv = () => window.sidecar?.conversationId || params.get('conversationId') || '';
  const langPack = () => I18N[uiLang] || I18N.en;

  function applyUiLanguage(nextLang) {
    const norm = nextLang === 'th' ? 'th' : 'en';
    const changed = norm !== uiLang;
    uiLang = norm;
    document.documentElement.lang = uiLang;
    updateRingModeBtn();
    if (changed && lastQuotaData) renderQuota(lastQuotaData);
  }

  function updateRingModeBtn() {
    const btn = $('ringModeBtn');
    if (!btn) return;
    const t = langPack();
    btn.textContent = ringMode === 'type' ? t.ringTypeBtn : t.ringLevelBtn;
    btn.title = ringMode === 'type' ? t.ringTypeTitle : t.ringLevelTitle;
  }

  function fallbackResetLevel(resetTimeIso, windowName) {
    if (!resetTimeIso || typeof resetTimeIso !== 'string') return 'green';
    const ts = Date.parse(resetTimeIso);
    if (!Number.isFinite(ts)) return 'green';
    const remainMin = Math.max(0, Math.round((ts - Date.now()) / 60000));
    if (remainMin <= 0) return 'green';
    const w = String(windowName || '').trim().toLowerCase();
    const totalMin = w === '5h' ? 300 : w === 'weekly' ? 10080 : 1440;
    const ratioPct = (remainMin / totalMin) * 100;
    if (ratioPct < 25) return 'green';
    if (ratioPct <= 50) return 'orange';
    return 'red';
  }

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

  function renderContextPie(pct, level, available, breakdown) {
    const svg = $('ctxRingSvg');
    const r = 46;
    const c = 2 * Math.PI * r;
    const clamped = Math.max(0, Math.min(100, Number(pct) || 0));
    const color = levelColor(level);

    let arcs = '';
    const bdTotal = breakdown && Number(breakdown.total) > 0 ? Number(breakdown.total) : 0;
    if (available && ringMode === 'type' && bdTotal > 0) {
      let offset = 0;
      for (const cat of CATEGORY_KEYS) {
        const val = Math.max(0, Number(breakdown[cat.key]) || 0);
        if (val <= 0) continue;
        const dash = ((val / bdTotal) * (clamped / 100)) * c;
        const gap = Math.max(0, c - dash);
        arcs += `<circle cx="60" cy="60" r="${r}" fill="none" stroke="${cat.color}" stroke-width="11"
          stroke-dasharray="${dash.toFixed(2)} ${gap.toFixed(2)}"
          stroke-dashoffset="${(-offset).toFixed(2)}"
          stroke-linecap="butt"
          transform="rotate(-90 60 60)"/>`;
        offset += dash;
      }
    } else {
      const dash = available ? (clamped / 100) * c : 0;
      arcs = `<circle cx="60" cy="60" r="${r}" fill="none" stroke="${color}" stroke-width="11"
        stroke-dasharray="${dash.toFixed(2)} ${c.toFixed(2)}"
        stroke-linecap="${clamped >= 99.5 ? 'butt' : 'round'}"
        transform="rotate(-90 60 60)"/>`;
    }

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
      ${arcs}
      ${ticks}
      <text x="60" y="57" text-anchor="middle" fill="var(--cm-fg)" font-size="18" font-weight="700" font-family="var(--cm-font)">${pctLabel}</text>
      <text x="60" y="73" text-anchor="middle" fill="var(--cm-muted)" font-size="10" font-family="var(--cm-font)">used</text>
    `;
  }

  function renderBreakdown(breakdown, available) {
    const bar = $('bdBar');
    const legend = $('bdLegend');
    if (!bar || !legend) return;
    const t = langPack();
    const total = available && breakdown ? Number(breakdown.total) || 0 : 0;

    if (!available || total <= 0) {
      bar.innerHTML = '';
      legend.innerHTML = CATEGORY_KEYS.map((cat) => {
        const meta = t.categories[cat.key];
        const cls = ['bd-item', 'zero', cat.fullRow ? 'full-row' : ''].filter(Boolean).join(' ');
        return `
          <div class="${cls}" title="${escHtml(meta.label)} — ${escHtml(meta.tip)}">
            <span class="bd-name"><span class="bd-dot" style="background:${cat.color}"></span><span class="bd-name-lbl">${escHtml(meta.label)}</span></span>
            <span class="bd-val">--</span>
          </div>
        `;
      }).join('');
      return;
    }

    bar.innerHTML = CATEGORY_KEYS.map((cat) => {
      const val = Math.max(0, Number(breakdown[cat.key]) || 0);
      if (val <= 0) return '';
      const meta = t.categories[cat.key];
      const pct = (val / total) * 100;
      return `<div style="width:${pct.toFixed(2)}%;background:${cat.color}" title="${escHtml(meta.label)}: ${fmtTokens(val)} (${pct.toFixed(1)}%) — ${escHtml(meta.tip)}"></div>`;
    }).join('');

    legend.innerHTML = CATEGORY_KEYS.map((cat) => {
      const val = Math.max(0, Number(breakdown[cat.key]) || 0);
      const meta = t.categories[cat.key];
      const pct = Math.round((val / total) * 100);
      const cls = ['bd-item', val === 0 ? 'zero' : '', cat.fullRow ? 'full-row' : ''].filter(Boolean).join(' ');
      return `
        <div class="${cls}" title="${escHtml(meta.label)}: ${val.toLocaleString()} tokens (${pct}%) — ${escHtml(meta.tip)}">
          <span class="bd-name"><span class="bd-dot" style="background:${cat.color}"></span><span class="bd-name-lbl">${escHtml(meta.label)}</span></span>
          <span class="bd-val">${fmtTokens(val)}<span class="bd-pct">${pct}%</span></span>
        </div>
      `;
    }).join('');
  }

  function renderQuotaPieSvg(pct, level) {
    const r = 24;
    const c = 2 * Math.PI * r;
    const clamped = Math.max(0, Math.min(100, Number(pct) || 0));
    const dash = (clamped / 100) * c;
    const color = levelColor(level);
    return `
      <svg class="q-pie-svg" viewBox="0 0 60 60" aria-label="${clamped}% left">
        <circle cx="30" cy="30" r="${r}" fill="none" stroke="var(--cm-track)" stroke-width="6.5"/>
        <circle cx="30" cy="30" r="${r}" fill="none" stroke="${color}" stroke-width="6.5"
          stroke-dasharray="${dash.toFixed(2)} ${c.toFixed(2)}"
          stroke-linecap="${clamped >= 99.5 ? 'butt' : 'round'}"
          transform="rotate(-90 30 30)"/>
        <text x="30" y="34.5" text-anchor="middle" fill="var(--cm-fg)" font-size="13.5" font-weight="700" font-family="var(--cm-font)">${clamped}%</text>
      </svg>
    `;
  }

  function renderContext(d) {
    lastContextData = d;
    if (d.uiLanguage) applyUiLanguage(d.uiLanguage);
    const t = langPack();
    $('convInfo').textContent = d.conversationId ? `Conv: ${d.conversationId.slice(0, 8)}` : 'Conv: --';
    if (!d.available) {
      $('tokText').textContent = t.waiting;
      $('badge').textContent = t.idleBadge;
      $('badge').title = '';
      setLevelClasses($('dot'), 'green');
      setLevelClasses($('badge'), 'green');
      $('barRole').setAttribute('aria-valuenow', '0');
      $('statInput').textContent = '--';
      $('statCache').textContent = '--';
      $('statOutput').textContent = '--';
      $('statModel').textContent = '--';
      renderContextPie(0, 'green', false, null);
      renderBreakdown(null, false);
      return;
    }

    const lvl = d.level || 'green';
    const pct = Number(d.percent || 0);
    const isTh = uiLang === 'th';
    $('tokText').textContent = `${fmtTokens(d.usedTokens)} / ${fmtTokens(d.capacity)} tokens`;
    $('tokText').title = `${Number(d.usedTokens).toLocaleString()} / ${Number(d.capacity).toLocaleString()} tokens`;
    $('badge').textContent = isTh ? (d.labelTh || lvl) : (d.labelEn || d.label || lvl);
    $('badge').title = isTh ? (d.adviceTh || d.label || '') : (d.adviceEn || d.label || '');
    setLevelClasses($('dot'), lvl);
    setLevelClasses($('badge'), lvl);

    $('barRole').setAttribute('aria-valuenow', String(pct));
    $('statInput').textContent = fmtTokens(d.inputTokens);
    $('statCache').textContent = fmtTokens(d.cacheReadTokens);
    $('statOutput').textContent = fmtTokens(d.outputTokens);
    $('statModel').textContent = d.model || 'auto';
    $('statModel').title = d.model || 'auto';
    renderContextPie(pct, lvl, true, d.breakdown || null);
    renderBreakdown(d.breakdown || null, true);
  }

  function renderQuota(q) {
    lastQuotaData = q;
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
    const t = langPack();
    $('quotaStatus').textContent = q.refreshing ? 'Refreshing...' : 'Remaining';
    list.innerHTML = q.groups.map((g) => {
      const items = (g.buckets || []).map((b) => {
        const pct = Math.max(0, Math.min(100, Number(b.remainingPct) || 0));
        const lvl = b.level || 'green';
        const rst = b.resetIn ? escHtml(b.resetIn) : 'Full';
        const waitLvl = b.resetLevel || fallbackResetLevel(b.resetTime, b.window || b.windowLabel);
        const safeWaitLvl = waitLvl === 'red' || waitLvl === 'orange' ? waitLvl : 'green';
        const tip = t.quotaTip(g.name, b.windowLabel, pct, b.resetIn, b.resetRatioPct);
        return `
          <div class="q-pie-item" title="${escHtml(tip)}">
            <span class="q-pie-win">${escHtml(b.windowLabel)}</span>
            ${renderQuotaPieSvg(pct, lvl)}
            <span class="q-pie-reset wait-${safeWaitLvl}">${rst}</span>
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
      if (data.uiLanguage) applyUiLanguage(data.uiLanguage);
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
  if ($('ringModeBtn')) {
    $('ringModeBtn').addEventListener('click', () => {
      ringMode = ringMode === 'type' ? 'level' : 'type';
      try {
        localStorage.setItem(RING_MODE_KEY, ringMode);
      } catch (err) {
        console.warn('[context-meter] Failed to persist ring mode to localStorage:', err);
      }
      updateRingModeBtn();
      if (lastContextData) renderContext(lastContextData);
    });
  }
  document.addEventListener('visibilitychange', () => { if (!document.hidden) { pollContext(); pollQuota(false); } });

  updateRingModeBtn();
  renderContextPie(0, 'green', false, null);
  renderBreakdown(null, false);
  pollContext();
  pollQuota(false);
})();
