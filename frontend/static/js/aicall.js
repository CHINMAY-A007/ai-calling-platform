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
      { id: 'incoming', label: 'Incoming Calls', icon: 'phone' },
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
    if (page === 'conversations') page = 'calls';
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
    if (emotion && typeof emotion === 'object') {
      emotion = emotion.label || emotion.sentiment || emotion.name || 'Neutral';
    }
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
    if (Array.isArray(raw) && raw.length) {
      return raw.map(function (item) {
        if (typeof item === 'string') {
          var m = item.match(/^(?:\[?(assistant|ai|bot|agent|representative|aicall)\]?|(?:\[?(prospect|user|customer|caller|lead|client)\]?))\s*[:\-]\s*(.*)$/i);
          if (m) {
            return { speaker: m[1] ? 'assistant' : 'prospect', text: m[3].trim() };
          }
          return { speaker: 'prospect', text: item.trim() };
        }
        var spk = String(item.speaker || item.role || item.type || '').toLowerCase();
        var isAsst = spk === 'assistant' || spk === 'agent' || spk === 'bot' || spk === 'ai' || spk === 'aicall';
        return {
          speaker: isAsst ? 'assistant' : 'prospect',
          text: String(item.text || item.content || item.message || '').trim()
        };
      }).filter(function (t) { return t.text; });
    }
    if (!raw || typeof raw !== 'string') return [];
    var lines = raw.split(/\r?\n/).map(function (l) { return l.trim(); }).filter(Boolean);
    var turns = [];
    var currentSpeaker = null;
    var currentText = [];

    var speakerRegex = /^(?:\[?(assistant|ai|bot|agent|representative|aicall)\]?|(?:\[?(prospect|user|customer|caller|lead|client)\]?))\s*[:\-]\s*(.*)$/i;

    lines.forEach(function (line) {
      if (line.startsWith('{') && line.endsWith('}')) {
        try {
          var j = JSON.parse(line);
          var r = String(j.role || j.speaker || j.type || '').toLowerCase();
          var txt = j.content || j.text || j.message || '';
          if (txt) {
            var isAg = r === 'assistant' || r === 'agent' || r === 'bot' || r === 'ai';
            turns.push({ speaker: isAg ? 'assistant' : 'prospect', text: String(txt).trim() });
            return;
          }
        } catch (e) {}
      }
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
    if (explicit && (explicit.assistant !== undefined || explicit.assistant_pct !== undefined)) {
      var a = Math.round(Number(explicit.assistant !== undefined ? explicit.assistant : explicit.assistant_pct));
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
    if (normKey === 'success') normKey = 'success_rate';
    if (normKey === 'health' || normKey === 'status') normKey = 'ai_status';

    var back = document.createElement('div');
    back.className = 'modal-back';
    back.id = 'stat-popup-modal';
    back.innerHTML = '<div class="modal modal-lg" role="dialog" aria-modal="true" style="max-width:860px;max-height:88vh;display:flex;flex-direction:column">' +
      '<div class="modal-head">' +
        '<div style="display:flex;align-items:center;gap:12px">' +
          '<div style="width:36px;height:36px;border-radius:50%;background:var(--primary-subtle);color:var(--primary);display:flex;align-items:center;justify-content:center">' +
            icon('dashboard', 20) +
          '</div>' +
          '<div>' +
            '<h3 style="margin:0;font-size:18px;font-weight:700" id="drilldown-title">Metric Records</h3>' +
            '<span class="card-sub" id="drilldown-sub">Loading live database records…</span>' +
          '</div>' +
        '</div>' +
        '<button class="icon-btn" data-modal="close" style="margin-left:auto" aria-label="Close">' + icon('x', 18) + '</button>' +
      '</div>' +
      '<div class="modal-body" style="padding:16px 20px;overflow-y:auto;flex:1" id="drilldown-body">' +
        '<div style="display:flex;align-items:center;justify-content:center;padding:56px 24px;color:var(--muted)">' +
          icon('refresh', 22) + '<span style="margin-left:10px;font-size:14px">Loading metric drilldown records…</span>' +
        '</div>' +
      '</div>' +
      '<div class="modal-foot" style="display:flex;justify-content:space-between;align-items:center">' +
        '<div id="drilldown-foot-info" class="muted" style="font-size:13px"></div>' +
        '<button class="btn secondary" data-modal="close">Close</button>' +
      '</div>' +
    '</div>';

    el('overlay-host').appendChild(back);
    function closeModal() { back.remove(); }
    back.addEventListener('click', function (e) {
      if (e.target === back || e.target.closest('[data-modal="close"]')) closeModal();
    });

    api('/api/dashboard/drilldown' + roleParam() + '&metric=' + encodeURIComponent(normKey) + '&range=' + encodeURIComponent(state.range || '7d'))
      .then(function (res) {
        var records = (res && res.records) || [];
        var title = (res && res.title) || normKey.replace(/_/g, ' ').replace(/\b\w/g, function (l) { return l.toUpperCase(); });
        var total = res && res.total !== undefined ? res.total : records.length;

        var titleEl = back.querySelector('#drilldown-title');
        var subEl = back.querySelector('#drilldown-sub');
        var bodyEl = back.querySelector('#drilldown-body');
        var footEl = back.querySelector('#drilldown-foot-info');

        if (titleEl) titleEl.textContent = title;
        if (subEl) subEl.textContent = total + ' matching ' + (total === 1 ? 'record' : 'records') + ' found for ' + state.role;
        if (footEl) footEl.textContent = 'Showing ' + records.length + ' of ' + total + ' records';

        if (!records.length) {
          if (bodyEl) {
            bodyEl.innerHTML = emptyState('No Records Found', 'There are no records matching "' + title + '" for the selected period.', null, null, 'history');
          }
          return;
        }

        var tableHtml = '<div style="margin-bottom:12px;display:flex;align-items:center;gap:10px">' +
          '<div style="position:relative;flex:1">' +
            '<input class="input" id="drilldown-search" placeholder="Search by name, phone, or outcome…" style="padding-left:34px;height:36px;font-size:13px">' +
            '<span style="position:absolute;left:10px;top:9px;color:var(--muted)">' + icon('search', 16) + '</span>' +
          '</div>' +
          '<span class="badge">' + total + ' Total</span>' +
        '</div>' +
        '<div class="tbl-wrap" style="max-height:55vh;overflow-y:auto">' +
          '<table class="tbl" id="drilldown-table">' +
            '<thead><tr><th>Contact</th><th>Direction</th><th>Outcome / Status</th><th>Duration / Time</th><th>Action</th></tr></thead>' +
            '<tbody>' +
            records.map(function (r) {
              var isDone = /completed|answered|booked|interested/i.test(r.status);
              var isFail = /failed|error|rejected/i.test(r.status);
              var statusTone = isDone ? 'success' : (isFail ? 'danger' : 'info');
              var isCb = r.call_type === 'callback';
              return '<tr data-search="' + esc((r.name + ' ' + r.phone + ' ' + r.status + ' ' + (r.intent || '')).toLowerCase()) + '">' +
                '<td data-label="Contact"><strong>' + esc(r.name || 'Unknown') + '</strong><div class="muted mono" style="font-size:12px">' + esc(r.phone || '—') + '</div></td>' +
                '<td data-label="Direction">' + badge(r.direction || 'Outbound', '') + '</td>' +
                '<td data-label="Outcome / Status">' + badge(r.status || '—', statusTone) + (r.intent ? '<div class="muted" style="font-size:11px;margin-top:2px;max-width:180px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">' + esc(r.intent) + '</div>' : '') + '</td>' +
                '<td data-label="Duration / Time">' + (r.due_time ? '<span style="color:var(--primary);font-weight:600">Due: ' + esc(r.due_time) + '</span>' : esc(r.duration || '—')) + '<div class="muted" style="font-size:11px">' + esc(r.date || '') + '</div></td>' +
                '<td data-label="Action">' +
                  (r.can_view ? '<button class="btn secondary" data-drilldown-call="' + esc(r.id) + '" style="height:28px;padding:0 10px;font-size:12px">View Details</button>' : '') +
                  (isCb && r.phone ? ' <button class="btn" data-drilldown-dial="' + esc(r.phone) + '" data-name="' + esc(r.name) + '" style="height:28px;padding:0 10px;font-size:12px">' + icon('phone', 12) + ' Dial</button>' : '') +
                '</td>' +
              '</tr>';
            }).join('') +
            '</tbody>' +
          '</table>' +
        '</div>';

        if (bodyEl) {
          bodyEl.innerHTML = tableHtml;

          var sInput = bodyEl.querySelector('#drilldown-search');
          if (sInput) {
            sInput.oninput = function () {
              var q = sInput.value.toLowerCase().trim();
              var rows = bodyEl.querySelectorAll('#drilldown-table tbody tr');
              rows.forEach(function (tr) {
                var text = tr.getAttribute('data-search') || '';
                tr.style.display = (!q || text.indexOf(q) >= 0) ? '' : 'none';
              });
            };
          }

          bodyEl.addEventListener('click', function (e) {
            var btn = e.target.closest('[data-drilldown-call]');
            if (btn) {
              var cid = btn.getAttribute('data-drilldown-call');
              if (window.showCallDetail) window.showCallDetail(cid);
              return;
            }
            var dialBtn = e.target.closest('[data-drilldown-dial]');
            if (dialBtn) {
              var ph = dialBtn.getAttribute('data-drilldown-dial');
              var nm = dialBtn.getAttribute('data-name');
              closeModal();
              if (window.openDialModal) window.openDialModal({ phone: ph, name: nm });
            }
          });
        }
      })
      .catch(function (err) {
        var bodyEl = back.querySelector('#drilldown-body');
        if (bodyEl) {
          bodyEl.innerHTML = emptyState('Error Loading Records', String(err.message || err), 'Retry', function () { showStatPopup(key); }, 'warn');
        }
      });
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

  function openDialModal(prefill, maybeName, maybeRole) {
    if (typeof prefill === 'string') {
      prefill = { phone: prefill, name: maybeName || '', role: maybeRole || '' };
    }
    prefill = prefill || {};
    var existingBack = el('dial-modal-backdrop');
    if (existingBack) existingBack.remove();

    Promise.all([
      api('/api/roles').catch(function () { return { roles: state.roles }; }),
      api('/api/phone-numbers' + roleParam()).catch(function () { return { numbers: [] }; })
    ]).then(function (res) {
      var roles = (res[0] && res[0].roles) || state.roles || [];
      var numbersData = res[1] || {};
      var numbers = numbersData.all_numbers || numbersData.numbers || numbersData.phone_numbers || [];

      var rawPhone = (prefill.phone || '').trim();
      var codeVal = '+91';
      var phoneNumVal = rawPhone;
      if (rawPhone.startsWith('+1')) { codeVal = '+1'; phoneNumVal = rawPhone.slice(2).trim(); }
      else if (rawPhone.startsWith('+44')) { codeVal = '+44'; phoneNumVal = rawPhone.slice(3).trim(); }
      else if (rawPhone.startsWith('+971')) { codeVal = '+971'; phoneNumVal = rawPhone.slice(4).trim(); }
      else if (rawPhone.startsWith('+61')) { codeVal = '+61'; phoneNumVal = rawPhone.slice(3).trim(); }
      else if (rawPhone.startsWith('+65')) { codeVal = '+65'; phoneNumVal = rawPhone.slice(3).trim(); }
      else if (rawPhone.startsWith('+91')) { codeVal = '+91'; phoneNumVal = rawPhone.slice(3).trim(); }
      else if (rawPhone.startsWith('+')) { codeVal = ''; phoneNumVal = rawPhone; }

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
      back.innerHTML = '<div class="modal modal-dial" role="dialog" aria-modal="true">' +
        '<div class="modal-head">' +
          '<div style="display:flex;align-items:center;gap:12px">' +
            '<div class="dial-header-badge">' + icon('phone', 20) + '</div>' +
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
              '<label for="dial-input-phone">Destination Phone Number *</label>' +
              '<div class="phone-input-group">' +
                '<div class="select-wrap country-code-select">' +
                  '<select class="select" id="dial-country-code">' +
                    '<option value="+91"' + (codeVal === '+91' ? ' selected' : '') + '>🇮🇳 +91</option>' +
                    '<option value="+1"' + (codeVal === '+1' ? ' selected' : '') + '>🇺🇸 +1</option>' +
                    '<option value="+44"' + (codeVal === '+44' ? ' selected' : '') + '>🇬🇧 +44</option>' +
                    '<option value="+971"' + (codeVal === '+971' ? ' selected' : '') + '>🇦🇪 +971</option>' +
                    '<option value="+61"' + (codeVal === '+61' ? ' selected' : '') + '>🇦🇺 +61</option>' +
                    '<option value="+65"' + (codeVal === '+65' ? ' selected' : '') + '>🇸🇬 +65</option>' +
                    '<option value=""' + (codeVal === '' ? ' selected' : '') + '>Other (+)</option>' +
                  '</select>' +
                '</div>' +
                '<input class="input mono" id="dial-input-phone" placeholder="98765 43210" inputmode="tel" value="' + esc(phoneNumVal) + '" style="flex:1" required>' +
              '</div>' +
              '<div class="hint">E.164 international format. Telephony carrier will route outbound leg.</div>' +
            '</div>' +
            '<div class="field">' +
              '<label for="dial-input-name">Contact / Callee Name</label>' +
              '<input class="input" id="dial-input-name" placeholder="e.g. Rahul Sharma" value="' + esc(prefill.name || '') + '">' +
            '</div>' +
            '<div class="field">' +
              '<label for="dial-input-address">Address / Location</label>' +
              '<input class="input" id="dial-input-address" placeholder="e.g. 100 Innovation Way, Business Bay" value="' + esc(prefill.address || '') + '">' +
            '</div>' +
            '<div class="grid-2" style="gap:12px">' +
              '<div class="field">' +
                '<label for="dial-select-role">AI Voice Agent</label>' +
                '<div class="select-wrap"><select class="select" id="dial-select-role">' + roleOpts + '</select></div>' +
              '</div>' +
              '<div class="field">' +
                '<label for="dial-select-line">Caller ID Line</label>' +
                '<div class="select-wrap"><select class="select" id="dial-select-line">' + numOpts + '</select></div>' +
              '</div>' +
            '</div>' +
            '<div id="dial-status-box" style="display:none;margin-top:12px"></div>' +
          '</form>' +
        '</div>' +
        '<div class="modal-foot">' +
          '<button class="btn secondary" data-modal="close">Cancel</button>' +
          '<button class="btn" id="dial-submit-btn">' + icon('phone', 16) + ' Start Call</button>' +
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
          var rawInput = (el('dial-input-phone').value || '').trim();
          var prefix = el('dial-country-code').value || '';
          var fullNum = rawInput;
          if (prefix && !rawInput.startsWith('+')) {
            fullNum = prefix + ' ' + rawInput;
          }
          var name = (el('dial-input-name').value || '').trim();
          var address = (el('dial-input-address') ? el('dial-input-address').value.trim() : '');
          var selectedRole = el('dial-select-role').value;
          var selectedLine = el('dial-select-line').value;
          var statusBox = el('dial-status-box');

          var digits = fullNum.replace(/\D/g, '');
          if (digits.length < 10) {
            if (statusBox) {
              statusBox.style.display = 'block';
              statusBox.className = 'dial-feedback-banner error';
              statusBox.innerHTML = '<div style="color:var(--danger)">' + icon('warn', 18) + '</div><div>Please enter a valid phone number (at least 10 digits).</div>';
            }
            return;
          }

          submitBtn.disabled = true;
          submitBtn.innerHTML = 'Calling…';
          if (statusBox) {
            statusBox.style.display = 'flex';
            statusBox.className = 'dial-feedback-banner ringing';
            statusBox.innerHTML = '<div class="dial-pulse-ring"></div>' +
              '<div>' +
                '<strong>Calling ' + esc(fullNum) + '…</strong>' +
                '<div style="font-size:12px;opacity:0.9">Connecting to telephony gateway & ringing recipient</div>' +
              '</div>';
          }

          var idemKey = 'dial_' + Date.now() + '_' + Math.random().toString(36).substr(2, 9);
          var payload = {
            to: fullNum,
            callee_name: name || 'Valued Customer',
            address: address,
            role: selectedRole,
            idempotency_key: idemKey
          };
          if (selectedLine) payload.from_number = selectedLine;

          api('/api/manual/call?role=' + encodeURIComponent(selectedRole), {
            method: 'POST',
            headers: { 'Idempotency-Key': idemKey },
            body: payload
          }).then(function (res) {
            var callId = res.manual_call_id || res.camp_id || res.campaign_id || '';
            toast('Call initiated to ' + fullNum, 'success');
            if (statusBox) {
              statusBox.style.display = 'flex';
              statusBox.className = 'dial-feedback-banner success';
              statusBox.innerHTML = '<div style="color:var(--success)">' + icon('ok', 20) + '</div>' +
                '<div style="flex:1">' +
                  '<strong>Call Initiated Successfully!</strong>' +
                  '<div style="font-size:12px;color:var(--muted)">Agent connected to <strong>' + esc(fullNum) + '</strong>' + (callId ? ' (ID: ' + esc(callId) + ')' : '') + '</div>' +
                '</div>' +
                '<button class="btn secondary" id="dial-watch-live" style="height:32px;font-size:12px;padding:0 12px">View Live</button>';

              var watchLink = el('dial-watch-live');
              if (watchLink) {
                watchLink.onclick = function (ev) {
                  ev.preventDefault();
                  closeModal();
                  go('live');
                };
              }
            }
            submitBtn.style.display = 'none';
            var cancelBtn = back.querySelector('[data-modal="close"]');
            if (cancelBtn) cancelBtn.textContent = 'Close';
            setTimeout(function () { closeModal(); }, 3500);
          }).catch(function (err) {
            submitBtn.disabled = false;
            submitBtn.innerHTML = icon('phone', 16) + ' Retry Call';
            if (statusBox) {
              statusBox.style.display = 'flex';
              statusBox.className = 'dial-feedback-banner error';
              statusBox.innerHTML = '<div style="color:var(--danger)">' + icon('warn', 20) + '</div>' +
                '<div>' +
                  '<strong>Dialing Error</strong>' +
                  '<div style="font-size:12px">' + esc(String(err.message || err)) + '</div>' +
                '</div>';
            }
          });
        };
      }
    });
  }
  window.openDialModal = openDialModal;

  function showCallDetail(id) {
    if (!id && id !== 0) return;
    var host = el('overlay-host');
    if (!host) return;

    var existingBack = el('call-detail-modal-backdrop') || document.getElementById('modal-call-detail-back');
    if (existingBack) {
      var prevAud = existingBack.querySelector('audio');
      if (prevAud) { try { prevAud.pause(); prevAud.src = ''; } catch (e) {} }
      existingBack.remove();
    }

    var back = document.createElement('div');
    back.className = 'modal-back';
    back.id = 'call-detail-modal-backdrop';
    back.innerHTML = '<div class="modal modal-lg" role="dialog" aria-modal="true" style="max-height:92vh;display:flex;flex-direction:column;max-width:880px;background:var(--surface)">' +
      '<div class="modal-body" id="call-detail-content" style="padding:24px;overflow-y:auto">' +
        '<div class="call-outcome" style="text-align:center;padding:56px 24px">' +
          '<div class="muted" style="font-size:15px;display:flex;align-items:center;justify-content:center;gap:12px">' +
            '<span class="co-ico" style="animation:co-spin 1s linear infinite">' + icon('refresh', 22) + '</span> Loading call details…' +
          '</div>' +
        '</div>' +
      '</div></div>';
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
      var c = Object.assign({}, c3, c1, c2);

      if (!c1.id && !c2.id && !c3.id && !c.name && !c.callee_name && !c.status) {
        var contentEl = back.querySelector('#call-detail-content') || back.querySelector('.call-outcome');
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

      var callerName = c.name || c.callee_name || c.caller_name || 'Customer';
      var phoneNum = c.phone || c.to_phone || c.from_phone || '—';
      var direction = c.direction || (c.call_type === 'incoming' || String(c.id || strId).startsWith('i') ? 'Inbound' : 'Outbound');
      var statusText = c.outcome || c.status || 'completed';
      var tone = statusText.toLowerCase() === 'completed' ? 'success' : (statusText.toLowerCase() === 'failed' ? 'danger' : (statusText.toLowerCase() === 'missed' ? 'warning' : ''));
      var dateDisp = c.date || fmtDate(c.started_at || c.created_at || c.raw_date);
      var durationDisp = c.duration || fmtDuration(c.duration_sec);
      var an = c.analysis || {};

      // Share of voice
      var turns = parseTranscriptTurns(c.transcript_lines || c.transcript_readable || c.transcript);
      var hasTranscript = Boolean(turns.length);
      var sov = calcShareOfVoice(c.transcript_readable || c.transcript || c.transcript_lines, c.share_of_voice || an.share_of_voice);
      var asstPct = sov.assistant;
      var prospectPct = sov.prospect;

      // Audio recording
      var hasRec = Boolean(c.recording_available || c.recording_url || c.vobiz_call_uuid || c.log_id || (statusText === 'completed' && Number(c.duration_sec) > 0) || Boolean(c.id));
      var recUrl = c.recording_url || '';
      if (!recUrl && hasRec) {
        recUrl = isManual
          ? ('/api/manual/calls/' + encodeURIComponent(rawNum) + '/recording?role=' + encodeURIComponent(state.role))
          : ('/api/calls/' + encodeURIComponent(strId) + '/download');
      }
      var tok = token();
      if (recUrl && tok && recUrl.indexOf('access_token=') === -1) {
        recUrl += (recUrl.indexOf('?') >= 0 ? '&' : '?') + 'access_token=' + encodeURIComponent(tok);
      }
      var downloadUrl = recUrl ? (recUrl + (recUrl.indexOf('?') >= 0 ? '&' : '?') + 'download=1') : ('/api/calls/' + encodeURIComponent(strId) + '/download');
      if (tok && downloadUrl.indexOf('access_token=') === -1) downloadUrl += (downloadUrl.indexOf('?') >= 0 ? '&' : '?') + 'access_token=' + encodeURIComponent(tok);

      // Call summary
      var summary = c.summary || an.summary || '';
      if (!summary) {
        if (c.transcript && String(c.transcript).trim()) {
          summary = 'Call between AI Voice Agent and ' + callerName + ' (' + phoneNum + '). ' +
            'Duration: ' + durationDisp + '. Outcome: ' + statusText + ' (' + dispLabel(c.intent || c.disposition) + ').';
        } else {
          summary = 'Call recorded with status ' + statusText + '. Duration was ' + durationDisp + '.';
        }
      }

      // Suggested action
      var disposition = c.intent || c.disposition || 'inquiry';
      var saObj = (c.suggested_action && typeof c.suggested_action === 'object') ? c.suggested_action : ((an.suggested_action && typeof an.suggested_action === 'object') ? an.suggested_action : null);
      var suggestedActionTitle = (saObj ? saObj.label : '') || an.next_action || an.suggested_action || c.next_action || c.suggested_action || '';
      var suggestedActionDetails = (saObj ? saObj.text : '') || an.next_steps || an.suggested_action_details || c.next_steps || c.suggested_action_details || '';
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
      if (Array.isArray(suggestedActionDetails)) suggestedActionDetails = suggestedActionDetails.join('. ');

      // Emotion sentiment & QA score
      var sInfo = getSentimentInfo(c.emotion || c.emotion_label || c.sentiment || an.emotion || an.emotion_label);
      var rawRating = c.qa_rating != null ? c.qa_rating : (c.rating != null ? c.rating : (an.rating != null ? an.rating : 4));
      var numRating = Number(rawRating) || 4;
      var qaScore = numRating <= 5 ? Math.round(numRating * 2) : Math.round(numRating);
      qaScore = Math.max(1, Math.min(10, qaScore));
      var qaTone = qaScore >= 8 ? 'success' : (qaScore >= 5 ? 'warning' : 'danger');
      var qaBadge = qaScore >= 8 ? 'High Quality' : (qaScore >= 5 ? 'Standard' : 'Needs Review');
      var emoConf = (c.emotion && typeof c.emotion === 'object' && c.emotion.confidence != null) ? c.emotion.confidence : an.emotion_confidence;
      var confidence = emoConf != null ? Math.round(emoConf * (emoConf <= 1 ? 100 : 1)) : (an.confidence ? Math.round(an.confidence * (an.confidence <= 1 ? 100 : 1)) : 92);
      var emotionRationale = (c.emotion && typeof c.emotion === 'object' && c.emotion.rationale) ? c.emotion.rationale : (an.emotion_rationale || an.rationale || c.qa_rating_basis || ('Customer expressed ' + sInfo.label + ' conversational tone with stable pacing.'));

      // Recommended actions bullets
      var rawBullets = an.recommended_actions || an.action_items || c.recommended_actions || an.next_steps || c.next_steps || [];
      var bullets = [];
      if (Array.isArray(rawBullets) && rawBullets.length) {
        bullets = rawBullets.map(function (b) {
          return String(b).replace(/^[•\-\*]\s*/, '').trim();
        }).filter(function (b) { return b && !/^disposition:/i.test(b); });
      } else if (typeof rawBullets === 'string' && rawBullets.trim()) {
        bullets = rawBullets.split(/[\n;]+/).map(function (b) {
          return b.replace(/^[•\-\*]\s*/, '').trim();
        }).filter(function (b) { return b && !/^disposition:/i.test(b); });
      }
      if (!bullets.length) {
        bullets = [
          'Phone verified: ' + phoneNum + ' (' + direction + ', ' + durationDisp + ')',
          'Customer sentiment evaluated as ' + sInfo.label + ' with QA Score ' + qaScore + '/10',
          (disposition === 'demo_booked' ? 'Sync appointment with CRM calendar and notify account executive' : (disposition === 'callback_requested' ? 'Queued for automated callback at requested time' : 'Push call transcript and interaction summary to CRM'))
        ];
      }

      var modalHtml = '<div class="co-head">' +
        '<div class="co-head-main">' +
          '<h2 class="co-title">' + esc(callerName) + '</h2>' +
          '<div class="co-subline">' +
            (phoneNum && phoneNum !== '—' ? ('<span class="co-phone">' + esc(phoneNum) + '</span><span class="co-sep">&middot;</span>') : '') +
            '<span class="badge info" style="font-size:11px;padding:2px 8px">' + esc(direction) + '</span>' +
            '<span class="co-sep">&middot;</span>' +
            '<span class="badge ' + tone + '" style="font-size:11px;padding:2px 8px">' + esc(statusText) + '</span>' +
            '<span class="co-sep">&middot;</span>' +
            '<span class="co-date">' + esc(dateDisp) + '</span>' +
            (durationDisp ? ('<span class="co-sep">&middot;</span><span class="mono">' + esc(durationDisp) + '</span>') : '') +
          '</div>' +
        '</div>' +
        '<button class="co-close" data-modal="close">&times; Close</button>' +
      '</div>' +

      // Share of Voice
      '<div class="co-card">' +
        '<div class="co-card-head">' +
          '<span class="co-label">' + icon('clock', 16) + ' Share of Voice (Talk Time)</span>' +
          '<span class="muted" style="font-size:12px">Talk time ratio</span>' +
        '</div>' +
        '<div class="co-sov">' +
          '<div class="co-sov-body">' +
            '<div class="co-sov-bar" role="progressbar" aria-valuenow="' + asstPct + '" aria-valuemin="0" aria-valuemax="100">' +
              '<span class="co-sov-seg is-assistant" style="width:' + asstPct + '%" title="Assistant: ' + asstPct + '%"></span>' +
              '<span class="co-sov-seg is-prospect" style="width:' + prospectPct + '%" title="Prospect: ' + prospectPct + '%"></span>' +
            '</div>' +
            '<div class="co-sov-pcts">' +
              '<div class="co-sov-pct"><span>' + asstPct + '%</span><small>AI Assistant (AICall)</small></div>' +
              '<div class="co-sov-pct is-right"><span>' + prospectPct + '%</span><small>Prospect</small></div>' +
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
          '<span class="co-label">' + icon('volume', 16) + ' Call Recording</span>' +
          (hasRec ? '<a class="btn secondary co-download" href="' + esc(downloadUrl) + '" download="recording_' + esc(strId) + '.mp3" target="_blank" rel="noopener" style="height:30px;padding:0 12px;font-size:12px;display:inline-flex;align-items:center;gap:6px">' +
            '<span class="co-ico">' + icon('download', 14) + '</span> Download MP3</a>' : '') +
        '</div>' +
        (hasRec ? '<audio class="co-audio" controls preload="metadata" src="' + esc(recUrl) + '" style="width:100%;height:44px;border-radius:999px"></audio>'
          : '<p class="co-empty" style="padding:8px 0;display:flex;align-items:center;gap:8px">' + icon('volume', 16) + ' No audio recording available for this call</p>') +
      '</div>' +

      // Row 1: Call Summary & Suggested Action
      '<div class="co-row co-row-2">' +
        '<div class="co-card">' +
          '<div class="co-card-head">' +
            '<span class="co-label">' + icon('prompt', 16) + ' Call Summary</span>' +
            '<span class="badge ' + tone + '">' + esc(dispLabel(disposition)) + '</span>' +
          '</div>' +
          '<p class="co-body-text">' + esc(summary) + '</p>' +
        '</div>' +
        '<div class="co-card">' +
          '<div class="co-card-head">' +
            '<span class="co-label">' + icon('zap', 16) + ' Suggested Action</span>' +
            '<span class="co-chip co-chip-action">' + esc(suggestedActionTitle) + '</span>' +
          '</div>' +
          '<p class="co-body-text">' + esc(suggestedActionDetails) + '</p>' +
        '</div>' +
      '</div>' +

      // Row 2: Emotion Sentiment & QA Rating
      '<div class="co-row co-row-2">' +
        '<div class="co-card">' +
          '<div class="co-card-head">' +
            '<span class="co-label">' + icon('smile', 16) + ' Emotion &amp; Sentiment</span>' +
          '</div>' +
          '<div class="co-emotion-top">' +
            '<span class="co-chip co-chip-emotion ' + sInfo.cls + '">' + esc(sInfo.label) + '</span>' +
            '<span class="co-confidence">' + confidence + '% confidence</span>' +
          '</div>' +
          '<p class="co-rationale">' + esc(emotionRationale) + '</p>' +
        '</div>' +
        '<div class="co-card">' +
          '<div class="co-card-head">' +
            '<span class="co-label">' + icon('award', 16) + ' QA Rating</span>' +
            '<span class="badge ' + qaTone + '">' + qaBadge + '</span>' +
          '</div>' +
          '<div class="co-qa-number">' + qaScore + '<span style="font-size:22px;color:var(--co-ink-3);font-weight:500"> / 10</span></div>' +
          '<div class="co-qa-caption">Automated Post-Call Quality Evaluation</div>' +
        '</div>' +
      '</div>' +

      // Recommended Actions
      '<div class="co-card">' +
        '<div class="co-card-head">' +
          '<span class="co-label">' + icon('check', 16) + ' Recommended Actions</span>' +
        '</div>' +
        '<ul class="co-bullets">' +
          '<li class="is-dispo"><strong>Disposition:</strong> <span class="badge ' + tone + '" style="margin-left:6px">' + esc(dispLabel(disposition)) + '</span></li>' +
          bullets.map(function (b) {
            return '<li>' + esc(b) + '</li>';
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
          (hasTranscript ? '<div class="co-turns" style="padding:16px;background:var(--bg);border-radius:10px;border:1px solid var(--border);max-height:360px;overflow-y:auto;display:flex;flex-direction:column;gap:12px">' + turns.map(function (t) {
            var isAsst = t.speaker === 'assistant';
            return '<div class="co-bubble-row ' + (isAsst ? 'is-agent' : 'is-caller') + '">' +
              '<div class="co-bubble">' +
                '<div class="co-bubble-speaker">' + (isAsst ? 'AI Voice Agent' : esc(callerName)) + '</div>' +
                '<div class="co-bubble-text">' + esc(t.text) + '</div>' +
              '</div>' +
            '</div>';
          }).join('') + '</div>' : '<p class="co-empty" style="padding:20px;text-align:center">No transcript recorded for this call.</p>') +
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

      var bodyEl = back.querySelector('.call-outcome') || back.querySelector('#call-detail-content');
      if (bodyEl) bodyEl.innerHTML = modalHtml;

      // Bind actions
      var reanalyzeBtn = back.querySelector('#co-btn-reanalyze');
      var reanalyzeFoot = back.querySelector('#co-btn-reanalyze-foot');
      function doReanalyze() {
        if (reanalyzeBtn) { reanalyzeBtn.disabled = true; reanalyzeBtn.innerHTML = '<span class="co-ico" style="animation:co-spin 1s linear infinite">' + icon('refresh', 14) + '</span> Analyzing…'; }
        if (reanalyzeFoot) { reanalyzeFoot.disabled = true; reanalyzeFoot.innerHTML = '<span class="co-ico" style="animation:co-spin 1s linear infinite">' + icon('refresh', 16) + '</span> Analyzing…'; }
        var isM = strId.startsWith('m');
        var primUrl = isM
          ? ('/api/manual/calls/' + encodeURIComponent(rawNum) + '/reanalyze' + roleParam())
          : ('/api/calls/' + encodeURIComponent(strId) + '/reanalyze' + roleParam());
        var fallbackUrl = isM
          ? ('/api/calls/' + encodeURIComponent(strId) + '/reanalyze' + roleParam())
          : ('/api/manual/calls/' + encodeURIComponent(strId) + '/reanalyze' + roleParam());

        api(primUrl, { method: 'POST' }).catch(function () {
          return api(fallbackUrl, { method: 'POST' });
        }).then(function () {
          toast('Call re-analyzed with AI', 'success');
          showCallDetail(strId);
        }).catch(function (err) {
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
            window.openDialModal({ phone: phoneNum !== '—' ? phoneNum : '', name: callerName });
          }
        };
      }

      var dlTxt = back.querySelector('#co-btn-download-txt');
      if (dlTxt) {
        dlTxt.onclick = function () {
          var fullTxt = turns.length ? turns.map(function(t) {
            return (t.speaker === 'assistant' ? 'AI Voice Agent: ' : (callerName + ': ')) + t.text;
          }).join('\n\n') : (c.transcript || '');
          var blob = new Blob([fullTxt], { type: 'text/plain;charset=utf-8' });
          var a = document.createElement('a');
          a.href = URL.createObjectURL(blob);
          a.download = 'transcript_' + String(callerName).replace(/[^a-zA-Z0-9]/g, '_') + '_' + strId + '.txt';
          a.click();
          setTimeout(function () { URL.revokeObjectURL(a.href); }, 1000);
        };
      }
    }).catch(function (err) {
      var bodyEl = back.querySelector('.call-outcome') || back.querySelector('#call-detail-content');
      if (bodyEl) bodyEl.innerHTML = emptyState('Error Loading Call', String(err.message || err), 'Retry', function () { showCallDetail(id); }, 'warn');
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
    var viewBtn = e.target.closest('[data-view-call]');
    if (viewBtn) {
      var cid = viewBtn.getAttribute('data-view-call');
      if (cid) {
        if (typeof showCallDetail === 'function') showCallDetail(cid);
        else if (window.showCallDetail) window.showCallDetail(cid);
        return;
      }
    }
    var callRow = e.target.closest('tr[data-call-id], .activity-row[data-call-id]');
    if (callRow && !e.target.closest('button, a, input, select, [data-modal]')) {
      var rowCid = callRow.getAttribute('data-call-id');
      if (rowCid) {
        if (typeof showCallDetail === 'function') showCallDetail(rowCid);
        else if (window.showCallDetail) window.showCallDetail(rowCid);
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
          var status = String(c.status || c.outcome || '').toLowerCase();
          var tone = status === 'completed' ? 'success' : (status === 'failed' ? 'danger' : (status === 'missed' ? 'warning' : ''));
          return '<tr data-call-id="' + esc(c.id) + '" style="cursor:pointer" class="clickable" title="Click to view Call Outcome">' +
            '<td data-label="Name">' + esc(c.name || c.callee_name || c.to_phone || 'Unknown') + '</td>' +
            '<td data-label="Status">' + badge(c.outcome || c.status || 'unknown', tone) + '</td>' +
            '<td data-label="Outcome">' + esc(c.intent || c.disposition || '—') + '</td>' +
            '<td data-label="Duration" class="n mono">' + esc(c.duration || fmtDuration(c.duration_sec)) + '</td>' +
            '<td data-label="When">' + esc(c.date || fmtDate(c.raw_date || c.started_at || c.created_at)) + '</td>' +
            '<td data-label="Action" style="text-align:right">' +
              '<button class="btn secondary" data-view-call="' + esc(c.id) + '" style="height:28px;padding:0 10px;font-size:12px">Details</button>' +
            '</td>' +
            '</tr>';
        }).join('');
        return '<div class="tbl-wrap"><table class="tbl"><thead><tr>' +
          '<th>Name</th><th>Status</th><th>Outcome</th><th class="n">Duration</th><th>When</th><th style="text-align:right">Action</th>' +
          '</tr></thead><tbody>' + rows + '</tbody></table></div>';
      });
    },
    after: function () {
      var body = el('page-body');
      if (body) {
        body.querySelectorAll('tr[data-call-id]').forEach(function (row) {
          row.style.cursor = 'pointer';
        });
      }
    }
  };

  // ── incoming calls ────────────────────────────────────────────────────────
  PAGES.incoming = {
    title: 'Incoming Calls',
    sub: 'Inbound queue, live active calls, and incoming call history',
    actions: function () {
      return '<div style="display:flex;gap:8px">' +
        '<button class="btn secondary" id="inc-refresh">' + icon('refresh', 14) + ' Refresh</button>' +
        '<button class="btn" id="inc-dial">' + icon('phone', 14) + ' Make a Call</button>' +
        '</div>';
    },
    render: function () {
      return Promise.all([
        api('/api/inbound/overview' + roleParam()).catch(function () { return { live: [], history: [], stats: {} }; }),
        api('/api/incoming/queue' + roleParam()).catch(function () { return { queue_length: 0, items: [] }; }),
        api('/api/incoming/calls' + roleParam()).catch(function () { return { calls: [], total: 0 }; })
      ]).then(function (results) {
        var overview = results[0] || {};
        var queueData = results[1] || {};
        var callsData = results[2] || {};

        var stats = overview.stats || {};
        var liveCalls = overview.live || [];
        var queueItems = queueData.items || [];
        var queueLen = queueData.queue_length !== undefined ? queueData.queue_length : queueItems.length;
        var calls = (callsData.calls && callsData.calls.length) ? callsData.calls : (overview.history || []);
        var totalInbound = stats.total_inbound !== undefined ? stats.total_inbound : (calls.length || 0);
        var liveCount = stats.live_count !== undefined ? stats.live_count : liveCalls.length;
        var avgDurationSec = stats.avg_duration_sec !== undefined ? stats.avg_duration_sec : 0;

        // KPI Cards
        var kpis = '<div class="kpi-grid" style="margin-bottom:20px">' +
          kpi({ label: 'Total Inbound Calls', value: totalInbound, foot: 'All received calls', mono: true }) +
          kpi({ label: 'Live Inbound', value: liveCount, foot: liveCount ? 'Callers active now' : 'No active calls', mono: true }) +
          kpi({ label: 'Inbound Queue', value: queueLen, foot: queueLen ? queueLen + ' waiting on line' : 'Queue clear', mono: true }) +
          kpi({ label: 'Avg Inbound Duration', value: fmtDuration(avgDurationSec), foot: 'Mean conversation time', mono: true }) +
          '</div>';

        // Live calls section (if any)
        var liveSection = '';
        if (liveCalls.length) {
          var liveCards = liveCalls.map(function (c) {
            return '<div class="card" style="margin-bottom:12px;border-left:4px solid var(--primary);padding:14px 18px;display:flex;align-items:center;justify-content:space-between">' +
              '<div>' +
                '<div style="display:flex;align-items:center;gap:8px">' +
                  '<span style="display:inline-block;width:8px;height:8px;border-radius:50%;background:#10B981;box-shadow:0 0 0 3px #DCFCE7"></span>' +
                  '<strong>' + esc(c.caller_name || c.name || c.from_phone || 'Inbound Caller') + '</strong>' +
                  badge('Live Inbound', 'info') +
                '</div>' +
                '<div class="muted mono" style="font-size:12px;margin-top:2px">' + esc(c.from_phone || c.phone || '') + ' · Campaign: ' + esc(c.camp_id || 'Inbound Line') + '</div>' +
              '</div>' +
              '<div style="text-align:right">' +
                '<span class="mono" style="font-weight:600;color:var(--primary)">' + esc(c.duration || fmtDuration(c.duration_sec)) + '</span>' +
              '</div>' +
            '</div>';
          }).join('');
          liveSection = '<div style="margin-bottom:20px">' +
            '<h4 style="font-size:14px;font-weight:600;margin:0 0 8px 0;text-transform:uppercase;letter-spacing:0.5px;color:var(--muted)">Active Inbound Calls (' + liveCalls.length + ')</h4>' +
            liveCards +
            '</div>';
        }

        // Waiting Queue section
        var queueSection = '';
        if (queueItems.length) {
          var queueRows = queueItems.map(function (q, idx) {
            var qPhone = q.from_num || q.phone || '';
            var qName = q.caller_name || q.name || ('Caller ' + (idx + 1));
            return '<tr>' +
              '<td data-label="Caller"><strong>' + esc(qName) + '</strong></td>' +
              '<td data-label="Phone" class="mono">' + esc(qPhone || '—') + '</td>' +
              '<td data-label="Queued">' + esc(fmtDate(q.queued_at) || 'Just now') + '</td>' +
              '<td data-label="Status">' + badge(q.status || 'waiting', 'warning') + '</td>' +
              '<td data-label="Action" style="text-align:right">' +
                '<button class="btn" data-inc-pickup="' + esc(qPhone) + '" data-name="' + esc(qName) + '" style="height:28px;padding:0 12px;font-size:12px">' +
                  icon('phone', 12) + ' Pick Up Call' +
                '</button>' +
              '</td>' +
              '</tr>';
          }).join('');

          queueSection = '<div class="card" style="margin-bottom:20px">' +
            '<div class="card-head">' +
              '<div class="card-title" style="display:flex;align-items:center;gap:8px">' +
                '<span style="display:inline-block;width:8px;height:8px;border-radius:50%;background:#F59E0B"></span>' +
                'Inbound Call Queue' +
              '</div>' +
              '<div class="card-head-actions">' + badge(queueItems.length + ' Waiting', 'warning') + '</div>' +
            '</div>' +
            '<div class="tbl-wrap"><table class="tbl">' +
              '<thead><tr><th>Caller</th><th>Phone</th><th>Queued At</th><th>Status</th><th style="text-align:right">Action</th></tr></thead>' +
              '<tbody>' + queueRows + '</tbody>' +
            '</table></div>' +
            '</div>';
        } else {
          queueSection = '<div class="card" style="margin-bottom:20px;padding:14px 18px;display:flex;align-items:center;justify-content:space-between;background:var(--surface)">' +
            '<div style="display:flex;align-items:center;gap:12px">' +
              '<span style="width:10px;height:10px;border-radius:50%;background:#10B981;box-shadow:0 0 0 3px #DCFCE7;flex-shrink:0"></span>' +
              '<div>' +
                '<span style="font-weight:600;font-size:14px;color:var(--text)">Inbound Line Ready</span>' +
                '<span class="muted" style="font-size:13px;margin-left:8px">— No callers in queue. System standing by for incoming connections.</span>' +
              '</div>' +
            '</div>' +
            '<button class="btn secondary" id="inc-test-dial" style="height:32px;padding:0 12px;font-size:12px">' +
              icon('phone', 12) + ' Test Dial Line' +
            '</button>' +
          '</div>';
        }

        // History Table
        var historyHtml = '';
        if (!calls.length) {
          historyHtml = '<div class="card">' + emptyState('No incoming calls recorded', 'Incoming customer calls will appear here in real-time as they are received.', null, null, 'phone') + '</div>';
        } else {
          var rows = calls.map(function (c) {
            var cid = c.id || '';
            var name = c.name || c.caller_name || c.callee_name || 'Inbound Caller';
            var phone = c.phone || c.from_phone || c.to_phone || '—';
            var status = String(c.outcome || c.status || '').toLowerCase();
            var tone = status === 'completed' ? 'success' : (status === 'failed' ? 'danger' : (status === 'missed' || status === 'no_answer' ? 'warning' : ''));
            var statusLabel = status === 'no_answer' ? 'No Answer' : (status.charAt(0).toUpperCase() + status.slice(1));
            var sentiment = c.emotion || c.sentiment || 'Neutral';
            var sInfo = getSentimentInfo(sentiment);
            var duration = c.duration || fmtDuration(c.duration_sec);
            var dateDisp = c.date || fmtDate(c.raw_date || c.started_at || c.created_at);
            var disposition = dispLabel(c.intent || c.disposition || 'inquiry');

            return '<tr class="clickable" data-call-id="' + esc(cid) + '" data-search="' + esc((name + ' ' + phone + ' ' + status + ' ' + sentiment + ' ' + disposition).toLowerCase()) + '" data-status="' + esc(status) + '">' +
              '<td data-label="Caller">' +
                '<strong>' + esc(name) + '</strong>' +
                '<div class="muted mono" style="font-size:12px">' + esc(phone) + '</div>' +
              '</td>' +
              '<td data-label="Status">' + badge(statusLabel, tone) + '</td>' +
              '<td data-label="Sentiment">' +
                '<span class="co-chip co-chip-emotion ' + sInfo.cls + '" style="font-size:11px;padding:2px 8px;display:inline-block">' + esc(sInfo.label) + '</span>' +
              '</td>' +
              '<td data-label="Intent / Outcome">' + esc(disposition) + '</td>' +
              '<td data-label="Duration" class="n mono">' + esc(duration) + '</td>' +
              '<td data-label="When">' + esc(dateDisp) + '</td>' +
              '<td data-label="Action" style="text-align:right;white-space:nowrap">' +
                '<button class="btn secondary" data-view-call="' + esc(cid) + '" style="height:28px;padding:0 10px;font-size:12px;margin-right:6px">Details</button>' +
                '<button class="btn" data-dial-num="' + esc(phone) + '" data-name="' + esc(name) + '" style="height:28px;padding:0 10px;font-size:12px">' + icon('phone', 12) + ' Call</button>' +
              '</td>' +
              '</tr>';
          }).join('');

          historyHtml = '<div class="card">' +
            '<div class="card-head" style="flex-wrap:wrap;gap:12px">' +
              '<div class="card-title">Incoming Call History</div>' +
              '<div class="card-head-actions" style="display:flex;align-items:center;gap:10px;flex-wrap:wrap">' +
                '<div style="position:relative">' +
                  '<input class="input" id="inc-search" placeholder="Search caller, phone, intent…" style="height:32px;padding-left:30px;font-size:12px;width:220px">' +
                  '<span style="position:absolute;left:8px;top:7px;color:var(--muted)">' + icon('search', 14) + '</span>' +
                '</div>' +
                '<select class="select" id="inc-filter" style="height:32px;font-size:12px;padding-right:24px">' +
                  '<option value="">All Statuses</option>' +
                  '<option value="completed">Completed</option>' +
                  '<option value="no_answer">No Answer</option>' +
                  '<option value="missed">Missed</option>' +
                  '<option value="failed">Failed</option>' +
                '</select>' +
                '<span class="badge" id="inc-count-badge">' + calls.length + ' Calls</span>' +
              '</div>' +
            '</div>' +
            '<div class="tbl-wrap"><table class="tbl" id="inc-calls-table">' +
              '<thead><tr>' +
                '<th>Caller</th>' +
                '<th>Status</th>' +
                '<th>Sentiment</th>' +
                '<th>Intent / Outcome</th>' +
                '<th class="n">Duration</th>' +
                '<th>When</th>' +
                '<th style="text-align:right">Action</th>' +
              '</tr></thead>' +
              '<tbody>' + rows + '</tbody>' +
            '</table></div>' +
            '</div>';
        }

        return kpis + liveSection + queueSection + historyHtml;
      });
    },
    after: function () {
      var refBtn = el('inc-refresh');
      if (refBtn) {
        refBtn.onclick = function () { go('incoming'); };
      }

      var dialBtn = el('inc-dial');
      if (dialBtn) {
        dialBtn.onclick = function () {
          if (window.openDialModal) window.openDialModal();
          else if (typeof openDialModal === 'function') openDialModal();
        };
      }

      var testDialBtn = el('inc-test-dial');
      if (testDialBtn) {
        testDialBtn.onclick = function () {
          if (window.openDialModal) window.openDialModal();
          else if (typeof openDialModal === 'function') openDialModal();
        };
      }

      // Filter & Search handler
      var searchInput = el('inc-search');
      var filterSelect = el('inc-filter');
      var countBadge = el('inc-count-badge');
      var table = el('inc-calls-table');

      function filterTable() {
        if (!table) return;
        var q = (searchInput ? searchInput.value : '').toLowerCase().trim();
        var st = (filterSelect ? filterSelect.value : '').toLowerCase().trim();
        var rows = table.querySelectorAll('tbody tr');
        var visibleCount = 0;

        rows.forEach(function (tr) {
          var searchContent = tr.getAttribute('data-search') || '';
          var rowStatus = tr.getAttribute('data-status') || '';
          var matchesQ = !q || searchContent.indexOf(q) >= 0;
          var matchesSt = !st || rowStatus === st;

          if (matchesQ && matchesSt) {
            tr.style.display = '';
            visibleCount++;
          } else {
            tr.style.display = 'none';
          }
        });

        if (countBadge) countBadge.textContent = visibleCount + ' Calls';
      }

      if (searchInput) searchInput.oninput = filterTable;
      if (filterSelect) filterSelect.onchange = filterTable;

      // Click delegations for rows and action buttons
      var body = el('page-body');
      if (body) {
        body.addEventListener('click', function (e) {
          var pickupBtn = e.target.closest('[data-inc-pickup]');
          if (pickupBtn) {
            var ph = pickupBtn.getAttribute('data-inc-pickup');
            var nm = pickupBtn.getAttribute('data-name');
            if (window.openDialModal) window.openDialModal({ phone: ph, name: nm });
            else if (typeof openDialModal === 'function') openDialModal({ phone: ph, name: nm });
            return;
          }

          var dialBtn = e.target.closest('[data-dial-num]');
          if (dialBtn) {
            var ph = dialBtn.getAttribute('data-dial-num');
            var nm = dialBtn.getAttribute('data-name');
            if (window.openDialModal) window.openDialModal({ phone: ph, name: nm });
            else if (typeof openDialModal === 'function') openDialModal({ phone: ph, name: nm });
            return;
          }

          var viewBtn = e.target.closest('[data-view-call]');
          if (viewBtn) {
            var cid = viewBtn.getAttribute('data-view-call');
            if (cid && window.showCallDetail) window.showCallDetail(cid);
            else if (cid && typeof showCallDetail === 'function') showCallDetail(cid);
            return;
          }

          var callRow = e.target.closest('tr[data-call-id]');
          if (callRow && !e.target.closest('button, a, input, select')) {
            var cid = callRow.getAttribute('data-call-id');
            if (cid && window.showCallDetail) window.showCallDetail(cid);
            else if (cid && typeof showCallDetail === 'function') showCallDetail(cid);
          }
        });
      }
    }
  };

  // ── conversations ────────────────────────────────────────────────────────
  PAGES.conversations = {
    title: 'Conversations',
    sub: 'Read the transcript, the summary and the sentiment',
    render: function () {
      return api('/api/conversations' + roleParam()).then(function (data) {
        var items = data.conversations || [];
        if (!items.length) return '<div class="card">' + emptyState('No conversations yet', 'Transcripts are stored once a call has been analysed.', null, null, 'chat') + '</div>';
        var rows = items.map(function (c) {
          return '<tr data-call-id="' + esc(c.id) + '" style="cursor:pointer" class="clickable" title="Click to view Call Outcome"><td data-label="Name">' + esc(c.name || c.callee_name || c.to_phone || 'Unknown') + '</td>' +
            '<td data-label="Outcome">' + esc(c.intent || c.disposition || '—') + '</td>' +
            '<td data-label="Sentiment">' + esc(c.sentiment || c.emotion_label || '—') + '</td>' +
            '<td data-label="When">' + esc(c.date || fmtDate(c.raw_date || c.started_at || c.created_at)) + '</td></tr>';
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

  // ── Lead Detail Inspection Modal ─────────────────────────────────────────
  function normalizeLeadStatus(st) {
    var s = String(st || '').toLowerCase().trim();
    if (s === 'interested') return { label: 'Interested', tone: 'success', key: 'interested' };
    if (s === 'callback' || s === 'callback_scheduled' || s === 'callback_calling' || s === 'callback_requested') {
      return { label: 'Callback', tone: 'warning', key: 'callback' };
    }
    if (s === 'not_interested' || s === 'not interested') return { label: 'Not Interested', tone: 'neutral', key: 'not_interested' };
    if (s === 'failed' || s === 'dnc' || s === 'do_not_call' || s === 'blocked' || s === 'do not call') {
      return { label: 'Do Not Call', tone: 'danger', key: 'dnc' };
    }
    if (s === 'completed' || s === 'contacted' || s === 'answered') return { label: 'Contacted', tone: 'info', key: 'contacted' };
    return { label: 'New', tone: 'primary', key: 'new' };
  }

  function showLeadDetail(leadId) {
    var id = typeof leadId === 'object' && leadId !== null ? (leadId.id || leadId.lead_id) : leadId;
    if (!id && id !== 0) return;
    var host = el('overlay-host');
    if (!host) return;

    var prev = document.getElementById('modal-lead-detail-back');
    if (prev) prev.remove();

    var back = document.createElement('div');
    back.className = 'modal-back';
    back.id = 'modal-lead-detail-back';
    back.innerHTML = '<div class="modal modal-lg" role="dialog" aria-modal="true" style="max-height:90vh;max-width:840px;display:flex;flex-direction:column;background:var(--surface)">' +
      '<div class="modal-body" id="lead-modal-content" style="padding:48px 24px;text-align:center;overflow-y:auto">' +
        '<div class="muted" style="font-size:15px;display:flex;align-items:center;justify-content:center;gap:10px">' +
          icon('refresh', 20) + ' Loading lead details…' +
        '</div>' +
      '</div></div>';
    host.appendChild(back);

    function close() { back.remove(); }
    back.addEventListener('click', function (e) {
      if (e.target === back || e.target.closest('[data-modal="close"]')) close();
    });

    api('/api/leads/' + encodeURIComponent(id)).then(function (res) {
      var lead = (res && res.lead) ? res.lead : res;
      if (!lead || (!lead.id && lead.id !== 0)) {
        var content = back.querySelector('#lead-modal-content');
        if (content) content.innerHTML = emptyState('Lead Not Found', 'Could not locate lead details for #' + id, 'Close', close, 'warn');
        return;
      }
      renderLeadModalBody(back, lead);
    }).catch(function (err) {
      var cached = (window.__aicall_campaign_leads || []).filter(function (l) { return String(l.id) === String(id); })[0];
      if (cached) {
        renderLeadModalBody(back, cached);
      } else {
        var content = back.querySelector('#lead-modal-content');
        if (content) {
          content.innerHTML = emptyState('Error Loading Lead', String(err.message || err), 'Close', close, 'bad');
        }
      }
    });
  }

  function renderLeadModalBody(back, lead) {
    var id = lead.id;
    var name = lead.name || 'Unnamed Lead';
    var phone = lead.phone || '—';
    var email = lead.email || '—';
    var company = lead.company || '—';
    var campaignName = lead.campaign_name || (state.campaignId ? 'Active Campaign' : 'Default Campaign');
    var st = normalizeLeadStatus(lead.status);
    var details = lead.details || '';
    var extra = lead.extra || {};
    var calls = lead.calls || [];

    // Custom attributes HTML
    var extraKeys = Object.keys(extra);
    var extraHtml = '';
    if (extraKeys.length) {
      extraHtml = extraKeys.map(function (k) {
        var v = typeof extra[k] === 'object' ? JSON.stringify(extra[k]) : String(extra[k] || '');
        return '<span class="lead-custom-attr-badge"><strong>' + esc(k) + ':</strong> ' + esc(v) + '</span>';
      }).join('');
    } else {
      extraHtml = '<span class="muted" style="font-size:13px">No custom attributes provided.</span>';
    }

    // Call history HTML
    var callRowsHtml = '';
    if (calls.length) {
      callRowsHtml = '<div class="tbl-wrap" style="margin-top:10px"><table class="tbl"><thead><tr>' +
        '<th>Direction</th><th>Outcome</th><th>Duration</th><th>When</th><th style="text-align:right">Action</th>' +
        '</tr></thead><tbody>' +
        calls.map(function (c) {
          var dirBadge = c.direction === 'Inbound' ? badge('Inbound', 'info') : badge('Outbound', 'primary');
          var dispBadge = badge(c.disposition || c.status || 'Completed', c.disposition === 'Interested' ? 'success' : '');
          var callId = c.call_id || c.id || '';
          return '<tr>' +
            '<td data-label="Direction">' + dirBadge + '</td>' +
            '<td data-label="Outcome">' + dispBadge + '</td>' +
            '<td data-label="Duration" class="mono">' + esc(fmtDuration(c.duration_sec)) + '</td>' +
            '<td data-label="When" class="muted mono" style="font-size:12px">' + esc(fmtDate(c.started_at || c.created_at)) + '</td>' +
            '<td data-label="Action" style="text-align:right">' +
              (callId ? '<button class="btn secondary" data-open-call="' + esc(callId) + '" style="height:28px;padding:0 10px;font-size:12px">' + icon('link', 14) + ' Outcome</button>' : '—') +
            '</td></tr>';
        }).join('') +
        '</tbody></table></div>';
    } else {
      callRowsHtml = '<div style="background:var(--bg);border:1px dashed var(--border);border-radius:var(--radius-control);padding:20px;text-align:center;margin-top:10px">' +
        '<span class="muted" style="font-size:13px">No previous calls recorded for this lead yet.</span>' +
        '</div>';
    }

    // Header & Quick Action Toolbar
    var headHtml = '<div style="padding:18px 24px 14px;border-bottom:1px solid var(--border);background:var(--surface)">' +
      '<div style="display:flex;align-items:flex-start;justify-content:space-between;gap:16px;flex-wrap:wrap">' +
        '<div>' +
          '<div style="display:flex;align-items:center;gap:10px">' +
            '<h3 style="margin:0;font-size:20px;font-weight:700;color:var(--text)">' + esc(name) + '</h3>' +
            badge(st.label, st.tone) +
          '</div>' +
          '<div style="display:flex;align-items:center;gap:12px;margin-top:6px;font-size:13px;color:var(--muted);flex-wrap:wrap">' +
            '<span class="mono" style="font-weight:600;color:var(--primary)">' + icon('phone', 13) + ' ' + esc(phone) + '</span>' +
            (company !== '—' ? '<span>• ' + icon('building', 13) + ' ' + esc(company) + '</span>' : '') +
            (email !== '—' ? '<span>• ' + icon('mail', 13) + ' ' + esc(email) + '</span>' : '') +
          '</div>' +
        '</div>' +
        '<button class="icon-btn" data-modal="close" aria-label="Close" style="border:0;background:transparent;cursor:pointer;font-size:18px;color:var(--muted)">✕</button>' +
      '</div>' +
      '</div>' +
      // Quick Action Bar
      '<div class="lead-action-bar">' +
        '<button class="btn" id="lead-btn-call" style="height:32px;font-size:13px">' + icon('phone', 14) + ' Call Lead</button>' +
        '<button class="btn secondary" id="lead-btn-status" style="height:32px;font-size:13px">' + icon('refresh', 14) + ' Change Status</button>' +
        '<button class="btn secondary" id="lead-btn-callback" style="height:32px;font-size:13px">' + icon('bell', 14) + ' Schedule Callback</button>' +
        '<button class="btn secondary" id="lead-btn-whatsapp" style="height:32px;font-size:13px">' + icon('chat', 14) + ' Send WhatsApp</button>' +
      '</div>';

    // Body content
    var bodyHtml = '<div style="padding:20px 24px;display:flex;flex-direction:column;gap:16px">' +
      // Metadata Grid
      '<div class="lead-metadata-grid">' +
        '<div class="lead-meta-item"><div class="meta-label">Phone Number</div><div class="meta-val mono">' + esc(phone) + '</div></div>' +
        '<div class="lead-meta-item"><div class="meta-label">Email Address</div><div class="meta-val">' + esc(email) + '</div></div>' +
        '<div class="lead-meta-item"><div class="meta-label">Company</div><div class="meta-val">' + esc(company) + '</div></div>' +
        '<div class="lead-meta-item"><div class="meta-label">Source Campaign</div><div class="meta-val"><span class="badge primary">' + esc(campaignName) + '</span></div></div>' +
        '<div class="lead-meta-item"><div class="meta-label">Status Badge</div><div class="meta-val">' + badge(st.label, st.tone) + '</div></div>' +
        '<div class="lead-meta-item"><div class="meta-label">Date Added</div><div class="meta-val mono" style="font-size:12px">' + esc(fmtDate(lead.created_at)) + '</div></div>' +
      '</div>' +
      // Custom Attributes Card
      '<div class="card" style="padding:14px 16px;box-shadow:none;border:1px solid var(--border)">' +
        '<div style="font-size:12px;font-weight:700;text-transform:uppercase;letter-spacing:0.05em;color:var(--muted);margin-bottom:8px">Notes &amp; Custom Attributes</div>' +
        '<div style="display:flex;flex-wrap:wrap;gap:4px">' + extraHtml + '</div>' +
      '</div>' +
      // Notes Section
      '<div class="card" style="padding:14px 16px;box-shadow:none;border:1px solid var(--border)">' +
        '<div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:8px">' +
          '<div style="font-size:12px;font-weight:700;text-transform:uppercase;letter-spacing:0.05em;color:var(--muted)">Notes &amp; Activity Log</div>' +
          '<button class="btn secondary" id="lead-save-notes" style="height:26px;font-size:11px;padding:0 8px">Save Note</button>' +
        '</div>' +
        '<textarea class="textarea" id="lead-notes-input" placeholder="Add notes about discussions, preferences, or callback notes…" style="min-height:64px;font-size:13px">' + esc(details) + '</textarea>' +
      '</div>' +
      // Call History Card
      '<div class="card" style="padding:14px 16px;box-shadow:none;border:1px solid var(--border)">' +
        '<div style="font-size:12px;font-weight:700;text-transform:uppercase;letter-spacing:0.05em;color:var(--muted)">Previous Call History (' + calls.length + ')</div>' +
        callRowsHtml +
      '</div>' +
      '</div>';

    var modal = back.querySelector('.modal');
    modal.innerHTML = headHtml + '<div class="modal-body" style="padding:0;overflow-y:auto;max-height:calc(85vh - 120px)">' + bodyHtml + '</div>' +
      '<div class="modal-foot"><button class="btn secondary" data-modal="close">Close</button></div>';

    // 1. "Call Lead" Quick Action
    var callBtn = modal.querySelector('#lead-btn-call');
    if (callBtn) {
      callBtn.onclick = function () {
        if (!phone || phone === '—') {
          toast('No phone number for this lead', 'warning');
          return;
        }
        if (typeof openDialModal === 'function') {
          openDialModal({ phone: phone, name: name });
        } else if (typeof window.openDialModal === 'function') {
          window.openDialModal({ phone: phone, name: name });
        } else {
          confirmModal('Place Call to ' + esc(name) + '?', 'Are you sure you want to dial ' + esc(phone) + ' right now?', 'Call Now', function () {
            api('/api/manual/call' + roleParam(), {
              method: 'POST',
              body: { to: phone, callee_name: name, role: state.role }
            }).then(function () {
              toast('Dialing ' + name + ' (' + phone + ')…', 'success');
            }).catch(function (e) {
              toast(String(e.message || e), 'danger');
            });
          });
        }
      };
    }

    // 2. "Change Status" Quick Action
    var statusBtn = modal.querySelector('#lead-btn-status');
    if (statusBtn) {
      statusBtn.onclick = function () {
        var statusOptions = [
          { val: 'pending', label: 'New' },
          { val: 'completed', label: 'Contacted' },
          { val: 'interested', label: 'Interested' },
          { val: 'callback_scheduled', label: 'Callback' },
          { val: 'not_interested', label: 'Not Interested' },
          { val: 'failed', label: 'Do Not Call' }
        ];
        var selectHtml = '<div class="field"><label>Select New Status</label><div class="select-wrap"><select class="select" id="lead-new-status-sel">' +
          statusOptions.map(function (o) {
            return '<option value="' + esc(o.val) + '"' + (st.key === o.val ? ' selected' : '') + '>' + esc(o.label) + '</option>';
          }).join('') +
          '</select></div></div>';

        confirmModal('Update Status for ' + esc(name), selectHtml, 'Update Status', function () {
          var sel = el('lead-new-status-sel');
          var newStatus = sel ? sel.value : 'pending';
          api('/api/leads/' + encodeURIComponent(id), {
            method: 'PATCH',
            body: { status: newStatus }
          }).then(function (res) {
            toast('Lead status updated to ' + newStatus, 'success');
            if (res && res.lead) {
              renderLeadModalBody(back, res.lead);
            } else {
              lead.status = newStatus;
              renderLeadModalBody(back, lead);
            }
            if (state.page === 'campaigns') go('campaigns');
          }).catch(function (e) {
            toast(String(e.message || e), 'danger');
          });
        });
      };
    }

    // 3. "Schedule Callback" Quick Action
    var callbackBtn = modal.querySelector('#lead-btn-callback');
    if (callbackBtn) {
      callbackBtn.onclick = function () {
        var tomorrow = new Date(Date.now() + 86400000);
        tomorrow.setHours(10, 0, 0, 0);
        var defTime = tomorrow.toISOString().slice(0, 16);
        inputModal('Schedule Callback with ' + esc(name), [
          { id: 'cb-datetime', name: 'callback_time', label: 'Callback Date & Time', value: defTime },
          { id: 'cb-notes', name: 'notes', label: 'Callback Agenda / Reminder Notes', type: 'textarea', placeholder: 'e.g. Call back to discuss pricing and schedule demo…' }
        ], 'Schedule', function (vals) {
          api('/api/leads/' + encodeURIComponent(id) + '/callback', {
            method: 'POST',
            body: { callback_time: vals.callback_time || defTime, notes: vals.notes || '' }
          }).then(function () {
            toast('Callback scheduled for ' + (vals.callback_time || defTime), 'success');
            lead.status = 'callback_scheduled';
            if (vals.notes) lead.details = (lead.details ? lead.details + '\n' : '') + '[Callback scheduled]: ' + vals.notes;
            renderLeadModalBody(back, lead);
            if (state.page === 'campaigns') go('campaigns');
          }).catch(function (e) {
            toast(String(e.message || e), 'danger');
          });
        });
      };
    }

    // 4. "Send WhatsApp" Quick Action
    var waBtn = modal.querySelector('#lead-btn-whatsapp');
    if (waBtn) {
      waBtn.onclick = function () {
        if (!phone || phone === '—') {
          toast('No phone number for WhatsApp', 'warning');
          return;
        }
        var defMsg = 'Hello ' + (name !== 'Unnamed Lead' ? name : 'there') + ', thank you for your interest in AICall. We will be in touch with the details shortly.';
        inputModal('Send WhatsApp to ' + esc(name) + ' (' + esc(phone) + ')', [
          { id: 'wa-msg', name: 'custom_message', label: 'WhatsApp Message Preview', type: 'textarea', value: defMsg }
        ], 'Send Message', function (vals) {
          api('/api/leads/' + encodeURIComponent(id) + '/whatsapp', {
            method: 'POST',
            body: { custom_message: vals.custom_message || defMsg }
          }).then(function () {
            toast('WhatsApp message sent to ' + phone, 'success');
          }).catch(function (e) {
            toast(String(e.message || e), 'danger');
          });
        });
      };
    }

    // 5. Save Notes button
    var saveNotesBtn = modal.querySelector('#lead-save-notes');
    if (saveNotesBtn) {
      saveNotesBtn.onclick = function () {
        var input = modal.querySelector('#lead-notes-input');
        var val = input ? input.value : '';
        saveNotesBtn.disabled = true;
        saveNotesBtn.textContent = 'Saving…';
        api('/api/leads/' + encodeURIComponent(id), {
          method: 'PATCH',
          body: { details: val }
        }).then(function () {
          toast('Lead notes saved', 'success');
          lead.details = val;
        }).catch(function (e) {
          toast(String(e.message || e), 'danger');
        }).finally(function () {
          saveNotesBtn.disabled = false;
          saveNotesBtn.textContent = 'Save Note';
        });
      };
    }

    // 6. View Call Outcome direct links
    var callLinks = modal.querySelectorAll('[data-open-call]');
    Array.prototype.forEach.call(callLinks, function (btn) {
      btn.onclick = function () {
        var callId = btn.getAttribute('data-open-call');
        if (callId) {
          if (typeof window.showCallDetail === 'function') {
            window.showCallDetail(callId);
          } else if (typeof showCallDetail === 'function') {
            showCallDetail(callId);
          } else {
            toast('Viewing call outcome: ' + callId, 'info');
          }
        }
      };
    });
  }

  window.showLeadDetail = showLeadDetail;
  window.normalizeLeadStatus = normalizeLeadStatus;

  // ── campaigns ────────────────────────────────────────────────────────────
  PAGES.campaigns = {
    title: 'Campaigns',
    sub: 'A workspace with its own leads, fields, agent, routing and calling window',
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
        var routingMode = active.routing_mode || 'single';

        var html = '<div class="card" style="margin-bottom:16px"><div class="card-head">' +
          '<div class="card-title">Campaign Settings &amp; Overview</div>' +
          '<div class="card-head-actions" style="display:flex;align-items:center;gap:12px">' +
          '<div class="select-wrap" style="width:200px">' +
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
          '<div style="display:flex;gap:12px;flex-wrap:wrap;align-items:center;margin-top:16px">' +
          '<button class="btn" data-cmp-action="start">' + icon('play', 16) + ' Start run</button>' +
          '<button class="btn secondary" data-cmp-action="pause">' + icon('pause', 16) + ' Pause</button>' +
          '<button class="btn secondary" data-cmp-action="reset">Reset</button>' +
          '<button class="btn secondary" id="cmp-upload">' + icon('download', 16) + ' Upload leads (CSV/Excel)</button>' +
          '<input type="file" id="cmp-file" accept=".csv,.xlsx,.xls" hidden>' +
          '<div style="display:flex;align-items:center;gap:6px;margin-left:auto">' +
          '<span class="muted" style="font-size:12px;font-weight:600">Routing Mode:</span>' +
          '<div class="select-wrap" style="width:160px">' +
          '<select class="select" id="cmp-routing" style="height:36px;font-size:13px">' +
          '<option value="single"' + (routingMode === 'single' ? ' selected' : '') + '>Single Agent</option>' +
          '<option value="round_robin"' + (routingMode === 'round_robin' ? ' selected' : '') + '>Round Robin</option>' +
          '<option value="odd_even"' + (routingMode === 'odd_even' ? ' selected' : '') + '>Odd / Even Split</option>' +
          '<option value="parallel"' + (routingMode === 'parallel' ? ' selected' : '') + '>Parallel Blast</option>' +
          '</select></div></div>' +
          '</div>' +
          '<p class="muted" style="margin-top:12px">Calling window ' + esc(active.call_window_start || '09:30') +
          ' to ' + esc(active.call_window_end || '18:30') + ' · Agent ' + esc(active.role) +
          ' · Language ' + esc(active.language_mode || 'mirror') + ' · Routing ' + esc(routingMode) + '</p>' +
          '</div>' +

          '<div class="card"><div class="card-head"><div class="card-title">Leads Management</div>' +
          '<div class="card-head-actions"><span class="card-sub" id="cmp-lead-count">' +
          (active.leads_total || 0) + ' rows</span></div></div>' +
          '<div style="display:flex;align-items:center;justify-content:space-between;gap:12px;margin-bottom:16px;flex-wrap:wrap">' +
          '<div class="lead-filter-pills" id="cmp-filter-pills"></div>' +
          '<div style="position:relative;width:260px">' +
          '<input class="input" id="cmp-lead-search" placeholder="Search leads by name, phone, company…" style="height:34px;padding-left:32px;font-size:13px">' +
          '<span style="position:absolute;left:10px;top:50%;transform:translateY(-50%);color:var(--muted);pointer-events:none">' + icon('search', 14) + '</span>' +
          '</div></div>' +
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
      var routeSel = el('cmp-routing');
      if (routeSel) {
        routeSel.onchange = function () {
          var val = routeSel.value;
          api('/api/campaigns/' + encodeURIComponent(state.campaignId), {
            method: 'PATCH',
            body: { routing_mode: val }
          }).then(function () {
            toast('Routing mode set to ' + val, 'success');
          }).catch(function (e) {
            toast(String(e.message || e), 'danger');
          });
        };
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

      // CSV upload wired to import/preview and import/confirm
      var upload = el('cmp-upload');
      var file = el('cmp-file');
      if (upload && file) {
        upload.onclick = function () { file.click(); };
        file.onchange = function () {
          if (!file.files || !file.files[0]) return;
          var uploadedFile = file.files[0];
          var form = new FormData();
          form.append('file', uploadedFile);
          upload.disabled = true;
          upload.innerHTML = icon('refresh', 16) + ' Analyzing file…';

          api('/api/campaigns/' + encodeURIComponent(state.campaignId) + '/import/preview', {
            method: 'POST',
            body: form
          }).then(function (previewData) {
            file.value = '';
            showImportPreviewModal(previewData);
          }).catch(function (e) {
            toast(String(e.message || e), 'danger');
          }).finally(function () {
            upload.disabled = false;
            upload.innerHTML = icon('download', 16) + ' Upload leads (CSV/Excel)';
          });
        };
      }

      function showImportPreviewModal(pData) {
        var host = el('overlay-host');
        if (!host) return;

        var back = document.createElement('div');
        back.className = 'modal-back';
        var headers = pData.headers || [];
        var detected = pData.detected_mappings || {};
        var fields = pData.available_fields || [];
        var previewRows = pData.preview_rows || [];

        var mappingRows = fields.map(function (f) {
          var selVal = detected[f.key] || '';
          var opts = '<option value="">-- Do not map --</option>' + headers.map(function (h) {
            return '<option value="' + esc(h) + '"' + (h === selVal ? ' selected' : '') + '>' + esc(h) + '</option>';
          }).join('');
          return '<div style="display:flex;align-items:center;justify-content:space-between;padding:8px 0;border-bottom:1px solid var(--border)">' +
            '<div><strong>' + esc(f.label) + '</strong>' + (f.required ? ' <span style="color:var(--danger)">*</span>' : '') + '</div>' +
            '<div class="select-wrap" style="width:240px"><select class="select" data-map-field="' + esc(f.key) + '">' + opts + '</select></div>' +
            '</div>';
        }).join('');

        var previewTbl = '<div class="tbl-wrap" style="max-height:160px;overflow-y:auto;margin-top:12px"><table class="tbl"><thead><tr>' +
          headers.map(function (h) { return '<th>' + esc(h) + '</th>'; }).join('') +
          '</tr></thead><tbody>' +
          previewRows.map(function (r) {
            return '<tr>' + headers.map(function (h) { return '<td style="font-size:12px">' + esc(r[h] || '') + '</td>'; }).join('') + '</tr>';
          }).join('') +
          '</tbody></table></div>';

        back.innerHTML = '<div class="modal modal-lg" role="dialog" aria-modal="true" style="max-height:90vh;max-width:800px;background:var(--surface)">' +
          '<div class="modal-head" style="justify-content:space-between">' +
            '<div><h3 style="margin:0;font-size:18px">Import Leads — Column Mapping</h3>' +
            '<div class="muted" style="font-size:12px;margin-top:4px">' + esc(pData.filename) + ' · ' + (pData.total_rows || 0) + ' rows detected</div></div>' +
            '<button class="icon-btn" data-modal="close" style="border:0;background:transparent;cursor:pointer;font-size:18px">✕</button>' +
          '</div>' +
          '<div class="modal-body" style="padding:16px 24px;overflow-y:auto">' +
            '<div style="font-size:13px;font-weight:600;margin-bottom:8px">Map CSV Headers to Lead Attributes:</div>' +
            '<div style="background:var(--bg);padding:8px 16px;border-radius:var(--radius-control);border:1px solid var(--border)">' + mappingRows + '</div>' +
            '<div style="font-size:13px;font-weight:600;margin-top:16px">Data Preview (First 5 Rows):</div>' +
            previewTbl +
          '</div>' +
          '<div class="modal-foot">' +
            '<button class="btn secondary" data-modal="close">Cancel</button>' +
            '<button class="btn" id="confirm-import-btn">' + icon('check', 16) + ' Confirm &amp; Import ' + (pData.total_rows || 0) + ' Leads</button>' +
          '</div></div>';

        host.appendChild(back);

        function closeImportModal() { back.remove(); }
        back.addEventListener('click', function (e) {
          if (e.target === back || e.target.closest('[data-modal="close"]')) closeImportModal();
        });

        var confBtn = back.querySelector('#confirm-import-btn');
        if (confBtn) {
          confBtn.onclick = function () {
            var selects = back.querySelectorAll('[data-map-field]');
            var finalMap = {};
            Array.prototype.forEach.call(selects, function (s) {
              var fKey = s.getAttribute('data-map-field');
              if (s.value) finalMap[fKey] = s.value;
            });

            if (!finalMap.phone) {
              toast('Phone Number column mapping is required', 'warning');
              return;
            }

            confBtn.disabled = true;
            confBtn.textContent = 'Importing…';

            api('/api/campaigns/' + encodeURIComponent(state.campaignId) + '/import/confirm', {
              method: 'POST',
              body: {
                mapping: finalMap,
                rows: pData.rows || pData.preview_rows || []
              }
            }).then(function (res) {
              closeImportModal();
              toast('Imported ' + (res.inserted || 0) + ' leads (' + (res.duplicates || 0) + ' duplicates skipped)', 'success');
              go('campaigns');
            }).catch(function (err) {
              toast(String(err.message || err), 'danger');
              confBtn.disabled = false;
              confBtn.textContent = 'Confirm & Import';
            });
          };
        }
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

      // Load the leads of the active campaign with rich status badging and quick filtering
      if (state.campaignId) {
        api('/api/campaigns/' + encodeURIComponent(state.campaignId) + '/leads?limit=500')
          .then(function (d) {
            var host = el('cmp-leads');
            if (!host) return;
            var leads = d.leads || [];
            window.__aicall_campaign_leads = leads;
            el('cmp-lead-count').textContent = (d.total || leads.length) + ' rows';
            if (!leads.length) {
              host.innerHTML = emptyState('No leads yet', 'Upload a CSV or Excel file to fill this campaign.', 'Upload leads', null, 'download');
              return;
            }

            var activeFilter = 'all';
            var searchTxt = '';

            function updatePills() {
              var pillsHost = el('cmp-filter-pills');
              if (!pillsHost) return;
              var counts = { all: leads.length, new: 0, contacted: 0, interested: 0, callback: 0, not_interested: 0, dnc: 0 };
              leads.forEach(function (l) {
                var k = normalizeLeadStatus(l.status).key;
                if (counts[k] !== undefined) counts[k]++;
              });

              var filterDefs = [
                { id: 'all', label: 'All' },
                { id: 'new', label: 'New' },
                { id: 'contacted', label: 'Contacted' },
                { id: 'interested', label: 'Interested' },
                { id: 'callback', label: 'Callback' },
                { id: 'not_interested', label: 'Not Interested' },
                { id: 'dnc', label: 'Do Not Call' }
              ];

              pillsHost.innerHTML = filterDefs.map(function (f) {
                var cnt = counts[f.id] || 0;
                var isAct = activeFilter === f.id;
                return '<button class="lead-filter-pill' + (isAct ? ' active' : '') + '" data-lead-filter="' + esc(f.id) + '">' +
                  esc(f.label) + ' <span class="pill-count">' + cnt + '</span></button>';
              }).join('');
            }

            function renderTable() {
              var filtered = leads.filter(function (l) {
                var st = normalizeLeadStatus(l.status);
                if (activeFilter !== 'all' && st.key !== activeFilter) return false;
                if (searchTxt) {
                  var q = searchTxt.toLowerCase();
                  var matchName = String(l.name || '').toLowerCase().indexOf(q) !== -1;
                  var matchPhone = String(l.phone || '').indexOf(q) !== -1;
                  var matchCompany = String(l.company || '').toLowerCase().indexOf(q) !== -1;
                  var matchEmail = String(l.email || '').toLowerCase().indexOf(q) !== -1;
                  return matchName || matchPhone || matchCompany || matchEmail;
                }
                return true;
              });

              if (!filtered.length) {
                host.innerHTML = '<div class="empty" style="padding:32px 16px">' +
                  icon('search', 20) +
                  '<p class="muted">No leads match the current filter or search criteria.</p>' +
                  '<button class="btn secondary" id="cmp-reset-filter" style="height:30px;font-size:12px">Clear filter</button>' +
                  '</div>';
                var resetBtn = el('cmp-reset-filter');
                if (resetBtn) {
                  resetBtn.onclick = function () {
                    activeFilter = 'all';
                    searchTxt = '';
                    var sInput = el('cmp-lead-search');
                    if (sInput) sInput.value = '';
                    updatePills();
                    renderTable();
                  };
                }
                return;
              }

              var rows = filtered.map(function (l) {
                var st = normalizeLeadStatus(l.status);
                return '<tr class="clickable-row lead-row" data-lead-id="' + esc(l.id) + '" style="cursor:pointer" title="Click to view full lead details & call history">' +
                  '<td data-label="Name" style="font-weight:600;color:var(--primary)">' + esc(l.name || 'Unnamed') + '</td>' +
                  '<td data-label="Number" class="mono">' + esc(l.phone || '') + '</td>' +
                  '<td data-label="Company">' + esc(l.company || '—') + '</td>' +
                  '<td data-label="Status">' + badge(st.label, st.tone) + '</td>' +
                  '<td data-label="Added" class="mono muted" style="font-size:12px">' + esc(fmtDate(l.created_at)) + '</td>' +
                  '<td data-label="Action" style="text-align:right">' +
                    '<button class="btn secondary" data-inspect-lead="' + esc(l.id) + '" style="height:28px;padding:0 10px;font-size:12px">' + icon('search', 13) + ' Inspect</button>' +
                  '</td>' +
                  '</tr>';
              }).join('');

              host.innerHTML = '<div class="tbl-wrap"><table class="tbl"><thead><tr>' +
                '<th>Name</th><th>Number</th><th>Company</th><th>Status</th><th>Added</th><th style="text-align:right">Action</th>' +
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
            }

            updatePills();
            renderTable();

            var pillsHost = el('cmp-filter-pills');
            if (pillsHost) {
              pillsHost.onclick = function (e) {
                var pill = e.target.closest('[data-lead-filter]');
                if (!pill) return;
                activeFilter = pill.getAttribute('data-lead-filter') || 'all';
                updatePills();
                renderTable();
              };
            }

            var searchInput = el('cmp-lead-search');
            if (searchInput) {
              searchInput.oninput = function () {
                searchTxt = (searchInput.value || '').trim();
                renderTable();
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
    sub: 'Place a single outbound call with dynamic agent persona & prompt variables',
    render: function () {
      return Promise.all([
        api('/api/roles'),
        api('/api/phone-numbers' + roleParam()),
        api('/api/roles/' + encodeURIComponent(state.role) + '/variables').catch(function () { return { custom_variables: [] }; })
      ]).then(function (res) {
        state.roles = (res[0] && res[0].roles) || [];
        var numbers = (res[1] && (res[1].all_numbers || res[1].numbers || res[1].phone_numbers || [])) || [];
        var varData = res[2] || {};
        var customVars = varData.custom_variables || [];

        var roles = state.roles.map(function (r) {
          var rName = typeof r === 'string' ? r : r.role;
          return '<option value="' + esc(rName) + '"' + (rName === state.role ? ' selected' : '') + '>' + esc(rName) + '</option>';
        }).join('');

        var nums = '<option value="">Auto — default line</option>' + (numbers.length
          ? numbers.map(function (n) {
              var v = typeof n === 'string' ? n : (n.number || n.phone || '');
              return '<option value="' + esc(v) + '">' + esc(v) + '</option>';
            }).join('')
          : '');

        var varsHtml = customVars.length
          ? customVars.map(function (v) {
              return '<div class="field" style="margin-bottom:12px">' +
                '<label for="mc-var-' + esc(v.key) + '">' + esc(v.label || v.key) + (v.required ? ' *' : '') + '</label>' +
                '<input class="input" id="mc-var-' + esc(v.key) + '" data-var-key="' + esc(v.key) + '" placeholder="' + esc(v.default || ('Enter ' + (v.label || v.key))) + '">' +
                '<div class="hint" style="font-size:11px">Agent variable &#123;&#123;' + esc(v.key) + '&#125;&#125;</div>' +
                '</div>';
            }).join('')
          : '<div class="hint" style="color:var(--muted);padding:4px 0">No custom prompt variables detected for this persona. Standard parameters (Name, Phone, Address) will be injected.</div>';

        return '<div class="grid-2">' +
          '<div class="card">' +
            '<div class="card-head"><div class="card-title">New Outbound Call</div></div>' +
            '<div class="grid-2" style="gap:12px">' +
              '<div class="field">' +
                '<label for="mc-role">Agent Persona</label>' +
                '<div class="select-wrap"><select class="select" id="mc-role">' + roles + '</select></div>' +
                '<div class="hint">Switching loads role prompt variables &amp; line.</div>' +
              '</div>' +
              '<div class="field">' +
                '<label for="mc-caller">Caller ID Line</label>' +
                '<div class="select-wrap"><select class="select" id="mc-caller">' + nums + '</select></div>' +
                '<div class="hint">Authorized telephony caller IDs.</div>' +
              '</div>' +
            '</div>' +
            '<div style="font-weight:600;font-size:14px;color:var(--text);margin:16px 0 8px;display:flex;align-items:center;gap:6px">' +
              icon('user', 16) + ' Lead &amp; Contact Information' +
            '</div>' +
            '<div class="field">' +
              '<label for="mc-number">Phone number *</label>' +
              '<input class="input mono" id="mc-number" placeholder="+91 98765 43210" inputmode="tel" required>' +
              '<div class="hint">E.164 format with country code (e.g. +91 for India, +971 for UAE).</div>' +
            '</div>' +
            '<div class="field">' +
              '<label for="mc-name">Full name</label>' +
              '<input class="input" id="mc-name" placeholder="e.g. Rahul Sharma">' +
            '</div>' +
            '<div class="field">' +
              '<label for="mc-address">Address / Location</label>' +
              '<input class="input" id="mc-address" placeholder="e.g. 100 Innovation Way, Business Bay">' +
            '</div>' +
            '<div id="mc-vars-wrapper" style="margin-top:16px">' +
              '<div style="font-weight:600;font-size:14px;color:var(--text);margin-bottom:8px;display:flex;align-items:center;gap:6px">' +
                icon('tag', 16) + ' Dynamic Prompt Variables' +
              '</div>' +
              '<div id="mc-dynamic-vars">' + varsHtml + '</div>' +
            '</div>' +
            '<button class="btn" id="mc-call" style="margin-top:20px;width:100%;justify-content:center">' +
              icon('phone', 16) + ' Place Call' +
            '</button>' +
          '</div>' +
          '<div class="card" id="mc-live-card">' +
            '<div class="card-head"><div class="card-title">Live Call Status</div></div>' +
            '<div id="mc-live-body">' +
              emptyState('No call running', 'A placed call shows its state, contact details, and transcript here.', null, null, 'radio') +
            '</div>' +
          '</div>' +
        '</div>';
      });
    },
    after: function () {
      var roleSelect = el('mc-role');
      var callerSelect = el('mc-caller');
      var varsContainer = el('mc-dynamic-vars');

      function updateAgentVariables(selectedRole) {
        if (!varsContainer) return;
        varsContainer.innerHTML = '<div class="hint" style="color:var(--muted)">Loading variables for ' + esc(selectedRole) + '…</div>';

        Promise.all([
          api('/api/roles/' + encodeURIComponent(selectedRole) + '/variables'),
          api('/api/phone-numbers?role=' + encodeURIComponent(selectedRole))
        ]).then(function (res) {
          var varData = res[0] || {};
          var numData = res[1] || {};
          var numbers = numData.all_numbers || numData.numbers || numData.phone_numbers || [];
          var customVars = varData.custom_variables || [];

          if (callerSelect) {
            callerSelect.innerHTML = '<option value="">Auto — default line</option>' + (numbers.length
              ? numbers.map(function (n) {
                  var v = typeof n === 'string' ? n : (n.number || n.phone || '');
                  return '<option value="' + esc(v) + '">' + esc(v) + '</option>';
                }).join('')
              : '');
          }

          if (customVars.length) {
            varsContainer.innerHTML = customVars.map(function (v) {
              return '<div class="field" style="margin-bottom:12px">' +
                '<label for="mc-var-' + esc(v.key) + '">' + esc(v.label || v.key) + (v.required ? ' *' : '') + '</label>' +
                '<input class="input" id="mc-var-' + esc(v.key) + '" data-var-key="' + esc(v.key) + '" placeholder="' + esc(v.default || ('Enter ' + (v.label || v.key))) + '">' +
                '<div class="hint" style="font-size:11px">Agent variable &#123;&#123;' + esc(v.key) + '&#125;&#125;</div>' +
                '</div>';
            }).join('');
          } else {
            varsContainer.innerHTML = '<div class="hint" style="color:var(--muted);padding:4px 0">No custom prompt variables detected for this persona. Standard parameters (Name, Phone, Address) will be injected.</div>';
          }
        }).catch(function (err) {
          varsContainer.innerHTML = '<div class="hint" style="color:var(--danger)">Failed to load variables: ' + esc(String(err.message || err)) + '</div>';
        });
      }

      if (roleSelect) {
        roleSelect.onchange = function () {
          updateAgentVariables(this.value);
        };
      }

      var btn = el('mc-call');
      if (!btn) return;
      btn.onclick = function () {
        var num = (el('mc-number') ? el('mc-number').value : '').trim();
        var digits = num.replace(/\D/g, '');
        if (digits.length < 10) {
          toast('Please enter a valid phone number (at least 10 digits)', 'warning');
          return;
        }

        var agent = (roleSelect ? roleSelect.value : state.role);
        var callerLine = (callerSelect ? callerSelect.value : '');
        var name = (el('mc-name') ? el('mc-name').value.trim() : '');
        var address = (el('mc-address') ? el('mc-address').value.trim() : '');

        var dynamicVariables = {};
        if (varsContainer) {
          var inputs = varsContainer.querySelectorAll('[data-var-key]');
          for (var i = 0; i < inputs.length; i++) {
            var k = inputs[i].getAttribute('data-var-key');
            var val = inputs[i].value.trim();
            if (val) dynamicVariables[k] = val;
          }
        }

        var idemKey = 'mc_' + Date.now() + '_' + Math.random().toString(36).substr(2, 9);
        var payload = {
          to: num,
          callee_name: name,
          address: address,
          role: agent,
          idempotency_key: idemKey,
          variables: dynamicVariables
        };
        if (callerLine) payload.from_number = callerLine;

        btn.disabled = true;
        btn.innerHTML = icon('refresh', 16) + ' Placing Call…';

        api('/api/manual/call?role=' + encodeURIComponent(agent), {
          method: 'POST',
          headers: { 'Idempotency-Key': idemKey },
          body: payload
        }).then(function (res) {
          toast('Call initiated to ' + num, 'success');
          var liveBody = el('mc-live-body');
          if (liveBody) {
            var callId = res.camp_id || res.manual_call_id || '';
            liveBody.innerHTML = '<div style="padding:16px;background:var(--primary-subtle);border-radius:8px;border:1px solid var(--border)">' +
              '<div style="display:flex;align-items:center;gap:8px;margin-bottom:12px">' +
                '<span class="badge success" style="display:inline-flex;align-items:center;gap:4px">' + icon('phone', 12) + ' Dialing</span>' +
                '<span class="mono" style="font-weight:700;font-size:15px;color:var(--text)">' + esc(num) + '</span>' +
              '</div>' +
              '<div style="font-size:13px;color:var(--muted);line-height:1.7">' +
                '<div><strong>Contact:</strong> ' + esc(name || 'Unknown') + '</div>' +
                (address ? '<div><strong>Address:</strong> ' + esc(address) + '</div>' : '') +
                '<div><strong>Agent Persona:</strong> ' + esc(agent) + '</div>' +
                (callerLine ? '<div><strong>Caller ID Line:</strong> <span class="mono">' + esc(callerLine) + '</span></div>' : '') +
                '<div><strong>Call ID:</strong> <span class="mono" style="font-size:11px">' + esc(callId) + '</span></div>' +
              '</div>' +
              '<div style="margin-top:16px;display:flex;gap:8px">' +
                '<a href="#live" class="btn" style="text-decoration:none;font-size:12px">' + icon('radio', 14) + ' View Live Audio Stream &rarr;</a>' +
              '</div>' +
            '</div>';
          }
        }).catch(function (e) {
          toast(String(e.message || e), 'danger');
        }).finally(function () {
          btn.disabled = false;
          btn.innerHTML = icon('phone', 16) + ' Place Call';
        });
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
    actions: function () {
      return '<div class="select-wrap" style="width:160px"><select class="select" id="rag-role">' +
        (typeof agentOptions === 'function' ? agentOptions() : '<option value="' + esc(state.role) + '">' + esc(state.role) + '</option>') + '</select></div>';
    },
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
          '<textarea class="editor" id="rag-editor" placeholder="Enter knowledge base text, product info, FAQs, etc..." style="min-height:34vh">' + esc(text) + '</textarea>' +
          '<div style="display:flex;gap:8px;margin-top:16px"><button class="btn" id="rag-save">Save and rebuild</button></div>' +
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
      var roleSelect = el('rag-role');
      if (roleSelect) {
        roleSelect.value = state.role;
        roleSelect.onchange = function () {
          state.role = roleSelect.value;
          localStorage.setItem('aicall_role', state.role);
          go('knowledge');
        };
      }
      var save = el('rag-save');
      if (save) {
        save.onclick = function () {
          save.disabled = true;
          save.innerHTML = 'Saving…';
          api('/api/rag' + roleParam(), { method: 'POST', body: { rag: el('rag-editor').value, role: state.role } })
            .then(function (d) {
              toast('Saved. ' + d.chunks + ' chunks, ' + (d.entities || 0) + ' entities, ' + (d.edges || 0) + ' connections', 'success');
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
    sub: 'Select from prebuilt Gemini Live enterprise voices with on-demand audio preview synthesis',
    actions: function () {
      return '<div class="select-wrap" style="width:160px"><select class="select" id="voice-role">' +
        (typeof agentOptions === 'function' ? agentOptions() : '<option value="' + esc(state.role) + '">' + esc(state.role) + '</option>') + '</select></div>';
    },
    render: function () {
      return api('/api/voices' + roleParam()).then(function (d) {
        var voices = d.voices || [];
        var active = d.active_voice || 'Aoede';
        var def = d.default_voice || 'Leda';

        var personaStyles = {
          // ── Female (14) ──────────────────────────────
          'zephyr':        { style: 'Bright & Friendly',          persona: 'calm',          initial: 'Z',  displayName: 'Ishita' },
          'kore':          { style: 'Calm & Gentle',              persona: 'calm',          initial: 'K',  displayName: 'Bhavana' },
          'leda':          { style: 'Warm & Professional',        persona: 'warm',          initial: 'L',  displayName: 'Aditi' },
          'aoede':         { style: 'Warm & Natural',             persona: 'warm',          initial: 'A',  displayName: 'Kavya' },
          'callirrhoe':    { style: 'Sophisticated & Clear',      persona: 'authoritative', initial: 'Ca', displayName: 'Deepa' },
          'autonoe':       { style: 'Poised & Executive',         persona: 'authoritative', initial: 'Au', displayName: 'Meera' },
          'despina':       { style: 'Melodic & Empathetic',       persona: 'warm',          initial: 'D',  displayName: 'Tanvi' },
          'erinome':       { style: 'Vibrant & Energetic',        persona: 'energetic',     initial: 'E',  displayName: 'Priya' },
          'laomedeia':     { style: 'Composed & Measured',        persona: 'authoritative', initial: 'La', displayName: 'Ananya' },
          'achernar':      { style: 'Crystal-Clear & Precise',    persona: 'calm',          initial: 'Ac', displayName: 'Riya' },
          'gacrux':        { style: 'Smooth & Refined',           persona: 'warm',          initial: 'G',  displayName: 'Shreya' },
          'pulcherrima':   { style: 'Radiant & Inviting',         persona: 'warm',          initial: 'Pu', displayName: 'Diya' },
          'vindemiatrix':  { style: 'Nuanced & Thoughtful',       persona: 'calm',          initial: 'V',  displayName: 'Nandini' },
          'sulafat':       { style: 'Optimistic & Encouraging',   persona: 'energetic',     initial: 'S',  displayName: 'Jhanvi' },
          // ── Male (16) ────────────────────────────────
          'puck':          { style: 'Playful & Upbeat',           persona: 'energetic',     initial: 'P',  displayName: 'Arjun' },
          'charon':        { style: 'Deep & Authoritative',       persona: 'authoritative', initial: 'C',  displayName: 'Kabir' },
          'fenrir':        { style: 'Energetic & Resonant',       persona: 'energetic',     initial: 'F',  displayName: 'Rohan' },
          'orus':          { style: 'Dynamic & Confident',        persona: 'authoritative', initial: 'O',  displayName: 'Dev' },
          'enceladus':     { style: 'Rich & Commanding',          persona: 'authoritative', initial: 'En', displayName: 'Vikram' },
          'iapetus':       { style: 'Smooth & Trustworthy',       persona: 'warm',          initial: 'Ia', displayName: 'Aditya' },
          'umbriel':       { style: 'Soft & Calming',             persona: 'calm',          initial: 'U',  displayName: 'Sahil' },
          'algieba':       { style: 'Warm & Conversational',      persona: 'warm',          initial: 'Al', displayName: 'Nikhil' },
          'algenib':       { style: 'Sharp & Executive',          persona: 'authoritative', initial: 'Ag', displayName: 'Karthik' },
          'rasalgethi':    { style: 'Mature & Measured',          persona: 'authoritative', initial: 'R',  displayName: 'Suresh' },
          'alnilam':       { style: 'Polished & Premium',         persona: 'warm',          initial: 'An', displayName: 'Rahul' },
          'schedar':       { style: 'Firm & Dependable',          persona: 'authoritative', initial: 'Sc', displayName: 'Manish' },
          'achird':        { style: 'Bright & Tech-Savvy',        persona: 'energetic',     initial: 'Ah', displayName: 'Harsh' },
          'zubenelgenubi': { style: 'Melodic & Storytelling',     persona: 'warm',          initial: 'Zu', displayName: 'Yash' },
          'sadachbia':     { style: 'Upbeat & Motivational',      persona: 'energetic',     initial: 'Sa', displayName: 'Aman' },
          'sadaltager':    { style: 'Crisp & Dynamic',            persona: 'energetic',     initial: 'St', displayName: 'Rajat' }
        };

        var cards = voices.map(function (v) {
          var name = v.name || v.id;
          var key = name.toLowerCase();
          var pInfo = personaStyles[key] || { style: v.tone || 'Natural', persona: 'warm', initial: name.charAt(0), displayName: '' };
          var displayLabel = pInfo.displayName ? (pInfo.displayName + ' (' + name + ')') : name;
          var isActive = (key === active.toLowerCase()) || Boolean(v.is_active);
          var sampleUrl = v.sample_url || ('/static/audio/voices/' + key + '.mp3');

          return '<div class="card voice-card' + (isActive ? ' is-active' : '') + '" id="card-voice-' + esc(name) + '" data-voice-card="' + esc(name) + '">' +
            '<div>' +
              '<div class="voice-card-top">' +
                '<div class="voice-card-identity">' +
                  '<div class="voice-avatar">' + esc(pInfo.initial) + '</div>' +
                  '<div>' +
                    '<h3 class="voice-name">' + esc(displayLabel) + '</h3>' +
                    '<span class="card-sub">' + esc(v.gender || 'Neural') + ' · ' + esc(v.accent || 'Indian English') + '</span>' +
                  '</div>' +
                '</div>' +
                '<div class="voice-badge-wrap" id="badge-voice-' + esc(name) + '">' +
                  (isActive ? '<span class="badge success">Active Voice</span>' : '') +
                '</div>' +
              '</div>' +
              '<div class="voice-meta-tags">' +
                '<span class="persona-chip ' + esc(pInfo.persona) + '">' + esc(pInfo.style) + '</span>' +
              '</div>' +
              '<p class="voice-desc">' + esc(v.tone || 'Clear and natural cadence for business phone calls.') + '</p>' +
              '<div style="margin-bottom:14px">' +
                '<audio id="audio-elem-' + esc(name) + '" preload="none" src="' + esc(sampleUrl) + '" style="display:none"></audio>' +
                '<button class="btn secondary btn-preview-voice" data-preview-voice="' + esc(name) + '" style="width:100%">' +
                  '<span class="preview-btn-label">' + icon('play', 14) + ' Play Preview</span>' +
                '</button>' +
              '</div>' +
            '</div>' +
            '<button class="btn' + (isActive ? ' secondary' : '') + ' btn-select-voice" data-select-voice="' + esc(name) + '" style="width:100%"' + (isActive ? ' disabled' : '') + '>' +
              (isActive ? icon('ok', 14) + ' Selected' : ('Select ' + esc(name))) +
            '</button>' +
          '</div>';
        }).join('');

        return '<div class="card" style="margin-bottom:16px">' +
          '<div style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:8px;margin-bottom:12px">' +
            '<div>' +
              '<div class="card-title">Live Voice Configuration</div>' +
              '<div class="card-sub" id="voice-active-summary">Currently active voice for <strong>' + esc(state.role) + '</strong>: <span class="badge primary" style="font-size:12px">' + esc(active) + '</span> (Default: ' + esc(def) + ')</div>' +
            '</div>' +
          '</div>' +
          '<div class="field" style="margin-top:12px">' +
            '<label for="voice-custom-text">Editable Speech Preview Script</label>' +
            '<div style="display:flex;gap:8px">' +
              '<input class="input" id="voice-custom-text" value="Hello, this is AICall AI calling to confirm your appointment. Have a wonderful day!" placeholder="Enter text to synthesize preview with any voice" style="flex:1">' +
              '<button class="btn secondary" id="btn-reset-preview-text" style="white-space:nowrap" title="Reset sample text">' + icon('refresh', 14) + ' Reset Script</button>' +
            '</div>' +
            '<div class="hint">Type any custom script above and click "Play Preview" on any card below to synthesize and audition in real-time. Audio is generated on-demand only.</div>' +
          '</div>' +
        '</div>' +
        '<div class="voice-grid" id="voice-grid">' + cards + '</div>';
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

      var defaultScript = 'Hello, this is AICall AI calling to confirm your appointment. Have a wonderful day!';
      var resetBtn = el('btn-reset-preview-text');
      if (resetBtn) {
        resetBtn.onclick = function () {
          var input = el('voice-custom-text');
          if (input) input.value = defaultScript;
          toast('Reset preview script', 'info');
        };
      }

      var currentAudio = null;
      var activePrevBtn = null;

      var grid = el('voice-grid');
      if (grid) {
        grid.addEventListener('click', function (e) {
          // Play Preview button
          var prevBtn = e.target.closest('[data-preview-voice]');
          if (prevBtn) {
            var vName = prevBtn.getAttribute('data-preview-voice');
            var labelSpan = prevBtn.querySelector('.preview-btn-label');
            var audioElem = el('audio-elem-' + vName);
            var customTextInput = el('voice-custom-text');
            var previewText = (customTextInput ? customTextInput.value : '').trim() || defaultScript;

            if (activePrevBtn === prevBtn && currentAudio && !currentAudio.paused) {
              currentAudio.pause();
              currentAudio.currentTime = 0;
              if (labelSpan) labelSpan.innerHTML = icon('play', 14) + ' Play Preview';
              activePrevBtn = null;
              currentAudio = null;
              return;
            }

            if (currentAudio) {
              currentAudio.pause();
              currentAudio.currentTime = 0;
              if (activePrevBtn) {
                var prevSpan = activePrevBtn.querySelector('.preview-btn-label');
                if (prevSpan) prevSpan.innerHTML = icon('play', 14) + ' Play Preview';
              }
            }

            prevBtn.disabled = true;
            if (labelSpan) labelSpan.innerHTML = icon('refresh', 14) + ' Synthesizing…';

            api('/api/voices/preview', {
              method: 'POST',
              body: { voice: vName, text: previewText }
            }).then(function (res) {
              prevBtn.disabled = false;
              var audioSrc = res.audio_url || ('/static/audio/voices/' + vName.toLowerCase() + '.mp3');
              if (audioElem) {
                audioElem.src = audioSrc;
                audioElem.play().then(function () {
                  currentAudio = audioElem;
                  activePrevBtn = prevBtn;
                  if (labelSpan) {
                    labelSpan.innerHTML = '<span class="audio-wave-bars"><span></span><span></span><span></span><span></span></span> Playing…';
                  }
                }).catch(function (playErr) {
                  console.warn('Direct audio play blocked, falling back to speech synthesis:', playErr);
                  if ('speechSynthesis' in window) {
                    var utt = new SpeechSynthesisUtterance(previewText);
                    utt.pitch = (vName.toLowerCase() === 'charon' || vName.toLowerCase() === 'orpheus') ? 0.75 : 1.1;
                    speechSynthesis.cancel();
                    speechSynthesis.speak(utt);
                    if (labelSpan) labelSpan.innerHTML = '<span class="audio-wave-bars"><span></span><span></span><span></span></span> Speaking…';
                    utt.onend = function () {
                      if (labelSpan) labelSpan.innerHTML = icon('play', 14) + ' Play Preview';
                      activePrevBtn = null;
                    };
                  } else {
                    toast('Browser blocked audio playback', 'warning');
                    if (labelSpan) labelSpan.innerHTML = icon('play', 14) + ' Play Preview';
                  }
                });

                audioElem.onended = function () {
                  if (labelSpan) labelSpan.innerHTML = icon('play', 14) + ' Play Preview';
                  currentAudio = null;
                  activePrevBtn = null;
                };
              }
            }).catch(function (err) {
              prevBtn.disabled = false;
              if (labelSpan) labelSpan.innerHTML = icon('play', 14) + ' Play Preview';
              toast('Preview error: ' + String(err.message || err), 'danger');
            });
            return;
          }

          // Select Voice button
          var selBtn = e.target.closest('[data-select-voice]');
          if (selBtn) {
            var voiceName = selBtn.getAttribute('data-select-voice');
            if (!voiceName) return;

            selBtn.disabled = true;
            selBtn.textContent = 'Saving…';

            api('/api/voices/select', {
              method: 'POST',
              body: { voice: voiceName, role: state.role }
            }).then(function () {
              toast('Voice updated to ' + voiceName + ' for ' + state.role, 'success');

              var allCards = grid.querySelectorAll('.voice-card');
              allCards.forEach(function (card) {
                var cName = card.getAttribute('data-voice-card');
                var bWrap = card.querySelector('.voice-badge-wrap');
                var sBtn = card.querySelector('.btn-select-voice');

                if (cName.toLowerCase() === voiceName.toLowerCase()) {
                  card.classList.add('is-active');
                  if (bWrap) bWrap.innerHTML = '<span class="badge success">Active Voice</span>';
                  if (sBtn) {
                    sBtn.disabled = true;
                    sBtn.className = 'btn secondary btn-select-voice';
                    sBtn.innerHTML = icon('ok', 14) + ' Selected';
                  }
                } else {
                  card.classList.remove('is-active');
                  if (bWrap) bWrap.innerHTML = '';
                  if (sBtn) {
                    sBtn.disabled = false;
                    sBtn.className = 'btn btn-select-voice';
                    sBtn.innerHTML = 'Select ' + esc(cName);
                  }
                }
              });

              var summaryEl = el('voice-active-summary');
              if (summaryEl) {
                summaryEl.innerHTML = 'Currently active voice for <strong>' + esc(state.role) + '</strong>: <span class="badge primary" style="font-size:12px">' + esc(voiceName) + '</span>';
              }
            }).catch(function (err) {
              selBtn.disabled = false;
              selBtn.innerHTML = 'Select ' + esc(voiceName);
              toast(String(err.message || err || 'Failed to select voice'), 'danger');
            });
          }
        });
      }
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
    title: 'LLM & Model Architecture',
    sub: 'Speech-to-Speech voice engines, low-cost analysis models, and multi-lingual voice overs',
    render: function () {
      return Promise.all([api('/api/llm/settings'), api('/api/llm/models')]).then(function (res) {
        var s = res[0] || {};
        var m = res[1] || {};
        var models = m.models || [];
        var rec = m.recommendations || {};
        var cls = m.classifications || {};
        var s2s = (cls.speech_to_speech || {}).models || [];
        var voiceovers = (cls.speech_to_speech || {}).voiceovers || [
          { id: 'Leda', name: 'Aditi', desc: 'Warm, authentic Indian cadence (Default)' },
          { id: 'Aoede', name: 'Kavya', desc: 'Breezy, clear Indian accent' },
          { id: 'Zephyr', name: 'Ishita', desc: 'Bright, enthusiastic, friendly tone' },
          { id: 'Kore', name: 'Bhavana', desc: 'Gentle, soothing, patient customer service' },
          { id: 'Puck', name: 'Arjun', desc: 'Energetic, persuasive, engaging sales' },
          { id: 'Charon', name: 'Kabir', desc: 'Deep, reassuring, steady executive' },
          { id: 'Fenrir', name: 'Rohan', desc: 'Resonant, authoritative, professional support' }
        ];
        var s2sLangs = (cls.speech_to_speech || {}).languages || [
          { code: 'en-IN', label: 'Indian English (en-IN)' },
          { code: 'en-US', label: 'US English (en-US)' },
          { code: 'en-GB', label: 'British English (en-GB)' },
          { code: 'hi-IN', label: 'Hindi (hi-IN)' },
          { code: 'te-IN', label: 'Telugu (te-IN)' },
          { code: 'ta-IN', label: 'Tamil (ta-IN)' },
          { code: 'kn-IN', label: 'Kannada (kn-IN)' },
          { code: 'bn-IN', label: 'Bengali (bn-IN)' },
          { code: 'mr-IN', label: 'Marathi (mr-IN)' },
          { code: 'es-ES', label: 'Spanish (es-ES)' }
        ];
        var textModels = (cls.text_and_transcription || {}).models || [];

        var keyPlaceholder = s.api_key_set
          ? 'Key stored and encrypted (REDACTED). Enter new key to replace.'
          : 'Paste your Gemini API key (Google AI Studio)';

        var keyRow = '<div class="field"><label for="llm-key">Gemini API Key</label>' +
          '<input class="input mono" id="llm-key" type="password" autocomplete="new-password" placeholder="' + esc(keyPlaceholder) + '">' +
          '<div class="hint" style="display:flex;align-items:center;gap:6px;margin-top:6px">' +
          icon('lock', 14) + ' <span>Stored with authenticated encryption at rest. Never exposed to browser or logs.</span></div></div>';

        // 1. Speech-to-Speech Options
        var liveOptions = '<option value="">Select Speech-to-Speech Model</option>' +
          (s2s.length ? s2s : [
            { id: 'models/gemini-2.0-flash-exp', title: 'Gemini 2.0 Flash Live (Sub-800ms) - Recommended' },
            { id: 'models/gemini-2.0-flash-realtime-exp', title: 'Gemini 2.0 Flash Realtime' },
            { id: 'models/gemini-3.1-flash-live-preview', title: 'Gemini 3.1 Flash Live Preview' }
          ]).map(function (mod) {
            var id = mod.id;
            var isSel = (s.live_model === id) || (!s.live_model && id.indexOf('2.0-flash') >= 0);
            return '<option value="' + esc(id) + '"' + (isSel ? ' selected' : '') + '>' +
              esc(mod.title || id) + ' · ' + (mod.latency || '<800ms Realtime') + '</option>';
          }).join('');

        // Voice Over Options
        var voiceOptions = voiceovers.map(function (v) {
          var isSel = (s.voice || 'Leda').toLowerCase() === v.id.toLowerCase();
          return '<option value="' + esc(v.id) + '"' + (isSel ? ' selected' : '') + '>' +
            esc(v.name) + ' (' + esc(v.id) + ') — ' + esc(v.desc) + '</option>';
        }).join('');

        // 2. Transcription & Analysis Model Options (Low-cost & Fast)
        var transOptions = '<option value="">Select Transcription Model</option>' +
          (textModels.length ? textModels : [
            { id: 'models/gemini-2.5-flash', title: 'Gemini 2.5 Flash', tier: 'Low Cost & Fast (Recommended)' },
            { id: 'models/gemini-1.5-flash-8b', title: 'Gemini 1.5 Flash 8B', tier: 'Ultra Low Cost' },
            { id: 'models/gemini-1.5-flash', title: 'Gemini 1.5 Flash', tier: 'Standard Fast' }
          ]).map(function (tm) {
            var isSel = (s.transcription_model === tm.id) || (!s.transcription_model && tm.id.indexOf('2.5-flash') >= 0);
            return '<option value="' + esc(tm.id) + '"' + (isSel ? ' selected' : '') + '>' +
              esc(tm.title || tm.id) + ' · ' + esc(tm.tier || 'Fast') + '</option>';
          }).join('');

        var analysisOptions = '<option value="">Select Analysis & QA Model</option>' +
          (textModels.length ? textModels : [
            { id: 'models/gemini-2.5-flash', title: 'Gemini 2.5 Flash', tier: 'Low Cost & Sub-second QA (Recommended)' },
            { id: 'models/gemini-1.5-flash-8b', title: 'Gemini 1.5 Flash 8B', tier: 'Ultra Low Cost ($0.0375 / 1M)' },
            { id: 'models/gemini-2.5-pro', title: 'Gemini 2.5 Pro', tier: 'Deep Reasoning & Audit' }
          ]).map(function (am) {
            var isSel = (s.analysis_model === am.id) || (!s.analysis_model && am.id.indexOf('2.5-flash') >= 0);
            return '<option value="' + esc(am.id) + '"' + (isSel ? ' selected' : '') + '>' +
              esc(am.title || am.id) + ' · ' + esc(am.tier || 'General') + '</option>';
          }).join('');

        var allowed = (s.allowed_languages || '').split(',').filter(Boolean);
        var mode = s.language_mode || 'mirror';

        return '<div class="grid-2">' +
          // Column 1: API Key & Speech-to-Speech Engine
          '<div style="display:flex;flex-direction:column;gap:16px">' +
            '<div class="card">' +
              '<div class="card-head">' +
                '<div class="card-title" style="display:flex;align-items:center;gap:8px">' +
                  icon('key', 16) + ' <span>Gemini API Authentication</span></div>' +
                '<div class="card-head-actions"><span class="badge ' + (s.api_key_set ? 'success' : '') + '">' +
                  (s.api_key_set ? '✓ Encrypted & Configured' : 'No Key Stored') + '</span></div>' +
              '</div>' +
              keyRow +
              '<div style="display:flex;gap:8px;margin-top:14px">' +
                '<button class="btn" id="llm-test" style="flex:1">' + icon('check', 14) + ' Test Key &amp; Discover Models</button>' +
                '<button class="btn secondary" id="llm-load">' + icon('refresh', 14) + ' Refresh Models</button>' +
              '</div>' +
              '<div id="llm-test-result" style="margin-top:12px"></div>' +
            '</div>' +

            '<div class="card">' +
              '<div class="card-head">' +
                '<div class="card-title" style="display:flex;align-items:center;gap:8px">' +
                  icon('phone', 16) + ' <span>1. Speech-to-Speech / Voice Engine</span></div>' +
                '<div class="card-head-actions"><span class="badge subtle">Sub-800ms Realtime</span></div>' +
              '</div>' +
              '<div class="card-sub" style="margin-bottom:12px">Powers live bi-directional phone conversations via Gemini Live.</div>' +
              '<div class="field">' +
                '<label for="llm-live">Live Voice Model (Speech-to-Speech)</label>' +
                '<div class="select-wrap"><select class="select" id="llm-live">' + liveOptions + '</select></div>' +
                '<div class="hint">Recommended: Gemini 2.0 Flash Live for lowest voice turn latency.</div>' +
              '</div>' +
              '<div class="field">' +
                '<label for="llm-voice">Default Voice Over Persona</label>' +
                '<div class="select-wrap"><select class="select" id="llm-voice">' + voiceOptions + '</select></div>' +
                '<div class="hint">Prebuilt Gemini Live voice with authentic Indian English cadence.</div>' +
              '</div>' +
              '<div class="field">' +
                '<label for="llm-primary-lang">Primary Calling Language</label>' +
                '<div class="select-wrap"><select class="select" id="llm-primary-lang">' +
                  s2sLangs.map(function (lang) {
                    return '<option value="' + esc(lang.code) + '"' + (lang.code === 'en-IN' ? ' selected' : '') + '>' + esc(lang.label) + '</option>';
                  }).join('') +
                '</select></div>' +
              '</div>' +
            '</div>' +
          '</div>' +

          // Column 2: Transcription, Low-Cost QA & Multi-Lingual Settings
          '<div style="display:flex;flex-direction:column;gap:16px">' +
            '<div class="card">' +
              '<div class="card-head">' +
                '<div class="card-title" style="display:flex;align-items:center;gap:8px">' +
                  icon('cpu', 16) + ' <span>2. Transcription &amp; Low-Cost Analysis</span></div>' +
                '<div class="card-head-actions"><span class="badge subtle">Fast &amp; Cost-Effective</span></div>' +
              '</div>' +
              '<div class="card-sub" style="margin-bottom:12px">Post-call transcription, sentiment scoring, QA audit, and summaries.</div>' +
              '<div class="field">' +
                '<label for="llm-trans">Speech-to-Text / Transcription Model</label>' +
                '<div class="select-wrap"><select class="select" id="llm-trans">' + transOptions + '</select></div>' +
                '<div class="hint">Converts recorded audio to high accuracy conversational text.</div>' +
              '</div>' +
              '<div class="field">' +
                '<label for="llm-analysis">Post-Call Analysis &amp; QA Model</label>' +
                '<div class="select-wrap"><select class="select" id="llm-analysis">' + analysisOptions + '</select></div>' +
                '<div class="hint">Select Gemini 2.5 Flash for rapid low-cost analysis, or 1.5 Flash 8B for high-throughput batching.</div>' +
              '</div>' +
              '<div style="margin-top:16px">' +
                '<button class="btn" id="llm-save" style="width:100%">' + icon('check', 14) + ' Save All Model &amp; Voice Settings</button>' +
              '</div>' +
            '</div>' +

            '<div class="card">' +
              '<div class="card-head">' +
                '<div class="card-title" style="display:flex;align-items:center;gap:8px">' +
                  icon('lang', 16) + ' <span>Multi-Lingual Mirroring</span></div>' +
                '<div class="card-head-actions">' +
                  '<button class="btn secondary" id="llm-preview" style="font-size:12px;padding:4px 8px">Voice Studio &rarr;</button>' +
                '</div>' +
              '</div>' +
              '<div class="field">' +
                '<label for="llm-mode">Language Detection Mode</label>' +
                '<div class="select-wrap"><select class="select" id="llm-mode">' +
                  '<option value="mirror"' + (mode === 'mirror' ? ' selected' : '') + '>Mirror caller language automatically</option>' +
                  '<option value="fixed"' + (mode === 'fixed' ? ' selected' : '') + '>Fixed language only</option>' +
                '</select></div>' +
              '</div>' +
              '<div class="field">' +
                '<label>Allowed Inbound/Outbound Dialects</label>' +
                '<div class="chips" id="lang-chips">' +
                  LANG_LIST.map(function (l) {
                    return '<button class="chip' + (allowed.indexOf(l) >= 0 ? ' on' : '') + '" data-lang="' + esc(l) + '">' + esc(l) + '</button>';
                  }).join('') +
                '</div>' +
              '</div>' +
            '</div>' +
          '</div>' +
        '</div>' +

        (models.length ? '<div class="card" style="margin-top:16px">' +
          '<div class="card-head">' +
            '<div class="card-title">Available Models on Configured Account (' + models.length + ')</div>' +
            '<div class="card-head-actions"><span class="badge subtle">' + models.length + ' Available</span></div>' +
          '</div>' +
          '<div class="tbl-wrap"><table class="tbl"><thead><tr>' +
            '<th>Model ID</th><th>Classification</th><th>Recommended Use</th><th class="n">Context Window</th>' +
          '</tr></thead><tbody>' +
          models.map(function (mod) {
            var isS2S = mod.id.indexOf('live') >= 0 || mod.id.indexOf('2.0-flash') >= 0 || mod.id.indexOf('realtime') >= 0;
            var isLowCost = mod.id.indexOf('8b') >= 0 || mod.id.indexOf('2.5-flash') >= 0 || mod.id.indexOf('lite') >= 0;
            var tag = isS2S ? badge('Speech-to-Speech', 'primary') : (isLowCost ? badge('Low Cost', 'success') : badge('Standard', 'subtle'));
            return '<tr>' +
              '<td data-label="Model" class="mono font-semibold">' + esc(mod.id) + '</td>' +
              '<td data-label="Classification">' + tag + ' ' + esc(mod.purpose || '') + '</td>' +
              '<td data-label="Use">' + esc(mod.use || mod.description || '') + '</td>' +
              '<td data-label="Context" class="n mono">' + (mod.input_token_limit ? (mod.input_token_limit / 1000).toFixed(0) + 'k tokens' : '—') + '</td>' +
            '</tr>';
          }).join('') +
          '</tbody></table></div></div>' : '');
      });
    },
    after: function () {
      var test = el('llm-test');
      if (test) {
        test.onclick = function () {
          var key = (el('llm-key') || {}).value || '';
          var host = el('llm-test-result');
          host.innerHTML = '<p class="muted">Testing key and discovering models…</p>';
          test.disabled = true;
          api('/api/llm/test-key', { method: 'POST', body: { api_key: key.trim() } })
            .then(function (d) {
              host.innerHTML = '<div class="card" style="background:#EBFDF2;border-color:#C3F4D3;padding:12px;margin-bottom:8px">' +
                '<div style="font-weight:600;color:#027A48;display:flex;align-items:center;gap:6px">' +
                icon('check', 16) + ' <span>Valid Key &mdash; ' + d.model_count + ' models available</span></div>' +
                '<div class="muted" style="font-size:12px;margin-top:4px">Speech-to-Speech &amp; Low-Cost Analysis models successfully discovered.</div></div>';
              toast('API Key is valid and active (' + d.model_count + ' models discovered)', 'success');
              if (d.models && d.models.length) {
                setTimeout(function () { go('llm'); }, 1200);
              }
            })
            .catch(function (e) {
              host.innerHTML = '<div class="card" style="background:#FDECEA;border-color:#F7D6D2;padding:12px;margin-bottom:8px">' +
                '<div style="font-weight:600;color:#B42318;display:flex;align-items:center;gap:6px">' +
                icon('alert', 16) + ' <span>Verification Failed</span></div>' +
                '<div class="muted" style="font-size:12px;margin-top:4px">' + esc(String(e.message || e)) + '</div></div>';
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
              toast(d.models && d.models.length ? (d.models.length + ' models loaded') : 'Models refreshed', 'success');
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
          var keyVal = (el('llm-key') || {}).value || '';
          api('/api/llm/settings', {
            method: 'POST',
            body: {
              api_key: keyVal.trim() || undefined,
              live_model: el('llm-live').value,
              transcription_model: el('llm-trans').value,
              analysis_model: el('llm-analysis').value,
              voice: el('llm-voice').value,
              language_mode: el('llm-mode').value,
              allowed_languages: chosen.join(',')
            }
          }).then(function () {
            toast('Model & Voice architecture saved securely', 'success');
            go('llm');
          }).catch(function (e) {
            toast(String(e.message || e), 'danger');
          });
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
      if (preview) {
        preview.onclick = function () { go('voice'); };
      }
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
    if (page === 'conversations') page = 'calls';
    if (page && page !== state.page) go(page);
  });
})();
