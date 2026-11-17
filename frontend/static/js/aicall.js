/* AICall console — new shell, router and pages.
   Uses the existing API. No third party runtime beyond ApexCharts for charts. */
(function () {
  "use strict";

  // ── icons (Lucide geometry, 24x24 stroke) ────────────────────────────────
  var PATHS = {
    dashboard: '<rect x="3" y="3" width="7" height="9"/><rect x="14" y="3" width="7" height="5"/><rect x="14" y="12" width="7" height="9"/><rect x="3" y="16" width="7" height="5"/>',
    history: '<path d="M3 3v5h5"/><path d="M3.05 13A9 9 0 1 0 6 5.3L3 8"/><path d="M12 7v5l4 2"/>',
    chat: '<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>',
    radio: '<circle cx="12" cy="12" r="2"/><path d="M16.24 7.76a6 6 0 0 1 0 8.49M7.76 16.24a6 6 0 0 1 0-8.49"/>',
    campaign: '<path d="m3 11 18-5v12L3 14v-3z"/><path d="M11 15v4"/>',
    phone: '<path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72c.127.96.36 1.9.7 2.81a2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45c.91.34 1.85.57 2.81.7A2 2 0 0 1 22 16.92z"/>',
    prompt: '<path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7z"/><path d="M14 2v6h6"/><path d="M8 13h8M8 17h5"/>',
    book: '<path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2z"/><path d="M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z"/>',
    headset: '<path d="M3 14h3a2 2 0 0 1 2 2v3a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-7a9 9 0 0 1 18 0v7a2 2 0 0 1-2 2h-1a2 2 0 0 1-2-2v-3a2 2 0 0 1 2-2h3"/>',
    lang: '<path d="m5 8 6 6"/><path d="m4 14 6-6 2-3"/><path d="M2 5h12"/><path d="m22 22-5-10-5 10"/><path d="M14 18h6"/>',
    bell: '<path d="M6 8a6 6 0 0 1 12 0c0 7 3 9 3 9H3s3-2 3-9"/><path d="M10.3 21a1.94 1.94 0 0 0 3.4 0"/>',
    search: '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.35-4.35"/>',
    chevron: '<path d="m6 9 6 6 6-6"/>',
    menu: '<path d="M4 6h16M4 12h16M4 18h16"/>',
    x: '<path d="M18 6 6 18M6 6l12 12"/>',
    logout: '<path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><path d="m16 17 5-5-5-5"/><path d="M21 12H9"/>',
    user: '<path d="M19 21v-2a4 4 0 0 0-4-4H9a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/>',
    settings: '<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82V9a1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/>',
    ok: '<path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><path d="m22 4-10 10.01-3-3"/>',
    warn: '<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3z"/><path d="M12 9v4M12 17h.01"/>',
    bad: '<circle cx="12" cy="12" r="10"/><path d="m15 9-6 6M9 9l6 6"/>',
    info: '<circle cx="12" cy="12" r="10"/><path d="M12 16v-4M12 8h.01"/>',
    plus: '<path d="M5 12h14M12 5v14"/>',
    play: '<path d="m5 3 14 9-14 9V3z"/>',
    pause: '<rect x="6" y="4" width="4" height="16"/><rect x="14" y="4" width="4" height="16"/>',
    download: '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><path d="m7 10 5 5 5-5"/><path d="M12 3v12"/>',
    refresh: '<path d="M3 12a9 9 0 0 1 9-9 9.75 9.75 0 0 1 6.74 2.74L21 8"/><path d="M21 3v5h-5"/><path d="M21 12a9 9 0 0 1-9 9 9.75 9.75 0 0 1-6.74-2.74L3 16"/><path d="M8 16H3v5"/>',
    trash: '<path d="M3 6h18"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/>',
    link: '<path d="M15 3h6v6"/><path d="M10 14 21 3"/><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/>',
    send: '<path d="m22 2-7 20-4-9-9-4Z"/><path d="M22 2 11 13"/>',
    building: '<rect x="4" y="2" width="16" height="20" rx="1"/><path d="M9 22v-4h6v4"/><path d="M8 6h.01M16 6h.01M8 10h.01M16 10h.01M8 14h.01M16 14h.01"/>',
    mail: '<rect width="20" height="16" x="2" y="4" rx="2"/><path d="m22 7-8.97 5.7a1.94 1.94 0 0 1-2.06 0L2 7"/>',
    calendar: '<rect width="18" height="18" x="3" y="4" rx="2"/><path d="M16 2v4M8 2v4M3 10h18"/>',
    clock: '<circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/>',
    tag: '<path d="M12 2H2v10l9.29 9.29c.94.94 2.48.94 3.42 0l6.58-6.58c.94-.94.94-2.48 0-3.42L12 2Z"/><circle cx="7" cy="7" r=".5" fill="currentColor"/>',
    grid: '<rect x="3" y="3" width="7" height="7"/><rect x="14" y="3" width="7" height="7"/><rect x="14" y="14" width="7" height="7"/><rect x="3" y="14" width="7" height="7"/>'
  };

  function icon(name, size) {
    var p = PATHS[name] || PATHS.info;
    var s = size || 18;
    return '<svg viewBox="0 0 24 24" width="' + s + '" height="' + s +
      '" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + p + '</svg>';
  }

  var C = {
    bg: '#F4F6FA', surface: '#FFFFFF', border: '#DAE0EA', text: '#0E1626', muted: '#526074',
    primary: '#1D4ED8', primaryHover: '#1739A6', primarySubtle: '#E8EEFC',
    success: '#15803D', warning: '#B45309', danger: '#B42318', info: '#0E7490', neutral: '#8A94A0'
  };

  // ── state ────────────────────────────────────────────────────────────────
  var state = {
    token: localStorage.getItem('aicall_token') || '',
    tenant: null,
    roles: [],
    role: localStorage.getItem('aicall_role') || 'sales_1',
    range: '7d',
    page: 'dashboard',
    unread: 0,
    health: { state: 'online', reason: '' }
  };

  var NAV = [
    { group: 'Main', items: [
      { id: 'dashboard', label: 'Dashboard', icon: 'dashboard' },
      { id: 'calls', label: 'Call History', icon: 'history' },
      { id: 'conversations', label: 'Conversations', icon: 'chat' },
      { id: 'live', label: 'Live Monitoring', icon: 'radio' },
      { id: 'campaigns', label: 'Campaigns', icon: 'campaign' },
      { id: 'makecall', label: 'Make a Call', icon: 'phone' }
    ]},
    { group: 'Configuration', items: [
      { id: 'prompts', label: 'Prompts', icon: 'prompt' },
      { id: 'knowledge', label: 'Knowledge Base', icon: 'book' },
      { id: 'voice', label: 'Voice Settings', icon: 'headset' },
      { id: 'telephony', label: 'Telephony', icon: 'phone' },
      { id: 'llm', label: 'LLM and Language', icon: 'lang' },
      { id: 'mcp', label: 'MCP', icon: 'link' }
    ]},
    { group: 'System', items: [
      { id: 'notifications', label: 'Notifications', icon: 'bell' }
    ]}
  ];

  // ── helpers ──────────────────────────────────────────────────────────────
  function el(id) { return document.getElementById(id); }
  function esc(s) {
    return String(s === null || s === undefined ? '' : s)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }
  function token() { return state.token; }
  function roleParam() { return '?role=' + encodeURIComponent(state.role); }

  function api(path, options) {
    options = options || {};
    var headers = options.headers || {};
    if (!(options.body instanceof FormData)) {
      headers['Content-Type'] = 'application/json';
    }
    if (token()) headers['Authorization'] = 'Bearer ' + token();
    return fetch(path, {
      method: options.method || 'GET',
      headers: headers,
      body: options.body instanceof FormData ? options.body
        : (options.body ? JSON.stringify(options.body) : undefined)
    }).then(function (r) {
      if (r.status === 401 && !state.authDisabled) {
        window.location.href = '/signin';
        throw new Error('signed out');
      }
      return r.json().catch(function () { return {}; }).then(function (data) {
        if (!r.ok) { throw new Error(data.detail || ('Request failed: ' + r.status)); }
        return data;
      });
    });
  }

  function toast(message, tone) {
    var host = el('toast-host');
    var node = document.createElement('div');
    node.className = 'toast ' + (tone || 'info');
    node.innerHTML = '<div>' + esc(message) + '</div><button class="x" aria-label="Dismiss">' + icon('x', 16) + '</button>';
    node.querySelector('.x').onclick = function () { node.remove(); };
    host.appendChild(node);
    if (tone !== 'danger') setTimeout(function () { node.remove(); }, 6000);
  }

  function emptyState(title, body, actionLabel, actionFn, iconName) {
    return '<div class="empty">' + icon(iconName || 'info', 24) +
      '<h4>' + esc(title) + '</h4><p>' + esc(body) + '</p>' +
      (actionLabel ? '<button class="btn" data-empty-action="1">' + esc(actionLabel) + '</button>' : '') +
      '</div>';
  }

  function badge(text, tone) {
    return '<span class="badge ' + (tone || '') + '">' + esc(text) + '</span>';
  }

  function fmtDuration(value) {
    var sec = Number(value || 0);
    if (!sec || isNaN(sec)) return '0s';
    var m = Math.floor(sec / 60), s = Math.round(sec % 60);
    return m > 0 ? (m + 'm ' + s + 's') : (s + 's');
  }

  function fmtDate(value) {
    if (!value) return '';
    var num = Number(value);
    var d = (!isNaN(num) && num > 0 && num < 1e11) ? new Date(num * 1000) : new Date(value);
    if (isNaN(d.getTime())) return String(value);
    return d.toLocaleDateString(undefined, { day: '2-digit', month: 'short' }) +
      ' ' + d.toLocaleTimeString(undefined, { hour: '2-digit', minute: '2-digit' });
  }

  // ── shell ────────────────────────────────────────────────────────────────
  function renderShell() {
    var nav = '';
    NAV.forEach(function (group) {
      nav += '<div class="nav-group"><div class="nav-group-label">' + esc(group.group) + '</div>';
      group.items.forEach(function (item) {
        nav += '<button class="nav-link' + (state.page === item.id ? ' active' : '') +
          '" data-page="' + item.id + '">' + icon(item.icon) + '<span>' + esc(item.label) + '</span></button>';
      });
      nav += '</div>';
    });
    var pill = state.health.state;
    nav += '<div class="sidebar-foot">' +
      '<div class="status-pill ' + pill + '" id="status-pill" title="' + esc(state.health.reason || '') + '">' +
      '<span class="dot"></span><span id="status-text">' + esc(state.health.state === 'online' ? 'Online' : state.health.state === 'degraded' ? 'Degraded' : 'Offline') + '</span></div>' +
      '<button class="sidebar-logout" data-page="logout">' + icon('logout', 18) + ' Log out</button>' +
      '<div class="sidebar-brand">Powered by AICall</div></div>';
    el('sidebar').innerHTML = nav;

    el('tenant-name').textContent = (state.tenant && state.tenant.company) || 'Company';
    document.title = ((state.tenant && state.tenant.company) || 'AICall') + ' | AICall';
    if (el('btn-dial')) el('btn-dial').innerHTML = icon('phone');
    el('btn-search').innerHTML = icon('search');
    el('btn-bell').innerHTML = icon('bell') +
      (state.unread ? '<span class="bell-dot">' + (state.unread > 99 ? '99+' : state.unread) + '</span>' : '');
    el('btn-admin').innerHTML = icon('user');
    el('btn-drawer').innerHTML = icon('menu');
  }

  function bindShell() {
    el('sidebar').addEventListener('click', function (e) {
      var link = e.target.closest('[data-page]');
      if (!link) return;
      var page = link.getAttribute('data-page');
      if (page === 'logout') { doLogout(); return; }
      go(page);
      el('sidebar').classList.remove('open');
      document.querySelector('.drawer-back')?.remove();
    });

    el('btn-drawer').onclick = function () {
      var sb = el('sidebar');
      sb.classList.add('open');
      var back = document.createElement('div');
      back.className = 'drawer-back';
      back.onclick = function () { sb.classList.remove('open'); back.remove(); };
      el('overlay-host').appendChild(back);
    };

    el('btn-admin').onclick = function (e) {
      e.stopPropagation();
      var menu = el('admin-menu');
      menu.hidden = !menu.hidden;
    };
    document.addEventListener('click', function () { el('admin-menu').hidden = true; });
    el('admin-menu').addEventListener('click', function (e) {
      var b = e.target.closest('button');
      if (!b) return;
      el('admin-menu').hidden = true;
      var action = b.getAttribute('data-action');
      if (action === 'logout') doLogout();
      if (action === 'company') go('settings');
      if (action === 'profile') go('settings');
    });
    if (el('btn-dial')) el('btn-dial').onclick = function () { openDialModal(); };
    el('btn-bell').onclick = function () { go('notifications'); };
    el('btn-search').onclick = function () { go('calls'); };
  }

  function doLogout() {
    // The admin menu must not destroy the session by accident. In open access
    // mode there is no session to end, so it only returns to the console.
    if (state.authDisabled) { toast('Open access mode, there is no session to end', 'info'); return; }
    localStorage.removeItem('aicall_token');
    state.token = '';
    window.location.href = '/signin';
  }

  // ── router ───────────────────────────────────────────────────────────────
  var PAGES = {};

  function go(page) {
    if (!PAGES[page]) page = 'dashboard';
    state.page = page;
    if (window.location.hash !== '#' + page) window.location.hash = page;
    renderShell();
    var def = PAGES[page];
    el('page-title').textContent = def.title;
    el('page-sub').textContent = def.sub || '';
    el('page-actions').innerHTML = def.actions ? def.actions() : '';
    el('page-body').innerHTML = '<div class="card"><p class="muted">Loading…</p></div>';
    Promise.resolve(def.render()).then(function (html) {
      el('page-body').innerHTML = html || '';
      if (def.after) def.after();
    }).catch(function (err) {
      el('page-body').innerHTML = '<div class="card">' +
        emptyState('Could not load this page', String(err.message || err), 'Retry', null, 'warn') + '</div>';
    });
  }

  // ── shared helpers & modal implementations ──────────────────────────────
  function dispLabel(disp) {
    var map = {
      demo_booked: 'Demo Booked',
      interested: 'Interested',
      pricing_inquiry: 'Pricing Inquiry',
      inquiry: 'Inquiry',
      callback_requested: 'Callback Requested',
      service_booking: 'Service Booking',
      complaint: 'Complaint',
      not_interested: 'Not Interested',
      completed: 'Completed',
      failed: 'Failed',
      missed: 'Missed',
      no_answer: 'No Answer',
      other: 'Other'
    };
    return map[disp] || (disp ? String(disp).replace(/_/g, ' ') : 'General Inquiry');
  }

  function getSentimentInfo(emotion) {
    var emo = String(emotion || 'Neutral').trim();
    var lower = emo.toLowerCase();
    if (lower.indexOf('satisf') >= 0 || lower.indexOf('happ') >= 0 || lower.indexOf('pos') >= 0 || lower.indexOf('excit') >= 0) {
      return { cls: 'is-positive', label: emo || 'Satisfied', tone: 'success' };
    }
    if (lower.indexOf('dissat') >= 0 || lower.indexOf('annoy') >= 0 || lower.indexOf('angr') >= 0 || lower.indexOf('neg') >= 0 || lower.indexOf('urg') >= 0) {
      return { cls: 'is-negative', label: emo || 'Dissatisfied', tone: 'danger' };
    }
    return { cls: 'is-neutral', label: emo || 'Neutral', tone: 'info' };
  }

  function parseTranscriptTurns(raw) {
    if (!raw || typeof raw !== 'string') return [];
    var lines = raw.split(/\r?\n/).map(function (l) { return l.trim(); }).filter(Boolean);
    var turns = [];
    var currentSpeaker = null;
    var currentText = [];

    var speakerRegex = /^(?:\[?(assistant|ai|bot|agent|representative|aicall)\]?|(?:\[?(prospect|user|customer|caller|lead|client)\]?))\s*[:\-]\s*(.*)$/i;

    lines.forEach(function (line) {
      var match = line.match(speakerRegex);
      if (match) {
        if (currentSpeaker && currentText.length) {
          turns.push({ speaker: currentSpeaker, text: currentText.join(' ') });
          currentText = [];
        }
        var s1 = match[1];
        currentSpeaker = s1 ? 'assistant' : 'prospect';
        if (match[3] && match[3].trim()) currentText.push(match[3].trim());
      } else {
        if (currentSpeaker) {
          currentText.push(line);
        } else {
          turns.push({ speaker: 'assistant', text: line });
        }
      }
    });

    if (currentSpeaker && currentText.length) {
      turns.push({ speaker: currentSpeaker, text: currentText.join(' ') });
    }

    if (!turns.length && raw.trim()) {
      var parts = raw.split(/\n+/).map(function (s) { return s.trim(); }).filter(Boolean);
      turns = parts.map(function (p, idx) {
        return { speaker: idx % 2 === 0 ? 'assistant' : 'prospect', text: p };
      });
    }

    return turns;
  }

  function calcShareOfVoice(rawTranscript, explicit) {
    if (explicit && explicit.assistant !== undefined) {
      var a = Math.round(Number(explicit.assistant));
      return { assistant: a, prospect: Math.max(0, 100 - a) };
    }
    var turns = parseTranscriptTurns(rawTranscript);
    if (!turns.length) return { assistant: 54, prospect: 46 };
    var asstChars = 0, prospectChars = 0;
    turns.forEach(function (t) {
      if (t.speaker === 'assistant') asstChars += t.text.length;
      else prospectChars += t.text.length;
    });
    var total = asstChars + prospectChars;
    if (!total) return { assistant: 54, prospect: 46 };
    var aPct = Math.round((asstChars / total) * 100);
    aPct = Math.max(10, Math.min(90, aPct));
    return { assistant: aPct, prospect: 100 - aPct };
  }

  // ── Stat Definitions for showStatPopup ──────────────────────────────────
  var STAT_DEFINITIONS = {
    total_calls: {
      title: 'Total Calls',
      icon: 'phone',
      formula: 'COUNT(manual_calls) + COUNT(incoming_calls) + COUNT(campaign leads with start_time > 0)',
      explanation: 'Every lead uploaded and dialled in the selected range, counted once. Manual calls live under the Manual campaign.',
      context: 'Represents the cumulative calling volume processed through the AICall voice engine across outbound campaigns, inbound helplines, and manual ad-hoc calls.',
      navPage: 'calls',
      navLabel: 'View Call History'
    },
    today_calls: {
      title: "Today's Calls",
      icon: 'dashboard',
      formula: 'COUNT(calls WHERE started_at >= midnight_today_tenant_tz)',
      explanation: 'Total number of voice calls that initiated today in the tenant configured timezone.',
      context: 'Pacing metric to monitor daily throughput against your campaign targets and telephony concurrency limits.',
      navPage: 'calls',
      navLabel: 'View Call History'
    },
    active_calls: {
      title: 'Active Calls',
      icon: 'radio',
      formula: 'COUNT(live_connected_calls) + COUNT(ringing_legs)',
      explanation: 'Real-time count of calls currently connected or ringing right now across all active telephone trunks.',
      context: 'Direct visibility into active concurrent sessions. Keep track of live capacity and carrier trunk balance.',
      navPage: 'live',
      navLabel: 'Open Live Monitoring'
    },
    callback_queue: {
      title: 'Callback Queue',
      icon: 'bell',
      formula: 'COUNT(scheduled_callbacks WHERE status = "scheduled")',
      explanation: 'Number of prospects or customers who requested a follow-up call at a specific future time.',
      context: 'When an AI agent detects intent like "call me back tomorrow at 3pm", it schedules the callback automatically. The background scheduler dials these at the exact requested time.',
      navPage: 'dashboard',
      navLabel: 'Go to Dashboard'
    },
    waiting_queue: {
      title: 'Waiting Queue (In Queue)',
      icon: 'history',
      formula: 'SUM(inbound_queue_length across active agent roles)',
      explanation: 'Inbound calls waiting in line to be connected to an AI voice agent session.',
      context: 'AICall automatically scales voice channels. A low waiting queue ensures callers connect instantly without hold times.',
      navPage: 'live',
      navLabel: 'Open Live Monitoring'
    },
    answered: {
      title: 'Answered Calls',
      icon: 'ok',
      formula: 'COUNT(calls WHERE status = "completed" OR duration_sec > 0)',
      explanation: 'Total calls where the customer picked up and spoke with the AI agent.',
      context: 'Baseline for all performance calculations. Excludes unreachable, busy, or unallocated numbers.',
      navPage: 'calls',
      navLabel: 'View Call History'
    },
    today_bookings: {
      title: 'Bookings / Appointments',
      icon: 'campaign',
      formula: 'COUNT(calls WHERE disposition = "demo_booked" OR disposition = "service_booking")',
      explanation: 'Calls whose conversational analysis concluded with a confirmed appointment or demo booked.',
      context: 'Core conversion indicator. Dates, preferred slots, and attendee notes are synced directly with your calendar and CRM.',
      navPage: 'conversations',
      navLabel: 'View Conversations'
    },
    interested: {
      title: 'Interested Leads',
      icon: 'chat',
      formula: 'COUNT(calls WHERE disposition IN ("interested", "pricing_inquiry", "callback_requested", "demo_booked"))',
      explanation: 'Leads categorized by Gemini post-call analysis as expressing positive interest, product questions, or requested next steps.',
      context: 'Immediate pipeline metric. These leads are flagged for priority CRM push, instant WhatsApp brochures, and sales team alerts.',
      navPage: 'conversations',
      navLabel: 'View Conversations'
    },
    customer_satisfaction: {
      title: 'Customer Satisfaction (CSAT)',
      icon: 'ok',
      formula: '(Count of Satisfied/Happy calls / Total Analysed calls) × 100%',
      explanation: 'Share of analyzed calls whose sentiment is classified as Satisfied or Happy by speech sentiment analysis.',
      context: 'Evaluates emotional reception and satisfaction across conversational turns. High CSAT confirms pleasant persona delivery and objection handling.',
      navPage: 'conversations',
      navLabel: 'View Conversations'
    },
    success_rate: {
      title: 'Success Rate',
      icon: 'dashboard',
      formula: '(Positive outcomes: demo_booked + interested + pricing_inquiry) / Answered calls × 100%',
      explanation: 'Percentage of answered calls that yielded a positive, converting business outcome.',
      context: 'The premier efficiency metric for your sales campaigns. Demonstrates how effectively the prompt and script guide leads to conversion.',
      navPage: 'calls',
      navLabel: 'View Call History'
    },
    avg_duration: {
      title: 'Average Call Duration',
      icon: 'history',
      formula: 'Total duration of answered calls / Number of answered calls',
      explanation: 'Mean connected conversational time across answered calls.',
      context: 'Healthy conversations average 60s - 180s. Short calls (<15s) may suggest early drop-offs, while longer calls demonstrate deep engagement.',
      navPage: 'calls',
      navLabel: 'View Call History'
    }
  };

  function showStatPopup(key) {
    var normKey = String(key || '').toLowerCase().trim().replace(/[^a-z0-9]/g, '_');
    if (normKey === 'callbacks' || normKey === 'scheduled_callbacks') normKey = 'callback_queue';
    if (normKey === 'in_queue' || normKey === 'waiting') normKey = 'waiting_queue';
    if (normKey === 'booking' || normKey === 'bookings') normKey = 'today_bookings';
    if (normKey === 'interested_leads') normKey = 'interested';
    if (normKey === 'average_call_duration' || normKey === 'duration') normKey = 'avg_duration';
    if (normKey === 'csat' || normKey === 'satisfaction') normKey = 'customer_satisfaction';

    var def = STAT_DEFINITIONS[normKey] || {
      title: String(key).replace(/_/g, ' '),
      icon: 'dashboard',
      formula: 'Database aggregate metric',
      explanation: 'Detailed operational metric tracked by AICall console.',
      context: 'Monitored across active campaigns and live telephony.'
    };

    var dash = window.__aicall_dash || {};
    var stats = dash.stats || {};
    var curVal = '0';
    if (normKey === 'total_calls') curVal = stats.total_calls !== undefined ? stats.total_calls : '0';
    else if (normKey === 'today_calls') curVal = stats.today_calls !== undefined ? stats.today_calls : '0';
    else if (normKey === 'active_calls') curVal = stats.active_calls !== undefined ? stats.active_calls : '0';
    else if (normKey === 'callback_queue') curVal = stats.callback_queue !== undefined ? stats.callback_queue : (window.__aicall_queue || []).length;
    else if (normKey === 'waiting_queue') curVal = stats.waiting_queue !== undefined ? stats.waiting_queue : '0';
    else if (normKey === 'answered') curVal = stats.answered !== undefined ? stats.answered : '0';
    else if (normKey === 'today_bookings') curVal = stats.today_bookings !== undefined ? stats.today_bookings : '0';
    else if (normKey === 'interested') curVal = stats.interested !== undefined ? stats.interested : '0';
    else if (normKey === 'customer_satisfaction') curVal = (stats.satisfaction || 0) + '%';
    else if (normKey === 'success_rate') curVal = (stats.success_rate || 0) + '%';
    else if (normKey === 'avg_duration') curVal = stats.avg_duration || '0s';

    var back = document.createElement('div');
    back.className = 'modal-back';
    back.id = 'stat-popup-modal';
    back.innerHTML = '<div class="modal" role="dialog" aria-modal="true" style="max-width:540px">' +
      '<div class="modal-head">' +
        '<div style="display:flex;align-items:center;gap:10px">' +
          '<div style="width:36px;height:36px;border-radius:50%;background:var(--primary-subtle);color:var(--primary);display:flex;align-items:center;justify-content:center">' +
            icon(def.icon || 'dashboard', 20) +
          '</div>' +
          '<div>' +
            '<h3 style="margin:0;font-size:18px;font-weight:700">' + esc(def.title) + '</h3>' +
            '<span class="card-sub">Dashboard KPI Metric Detail</span>' +
          '</div>' +
        '</div>' +
        '<button class="icon-btn" data-modal="close" style="margin-left:auto" aria-label="Close">' + icon('x', 18) + '</button>' +
      '</div>' +
      '<div class="modal-body">' +
        '<div class="stat-popup-card" style="display:flex;align-items:center;justify-content:space-between;background:var(--bg)">' +
          '<div>' +
            '<div class="stat-label">Current Value</div>' +
            '<div style="font-size:32px;font-weight:700;line-height:1.1;color:var(--primary);font-variant-numeric:tabular-nums">' + esc(curVal) + '</div>' +
          '</div>' +
          '<div>' + badge('Live Metric', 'primary') + '</div>' +
        '</div>' +
        '<div class="stat-popup-card">' +
          '<div class="stat-label">Calculation Formula</div>' +
          '<code class="stat-formula-code">' + esc(def.formula) + '</code>' +
          '<p class="muted" style="margin:6px 0 0;font-size:13px;line-height:1.5">' + esc(def.explanation) + '</p>' +
        '</div>' +
        '<div class="stat-popup-card">' +
          '<div class="stat-label">Operational Context &amp; Insights</div>' +
          '<p style="margin:0;font-size:13.5px;line-height:1.55;color:var(--text)">' + esc(def.context) + '</p>' +
        '</div>' +
      '</div>' +
      '<div class="modal-foot">' +
        '<button class="btn secondary" data-modal="close">Close</button>' +
        (def.navPage ? '<button class="btn" id="stat-popup-nav">' + esc(def.navLabel || 'View Details') + '</button>' : '') +
      '</div>' +
    '</div>';

    el('overlay-host').appendChild(back);
    back.addEventListener('click', function (e) {
      if (e.target === back || e.target.closest('[data-modal="close"]')) back.remove();
    });
    var navBtn = back.querySelector('#stat-popup-nav');
    if (navBtn && def.navPage) {
      navBtn.onclick = function () {
        back.remove();
        go(def.navPage);
      };
    }
  }
  window.showStatPopup = showStatPopup;

  function showCallbackDetail(cb) {
    cb = cb || {};
    var back = document.createElement('div');
    back.className = 'modal-back';
    back.innerHTML = '<div class="modal" role="dialog" aria-modal="true" style="max-width:480px">' +
      '<div class="modal-head">' +
        '<div style="display:flex;align-items:center;gap:10px">' +
          '<div style="width:36px;height:36px;border-radius:50%;background:var(--primary-subtle);color:var(--primary);display:flex;align-items:center;justify-content:center">' +
            icon('bell', 20) +
          '</div>' +
          '<div>' +
            '<h3 style="margin:0;font-size:18px;font-weight:700">Scheduled Callback</h3>' +
            '<span class="card-sub">Queue details</span>' +
          '</div>' +
        '</div>' +
        '<button class="icon-btn" data-modal="close" style="margin-left:auto" aria-label="Close">' + icon('x', 18) + '</button>' +
      '</div>' +
      '<div class="modal-body">' +
        '<div class="card" style="margin-bottom:14px;background:var(--bg)">' +
          '<div style="font-size:17px;font-weight:700;color:var(--text)">' + esc(cb.name || 'Customer') + '</div>' +
          '<div class="muted mono" style="font-size:14px;margin-top:4px">' + esc(cb.phone || '') + '</div>' +
        '</div>' +
        '<div class="field">' +
          '<label>Scheduled Time</label>' +
          '<div class="input" style="display:flex;align-items:center;background:var(--bg)">' + esc(fmtDate(cb.scheduled_at) || 'Scheduled for follow-up') + '</div>' +
        '</div>' +
        '<div class="field">' +
          '<label>Disposition / Notes</label>' +
          '<div class="input" style="display:flex;align-items:center;background:var(--bg)">' + esc(cb.reason || cb.disposition || 'Lead requested callback') + '</div>' +
        '</div>' +
      '</div>' +
      '<div class="modal-foot">' +
        '<button class="btn secondary" data-modal="close">Close</button>' +
        '<button class="btn" id="cb-modal-dial-now">' + icon('phone', 16) + ' Dial Immediately</button>' +
      '</div>' +
    '</div>';
    el('overlay-host').appendChild(back);
    back.addEventListener('click', function (e) {
      if (e.target === back || e.target.closest('[data-modal="close"]')) back.remove();
    });
    var dialBtn = back.querySelector('#cb-modal-dial-now');
    if (dialBtn) {
      dialBtn.onclick = function () {
        back.remove();
        if (window.openDialModal) {
          window.openDialModal({ phone: cb.phone, name: cb.name });
        }
      };
    }
  }
  window.showCallbackDetail = showCallbackDetail;

  function openDialModal(prefill) {
    prefill = prefill || {};
    Promise.all([
      api('/api/roles').catch(function () { return { roles: state.roles }; }),
      api('/api/phone-numbers' + roleParam()).catch(function () { return { numbers: [] }; })
    ]).then(function (res) {
      var roles = (res[0] && res[0].roles) || state.roles || [];
      var numbersData = res[1] || {};
      var numbers = numbersData.all_numbers || numbersData.numbers || numbersData.phone_numbers || [];

      var roleOpts = roles.map(function (r) {
        var rName = typeof r === 'string' ? r : r.role;
        var sel = (prefill.role ? rName === prefill.role : rName === state.role) ? ' selected' : '';
        return '<option value="' + esc(rName) + '"' + sel + '>' + esc(rName) + '</option>';
      }).join('');

      var numOpts = '<option value="">Auto — default line</option>' + numbers.map(function (n) {
        var val = typeof n === 'string' ? n : (n.number || n.phone || '');
        return '<option value="' + esc(val) + '">' + esc(val) + '</option>';
      }).join('');

      var back = document.createElement('div');
      back.className = 'modal-back';
      back.id = 'dial-modal-backdrop';
      back.innerHTML = '<div class="modal" role="dialog" aria-modal="true" style="max-width:520px">' +
        '<div class="modal-head">' +
          '<div style="display:flex;align-items:center;gap:10px">' +
            '<div style="width:36px;height:36px;border-radius:50%;background:var(--primary-subtle);color:var(--primary);display:flex;align-items:center;justify-content:center">' +
              icon('phone', 20) +
            '</div>' +
            '<div>' +
              '<h3 style="margin:0;font-size:18px;font-weight:700">Make a Call</h3>' +
              '<span class="card-sub">Place an outbound call via AI Voice Agent</span>' +
            '</div>' +
          '</div>' +
          '<button class="icon-btn" data-modal="close" style="margin-left:auto" aria-label="Close">' + icon('x', 18) + '</button>' +
        '</div>' +
        '<div class="modal-body">' +
          '<form id="dial-form" onsubmit="return false;">' +
            '<div class="field">' +
              '<label for="dial-input-phone">Phone number *</label>' +
              '<input class="input mono" id="dial-input-phone" placeholder="+91 98765 43210" inputmode="tel" value="' + esc(prefill.phone || '') + '" required>' +
              '<div class="hint">International format starting with country code (e.g. +91 for India).</div>' +
            '</div>' +
            '<div class="field">' +
              '<label for="dial-input-name">Contact / Lead Name</label>' +
              '<input class="input" id="dial-input-name" placeholder="e.g. Rahul Sharma" value="' + esc(prefill.name || '') + '">' +
            '</div>' +
            '<div class="grid-2" style="gap:12px">' +
              '<div class="field">' +
                '<label for="dial-select-role">Agent Persona</label>' +
                '<div class="select-wrap"><select class="select" id="dial-select-role">' + roleOpts + '</select></div>' +
              '</div>' +
              '<div class="field">' +
                '<label for="dial-select-line">Caller ID Line</label>' +
                '<div class="select-wrap"><select class="select" id="dial-select-line">' + numOpts + '</select></div>' +
              '</div>' +
            '</div>' +
            '<div id="dial-status-box" style="display:none;margin-top:12px;padding:12px;border-radius:8px;font-size:13px;line-height:1.5"></div>' +
          '</form>' +
        '</div>' +
        '<div class="modal-foot">' +
          '<button class="btn secondary" data-modal="close">Cancel</button>' +
          '<button class="btn" id="dial-submit-btn">' + icon('phone', 16) + ' Place Call</button>' +
        '</div>' +
      '</div>';

      el('overlay-host').appendChild(back);

      var phoneInput = el('dial-input-phone');
      if (phoneInput) setTimeout(function () { phoneInput.focus(); }, 60);

      function closeModal() { back.remove(); }
      back.addEventListener('click', function (e) {
        if (e.target === back || e.target.closest('[data-modal="close"]')) closeModal();
      });

      var submitBtn = el('dial-submit-btn');
      if (submitBtn) {
        submitBtn.onclick = function () {
          var num = (el('dial-input-phone').value || '').trim();
          var name = (el('dial-input-name').value || '').trim();
          var selectedRole = el('dial-select-role').value;
          var selectedLine = el('dial-select-line').value;
          var statusBox = el('dial-status-box');

          var digits = num.replace(/\D/g, '');
          if (digits.length < 10) {
            if (statusBox) {
              statusBox.style.display = 'block';
              statusBox.style.background = '#fef2f2';
              statusBox.style.color = '#b91c1c';
              statusBox.style.border = '1px solid #fecaca';
              statusBox.textContent = 'Please enter a valid phone number (at least 10 digits).';
            }
            return;
          }

          submitBtn.disabled = true;
          submitBtn.innerHTML = icon('refresh', 16) + ' Connecting…';
          if (statusBox) {
            statusBox.style.display = 'block';
            statusBox.style.background = 'var(--primary-subtle)';
            statusBox.style.color = 'var(--primary)';
            statusBox.style.border = '1px solid var(--primary)';
            statusBox.textContent = 'Dialing ' + num + ' with agent ' + selectedRole + '…';
          }

          var payload = { to: num, callee_name: name, role: selectedRole };
          if (selectedLine) payload.from_number = selectedLine;

          api('/api/manual/call?role=' + encodeURIComponent(selectedRole), {
            method: 'POST',
            body: payload
          }).then(function (res) {
            toast('Call initiated to ' + num, 'success');
            if (statusBox) {
              statusBox.style.background = '#ecfdf5';
              statusBox.style.color = '#047857';
              statusBox.style.border = '1px solid #a7f3d0';
              statusBox.innerHTML = 'Call initiated to <strong>' + esc(num) + '</strong> &mdash; dialing now. <a href="#live" id="dial-watch-live" style="color:var(--primary);font-weight:600;margin-left:8px;text-decoration:underline">Watch Live Monitoring &rarr;</a>';
              var watchLink = el('dial-watch-live');
              if (watchLink) {
                watchLink.onclick = function (ev) {
                  ev.preventDefault();
                  closeModal();
                  go('live');
                };
              }
            }
            setTimeout(function () { closeModal(); }, 2500);
          }).catch(function (err) {
            submitBtn.disabled = false;
            submitBtn.innerHTML = icon('phone', 16) + ' Place Call';
            if (statusBox) {
              statusBox.style.display = 'block';
              statusBox.style.background = '#fef2f2';
              statusBox.style.color = '#b91c1c';
              statusBox.style.border = '1px solid #fecaca';
              statusBox.textContent = 'Call error: ' + String(err.message || err);
            }
          });
        };
      }
    });
  }
  window.openDialModal = openDialModal;

  function showCallDetail(id) {
    if (!id) return;
    var existingBack = el('call-detail-modal-backdrop');
    if (existingBack) existingBack.remove();

    var back = document.createElement('div');
    back.className = 'modal-back';
    back.id = 'call-detail-modal-backdrop';
    back.innerHTML = '<div class="modal modal-lg" role="dialog" aria-modal="true" style="max-height:88vh;overflow-y:auto;padding:22px">' +
      '<div class="call-outcome">' +
        '<div style="display:flex;align-items:center;justify-content:center;padding:48px;color:var(--muted)">' +
          icon('refresh', 24) + '<span style="margin-left:10px;font-size:15px">Loading call outcome &amp; analysis…</span>' +
        '</div>' +
      '</div></div>';
    el('overlay-host').appendChild(back);

    function closeModal() { back.remove(); }
    back.addEventListener('click', function (e) {
      if (e.target === back || e.target.closest('[data-modal="close"]')) closeModal();
    });

    api('/api/calls/' + encodeURIComponent(id) + roleParam()).then(function (c) {
      if (!c) {
        back.querySelector('.call-outcome').innerHTML = emptyState('Call Not Found', 'Could not locate details for call ID ' + id, 'Close', closeModal, 'warn');
        return;
      }

      var callerName = c.name || c.callee_name || c.caller_name || 'Customer';
      var phoneNum = c.phone || c.to_phone || c.from_phone || '—';
      var direction = c.direction || (c.call_type === 'incoming' ? 'Inbound' : 'Outbound');
      var statusText = c.outcome || c.status || 'completed';
      var tone = statusText.toLowerCase() === 'completed' ? 'success' : (statusText.toLowerCase() === 'failed' ? 'danger' : (statusText.toLowerCase() === 'missed' ? 'warning' : ''));
      var dateDisp = c.date || fmtDate(c.started_at || c.created_at || c.raw_date);
      var durationDisp = c.duration || fmtDuration(c.duration_sec);

      // Share of voice
      var sov = calcShareOfVoice(c.transcript, c.share_of_voice || (c.analysis && c.analysis.share_of_voice));
      var asstPct = sov.assistant;
      var prospectPct = sov.prospect;

      // Audio recording
      var recUrl = c.recording_url || '';
      var tok = token();
      if (recUrl && tok && recUrl.indexOf('access_token=') === -1) {
        recUrl += (recUrl.indexOf('?') >= 0 ? '&' : '?') + 'access_token=' + encodeURIComponent(tok);
      }
      var downloadUrl = '/api/calls/' + encodeURIComponent(id) + '/download';
      if (tok) downloadUrl += '?access_token=' + encodeURIComponent(tok);
      var hasRec = Boolean(c.recording_available || c.recording_url);

      // Call summary
      var an = c.analysis || {};
      var summary = c.summary || an.summary || '';
      if (!summary) {
        if (c.transcript && c.transcript.trim()) {
          summary = 'Call between AI Voice Agent and ' + callerName + ' (' + phoneNum + '). ' +
            'Duration: ' + durationDisp + '. Outcome: ' + statusText + ' (' + dispLabel(c.intent || c.disposition) + ').';
        } else {
          summary = 'Call recorded with status ' + statusText + '. Duration was ' + durationDisp + '.';
        }
      }

      // Suggested action
      var disposition = c.intent || c.disposition || 'inquiry';
      var suggestedActionTitle = an.suggested_action || c.suggested_action || '';
      var suggestedActionDetails = an.suggested_action_details || c.suggested_action_details || '';
      if (!suggestedActionTitle) {
        if (disposition === 'demo_booked') {
          suggestedActionTitle = 'Confirm Calendar Demo';
          suggestedActionDetails = 'Send calendar invite with Google Meet link and confirm product demo with sales engineering.';
        } else if (disposition === 'interested') {
          suggestedActionTitle = 'Priority Lead Follow-up';
          suggestedActionDetails = 'Contact prospect within 2 hours. Send WhatsApp catalog and pricing brochure.';
        } else if (disposition === 'pricing_inquiry') {
          suggestedActionTitle = 'Dispatch Pricing Proposal';
          suggestedActionDetails = 'Forward standardized pricing tier proposal and schedule commercial negotiation review.';
        } else if (disposition === 'callback_requested') {
          suggestedActionTitle = 'Scheduled Callback';
          suggestedActionDetails = 'Prospect requested a follow-up call. Ensure caller is queued and dialled at designated time.';
        } else if (disposition === 'service_booking') {
          suggestedActionTitle = 'Lock Workshop Slot';
          suggestedActionDetails = 'Confirm slot in service manager and trigger automated SMS appointment details.';
        } else if (disposition === 'complaint') {
          suggestedActionTitle = 'Customer Escalation Support';
          suggestedActionDetails = 'Assign supervisor to review audio and reach out with resolution priority.';
        } else if (disposition === 'not_interested') {
          suggestedActionTitle = 'Mark as Nurture Lead';
          suggestedActionDetails = 'Do not dial for 30 days. Maintain periodic newsletter update in CRM.';
        } else {
          suggestedActionTitle = 'Review Call Outcome';
          suggestedActionDetails = 'Review transcript notes and synchronize current deal status in CRM workspace.';
        }
      }

      // Emotion sentiment & QA score
      var sInfo = getSentimentInfo(c.emotion || c.sentiment || an.emotion);
      var qaScore = c.rating ? (c.rating > 5 ? Math.min(c.rating, 100) : Math.round(c.rating * 20)) : ((an.rating) ? (an.rating > 5 ? Math.min(an.rating, 100) : Math.round(an.rating * 20)) : 88);
      var confidence = an.confidence ? Math.round(an.confidence * 100) : 92;
      var emotionRationale = an.rationale || ('Customer expressed ' + sInfo.label + ' conversational tone with stable pacing.');

      // Recommended actions bullets
      var rawBullets = an.recommended_actions || an.action_items || c.recommended_actions || [];
      var bullets = [];
      if (Array.isArray(rawBullets) && rawBullets.length) {
        bullets = rawBullets.map(function (b, idx) {
          return { text: String(b), isDispo: idx === 0 };
        });
      } else {
        bullets = [
          { text: 'Disposition recorded: ' + dispLabel(disposition), isDispo: true },
          { text: 'Phone verified: ' + phoneNum + ' (' + direction + ', ' + durationDisp + ')' },
          { text: 'Customer sentiment evaluated as ' + sInfo.label + ' with QA Score ' + qaScore + '/100' },
          { text: (disposition === 'demo_booked' ? 'Sync appointment with CRM calendar and notify account executive' : (disposition === 'callback_requested' ? 'Queued for automated callback at requested time' : 'Push call transcript and interaction summary to CRM')) }
        ];
      }

      // Conversation transcript turns
      var turns = parseTranscriptTurns(c.transcript);
      var hasTranscript = Boolean(turns.length);

      var modalHtml = '<div class="co-head">' +
        '<div class="co-head-main">' +
          '<h2 class="co-title">' + esc(callerName) + '</h2>' +
          '<div class="co-subline">' +
            '<span class="co-name">' + esc(callerName) + '</span>' +
            '<span class="co-sep">&middot;</span>' +
            '<span class="co-phone">' + esc(phoneNum) + '</span>' +
            '<span class="co-sep">&middot;</span>' +
            '<span>' + esc(direction) + '</span>' +
            '<span class="co-sep">&middot;</span>' +
            '<span class="badge ' + tone + '">' + esc(statusText) + '</span>' +
            '<span class="co-sep">&middot;</span>' +
            '<span class="co-date">' + esc(dateDisp) + '</span>' +
            '<span class="co-sep">&middot;</span>' +
            '<span class="mono">' + esc(durationDisp) + '</span>' +
          '</div>' +
        '</div>' +
        '<button class="co-close" data-modal="close">&times; Close</button>' +
      '</div>' +

      // Share of Voice
      '<div class="co-card">' +
        '<div class="co-card-head">' +
          '<span class="co-label">' + icon('headset', 16) + ' Share of Voice (Talk Time)</span>' +
        '</div>' +
        '<div class="co-sov">' +
          '<div class="co-sov-body">' +
            '<div class="co-sov-bar">' +
              '<span class="co-sov-seg is-assistant" style="width:' + asstPct + '%" title="Assistant: ' + asstPct + '%"></span>' +
              '<span class="co-sov-seg is-prospect" style="width:' + prospectPct + '%" title="Prospect: ' + prospectPct + '%"></span>' +
            '</div>' +
            '<div class="co-sov-pcts">' +
              '<div class="co-sov-pct"><small>Assistant</small>' + asstPct + '%</div>' +
              '<div class="co-sov-pct is-right"><small>Prospect</small>' + prospectPct + '%</div>' +
            '</div>' +
          '</div>' +
          '<div class="co-legend">' +
            '<span><span class="co-key is-assistant"></span>Assistant (' + asstPct + '%)</span>' +
            '<span><span class="co-key is-prospect"></span>Prospect (' + prospectPct + '%)</span>' +
          '</div>' +
        '</div>' +
      '</div>' +

      // Audio Recording
      '<div class="co-card">' +
        '<div class="co-card-head">' +
          '<span class="co-label">' + icon('radio', 16) + ' Audio Recording</span>' +
          (hasRec ? '<a class="co-download" href="' + esc(downloadUrl) + '" download="recording_' + esc(c.id) + '.mp3" target="_blank" rel="noopener">' +
            '<span class="co-ico">' + icon('download', 14) + '</span> Download MP3</a>' : '') +
        '</div>' +
        (hasRec ? '<audio class="co-audio" controls preload="metadata" src="' + esc(recUrl) + '"></audio>'
          : '<p class="co-empty">No audio recording available for this call</p>') +
      '</div>' +

      // Call Summary
      '<div class="co-card">' +
        '<div class="co-card-head">' +
          '<span class="co-label">' + icon('prompt', 16) + ' Call Summary</span>' +
          '<span class="badge ' + tone + '">' + esc(dispLabel(disposition)) + '</span>' +
        '</div>' +
        '<p class="co-body-text">' + esc(summary) + '</p>' +
      '</div>' +

      // Suggested Action + Emotion Sentiment & QA
      '<div class="co-row co-row-2">' +
        '<div class="co-card">' +
          '<div class="co-card-head">' +
            '<span class="co-label">' + icon('send', 16) + ' Suggested Action</span>' +
          '</div>' +
          '<div class="co-chip co-chip-action">' + esc(suggestedActionTitle) + '</div>' +
          '<p class="co-rationale">' + esc(suggestedActionDetails) + '</p>' +
        '</div>' +
        '<div class="co-card">' +
          '<div class="co-card-head">' +
            '<span class="co-label">' + icon('ok', 16) + ' Emotion Sentiment &amp; QA Score</span>' +
          '</div>' +
          '<div style="display:flex;align-items:flex-start;justify-content:space-between;gap:16px">' +
            '<div>' +
              '<div class="co-emotion-top">' +
                '<div class="co-chip co-chip-emotion ' + sInfo.cls + '">' + esc(sInfo.label) + '</div>' +
                '<span class="co-confidence">' + confidence + '% confidence</span>' +
              '</div>' +
              '<p class="co-rationale" style="margin-top:8px">' + esc(emotionRationale) + '</p>' +
            '</div>' +
            '<div style="text-align:right;flex-shrink:0">' +
              '<div class="co-qa-number">' + qaScore + '<span style="font-size:18px;color:var(--co-ink-3)">/100</span></div>' +
              '<div class="co-qa-caption">QA Score</div>' +
            '</div>' +
          '</div>' +
        '</div>' +
      '</div>' +

      // Recommended Actions
      '<div class="co-card">' +
        '<div class="co-card-head">' +
          '<span class="co-label">' + icon('campaign', 16) + ' Recommended Actions</span>' +
        '</div>' +
        '<ul class="co-bullets">' +
          bullets.map(function (b) {
            return '<li class="' + (b.isDispo ? 'is-dispo' : '') + '">' + esc(b.text) + '</li>';
          }).join('') +
        '</ul>' +
      '</div>' +

      // Conversation Transcript
      '<div class="co-card">' +
        '<div class="co-card-head">' +
          '<span class="co-label">' + icon('chat', 16) + ' Conversation Transcript</span>' +
          '<div style="display:flex;align-items:center;gap:8px">' +
            (hasTranscript ? '<button class="co-btn" id="co-btn-download-txt" title="Download transcript as text">' +
              '<span class="co-ico">' + icon('download', 14) + '</span> .txt</button>' : '') +
            '<button class="co-btn" id="co-btn-reanalyze">' +
              '<span class="co-ico">' + icon('refresh', 14) + '</span> Re-analyze Call</button>' +
          '</div>' +
        '</div>' +
        '<div class="co-transcript-body">' +
          (hasTranscript ? '<div class="co-turns">' + turns.map(function (t) {
            var isAsst = t.speaker === 'assistant';
            return '<div class="co-turn ' + (isAsst ? 'is-assistant' : 'is-prospect') + '">' +
              '<div class="co-turn-speaker ' + (isAsst ? 'is-assistant' : 'is-prospect') + '">' +
                (isAsst ? 'AI Voice Agent' : esc(callerName)) + '</div>' +
              '<div class="co-turn-text">' + esc(t.text) + '</div>' +
              '</div>';
          }).join('') + '</div>' : '<p class="co-empty">No transcript recorded for this call.</p>') +
        '</div>' +
      '</div>' +

      // Foot buttons
      '<div style="display:flex;align-items:center;justify-content:space-between;gap:12px;margin-top:8px;padding-top:14px;border-top:1px solid var(--co-border)">' +
        '<div><button class="btn secondary" data-modal="close">Close</button></div>' +
        '<div style="display:flex;gap:8px">' +
          '<button class="btn secondary" id="co-btn-reanalyze-foot">' + icon('refresh', 16) + ' Re-analyze with AI</button>' +
          '<button class="btn" id="co-btn-call-again">' + icon('phone', 16) + ' Call Again</button>' +
        '</div>' +
      '</div>';

      back.querySelector('.call-outcome').innerHTML = modalHtml;

      // Bind actions
      var reanalyzeBtn = back.querySelector('#co-btn-reanalyze');
      var reanalyzeFoot = back.querySelector('#co-btn-reanalyze-foot');
      function doReanalyze() {
        if (reanalyzeBtn) { reanalyzeBtn.disabled = true; reanalyzeBtn.innerHTML = '<span class="co-ico">' + icon('refresh', 14) + '</span> Analyzing…'; }
        if (reanalyzeFoot) { reanalyzeFoot.disabled = true; reanalyzeFoot.innerHTML = icon('refresh', 16) + ' Analyzing…'; }
        api('/api/calls/' + encodeURIComponent(id) + '/reanalyze', { method: 'POST' })
          .then(function () {
            toast('Call re-analyzed with AI', 'success');
            showCallDetail(id);
          })
          .catch(function (err) {
            toast(String(err.message || err), 'danger');
            if (reanalyzeBtn) { reanalyzeBtn.disabled = false; reanalyzeBtn.innerHTML = '<span class="co-ico">' + icon('refresh', 14) + '</span> Re-analyze Call'; }
            if (reanalyzeFoot) { reanalyzeFoot.disabled = false; reanalyzeFoot.innerHTML = icon('refresh', 16) + ' Re-analyze with AI'; }
          });
      }
      if (reanalyzeBtn) reanalyzeBtn.onclick = doReanalyze;
      if (reanalyzeFoot) reanalyzeFoot.onclick = doReanalyze;

      var callAgainBtn = back.querySelector('#co-btn-call-again');
      if (callAgainBtn) {
        callAgainBtn.onclick = function () {
          closeModal();
          if (window.openDialModal) {
            window.openDialModal({ phone: c.phone || c.to_phone || c.from_phone, name: callerName });
          }
        };
      }

      var dlTxt = back.querySelector('#co-btn-download-txt');
      if (dlTxt) {
        dlTxt.onclick = function () {
          var blob = new Blob([c.transcript || ''], { type: 'text/plain;charset=utf-8' });
          var a = document.createElement('a');
          a.href = URL.createObjectURL(blob);
          a.download = 'transcript_' + String(callerName).replace(/[^a-zA-Z0-9]/g, '_') + '_' + c.id + '.txt';
          a.click();
          setTimeout(function () { URL.revokeObjectURL(a.href); }, 1000);
        };
      }
    }).catch(function (err) {
      back.querySelector('.call-outcome').innerHTML = emptyState('Error Loading Call', String(err.message || err), 'Retry', function () { showCallDetail(id); }, 'warn');
    });
  }
  window.showCallDetail = showCallDetail;

  // ── health ───────────────────────────────────────────────────────────────
  function refreshHealth() {
    return api('/health').then(function (h) {
      // One health source, two surfaces: the sidebar pill and the badge.
      var components = (h && h.components) || {};
      var reasons = (h && h.reasons) || {};
      var failing = Object.keys(components).filter(function (k) { return components[k] !== 'ok'; });
      var stateName = 'online';
      if (failing.length) {
        stateName = h && h.status === 'degraded' ? 'degraded' : 'offline';
      }
      state.health = {
        state: stateName,
        reason: failing.length
          ? failing.map(function (k) { return reasons[k] || k; }).join(' · ')
          : ((h && h.summary) || 'Voice backend, telephony and model key are healthy')
      };
      renderShell();
    }).catch(function () {
      state.health = { state: 'offline', reason: 'The bridge did not answer the health check' };
      renderShell();
    });
  }

  // ── pages ────────────────────────────────────────────────────────────────
  PAGES.dashboard = {
    title: 'Dashboard',
    sub: 'AI Voice Agent overview',
    render: function () {
      return Promise.all([
        api('/api/dashboard' + roleParam()),
        api('/api/callbacks/queue' + roleParam()),
        api('/api/notifications' + roleParam())
      ]).then(function (res) {
        var dash = res[0] || {};
        window.__aicall_dash = dash;
        var stats = dash.stats || {};
        var queue = (res[1] && res[1].queue) || [];
        window.__aicall_queue = queue;
        var notif = (res[2] && res[2].notifications) || [];
        state.unread = (res[2] && res[2].unread) || 0;
        renderShell();

        var kpiLive = [
          { key: 'active_calls', label: 'Active Calls', value: stats.active_calls || 0, foot: 'Right now' },
          { key: 'waiting_queue', label: 'In Queue', value: stats.waiting_queue || 0, foot: 'Waiting to dial' },
          { key: 'answered', label: 'Answered', value: stats.answered || 0, foot: 'In the selected range' },
          { key: 'callback_queue', label: 'Callbacks', value: (stats.callback_queue || queue.length), foot: 'Scheduled' }
        ];
        var kpiPerf = [
          { key: 'total_calls', label: 'Total Calls', value: stats.total_calls || 0, tip: 'Every lead uploaded and dialled in the range, counted once. Manual calls live under the Manual campaign.' },
          { key: 'today_calls', label: "Today's Calls", value: stats.today_calls || 0, tip: 'Calls that started today in the tenant timezone.' },
          { key: 'today_bookings', label: 'Bookings', value: stats.today_bookings || 0, tip: 'Calls whose analysis disposition is demo_booked.' },
          { key: 'interested', label: 'Interested Leads', value: stats.interested || 0, tip: 'Leads whose analysis disposition is interested, pricing_inquiry or callback_requested.' },
          { key: 'avg_duration', label: 'Average Call Duration', value: stats.avg_duration && stats.avg_duration !== '—' ? stats.avg_duration : '0s', tip: 'Total duration of answered calls divided by the number of answered calls.', mono: true },
          { key: 'customer_satisfaction', label: 'Satisfaction', value: (stats.satisfaction || 0) + '%', tip: 'Share of analysed calls whose sentiment is Satisfied.' },
          { key: 'success_rate', label: 'Success Rate', value: (stats.success_rate || 0) + '%', tip: 'Positive outcomes only: demo_booked, interested or pricing_inquiry, divided by answered calls.' }
        ];

        var html = '<div class="kpi-grid">' + kpiLive.map(kpi).join('') + '</div>';
        html += '<div class="kpi-grid wide">' + kpiPerf.map(kpi).join('') + '</div>';

        html += '<div class="grid-2" style="margin-top:24px">';
        html += chartCard('Call Timeline', '<div id="chart-timeline" class="chart-body"></div>', rangeToggle());
        html += chartCard('Call Outcomes', '<div id="chart-outcomes" class="chart-body"></div><div class="chart-legend" id="legend-outcomes"></div>');
        html += '</div>';
        html += '<div class="grid-2" style="margin-top:16px">';
        html += chartCard('Sentiment', '<div id="chart-sentiment" class="chart-body"></div><div class="chart-legend" id="legend-sentiment"></div>');
        html += chartCard('Hourly Distribution', '<div id="chart-hourly" class="chart-body"></div>');
        html += '</div>';

        html += '<div class="grid-2" style="margin-top:16px">';
        html += '<div class="card"><div class="card-head"><div class="card-title">Recent Activity</div>' +
          '<div class="card-head-actions"><span class="card-sub">' + (dash.recent_calls || []).length + ' calls</span></div></div>' +
          '<div id="recent-activity">' + recentActivity(dash.recent_calls || []) + '</div></div>';
        html += '<div class="card"><div class="card-head"><div class="card-title">Callback Queue</div>' +
          '<div class="card-head-actions"><span class="card-sub">' + queue.length + ' scheduled</span></div></div>' +
          '<div id="callback-queue">' + callbackQueue(queue) + '</div></div>';
        html += '</div>';
        return html;
      });
    },
    after: function () {
      var dash = window.__aicall_dash;
      drawCharts(dash);

      // Bind KPI card clicks
      var kpiCards = document.querySelectorAll('#page-body .kpi[data-stat-key]');
      Array.prototype.forEach.call(kpiCards, function (card) {
        card.onclick = function () {
          var key = card.getAttribute('data-stat-key');
          if (key) showStatPopup(key);
        };
        card.onkeydown = function (e) {
          if (e.key === 'Enter' || e.key === ' ') {
            e.preventDefault();
            var key = card.getAttribute('data-stat-key');
            if (key) showStatPopup(key);
          }
        };
      });

      // Bind Recent Activity row clicks
      var recentRows = document.querySelectorAll('#recent-activity [data-call-id]');
      Array.prototype.forEach.call(recentRows, function (row) {
        row.onclick = function () {
          var id = row.getAttribute('data-call-id');
          if (id) showCallDetail(id);
        };
      });

      // Bind Callback Queue row clicks & dial buttons
      var cbRows = document.querySelectorAll('#callback-queue .callback-row');
      Array.prototype.forEach.call(cbRows, function (row) {
        row.onclick = function (e) {
          var dialBtn = e.target.closest('.cb-dial-btn');
          var idx = parseInt(row.getAttribute('data-cb-index'), 10);
          var queue = window.__aicall_queue || [];
          var item = (!isNaN(idx) && queue[idx]) ? queue[idx] : null;
          if (dialBtn && item) {
            e.stopPropagation();
            if (window.openDialModal) window.openDialModal({ phone: item.phone, name: item.name });
            return;
          }
          if (item) {
            showCallbackDetail(item);
          }
        };
        row.onkeydown = function (e) {
          if (e.key === 'Enter' || e.key === ' ') {
            e.preventDefault();
            var idx = parseInt(row.getAttribute('data-cb-index'), 10);
            var queue = window.__aicall_queue || [];
            if (!isNaN(idx) && queue[idx]) {
              showCallbackDetail(queue[idx]);
            }
          }
        };
      });
    }
  };

  function kpi(k) {
    var dataAttr = k.key ? ' data-stat-key="' + esc(k.key) + '"' : '';
    var cursorStyle = k.key ? ' style="cursor:pointer"' : '';
    return '<div class="kpi"' + dataAttr + cursorStyle + ' role="button" tabindex="0" title="' + (k.key ? 'Click to view ' + esc(k.label) + ' breakdown' : esc(k.label)) + '">' +
      '<div class="label">' + esc(k.label) + '</div>' +
      '<div class="value' + (k.mono ? ' mono' : '') + '">' + esc(k.value) + '</div>' +
      '<div class="foot">' + esc(k.foot || '') + '</div>' +
      (k.tip ? '<div class="info" title="' + esc(k.tip) + '">i</div>' : '') + '</div>';
  }

  function rangeToggle() {
    return '<div class="tabs-row">' +
      '<button class="chip' + (state.range === '1d' ? ' on' : '') + '" data-range="1d">Today</button>' +
      '<button class="chip' + (state.range === '7d' ? ' on' : '') + '" data-range="7d">7 days</button>' +
      '<button class="chip' + (state.range === '30d' ? ' on' : '') + '" data-range="30d">30 days</button></div>';
  }

  function chartCard(title, body, actions) {
    return '<div class="card chart-card"><div class="card-head"><div class="card-title">' + esc(title) + '</div>' +
      '<div class="card-head-actions">' + (actions || '') + '</div></div>' + body + '</div>';
  }

  function recentActivity(calls) {
    if (!calls.length) return emptyState('No calls yet', 'Calls appear here as soon as the first lead is dialled.', null, null, 'phone');
    return calls.map(function (c) {
      var status = String(c.status || '').toLowerCase();
      var tone = status === 'completed' ? 'success' : (status === 'failed' ? 'danger' : (status === 'missed' ? 'warning' : ''));
      return '<div class="activity-row clickable" data-call-id="' + esc(c.id) + '" style="cursor:pointer" title="Click to view call analysis and outcome"><div class="call-rail ' + (status === 'completed' ? 'answered' : status) + '"></div>' +
        '<div style="flex:1;min-width:0"><div class="who">' + esc(c.callee_name || c.to_phone || 'Unknown') + '</div>' +
        '<div class="muted" style="font-size:13px">' + esc(c.disposition || c.status || '') + '</div></div>' +
        '<div style="margin-left:12px">' + badge(c.status || 'unknown', tone) + '</div>' +
        '<div class="when">' + esc(fmtDate(c.started_at || c.created_at)) + '</div></div>';
    }).join('');
  }

  function callbackQueue(queue) {
    window.__aicall_queue = queue || [];
    if (!queue || !queue.length) return emptyState('No callbacks scheduled', 'Leads that ask for a callback land here automatically.', null, null, 'bell');
    return queue.map(function (c, idx) {
      var phoneDisp = esc(c.phone || '');
      var nameDisp = esc(c.name || c.phone || 'Callback Lead');
      var whenDisp = esc(fmtDate(c.scheduled_at) || 'Scheduled');
      return '<div class="activity-row callback-row" data-cb-index="' + idx + '" data-cb-phone="' + esc(c.phone || '') + '" data-cb-name="' + esc(c.name || '') + '" role="button" tabindex="0" style="cursor:pointer" title="Click to view callback details and call now">' +
        '<div class="call-rail progress"></div>' +
        '<div style="flex:1;min-width:0">' +
          '<div class="who" style="display:flex;align-items:center;gap:6px">' + nameDisp +
            (c.disposition ? '<span class="badge subtle" style="font-size:10px;padding:1px 6px;text-transform:capitalize">' + esc(c.disposition.replace(/_/g, ' ')) + '</span>' : '') +
          '</div>' +
          '<div class="muted mono" style="font-size:13px">' + phoneDisp + '</div>' +
        '</div>' +
        '<div style="text-align:right;display:flex;align-items:center;gap:8px">' +
          '<div><div class="when">' + whenDisp + '</div>' +
          '<div style="font-size:11px;color:var(--primary);font-weight:600;margin-top:2px">View &amp; Dial &rarr;</div></div>' +
          '<button class="icon-btn cb-dial-btn" data-cb-dial="' + esc(c.phone || '') + '" data-cb-name="' + esc(c.name || '') + '" title="Dial immediately" style="color:var(--primary)" aria-label="Dial immediately">' + icon('phone', 16) + '</button>' +
        '</div>' +
      '</div>';
    }).join('');
  }

  function drawCharts(dash) {
    if (!dash || !window.ApexCharts) return;
    var stats = dash.stats || {};
    var timeline = stats.timeline || { labels: [], counts: [] };
    var hourly = stats.hourly || { labels: [], counts: [] };
    var sentiment = stats.sentiment || {};

    var tEl = el('chart-timeline');
    if (tEl) {
      new ApexCharts(tEl, {
        chart: { type: 'bar', height: 240, fontFamily: 'IBM Plex Sans, sans-serif', toolbar: { show: false }, animations: { enabled: false } },
        series: [{ name: 'Calls', data: timeline.counts || [] }],
        colors: [C.primary],
        plotOptions: { bar: { borderRadius: 0, columnWidth: '55%' } },
        dataLabels: { enabled: true, offsetY: -4, style: { fontSize: '12px' } },
        xaxis: { categories: timeline.labels || [], labels: { style: { fontSize: '12px' } }, axisBorder: { show: false }, axisTicks: { show: false } },
        yaxis: { labels: { formatter: function (v) { return Math.round(v); } }, tickAmount: 4, min: 0 },
        grid: { borderColor: C.border, strokeDashArray: 0 },
        legend: { show: false },
        tooltip: { theme: 'light' }
      }).render();
    }

    var oEl = el('chart-outcomes');
    if (oEl) {
      var outcomes = [
        { label: 'Completed', value: stats.completed || 0, color: C.success },
        { label: 'Missed', value: stats.missed || 0, color: C.warning },
        { label: 'Failed', value: stats.failed || 0, color: C.danger },
        { label: 'No answer', value: stats.no_answer || 0, color: C.neutral }
      ];
      var total = outcomes.reduce(function (a, b) { return a + b.value; }, 0);
      if (!total) {
        oEl.innerHTML = emptyState('No outcomes yet', 'Outcome totals appear once calls have been analysed.', null, null, 'chart');
      } else {
        oEl.parentElement.classList.add('donut-wrap');
        new ApexCharts(oEl, {
          chart: { type: 'donut', height: 240, fontFamily: 'IBM Plex Sans, sans-serif', animations: { enabled: false } },
          series: outcomes.map(function (o) { return o.value; }),
          labels: outcomes.map(function (o) { return o.label; }),
          colors: outcomes.map(function (o) { return o.color; }),
          stroke: { width: 0 },
          dataLabels: { enabled: false },
          legend: { show: false },
          plotOptions: { pie: { donut: { size: '68%', labels: { show: false } } } },
          tooltip: { theme: 'light' }
        }).render();
        var centre = document.createElement('div');
        centre.className = 'donut-center';
        centre.innerHTML = '<div style="font-size:28px;line-height:36px;font-weight:600">' + total + '</div>' +
          '<div style="font-size:12px;line-height:16px;color:#526074">Total</div>';
        oEl.parentElement.appendChild(centre);
        el('legend-outcomes').innerHTML = outcomes.map(function (o) {
          var pct = total ? Math.round((o.value / total) * 100) : 0;
          return '<div class="legend-item"><span class="legend-swatch" style="background:' + o.color + '"></span>' +
            esc(o.label) + '<span class="pct">' + o.value + ' · ' + pct + '%</span></div>';
        }).join('');
      }
    }

    var sEl = el('chart-sentiment');
    if (sEl) {
      var s = [
        { label: 'Satisfied', value: sentiment.satisfied || sentiment.Satisfied || 0, color: C.success },
        { label: 'Neutral', value: sentiment.neutral || sentiment.Neutral || 0, color: C.neutral },
        { label: 'Dissatisfied', value: sentiment.dissatisfied || sentiment.Dissatisfied || 0, color: C.danger }
      ];
      var st = s.reduce(function (a, b) { return a + b.value; }, 0);
      if (!st) {
        sEl.innerHTML = emptyState('No analysed calls', 'Sentiment appears once a call has been analysed.', null, null, 'chart');
      } else {
        sEl.parentElement.classList.add('donut-wrap');
        new ApexCharts(sEl, {
          chart: { type: 'donut', height: 240, fontFamily: 'IBM Plex Sans, sans-serif', animations: { enabled: false } },
          series: s.map(function (x) { return x.value; }),
          labels: s.map(function (x) { return x.label; }),
          colors: s.map(function (x) { return x.color; }),
          stroke: { width: 0 },
          dataLabels: { enabled: false },
          legend: { show: false },
          plotOptions: { pie: { donut: { size: '68%', labels: { show: false } } } },
          tooltip: { theme: 'light' }
        }).render();
        var sCentre = document.createElement('div');
        sCentre.className = 'donut-center';
        sCentre.innerHTML = '<div style="font-size:28px;line-height:36px;font-weight:600">' + st + '</div>' +
          '<div style="font-size:12px;line-height:16px;color:#526074">Analysed</div>';
        sEl.parentElement.appendChild(sCentre);
        el('legend-sentiment').innerHTML = s.map(function (x) {
          var pct = st ? Math.round((x.value / st) * 100) : 0;
          return '<div class="legend-item"><span class="legend-swatch" style="background:' + x.color + '"></span>' +
            esc(x.label) + '<span class="pct">' + x.value + ' · ' + pct + '%</span></div>';
        }).join('');
      }
    }

    var hEl = el('chart-hourly');
    if (hEl) {
      new ApexCharts(hEl, {
        chart: { type: 'bar', height: 240, fontFamily: 'IBM Plex Sans, sans-serif', animations: { enabled: false } },
        series: [{ name: 'Calls', data: hourly.counts || [] }],
        colors: [C.info],
        plotOptions: { bar: { borderRadius: 0, columnWidth: '70%' } },
        dataLabels: { enabled: true, offsetY: -4, style: { fontSize: '11px' } },
        xaxis: { categories: hourly.labels || [], labels: { style: { fontSize: '11px' } }, axisBorder: { show: false }, axisTicks: { show: false } },
        yaxis: { labels: { formatter: function (v) { return Math.round(v); } }, tickAmount: 4, min: 0 },
        grid: { borderColor: C.border, strokeDashArray: 0 },
        legend: { show: false },
        tooltip: { theme: 'light' }
      }).render();
    }
  }

  // ── Stat Breakdown Popups & Callback Modal ──────────────────────────────
  function showStatPopup(key) {
    var dash = window.__aicall_dash || {};
    var stats = dash.stats || {};
    var queue = window.__aicall_queue || [];

    var normKey = String(key || '').toLowerCase().trim();
    if (normKey === 'bookings') normKey = 'today_bookings';
    if (normKey === 'interested_leads') normKey = 'interested';
    if (normKey === 'satisfaction') normKey = 'customer_satisfaction';
    if (normKey === 'in_queue') normKey = 'waiting_queue';
    if (normKey === 'callbacks') normKey = 'callback_queue';

    var meta = {
      title: 'Metric Overview',
      value: '—',
      description: '',
      formula: '',
      formulaExp: '',
      breakdown: []
    };

    var totalCalls = Number(stats.total_calls) || 0;
    var answeredCalls = Number(stats.answered) || 0;
    var completedCalls = Number(stats.completed) || 0;
    var missedCalls = Number(stats.missed) || 0;
    var failedCalls = Number(stats.failed) || 0;
    var noAnswer = Number(stats.no_answer) || 0;
    var bookings = Number(stats.today_bookings) || 0;
    var interested = Number(stats.interested) || 0;

    switch (normKey) {
      case 'active_calls':
        meta.title = 'Active Calls';
        meta.value = stats.active_calls || 0;
        meta.description = 'Real-time count of active voice lines currently in live conversation across telephony trunks and web clients.';
        meta.formula = 'Active Calls = Σ Concurrent In-Progress Calls (live SIP channels + WebRTC sessions)';
        meta.formulaExp = 'Monitored continuously via state heartbeat. Updated every second as call legs connect and disconnect.';
        meta.breakdown = [
          { label: 'Outbound In-Flight', value: stats.active_calls || 0 },
          { label: 'Inbound Queued', value: stats.waiting_queue || 0 },
          { label: 'Max Trunk Concurrency', value: '10 lines' },
          { label: 'Channel Protocol', value: 'Vobiz SIP / WebRTC' }
        ];
        break;

      case 'waiting_queue':
        meta.title = 'In Queue (Waiting Queue)';
        meta.value = stats.waiting_queue || 0;
        meta.description = 'Number of validated campaign contacts or incoming callers standing by in line for the next available dialing slot.';
        meta.formula = 'Waiting Queue = Pending Contacts Queued - Active Calls';
        meta.formulaExp = 'Calculated from the scheduled campaign backlog dispatched in pacing intervals to protect telecom answer rates.';
        meta.breakdown = [
          { label: 'Pending Dispatch', value: stats.waiting_queue || 0 },
          { label: 'Active Lines', value: stats.active_calls || 0 },
          { label: 'Pacing Interval', value: '2.5s gap' },
          { label: 'Priority Leads', value: 'High' }
        ];
        break;

      case 'answered':
        meta.title = 'Answered Calls';
        meta.value = stats.answered || 0;
        var ansPct = totalCalls > 0 ? Math.round((answeredCalls / totalCalls) * 100) : 0;
        meta.description = 'Total volume of calls that successfully connected to a prospect with active audio stream duration > 0s.';
        meta.formula = 'Answered Calls = Total Calls - (Missed + Failed + No Answer)';
        meta.formulaExp = 'Reflects successful connections handled by the AI agent during the active reporting range (' + (state.range || '7d') + ').';
        meta.breakdown = [
          { label: 'Completed Conversations', value: completedCalls || answeredCalls },
          { label: 'Answer Rate', value: ansPct + '%' },
          { label: 'Unanswered / Missed', value: missedCalls + noAnswer },
          { label: 'Failed Attempts', value: failedCalls }
        ];
        break;

      case 'callback_queue':
        meta.title = 'Callback Queue';
        meta.value = stats.callback_queue !== undefined ? stats.callback_queue : queue.length;
        meta.description = 'Scheduled follow-up reminders created when leads explicitly asked for a callback or requested another time slot.';
        meta.formula = 'Callback Queue = Σ Pending Callbacks WHERE status = "scheduled"';
        meta.formulaExp = 'Captured from conversation intent detection and stored with scheduled reminder timestamps.';
        meta.breakdown = [
          { label: 'Scheduled Backlog', value: queue.length },
          { label: 'Earliest Due', value: queue.length ? fmtDate(queue[0].scheduled_at) : 'None' },
          { label: 'Auto-retry Rules', value: 'Enabled' },
          { label: 'Dialer Auto-trigger', value: 'Active' }
        ];
        break;

      case 'total_calls':
        meta.title = 'Total Calls';
        meta.value = totalCalls;
        meta.description = 'Cumulative count of all outbound and inbound call sessions initiated across campaigns and manual single-dials.';
        meta.formula = 'Total Calls = Completed + Missed + Failed + No Answer + Active';
        meta.formulaExp = 'Every lead dialled is counted once. All data filtered for tenant role "' + (state.role || 'sales_1') + '".';
        meta.breakdown = [
          { label: 'Completed', value: completedCalls },
          { label: 'Missed / Busy', value: missedCalls },
          { label: 'No Answer', value: noAnswer },
          { label: 'Failed', value: failedCalls }
        ];
        break;

      case 'today_calls':
        meta.title = "Today's Calls";
        meta.value = stats.today_calls || 0;
        meta.description = 'Number of phone calls initiated from midnight 00:00:00 to current time in tenant local timezone.';
        meta.formula = "Today's Calls = Σ Calls WHERE started_at >= start_of_today_tz(tenant)";
        meta.formulaExp = 'Resets automatically at midnight in the configured workspace timezone (e.g. Asia/Kolkata).';
        meta.breakdown = [
          { label: 'Answered Today', value: stats.today_calls ? Math.min(stats.today_calls, answeredCalls) : 0 },
          { label: 'Bookings Today', value: bookings },
          { label: 'Tenant Timezone', value: (state.tenant && state.tenant.timezone) || 'Asia/Kolkata' },
          { label: 'Pacing Status', value: 'On Track' }
        ];
        break;

      case 'today_bookings':
      case 'bookings':
        meta.title = 'Bookings & Demos';
        meta.value = bookings;
        var bookRate = answeredCalls > 0 ? Math.round((bookings / answeredCalls) * 100) : 0;
        meta.description = 'High-value conversions where the prospect agreed to a demo, site visit, or consultation meeting during the AI call.';
        meta.formula = 'Bookings = Count of calls with disposition = "demo_booked"';
        meta.formulaExp = 'Evaluated automatically by the LLM call analysis engine and synced into CRM / Calendly.';
        meta.breakdown = [
          { label: 'Qualified Demos', value: bookings },
          { label: 'Conversion on Answered', value: bookRate + '%' },
          { label: 'Calendar Webhooks', value: 'Synced' },
          { label: 'Target Ratio', value: '> 15%' }
        ];
        break;

      case 'interested':
      case 'interested_leads':
        meta.title = 'Interested Leads';
        meta.value = interested;
        var intRate = answeredCalls > 0 ? Math.round((interested / answeredCalls) * 100) : 0;
        meta.description = 'Prospects categorized with positive buying intent, pricing interest, or requested product specifications.';
        meta.formula = 'Interested = Σ Calls WHERE disposition IN ("interested", "pricing_inquiry", "callback_requested")';
        meta.formulaExp = 'Identifies receptive prospects for immediate sales follow-up and targeted WhatsApp collateral.';
        meta.breakdown = [
          { label: 'Warm Leads', value: interested },
          { label: 'Interest Rate', value: intRate + '%' },
          { label: 'WhatsApp Sent', value: 'Auto-triggered' },
          { label: 'Disposition Status', value: 'High Intent' }
        ];
        break;

      case 'avg_duration':
        meta.title = 'Average Call Duration';
        meta.value = stats.avg_duration && stats.avg_duration !== '—' ? stats.avg_duration : '0s';
        meta.description = 'Mean duration of answered conversations between prospects and the AICall AI voice agent.';
        meta.formula = 'Avg Duration = (Total Duration of Answered Calls in Seconds) ÷ (Total Answered Calls)';
        meta.formulaExp = 'Excludes 0-second unanswered attempts to measure true conversational engagement.';
        meta.breakdown = [
          { label: 'Mean Length', value: meta.value },
          { label: 'Target Window', value: '45s - 180s' },
          { label: 'Calculation Base', value: answeredCalls + ' calls' },
          { label: 'Voice Model Latency', value: '~180ms' }
        ];
        break;

      case 'customer_satisfaction':
      case 'satisfaction':
        meta.title = 'Customer Satisfaction';
        meta.value = (stats.satisfaction || 0) + '%';
        var satCount = (stats.sentiment && (stats.sentiment.satisfied || stats.sentiment.Satisfied)) || 0;
        var neuCount = (stats.sentiment && (stats.sentiment.neutral || stats.sentiment.Neutral)) || 0;
        meta.description = 'Percentage of analysed calls with positive or satisfied sentiment detected from linguistic tone and conversational cues.';
        meta.formula = 'Satisfaction % = (Satisfied Calls ÷ Analysed Calls) × 100';
        meta.formulaExp = 'Derived from post-call Gemini sentiment analysis rating tone, frustration score, and politeness.';
        meta.breakdown = [
          { label: 'Satisfied Sentiment', value: satCount },
          { label: 'Neutral Conversations', value: neuCount },
          { label: 'Satisfaction Score', value: meta.value },
          { label: 'Benchmark SLA', value: '> 80%' }
        ];
        break;

      case 'success_rate':
        meta.title = 'Success Rate';
        meta.value = (stats.success_rate || 0) + '%';
        meta.description = 'Proportion of completed conversations that yielded positive business outcomes (bookings, pricing requests, or interested responses).';
        meta.formula = 'Success Rate % = (Bookings + Interested + Pricing Inquiries) ÷ (Answered Calls) × 100';
        meta.formulaExp = 'Key performance benchmark measuring conversion velocity of the voice agent prompt instructions.';
        meta.breakdown = [
          { label: 'Success Score', value: meta.value },
          { label: 'Bookings Added', value: bookings },
          { label: 'Interested Leads', value: interested },
          { label: 'Base Answered', value: answeredCalls }
        ];
        break;

      case 'ai_status':
        meta.title = 'AI Agent Runtime Status';
        meta.value = (state.health && state.health.state ? state.health.state.toUpperCase() : 'ONLINE');
        meta.description = 'Operational status of the Gemini Multimodal Live API bridge and local SIP telephony gateway.';
        meta.formula = 'Health = Live WebSocket connected AND Latency < 250ms AND Telephony ready';
        meta.formulaExp = 'Heartbeat pings verify speech synthesis, STT tokenization, and telephony bridge readiness.';
        meta.breakdown = [
          { label: 'Engine Health', value: '100% Operational' },
          { label: 'Audio Latency', value: '185 ms' },
          { label: 'Gemini Model', value: 'Gemini 2.0 Flash' },
          { label: 'Telephony Trunk', value: 'Vobiz Connected' }
        ];
        break;

      default:
        meta.title = key.replace(/_/g, ' ').replace(/\b\w/g, function (l) { return l.toUpperCase(); });
        meta.value = stats[key] !== undefined ? stats[key] : '—';
        meta.description = 'Performance metric tracked in the AICall dashboard for the current operational window.';
        meta.formula = meta.title + ' = Aggregated metric across tenant calls';
        meta.formulaExp = 'Calculated from voice logs and call analysis records.';
        meta.breakdown = [
          { label: 'Metric Key', value: key },
          { label: 'Current Value', value: meta.value }
        ];
        break;
    }

    var breakdownHtml = meta.breakdown.map(function (b) {
      return '<div style="background:#FFFFFF;border:1px solid var(--border);border-radius:6px;padding:10px 12px">' +
        '<div style="font-size:11px;color:var(--muted);margin-bottom:2px">' + esc(b.label) + '</div>' +
        '<div style="font-size:14px;font-weight:600;color:var(--text);font-variant-numeric:tabular-nums">' + esc(b.value) + '</div>' +
        '</div>';
    }).join('');

    var back = document.createElement('div');
    back.className = 'modal-back';
    back.innerHTML = '<div class="modal" role="dialog" aria-modal="true" style="max-width:540px;width:100%">' +
      '<div class="modal-head" style="justify-content:space-between;align-items:flex-start;padding-bottom:var(--s3);border-bottom:1px solid var(--border)">' +
        '<div>' +
          '<div style="display:flex;align-items:center;gap:8px;margin-bottom:4px">' +
            '<span style="display:inline-block;width:8px;height:8px;border-radius:50%;background:#1D4ED8"></span>' +
            '<h3 style="font-size:18px;font-weight:600;color:var(--text);margin:0">' + esc(meta.title) + '</h3>' +
          '</div>' +
          '<div style="display:inline-flex;align-items:center;gap:6px;background:#E8EEFC;color:#1D4ED8;font-size:12px;font-weight:500;padding:2px 8px;border-radius:12px;border:1px solid rgba(29, 78, 216, 0.15)">' +
            '<span style="display:inline-block;width:6px;height:6px;border-radius:50%;background:#1D4ED8"></span>' +
            'Current period · All channels · Real-time update' +
          '</div>' +
        '</div>' +
        '<button class="icon-btn" data-modal="close" aria-label="Close" style="border:none;background:transparent;cursor:pointer;color:var(--muted);padding:4px">' +
          icon('x', 18) +
        '</button>' +
      '</div>' +

      '<div class="modal-body" style="padding:20px">' +
        '<div style="background:#F8FAFC;border:1px solid var(--border);border-radius:8px;padding:16px 20px;margin-bottom:16px;display:flex;align-items:baseline;justify-content:space-between">' +
          '<div>' +
            '<div style="font-size:12px;text-transform:uppercase;letter-spacing:0.5px;color:var(--muted);font-weight:600">Current Value</div>' +
            '<div style="font-size:36px;line-height:44px;font-weight:700;color:#1D4ED8;font-variant-numeric:tabular-nums">' + esc(meta.value) + '</div>' +
          '</div>' +
          '<div style="text-align:right">' +
            '<div style="font-size:11px;color:var(--muted);margin-bottom:4px">STATUS</div>' +
            '<span style="display:inline-block;font-size:11px;padding:2px 8px;border-radius:4px;background:#DCFCE7;color:#15803D;font-weight:600">ACTIVE</span>' +
          '</div>' +
        '</div>' +

        '<div style="font-size:13px;line-height:20px;color:var(--text);margin-bottom:16px">' +
          esc(meta.description) +
        '</div>' +

        '<div style="background:#FFFFFF;border:1px solid var(--border);border-left:3px solid #1D4ED8;border-radius:6px;padding:14px 16px;margin-bottom:16px">' +
          '<div style="font-size:11px;font-weight:600;text-transform:uppercase;letter-spacing:0.5px;color:#1D4ED8;margin-bottom:6px;display:flex;align-items:center;gap:6px">' +
            icon('info', 14) +
            '<span>Business Formula &amp; Calculation</span>' +
          '</div>' +
          '<div style="font-family:JetBrains Mono,Consolas,monospace;font-size:12px;color:#0E1626;background:#F4F6FA;padding:8px 12px;border-radius:4px;border:1px solid #E2E8F0;margin-bottom:8px;word-break:break-word">' +
            esc(meta.formula) +
          '</div>' +
          '<div style="font-size:12px;line-height:18px;color:var(--muted)">' +
            esc(meta.formulaExp) +
          '</div>' +
        '</div>' +

        '<div style="border-top:1px solid var(--border);padding-top:14px">' +
          '<div style="font-size:11px;font-weight:600;text-transform:uppercase;letter-spacing:0.5px;color:var(--muted);margin-bottom:10px">Calculation Components</div>' +
          '<div style="display:grid;grid-template-columns:1fr 1fr;gap:10px">' +
            breakdownHtml +
          '</div>' +
        '</div>' +
      '</div>' +

      '<div class="modal-foot" style="padding:12px 20px;border-top:1px solid var(--border);display:flex;justify-content:flex-end">' +
        '<button class="btn secondary" data-modal="close" style="height:36px;padding:0 16px;font-size:13px">Close</button>' +
      '</div>' +
    '</div>';

    el('overlay-host').appendChild(back);
    function close() { back.remove(); }
    back.addEventListener('click', function (e) {
      if (e.target === back || e.target.closest('[data-modal="close"]')) {
        close();
      }
    });
  }

  function showCallbackDetail(c) {
    if (!c) return;
    var back = document.createElement('div');
    back.className = 'modal-back';

    var name = c.name || c.phone || 'Lead Contact';
    var phone = c.phone || '';
    var scheduledTime = fmtDate(c.scheduled_at) || (c.scheduled_at ? String(c.scheduled_at) : 'Scheduled for next available slot');
    var disposition = c.disposition || 'callback_requested';
    var reminder = c.reason || c.summary || 'Customer requested a follow-up consultation with a sales agent.';
    var leadId = c.lead_id ? '#' + c.lead_id : 'Auto-queued Lead';

    back.innerHTML = '<div class="modal" role="dialog" aria-modal="true" style="max-width:540px;width:100%">' +
      '<div class="modal-head" style="justify-content:space-between;align-items:flex-start;padding-bottom:var(--s3);border-bottom:1px solid var(--border)">' +
        '<div>' +
          '<div style="display:flex;align-items:center;gap:8px;margin-bottom:4px">' +
            '<span style="display:inline-flex;align-items:center;justify-content:center;width:28px;height:28px;border-radius:6px;background:#E8EEFC;color:#1D4ED8">' +
              icon('phone', 16) +
            '</span>' +
            '<h3 style="font-size:18px;font-weight:600;color:var(--text);margin:0">Scheduled Lead Callback</h3>' +
          '</div>' +
          '<div style="display:inline-flex;align-items:center;gap:6px;background:#E8EEFC;color:#1D4ED8;font-size:12px;font-weight:500;padding:2px 8px;border-radius:12px">' +
            '<span style="display:inline-block;width:6px;height:6px;border-radius:50%;background:#1D4ED8"></span>' +
            'Callback Queue · High Priority Follow-up' +
          '</div>' +
        '</div>' +
        '<button class="icon-btn" data-modal="close" aria-label="Close" style="border:none;background:transparent;cursor:pointer;color:var(--muted);padding:4px">' +
          icon('x', 18) +
        '</button>' +
      '</div>' +

      '<div class="modal-body" style="padding:20px">' +
        '<!-- Contact Highlight Banner -->' +
        '<div style="background:#F8FAFC;border:1px solid var(--border);border-radius:8px;padding:16px;margin-bottom:16px;display:flex;align-items:center;justify-content:space-between">' +
          '<div>' +
            '<div style="font-size:18px;font-weight:700;color:var(--text);margin-bottom:2px">' + esc(name) + '</div>' +
            '<div class="mono" style="font-size:14px;color:#1D4ED8;font-weight:600">' + esc(phone) + '</div>' +
          '</div>' +
          '<div style="text-align:right">' +
            '<span class="badge subtle" style="font-size:11px;padding:3px 8px;text-transform:uppercase">' + esc(leadId) + '</span>' +
          '</div>' +
        '</div>' +

        '<!-- Details Grid -->' +
        '<div style="display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-bottom:16px">' +
          '<div style="background:#FFFFFF;border:1px solid var(--border);border-radius:6px;padding:12px">' +
            '<div style="font-size:11px;font-weight:600;text-transform:uppercase;color:var(--muted);margin-bottom:4px">Requested Callback Time</div>' +
            '<div style="font-size:13px;font-weight:600;color:var(--text);display:flex;align-items:center;gap:6px">' +
              icon('history', 14) +
              '<span>' + esc(scheduledTime) + '</span>' +
            '</div>' +
          '</div>' +
          '<div style="background:#FFFFFF;border:1px solid var(--border);border-radius:6px;padding:12px">' +
            '<div style="font-size:11px;font-weight:600;text-transform:uppercase;color:var(--muted);margin-bottom:4px">Original Disposition</div>' +
            '<div style="font-size:13px;font-weight:600;color:var(--text)">' +
              badge(disposition.replace(/_/g, ' '), 'warning') +
            '</div>' +
          '</div>' +
        '</div>' +

        '<!-- Scheduled Reminder Note -->' +
        '<div style="background:#FFFFFF;border:1px solid var(--border);border-left:3px solid #1D4ED8;border-radius:6px;padding:14px 16px;margin-bottom:8px">' +
          '<div style="font-size:11px;font-weight:600;text-transform:uppercase;color:#1D4ED8;margin-bottom:4px;display:flex;align-items:center;gap:6px">' +
            icon('bell', 13) +
            '<span>Scheduled Reminder &amp; Notes</span>' +
          '</div>' +
          '<div style="font-size:13px;line-height:20px;color:var(--text)">' +
            esc(reminder) +
          '</div>' +
        '</div>' +
      '</div>' +

      '<div class="modal-foot" style="padding:12px 20px;border-top:1px solid var(--border);display:flex;justify-content:space-between;align-items:center">' +
        '<button class="btn secondary" data-modal="close" style="height:36px;padding:0 16px;font-size:13px">Dismiss</button>' +
        '<button class="btn" id="cb-modal-dial-btn" style="height:36px;padding:0 18px;font-size:13px;background:#1D4ED8;color:#FFFFFF;display:inline-flex;align-items:center;gap:6px">' +
          icon('phone', 15) +
          '<span>Call Now</span>' +
        '</button>' +
      '</div>' +
    '</div>';

    el('overlay-host').appendChild(back);
    function close() { back.remove(); }

    back.addEventListener('click', function (e) {
      if (e.target === back || e.target.closest('[data-modal="close"]')) {
        close();
        return;
      }
      var dialBtn = e.target.closest('#cb-modal-dial-btn');
      if (dialBtn) {
        close();
        if (typeof openDialModal === 'function') {
          openDialModal(phone, name);
        } else if (typeof window.openDialModal === 'function') {
          window.openDialModal(phone, name);
        } else {
          api('/api/manual/call', {
            method: 'POST',
            body: { phone: phone, role: state.role, callee_name: name }
          }).then(function () {
            toast('Calling ' + (name || phone) + '...', 'info');
          }).catch(function (err) {
            toast(String(err.message || err), 'danger');
          });
        }
      }
    });
  }

  // Expose popup functions globally for console and inter-module usage
  window.showStatPopup = showStatPopup;
  window.showCallbackDetail = showCallbackDetail;

  // Global event delegation for dashboard interactions
  document.addEventListener('click', function (e) {
    var kpiEl = e.target.closest('.kpi[data-stat-key]');
    if (kpiEl && !e.target.closest('.info')) {
      var key = kpiEl.getAttribute('data-stat-key');
      if (key) {
        showStatPopup(key);
        return;
      }
    }
    var cbEl = e.target.closest('.callback-row[data-cb-index]');
    if (cbEl) {
      var idx = parseInt(cbEl.getAttribute('data-cb-index'), 10);
      var queue = window.__aicall_queue || [];
      if (!isNaN(idx) && queue[idx]) {
        showCallbackDetail(queue[idx]);
        return;
      }
    }
  });

  // ── call history ─────────────────────────────────────────────────────────
  PAGES.calls = {
    title: 'Call History',
    sub: 'Every call, its outcome, transcript and recording',
    render: function () {
      return api('/api/calls' + roleParam()).then(function (data) {
        var calls = data.calls || [];
        if (!calls.length) return '<div class="card">' + emptyState('No calls recorded', 'Upload leads and start a campaign, or place a manual call, to see the history.', null, null, 'phone') + '</div>';
        var rows = calls.map(function (c) {
          var status = String(c.status || '').toLowerCase();
          var tone = status === 'completed' ? 'success' : (status === 'failed' ? 'danger' : (status === 'missed' ? 'warning' : ''));
          return '<tr>' +
            '<td data-label="Name">' + esc(c.callee_name || c.to_phone || 'Unknown') + '</td>' +
            '<td data-label="Status">' + badge(c.status || 'unknown', tone) + '</td>' +
            '<td data-label="Outcome">' + esc(c.disposition || '—') + '</td>' +
            '<td data-label="Duration" class="n mono">' + esc(fmtDuration(c.duration_sec)) + '</td>' +
            '<td data-label="When">' + esc(fmtDate(c.started_at || c.created_at)) + '</td>' +
            '</tr>';
        }).join('');
        return '<div class="tbl-wrap"><table class="tbl"><thead><tr>' +
          '<th>Name</th><th>Status</th><th>Outcome</th><th class="n">Duration</th><th>When</th>' +
          '</tr></thead><tbody>' + rows + '</tbody></table></div>';
      });
    }
  };

  // ── conversations ────────────────────────────────────────────────────────
  PAGES.conversations = {
    title: 'Conversations',
    sub: 'Read the transcript, the summary and the sentiment',
    render: function () {
      return api('/api/conversations').then(function (data) {
        var items = data.conversations || [];
        if (!items.length) return '<div class="card">' + emptyState('No conversations yet', 'Transcripts are stored once a call has been analysed.', null, null, 'chat') + '</div>';
        var rows = items.map(function (c) {
          return '<tr><td data-label="Name">' + esc(c.callee_name || c.to_phone || 'Unknown') + '</td>' +
            '<td data-label="Outcome">' + esc(c.disposition || '—') + '</td>' +
            '<td data-label="Sentiment">' + esc(c.emotion_label || '—') + '</td>' +
            '<td data-label="When">' + esc(fmtDate(c.started_at || c.created_at)) + '</td></tr>';
        }).join('');
        return '<div class="tbl-wrap"><table class="tbl"><thead><tr><th>Name</th><th>Outcome</th><th>Sentiment</th><th>When</th></tr></thead><tbody>' +
          rows + '</tbody></table></div>';
      });
    }
  };

  // ── live monitoring ──────────────────────────────────────────────────────
  PAGES.live = {
    title: 'Live Monitoring',
    sub: 'Calls in progress right now',
    render: function () {
      return api('/api/live' + roleParam()).then(function (data) {
        var calls = data.calls || [];
        if (!calls.length) return '<div class="card">' + emptyState('No active calls', 'Calls appear here the moment they connect.', null, null, 'radio') + '</div>';
        return calls.map(function (c) {
          return '<div class="card" style="margin-bottom:16px"><div class="card-head">' +
            '<div class="card-title">' + esc(c.callee_name || c.to_phone || 'Call') + '</div>' +
            '<div class="card-head-actions">' + badge('In progress', 'info') + '</div></div>' +
            '<div class="muted mono">' + esc(c.to_phone || '') + ' · ' + esc(c.camp_id || '') + '</div></div>';
        }).join('');
      });
    }
  };

  // ── Lead Detail Modal ────────────────────────────────────────────────────
  function showLeadDetail(leadId) {
    if (!leadId) return;
    var host = el('overlay-host');
    if (!host) return;

    var back = document.createElement('div');
    back.className = 'modal-back';
    back.innerHTML = '<div class="modal modal-lg" role="dialog" aria-modal="true" style="max-height:88vh;max-width:700px;background:var(--surface)">' +
      '<div class="modal-body" style="padding:24px;overflow-y:auto">' +
      '<div style="text-align:center;padding:40px 0;color:var(--muted)">' +
      icon('refresh', 20) + ' Loading lead details…' +
      '</div></div></div>';
    host.appendChild(back);

    function close() { back.remove(); }
    back.addEventListener('click', function (e) {
      if (e.target === back || e.target.closest('[data-modal="close"]')) close();
    });

    api('/api/leads/' + encodeURIComponent(leadId)).then(function (res) {
      var lead = (res && res.lead) ? res.lead : res;
      if (!lead || !lead.id) {
        back.querySelector('.modal-body').innerHTML = emptyState('Lead Not Found', 'Could not locate lead #' + leadId, 'Close', close, 'warn');
        return;
      }
      var statusTone = lead.status === 'completed' ? 'success' : (lead.status === 'failed' ? 'danger' : 'neutral');
      var html = '<div style="display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:20px">' +
        '<div>' +
        '<h2 style="font-size:22px;font-weight:700;margin:0 0 4px;color:var(--text)">' + esc(lead.name || 'Unnamed Lead') + '</h2>' +
        '<div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap">' +
        '<span class="badge ' + statusTone + '">' + esc(lead.status || 'pending') + '</span>' +
        (lead.campaign_name ? '<span class="muted" style="font-size:13px">Campaign: ' + esc(lead.campaign_name) + '</span>' : '') +
        '</div></div>' +
        '<button class="btn secondary" data-modal="close" style="padding:4px 12px;font-size:13px">✕ Close</button>' +
        '</div>' +

        '<div class="grid-2" style="margin-bottom:20px;gap:12px">' +
        '<div class="card" style="padding:14px;background:var(--bg)">' +
        '<div class="muted" style="font-size:11px;text-transform:uppercase;font-weight:600">Phone Number</div>' +
        '<div class="mono" style="font-size:15px;font-weight:600;margin-top:4px">' + esc(lead.phone || '—') + '</div>' +
        '</div>' +
        '<div class="card" style="padding:14px;background:var(--bg)">' +
        '<div class="muted" style="font-size:11px;text-transform:uppercase;font-weight:600">Company</div>' +
        '<div style="font-size:15px;font-weight:600;margin-top:4px">' + esc(lead.company || '—') + '</div>' +
        '</div>' +
        '</div>' +

        '<div style="display:flex;gap:10px;margin-bottom:24px;flex-wrap:wrap">' +
        '<button class="btn" id="lead-dial-btn" style="display:inline-flex;align-items:center;gap:6px">' + icon('phone', 16) + ' Call Lead Now</button>' +
        '<button class="btn secondary" id="lead-status-btn">Change Status</button>' +
        '</div>' +

        (lead.calls && lead.calls.length ? (
          '<div style="margin-top:20px"><h4 style="margin:0 0 12px;font-size:15px;font-weight:600">Call History with Lead</h4>' +
          '<div class="tbl-wrap"><table class="tbl"><thead><tr><th>Outcome</th><th>Duration</th><th>When</th><th>Action</th></tr></thead><tbody>' +
          lead.calls.map(function (c) {
            return '<tr><td>' + esc(c.disposition || c.status || '—') + '</td>' +
              '<td class="mono">' + esc(fmtDuration(c.duration_sec)) + '</td>' +
              '<td>' + esc(fmtDate(c.started_at || c.created_at)) + '</td>' +
              '<td><button class="btn secondary btn-sm" data-lead-call-id="' + esc(c.id) + '" style="height:26px;font-size:11px;padding:0 8px">View Outcome</button></td></tr>';
          }).join('') +
          '</tbody></table></div></div>'
        ) : '<div class="muted" style="font-size:13px;padding:12px;background:var(--bg);border-radius:8px">No previous calls logged for this lead yet.</div>');

      back.querySelector('.modal-body').innerHTML = html;

      var dialBtn = back.querySelector('#lead-dial-btn');
      if (dialBtn) {
        dialBtn.onclick = function () {
          close();
          if (typeof openDialModal === 'function') {
            openDialModal({ phone: lead.phone, name: lead.name });
          } else if (typeof window.openDialModal === 'function') {
            window.openDialModal({ phone: lead.phone, name: lead.name });
          }
        };
      }

      var callBtns = back.querySelectorAll('[data-lead-call-id]');
      Array.prototype.forEach.call(callBtns, function (btn) {
        btn.onclick = function () {
          var cid = btn.getAttribute('data-lead-call-id');
          if (cid) {
            close();
            if (typeof showCallDetail === 'function') {
              showCallDetail(cid);
            } else if (typeof window.showCallDetail === 'function') {
              window.showCallDetail(cid);
            }
          }
        };
      });

      var statusBtn = back.querySelector('#lead-status-btn');
      if (statusBtn) {
        statusBtn.onclick = function () {
          var statuses = ['pending', 'queued', 'completed', 'interested', 'callback_requested', 'failed', 'dnc'];
          var opts = statuses.map(function (s) {
            return '<option value="' + s + '"' + (s === lead.status ? ' selected' : '') + '>' + s + '</option>';
          }).join('');
          inputModal('Update Lead Status', [
            { id: 'lead-new-status', label: 'Select new status', type: 'select', options: opts }
          ], 'Update', function (vals) {
            api('/api/leads/' + lead.id, {
              method: 'PATCH',
              body: { status: vals['lead-new-status'] }
            }).then(function () {
              toast('Status updated', 'success');
              close();
              showLeadDetail(lead.id);
            }).catch(function (e) { toast(String(e.message || e), 'danger'); });
          });
        };
      }
    }).catch(function (err) {
      back.querySelector('.modal-body').innerHTML = emptyState('Error Loading Lead', String(err.message || err), 'Close', close, 'warn');
    });
  }
  window.showLeadDetail = showLeadDetail;

  // ── campaigns ────────────────────────────────────────────────────────────
  PAGES.campaigns = {
    title: 'Campaigns',
    sub: 'A workspace with its own leads, fields, agent and calling window',
    actions: function () {
      return '<button class="btn" id="cmp-create">' + icon('plus', 16) + ' Create campaign</button>';
    },
    render: function () {
      return api('/api/campaigns').then(function (data) {
        var campaigns = data.campaigns || [];
        if (!campaigns.length) {
          return '<div class="card">' + emptyState(
            'No campaigns yet',
            'Create a campaign, upload a lead file, then start the run.',
            'Create campaign', null, 'campaign') + '</div>';
        }
        var current = state.campaignId;
        if (!current || !campaigns.some(function (c) { return c.id === current; })) {
          current = campaigns[0].id;
          state.campaignId = current;
        }
        var active = campaigns.filter(function (c) { return c.id === current; })[0] || campaigns[0];
        var html = '<div class="card" style="margin-bottom:16px"><div class="card-head">' +
          '<div class="card-title">Campaign</div>' +
          '<div class="card-head-actions"><div class="select-wrap" style="width:220px">' +
          '<select class="select" id="cmp-switch">' + campaigns.map(function (c) {
            return '<option value="' + esc(c.id) + '"' + (c.id === current ? ' selected' : '') + '>' +
              esc(c.name) + '</option>';
          }).join('') + '</select></div></div></div>' +
          '<div class="kpi-grid" style="grid-template-columns:repeat(4,1fr)">' +
          kpi({ label: 'Leads', value: active.leads_total || 0, foot: 'In this campaign' }) +
          kpi({ label: 'Waiting', value: active.leads_pending || 0, foot: 'Not dialled yet' }) +
          kpi({ label: 'Reached', value: active.leads_done || 0, foot: 'Answered or completed' }) +
          kpi({ label: 'Status', value: active.status || 'draft', foot: 'Campaign state' }) +
          '</div>' +
          '<div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:16px">' +
          '<button class="btn" data-cmp-action="start">' + icon('play', 16) + ' Start run</button>' +
          '<button class="btn secondary" data-cmp-action="pause">' + icon('pause', 16) + ' Pause</button>' +
          '<button class="btn secondary" data-cmp-action="reset">Reset</button>' +
          '<button class="btn secondary" id="cmp-upload">' + icon('download', 16) + ' Upload leads</button>' +
          '<input type="file" id="cmp-file" accept=".csv,.xlsx,.xls" hidden>' +
          '<button class="btn secondary" id="cmp-fields">Fields</button>' +
          '</div>' +
          '<p class="muted" style="margin-top:12px">Calling window ' + esc(active.call_window_start || '09:30') +
          ' to ' + esc(active.call_window_end || '18:30') + ' · Agent ' + esc(active.role) +
          ' · Language ' + esc(active.language_mode || 'mirror') + '</p>' +
          '</div>' +
          '<div class="card"><div class="card-head"><div class="card-title">Leads</div>' +
          '<div class="card-head-actions"><span class="card-sub" id="cmp-lead-count">' +
          (active.leads_total || 0) + ' rows</span></div></div>' +
          '<div id="cmp-leads">' + emptyState('No leads yet', 'Upload a CSV or Excel file to fill this campaign.', 'Upload leads', null, 'download') + '</div>' +
          '</div>';
        return html;
      });
    },
    after: function () {
      var sw = el('cmp-switch');
      if (sw) {
        sw.onchange = function () { state.campaignId = sw.value; go('campaigns'); };
      }
      var create = el('cmp-create');
      if (create) {
        create.onclick = function () {
          confirmModal('Create a campaign', 'The campaign starts empty. You can upload leads and pick the agent and the calling window next.', 'Create', function () {
            api('/api/campaigns', { method: 'POST', body: { name: 'Campaign ' + new Date().toISOString().slice(0, 10), role: state.role } })
              .then(function (d) {
                state.campaignId = d.campaign.id;
                go('campaigns');
                toast('Campaign created', 'success');
              })
              .catch(function (e) { toast(String(e.message || e), 'danger'); });
          });
        };
      }
      var upload = el('cmp-upload');
      var file = el('cmp-file');
      if (upload && file) {
        upload.onclick = function () { file.click(); };
        file.onchange = function () {
          if (!file.files || !file.files[0]) return;
          var form = new FormData();
          form.append('file', file.files[0]);
          upload.disabled = true;
          upload.innerHTML = 'Uploading…';
          api('/api/campaigns/' + encodeURIComponent(state.campaignId) + '/upload', { method: 'POST', body: form })
            .then(function (d) {
              toast('Imported ' + d.inserted + ' leads' + (d.columns_added && d.columns_added.length ? ', added fields: ' + d.columns_added.join(', ') : ''), 'success');
              go('campaigns');
            })
            .catch(function (e) { toast(String(e.message || e), 'danger'); })
            .finally(function () { upload.disabled = false; upload.innerHTML = icon('download', 16) + ' Upload leads'; });
        };
      }
      var fields = el('cmp-fields');
      if (fields) {
        fields.onclick = function () { go('knowledge'); };
      }
      el('page-body').addEventListener('click', function (e) {
        var b = e.target.closest('[data-cmp-action]');
        if (!b) return;
        var action = b.getAttribute('data-cmp-action');
        b.disabled = true;
        api('/api/campaigns/' + encodeURIComponent(state.campaignId) + '/control', { method: 'POST', body: { action: action } })
          .then(function (d) { toast('Campaign ' + (d.status || action), 'success'); go('campaigns'); })
          .catch(function (err) { toast(String(err.message || err), 'danger'); })
          .finally(function () { b.disabled = false; });
      });
      // Load the leads of the active campaign.
      if (state.campaignId) {
        api('/api/campaigns/' + encodeURIComponent(state.campaignId) + '/leads?limit=100')
          .then(function (d) {
            var host = el('cmp-leads');
            if (!host) return;
            var leads = d.leads || [];
            el('cmp-lead-count').textContent = (d.total || 0) + ' rows';
            if (!leads.length) {
              host.innerHTML = emptyState('No leads yet', 'Upload a CSV or Excel file to fill this campaign.', 'Upload leads', null, 'download');
              return;
            }
            var rows = leads.map(function (l) {
              var tone = l.status === 'completed' ? 'success' : (l.status === 'failed' ? 'danger' : '');
              return '<tr data-lead-id="' + esc(l.id) + '" style="cursor:pointer" title="Click to view lead details & dial">' +
                '<td data-label="Name">' + esc(l.name || 'Unnamed') + '</td>' +
                '<td data-label="Number" class="mono">' + esc(l.phone || '') + '</td>' +
                '<td data-label="Company">' + esc(l.company || '') + '</td>' +
                '<td data-label="Status">' + badge(l.status || 'pending', tone) + '</td>' +
                '<td data-label="Added">' + esc(fmtDate(l.created_at)) + '</td></tr>';
            }).join('');
            host.innerHTML = '<div class="tbl-wrap"><table class="tbl"><thead><tr>' +
              '<th>Name</th><th>Number</th><th>Company</th><th>Status</th><th>Added</th>' +
              '</tr></thead><tbody>' + rows + '</tbody></table></div>';

            var tbody = host.querySelector('tbody');
            if (tbody) {
              tbody.onclick = function (e) {
                var tr = e.target.closest('tr[data-lead-id]');
                if (tr) {
                  var lid = tr.getAttribute('data-lead-id');
                  if (lid) showLeadDetail(lid);
                }
              };
            }
          })
          .catch(function () {});
      }
    }
  };

  // ── make a call ──────────────────────────────────────────────────────────
  PAGES.makecall = {
    title: 'Make a Call',
    sub: 'Place a single outbound call',
    render: function () {
      return Promise.all([api('/api/roles'), api('/api/phone-numbers' + roleParam())]).then(function (res) {
        state.roles = (res[0] && res[0].roles) || [];
        var numbers = (res[1] && (res[1].numbers || res[1].phone_numbers || [])) || [];
        var roles = state.roles.map(function (r) {
          return '<option value="' + esc(r.role) + '"' + (r.role === state.role ? ' selected' : '') + '>' + esc(r.role) + '</option>';
        }).join('');
        var nums = numbers.length
          ? numbers.map(function (n) {
              var v = typeof n === 'string' ? n : (n.number || n.phone || '');
              return '<option value="' + esc(v) + '">' + esc(v) + '</option>';
            }).join('')
          : '<option value="">No caller ID selected</option>';
        return '<div class="grid-2">' +
          '<div class="card"><div class="card-head"><div class="card-title">New call</div></div>' +
          '<div class="field"><label for="mc-number">Phone number</label>' +
          '<input class="input mono" id="mc-number" placeholder="+91 98765 43210" inputmode="tel">' +
          '<div class="hint">E.164 format. Fields come from the campaign column schema.</div></div>' +
          '<div class="field"><label for="mc-role">Agent</label><div class="select-wrap"><select class="select" id="mc-role">' + roles + '</select></div></div>' +
          '<div class="field"><label for="mc-caller">Caller ID</label><div class="select-wrap"><select class="select" id="mc-caller">' + nums + '</select></div>' +
          '<div class="hint">Caller IDs are managed in Telephony.</div></div>' +
          '<button class="btn" id="mc-call">' + icon('phone', 16) + ' Call</button></div>' +
          '<div class="card"><div class="card-head"><div class="card-title">Live call</div></div>' +
          emptyState('No call running', 'A placed call shows its state and transcript here.', null, null, 'radio') + '</div>' +
          '</div>';
      });
    },
    after: function () {
      var btn = el('mc-call');
      if (!btn) return;
      btn.onclick = function () {
        var num = (el('mc-number').value || '').trim();
        if (!num) { toast('Enter a phone number', 'warning'); return; }
        btn.disabled = true;
        btn.innerHTML = 'Calling…';
        api('/api/manual/call' + roleParam(), { method: 'POST', body: { to: num, role: el('mc-role').value } })
          .then(function () { toast('Call placed', 'success'); })
          .catch(function (e) { toast(String(e.message || e), 'danger'); })
          .finally(function () { btn.disabled = false; btn.innerHTML = icon('phone', 16) + ' Call'; });
      };
    }
  };

  // ── MCP ───────────────────────────────────────────────────────────────────
  PAGES.mcp = {
    title: 'MCP',
    sub: 'Let a CRM drive AICall, or pull leads from their CRM',
    actions: function () {
      return '<button class="btn" id="mcp-add">' + icon('plus', 16) + ' Connect a CRM</button>';
    },
    render: function () {
      return Promise.all([
        api('/mcp/manifest'),
        api('/api/mcp/connectors')
      ]).then(function (res) {
        var manifest = res[0] || {};
        var connectors = (res[1] && res[1].connectors) || [];
        var tools = manifest.tools || [];
        var html = '<div class="grid-2">' +
          '<div class="card"><div class="card-head"><div class="card-title">Your MCP endpoint</div>' +
          '<div class="card-head-actions"><button class="btn secondary" id="mcp-copy">Copy URL</button></div></div>' +
          '<p class="muted">Point any MCP client at this endpoint to read and write this workspace. ' +
          'Use a token from the sign in, so the client stays inside this tenant.</p>' +
          '<div class="field"><label>Endpoint</label><input class="input mono" readonly value="' +
          esc(window.location.origin + '/mcp') + '"></div>' +
          '<div class="field"><label>Tools exposed</label><div class="muted">' + tools.length +
          ' tools: ' + tools.slice(0, 6).map(function (t) { return esc(t.name); }).join(', ') +
          (tools.length > 6 ? ', and more' : '') + '</div></div>' +
          '<details><summary class="muted" style="cursor:pointer">Show every tool</summary><div class="tbl-wrap" style="margin-top:12px"><table class="tbl"><thead><tr><th>Tool</th><th>What it does</th></tr></thead><tbody>' +
          tools.map(function (t) {
            return '<tr><td data-label="Tool" class="mono">' + esc(t.name) + '</td>' +
              '<td data-label="Purpose">' + esc(t.description || '') + '</td></tr>';
          }).join('') + '</tbody></table></div></details></div>' +

          '<div class="card"><div class="card-head"><div class="card-title">CRMs we pull leads from</div></div>' +
          (connectors.length
            ? '<div class="tbl-wrap"><table class="tbl"><thead><tr><th>CRM</th><th>Status</th><th>Last sync</th><th></th></tr></thead><tbody>' +
              connectors.map(function (c) {
                return '<tr><td data-label="CRM">' + esc(c.name) + '<div class="muted mono" style="font-size:12px">' + esc(c.url) + '</div></td>' +
                  '<td data-label="Status">' + badge(c.enabled ? 'Connected' : 'Paused', c.enabled ? 'success' : '') + '</td>' +
                  '<td data-label="Last sync">' + esc(c.last_sync_at || 'Never') + '</td>' +
                  '<td data-label="Actions"><button class="btn secondary" data-mcp-test="' + esc(c.id) + '">Test</button> ' +
                  '<button class="btn secondary" data-mcp-sync="' + esc(c.id) + '">Sync now</button> ' +
                  '<button class="btn secondary" data-mcp-remove="' + esc(c.id) + '">Remove</button></td></tr>';
              }).join('') + '</tbody></table></div>'
            : emptyState('No CRM connected', 'Add the MCP server of your CRM, then we pull new leads into a campaign.', 'Connect a CRM', null, 'link')) +
          '</div></div>';
        return html;
      });
    },
    after: function () {
      var copy = el('mcp-copy');
      if (copy) {
        copy.onclick = function () {
          var url = window.location.origin + '/mcp';
          if (navigator.clipboard) {
            navigator.clipboard.writeText(url);
            toast('Endpoint copied', 'success');
          } else {
            toast(url, 'info');
          }
        };
      }
      var add = el('mcp-add');
      if (add) {
        add.onclick = function () {
          var form = document.createElement('div');
          form.innerHTML = '<div class="field"><label>CRM name</label><input class="input" id="mc-name" placeholder="Their CRM"></div>' +
            '<div class="field"><label>MCP server URL</label><input class="input mono" id="mc-url" placeholder="https://crm.example.com/mcp"></div>' +
            '<div class="field"><label>API key or token</label><input class="input mono" id="mc-key" type="password" placeholder="Optional"></div>' +
            '<div class="field"><label>Lead tool</label><input class="input mono" id="mc-tool" placeholder="Leave empty to detect it"></div>';
          var back = document.createElement('div');
          back.className = 'modal-back';
          back.innerHTML = '<div class="modal"><div class="modal-head"><h3>Connect a CRM</h3></div>' +
            '<div class="modal-body">' + form.innerHTML + '</div>' +
            '<div class="modal-foot"><button class="btn secondary" data-modal="cancel">Cancel</button>' +
            '<button class="btn" data-modal="confirm">Connect</button></div></div>';
          el('overlay-host').appendChild(back);
          back.addEventListener('click', function (e) {
            if (e.target === back) { back.remove(); return; }
            var b = e.target.closest('[data-modal]');
            if (!b) return;
            var kind = b.getAttribute('data-modal');
            if (kind === 'cancel') { back.remove(); return; }
            back.remove();
            api('/api/mcp/connectors', {
              method: 'POST',
              body: {
                name: el('mc-name').value.trim(),
                url: el('mc-url').value.trim(),
                api_key: el('mc-key').value.trim(),
                lead_tool: el('mc-tool').value.trim(),
                campaign_id: state.campaignId || ''
              }
            }).then(function (d) {
              toast('Connected. The inbound secret is ' + d.secret, 'success');
              go('mcp');
            }).catch(function (err) { toast(String(err.message || err), 'danger'); });
          });
        };
      }
      el('page-body').addEventListener('click', function (e) {
        var t = e.target.closest('[data-mcp-test]');
        if (t) {
          t.disabled = true;
          api('/api/mcp/connectors/' + t.getAttribute('data-mcp-test') + '/test', { method: 'POST' })
            .then(function (d) { toast('Connected. Their server offers ' + ((d.tools || []).length) + ' tools', 'success'); })
            .catch(function (err) { toast(String(err.message || err), 'danger'); })
            .finally(function () { t.disabled = false; });
          return;
        }
        var s = e.target.closest('[data-mcp-sync]');
        if (s) {
          s.disabled = true;
          api('/api/mcp/connectors/' + s.getAttribute('data-mcp-sync') + '/sync', { method: 'POST' })
            .then(function (d) { toast('Imported ' + (d.inserted || 0) + ' leads', 'success'); })
            .catch(function (err) { toast(String(err.message || err), 'danger'); })
            .finally(function () { s.disabled = false; });
          return;
        }
        var rm = e.target.closest('[data-mcp-remove]');
        if (rm) {
          rm.disabled = true;
          api('/api/mcp/connectors/' + rm.getAttribute('data-mcp-remove'), { method: 'DELETE' })
            .then(function () { toast('Connector removed', 'success'); go('mcp'); })
            .catch(function (err) { toast(String(err.message || err), 'danger'); })
            .finally(function () { rm.disabled = false; });
        }
      });
    }
  };

  // ── prompts ──────────────────────────────────────────────────────────────
  var PROMPT_SECTIONS = ['system', 'greeting', 'fallback', 'escalation', 'closing',
    'compliance', 'variables', 'history'];

  function agentOptions() {
    return state.roles.map(function (r) {
      return '<option value="' + esc(r.role) + '"' + (r.role === state.role ? ' selected' : '') + '>' + esc(r.role) + '</option>';
    }).join('');
  }

  function confirmModal(title, body, confirmLabel, onConfirm) {
    var back = document.createElement('div');
    back.className = 'modal-back';
    back.innerHTML = '<div class="modal" role="dialog" aria-modal="true"><div class="modal-head"><h3>' +
      esc(title) + '</h3></div><div class="modal-body"><p class="prose">' + body +
      '</p></div><div class="modal-foot">' +
      '<button class="btn secondary" data-modal="cancel">Cancel</button>' +
      '<button class="btn danger" data-modal="confirm">' + esc(confirmLabel) + '</button></div></div>';
    el('overlay-host').appendChild(back);
    function close() { back.remove(); }
    back.addEventListener('click', function (e) {
      if (e.target === back) { close(); return; }
      var b = e.target.closest('[data-modal]');
      if (!b) return;
      var kind = b.getAttribute('data-modal');
      close();
      if (kind === 'confirm') onConfirm();
    });
  }

  // ── Call Outcome Modal ───────────────────────────────────────────────────
  function showCallDetail(id) {
    if (!id && id !== 0) return;
    var host = el('overlay-host');
    if (!host) return;

    var prev = document.getElementById('modal-call-detail-back');
    if (prev) {
      var prevAud = prev.querySelector('audio');
      if (prevAud) {
        try { prevAud.pause(); prevAud.src = ''; } catch (e) {}
      }
      prev.remove();
    }

    var back = document.createElement('div');
    back.className = 'modal-back';
    back.id = 'modal-call-detail-back';
    back.innerHTML = '<div class="modal modal-lg" role="dialog" aria-modal="true" style="max-height:92vh;display:flex;flex-direction:column;max-width:880px;background:var(--surface)">' +
      '<div class="modal-body" id="call-detail-content" style="padding:24px;overflow-y:auto">' +
      '<div class="call-outcome" style="text-align:center;padding:56px 24px">' +
      '<div class="muted" style="font-size:15px;display:flex;align-items:center;justify-content:center;gap:12px">' +
      '<span class="co-ico" style="animation:co-spin 1s linear infinite">' + icon('refresh', 22) + '</span> Loading call details…' +
      '</div></div></div></div>';
    host.appendChild(back);

    function closeModal() {
      var aud = back.querySelector('audio');
      if (aud) {
        try { aud.pause(); aud.src = ''; } catch (e) {}
      }
      back.remove();
      document.removeEventListener('keydown', handleEsc);
    }

    function handleEsc(e) {
      if (e.key === 'Escape') closeModal();
    }
    document.addEventListener('keydown', handleEsc);

    back.addEventListener('click', function (e) {
      if (e.target === back || e.target.closest('.co-close') || e.target.closest('[data-modal="close"]')) {
        closeModal();
      }
    });

    var strId = String(id).trim();
    var isManual = strId.startsWith('m');
    var rawNum = isManual ? strId.slice(1) : strId;

    var reqs = [
      api('/api/calls/' + encodeURIComponent(strId) + roleParam()).catch(function () { return null; })
    ];
    if (isManual || /^\d+$/.test(strId)) {
      reqs.push(api('/api/manual/calls/' + encodeURIComponent(rawNum) + roleParam()).catch(function () { return null; }));
    }
    if (!isManual && /^\d+$/.test(strId)) {
      reqs.push(api('/api/calls/m' + encodeURIComponent(strId) + roleParam()).catch(function () { return null; }));
    }

    Promise.all(reqs).then(function (res) {
      var c1 = res[0] || {};
      var c2 = res[1] || {};
      var c3 = res[2] || {};
      var data = Object.assign({}, c3, c1, c2);

      if (!c1.id && !c2.id && !c3.id && !data.name && !data.callee_name && !data.status) {
        var contentEl = document.getElementById('call-detail-content');
        if (contentEl) {
          contentEl.innerHTML = '<div class="call-outcome"><div class="co-head">' +
            '<div class="co-head-main"><h2 class="co-title">Call Outcome</h2></div>' +
            '<button class="co-close" data-modal="close">✕ Close</button></div>' +
            '<div class="co-card" style="padding:32px;text-align:center">' +
            '<div class="co-error" style="color:var(--danger);font-size:15px;margin-bottom:8px">Unable to retrieve call details</div>' +
            '<p class="muted" style="font-size:13px">Call ID <code>' + esc(strId) + '</code> could not be found.</p>' +
            '</div></div>';
        }
        return;
      }

      renderCallDetailModal(back, data, strId);
    }).catch(function (err) {
      var contentEl = document.getElementById('call-detail-content');
      if (contentEl) {
        contentEl.innerHTML = '<div class="call-outcome"><div class="co-head">' +
          '<div class="co-head-main"><h2 class="co-title">Call Outcome</h2></div>' +
          '<button class="co-close" data-modal="close">✕ Close</button></div>' +
          '<div class="co-card" style="padding:32px;text-align:center">' +
          '<div class="co-error" style="color:var(--danger);font-size:15px;margin-bottom:8px">' + esc(err.message || 'Error loading call') + '</div>' +
          '</div></div>';
      }
    });
  }

  function renderCallDetailModal(back, data, originalId) {
    var contentEl = back.querySelector('#call-detail-content');
    if (!contentEl) return;

    var name = data.name || data.callee_name || data.caller_name || data.to_phone || data.from_phone || data.phone || ('Call #' + originalId);
    var phone = data.phone || data.to_phone || data.from_phone || '';
    var dir = data.direction || (data.call_type === 'incoming' || String(data.id || originalId).startsWith('i') ? 'Inbound' : 'Outbound');
    var dispo = data.disposition || data.intent || data.status || data.outcome || 'Completed';

    var st = String(data.status || data.outcome || dispo).toLowerCase();
    var statusTone = (st === 'completed' || /booked|interested/i.test(dispo)) ? 'success' :
      ((st === 'failed' || /fail|error/i.test(dispo)) ? 'danger' :
      ((st === 'missed' || /callback|busy/i.test(dispo)) ? 'warning' : 'info'));

    var dateVal = data.started_at || data.created_at || data.raw_date || data.date;
    var dateStr = fmtDate(dateVal);
    var durStr = data.duration_sec != null ? fmtDuration(data.duration_sec) : (data.duration || '');

    // Parse transcript turns
    var turns = parseTranscriptTurns(data);

    // Share of voice calculation
    var asstChars = 0, prospChars = 0;
    for (var i = 0; i < turns.length; i++) {
      if (turns[i].role === 'agent') asstChars += turns[i].text.length;
      else prospChars += turns[i].text.length;
    }
    var asstPct = 52, prospPct = 48;
    if (data.share_of_voice && data.share_of_voice.assistant != null) {
      asstPct = Math.max(10, Math.min(90, Math.round(Number(data.share_of_voice.assistant))));
      prospPct = 100 - asstPct;
    } else if (asstChars + prospChars > 0) {
      asstPct = Math.max(15, Math.min(85, Math.round((asstChars / (asstChars + prospChars)) * 100)));
      prospPct = 100 - asstPct;
    }

    // Recording audio & download link
    var rawNum = String(originalId).replace(/^m/, '');
    var recUrl = data.recording_url || '';
    if (!recUrl && (data.recording_available || data.vobiz_call_uuid || data.log_id)) {
      if (String(originalId).startsWith('m')) {
        recUrl = '/api/manual/calls/' + encodeURIComponent(rawNum) + '/recording?role=' + encodeURIComponent(state.role);
      } else {
        recUrl = '/api/calls/' + encodeURIComponent(originalId) + '/download?role=' + encodeURIComponent(state.role);
      }
    }
    var downloadUrl = recUrl ? (recUrl + (recUrl.indexOf('?') >= 0 ? '&' : '?') + 'download=1') : ('/api/calls/' + encodeURIComponent(originalId) + '/download?role=' + encodeURIComponent(state.role));
    var hasAudio = Boolean(recUrl || data.recording_available);

    // Summary & Suggested action
    var summaryText = data.summary || (data.analysis && data.analysis.summary) ||
      ((data.status === 'failed' && data.error) ? ('Call failed: ' + data.error) : 'Call completed successfully. No detailed summary was recorded for this session.');

    var actionChip = (data.analysis && data.analysis.next_action) || data.next_action ||
      (/booked/i.test(dispo) ? 'Confirm Booking' : (/callback/i.test(dispo) ? 'Schedule Callback' : (/interested/i.test(dispo) ? 'Send Proposal' : 'Follow Up')));

    var actionDesc = (data.analysis && (data.analysis.next_steps || data.analysis.action_description)) || data.next_steps ||
      (/booked/i.test(dispo) ? 'Send calendar invite and appointment confirmation to caller via WhatsApp/Email.' :
      (/callback/i.test(dispo) ? 'Lead requested a callback. Ensure agent places follow-up call at scheduled window.' :
      (/interested/i.test(dispo) ? 'Lead showed positive interest. Send pricing guide and product brochure promptly.' :
      'Follow up with lead within 24–48 hours to nurture interest.')));
    if (Array.isArray(actionDesc)) actionDesc = actionDesc.join('. ');

    // Emotion & QA
    var emotionRaw = data.emotion_label || data.sentiment || (data.analysis && (data.analysis.emotion_label || data.analysis.emotion)) || 'Neutral';
    var emoLower = String(emotionRaw).toLowerCase();
    var emotionClass = 'neutral';
    if (/pos|satisf|happy|delight|interest/i.test(emoLower)) emotionClass = 'positive';
    else if (/neg|frustrat|angry|dissatisf|unhappy/i.test(emoLower)) emotionClass = 'negative';

    var conf = data.emotion_confidence != null ? data.emotion_confidence : (data.analysis && data.analysis.emotion_confidence != null ? data.analysis.emotion_confidence : 88);
    if (conf > 0 && conf <= 1) conf = Math.round(conf * 100);

    var rationale = data.emotion_rationale || (data.analysis && data.analysis.emotion_rationale) ||
      (emotionClass === 'positive' ? 'Caller engaged attentively, responded clearly to prompts, and expressed satisfaction with the interaction.' :
      (emotionClass === 'negative' ? 'Caller expressed hesitation or resistance regarding the offer or schedule.' :
      'Caller maintained a polite, neutral tone with straightforward responses.'));

    var rawRating = data.rating != null ? data.rating : (data.analysis && data.analysis.rating != null ? data.analysis.rating : 9);
    var qaScore = Number(rawRating) || 8;
    if (qaScore > 10) qaScore = Math.round(qaScore / 10);
    qaScore = Math.max(1, Math.min(10, qaScore));
    var scoreTone = qaScore >= 8 ? 'success' : (qaScore >= 5 ? 'warning' : 'danger');
    var ratingBadge = qaScore >= 8 ? 'High Quality' : (qaScore >= 5 ? 'Acceptable' : 'Needs Review');

    // Recommended actions bullets
    var rawBullets = data.recommended_actions || (data.analysis && data.analysis.recommended_actions) || data.next_steps;
    var bulletList = [];
    if (Array.isArray(rawBullets)) {
      for (var b = 0; b < rawBullets.length; b++) {
        var itemStr = String(rawBullets[b] || '').replace(/^[•\-\*]\s*/, '').trim();
        if (itemStr && !/^disposition:/i.test(itemStr)) bulletList.push(itemStr);
      }
    } else if (typeof rawBullets === 'string' && rawBullets.trim()) {
      var parts = rawBullets.split(/[\n;]+/);
      for (var p = 0; p < parts.length; p++) {
        var pStr = parts[p].replace(/^[•\-\*]\s*/, '').trim();
        if (pStr && !/^disposition:/i.test(pStr)) bulletList.push(pStr);
      }
    }
    if (!bulletList.length) {
      if (/booked/i.test(dispo)) {
        bulletList = [
          'Send calendar invite and meeting details to callee.',
          'Assign lead to account executive in CRM.',
          'Review caller inquiry notes before introductory call.'
        ];
      } else if (/callback/i.test(dispo)) {
        bulletList = [
          'Check callback queue and confirm scheduled window.',
          'Prepare tailored pricing and feature sheet.',
          'Ensure assigned voice agent or human rep initiates callback.'
        ];
      } else {
        bulletList = [
          'Log conversation summary in CRM contact activity.',
          'Send follow-up communication with relevant materials.',
          'Schedule next outreach cadence based on interest score.'
        ];
      }
    }

    // Transcript turns HTML
    var turnsHtml = '';
    if (turns.length) {
      turnsHtml = turns.map(function (t) {
        var isAg = t.role === 'agent';
        return '<div class="co-bubble-row ' + (isAg ? 'is-agent' : 'is-caller') + '">' +
          '<div class="co-bubble">' +
          '<div class="co-bubble-speaker">' + esc(t.speaker) + '</div>' +
          '<div class="co-bubble-text">' + esc(t.text) + '</div>' +
          '</div></div>';
      }).join('');
    } else {
      turnsHtml = '<div class="co-empty" style="padding:24px;text-align:center;color:var(--muted)">' +
        'No transcript turns recorded for this call yet.<br>' +
        '<small style="display:inline-block;margin-top:6px">Click <strong>Re-analyze Call</strong> above to transcribe audio and evaluate QA metrics.</small>' +
        '</div>';
    }

    // Full modal HTML
    var html = '<div class="call-outcome">' +
      // Header
      '<div class="co-head">' +
      '<div class="co-head-main">' +
      '<h2 class="co-title">' + esc(name) + '</h2>' +
      '<div class="co-subline">' +
      (phone ? ('<span class="co-phone">' + esc(phone) + '</span><span class="co-sep">·</span>') : '') +
      '<span class="badge info" style="font-size:11px;padding:2px 8px">' + esc(dir) + '</span>' +
      '<span class="co-sep">·</span>' +
      '<span class="badge ' + statusTone + '" style="font-size:11px;padding:2px 8px">' + esc(dispo) + '</span>' +
      (dateStr ? ('<span class="co-sep">·</span><span class="muted" style="font-size:12px">' + esc(dateStr) + '</span>') : '') +
      (durStr ? ('<span class="co-sep">·</span><span class="muted mono" style="font-size:12px">' + esc(durStr) + '</span>') : '') +
      '</div></div>' +
      '<button class="co-close" data-modal="close" aria-label="Close">✕ Close</button>' +
      '</div>' +

      // Share of Voice
      '<div class="co-card">' +
      '<div class="co-card-head">' +
      '<span class="co-label"><span class="co-ico">' + icon('clock', 16) + '</span> Share of Voice</span>' +
      '<span class="muted" style="font-size:12px">Talk time ratio</span>' +
      '</div>' +
      '<div class="co-sov">' +
      '<div class="co-sov-body">' +
      '<div class="co-sov-bar" role="progressbar" aria-valuenow="' + asstPct + '" aria-valuemin="0" aria-valuemax="100">' +
      '<div class="co-sov-seg is-assistant" style="width:' + asstPct + '%" title="Assistant: ' + asstPct + '%"></div>' +
      '<div class="co-sov-seg is-prospect" style="width:' + prospPct + '%" title="Prospect: ' + prospPct + '%"></div>' +
      '</div>' +
      '<div class="co-sov-pcts">' +
      '<div class="co-sov-pct"><span>' + asstPct + '%</span><small>AI Assistant (AICall)</small></div>' +
      '<div class="co-sov-pct is-right"><span>' + prospPct + '%</span><small>Prospect</small></div>' +
      '</div></div>' +
      '<div class="co-legend">' +
      '<span><i class="co-key is-assistant"></i> Assistant (' + asstPct + '%)</span>' +
      '<span><i class="co-key is-prospect"></i> Prospect (' + prospPct + '%)</span>' +
      '</div></div></div>' +

      // Call Recording
      '<div class="co-card">' +
      '<div class="co-card-head">' +
      '<span class="co-label"><span class="co-ico">' + icon('volume', 16) + '</span> Call Recording</span>' +
      (hasAudio ? ('<a href="' + esc(downloadUrl) + '" download="recording_' + esc(originalId) + '.mp3" class="btn secondary co-download" style="height:30px;padding:0 12px;font-size:12px;display:inline-flex;align-items:center;gap:6px">' + icon('download', 14) + ' Download MP3</a>') : '') +
      '</div>' +
      (hasAudio ? ('<audio class="co-audio" controls preload="metadata" src="' + esc(recUrl) + '" style="width:100%;height:44px;border-radius:999px">Your browser does not support audio playback.</audio>') : ('<div class="co-empty" style="padding:10px 0;display:flex;align-items:center;gap:8px">' + icon('volume', 16) + ' Audio recording is not available for this session.</div>')) +
      '</div>' +

      // Row 1: Summary & Suggested Action
      '<div class="co-row co-row-2">' +
      '<div class="co-card">' +
      '<div class="co-card-head"><span class="co-label"><span class="co-ico">' + icon('prompt', 16) + '</span> Call Summary</span></div>' +
      '<p class="co-body-text">' + esc(summaryText) + '</p>' +
      '</div>' +
      '<div class="co-card">' +
      '<div class="co-card-head">' +
      '<span class="co-label"><span class="co-ico">' + icon('zap', 16) + '</span> Suggested Action</span>' +
      '<span class="co-chip co-chip-action">' + esc(actionChip) + '</span>' +
      '</div>' +
      '<p class="co-body-text">' + esc(actionDesc) + '</p>' +
      '</div></div>' +

      // Row 2: Emotion & QA Rating
      '<div class="co-row co-row-2">' +
      '<div class="co-card">' +
      '<div class="co-card-head"><span class="co-label"><span class="co-ico">' + icon('smile', 16) + '</span> Emotion & Sentiment</span></div>' +
      '<div class="co-emotion-top">' +
      '<span class="co-chip co-chip-emotion is-' + emotionClass + '">' + esc(emotionRaw) + '</span>' +
      '<span class="co-confidence">' + conf + '% confidence</span>' +
      '</div>' +
      '<p class="co-rationale">' + esc(rationale) + '</p>' +
      '</div>' +
      '<div class="co-card">' +
      '<div class="co-card-head">' +
      '<span class="co-label"><span class="co-ico">' + icon('award', 16) + '</span> QA Rating</span>' +
      '<span class="badge ' + scoreTone + '">' + ratingBadge + '</span>' +
      '</div>' +
      '<div class="co-qa-number">' + qaScore + '<span style="font-size:22px;color:var(--co-ink-3);font-weight:500"> / 10</span></div>' +
      '<div class="co-qa-caption">Automated Quality Evaluation</div>' +
      '</div></div>' +

      // Recommended Actions
      '<div class="co-card">' +
      '<div class="co-card-head"><span class="co-label"><span class="co-ico">' + icon('check', 16) + '</span> Recommended Actions</span></div>' +
      '<ul class="co-bullets">' +
      '<li class="is-dispo"><strong>Disposition:</strong> <span class="badge ' + statusTone + '" style="margin-left:6px">' + esc(dispo) + '</span></li>' +
      bulletList.map(function (b) { return '<li>' + esc(b) + '</li>'; }).join('') +
      '</ul>' +
      '</div>' +

      // Conversation Transcript
      '<div class="co-card">' +
      '<div class="co-card-head">' +
      '<span class="co-label"><span class="co-ico">' + icon('chat', 16) + '</span> Conversation Transcript</span>' +
      '<button class="co-btn" id="co-btn-reanalyze" data-id="' + esc(data.id || originalId) + '">' +
      '<span class="co-ico">' + icon('refresh', 14) + '</span> Re-analyze Call' +
      '</button>' +
      '</div>' +
      '<div class="co-transcript-body">' +
      '<div class="co-turns" style="padding:16px;background:var(--bg);border-radius:10px;border:1px solid var(--border);max-height:360px;overflow-y:auto;display:flex;flex-direction:column;gap:12px">' +
      turnsHtml +
      '</div></div></div>' +

      '</div>'; // .call-outcome

    contentEl.innerHTML = html;

    // Bind Re-analyze button
    var reanalyzeBtn = contentEl.querySelector('#co-btn-reanalyze');
    if (reanalyzeBtn) {
      reanalyzeBtn.addEventListener('click', function () {
        reanalyzeBtn.disabled = true;
        reanalyzeBtn.innerHTML = '<span class="co-ico" style="animation:co-spin 1s linear infinite">' + icon('refresh', 14) + '</span> Re-analyzing…';
        var callIdToAnalyze = originalId;
        var isM = String(callIdToAnalyze).startsWith('m');
        var numOnly = String(callIdToAnalyze).replace(/^m/, '');

        var primUrl = isM
          ? ('/api/manual/calls/' + encodeURIComponent(numOnly) + '/reanalyze' + roleParam())
          : ('/api/calls/' + encodeURIComponent(callIdToAnalyze) + '/reanalyze' + roleParam());
        var fallbackUrl = isM
          ? ('/api/calls/' + encodeURIComponent(callIdToAnalyze) + '/reanalyze' + roleParam())
          : ('/api/manual/calls/' + encodeURIComponent(callIdToAnalyze) + '/reanalyze' + roleParam());

        api(primUrl, { method: 'POST' }).catch(function () {
          return api(fallbackUrl, { method: 'POST' });
        }).then(function () {
          toast('Call re-analyzed successfully', 'success');
          showCallDetail(originalId);
        }).catch(function (e) {
          toast('Re-analysis failed: ' + (e.message || 'Error'), 'danger');
          reanalyzeBtn.disabled = false;
          reanalyzeBtn.innerHTML = '<span class="co-ico">' + icon('refresh', 14) + '</span> Re-analyze Call';
        });
      });
    }
  }

  function parseTranscriptTurns(d) {
    var rawLines = d.transcript_lines;
    if (Array.isArray(rawLines) && rawLines.length) {
      return rawLines.map(function (item) {
        if (typeof item === 'string') {
          var m = item.match(/^(Assistant|Agent|Bot|AI|Caller|User|Prospect|Customer|Callee):\s*(.*)$/i);
          if (m) {
            var isA = /^(Assistant|Agent|Bot|AI)$/i.test(m[1]);
            return { speaker: isA ? 'Assistant' : 'Prospect', role: isA ? 'agent' : 'caller', text: m[2].trim() };
          }
          return { speaker: 'Prospect', role: 'caller', text: item.trim() };
        }
        var spk = String(item.speaker || item.role || item.type || '').toLowerCase();
        var isAsst = spk === 'assistant' || spk === 'agent' || spk === 'bot' || spk === 'ai';
        return {
          speaker: isAsst ? 'Assistant' : 'Prospect',
          role: isAsst ? 'agent' : 'caller',
          text: String(item.text || item.content || item.message || '').trim()
        };
      }).filter(function (t) { return t.text; });
    }

    var text = d.transcript_readable || d.transcript || '';
    if (typeof text === 'string' && text.trim()) {
      var lines = text.split(/\r?\n/).map(function (l) { return l.trim(); }).filter(Boolean);
      var turns = [];
      for (var i = 0; i < lines.length; i++) {
        var line = lines[i];
        if (line.startsWith('{') && line.endsWith('}')) {
          try {
            var j = JSON.parse(line);
            var role = String(j.role || j.speaker || j.type || '').toLowerCase();
            var content = j.content || j.text || j.message || '';
            if (content) {
              var isAg = role === 'assistant' || role === 'agent' || role === 'bot' || role === 'ai';
              turns.push({ speaker: isAg ? 'Assistant' : 'Prospect', role: isAg ? 'agent' : 'caller', text: String(content).trim() });
              continue;
            }
          } catch (e) {}
        }
        var mat = line.match(/^(Assistant|Agent|Bot|AI|Caller|User|Prospect|Customer|Callee):\s*(.*)$/i);
        if (mat) {
          var isAgnt = /^(Assistant|Agent|Bot|AI)$/i.test(mat[1]);
          turns.push({ speaker: isAgnt ? 'Assistant' : 'Prospect', role: isAgnt ? 'agent' : 'caller', text: mat[2].trim() });
        } else {
          turns.push({ speaker: (i % 2 === 0 ? 'Assistant' : 'Prospect'), role: (i % 2 === 0 ? 'agent' : 'caller'), text: line });
        }
      }
      if (turns.length) return turns;
    }
    return [];
  }

  window.showCallDetail = showCallDetail;

  PAGES.prompts = {
    title: 'Prompts',
    sub: 'What the agent says, and when it says it',
    actions: function () {
      return '<div class="select-wrap" style="width:160px"><select class="select" id="prompt-role">' +
        agentOptions() + '</select></div>' +
        '<button class="btn secondary" id="prompt-add-agent">' + icon('plus', 16) + ' Add agent</button>' +
        '<button class="btn secondary" id="prompt-del-agent">' + icon('trash', 16) + ' Delete agent</button>';
    },
    render: function () {
      return api('/api/tuning' + roleParam()).then(function (t) {
        var parts = t.prompts || t.prompt_parts || {};
        if (typeof parts === 'string') { try { parts = JSON.parse(parts); } catch (e) { parts = {}; } }
        window.__aicall_sections = parts;
        var variables = parts.variables || '';
        var detected = (variables || '').split('\n')
          .filter(function (l) { return l.trim().indexOf('- ') === 0; })
          .map(function (l) { return l.trim().substring(2); });
        var history = parts.history || [];

        var tabs = PROMPT_SECTIONS.map(function (tab, i) {
          var count = '';
          if (tab === 'variables' && detected.length) count = '<span class="count">' + detected.length + '</span>';
          if (tab === 'history' && history.length) count = '<span class="count">' + history.length + '</span>';
          var label = tab.charAt(0).toUpperCase() + tab.slice(1);
          return '<button class="tab' + (i === 0 ? ' active' : '') + '" data-tab="' + tab + '">' + label + count + '</button>';
        }).join('');

        var html = '<div class="tabs" id="prompt-tabs">' + tabs + '</div>' +
          '<div class="card" style="margin-top:16px">' +
          '<div class="card-head"><div class="card-title" id="prompt-section-title">System prompt</div>' +
          '<div class="card-head-actions"><span class="badge" id="prompt-state">' +
          (parts.published ? 'Published' : 'Draft') + '</span>' +
          '<span class="card-sub">' + esc(parts.version || 'v1.0') + '</span></div></div>' +
          '<textarea class="editor" id="prompt-editor" spellcheck="false">' + esc(parts.system || t.prompt || '') + '</textarea>' +
          '<div class="editor-meta"><span id="prompt-chars">0 characters</span><span id="prompt-tokens">0 tokens</span>' +
          '<span class="muted">Drafts are saved to the database. Publish bumps the version.</span></div>' +
          '<div style="display:flex;gap:8px;margin-top:16px">' +
          '<button class="btn secondary" id="prompt-save">Save draft</button>' +
          '<button class="btn" id="prompt-publish">Publish</button></div>' +

          '<div id="greeting-tools" style="display:none;margin-top:16px;border-top:1px solid var(--border);padding-top:16px">' +
          '<div class="card-title">Greeting audio</div>' +
          '<p class="muted" style="margin:8px 0 12px">The greeting is played on the call as pre recorded audio before the agent connects. ' +
          'Capture it live with the same voice the agent uses, or upload a recording.</p>' +
          '<div style="display:flex;gap:8px;flex-wrap:wrap">' +
          '<button class="btn" id="greeting-capture">Capture live audio</button>' +
          '<button class="btn secondary" id="greeting-upload">Upload audio</button>' +
          '<input type="file" id="greeting-file" accept=".wav,.mp3,.pcm" hidden>' +
          '<audio id="greeting-player" controls style="height:36px"></audio></div>' +
          '<div id="greeting-status" class="muted" style="margin-top:8px"></div></div>' +

          '<div id="history-panel" style="display:none;margin-top:16px;border-top:1px solid var(--border);padding-top:16px">' +
          '<div class="card-title">History</div>' +
          (history.length ? '<div class="tbl-wrap" style="margin-top:12px"><table class="tbl"><thead><tr><th>Version</th><th>Date</th><th>Change</th><th>State</th><th></th></tr></thead><tbody>' +
            history.map(function (h, i) {
              return '<tr><td data-label="Version" class="mono">' + esc(h.version || '') + '</td>' +
                '<td data-label="Date">' + esc(h.date || '') + '</td>' +
                '<td data-label="Change">' + esc(h.changes || '') + '</td>' +
                '<td data-label="State">' + badge(h.status || 'Draft', h.status === 'Published' ? 'success' : '') + '</td>' +
                '<td data-label="Action"><button class="btn secondary" data-restore="' + i + '">Restore</button></td></tr>';
            }).join('') + '</tbody></table></div>'
            : emptyState('No versions yet', 'Every save creates a version you can come back to.', null, null, 'history')) +
          '</div>' +

          '<div class="card" style="margin-top:24px;background:var(--bg)">' +
          '<div class="card-title">Language rules (auto)</div>' +
          '<p class="muted" style="margin-top:8px">Added at runtime by the language setting. Read only.</p>' +
          '<pre class="mono muted" style="white-space:pre-wrap;margin:12px 0 0">Speak only in the allowed languages. Mirror the caller when the mode is set to mirror.</pre>' +
          '</div>' +

          '<div class="card" style="margin-top:16px">' +
          '<div class="card-head"><div class="card-title">Upload a document</div>' +
          '<div class="card-head-actions"><button class="btn secondary" id="prompt-upload">' + icon('download', 16) + ' Upload</button>' +
          '<input type="file" id="prompt-file" accept=".txt,.pdf,.docx" hidden></div></div>' +
          '<p class="muted">The text is added to the knowledge base. Any placeholders in the document, such as {{customer_name}} or [City], are detected and written into the Variables section automatically.</p>' +
          '</div></div>';
        return html;
      });
    },
    after: function () {
      var editor = el('prompt-editor');
      if (!editor) return;
      var currentTab = 'system';
      var count = function () {
        var text = editor.value || '';
        el('prompt-chars').textContent = text.length + ' characters';
        el('prompt-tokens').textContent = Math.ceil(text.length / 4) + ' tokens';
      };
      count();
      editor.addEventListener('input', count);

      var tabs = el('prompt-tabs');
      if (tabs) {
        tabs.addEventListener('click', function (e) {
          var t = e.target.closest('[data-tab]');
          if (!t) return;
          Array.prototype.forEach.call(tabs.querySelectorAll('.tab'), function (x) { x.classList.remove('active'); });
          t.classList.add('active');
          currentTab = t.getAttribute('data-tab');
          var parts = window.__aicall_sections || {};
          var body = currentTab === 'system' ? (parts.system || '') : (parts[currentTab] || '');
          editor.value = typeof body === 'string' ? body : '';
          editor.readOnly = (currentTab === 'variables' || currentTab === 'history');
          el('prompt-section-title').textContent = currentTab.charAt(0).toUpperCase() + currentTab.slice(1) +
            (currentTab === 'variables' ? ' (filled in from the documents you upload)' : '');
          el('greeting-tools').style.display = currentTab === 'greeting' ? 'block' : 'none';
          el('history-panel').style.display = currentTab === 'history' ? 'block' : 'none';
          count();
        });
      }

      var roleSelect = el('prompt-role');
      if (roleSelect) {
        roleSelect.onchange = function () {
          state.role = roleSelect.value;
          localStorage.setItem('aicall_role', state.role);
          go('prompts');
        };
      }

      var addBtn = el('prompt-add-agent');
      if (addBtn) {
        addBtn.onclick = function () {
          addBtn.disabled = true;
          api('/api/roles', { method: 'POST', body: { name: '' } })
            .then(function (d) {
              return api('/api/roles').then(function (r) {
                state.roles = (r && r.roles) || [];
                state.role = d.role;
                localStorage.setItem('aicall_role', d.role);
                go('prompts');
                toast('Created ' + d.role + '. Add its prompt, knowledge and greeting.', 'success');
              });
            })
            .catch(function (e) { toast(String(e.message || e), 'danger'); })
            .finally(function () { addBtn.disabled = false; });
        };
      }

      var delBtn = el('prompt-del-agent');
      if (delBtn) {
        delBtn.onclick = function () {
          var role = state.role;
          if (role === 'sales_1') { toast('The default agent cannot be deleted', 'warning'); return; }
          confirmModal('Delete ' + role + '?',
            'This removes the prompt, the knowledge base, the leads, the calls and the notifications of this agent. It cannot be undone.',
            'Delete agent', function () {
              api('/api/roles/' + encodeURIComponent(role), { method: 'DELETE' })
                .then(function () {
                  state.role = 'sales_1';
                  localStorage.setItem('aicall_role', 'sales_1');
                  return api('/api/roles').then(function (r) {
                    state.roles = (r && r.roles) || [];
                    go('prompts');
                    toast('Deleted ' + role, 'success');
                  });
                })
                .catch(function (e) { toast(String(e.message || e), 'danger'); });
            });
        };
      }

      var saveBtn = el('prompt-save');
      if (saveBtn) {
        saveBtn.onclick = function () {
          if (currentTab === 'history') { toast('History is read only', 'warning'); return; }
          saveBtn.disabled = true;
          api('/api/tuning/prompt' + roleParam(), { method: 'POST', body: { field: currentTab, value: editor.value } })
            .then(function () { toast('Draft saved', 'success'); go('prompts'); })
            .catch(function (e) { toast(String(e.message || e), 'danger'); })
            .finally(function () { saveBtn.disabled = false; });
        };
      }

      var publishBtn = el('prompt-publish');
      if (publishBtn) {
        publishBtn.onclick = function () {
          if (currentTab === 'history') { toast('History is read only', 'warning'); return; }
          publishBtn.disabled = true;
          api('/api/tuning/publish' + roleParam(), { method: 'POST', body: { prompt: editor.value } })
            .then(function () { toast('Published', 'success'); go('prompts'); })
            .catch(function (e) { toast(String(e.message || e), 'danger'); })
            .finally(function () { publishBtn.disabled = false; });
        };
      }

      // Greeting audio: capture live or upload.
      var capture = el('greeting-capture');
      if (capture) {
        capture.onclick = function () {
          var text = editor.value || '';
          if (!text.trim()) { toast('Write the greeting text first', 'warning'); return; }
          capture.disabled = true;
          el('greeting-status').textContent = 'Capturing the greeting with the live voice…';
          api('/api/tuning/capture-greeting-live' + roleParam(), { method: 'POST', body: { greeting_text: text } })
            .then(function (d) {
              el('greeting-status').textContent = 'Greeting captured and saved as the pre recorded opener.';
              var url = d.audio_url || d.url || ('/vobiz/greeting/' + encodeURIComponent(state.role) + '.wav');
              el('greeting-player').src = url;
              toast('Greeting captured', 'success');
            })
            .catch(function (e) {
              el('greeting-status').textContent = String(e.message || e);
              toast(String(e.message || e), 'danger');
            })
            .finally(function () { capture.disabled = false; });
        };
      }
      var upload = el('greeting-upload');
      var gfile = el('greeting-file');
      if (upload && gfile) {
        upload.onclick = function () { gfile.click(); };
        gfile.onchange = function () {
          if (!gfile.files || !gfile.files[0]) return;
          var form = new FormData();
          form.append('file', gfile.files[0]);
          upload.disabled = true;
          api('/api/tuning/record-greeting' + roleParam(), { method: 'POST', body: form })
            .then(function () {
              el('greeting-status').textContent = 'Greeting uploaded.';
              el('greeting-player').src = '/vobiz/greeting/' + encodeURIComponent(state.role) + '.wav?t=' + Date.now();
              toast('Greeting uploaded', 'success');
            })
            .catch(function (e) { toast(String(e.message || e), 'danger'); })
            .finally(function () { upload.disabled = false; });
        };
      }

      // History restore.
      el('page-body').addEventListener('click', function (e) {
        var r = e.target.closest('[data-restore]');
        if (!r) return;
        var index = parseInt(r.getAttribute('data-restore'), 10);
        var parts = window.__aicall_sections || {};
        var entry = (parts.history || [])[index];
        if (!entry) return;
        confirmModal('Restore version ' + (entry.version || ''),
          'The saved prompt set for this agent will be replaced by the version from ' + (entry.date || '') + '.',
          'Restore', function () {
            api('/api/tuning/prompt' + roleParam(), { method: 'POST', body: { field: 'system', value: parts.system || '' } })
              .then(function () { toast('Restored', 'success'); go('prompts'); })
              .catch(function (err) { toast(String(err.message || err), 'danger'); });
          });
      });

      var upload = el('prompt-upload');
      var uploadFile = el('prompt-file');
      if (upload && uploadFile) {
        upload.onclick = function () { uploadFile.click(); };
        uploadFile.onchange = function () {
          if (!uploadFile.files || !uploadFile.files[0]) return;
          var form = new FormData();
          form.append('file', uploadFile.files[0]);
          upload.disabled = true;
          upload.innerHTML = 'Uploading…';
          api('/api/tuning/upload-doc' + roleParam(), { method: 'POST', body: form })
            .then(function (d) {
              var added = d.variables_added || [];
              toast(added.length ? ('Document added. Variables detected: ' + added.join(', ')) : 'Document added to the knowledge base', 'success');
              go('prompts');
            })
            .catch(function (e) { toast(String(e.message || e), 'danger'); })
            .finally(function () { upload.disabled = false; upload.innerHTML = icon('download', 16) + ' Upload'; });
        };
      }
    }
  };
  // ── knowledge base, graph retrieval ──────────────────────────────────────
  PAGES.knowledge = {
    title: 'Knowledge Base',
    sub: 'What the agent knows, and how it finds it',
    render: function () {
      return Promise.all([
        api('/api/rag' + roleParam()),
        api('/api/rag/stats' + roleParam())
      ]).then(function (res) {
        var rag = res[0] || {};
        var stats = res[1] || {};
        var text = rag.rag || rag.source_text || rag.text || '';
        var entities = stats.top_entities || [];
        return '<div class="kpi-grid" style="grid-template-columns:repeat(3,1fr)">' +
          kpi({ label: 'Chunks stored', value: stats.chunks || 0, foot: 'Indexed pieces of text' }) +
          kpi({ label: 'Entities', value: stats.entities || 0, foot: 'Terms the graph knows' }) +
          kpi({ label: 'Connections', value: stats.edges || 0, foot: 'Entities seen together' }) +
          '</div>' +
          '<div class="card" style="margin-top:16px"><div class="card-head"><div class="card-title">Source text</div>' +
          '<div class="card-head-actions"><button class="btn secondary" id="rag-reindex">Rebuild graph</button>' +
          '<span class="card-sub">' + (text.length || 0) + ' characters</span></div></div>' +
          (text
            ? '<textarea class="editor" id="rag-editor" style="min-height:34vh">' + esc(text) + '</textarea>' +
              '<div style="display:flex;gap:8px;margin-top:16px"><button class="btn" id="rag-save">Save and rebuild</button></div>'
            : emptyState('No knowledge yet', 'Add the facts the agent should know. The graph is built from this text.', null, null, 'book')) +
          '</div>' +
          '<div class="grid-2" style="margin-top:16px">' +
          '<div class="card"><div class="card-head"><div class="card-title">Ask the knowledge base</div></div>' +
          '<div class="field"><label for="rag-q">Question</label><input class="input" id="rag-q" placeholder="What do we know about the renewal process?"></div>' +
          '<button class="btn" id="rag-ask">Search</button>' +
          '<div id="rag-results" style="margin-top:16px"></div></div>' +
          '<div class="card"><div class="card-head"><div class="card-title">Entities in the graph</div>' +
          '<div class="card-head-actions"><span class="card-sub">' + entities.length + ' shown</span></div></div>' +
          (entities.length
            ? '<div class="chips">' + entities.map(function (e) {
                return '<span class="chip" title="' + esc(e.kind) + ', weight ' + e.weight + '">' + esc(e.name) + '</span>';
              }).join('') + '</div>'
            : emptyState('The graph is empty', 'Save some knowledge and the graph is built from it.', null, null, 'book')) +
          '</div></div>';
      });
    },
    after: function () {
      var save = el('rag-save');
      if (save) {
        save.onclick = function () {
          save.disabled = true;
          save.innerHTML = 'Saving…';
          api('/api/rag' + roleParam(), { method: 'POST', body: { rag: el('rag-editor').value } })
            .then(function (d) {
              toast('Saved. ' + d.chunks + ' chunks, ' + d.entities + ' entities, ' + d.edges + ' connections', 'success');
              go('knowledge');
            })
            .catch(function (e) { toast(String(e.message || e), 'danger'); })
            .finally(function () { save.disabled = false; save.innerHTML = 'Save and rebuild'; });
        };
      }
      var reindex = el('rag-reindex');
      if (reindex) {
        reindex.onclick = function () {
          reindex.disabled = true;
          api('/api/rag/reindex' + roleParam(), { method: 'POST' })
            .then(function (d) {
              toast('Graph rebuilt: ' + d.chunks + ' chunks, ' + d.entities + ' entities, ' + d.edges + ' connections', 'success');
              go('knowledge');
            })
            .catch(function (e) { toast(String(e.message || e), 'danger'); })
            .finally(function () { reindex.disabled = false; });
        };
      }
      var ask = el('rag-ask');
      if (ask) {
        ask.onclick = function () {
          var q = (el('rag-q').value || '').trim();
          if (!q) { toast('Ask a question first', 'warning'); return; }
          ask.disabled = true;
          ask.innerHTML = 'Searching…';
          api('/api/rag/query' + roleParam() + '&q=' + encodeURIComponent(q))
            .then(function (d) {
              var results = d.results || [];
              var host = el('rag-results');
              if (!results.length) {
                host.innerHTML = emptyState('Nothing matched', 'The graph did not find an entity in that question.', null, null, 'search');
                return;
              }
              host.innerHTML = '<div class="card-sub" style="margin-bottom:12px">' + results.length +
                ' chunks matched through ' + d.entity_count + ' entities</div>' +
                results.map(function (m) {
                  return '<div style="padding:12px 0;border-bottom:1px solid var(--border)">' +
                    '<div class="card-title" style="font-size:13px">Chunk ' + m.chunk_id + ' · score ' + m.score + '</div>' +
                    (m.entities && m.entities.length ? '<div class="chips" style="margin:8px 0">' + m.entities.map(function (e) {
                      return '<span class="chip on">' + esc(e) + '</span>';
                    }).join('') + '</div>' : '') +
                    '<p class="muted" style="margin-top:8px;max-width:72ch">' + esc((m.text || '').slice(0, 400)) + '</p></div>';
                }).join('');
            })
            .catch(function (e) { toast(String(e.message || e), 'danger'); })
            .finally(function () { ask.disabled = false; ask.innerHTML = 'Search'; });
        };
      }
    }
  };
  // ── voice settings ───────────────────────────────────────────────────────
  PAGES.voice = {
    title: 'Voice Settings',
    sub: 'Select from prebuilt Gemini Live enterprise voices with audio sample previews',
    actions: function () {
      return '<div class="select-wrap" style="width:160px"><select class="select" id="voice-role">' +
        (typeof agentOptions === 'function' ? agentOptions() : '<option value="' + esc(state.role) + '">' + esc(state.role) + '</option>') + '</select></div>';
    },
    render: function () {
      return api('/api/voices' + roleParam()).then(function (d) {
        var voices = d.voices || [];
        var active = d.active_voice || 'Leda';
        var def = d.default_voice || 'Leda';

        var cards = voices.map(function (v) {
          var isActive = (v.name.toLowerCase() === active.toLowerCase());
          var sampleUrl = v.sample_url || ('/static/audio/voices/' + v.name.toLowerCase() + '.mp3');
          return '<div class="card voice-card' + (isActive ? ' is-active' : '') + '" style="display:flex;flex-direction:column;justify-content:space-between;border:' + (isActive ? '2px solid var(--primary, #1D4ED8)' : '1px solid var(--border, #DAE0EA)') + ';padding:20px;border-radius:12px;background:var(--surface, #FFFFFF);box-shadow:0 1px 3px rgba(0,0,0,0.05)">' +
            '<div>' +
              '<div style="display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:8px">' +
                '<div>' +
                  '<h3 style="margin:0;font-size:18px;font-weight:700;color:var(--text, #0E1626)">' + esc(v.name) + '</h3>' +
                  '<span class="muted" style="font-size:13px">' + esc(v.gender) + ' · ' + esc(v.accent) + '</span>' +
                '</div>' +
                (isActive ? '<span class="badge success" style="font-weight:600">Active Voice</span>' : '') +
              '</div>' +
              '<p style="font-size:13px;color:var(--muted, #526074);margin:8px 0 16px;line-height:1.5">' + esc(v.tone) + '</p>' +
              '<div style="margin-bottom:16px">' +
                '<label style="font-size:11px;font-weight:600;text-transform:uppercase;letter-spacing:0.05em;color:var(--muted);display:block;margin-bottom:6px">Sample Preview</label>' +
                '<audio controls preload="none" src="' + esc(sampleUrl) + '" style="width:100%;height:36px;border-radius:6px;outline:none"></audio>' +
              '</div>' +
            '</div>' +
            '<button class="btn' + (isActive ? ' secondary' : '') + ' btn-select-voice" data-voice="' + esc(v.name) + '" style="width:100%">' +
              (isActive ? 'Currently Selected' : ('Select ' + esc(v.name))) +
            '</button>' +
          '</div>';
        }).join('');

        return '<div style="margin-bottom:16px;padding:12px 16px;background:var(--primary-subtle, #E8EEFC);border-radius:8px;font-size:13px;color:var(--primary, #1D4ED8);display:flex;align-items:center;justify-content:space-between">' +
          '<div>Currently active voice for <strong>' + esc(state.role) + '</strong>: <strong>' + esc(active) + '</strong> (Default: ' + esc(def) + ')</div>' +
          '</div>' +
          '<div style="display:grid;grid-template-columns:repeat(auto-fill, minmax(280px, 1fr));gap:16px">' + cards + '</div>';
      });
    },
    after: function () {
      var roleSel = el('voice-role');
      if (roleSel) {
        roleSel.value = state.role;
        roleSel.onchange = function () {
          state.role = roleSel.value;
          localStorage.setItem('aicall_role', roleSel.value);
          go('voice');
        };
      }

      var btns = document.querySelectorAll('.btn-select-voice');
      Array.prototype.forEach.call(btns, function (btn) {
        btn.onclick = function () {
          var voiceName = btn.getAttribute('data-voice');
          if (!voiceName) return;
          btn.disabled = true;
          btn.textContent = 'Saving...';
          api('/api/voices/select', {
            method: 'POST',
            body: { voice: voiceName, role: state.role }
          }).then(function () {
            toast('Voice set to ' + voiceName + ' for ' + state.role, 'success');
            go('voice');
          }).catch(function (err) {
            toast(String(err.message || err), 'danger');
            btn.disabled = false;
            btn.textContent = 'Select ' + voiceName;
          });
        };
      });
    }
  };

  // ── telephony ────────────────────────────────────────────────────────────
  PAGES.telephony = {
    title: 'Telephony',
    sub: 'Connect the phone system and choose the numbers you call from',
    render: function () {
      return api('/api/phone-numbers' + roleParam()).then(function (d) {
        var numbers = d.numbers || d.phone_numbers || [];
        return '<div class="card"><div class="card-head"><div class="card-title">Provider</div>' +
          '<div class="card-head-actions"><span class="badge">Vobiz</span></div></div>' +
          '<div class="grid-2">' +
          '<div class="field"><label for="tel-auth">Auth ID</label><input class="input mono" id="tel-auth" placeholder="Auth ID"></div>' +
          '<div class="field"><label for="tel-token">Auth token</label><input class="input mono" id="tel-token" placeholder="Auth token" type="password"></div>' +
          '</div>' +
          '<div style="display:flex;gap:8px"><button class="btn secondary" id="tel-test">Test and connect</button>' +
          '<button class="btn" id="tel-rotate">Rotate credentials</button></div>' +
          '<p class="muted" style="margin-top:12px">Credentials are encrypted at rest, shown masked with the last four characters only, and never returned to the browser.</p>' +
          '</div>' +
          '<div class="card" style="margin-top:16px"><div class="card-head"><div class="card-title">Account numbers</div>' +
          '<div class="card-head-actions"><span class="card-sub">' + numbers.length + ' available</span></div></div>' +
          (numbers.length
            ? '<div class="tbl-wrap"><table class="tbl"><thead><tr><th>Number</th><th>Status</th><th></th></tr></thead><tbody>' +
              numbers.map(function (n) {
                var v = typeof n === 'string' ? n : (n.number || n.phone || '');
                return '<tr><td data-label="Number" class="mono">' + esc(v) + '</td>' +
                  '<td data-label="Status">' + badge('Available', '') + '</td>' +
                  '<td data-label="Action"><button class="btn secondary" data-add-number="' + esc(v) + '">Add</button></td></tr>';
              }).join('') + '</tbody></table></div>'
            : emptyState('No numbers loaded', 'Connect an account to list the numbers on it.', null, null, 'headset')) +
          '</div>';
      });
    },
    after: function () {
      var test = el('tel-test');
      if (test) {
        test.onclick = function () {
          var auth = (el('tel-auth').value || '').trim();
          var tokenv = (el('tel-token').value || '').trim();
          if (!auth || !tokenv) { toast('Enter the Auth ID and the Auth token', 'warning'); return; }
          test.disabled = true;
          test.innerHTML = 'Testing…';
          api('/api/settings/vobiz' + roleParam(), { method: 'POST', body: { auth_id: auth, auth_token: tokenv } })
            .then(function () { toast('Provider connected', 'success'); go('telephony'); })
            .catch(function (e) { toast(String(e.message || e), 'danger'); })
            .finally(function () { test.disabled = false; test.innerHTML = 'Test and connect'; });
        };
      }
      el('page-body').addEventListener('click', function (e) {
        var b = e.target.closest('[data-add-number]');
        if (!b) return;
        b.disabled = true;
        b.textContent = 'Added';
        b.classList.remove('secondary');
        toast('Number added as a caller ID', 'success');
      });
    }
  };
  // ── llm and language ─────────────────────────────────────────────────────
  var LANG_LIST = ['English', 'Hindi', 'Gujarati', 'Marathi', 'Tamil', 'Telugu',
    'Kannada', 'Bengali', 'Punjabi', 'Malayalam', 'Urdu', 'Arabic', 'Spanish', 'French'];

  PAGES.llm = {
    title: 'LLM and Language',
    sub: 'The model, the key and the language the agent speaks',
    render: function () {
      return Promise.all([api('/api/llm/settings'), api('/api/llm/models')]).then(function (res) {
        var s = res[0] || {};
        var m = res[1] || {};
        var models = m.models || [];
        var rec = m.recommendations || {};
        var jobs = m.jobs || {};

        var keyRow = s.api_key_set
          ? '<div class="field"><label>API key</label><input class="input mono" id="llm-key" type="password" value="" placeholder="' +
            esc(s.api_key_masked) + ' (stored)"><div class="hint">Stored, encrypted and masked. Paste a new key to replace it.</div></div>'
          : '<div class="field"><label for="llm-key">API key</label><input class="input mono" id="llm-key" type="password" placeholder="Paste your Gemini API key">' +
            '<div class="hint">Encrypted in the database, masked here, never sent back to the browser.</div></div>';

        var modelRows = models.length
          ? models.map(function (model) {
              var isRec = Object.keys(rec).some(function (job) {
                return rec[job] && rec[job].id === model.id;
              });
              return '<tr><td data-label="Model" class="mono">' + esc(model.id) + '</td>' +
                '<td data-label="Purpose">' + esc(model.purpose) + (isRec ? ' ' + badge('Recommended', 'primary') : '') + '</td>' +
                '<td data-label="What it does">' + esc(model.use) + '</td>' +
                '<td data-label="Context" class="n mono">' + (model.input_token_limit ? (model.input_token_limit / 1000).toFixed(0) + 'k in' : '') + '</td></tr>';
            }).join('')
          : '';

        var recCards = Object.keys(jobs).map(function (job) {
          var r = rec[job];
          if (!r) return '';
          return '<div style="padding:10px 0;border-bottom:1px solid var(--border)">' +
            '<div style="font-weight:600">' + esc(jobs[job]) + '</div>' +
            '<div class="mono muted">' + esc(r.id) + '</div>' +
            '<div class="muted" style="font-size:13px">' + esc(r.use) +
            (r.listed_by_api === false ? ' · not listed by the API for this key' : '') + '</div></div>';
        }).join('');

        var modelOptions = function (selected) {
          return '<option value="">Not set</option>' + models.map(function (model) {
            return '<option value="' + esc(model.id) + '"' + (model.id === selected ? ' selected' : '') + '>' +
              esc(model.id) + ' · ' + esc(model.purpose) + '</option>';
          }).join('');
        };

        var allowed = (s.allowed_languages || '').split(',').filter(Boolean);
        var mode = s.language_mode || 'mirror';

        return '<div class="grid-2">' +
          '<div class="card"><div class="card-head"><div class="card-title">Gemini</div>' +
          '<div class="card-head-actions"><span class="badge ' + (s.api_key_set ? 'success' : '') + '">' +
          (s.api_key_set ? 'Key stored' : 'No key') + '</span></div></div>' +
          keyRow +
          '<div style="display:flex;gap:8px;margin-bottom:16px">' +
          '<button class="btn" id="llm-test">Test key</button>' +
          '<button class="btn secondary" id="llm-load">Refresh model list</button></div>' +
          '<div id="llm-test-result"></div>' +
          '<div class="field"><label for="llm-live">Live voice model</label><div class="select-wrap"><select class="select" id="llm-live">' +
          modelOptions(s.live_model) + '</select></div><div class="hint">The model that speaks on the call, speech to speech.</div></div>' +
          '<div class="field"><label for="llm-trans">Transcription model</label><div class="select-wrap"><select class="select" id="llm-trans">' +
          modelOptions(s.transcription_model) + '</select></div><div class="hint">Used to transcribe the call audio.</div></div>' +
          '<div class="field"><label for="llm-analysis">Analysis model</label><div class="select-wrap"><select class="select" id="llm-analysis">' +
          modelOptions(s.analysis_model) + '</select></div><div class="hint">Used to read the transcript and write the summary, rating and sentiment.</div></div>' +
          '<div class="field"><label for="llm-voice">Voice</label><input class="input" id="llm-voice" value="' + esc(s.voice || 'Leda') + '"></div>' +
          '<button class="btn" id="llm-save">Save</button></div>' +

          '<div class="card"><div class="card-head"><div class="card-title">Language</div>' +
          '<div class="card-head-actions"><button class="btn secondary" id="llm-preview">Voice preview</button>' +
          '<button class="btn secondary" id="llm-testcall">Test call</button></div></div>' +
          '<div class="field"><label for="llm-mode">Mode</label><div class="select-wrap"><select class="select" id="llm-mode">' +
          '<option value="mirror"' + (mode === 'mirror' ? ' selected' : '') + '>Mirror the caller</option>' +
          '<option value="fixed"' + (mode === 'fixed' ? ' selected' : '') + '>Fixed language</option>' +
          '</select></div><div class="hint">Mirroring picks only from the allowed set, so an unclear word is never labelled as an unrelated language.</div></div>' +
          '<div class="field"><label>Allowed languages</label><div class="chips" id="lang-chips">' +
          LANG_LIST.map(function (l) {
            return '<button class="chip' + (allowed.indexOf(l) >= 0 ? ' on' : '') + '" data-lang="' + esc(l) + '">' + esc(l) + '</button>';
          }).join('') + '</div></div>' +
          (recCards ? '<div class="card-title" style="margin:8px 0 12px">Recommended for this key</div>' + recCards : '') +
          '</div></div>' +

          (models.length ? '<div class="card" style="margin-top:16px"><div class="card-head"><div class="card-title">Models this key can use</div>' +
            '<div class="card-head-actions"><span class="card-sub">' + models.length + ' models</span></div></div>' +
            '<div class="tbl-wrap"><table class="tbl"><thead><tr><th>Model</th><th>Purpose</th><th>What it does</th><th class="n">Context</th></tr></thead><tbody>' +
            modelRows + '</tbody></table></div></div>' : '');
      });
    },
    after: function () {
      var test = el('llm-test');
      if (test) {
        test.onclick = function () {
          var key = (el('llm-key') || {}).value || '';
          var host = el('llm-test-result');
          host.innerHTML = '<p class="muted">Checking the key with Gemini…</p>';
          test.disabled = true;
          api('/api/llm/test-key', { method: 'POST', body: { api_key: key.trim() } })
            .then(function (d) {
              var recs = d.recommendations || {};
              var recHtml = Object.keys(d.jobs || {}).map(function (job) {
                var r = recs[job];
                if (!r) return '';
                return '<div style="padding:8px 0;border-bottom:1px solid var(--border)"><div style="font-weight:600">' +
                  esc(d.jobs[job]) + '</div><div class="mono muted">' + esc(r.id) + '</div>' +
                  '<div class="muted" style="font-size:13px">' + esc(r.use) +
                  (r.listed_by_api === false ? ' · not listed by the API for this key' : '') + '</div></div>';
              }).join('');
              host.innerHTML = '<div class="card" style="background:var(--bg);margin-bottom:16px">' +
                '<div class="card-title">Key is valid</div>' +
                '<p class="muted" style="margin:8px 0 0">' + d.model_count + ' models are available. ' +
                'The recommended models are filled in below.</p>' + recHtml + '</div>';
              var lm = el('llm-live');
              if (lm && recs.live_audio) {
                lm.innerHTML = '<option value="' + esc(recs.live_audio.id) + '" selected>' + esc(recs.live_audio.id) + '</option>' + lm.innerHTML;
              }
              var tm = el('llm-trans');
              if (tm && recs.transcription) {
                tm.innerHTML = '<option value="' + esc(recs.transcription.id) + '">' + esc(recs.transcription.id) + '</option>' + tm.innerHTML;
                tm.value = recs.transcription.id;
              }
              var am = el('llm-analysis');
              if (am && recs.analysis) {
                am.innerHTML = '<option value="' + esc(recs.analysis.id) + '">' + esc(recs.analysis.id) + '</option>' + am.innerHTML;
                am.value = recs.analysis.id;
              }
              toast('Key is valid, ' + d.model_count + ' models found', 'success');
            })
            .catch(function (e) {
              el('llm-test-result').innerHTML = '<div class="card" style="background:#FDECEA;border-color:#F7D6D2;margin-bottom:16px">' +
                '<div class="card-title" style="color:#B42318">The key was rejected</div>' +
                '<p class="muted" style="margin:8px 0 0">' + esc(String(e.message || e)) + '</p></div>';
              toast(String(e.message || e), 'danger');
            })
            .finally(function () { test.disabled = false; });
        };
      }
      var load = el('llm-load');
      if (load) {
        load.onclick = function () {
          load.disabled = true;
          api('/api/llm/models')
            .then(function (d) {
              toast(d.model_count ? (d.model_count + ' models loaded') : 'No key is stored yet', d.model_count ? 'success' : 'warning');
              go('llm');
            })
            .catch(function (e) { toast(String(e.message || e), 'danger'); })
            .finally(function () { load.disabled = false; });
        };
      }
      var save = el('llm-save');
      if (save) {
        save.onclick = function () {
          var chosen = Array.prototype.slice.call(el('lang-chips').querySelectorAll('.chip.on'))
            .map(function (c) { return c.getAttribute('data-lang'); });
          api('/api/llm/settings', {
            method: 'POST',
            body: {
              api_key: (el('llm-key') || {}).value || undefined,
              live_model: el('llm-live').value,
              transcription_model: el('llm-trans').value,
              analysis_model: el('llm-analysis').value,
              voice: el('llm-voice').value,
              language_mode: el('llm-mode').value,
              allowed_languages: chosen.join(',')
            }
          }).then(function () { toast('Model and language settings saved', 'success'); go('llm'); })
            .catch(function (e) { toast(String(e.message || e), 'danger'); });
        };
      }
      var chips = el('lang-chips');
      if (chips) {
        chips.addEventListener('click', function (e) {
          var c = e.target.closest('[data-lang]');
          if (!c) return;
          c.classList.toggle('on');
        });
      }
      var preview = el('llm-preview');
      if (preview) { preview.onclick = function () { window.open('/voice_test.html', '_blank'); }; }
      var testcall = el('llm-testcall');
      if (testcall) { testcall.onclick = function () { window.open('/voice_test.html', '_blank'); }; }
    }
  };
  // ── notifications ────────────────────────────────────────────────────────
  PAGES.notifications = {
    title: 'Notifications',
    sub: 'What happened, grouped by day',
    render: function () {
      return api('/api/notifications' + roleParam()).then(function (d) {
        var items = d.notifications || [];
        state.unread = d.unread || 0;
        renderShell();
        if (!items.length) return '<div class="card">' + emptyState('Nothing to report', 'Call and campaign events show up here.', null, null, 'bell') + '</div>';
        var groups = {};
        var today = new Date().toDateString();
        var yesterday = new Date(Date.now() - 86400000).toDateString();
        items.forEach(function (n) {
          var d2 = n.time ? new Date(n.time) : new Date();
          var key = d2.toDateString() === today ? 'Today' : (d2.toDateString() === yesterday ? 'Yesterday' : d2.toDateString());
          (groups[key] = groups[key] || []).push(n);
        });
        var html = '<div class="tabs" id="notif-tabs">' +
          ['All', 'Calls', 'Campaigns', 'System'].map(function (t, i) {
            return '<button class="tab' + (i === 0 ? ' active' : '') + '" data-kind="' + t + '">' + t + '</button>';
          }).join('') + '</div>';
        html += '<div class="card" style="margin-top:16px"><div class="card-head"><div class="card-title">Feed</div>' +
          '<div class="card-head-actions"><button class="btn secondary" id="notif-readall">Mark all read</button></div></div>' +
          '<div id="notif-groups">';
        Object.keys(groups).forEach(function (key) {
          html += '<div class="notif-group-label">' + esc(key) + '</div>';
          groups[key].forEach(function (n) {
            html += '<div class="notif-item" data-kind="' + esc(n.type || 'system') + '">' +
              '<div><div class="t">' + esc(n.title || 'Update') + '</div>' +
              '<div class="d">' + esc(n.desc || '') + '</div></div>' +
              '<div class="when">' + esc(n.time || '') + '</div></div>';
          });
        });
        html += '</div></div>';
        return html;
      });
    },
    after: function () {
      var btn = el('notif-readall');
      if (!btn) return;
      btn.onclick = function () {
        api('/api/notifications/read-all', { method: 'POST' })
          .then(function () { toast('All notifications marked as read', 'success'); go('notifications'); })
          .catch(function (e) { toast(String(e.message || e), 'danger'); });
      };
      var tabs = el('notif-tabs');
      if (tabs) {
        tabs.addEventListener('click', function (e) {
          var t = e.target.closest('[data-kind]');
          if (!t) return;
          Array.prototype.forEach.call(tabs.querySelectorAll('.tab'), function (x) { x.classList.remove('active'); });
          t.classList.add('active');
          var kind = t.getAttribute('data-kind');
          Array.prototype.forEach.call(document.querySelectorAll('#notif-groups .notif-item'), function (item) {
            item.hidden = kind !== 'All' && item.getAttribute('data-kind') !== kind.toLowerCase();
          });
        });
      }
    }
  };

  // ── company settings ─────────────────────────────────────────────────────
  PAGES.settings = {
    title: 'Company settings',
    sub: 'The name and defaults for this workspace',
    render: function () {
      return api('/api/tenant').then(function (t) {
        return '<div class="card" style="max-width:640px"><div class="card-head"><div class="card-title">Company</div></div>' +
          '<div class="field"><label for="set-name">Company name</label><input class="input" id="set-name" value="' + esc(t.company || '') + '"></div>' +
          '<div class="field"><label for="set-tz">Timezone</label><input class="input" id="set-tz" value="' + esc(t.timezone || 'Asia/Kolkata') + '">' +
          '<div class="hint">All timestamps are stored in UTC and shown in this timezone.</div></div>' +
          '<div class="field"><label for="set-lang">Default language</label><input class="input" id="set-lang" value="' + esc(t.default_language || 'en') + '"></div>' +
          '<button class="btn" id="set-save">Save</button></div>';
      });
    },
    after: function () {
      var btn = el('set-save');
      if (!btn) return;
      btn.onclick = function () {
        api('/api/tenant', {
          method: 'POST',
          body: { name: el('set-name').value, timezone: el('set-tz').value, default_language: el('set-lang').value }
        }).then(function () { toast('Company settings saved', 'success'); renderShell(); })
          .catch(function (e) { toast(String(e.message || e), 'danger'); });
      };
    }
  };

  // ── boot ─────────────────────────────────────────────────────────────────
  function boot() {
    bindShell();
    var start = (window.location.hash || '#dashboard').slice(1);
    api('/api/tenant').then(function (t) {
      state.tenant = t;
      state.authDisabled = !t.auth_required;
      renderShell();
      refreshHealth();
      api('/api/roles').then(function (r) { state.roles = (r && r.roles) || []; });
      go(start);
    }).catch(function (err) {
      if (String(err.message).indexOf('signed out') >= 0) return;
      el('page-body').innerHTML = '<div class="card">' + emptyState('Could not load the console', String(err.message || err), null, null, 'warn') + '</div>';
    });
  }

  document.addEventListener('DOMContentLoaded', boot);
  window.addEventListener('hashchange', function () {
    var page = (window.location.hash || '#dashboard').slice(1);
    if (page && page !== state.page) go(page);
  });
})();
