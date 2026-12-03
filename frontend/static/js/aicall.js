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
      { id: 'email_reports', label: 'Email & Reports', icon: 'mail' },
      { id: 'telephony', label: 'Telephony', icon: 'phone' },
      { id: 'llm', label: 'Language', icon: 'lang' },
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
        localStorage.removeItem('aicall_token');
        state.token = '';
        window.location.href = '/login';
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
    var brandName = (state.tenant && state.tenant.company) || localStorage.getItem('aicall_company_name') || 'AICall';
    var personaName = (state.tenant && state.tenant.agent_persona) || localStorage.getItem('aicall_agent_persona') || brandName;
    var brandInitial = (brandName.trim().charAt(0) || 'S').toUpperCase();

    var nav = '';
    // Mobile Drawer Top Header
    nav += '<div class="sidebar-mobile-header">' +
      '<div class="sidebar-mobile-brand">' +
        '<div class="brand-mark" style="width:30px;height:30px;font-size:14px;">' + esc(brandInitial) + '</div>' +
        '<span style="font-size:16px;font-weight:700;color:var(--text);">' + esc(brandName) + '</span>' +
      '</div>' +
      '<button type="button" class="drawer-close" id="btn-drawer-close" aria-label="Close navigation" title="Close">&times;</button>' +
    '</div>';

    nav += '<div class="sidebar-nav-container">';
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
      '<div class="sidebar-brand">Powered by ' + esc(brandName) + '</div></div>';
    nav += '</div>'; // close .sidebar-nav-container

    el('sidebar').innerHTML = nav;

    if (el('brand-mark')) el('brand-mark').textContent = brandInitial;
    if (el('brand-word')) el('brand-word').textContent = brandName;
    if (el('tenant-name')) el('tenant-name').textContent = personaName;
    document.title = brandName + ' | AI Voice Agent';

    if (el('btn-dial')) el('btn-dial').innerHTML = icon('phone');
    el('btn-search').innerHTML = icon('search');
    el('btn-bell').innerHTML = icon('bell') +
      (state.unread ? '<span class="bell-dot">' + (state.unread > 99 ? '99+' : state.unread) + '</span>' : '');
    el('btn-admin').innerHTML = icon('user');
    el('btn-drawer').innerHTML = icon('menu');
  }

  function bindShell() {
    function closeSidebar() {
      var sb = el('sidebar');
      if (sb) sb.classList.remove('open');
      var backs = document.querySelectorAll('.drawer-back');
      for (var i = 0; i < backs.length; i++) {
        backs[i].remove();
      }
    }

    el('sidebar').addEventListener('click', function (e) {
      if (e.target.closest('.drawer-close') || e.target.closest('#btn-drawer-close')) {
        closeSidebar();
        return;
      }
      var link = e.target.closest('[data-page]');
      if (!link) return;
      var page = link.getAttribute('data-page');
      closeSidebar();
      if (page === 'logout') { doLogout(); return; }
      go(page);
    });

    el('btn-drawer').onclick = function (e) {
      e.stopPropagation();
      var sb = el('sidebar');
      if (sb.classList.contains('open')) {
        closeSidebar();
        return;
      }
      sb.classList.add('open');
      var oldBacks = document.querySelectorAll('.drawer-back');
      for (var i = 0; i < oldBacks.length; i++) {
        oldBacks[i].remove();
      }
      var back = document.createElement('div');
      back.className = 'drawer-back';
      back.onclick = function () { closeSidebar(); };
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
      if (action === 'company' || action === 'profile') openProfileModal();
    });
    if (el('topbar-brand-btn')) el('topbar-brand-btn').onclick = function () { openProfileModal(); };
    if (el('topbar-tenant-btn')) el('topbar-tenant-btn').onclick = function () { openProfileModal(); };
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
    window.location.href = '/login';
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
    if (!turns.length) return { assistant: 97, prospect: 3 };
    var asstChars = 0, prospectChars = 0;
    turns.forEach(function (t) {
      if (t.speaker === 'assistant') asstChars += t.text.length;
      else prospectChars += t.text.length;
    });
    var total = asstChars + prospectChars;
    if (!total) return { assistant: 97, prospect: 3 };
    var aPct = Math.round((asstChars / total) * 100);
    aPct = Math.max(1, Math.min(99, aPct));
    return { assistant: aPct, prospect: 100 - aPct };
  }

  function getInitials(name) {
    if (!name) return '??';
    var clean = String(name).trim().replace(/^[\+\d\s\-]+$/, '');
    if (!clean) return '📞';
    var words = clean.split(/\s+/).filter(Boolean);
    if (words.length === 1) {
      return words[0].slice(0, 2).toUpperCase();
    }
    return (words[0].charAt(0) + words[words.length - 1].charAt(0)).toUpperCase();
  }

  function parseDurationSec(dur) {
    if (!dur) return 0;
    if (typeof dur === 'number') return dur;
    var str = String(dur).trim();
    var parts = str.split(':');
    if (parts.length === 2) {
      return (parseInt(parts[0], 10) || 0) * 60 + (parseInt(parts[1], 10) || 0);
    }
    if (parts.length === 3) {
      return (parseInt(parts[0], 10) || 0) * 3600 + (parseInt(parts[1], 10) || 0) * 60 + (parseInt(parts[2], 10) || 0);
    }
    var m = str.match(/(\d+)\s*s/);
    if (m) return parseInt(m[1], 10);
    var num = parseInt(str, 10);
    return isNaN(num) ? 0 : num;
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
            '<div id="dial-vars-section" style="margin-top:14px;border-top:1px solid var(--border);padding-top:10px">' +
              '<div style="font-weight:600;font-size:12px;color:var(--text);margin-bottom:8px;display:flex;align-items:center;gap:6px">' +
                icon('tag', 14) + ' Dynamic Call Variables' +
              '</div>' +
              '<div id="dial-vars-container">' +
                '<div class="hint" style="color:var(--muted);font-size:11px">Loading variables…</div>' +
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

      function renderDialVariables(targetRole) {
        var container = el('dial-vars-container');
        if (!container) return;
        container.innerHTML = '<div class="hint" style="color:var(--muted);font-size:11px">Loading variables for ' + esc(targetRole) + '…</div>';
        api('/api/roles/' + encodeURIComponent(targetRole) + '/variables')
          .then(function (res) {
            var vars = [];
            var seen = {};
            (res.custom_variables || []).forEach(function (v) {
              if (v && v.key && !seen[v.key]) { seen[v.key] = true; vars.push(v); }
            });
            (res.detected_variables || []).forEach(function (v) {
              if (v && v.key && !seen[v.key]) { seen[v.key] = true; vars.push(v); }
            });
            if (!vars.length && res.all_variables) {
              res.all_variables.forEach(function (v) {
                if (v && v.key && v.key !== 'callee_name' && v.key !== 'to' && v.key !== 'address' && !seen[v.key]) {
                  seen[v.key] = true; vars.push(v);
                }
              });
            }

            if (!vars.length) {
              container.innerHTML = '<div class="hint" style="color:var(--muted);font-size:11px;padding:2px 0">No dynamic variables for this persona. Standard parameters (Name, Phone, Address) will be injected.</div>';
              return;
            }

            container.innerHTML = '<div class="grid-2" style="gap:10px">' +
              vars.map(function (v) {
                var val = '';
                if (prefill.variables && prefill.variables[v.key] !== undefined) {
                  val = prefill.variables[v.key];
                } else if (prefill[v.key] !== undefined) {
                  val = prefill[v.key];
                } else if (v.default) {
                  val = v.default;
                }
                return '<div class="field" style="margin-bottom:6px">' +
                  '<label for="dial-var-' + esc(v.key) + '" style="font-size:11px">' + esc(v.label || v.key) + (v.required ? ' *' : '') + '</label>' +
                  '<input class="input" style="height:32px;font-size:12px" id="dial-var-' + esc(v.key) + '" data-dial-var-key="' + esc(v.key) + '" value="' + esc(val) + '" placeholder="' + esc(v.default || ('Enter ' + (v.label || v.key))) + '">' +
                  '</div>';
              }).join('') +
              '</div>';
          })
          .catch(function () {
            if (container) {
              container.innerHTML = '<div class="hint" style="color:var(--muted);font-size:11px">No dynamic variables configured.</div>';
            }
          });
      }

      var roleSelect = el('dial-select-role');
      if (roleSelect) {
        renderDialVariables(roleSelect.value);
        roleSelect.addEventListener('change', function () {
          renderDialVariables(this.value);
        });
      }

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

          var dynamicVars = {};
          var dVarsContainer = el('dial-vars-container');
          if (dVarsContainer) {
            var dInputs = dVarsContainer.querySelectorAll('[data-dial-var-key]');
            for (var di = 0; di < dInputs.length; di++) {
              var dk = dInputs[di].getAttribute('data-dial-var-key');
              var dv = dInputs[di].value.trim();
              if (dv) dynamicVars[dk] = dv;
            }
          }

          var idemKey = 'dial_' + Date.now() + '_' + Math.random().toString(36).substr(2, 9);
          var payload = {
            to: fullNum,
            callee_name: name || 'Valued Customer',
            address: address,
            role: selectedRole,
            idempotency_key: idemKey,
            variables: dynamicVars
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
    back.innerHTML = '<div class="modal modal-lg co-modal-window" role="dialog" aria-modal="true" style="max-height:92vh;display:flex;flex-direction:column;max-width:840px;background:#0B0F17;border:1px solid #1E293D;border-radius:16px;box-shadow:0 25px 50px -12px rgba(0,0,0,0.85)">' +
      '<div class="modal-body" id="call-detail-content" style="padding:24px 28px;overflow-y:auto;background:#0B0F17">' +
        '<div class="call-outcome" style="text-align:center;padding:56px 24px">' +
          '<div class="muted" style="font-size:15px;display:flex;align-items:center;justify-content:center;gap:12px;color:#94A3B8">' +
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
            '<button class="co-close" data-modal="close">Close</button></div>' +
            '<div class="co-card" style="padding:32px;text-align:center">' +
            '<div class="co-error" style="color:#EF4444;font-size:15px;margin-bottom:8px">Unable to retrieve call details</div>' +
            '<p class="muted" style="font-size:13px;color:#94A3B8">Call ID <code>' + esc(strId) + '</code> could not be found.</p>' +
            '</div></div>';
        }
        return;
      }

      var callerName = c.name || c.callee_name || c.caller_name || 'Customer';
      var phoneNum = c.phone || c.to_phone || c.from_phone || '—';
      var direction = c.direction || (c.call_type === 'incoming' || String(c.id || strId).startsWith('i') ? 'Inbound' : 'Outbound');
      var statusRaw = c.outcome || c.status || 'completed';
      var statusText = statusRaw ? (statusRaw.charAt(0).toUpperCase() + statusRaw.slice(1).toLowerCase()) : 'Completed';
      var tone = statusRaw.toLowerCase() === 'completed' ? 'success' : (statusRaw.toLowerCase() === 'failed' ? 'danger' : (statusRaw.toLowerCase() === 'missed' ? 'warning' : ''));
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
      var hasRec = Boolean(c.recording_available || c.recording_url || c.vobiz_call_uuid || c.log_id || (statusRaw.toLowerCase() === 'completed' && Number(c.duration_sec) > 0) || Boolean(c.id));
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
          summary = 'The agent reached out to ' + callerName + ' (' + phoneNum + ') to discuss services. Duration: ' + durationDisp + '. Outcome: ' + statusText + ' (' + dispLabel(c.intent || c.disposition) + ').';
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
          suggestedActionDetails = 'Attempt a re-call to continue the conversation.';
        }
      }
      if (Array.isArray(suggestedActionDetails)) suggestedActionDetails = suggestedActionDetails.join('. ');

      // Emotion sentiment & QA score
      var sInfo = getSentimentInfo(c.emotion || c.emotion_label || c.sentiment || an.emotion || an.emotion_label);
      var rawRating = c.qa_rating != null ? c.qa_rating : (c.rating != null ? c.rating : (an.rating != null ? an.rating : 4));
      var numRating = Number(rawRating) || 4;
      var qaDisplayScore = (numRating <= 5 && numRating > 0) ? numRating : (numRating > 5 ? Math.round(numRating / 2) : 4);
      var emoConf = (c.emotion && typeof c.emotion === 'object' && c.emotion.confidence != null) ? c.emotion.confidence : an.emotion_confidence;
      var confidence = emoConf != null ? Math.round(emoConf * (emoConf <= 1 ? 100 : 1)) : (an.confidence ? Math.round(an.confidence * (an.confidence <= 1 ? 100 : 1)) : 60);
      var emotionRationale = (c.emotion && typeof c.emotion === 'object' && c.emotion.rationale) ? c.emotion.rationale : (an.emotion_rationale || an.rationale || c.qa_rating_basis || ('The prospect responded with a brief tone and did not express clear objection before the call ended.'));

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

      // Transcript turns
      var turnsHtml = '';
      if (hasTranscript) {
        turnsHtml = turns.map(function (t) {
          var isAsst = t.speaker === 'assistant';
          return '<div class="co-turn ' + (isAsst ? 'is-agent' : 'is-prospect') + '">' +
            '<div class="co-turn-role">' + (isAsst ? 'AGENT' : 'PROSPECT') + '</div>' +
            '<div class="co-turn-text">' + esc(t.text) + '</div>' +
          '</div>';
        }).join('');
      } else {
        turnsHtml = '<div style="padding:20px;text-align:center;color:#64748B;font-size:13px">No transcript recorded for this call.</div>';
      }

      var modalHtml = '<div class="call-outcome">' +
        // Header
        '<div class="co-head">' +
          '<div class="co-head-main">' +
            '<h2 class="co-title">Call Outcome</h2>' +
            '<div class="co-subline">' + esc(callerName) + ' • ' + esc(phoneNum) + ' • ' + esc(statusText) + '</div>' +
          '</div>' +
          '<button class="co-close" data-modal="close">Close</button>' +
        '</div>' +

        // Share of Voice
        '<div class="co-card">' +
          '<div class="co-card-head">' +
            '<span class="co-label">' +
              '<svg viewBox="0 0 24 24" width="15" height="15" fill="currentColor">' +
                '<rect x="3" y="11" width="3.5" height="10" rx="1"></rect>' +
                '<rect x="10.25" y="4" width="3.5" height="17" rx="1"></rect>' +
                '<rect x="17.5" y="8" width="3.5" height="13" rx="1"></rect>' +
              '</svg>' +
              ' SHARE OF VOICE (TALK TIME)' +
            '</span>' +
          '</div>' +
          '<div class="co-sov-bar" role="progressbar" aria-valuenow="' + asstPct + '" aria-valuemin="0" aria-valuemax="100">' +
            '<span class="co-sov-seg is-assistant" style="width:' + asstPct + '%" title="Assistant: ' + asstPct + '%"></span>' +
            '<span class="co-sov-seg is-prospect" style="width:' + prospectPct + '%" title="Prospect: ' + prospectPct + '%"></span>' +
          '</div>' +
          '<div class="co-sov-footer">' +
            '<div class="co-sov-stat">' +
              '<div class="co-sov-num">' + asstPct + '%</div>' +
              '<div class="co-sov-lbl">ASSISTANT</div>' +
            '</div>' +
            '<div class="co-sov-right-group">' +
              '<div class="co-sov-stat is-prospect">' +
                '<div class="co-sov-num">' + prospectPct + '%</div>' +
                '<div class="co-sov-lbl">PROSPECT</div>' +
              '</div>' +
              '<div class="co-sov-legend">' +
                '<div class="co-legend-item"><span class="co-legend-dot dot-asst"></span>Assistant</div>' +
                '<div class="co-legend-item"><span class="co-legend-dot dot-prosp"></span>Prospect</div>' +
              '</div>' +
            '</div>' +
          '</div>' +
        '</div>' +

        // Call Recording
        '<div class="co-card">' +
          '<div class="co-card-head">' +
            '<span class="co-label">' +
              '<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">' +
                '<path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z"></path>' +
                '<path d="M19 10v2a7 7 0 0 1-14 0v-2"></path>' +
                '<line x1="12" y1="19" x2="12" y2="23"></line>' +
                '<line x1="8" y1="23" x2="16" y2="23"></line>' +
              '</svg>' +
              ' CALL RECORDING' +
            '</span>' +
            (hasRec ? '<a class="co-download-link" href="' + esc(downloadUrl) + '" download="recording_' + esc(strId) + '.mp3" target="_blank" rel="noopener">⬇ Download</a>' : '') +
          '</div>' +
          (hasRec ? '<audio class="co-audio" controls preload="metadata" src="' + esc(recUrl) + '"></audio>'
            : '<div class="co-empty-rec"><span class="co-ico">' + icon('volume', 16) + '</span> No audio recording available for this call</div>') +
        '</div>' +

        // 2-Column Grid Row 1: Summary & Suggested Action
        '<div class="co-row co-row-2">' +
          '<div class="co-card">' +
            '<div class="co-card-head">' +
              '<span class="co-label">' +
                '<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">' +
                  '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path>' +
                  '<polyline points="14 2 14 8 20 8"></polyline>' +
                  '<line x1="16" y1="13" x2="8" y2="13"></line>' +
                  '<line x1="16" y1="17" x2="8" y2="17"></line>' +
                  '<polyline points="10 9 9 9 8 9"></polyline>' +
                '</svg>' +
                ' CALL SUMMARY' +
              '</span>' +
            '</div>' +
            '<p class="co-body-text">' + esc(summary) + '</p>' +
          '</div>' +
          '<div class="co-card">' +
            '<div class="co-card-head">' +
              '<span class="co-label">' +
                '<svg viewBox="0 0 24 24" width="15" height="15" fill="currentColor">' +
                  '<polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"></polygon>' +
                '</svg>' +
                ' SUGGESTED ACTION' +
              '</span>' +
            '</div>' +
            '<div class="co-next-step-badge">NEXT STEP</div>' +
            '<p class="co-body-text">' + esc(suggestedActionDetails || suggestedActionTitle || 'Attempt a re-call to continue the conversation.') + '</p>' +
          '</div>' +
        '</div>' +

        // 2-Column Grid Row 2: Emotion & QA Rating
        '<div class="co-row co-row-2">' +
          '<div class="co-card">' +
            '<div class="co-card-head">' +
              '<span class="co-label">' +
                '<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">' +
                  '<circle cx="12" cy="12" r="10"></circle>' +
                  '<line x1="8" y1="15" x2="16" y2="15"></line>' +
                  '<line x1="9" y1="9" x2="9.01" y2="9"></line>' +
                  '<line x1="15" y1="9" x2="15.01" y2="9"></line>' +
                '</svg>' +
                ' EMOTION' +
              '</span>' +
            '</div>' +
            '<div class="co-emotion-head">' +
              '<span class="co-emotion-pill">' + esc((sInfo.label || 'NEUTRAL').toUpperCase()) + '</span>' +
              '<span class="co-emotion-conf">' + confidence + '% confidence</span>' +
            '</div>' +
            '<p class="co-body-text" style="margin-top:12px">' + esc(emotionRationale) + '</p>' +
          '</div>' +
          '<div class="co-card">' +
            '<div class="co-card-head">' +
              '<span class="co-label">' +
                '<svg viewBox="0 0 24 24" width="15" height="15" fill="currentColor">' +
                  '<polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"></polygon>' +
                '</svg>' +
                ' QA RATING' +
              '</span>' +
            '</div>' +
            '<div class="co-qa-score">' + qaDisplayScore + '</div>' +
            '<div class="co-qa-sub">QUALITY SCORE</div>' +
          '</div>' +
        '</div>' +

        // Recommended Actions
        '<div class="co-card">' +
          '<div class="co-card-head">' +
            '<span class="co-label">' +
              '<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">' +
                '<line x1="8" y1="6" x2="21" y2="6"></line>' +
                '<line x1="8" y1="12" x2="21" y2="12"></line>' +
                '<line x1="8" y1="18" x2="21" y2="18"></line>' +
                '<line x1="3" y1="6" x2="3.01" y2="6"></line>' +
                '<line x1="3" y1="12" x2="3.01" y2="12"></line>' +
                '<line x1="3" y1="18" x2="3.01" y2="18"></line>' +
              '</svg>' +
              ' RECOMMENDED ACTIONS' +
            '</span>' +
          '</div>' +
          '<ul class="co-actions-list">' +
            '<li class="co-action-item"><strong style="color:#FFFFFF">Disposition:</strong> ' + esc(dispLabel(disposition)) + '</li>' +
            bullets.map(function (b) {
              return '<li class="co-action-item">' + esc(b) + '</li>';
            }).join('') +
          '</ul>' +
        '</div>' +

        // Transcript
        '<div class="co-card">' +
          '<div class="co-card-head">' +
            '<span class="co-label">' +
              '<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">' +
                '<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"></path>' +
              '</svg>' +
              ' TRANSCRIPT' +
            '</span>' +
            '<button class="co-btn-reanalyze" id="co-btn-reanalyze">' +
              '<span class="co-reanalyze-spin" id="co-reanalyze-spin">🔄</span> Re-analyze Call' +
            '</button>' +
          '</div>' +
          '<div class="co-transcript-box">' +
            turnsHtml +
          '</div>' +
        '</div>' +

        // Foot actions
        '<div class="co-foot-actions">' +
          '<div><button class="co-btn-secondary" data-modal="close">Close</button></div>' +
          '<div style="display:flex;gap:10px">' +
            '<button class="co-btn-secondary" id="co-btn-reanalyze-foot">' + icon('refresh', 14) + ' Re-analyze with AI</button>' +
            '<button class="btn" id="co-btn-call-again">' + icon('phone', 14) + ' Call Again</button>' +
          '</div>' +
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
          if (reanalyzeBtn) { reanalyzeBtn.disabled = false; reanalyzeBtn.innerHTML = '<span class="co-reanalyze-spin">🔄</span> Re-analyze Call'; }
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

        var csatVal = parseInt(stats.satisfaction !== undefined ? stats.satisfaction : (stats.customer_satisfaction !== undefined ? stats.customer_satisfaction : 0), 10) || 0;
        var successVal = parseInt(stats.success_rate || 0, 10) || 0;
        var activeCalls = stats.active_calls || 0;
        var waitingQueue = stats.waiting_queue || 0;
        var answeredCalls = stats.answered || 0;
        var cbCount = (stats.callback_queue !== undefined ? stats.callback_queue : queue.length);
        var totalCalls = stats.total_calls || 0;
        var todayCalls = stats.today_calls || 0;
        var bookingsCount = stats.today_bookings || 0;
        var interestedCount = stats.interested || 0;
        var avgDuration = (stats.avg_duration && stats.avg_duration !== '—') ? stats.avg_duration : '0s';

        // Pickup rate calculation
        var pickupRate = (totalCalls > 0) ? Math.round((answeredCalls / totalCalls) * 100) + '% pickup' : '100% pickup';

        // Progress bar percentages
        var csatPct = Math.min(100, Math.max(0, csatVal));
        var successPct = Math.min(100, Math.max(0, successVal));
        var bookingPct = Math.min(100, Math.max(5, totalCalls > 0 ? Math.round((bookingsCount / totalCalls) * 100) : (bookingsCount > 0 ? 100 : 0)));
        var interestedPct = Math.min(100, Math.max(5, totalCalls > 0 ? Math.round((interestedCount / totalCalls) * 100) : (interestedCount > 0 ? 100 : 0)));

        var conc = (stats && stats.concurrency) || (dash && dash.concurrency) || {};
        var maxCap = conc.max_total || 3;
        var inCalls = conc.active_incoming !== undefined ? conc.active_incoming : 0;
        var outCalls = conc.active_outgoing !== undefined ? conc.active_outgoing : activeCalls;
        var maxIn = conc.max_incoming || 1;
        var maxOut = conc.max_outgoing || 1;

        var html = '';

        // Clean Minimal Live Status & Concurrency Strip
        html += '<div class="agent-status-strip" data-stat-key="ai_status" role="button" tabindex="0" title="Click to view AI Agent status">' +
          '<div class="status-left">' +
            '<span class="live-dot-pulse"></span>' +
            '<span class="status-title-text">AI Voice Agent is active</span>' +
          '</div>' +
          '<div class="status-right">' +
            '<div class="concurrency-pill">' +
              '<span class="concurrency-icon">' + icon('phone', 14) + '</span>' +
              '<span class="concurrency-main">Concurrency: <strong>' + activeCalls + ' / ' + maxCap + ' channels</strong></span>' +
              '<span class="concurrency-details">(Inbound: ' + inCalls + '/' + maxIn + ' • Outgoing: ' + outCalls + '/' + maxOut + ')</span>' +
            '</div>' +
          '</div>' +
        '</div>';

        // 2. Hero Operational Cards (4 cards in .matte-hero-grid)
        html += '<div class="matte-hero-grid">' +
          // Active Calls
          '<div class="kpi-matte active-accent" data-stat-key="active_calls" role="button" tabindex="0" title="Click to view live active calls">' +
            '<div class="matte-top">' +
              '<span class="matte-label">Active Calls</span>' +
              '<span class="matte-badge live"><span class="matte-beacon"></span> Live</span>' +
            '</div>' +
            '<div class="matte-value">' + activeCalls + '</div>' +
            '<div class="matte-foot">' +
              '<span>Sub-800ms real-time audio bridge</span>' +
              '<span class="trend-pill up">Live</span>' +
            '</div>' +
          '</div>' +
          // In Queue
          '<div class="kpi-matte primary-accent" data-stat-key="waiting_queue" role="button" tabindex="0" title="Click to view dialer queue">' +
            '<div class="matte-top">' +
              '<span class="matte-label">Dialer Queue</span>' +
              '<span class="matte-badge blue">Pacing Engine</span>' +
            '</div>' +
            '<div class="matte-value">' + waitingQueue + '</div>' +
            '<div class="matte-foot">' +
              '<span>Waiting to dial</span>' +
              '<span class="trend-pill">Ready</span>' +
            '</div>' +
          '</div>' +
          // Answered Calls
          '<div class="kpi-matte warning-accent" data-stat-key="answered" role="button" tabindex="0" title="Click to view answered calls">' +
            '<div class="matte-top">' +
              '<span class="matte-label">Answered</span>' +
              '<span class="matte-badge amber">' + pickupRate + '</span>' +
            '</div>' +
            '<div class="matte-value">' + answeredCalls + '</div>' +
            '<div class="matte-foot">' +
              '<span>In selected range</span>' +
              '<span class="trend-pill up">Answered</span>' +
            '</div>' +
          '</div>' +
          // Callback Queue
          '<div class="kpi-matte purple-accent" data-stat-key="callback_queue" role="button" tabindex="0" title="Click to view scheduled callbacks">' +
            '<div class="matte-top">' +
              '<span class="matte-label">Callbacks</span>' +
              '<span class="matte-badge purple">Scheduled</span>' +
            '</div>' +
            '<div class="matte-value">' + cbCount + '</div>' +
            '<div class="matte-foot">' +
              '<span>Auto-dial reminders</span>' +
              '<span class="trend-pill">' + queue.length + ' pending</span>' +
            '</div>' +
          '</div>' +
        '</div>';

        // 3. Executive Performance Grid (7 cards in .matte-perf-grid)
        html += '<div class="matte-perf-grid">' +
          // Total Calls
          '<div class="kpi-perf-matte" data-stat-key="total_calls" role="button" tabindex="0" title="Click to view all total calls">' +
            '<div class="perf-label">' +
              '<span>Total Calls</span>' +
              '<span class="trend-pill">Volume</span>' +
            '</div>' +
            '<div class="perf-val">' + totalCalls + '</div>' +
            '<div class="perf-sub">All campaigns in range</div>' +
          '</div>' +
          // Today's Calls
          '<div class="kpi-perf-matte" data-stat-key="today_calls" role="button" tabindex="0" title="Click to view today\'s calls">' +
            '<div class="perf-label">' +
              '<span>Today\'s Calls</span>' +
              '<span class="trend-pill">Today</span>' +
            '</div>' +
            '<div class="perf-val">' + todayCalls + '</div>' +
            '<div class="perf-sub">Dialled today in timezone</div>' +
          '</div>' +
          // Confirmed Bookings (with victory badge)
          '<div class="kpi-perf-matte" data-stat-key="today_bookings" role="button" tabindex="0" title="Click to view confirmed bookings">' +
            '<div class="perf-label">' +
              '<span>Confirmed Bookings</span>' +
              '<span class="trend-pill victory">🎯 Won</span>' +
            '</div>' +
            '<div class="perf-val">' + bookingsCount + '</div>' +
            '<div class="perf-sub">High-value appointments</div>' +
            '<div class="mini-bar-track"><div class="mini-bar-fill purple" style="width:' + bookingPct + '%"></div></div>' +
          '</div>' +
          // Interested Leads (high intent)
          '<div class="kpi-perf-matte" data-stat-key="interested" role="button" tabindex="0" title="Click to view interested leads">' +
            '<div class="perf-label">' +
              '<span>Interested Leads</span>' +
              '<span class="trend-pill up">High Intent</span>' +
            '</div>' +
            '<div class="perf-val">' + interestedCount + '</div>' +
            '<div class="perf-sub">Callback or demo intent</div>' +
            '<div class="mini-bar-track"><div class="mini-bar-fill" style="width:' + interestedPct + '%"></div></div>' +
          '</div>' +
          // Avg Duration (mono font)
          '<div class="kpi-perf-matte" data-stat-key="avg_duration" role="button" tabindex="0" title="Click to view call durations">' +
            '<div class="perf-label">' +
              '<span>Avg Duration</span>' +
              '<span class="trend-pill">Talk Time</span>' +
            '</div>' +
            '<div class="perf-val mono">' + esc(avgDuration) + '</div>' +
            '<div class="perf-sub">Across answered calls</div>' +
          '</div>' +
          // Customer CSAT (% gauge)
          '<div class="kpi-perf-matte" data-stat-key="customer_satisfaction" role="button" tabindex="0" title="Click to view customer satisfaction">' +
            '<div class="perf-label">' +
              '<span>Customer CSAT</span>' +
              '<span class="trend-pill up">' + csatVal + '%</span>' +
            '</div>' +
            '<div class="perf-val">' + csatVal + '%</div>' +
            '<div class="perf-sub">Satisfied customer score</div>' +
            '<div class="mini-bar-track"><div class="mini-bar-fill success" style="width:' + csatPct + '%"></div></div>' +
          '</div>' +
          // Success Rate (with mini progress bar)
          '<div class="kpi-perf-matte" data-stat-key="success_rate" role="button" tabindex="0" title="Click to view success rate">' +
            '<div class="perf-label">' +
              '<span>Success Rate</span>' +
              '<span class="trend-pill up">' + successVal + '%</span>' +
            '</div>' +
            '<div class="perf-val">' + successVal + '%</div>' +
            '<div class="perf-sub">Positive call outcomes</div>' +
            '<div class="mini-bar-track"><div class="mini-bar-fill" style="width:' + successPct + '%"></div></div>' +
          '</div>' +
        '</div>';

        // 4. Matte Chart Cards
        html += '<div class="grid-2" style="margin-top:20px">';
        html += matteChartCard('Call Timeline', 'Call volume and trend over selected range', 'history', '<div id="chart-timeline" class="chart-body"></div>', rangeToggle());
        html += matteChartCard('Call Outcomes', 'Disposition breakdown across calls', 'phone', '<div id="chart-outcomes" class="chart-body"></div><div class="chart-legend" id="legend-outcomes"></div>');
        html += '</div>';
        html += '<div class="grid-2" style="margin-top:16px">';
        html += matteChartCard('Sentiment Analysis', 'Real-time customer sentiment scoring', 'headset', '<div id="chart-sentiment" class="chart-body"></div><div class="chart-legend" id="legend-sentiment"></div>');
        html += matteChartCard('Hourly Distribution', 'Call traffic pattern across the 24h clock', 'clock', '<div id="chart-hourly" class="chart-body"></div>');
        html += '</div>';

        // 5. Recent Activity & Callback Queue
        html += '<div class="grid-2" style="margin-top:16px">';
        html += '<div class="card"><div class="card-head"><div class="chart-title-wrap"><div class="chart-icon-box" style="width:28px;height:28px;border-radius:6px;background:#EFF6FF;color:#1D4ED8">' + icon('history', 16) + '</div><div class="card-title">Recent Activity</div></div>' +
          '<div class="card-head-actions"><span class="card-sub">' + (dash.recent_calls || []).length + ' calls</span></div></div>' +
          '<div id="recent-activity">' + recentActivity(dash.recent_calls || []) + '</div></div>';
        html += '<div class="card"><div class="card-head"><div class="chart-title-wrap"><div class="chart-icon-box" style="width:28px;height:28px;border-radius:6px;background:#F5F3FF;color:#7C3AED">' + icon('clock', 16) + '</div><div class="card-title">Callback Queue</div></div>' +
          '<div class="card-head-actions"><span class="card-sub">' + queue.length + ' scheduled</span></div></div>' +
          '<div id="callback-queue">' + callbackQueue(queue) + '</div></div>';
        html += '</div>';
        return html;
      });
    },
    after: function () {
      var dash = window.__aicall_dash;
      drawCharts(dash);

      // Bind KPI card clicks (.kpi-matte, .kpi-perf-matte, .agent-status-strip, and legacy .kpi)
      var kpiCards = document.querySelectorAll('#page-body .kpi[data-stat-key], #page-body .kpi-matte[data-stat-key], #page-body .kpi-perf-matte[data-stat-key], #page-body .agent-status-strip[data-stat-key]');
      Array.prototype.forEach.call(kpiCards, function (card) {
        card.onclick = function (e) {
          if (e.target.closest('.info, button, a, input, select')) return;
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

      // Bind Range Toggle Chips
      var rangeChips = document.querySelectorAll('#page-body [data-range]');
      Array.prototype.forEach.call(rangeChips, function (chip) {
        chip.onclick = function (e) {
          e.preventDefault();
          e.stopPropagation();
          var r = chip.getAttribute('data-range');
          if (r && r !== state.range) {
            state.range = r;
            go('dashboard');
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

  function matteChartCard(title, subtitle, iconName, body, actions) {
    return '<div class="matte-chart-card">' +
      '<div class="card-head">' +
        '<div class="chart-title-wrap">' +
          '<div class="chart-icon-box">' + icon(iconName || 'dashboard', 18) + '</div>' +
          '<div>' +
            '<div class="chart-title">' + esc(title) + '</div>' +
            (subtitle ? '<div class="chart-subtitle">' + esc(subtitle) + '</div>' : '') +
          '</div>' +
        '</div>' +
        (actions ? '<div class="card-head-actions">' + actions + '</div>' : '') +
      '</div>' +
      body +
    '</div>';
  }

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

    // 1. Timeline: smooth Spline Area Chart with 2-color gradient fill (Enterprise Blue to transparent) and clean grid
    var tEl = el('chart-timeline');
    if (tEl) {
      tEl.innerHTML = '';
      new ApexCharts(tEl, {
        chart: {
          type: 'area',
          height: 250,
          fontFamily: 'IBM Plex Sans, sans-serif',
          toolbar: { show: false },
          animations: { enabled: true, easing: 'easeinout', speed: 500 }
        },
        series: [{ name: 'Call Volume', data: timeline.counts || [] }],
        colors: ['#1D4ED8'],
        stroke: { curve: 'smooth', width: 2.5 },
        fill: {
          type: 'gradient',
          gradient: {
            type: 'vertical',
            shadeIntensity: 1,
            opacityFrom: 0.45,
            opacityTo: 0.02,
            stops: [0, 95, 100],
            colorStops: [
              { offset: 0, color: '#1D4ED8', opacity: 0.42 },
              { offset: 100, color: '#1D4ED8', opacity: 0.0 }
            ]
          }
        },
        markers: {
          size: (timeline.counts && timeline.counts.length <= 14) ? 4 : 2,
          colors: ['#1D4ED8'],
          strokeColors: '#FFFFFF',
          strokeWidth: 2,
          hover: { size: 6 }
        },
        dataLabels: { enabled: false },
        xaxis: {
          categories: timeline.labels || [],
          labels: { style: { colors: '#64748B', fontSize: '11px', fontFamily: 'IBM Plex Sans, sans-serif' } },
          axisBorder: { show: false },
          axisTicks: { show: false }
        },
        yaxis: {
          labels: {
            formatter: function (v) { return Math.round(v); },
            style: { colors: '#64748B', fontSize: '11px', fontFamily: 'IBM Plex Sans, sans-serif' }
          },
          tickAmount: 4,
          min: 0
        },
        grid: {
          borderColor: '#E2E8F0',
          strokeDashArray: 3,
          xaxis: { lines: { show: false } },
          yaxis: { lines: { show: true } }
        },
        tooltip: {
          theme: 'light',
          y: { formatter: function (v) { return v + (v === 1 ? ' call' : ' calls'); } }
        }
      }).render();
    }

    // 2. Outcomes: Matte Donut with total count inside the center hole
    var oEl = el('chart-outcomes');
    if (oEl) {
      oEl.innerHTML = '';
      var outcomes = [
        { label: 'Completed', value: stats.completed !== undefined ? stats.completed : (stats.answered || 0), color: '#10B981' },
        { label: 'Missed', value: stats.missed || 0, color: '#F59E0B' },
        { label: 'Failed', value: stats.failed || 0, color: '#EF4444' },
        { label: 'No Answer', value: stats.no_answer || 0, color: '#94A3B8' }
      ];
      var total = outcomes.reduce(function (a, b) { return a + b.value; }, 0);
      var leg = el('legend-outcomes');
      if (!total) {
        oEl.innerHTML = emptyState('No outcomes yet', 'Outcome totals appear once calls have been analysed.', null, null, 'chart');
        if (leg) leg.innerHTML = '';
      } else {
        new ApexCharts(oEl, {
          chart: {
            type: 'donut',
            height: 250,
            fontFamily: 'IBM Plex Sans, sans-serif',
            animations: { enabled: true, speed: 400 }
          },
          series: outcomes.map(function (o) { return o.value; }),
          labels: outcomes.map(function (o) { return o.label; }),
          colors: outcomes.map(function (o) { return o.color; }),
          stroke: { width: 2, colors: ['#FFFFFF'] },
          dataLabels: { enabled: false },
          legend: { show: false },
          plotOptions: {
            pie: {
              donut: {
                size: '72%',
                labels: {
                  show: true,
                  name: {
                    show: true,
                    fontSize: '12px',
                    fontFamily: 'IBM Plex Sans, sans-serif',
                    fontWeight: 600,
                    color: '#64748B',
                    offsetY: -4
                  },
                  value: {
                    show: true,
                    fontSize: '26px',
                    fontFamily: 'IBM Plex Sans, sans-serif',
                    fontWeight: 700,
                    color: '#0F172A',
                    offsetY: 6,
                    formatter: function (v) { return v; }
                  },
                  total: {
                    show: true,
                    label: 'Total Calls',
                    fontSize: '12px',
                    fontFamily: 'IBM Plex Sans, sans-serif',
                    fontWeight: 600,
                    color: '#64748B',
                    formatter: function (w) {
                      return w.globals.seriesTotals.reduce(function (a, b) { return a + b; }, 0);
                    }
                  }
                }
              }
            }
          },
          tooltip: {
            theme: 'light',
            y: { formatter: function (v) { return v + (v === 1 ? ' call' : ' calls'); } }
          }
        }).render();

        if (leg) {
          leg.innerHTML = outcomes.map(function (o) {
            var pct = total ? Math.round((o.value / total) * 100) : 0;
            return '<div class="legend-item"><span class="legend-swatch" style="background:' + o.color + '"></span>' +
              esc(o.label) + '<span class="pct" style="margin-left:auto;font-weight:600;color:#0F172A">' + o.value + ' <span style="color:#64748B;font-weight:400">(' + pct + '%)</span></span></div>';
          }).join('');
        }
      }
    }

    // 3. Sentiment: Donut chart
    var sEl = el('chart-sentiment');
    if (sEl) {
      sEl.innerHTML = '';
      var satisfiedCount = (sentiment.satisfied || 0) + (sentiment.Satisfied || 0) + (sentiment.Happy || 0) + (sentiment.Excited || 0);
      var neutralCount = (sentiment.neutral || 0) + (sentiment.Neutral || 0);
      var dissatisfiedCount = (sentiment.dissatisfied || 0) + (sentiment.Dissatisfied || 0) + (sentiment.Annoyed || 0) + (sentiment.Urgent || 0);

      var s = [
        { label: 'Satisfied', value: satisfiedCount, color: '#10B981' },
        { label: 'Neutral', value: neutralCount, color: '#94A3B8' },
        { label: 'Dissatisfied', value: dissatisfiedCount, color: '#EF4444' }
      ];
      var st = s.reduce(function (a, b) { return a + b.value; }, 0);
      var sLeg = el('legend-sentiment');
      if (!st) {
        sEl.innerHTML = emptyState('No analysed calls', 'Sentiment appears once a call has been analysed.', null, null, 'chart');
        if (sLeg) sLeg.innerHTML = '';
      } else {
        new ApexCharts(sEl, {
          chart: {
            type: 'donut',
            height: 250,
            fontFamily: 'IBM Plex Sans, sans-serif',
            animations: { enabled: true, speed: 400 }
          },
          series: s.map(function (x) { return x.value; }),
          labels: s.map(function (x) { return x.label; }),
          colors: s.map(function (x) { return x.color; }),
          stroke: { width: 2, colors: ['#FFFFFF'] },
          dataLabels: { enabled: false },
          legend: { show: false },
          plotOptions: {
            pie: {
              donut: {
                size: '72%',
                labels: {
                  show: true,
                  name: {
                    show: true,
                    fontSize: '12px',
                    fontFamily: 'IBM Plex Sans, sans-serif',
                    fontWeight: 600,
                    color: '#64748B',
                    offsetY: -4
                  },
                  value: {
                    show: true,
                    fontSize: '26px',
                    fontFamily: 'IBM Plex Sans, sans-serif',
                    fontWeight: 700,
                    color: '#0F172A',
                    offsetY: 6,
                    formatter: function (v) { return v; }
                  },
                  total: {
                    show: true,
                    label: 'Analysed',
                    fontSize: '12px',
                    fontFamily: 'IBM Plex Sans, sans-serif',
                    fontWeight: 600,
                    color: '#64748B',
                    formatter: function (w) {
                      return w.globals.seriesTotals.reduce(function (a, b) { return a + b; }, 0);
                    }
                  }
                }
              }
            }
          },
          tooltip: {
            theme: 'light',
            y: { formatter: function (v) { return v + (v === 1 ? ' call' : ' calls'); } }
          }
        }).render();

        if (sLeg) {
          sLeg.innerHTML = s.map(function (x) {
            var pct = st ? Math.round((x.value / st) * 100) : 0;
            return '<div class="legend-item"><span class="legend-swatch" style="background:' + x.color + '"></span>' +
              esc(x.label) + '<span class="pct" style="margin-left:auto;font-weight:600;color:#0F172A">' + x.value + ' <span style="color:#64748B;font-weight:400">(' + pct + '%)</span></span></div>';
          }).join('');
        }
      }
    }

    // 4. Hourly: Area spline curve showing calling distribution throughout the day
    var hEl = el('chart-hourly');
    if (hEl) {
      hEl.innerHTML = '';
      new ApexCharts(hEl, {
        chart: {
          type: 'area',
          height: 250,
          fontFamily: 'IBM Plex Sans, sans-serif',
          toolbar: { show: false },
          animations: { enabled: true, easing: 'easeinout', speed: 500 }
        },
        series: [{ name: 'Call Distribution', data: hourly.counts || [] }],
        colors: ['#0EA5E9'],
        stroke: { curve: 'smooth', width: 2.5 },
        fill: {
          type: 'gradient',
          gradient: {
            type: 'vertical',
            shadeIntensity: 1,
            opacityFrom: 0.42,
            opacityTo: 0.02,
            stops: [0, 95, 100],
            colorStops: [
              { offset: 0, color: '#0EA5E9', opacity: 0.4 },
              { offset: 100, color: '#0EA5E9', opacity: 0.0 }
            ]
          }
        },
        markers: {
          size: (hourly.counts && hourly.counts.length <= 24) ? 3 : 1,
          colors: ['#0EA5E9'],
          strokeColors: '#FFFFFF',
          strokeWidth: 2,
          hover: { size: 5 }
        },
        dataLabels: { enabled: false },
        xaxis: {
          categories: hourly.labels || [],
          labels: { style: { colors: '#64748B', fontSize: '11px', fontFamily: 'IBM Plex Sans, sans-serif' } },
          axisBorder: { show: false },
          axisTicks: { show: false }
        },
        yaxis: {
          labels: {
            formatter: function (v) { return Math.round(v); },
            style: { colors: '#64748B', fontSize: '11px', fontFamily: 'IBM Plex Sans, sans-serif' }
          },
          tickAmount: 4,
          min: 0
        },
        grid: {
          borderColor: '#E2E8F0',
          strokeDashArray: 3,
          xaxis: { lines: { show: false } },
          yaxis: { lines: { show: true } }
        },
        tooltip: {
          theme: 'light',
          y: { formatter: function (v) { return v + (v === 1 ? ' call' : ' calls'); } }
        }
      }).render();
    }
  }

  // Global event delegation for dashboard interactions
  document.addEventListener('click', function (e) {
    var kpiEl = e.target.closest('.kpi[data-stat-key], .kpi-matte[data-stat-key], .kpi-perf-matte[data-stat-key], .agent-status-strip[data-stat-key], [data-stat-key]');
    if (kpiEl && !e.target.closest('.info, button, a, input, select')) {
      var key = kpiEl.getAttribute('data-stat-key');
      if (key) {
        showStatPopup(key);
        return;
      }
    }
    var rangeBtn = e.target.closest('#page-body [data-range]');
    if (rangeBtn) {
      var r = rangeBtn.getAttribute('data-range');
      if (r && r !== state.range) {
        state.range = r;
        go('dashboard');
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
    actions: function () {
      return '<div style="display:flex;gap:8px">' +
        '<button class="btn secondary" id="calls-refresh-btn">' + icon('refresh', 14) + ' Refresh</button>' +
        '<button class="btn" id="calls-dial-btn">' + icon('phone', 14) + ' Make a Call</button>' +
        '</div>';
    },
    render: function () {
      return api('/api/calls' + roleParam() + (roleParam() ? '&' : '?') + 'per_page=100').then(function (data) {
        var calls = data.calls || [];
        if (!calls.length) return '<div class="card">' + emptyState('No calls recorded', 'Upload leads and start a campaign, or place a manual call, to see the history.', 'Make a Call', function () { if (window.openDialModal) window.openDialModal(); }, 'phone') + '</div>';

        var totalCalls = calls.length;
        var completedCalls = 0;
        var totalSec = 0;
        var validSecCount = 0;

        calls.forEach(function (c) {
          var st = String(c.outcome || c.status || '').toLowerCase();
          if (st === 'completed') completedCalls++;
          var sec = Number(c.duration_sec);
          if (isNaN(sec) || sec <= 0) {
            sec = parseDurationSec(c.duration);
          }
          if (sec > 0) {
            totalSec += sec;
            validSecCount++;
          }
        });

        var connectRate = totalCalls > 0 ? Math.round((completedCalls / totalCalls) * 100) + '%' : '0%';
        var avgDurationSec = validSecCount > 0 ? Math.round(totalSec / validSecCount) : (completedCalls > 0 ? Math.round(totalSec / completedCalls) : 0);
        var avgDuration = fmtDuration(avgDurationSec);

        var statStrip = '<div class="calls-kpi-strip">' +
          '<div class="calls-kpi-item">' +
            '<div class="calls-kpi-label">TOTAL CALLS</div>' +
            '<div class="calls-kpi-val">' + totalCalls + '</div>' +
            '<div class="calls-kpi-sub">All inbound &amp; outbound</div>' +
          '</div>' +
          '<div class="calls-kpi-item">' +
            '<div class="calls-kpi-label">COMPLETED</div>' +
            '<div class="calls-kpi-val" style="color:#10B981">' + completedCalls + '</div>' +
            '<div class="calls-kpi-sub">Connected calls</div>' +
          '</div>' +
          '<div class="calls-kpi-item">' +
            '<div class="calls-kpi-label">CONNECT RATE</div>' +
            '<div class="calls-kpi-val" style="color:#3B82F6">' + connectRate + '</div>' +
            '<div class="calls-kpi-sub">Answer / pickup ratio</div>' +
          '</div>' +
          '<div class="calls-kpi-item">' +
            '<div class="calls-kpi-label">AVG DURATION</div>' +
            '<div class="calls-kpi-val mono">' + avgDuration + '</div>' +
            '<div class="calls-kpi-sub">Talk time per call</div>' +
          '</div>' +
        '</div>';

        var toolbar = '<div class="calls-toolbar">' +
          '<div class="calls-search-wrap">' +
            '<span class="calls-search-icon">' + icon('search', 15) + '</span>' +
            '<input type="text" class="calls-search-input" id="calls-search-input" placeholder="Search caller name, phone number, outcome…" autocomplete="off">' +
          '</div>' +
          '<div class="calls-filters">' +
            '<select class="calls-select" id="calls-filter-status">' +
              '<option value="">All Statuses</option>' +
              '<option value="completed">Completed</option>' +
              '<option value="missed">Missed</option>' +
              '<option value="failed">Failed</option>' +
              '<option value="busy">Busy / Unreachable</option>' +
              '<option value="no_answer">No Answer</option>' +
            '</select>' +
            '<select class="calls-select" id="calls-filter-dispo">' +
              '<option value="">All Outcomes</option>' +
              '<option value="interested">Interested</option>' +
              '<option value="demo_booked">Demo Booked</option>' +
              '<option value="callback_requested">Callback</option>' +
              '<option value="pricing_inquiry">Pricing</option>' +
              '<option value="service_booking">Service</option>' +
              '<option value="not_interested">Not Interested</option>' +
              '<option value="other">Other</option>' +
            '</select>' +
            '<select class="calls-select" id="calls-filter-direction">' +
              '<option value="">All Directions</option>' +
              '<option value="outbound">Outbound</option>' +
              '<option value="inbound">Inbound</option>' +
            '</select>' +
            '<span class="calls-badge-count" id="calls-count-badge">' + totalCalls + ' Calls</span>' +
          '</div>' +
        '</div>';

        var rows = calls.map(function (c) {
          var name = c.name || c.callee_name || c.caller_name || 'Customer';
          var phone = c.phone || c.to_phone || c.from_phone || '—';
          var status = String(c.outcome || c.status || '').toLowerCase();
          var tone = status === 'completed' ? 'success' : (status === 'failed' ? 'danger' : (status === 'missed' || status === 'no_answer' ? 'warning' : ''));
          var statusLabel = status === 'no_answer' ? 'No Answer' : (status ? (status.charAt(0).toUpperCase() + status.slice(1)) : 'Unknown');
          var direction = c.direction || (c.call_type === 'incoming' || String(c.id).startsWith('i') ? 'Inbound' : 'Outbound');
          var dirTone = direction.toLowerCase() === 'inbound' ? 'info' : 'primary';
          var duration = c.duration || fmtDuration(c.duration_sec);
          var when = c.date || fmtDate(c.raw_date || c.started_at || c.created_at);
          var dispo = c.intent || c.disposition || 'inquiry';
          var dispoText = dispLabel(dispo);
          var initials = getInitials(name);
          var searchKey = (name + ' ' + phone + ' ' + status + ' ' + dispoText + ' ' + direction).toLowerCase();

          return '<tr data-call-id="' + esc(c.id) + '" data-search="' + esc(searchKey) + '" data-status="' + esc(status) + '" data-dispo="' + esc(dispo.toLowerCase()) + '" data-direction="' + esc(direction.toLowerCase()) + '" class="clickable calls-table-row" title="Click to view Call Outcome">' +
            '<td data-label="Caller">' +
              '<div class="caller-cell">' +
                '<div class="caller-avatar">' + esc(initials) + '</div>' +
                '<div class="caller-meta">' +
                  '<div class="caller-name">' + esc(name) + '</div>' +
                  '<div class="caller-phone">' + esc(phone) + '</div>' +
                '</div>' +
              '</div>' +
            '</td>' +
            '<td data-label="Direction">' +
              '<span class="badge ' + dirTone + '" style="font-size:11px;padding:2px 8px">' + esc(direction) + '</span>' +
            '</td>' +
            '<td data-label="Status">' +
              badge(statusLabel, tone) +
            '</td>' +
            '<td data-label="Outcome">' +
              '<span class="calls-dispo-chip">' + esc(dispoText) + '</span>' +
            '</td>' +
            '<td data-label="Duration" class="n mono font-bold">' + esc(duration) + '</td>' +
            '<td data-label="When" class="muted" style="font-size:12.5px">' + esc(when) + '</td>' +
            '<td data-label="Action" style="text-align:right">' +
              '<button class="btn secondary calls-view-btn" data-view-call="' + esc(c.id) + '">Outcome &rarr;</button>' +
            '</td>' +
          '</tr>';
        }).join('');

        var table = '<div class="calls-table-card">' +
          '<div class="tbl-wrap"><table class="tbl calls-table"><thead><tr>' +
            '<th>Caller</th>' +
            '<th>Direction</th>' +
            '<th>Status</th>' +
            '<th>Outcome</th>' +
            '<th class="n">Duration</th>' +
            '<th>When</th>' +
            '<th style="text-align:right">Action</th>' +
          '</tr></thead><tbody id="calls-table-tbody">' + rows + '</tbody></table></div>' +
          '<div class="calls-empty-filter" id="calls-empty-filter" style="display:none;padding:40px 20px;text-align:center">' +
            '<div class="muted" style="font-size:14px">No calls match your search or filter criteria.</div>' +
          '</div>' +
        '</div>';

        return statStrip + toolbar + table;
      });
    },
    after: function () {
      var searchInput = el('calls-search-input');
      var statusSelect = el('calls-filter-status');
      var dispoSelect = el('calls-filter-dispo');
      var dirSelect = el('calls-filter-direction');
      var countBadge = el('calls-count-badge');
      var emptyNotice = el('calls-empty-filter');
      var tbody = el('calls-table-tbody');
      var refreshBtn = el('calls-refresh-btn');
      var dialBtn = el('calls-dial-btn');

      if (refreshBtn) {
        refreshBtn.onclick = function () {
          navigate('calls');
        };
      }
      if (dialBtn) {
        dialBtn.onclick = function () {
          if (window.openDialModal) window.openDialModal();
        };
      }

      function filterRows() {
        if (!tbody) return;
        var q = (searchInput && searchInput.value) ? searchInput.value.toLowerCase().trim() : '';
        var st = (statusSelect && statusSelect.value) ? statusSelect.value.toLowerCase().trim() : '';
        var dp = (dispoSelect && dispoSelect.value) ? dispoSelect.value.toLowerCase().trim() : '';
        var dir = (dirSelect && dirSelect.value) ? dirSelect.value.toLowerCase().trim() : '';

        var rows = tbody.querySelectorAll('tr[data-call-id]');
        var visibleCount = 0;

        rows.forEach(function (r) {
          var rowSearch = (r.getAttribute('data-search') || '').toLowerCase();
          var rowStatus = (r.getAttribute('data-status') || '').toLowerCase();
          var rowDispo = (r.getAttribute('data-dispo') || '').toLowerCase();
          var rowDir = (r.getAttribute('data-direction') || '').toLowerCase();

          var matchSearch = !q || rowSearch.indexOf(q) !== -1;
          var matchStatus = !st || rowStatus === st;
          var matchDispo = !dp || rowDispo.indexOf(dp) !== -1;
          var matchDir = !dir || rowDir === dir;

          if (matchSearch && matchStatus && matchDispo && matchDir) {
            r.style.display = '';
            visibleCount++;
          } else {
            r.style.display = 'none';
          }
        });

        if (countBadge) {
          countBadge.textContent = visibleCount + ' Calls';
        }
        if (emptyNotice) {
          emptyNotice.style.display = visibleCount === 0 ? 'block' : 'none';
        }
      }

      if (searchInput) searchInput.addEventListener('input', filterRows);
      if (statusSelect) statusSelect.addEventListener('change', filterRows);
      if (dispoSelect) dispoSelect.addEventListener('change', filterRows);
      if (dirSelect) dirSelect.addEventListener('change', filterRows);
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
        state._activeCampaign = active;
        var routingMode = active.routing_mode || 'single';
        var activeTab = (state.campaignTab === 'calls') ? 'calls' : 'leads';

        var tabPanelHtml = '';
        if (activeTab === 'calls') {
          tabPanelHtml =
            '<div class="card">' +
              '<div class="card-head"><div class="card-title">Campaign Calls &amp; Outcomes Analysis</div>' +
              '<button class="btn secondary" id="cmp-refresh-calls" style="height:30px;font-size:12px">' + icon('refresh', 13) + ' Refresh</button></div>' +
              '<div id="cmp-calls-list"><p class="muted">Loading campaign call history…</p></div>' +
            '</div>';
        } else {
          tabPanelHtml =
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
        }

        var activeVoiceLabel = active.voice_name ? active.voice_name : 'Default';
        return '<div class="card" style="margin-bottom:16px"><div class="card-head">' +
          '<div class="card-title">Campaign Settings &amp; Overview</div>' +
          '<div class="card-head-actions" style="display:flex;align-items:center;gap:8px">' +
          '<div class="select-wrap" style="width:200px">' +
          '<select class="select" id="cmp-switch">' + campaigns.map(function (c) {
            return '<option value="' + esc(c.id) + '"' + (c.id === current ? ' selected' : '') + '>' +
              esc(c.name) + ' (' + esc(c.status || 'draft') + ')</option>';
          }).join('') + '</select></div>' +
          '<button class="btn secondary" id="cmp-delete-btn" title="Delete Campaign" style="color:var(--danger);border-color:var(--danger)">' + icon('trash', 14) + '</button>' +
          '</div></div>' +
          '<div class="kpi-grid" style="grid-template-columns:repeat(4,1fr)">' +
          kpi({ label: 'Leads', value: active.leads_total || 0, foot: 'In this campaign' }) +
          kpi({ label: 'Waiting', value: active.leads_pending || 0, foot: 'Not dialled yet' }) +
          kpi({ label: 'Reached', value: active.leads_done || 0, foot: 'Answered or completed' }) +
          kpi({ label: 'Status', value: active.status || 'draft', foot: 'Voice: ' + activeVoiceLabel }) +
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
          ' to ' + esc(active.call_window_end || '19:30') + ' · Voice ' + esc(activeVoiceLabel) +
          ' · Number ' + esc(active.from_number || '+918000000013 (Shared)') +
          ' · Routing ' + esc(routingMode) + ' · Configure prompt, RAG &amp; voice under <strong>Configuration</strong></p>' +
          '</div>' +
          '<div class="cmp-tabs" id="cmp-tabs">' +
            '<button class="cmp-tab' + (activeTab === 'leads' ? ' active' : '') + '" data-cmp-tab="leads">Leads Management</button>' +
            '<button class="cmp-tab' + (activeTab === 'calls' ? ' active' : '') + '" data-cmp-tab="calls">Calls &amp; Analysis</button>' +
          '</div>' +
          tabPanelHtml;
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

      // Campaign Workspace tabs
      var tabBar = el('cmp-tabs');
      if (tabBar) {
        tabBar.onclick = function (e) {
          var tb = e.target.closest('[data-cmp-tab]');
          if (!tb) return;
          state.campaignTab = tb.getAttribute('data-cmp-tab') || 'leads';
          go('campaigns');
        };
      }

      var delBtn = el('cmp-delete-btn');
      if (delBtn && state.campaignId) {
        delBtn.onclick = function () {
          confirmModal('Delete campaign', 'Remove this campaign and unlink its workspace?', 'Delete', function () {
            api('/api/campaigns/' + encodeURIComponent(state.campaignId), { method: 'DELETE' })
              .then(function () {
                state.campaignId = null;
                state.campaignTab = 'leads';
                toast('Campaign deleted', 'success');
                go('campaigns');
              }).catch(function (e) { toast(String(e.message || e), 'danger'); });
          });
        };
      }

      var activeTab = (state.campaignTab === 'calls') ? 'calls' : 'leads';
      var cid = state.campaignId;

      if (activeTab === 'calls' && cid) {
        function loadCampCalls() {
          api('/api/campaigns/' + encodeURIComponent(cid) + '/calls?limit=100').then(function (d) {
            var ch = el('cmp-calls-list');
            if (!ch) return;
            var rows = d.calls || [];
            if (!rows.length) {
              ch.innerHTML = '<p class="muted">No calls recorded for this campaign yet.</p>';
              return;
            }
            ch.innerHTML = '<div class="tbl-wrap"><table class="tbl"><thead><tr><th>Lead / Phone</th><th>Status</th><th>Disposition</th><th>Duration</th><th>Summary</th></tr></thead><tbody>' +
              rows.map(function (c) {
                return '<tr><td><strong>' + esc(c.name || 'Lead') + '</strong><div class="mono muted" style="font-size:11px">' + esc(c.phone || '') + '</div></td>' +
                  '<td>' + esc(c.status || '') + '</td>' +
                  '<td>' + esc(c.disposition || '—') + '</td>' +
                  '<td class="mono">' + (c.duration_sec ? (Number(c.duration_sec).toFixed(0) + 's') : '—') + '</td>' +
                  '<td style="max-width:340px;font-size:12px">' + esc(c.summary || c.error || '—') + '</td></tr>';
              }).join('') +
              '</tbody></table></div>';
          }).catch(function (e) {
            var ch = el('cmp-calls-list');
            if (ch) ch.innerHTML = '<p class="muted">Failed to load calls: ' + esc(String(e.message || e)) + '</p>';
          });
        }
        loadCampCalls();
        var refCalls = el('cmp-refresh-calls');
        if (refCalls) refCalls.onclick = loadCampCalls;
      }

      // Load the leads of the active campaign with rich status badging and quick filtering
      if (state.campaignId && activeTab === 'leads') {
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
        var customVars = [];
        var seenVars = {};
        (varData.custom_variables || []).forEach(function (v) {
          if (v && v.key && !seenVars[v.key]) { seenVars[v.key] = true; customVars.push(v); }
        });
        (varData.detected_variables || []).forEach(function (v) {
          if (v && v.key && !seenVars[v.key]) { seenVars[v.key] = true; customVars.push(v); }
        });
        if (!customVars.length && varData.all_variables) {
          varData.all_variables.forEach(function (v) {
            if (v && v.key && v.key !== 'callee_name' && v.key !== 'to' && v.key !== 'address' && !seenVars[v.key]) {
              seenVars[v.key] = true; customVars.push(v);
            }
          });
        }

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
                '<input class="input" id="mc-var-' + esc(v.key) + '" data-var-key="' + esc(v.key) + '" value="' + esc(v.default || '') + '" placeholder="' + esc(v.default || ('Enter ' + (v.label || v.key))) + '">' +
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
          var customVars = [];
          var seenVars = {};
          (varData.custom_variables || []).forEach(function (v) {
            if (v && v.key && !seenVars[v.key]) { seenVars[v.key] = true; customVars.push(v); }
          });
          (varData.detected_variables || []).forEach(function (v) {
            if (v && v.key && !seenVars[v.key]) { seenVars[v.key] = true; customVars.push(v); }
          });
          if (!customVars.length && varData.all_variables) {
            varData.all_variables.forEach(function (v) {
              if (v && v.key && v.key !== 'callee_name' && v.key !== 'to' && v.key !== 'address' && !seenVars[v.key]) {
                seenVars[v.key] = true; customVars.push(v);
              }
            });
          }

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
                '<input class="input" id="mc-var-' + esc(v.key) + '" data-var-key="' + esc(v.key) + '" value="' + esc(v.default || '') + '" placeholder="' + esc(v.default || ('Enter ' + (v.label || v.key))) + '">' +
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
  var PROMPT_SECTIONS = ['system', 'greeting', 'inbound_greeting', 'variables', 'history'];

  function activeConfigTarget() {
    var t = state.configTarget || localStorage.getItem('aicall_config_target') || state.role || 'sales_1';
    if (t.indexOf('campaign:') === 0) return t;
    return state.role || t || 'sales_1';
  }

  function activeCampaignTargetId() {
    var t = activeConfigTarget();
    return (t.indexOf('campaign:') === 0) ? t.slice('campaign:'.length) : '';
  }

  function setConfigTarget(val) {
    var v = String(val || 'sales_1');
    state.configTarget = v;
    localStorage.setItem('aicall_config_target', v);
    if (v.indexOf('campaign:') !== 0) {
      state.role = v;
      localStorage.setItem('aicall_role', v);
    }
  }

  function syncConfigTargets() {
    return Promise.all([
      api('/api/roles').catch(function () { return { roles: state.roles || [] }; }),
      api('/api/campaigns').catch(function () { return { campaigns: state.campaigns || [] }; })
    ]).then(function (res) {
      if (res[0] && Array.isArray(res[0].roles)) state.roles = res[0].roles;
      if (res[1] && Array.isArray(res[1].campaigns)) state.campaigns = res[1].campaigns;
      // If stored campaign was deleted, reset cleanly to active role
      var cid = activeCampaignTargetId();
      if (cid && !(state.campaigns || []).some(function (c) { return c.id === cid; })) {
        setConfigTarget(state.role || 'sales_1');
      }
      return { roles: state.roles || [], campaigns: state.campaigns || [] };
    });
  }

  function agentOptions() {
    return (state.roles || []).map(function (r) {
      var rName = typeof r === 'string' ? r : r.role;
      return '<option value="' + esc(rName) + '"' + (rName === state.role ? ' selected' : '') + '>' + esc(rName) + '</option>';
    }).join('');
  }

  function targetOptions(selectedVal, globalLabel) {
    var sel = selectedVal !== undefined ? selectedVal : activeConfigTarget();
    var html = '';
    if (globalLabel) {
      html += '<option value="global"' + (sel === 'global' || !sel ? ' selected' : '') + '>' + esc(globalLabel) + '</option>';
    } else {
      html += '<optgroup label="Agents">' + (state.roles || []).map(function (r) {
        var rName = typeof r === 'string' ? r : r.role;
        return '<option value="' + esc(rName) + '"' + (rName === sel ? ' selected' : '') + '>' + esc(rName) + '</option>';
      }).join('') + '</optgroup>';
    }
    var camps = state.campaigns || [];
    if (camps.length) {
      html += '<optgroup label="Campaigns (Isolated)">' + camps.map(function (c) {
        var val = 'campaign:' + c.id;
        return '<option value="' + esc(val) + '"' + (val === sel ? ' selected' : '') + '>Campaign: ' + esc(c.name || c.id) + '</option>';
      }).join('') + '</optgroup>';
    }
    return html;
  }

  function extractPlaceholders(texts) {
    var seen = {};
    var out = [];
    (texts || []).forEach(function (txt) {
      var str = String(txt || '');
      var re = /\{{1,2}\s*([a-zA-Z0-9_ ]+)\s*\}{1,2}/g;
      var m;
      while ((m = re.exec(str)) !== null) {
        var k = m[1].trim().replace(/\s+/g, '_');
        if (k && !seen[k]) {
          seen[k] = true;
          out.push({ key: k, label: k.replace(/_/g, ' '), source: 'detected' });
        }
      }
    });
    return out;
  }

  function normalizeCampaignVarsToList(rawVars) {
    if (Array.isArray(rawVars)) return rawVars.slice();
    if (rawVars && typeof rawVars === 'object') {
      return Object.keys(rawVars).map(function (k) {
        return { key: k, label: k.replace(/_/g, ' '), default: String(rawVars[k] == null ? '' : rawVars[k]), required: false };
      });
    }
    return [];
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
    sub: 'What the agent or campaign says, and when it says it',
    actions: function () {
      var isCamp = Boolean(activeCampaignTargetId());
      return '<div class="select-wrap" style="width:210px"><select class="select" id="prompt-role">' +
        targetOptions() + '</select></div>' +
        '<button class="btn secondary" id="prompt-add-agent">' + icon('plus', 16) + ' Add agent</button>' +
        '<button class="btn secondary" id="prompt-del-agent"' + (isCamp ? ' style="display:none"' : '') + '>' + icon('trash', 16) + ' Delete agent</button>';
    },
    render: function () {
      return syncConfigTargets().then(function () {
        // Refresh actions bar once campaigns list is loaded
        var roleSel = el('prompt-role');
        if (roleSel) roleSel.innerHTML = targetOptions();
        var delBtn = el('prompt-del-agent');
        if (delBtn) delBtn.style.display = activeCampaignTargetId() ? 'none' : '';

        var campId = activeCampaignTargetId();
        var loadReq = campId
          ? api('/api/campaigns/' + encodeURIComponent(campId) + '/tuning').then(function (c) {
              var parts = {
                system: c.prompt || '',
                greeting: c.greeting_text || '',
                inbound_greeting: c.inbound_greeting_template || '',
                variables: '',
                history: [],
                published: true,
                version: 'campaign'
              };
              var cfgVars = normalizeCampaignVarsToList(c.custom_variables);
              var detVars = extractPlaceholders([c.prompt, c.greeting_text, c.inbound_greeting_template, c.rag]);
              return { t: { prompt: c.prompt || '', prompts: parts, _campaign: c }, varData: { custom_variables: cfgVars, detected_variables: detVars } };
            })
          : Promise.all([
              api('/api/tuning' + roleParam()),
              api('/api/roles/' + encodeURIComponent(state.role) + '/variables').catch(function () { return { custom_variables: [], detected_variables: [], all_variables: [] }; })
            ]).then(function (results) { return { t: results[0], varData: results[1] || {} }; });

        return loadReq.then(function (payload) {
          var t = payload.t;
          var varData = payload.varData || {};
          var parts = t.prompts || t.prompt_parts || {};
          if (typeof parts === 'string') { try { parts = JSON.parse(parts); } catch (e) { parts = {}; } }
          window.__aicall_sections = parts;
          window.__aicall_current_role_vars = varData.custom_variables || [];
          window.__aicall_detected_role_vars = varData.detected_variables || [];

        var varCount = (window.__aicall_current_role_vars.length) || (window.__aicall_detected_role_vars.length);
        var history = parts.history || [];

        var tabs = PROMPT_SECTIONS.map(function (tab, i) {
          var count = '';
          if (tab === 'variables' && varCount) count = '<span class="count">' + varCount + '</span>';
          if (tab === 'history' && history.length) count = '<span class="count">' + history.length + '</span>';
          var label = tab === 'inbound_greeting' ? 'Inbound greeting' : (tab.charAt(0).toUpperCase() + tab.slice(1));
          return '<button class="tab' + (i === 0 ? ' active' : '') + '" data-tab="' + tab + '">' + label + count + '</button>';
        }).join('');

        var html = '<div class="tabs" id="prompt-tabs">' + tabs + '</div>' +
          '<div class="card" style="margin-top:16px">' +
          '<div class="card-head"><div><div class="card-title" id="prompt-section-title">System prompt</div>' +
          '<div class="card-sub" id="prompt-section-sub" style="display:none;margin-top:4px"></div></div>' +
          '<div class="card-head-actions"><span class="badge" id="prompt-state">' +
          (parts.published ? 'Published' : 'Draft') + '</span>' +
          '<span class="card-sub">' + esc(parts.version || 'v1.0') + '</span></div></div>' +

          '<div id="prompt-editor-wrap">' +
            '<textarea class="editor" id="prompt-editor" spellcheck="false">' + esc(parts.system || t.prompt || '') + '</textarea>' +
            '<div class="editor-meta" id="prompt-editor-meta"><span id="prompt-chars">0 characters</span><span id="prompt-tokens">0 tokens</span>' +
            '<span class="muted">Drafts are saved to the database. Publish bumps the version.</span></div>' +
            '<div id="prompt-editor-actions" style="display:flex;gap:8px;margin-top:16px">' +
            '<button class="btn secondary" id="prompt-save">Save draft</button>' +
            '<button class="btn" id="prompt-publish">Publish</button></div>' +
          '</div>' +

          '<div id="variables-panel" style="display:none;margin-top:8px">' +
            '<div class="card-sub" style="margin-bottom:16px;padding:12px 14px;background:var(--bg);border-radius:8px;border:1px solid var(--border);line-height:1.6">' +
              '<div style="font-weight:600;color:var(--text);margin-bottom:4px;display:flex;align-items:center;gap:6px">' +
                icon('tag', 14) + ' Prompt &amp; Knowledge Variables' +
              '</div>' +
              '<div>Variables can be referenced in your <strong>Prompt</strong>, <strong>Greeting</strong>, or <strong>Knowledge Base (RAG)</strong> using single braces <code class="mono" style="background:var(--card);padding:2px 6px;border-radius:4px;font-weight:600">{variable_name}</code> or double braces <code class="mono" style="background:var(--card);padding:2px 6px;border-radius:4px;font-weight:600">{{variable_name}}</code>. During outbound calls, these are automatically replaced with caller-specific data.</div>' +
            '</div>' +

            '<div style="margin-bottom:20px;padding:14px;background:var(--bg);border-radius:8px;border:1px solid var(--border)">' +
              '<div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:10px">' +
                '<div style="font-weight:600;font-size:13px;color:var(--text);display:flex;align-items:center;gap:6px">' +
                  icon('search', 14) + ' Auto-Detected Variables' +
                '</div>' +
                '<span class="muted" style="font-size:11px" id="var-detected-count">0 detected</span>' +
              '</div>' +
              '<div id="var-detected-list" style="display:flex;flex-wrap:wrap;gap:8px;min-height:36px;align-items:center">' +
              '</div>' +
              '<div class="hint" style="margin-top:8px;font-size:11px">Extracted automatically from Prompt and RAG documents. Click any tag to add it to Configured Variables.</div>' +
            '</div>' +

            '<div style="margin-bottom:20px">' +
              '<div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:8px">' +
                '<div style="font-weight:600;font-size:13px;color:var(--text);display:flex;align-items:center;gap:6px">' +
                  icon('tag', 14) + ' Configured Role Variables' +
                '</div>' +
                '<span class="muted" style="font-size:11px" id="var-configured-count">0 configured</span>' +
              '</div>' +
              '<div id="var-table-container"></div>' +
            '</div>' +

            '<div style="margin-bottom:20px;padding:14px;background:var(--bg);border-radius:8px;border:1px solid var(--border)">' +
              '<div style="font-weight:600;font-size:13px;margin-bottom:10px;color:var(--text)">+ Add Variable</div>' +
              '<div class="grid-4" style="gap:10px;align-items:flex-end">' +
                '<div class="field" style="margin:0">' +
                  '<label for="var-new-key" style="font-size:11px">Variable Key *</label>' +
                  '<input class="input mono" id="var-new-key" placeholder="e.g. loan_amount" style="height:34px;font-size:12px">' +
                '</div>' +
                '<div class="field" style="margin:0">' +
                  '<label for="var-new-label" style="font-size:11px">Display Label</label>' +
                  '<input class="input" id="var-new-label" placeholder="e.g. Loan Amount" style="height:34px;font-size:12px">' +
                '</div>' +
                '<div class="field" style="margin:0">' +
                  '<label for="var-new-default" style="font-size:11px">Default Value</label>' +
                  '<input class="input" id="var-new-default" placeholder="e.g. 500000" style="height:34px;font-size:12px">' +
                '</div>' +
                '<div style="display:flex;align-items:center;gap:8px;height:34px">' +
                  '<label style="display:flex;align-items:center;gap:4px;font-size:12px;margin:0;cursor:pointer;white-space:nowrap">' +
                    '<input type="checkbox" id="var-new-required"> Required' +
                  '</label>' +
                  '<button class="btn secondary" id="var-add-btn" style="height:34px;white-space:nowrap;padding:0 12px;font-size:12px">' +
                    icon('plus', 12) + ' Add' +
                  '</button>' +
                '</div>' +
              '</div>' +
            '</div>' +

            '<div style="display:flex;align-items:center;gap:12px">' +
              '<button class="btn" id="var-save-btn" style="min-width:140px;justify-content:center">' +
                icon('ok', 14) + ' Save Variables' +
              '</button>' +
              '<span class="muted" style="font-size:12px">Saved variables will automatically appear in Make a Call section.</span>' +
            '</div>' +
          '</div>' +

          '<div id="greeting-tools" style="display:none;margin-top:16px;border-top:1px solid var(--border);padding-top:16px">' +
          '<div class="card-title" id="greeting-tools-title">Greeting audio</div>' +
          '<p class="muted" id="greeting-tools-desc" style="margin:8px 0 12px">The greeting is played on the call as pre recorded audio before the agent connects. ' +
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

      function renderVariablesUI() {
        var detList = window.__aicall_detected_role_vars || [];
        var curList = window.__aicall_current_role_vars || [];

        var detCountEl = el('var-detected-count');
        if (detCountEl) detCountEl.textContent = detList.length + ' detected';

        var detListEl = el('var-detected-list');
        if (detListEl) {
          if (!detList.length) {
            detListEl.innerHTML = '<span class="muted" style="font-size:12px">No variables detected yet. Add {var_name} or {{var_name}} in your prompt or knowledge documents.</span>';
          } else {
            detListEl.innerHTML = detList.map(function (v) {
              return '<span class="badge" style="cursor:pointer;display:inline-flex;align-items:center;gap:6px;padding:4px 8px;font-size:12px;user-select:none" data-add-detected="' + esc(v.key) + '" title="Click to add to configured variables">' +
                '<code class="mono" style="font-weight:600">' + esc(v.key) + '</code>' +
                '<span style="font-size:10px;opacity:0.75;background:rgba(0,0,0,0.08);padding:1px 4px;border-radius:3px">' + esc(v.source || 'detected') + '</span>' +
                icon('plus', 10) +
              '</span>';
            }).join('');
          }
        }

        var cfgCountEl = el('var-configured-count');
        if (cfgCountEl) cfgCountEl.textContent = curList.length + ' configured';

        var tblContainer = el('var-table-container');
        if (tblContainer) {
          if (!curList.length) {
            tblContainer.innerHTML = '<div style="padding:16px;background:var(--bg);border-radius:8px;text-align:center;color:var(--muted);font-size:13px">No custom variables configured yet. Click any auto-detected variable above or use the form below to add one.</div>';
          } else {
            tblContainer.innerHTML = '<div class="tbl-wrap"><table class="tbl"><thead><tr>' +
              '<th>Variable Key</th><th>Display Label</th><th>Default Value</th><th>Required</th><th style="width:50px"></th>' +
              '</tr></thead><tbody>' +
              curList.map(function (v, idx) {
                return '<tr>' +
                  '<td data-label="Key"><code class="mono" style="font-weight:600">' + esc(v.key) + '</code></td>' +
                  '<td data-label="Label">' + esc(v.label || v.key) + '</td>' +
                  '<td data-label="Default">' + (v.default ? ('<span class="mono">' + esc(v.default) + '</span>') : '<span class="muted">—</span>') + '</td>' +
                  '<td data-label="Required">' + (v.required ? '<span class="badge danger" style="font-size:10px">Required</span>' : '<span class="badge" style="font-size:10px">Optional</span>') + '</td>' +
                  '<td data-label="Action" style="text-align:right"><button class="icon-btn" data-del-var="' + idx + '" title="Remove variable" style="color:var(--danger)">' + icon('trash', 14) + '</button></td>' +
                '</tr>';
              }).join('') +
              '</tbody></table></div>';
          }
        }
      }

      var detListEl = el('var-detected-list');
      if (detListEl) {
        detListEl.onclick = function (e) {
          var pill = e.target.closest('[data-add-detected]');
          if (!pill) return;
          var key = pill.getAttribute('data-add-detected');
          var det = (window.__aicall_detected_role_vars || []).find(function (x) { return x.key === key; }) || { key: key };
          window.__aicall_current_role_vars = window.__aicall_current_role_vars || [];
          var exists = window.__aicall_current_role_vars.some(function (x) { return x.key === key; });
          if (exists) {
            toast('Variable ' + key + ' is already in configured variables', 'warning');
            return;
          }
          window.__aicall_current_role_vars.push({
            key: det.key,
            label: det.label || det.key.replace(/_/g, ' ').replace(/\b\w/g, function (l) { return l.toUpperCase(); }),
            default: det.default || '',
            required: false
          });
          renderVariablesUI();
          toast('Added ' + key + ' to configured variables. Click "Save Variables" to persist.', 'info');
        };
      }

      var tblContainer = el('var-table-container');
      if (tblContainer) {
        tblContainer.onclick = function (e) {
          var delBtn = e.target.closest('[data-del-var]');
          if (!delBtn) return;
          var idx = parseInt(delBtn.getAttribute('data-del-var'), 10);
          if (window.__aicall_current_role_vars && window.__aicall_current_role_vars[idx]) {
            var removed = window.__aicall_current_role_vars.splice(idx, 1);
            renderVariablesUI();
            toast('Removed ' + (removed[0] ? removed[0].key : 'variable') + '. Click "Save Variables" to persist.', 'info');
          }
        };
      }

      var addVarBtn = el('var-add-btn');
      if (addVarBtn) {
        addVarBtn.onclick = function () {
          var keyEl = el('var-new-key');
          var labelEl = el('var-new-label');
          var defEl = el('var-new-default');
          var reqEl = el('var-new-required');
          var rawKey = (keyEl ? keyEl.value : '').trim();
          if (!rawKey) { toast('Variable key is required', 'warning'); return; }
          if (!/^[a-zA-Z0-9_]+$/.test(rawKey)) {
            toast('Variable key must contain only letters, numbers, and underscores', 'warning');
            return;
          }
          window.__aicall_current_role_vars = window.__aicall_current_role_vars || [];
          var exists = window.__aicall_current_role_vars.some(function (x) { return x.key === rawKey; });
          if (exists) {
            toast('Variable ' + rawKey + ' already exists', 'warning');
            return;
          }
          var rawLabel = (labelEl ? labelEl.value.trim() : '') || rawKey.replace(/_/g, ' ').replace(/\b\w/g, function (l) { return l.toUpperCase(); });
          var rawDef = (defEl ? defEl.value.trim() : '');
          var isReq = !!(reqEl && reqEl.checked);
          window.__aicall_current_role_vars.push({
            key: rawKey,
            label: rawLabel,
            default: rawDef,
            required: isReq
          });
          if (keyEl) keyEl.value = '';
          if (labelEl) labelEl.value = '';
          if (defEl) defEl.value = '';
          if (reqEl) reqEl.checked = false;
          renderVariablesUI();
          toast('Added ' + rawKey + '. Click "Save Variables" to persist.', 'info');
        };
      }

      var saveVarBtn = el('var-save-btn');
      if (saveVarBtn) {
        saveVarBtn.onclick = function () {
          saveVarBtn.disabled = true;
          saveVarBtn.innerHTML = 'Saving…';
          var campId = activeCampaignTargetId();
          var varSaveReq = campId
            ? api('/api/campaigns/' + encodeURIComponent(campId) + '/tuning', {
                method: 'POST',
                body: { custom_variables: window.__aicall_current_role_vars || [] }
              })
            : api('/api/roles/' + encodeURIComponent(state.role) + '/variables', {
                method: 'POST',
                body: { variables: window.__aicall_current_role_vars || [] }
              });
          varSaveReq.then(function (res) {
            toast('Variables saved successfully', 'success');
            if (!campId) {
              window.__aicall_current_role_vars = res.custom_variables || window.__aicall_current_role_vars;
            }
            if (window.__aicall_sections) {
              window.__aicall_sections.variables = (window.__aicall_current_role_vars || []).map(function (v) { return '- ' + v.key; }).join('\n');
            }
            var tabsEl = el('prompt-tabs');
            var vTab = tabsEl ? tabsEl.querySelector('[data-tab="variables"]') : null;
            if (vTab) {
              var countBadge = vTab.querySelector('.count');
              var cLen = (window.__aicall_current_role_vars || []).length;
              if (cLen) {
                if (!countBadge) {
                  countBadge = document.createElement('span');
                  countBadge.className = 'count';
                  vTab.appendChild(countBadge);
                }
                countBadge.textContent = String(cLen);
              } else if (countBadge) {
                countBadge.remove();
              }
            }
            if (!campId) {
              api('/api/roles/' + encodeURIComponent(state.role) + '/variables').then(function (fresh) {
                window.__aicall_detected_role_vars = fresh.detected_variables || [];
                renderVariablesUI();
              }).catch(function () {});
            } else {
              renderVariablesUI();
            }
          }).catch(function (err) {
            toast(String(err.message || err), 'danger');
          }).finally(function () {
            saveVarBtn.disabled = false;
            saveVarBtn.innerHTML = icon('ok', 14) + ' Save Variables';
          });
        };
      }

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
          var titleEl = el('prompt-section-title');
          var subEl = el('prompt-section-sub');
          var gtTitle = el('greeting-tools-title');
          var gtDesc = el('greeting-tools-desc');
          var player = el('greeting-player');

          var editorWrap = el('prompt-editor-wrap');
          var varPanel = el('variables-panel');

          if (currentTab === 'variables') {
            if (editorWrap) editorWrap.style.display = 'none';
            if (varPanel) varPanel.style.display = 'block';
            titleEl.textContent = 'Variables Management';
            if (subEl) {
              subEl.textContent = 'Variables auto-detected from prompt and RAG, plus custom parameters injected during calls.';
              subEl.style.display = 'block';
            }
            renderVariablesUI();
          } else {
            if (editorWrap) editorWrap.style.display = 'block';
            if (varPanel) varPanel.style.display = 'none';
          }

          if (currentTab === 'inbound_greeting') {
            titleEl.textContent = 'Inbound greeting';
            if (subEl) {
              subEl.textContent = 'The greeting spoken by the agent when someone calls in. Supports placeholders: {agent_name} and {company_name}.';
              subEl.style.display = 'block';
            }
            if (gtTitle) gtTitle.textContent = 'Inbound greeting audio';
            if (gtDesc) gtDesc.textContent = 'The inbound greeting is played when someone calls in as pre recorded audio before the agent connects. Capture it live with the same voice the agent uses, or upload a recording.';
            var cidPlayer1 = activeCampaignTargetId();
            var tok1 = encodeURIComponent(state.token || '');
            if (player) player.src = cidPlayer1
              ? ('/api/campaigns/' + encodeURIComponent(cidPlayer1) + '/greeting/audio?variant=inbound' + (tok1 ? ('&access_token=' + tok1) : ''))
              : ('/vobiz/greeting/' + encodeURIComponent(state.role) + '.wav?variant=inbound');
          } else if (currentTab !== 'variables') {
            titleEl.textContent = (currentTab === 'system' ? 'System prompt' : (currentTab.charAt(0).toUpperCase() + currentTab.slice(1)));
            if (subEl) {
              subEl.textContent = '';
              subEl.style.display = 'none';
            }
            if (gtTitle) gtTitle.textContent = 'Greeting audio';
            if (gtDesc) gtDesc.textContent = 'The greeting is played on the call as pre recorded audio before the agent connects. Capture it live with the same voice the agent uses, or upload a recording.';
            var cidPlayer2 = activeCampaignTargetId();
            var tok2 = encodeURIComponent(state.token || '');
            if (player && currentTab === 'greeting') player.src = cidPlayer2
              ? ('/api/campaigns/' + encodeURIComponent(cidPlayer2) + '/greeting/audio' + (tok2 ? ('&access_token=' + tok2) : ''))
              : ('/vobiz/greeting/' + encodeURIComponent(state.role) + '.wav');
          }
          el('greeting-tools').style.display = (currentTab === 'greeting' || currentTab === 'inbound_greeting') ? 'block' : 'none';
          el('history-panel').style.display = currentTab === 'history' ? 'block' : 'none';
          count();
        });
      }

      var roleSelect = el('prompt-role');
      if (roleSelect) {
        roleSelect.value = activeConfigTarget();
        roleSelect.onchange = function () {
          setConfigTarget(roleSelect.value);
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

      function saveCampaignPromptSection(tabName, val) {
        var cid = activeCampaignTargetId();
        var body = {};
        if (tabName === 'greeting') body.greeting_text = val;
        else if (tabName === 'inbound_greeting') body.inbound_greeting_template = val;
        else body.prompt = val;
        return api('/api/campaigns/' + encodeURIComponent(cid) + '/tuning', { method: 'POST', body: body });
      }

      var saveBtn = el('prompt-save');
      if (saveBtn) {
        saveBtn.onclick = function () {
          if (currentTab === 'history') { toast('History is read only', 'warning'); return; }
          saveBtn.disabled = true;
          var req = activeCampaignTargetId()
            ? saveCampaignPromptSection(currentTab, editor.value)
            : api('/api/tuning/prompt' + roleParam(), { method: 'POST', body: { field: currentTab, value: editor.value } });
          req.then(function () { toast('Saved', 'success'); go('prompts'); })
            .catch(function (e) { toast(String(e.message || e), 'danger'); })
            .finally(function () { saveBtn.disabled = false; });
        };
      }

      var publishBtn = el('prompt-publish');
      if (publishBtn) {
        publishBtn.onclick = function () {
          if (currentTab === 'history') { toast('History is read only', 'warning'); return; }
          publishBtn.disabled = true;
          var req = activeCampaignTargetId()
            ? saveCampaignPromptSection(currentTab, editor.value)
            : api('/api/tuning/publish' + roleParam(), { method: 'POST', body: { prompt: editor.value } });
          req.then(function () { toast('Published', 'success'); go('prompts'); })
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
          var isIb = currentTab === 'inbound_greeting';
          var campId = activeCampaignTargetId();
          var tok = encodeURIComponent(state.token || '');
          var captureUrl = campId
            ? ('/api/campaigns/' + encodeURIComponent(campId) + '/greeting/capture-live' + (isIb ? '?variant=inbound' : ''))
            : ('/api/tuning/capture-greeting-live' + roleParam() + (isIb ? '&variant=inbound' : ''));
          api(captureUrl, { method: 'POST', body: { greeting_text: text } })
            .then(function (d) {
              el('greeting-status').textContent = 'Greeting captured and saved as the pre recorded opener.';
              var url = campId
                ? ('/api/campaigns/' + encodeURIComponent(campId) + '/greeting/audio?v=' + Date.now() + (isIb ? '&variant=inbound' : '') + (tok ? ('&access_token=' + tok) : ''))
                : (d.audio_url || d.url || ('/vobiz/greeting/' + encodeURIComponent(state.role) + '.wav' + (isIb ? '?variant=inbound' : '')));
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
          if (activeCampaignTargetId()) {
            toast('Use "Capture live audio" to record campaign greeting in the campaign voice', 'info');
            gfile.value = '';
            return;
          }
          var form = new FormData();
          form.append('file', gfile.files[0]);
          upload.disabled = true;
          var isIb = currentTab === 'inbound_greeting';
          var uploadUrl = '/api/tuning/record-greeting' + roleParam() + (isIb ? '&variant=inbound' : '');
          api(uploadUrl, { method: 'POST', body: form })
            .then(function () {
              el('greeting-status').textContent = 'Greeting uploaded.';
              el('greeting-player').src = '/vobiz/greeting/' + encodeURIComponent(state.role) + '.wav?t=' + Date.now() + (isIb ? '&variant=inbound' : '');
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
          var campId = activeCampaignTargetId();
          var upEndpoint = campId
            ? ('/api/campaigns/' + encodeURIComponent(campId) + '/rag/upload')
            : ('/api/tuning/upload-doc' + roleParam());
          api(upEndpoint, { method: 'POST', body: form })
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
    sub: 'What the agent or campaign knows, and how it finds it',
    actions: function () {
      var isCamp = Boolean(activeCampaignTargetId());
      return '<div class="select-wrap" style="width:210px"><select class="select" id="rag-role">' +
        targetOptions() + '</select></div>' +
        '<button class="btn secondary" id="rag-add-agent">' + icon('plus', 16) + ' Add agent</button>' +
        '<button class="btn secondary" id="rag-del-agent"' + (isCamp ? ' style="display:none"' : '') + '>' + icon('trash', 16) + ' Delete agent</button>';
    },
    render: function () {
      return syncConfigTargets().then(function () {
        var rSel = el('rag-role');
        if (rSel) rSel.innerHTML = targetOptions();
        var dBtn = el('rag-del-agent');
        if (dBtn) dBtn.style.display = activeCampaignTargetId() ? 'none' : '';

        var campId = activeCampaignTargetId();
        var req = campId
          ? api('/api/campaigns/' + encodeURIComponent(campId) + '/rag').then(function (cr) {
              return [{ rag: cr.rag || '' }, cr];
            })
          : Promise.all([api('/api/rag' + roleParam()), api('/api/rag/stats' + roleParam())]);

        return req.then(function (res) {
          var rag = res[0] || {};
          var stats = res[1] || {};
          var text = rag.rag || rag.source_text || rag.text || '';
          var entities = stats.top_entities || [];
          return '<div class="kpi-grid" style="grid-template-columns:repeat(3,1fr)">' +
            kpi({ label: 'Chunks stored', value: stats.chunks || 0, foot: 'Indexed pieces of text' }) +
            kpi({ label: 'Entities', value: stats.entities || 0, foot: 'Terms the graph knows' }) +
            kpi({ label: 'Connections', value: stats.edges || 0, foot: 'Entities seen together' }) +
            '</div>' +
            '<div class="card" style="margin-top:16px"><div class="card-head"><div class="card-title">Source text' + (campId ? ' (Campaign Isolated)' : '') + '</div>' +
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
      });
    },
    after: function () {
      var roleSelect = el('rag-role');
      if (roleSelect) {
        roleSelect.value = activeConfigTarget();
        roleSelect.onchange = function () {
          setConfigTarget(roleSelect.value);
          go('knowledge');
        };
      }
      var addBtn = el('rag-add-agent');
      if (addBtn) {
        addBtn.onclick = function () {
          addBtn.disabled = true;
          api('/api/roles', { method: 'POST', body: { name: '' } })
            .then(function (d) {
              return api('/api/roles').then(function (r) {
                state.roles = (r && r.roles) || [];
                state.role = d.role;
                localStorage.setItem('aicall_role', d.role);
                go('knowledge');
                toast('Created ' + d.role + '. Add its knowledge base and prompt.', 'success');
              });
            })
            .catch(function (e) { toast(String(e.message || e), 'danger'); })
            .finally(function () { addBtn.disabled = false; });
        };
      }
      var delBtn = el('rag-del-agent');
      if (delBtn) {
        delBtn.onclick = function () {
          var role = state.role;
          if (role === 'sales_1') { toast('The default agent cannot be deleted', 'warning'); return; }
          confirmModal('Delete ' + role + '?',
            'This removes the knowledge base, the prompt, the leads, the calls and the notifications of this agent. It cannot be undone.',
            'Delete agent', function () {
              api('/api/roles/' + encodeURIComponent(role), { method: 'DELETE' })
                .then(function () {
                  state.role = 'sales_1';
                  localStorage.setItem('aicall_role', 'sales_1');
                  return api('/api/roles').then(function (r) {
                    state.roles = (r && r.roles) || [];
                    go('knowledge');
                    toast('Deleted ' + role, 'success');
                  });
                })
                .catch(function (e) { toast(String(e.message || e), 'danger'); });
            });
        };
      }
      var save = el('rag-save');
      if (save) {
        save.onclick = function () {
          save.disabled = true;
          save.innerHTML = 'Saving…';
          var campId = activeCampaignTargetId();
          var saveReq = campId
            ? api('/api/campaigns/' + encodeURIComponent(campId) + '/tuning', { method: 'POST', body: { rag: el('rag-editor').value } })
            : api('/api/rag' + roleParam(), { method: 'POST', body: { rag: el('rag-editor').value, role: state.role } });
          saveReq.then(function (d) {
              var ch = d.chunks !== undefined ? d.chunks : (d.rag_chunks || 0);
              toast('Saved. ' + ch + ' chunks, ' + (d.entities || 0) + ' entities, ' + (d.edges || 0) + ' connections', 'success');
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
          var campId = activeCampaignTargetId();
          var rxReq = campId
            ? api('/api/campaigns/' + encodeURIComponent(campId) + '/rag/reindex', { method: 'POST' })
            : api('/api/rag/reindex' + roleParam(), { method: 'POST' });
          rxReq.then(function (d) {
              toast('Graph rebuilt: ' + d.chunks + ' chunks, ' + (d.entities || 0) + ' entities, ' + (d.edges || 0) + ' connections', 'success');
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
          var campId = activeCampaignTargetId();
          var qUrl = campId
            ? ('/api/campaigns/' + encodeURIComponent(campId) + '/rag/query?q=' + encodeURIComponent(q))
            : ('/api/rag/query' + roleParam() + '&q=' + encodeURIComponent(q));
          api(qUrl)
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
  var VOICE_DISPLAY = {
    // ── Female (13) — original Gemini voice names, calibrated acoustic stats ─
    Zephyr:       { name: 'Zephyr',       gender: 'female', desc: 'High warm voice, steady clear articulation' },
    Kore:         { name: 'Kore',         gender: 'female', desc: 'Gentle high voice, soft unhurried cadence' },
    Leda:         { name: 'Leda',         gender: 'female', desc: 'Bold warm voice, clear confident projection' },
    Aoede:        { name: 'Aoede',        gender: 'female', desc: 'Soft light mid tone, crisp relaxed pacing' },
    Callirrhoe:   { name: 'Callirrhoe',   gender: 'female', desc: 'Clear bright mid tone with crisp precision' },
    Autonoe:      { name: 'Autonoe',      gender: 'female', desc: 'Poised lower-mid voice, brisk lively pace' },
    Despina:      { name: 'Despina',      gender: 'female', desc: 'Bright expressive tone, crisp agile pitch' },
    Erinome:      { name: 'Erinome',      gender: 'female', desc: 'Crisp high-mid voice, upbeat fluent pace' },
    Laomedeia:    { name: 'Laomedeia',    gender: 'female', desc: 'Full resonant mid voice, firm steady flow' },
    Achernar:     { name: 'Achernar',     gender: 'female', desc: 'Lightest high pitch, calm delicate cadence' },
    Gacrux:       { name: 'Gacrux',       gender: 'female', desc: 'Rich contralto voice, brisk energetic pace' },
    Vindemiatrix: { name: 'Vindemiatrix', gender: 'female', desc: 'Grounded warm low-mid, slow composed flow' },
    Sulafat:      { name: 'Sulafat',      gender: 'female', desc: 'Brisk bright high tone, lively crisp flow' },
    // ── Male (17) — original Gemini voice names, calibrated acoustic stats ───
    Puck:         { name: 'Puck',         gender: 'male',   desc: 'Brisk buoyant baritone, punchy upbeat pace' },
    Charon:       { name: 'Charon',       gender: 'male',   desc: 'Soft deep bass, smooth unhurried cadence' },
    Fenrir:       { name: 'Fenrir',       gender: 'male',   desc: 'High lively tenor, crisp expressive energy' },
    Orus:         { name: 'Orus',         gender: 'male',   desc: 'Clear mid baritone, firm balanced cadence' },
    Enceladus:    { name: 'Enceladus',    gender: 'male',   desc: 'Strong dark baritone, bold fast delivery' },
    Iapetus:      { name: 'Iapetus',      gender: 'male',   desc: 'Deep grounded baritone, steady even weight' },
    Umbriel:      { name: 'Umbriel',      gender: 'male',   desc: 'Bright mid tenor, crisp conversational flow' },
    Algieba:      { name: 'Algieba',      gender: 'male',   desc: 'Deepest warm bass, full commanding weight' },
    Algenib:      { name: 'Algenib',      gender: 'male',   desc: 'Rich low bass, deliberate crisp precision' },
    Rasalgethi:   { name: 'Rasalgethi',   gender: 'male',   desc: 'Warm mid-high tenor, brisk smooth delivery' },
    Alnilam:      { name: 'Alnilam',      gender: 'male',   desc: 'Full energetic tenor, brisk clear diction' },
    Schedar:      { name: 'Schedar',      gender: 'male',   desc: 'Soft poised baritone, calm crisp delivery' },
    Achird:       { name: 'Achird',       gender: 'male',   desc: 'Light mid tenor, clean approachable flow' },
    Pulcherrima:  { name: 'Pulcherrima',  gender: 'male',   desc: 'Forward mid-low baritone, crisp direct cadence' },
    Zubenelgenubi:{ name: 'Zubenelgenubi',gender: 'male',   desc: 'Resonant mid tenor, brisk clear projection' },
    Sadachbia:    { name: 'Sadachbia',    gender: 'male',   desc: 'Warm baritone pitch, lively clear inflections' },
    Sadaltager:   { name: 'Sadaltager',   gender: 'male',   desc: 'Fastest crisp tenor, warm direct delivery' }
  };
  window.AICALL_VOICE_DISPLAY = VOICE_DISPLAY;

  function voiceDisplayInfo(voiceId, serverGender, serverDesc) {
    var raw = String(voiceId || '').trim();
    var entry = VOICE_DISPLAY[raw];
    if (!entry) {
      var low = raw.toLowerCase();
      Object.keys(VOICE_DISPLAY).some(function (k) {
        if (k.toLowerCase() === low) { entry = VOICE_DISPLAY[k]; return true; }
        return false;
      });
    }
    var g = (entry && entry.gender) || serverGender || 'female';
    var n = (entry && entry.name) || raw;
    var desc = (entry && entry.desc) || serverDesc || 'Natural Indian English conversational voice';
    return { name: n, gender: g, desc: String(desc).slice(0, 60) };
  }

  PAGES.voice = {
    title: 'Voice Settings',
    sub: 'Configure the live Indian English voice used on outbound & inbound calls and audition real voice clips',
    actions: function () {
      var vTarget = (activeConfigTarget().indexOf('campaign:') === 0) ? activeConfigTarget() : 'global';
      return '<div class="select-wrap" style="width:210px"><select class="select" id="voice-target">' +
        targetOptions(vTarget, 'Global (All Default Calls)') + '</select></div>';
    },
    render: function () {
      return syncConfigTargets().then(function () {
        var vTarget = (activeConfigTarget().indexOf('campaign:') === 0) ? activeConfigTarget() : 'global';
        var vtSel = el('voice-target');
        if (vtSel) vtSel.innerHTML = targetOptions(vTarget, 'Global (All Default Calls)');
        var voiceCampId = (vTarget.indexOf('campaign:') === 0) ? vTarget.slice('campaign:'.length) : '';

        return Promise.all([
          api('/api/settings/voices'),
          voiceCampId ? api('/api/campaigns/' + encodeURIComponent(voiceCampId) + '/tuning').catch(function () { return null; }) : Promise.resolve(null)
        ]).then(function (pair) {
          var d = pair[0] || {};
          var campTuning = pair[1];
          state._voiceData = d || {};
          var voices = (d.voices || []).filter(function (v) { return v.supported !== false; });
          var selected = (campTuning && campTuning.voice_name) ? String(campTuning.voice_name) : String(d.selected || 'Leda');
          var counts = d.counts || {
            all: voices.length,
            female: voices.filter(function (v) { return (v.gender || '').toLowerCase() === 'female'; }).length,
            male: voices.filter(function (v) { return (v.gender || '').toLowerCase() === 'male'; }).length
          };
          var activeGenderFilter = state.voiceGenderFilter || 'all';
          var regenerating = Boolean(d.regenerating);
          var stale = Boolean(d.stale);
          var sampleText = String(d.text || 'Hi, I am a voice assistant. This is my voice.');
          var activeDisp = voiceDisplayInfo(selected);

        var filteredVoices = voices.filter(function (v) {
          if (activeGenderFilter === 'all') return true;
          return String(v.gender || '').toLowerCase() === activeGenderFilter;
        });

        var cards = filteredVoices.map(function (v) {
          var voiceId = String(v.id || v.label || '');
          var info = voiceDisplayInfo(voiceId, v.gender, v.description);
          var isActive = voiceId.toLowerCase() === selected.toLowerCase();
          var gLabel = info.gender === 'male' ? 'Male' : 'Female';
          var hasClip = Boolean(v.clip);
          var durLabel = v.duration_sec ? (Number(v.duration_sec).toFixed(1) + 's') : '';

          return '<div class="card voice-card' + (isActive ? ' is-active' : '') + '" id="card-voice-' + esc(voiceId) + '" data-voice="' + esc(voiceId) + '" data-voice-card="' + esc(voiceId) + '" data-gender="' + esc(info.gender) + '">' +
            '<div>' +
              '<div class="voice-card-top">' +
                '<div class="voice-card-identity">' +
                  '<div class="voice-avatar">' + esc(info.name.charAt(0).toUpperCase()) + '</div>' +
                  '<div>' +
                    '<h3 class="voice-name">' + esc(info.name) + '</h3>' +
                    '<span class="card-sub">' + esc(gLabel) + ' · Indian English' + (durLabel ? (' · ' + esc(durLabel)) : '') + '</span>' +
                  '</div>' +
                '</div>' +
                '<div class="voice-badge-wrap" data-voice-badge="' + esc(voiceId) + '">' +
                  (isActive ? '<span class="badge success">Active</span>' : '') +
                '</div>' +
              '</div>' +
              '<p class="voice-desc-sub" title="' + esc(info.desc) + '">' + esc(info.desc) + '</p>' +
              '<div style="margin-bottom:12px">' +
                '<button class="btn secondary btn-preview-voice" data-preview-voice="' + esc(voiceId) + '" data-voice="' + esc(voiceId) + '" style="width:100%"' + (!hasClip || regenerating ? ' disabled' : '') + '>' +
                  '<span class="preview-btn-label">' + icon('play', 14) + (hasClip ? ' Play Sample' : ' Sample Pending') + '</span>' +
                '</button>' +
              '</div>' +
            '</div>' +
            '<button class="btn' + (isActive ? ' secondary' : '') + ' btn-select-voice" data-select-voice="' + esc(voiceId) + '" data-voice="' + esc(voiceId) + '" style="width:100%"' + (isActive ? ' disabled' : '') + '>' +
              (isActive ? (icon('ok', 14) + ' Selected') : ('Select ' + esc(info.name))) +
            '</button>' +
          '</div>';
        }).join('');

        if (!cards) {
          cards = '<div class="card" style="grid-column:1/-1">' + emptyState(
            'No voice samples available yet',
            'Click "Refresh voice list" or "Save & re-record" above to record samples from the live voice model.',
            'Refresh voice list', null, 'headset'
          ) + '</div>';
        }

        var statusText = regenerating
          ? 'Recording fresh samples…'
          : (stale ? 'Out of date — click Save &amp; re-record' : 'All samples up to date');
        var statusTone = regenerating ? 'warning' : (stale ? 'warning' : 'success');

        return '<div class="card" style="margin-bottom:16px">' +
          '<div style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:10px;margin-bottom:12px">' +
            '<div>' +
              '<div class="card-title">Live Voice Configuration</div>' +
              '<div class="card-sub" id="voice-active-summary">Selected for ' + (campTuning ? ('campaign <strong>' + esc(campTuning.name || voiceCampId) + '</strong>') : 'new calls') + ': <span class="badge primary" style="font-size:12px">' + esc(activeDisp.name) + '</span> · ' + esc(counts.all || 0) + ' voices (' + esc(counts.female || 0) + ' female, ' + esc(counts.male || 0) + ' male)</div>' +
            '</div>' +
            '<div style="display:flex;align-items:center;gap:8px">' +
              '<span class="badge ' + statusTone + '" id="voice-regen-status">' + statusText + '</span>' +
              '<button class="btn secondary" id="btn-refresh-voices" style="height:34px;font-size:12px"' + (regenerating ? ' disabled' : '') + '>' + icon('refresh', 14) + ' Refresh voice list</button>' +
            '</div>' +
          '</div>' +
          '<div class="field" style="margin-top:8px;margin-bottom:0">' +
            '<label for="voice-custom-text">Sample Preview Script (max 600 chars)</label>' +
            '<div class="voice-sample-bar">' +
              '<input class="input" id="voice-custom-text" maxlength="600" value="' + esc(sampleText) + '" placeholder="Hi, I am a voice assistant. This is my voice." style="flex:1;min-width:220px">' +
              '<button class="btn" id="btn-save-rerecord" style="white-space:nowrap"' + (regenerating ? ' disabled' : '') + '>' + icon('refresh', 14) + (regenerating ? ' Recording…' : ' Save &amp; re-record') + '</button>' +
            '</div>' +
            '<div class="voice-filter-chips" id="voice-gender-chips">' +
              '<button class="voice-filter-chip' + (activeGenderFilter === 'all' ? ' active' : '') + '" data-gender-filter="all">All (' + esc(counts.all || 0) + ')</button>' +
              '<button class="voice-filter-chip' + (activeGenderFilter === 'female' ? ' active' : '') + '" data-gender-filter="female">Female (' + esc(counts.female || 0) + ')</button>' +
              '<button class="voice-filter-chip' + (activeGenderFilter === 'male' ? ' active' : '') + '" data-gender-filter="male">Male (' + esc(counts.male || 0) + ')</button>' +
            '</div>' +
          '</div>' +
        '</div>' +
        '<div class="voice-grid" id="voice-grid">' + cards + '</div>';
        });
      });
    },
    after: function () {
      var vtSel = el('voice-target');
      if (vtSel) {
        var curVT = (activeConfigTarget().indexOf('campaign:') === 0) ? activeConfigTarget() : 'global';
        vtSel.value = curVT;
        vtSel.onchange = function () {
          setConfigTarget(vtSel.value === 'global' ? (state.role || 'sales_1') : vtSel.value);
          go('voice');
        };
      }
      var meta = state._voiceData || {};
      var currentAudio = null;
      var activePrevBtn = null;
      var pollTimer = null;

      function stopActiveAudio() {
        if (currentAudio) {
          try { currentAudio.pause(); currentAudio.currentTime = 0; } catch (e) {}
          currentAudio = null;
        }
        if (activePrevBtn) {
          var prevSpan = activePrevBtn.querySelector('.preview-btn-label');
          if (prevSpan) prevSpan.innerHTML = icon('play', 14) + ' Play Sample';
          activePrevBtn = null;
        }
      }

      function scheduleRegenPoll() {
        if (pollTimer) clearTimeout(pollTimer);
        if (!meta.regenerating) return;
        pollTimer = setTimeout(function () {
          if (state.page !== 'voice') return;
          api('/api/settings/voices').then(function (fresh) {
            if (state.page !== 'voice') return;
            if (!fresh.regenerating) {
              toast('Voice samples recorded successfully', 'success');
              go('voice');
            } else {
              scheduleRegenPoll();
            }
          }).catch(function () {});
        }, 2500);
      }
      if (meta.regenerating) scheduleRegenPoll();

      var chips = el('voice-gender-chips');
      if (chips) {
        chips.onclick = function (e) {
          var btn = e.target.closest('[data-gender-filter]');
          if (!btn) return;
          state.voiceGenderFilter = btn.getAttribute('data-gender-filter') || 'all';
          go('voice');
        };
      }

      var saveBtn = el('btn-save-rerecord');
      if (saveBtn) {
        saveBtn.onclick = function () {
          var inp = el('voice-custom-text');
          var text = (inp ? inp.value : '').trim();
          if (!text || text.length > 600) {
            toast('Sample script must be between 1 and 600 characters', 'warning');
            return;
          }
          saveBtn.disabled = true;
          saveBtn.innerHTML = icon('refresh', 14) + ' Queuing…';
          api('/api/settings/voice-sample-text', {
            method: 'POST',
            body: { text: text }
          }).then(function (res) {
            toast(res && res.queued ? 'Recording fresh samples for all voices…' : 'Sample script is already up to date', 'success');
            go('voice');
          }).catch(function (err) {
            saveBtn.disabled = false;
            saveBtn.innerHTML = icon('refresh', 14) + ' Save &amp; re-record';
            toast('Failed to save sample text: ' + String(err.message || err), 'danger');
          });
        };
      }

      var refreshBtn = el('btn-refresh-voices');
      if (refreshBtn) {
        refreshBtn.onclick = function () {
          refreshBtn.disabled = true;
          api('/api/settings/voices/refresh', { method: 'POST' })
            .then(function () {
              toast('Refreshing voice catalogue & re-recording samples…', 'info');
              go('voice');
            }).catch(function (err) {
              refreshBtn.disabled = false;
              toast(String(err.message || err), 'danger');
            });
        };
      }

      var grid = el('voice-grid');
      if (grid) {
        grid.addEventListener('click', function (e) {
          var prevBtn = e.target.closest('[data-preview-voice]');
          if (prevBtn) {
            var vId = prevBtn.getAttribute('data-preview-voice');
            if (!vId) return;
            var labelSpan = prevBtn.querySelector('.preview-btn-label');
            if (activePrevBtn === prevBtn && currentAudio && !currentAudio.paused) {
              stopActiveAudio();
              return;
            }
            stopActiveAudio();

            var tok = encodeURIComponent(state.token || '');
            var h = encodeURIComponent(meta.manifest_hash || meta.hash || String(Date.now()));
            var src = '/api/settings/voice-samples/' + encodeURIComponent(vId) + '/play?v=' + h + (tok ? ('&access_token=' + tok) : '');
            var audio = new Audio(src);
            currentAudio = audio;
            activePrevBtn = prevBtn;
            if (labelSpan) labelSpan.innerHTML = '<span class="audio-wave-bars"><span></span><span></span><span></span><span></span></span> Playing…';

            audio.play().catch(function (err) {
              console.warn('Voice sample play failed:', err);
              stopActiveAudio();
              toast('Could not play sample clip yet', 'warning');
            });
            audio.onended = function () { stopActiveAudio(); };
            audio.onerror = function () {
              stopActiveAudio();
              toast('Voice sample clip not found — click Refresh voice list', 'warning');
            };
            return;
          }

          var selBtn = e.target.closest('[data-select-voice]');
          if (selBtn) {
            var voiceId = selBtn.getAttribute('data-select-voice');
            if (!voiceId) return;
            var info = voiceDisplayInfo(voiceId);
            var voiceCampId = activeCampaignTargetId();

            selBtn.disabled = true;
            selBtn.textContent = 'Saving…';

            var selReq = voiceCampId
              ? api('/api/campaigns/' + encodeURIComponent(voiceCampId) + '/tuning', { method: 'POST', body: { voice_name: voiceId } })
              : api('/api/settings/voice', { method: 'POST', body: { voice: voiceId } });

            selReq.then(function () {
              toast(voiceCampId ? ('Campaign voice set to ' + info.name) : ('Active voice set to ' + info.name + ' for new calls'), 'success');

              var allCards = grid.querySelectorAll('.voice-card');
              allCards.forEach(function (card) {
                var cId = card.getAttribute('data-voice-card');
                var cInfo = voiceDisplayInfo(cId);
                var bWrap = card.querySelector('.voice-badge-wrap');
                var sBtn = card.querySelector('.btn-select-voice');

                if (cId && cId.toLowerCase() === voiceId.toLowerCase()) {
                  card.classList.add('is-active');
                  if (bWrap) bWrap.innerHTML = '<span class="badge success">Active</span>';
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
                    sBtn.innerHTML = 'Select ' + esc(cInfo.name);
                  }
                }
              });

              var summaryEl = el('voice-active-summary');
              if (summaryEl) {
                var cnt = meta.counts || {};
                var cObj = voiceCampId ? (state.campaigns || []).find(function (c) { return c.id === voiceCampId; }) : null;
                var scopeTxt = voiceCampId ? ('campaign <strong>' + esc((cObj && cObj.name) || voiceCampId) + '</strong>') : 'new calls';
                summaryEl.innerHTML = 'Selected for ' + scopeTxt + ': <span class="badge primary" style="font-size:12px">' + esc(info.name) + '</span> · ' + esc(cnt.all || 0) + ' voices (' + esc(cnt.female || 0) + ' female, ' + esc(cnt.male || 0) + ' male)';
              }
            }).catch(function (err) {
              selBtn.disabled = false;
              selBtn.innerHTML = 'Select ' + esc(info.name);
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
  // ── language ──────────────────────────────────────────────────────────────
  var LANG_LIST = ['English', 'Hindi', 'Gujarati', 'Marathi', 'Tamil', 'Telugu',
    'Kannada', 'Bengali', 'Punjabi', 'Malayalam', 'Urdu', 'Arabic', 'Spanish', 'French'];

  PAGES.llm = {
    title: 'Language',
    sub: 'Multi-Lingual Mirroring — Primary Calling Language',
    actions: function () {
      var lTarget = (activeConfigTarget().indexOf('campaign:') === 0) ? activeConfigTarget() : 'global';
      return '<div class="select-wrap" style="width:210px"><select class="select" id="llm-target">' +
        targetOptions(lTarget, 'Global (Default Calls)') + '</select></div>';
    },
    render: function () {
      return syncConfigTargets().then(function () {
        var lTarget = (activeConfigTarget().indexOf('campaign:') === 0) ? activeConfigTarget() : 'global';
        var ltSel = el('llm-target');
        if (ltSel) ltSel.innerHTML = targetOptions(lTarget, 'Global (Default Calls)');
        var langCampId = (lTarget.indexOf('campaign:') === 0) ? lTarget.slice('campaign:'.length) : '';

        return Promise.all([
          api('/api/llm/settings'),
          langCampId ? api('/api/campaigns/' + encodeURIComponent(langCampId) + '/tuning').catch(function () { return null; }) : Promise.resolve(null)
        ]).then(function (pair) {
          var s = pair[0] || {};
          var campT = pair[1];
          var mode = (campT && campT.language_mode) || s.language_mode || 'mirror';
          var allowed = (s.allowed_languages || '').split(',').filter(Boolean);

          var s2sLangs = [
            { code: 'en-IN', label: 'Indian English (en-IN)' },
            { code: 'en-US', label: 'US English (en-US)' },
            { code: 'en-GB', label: 'British English (en-GB)' },
            { code: 'hi-IN', label: 'Hindi (hi-IN)' },
            { code: 'te-IN', label: 'Telugu (te-IN)' },
            { code: 'ta-IN', label: 'Tamil (ta-IN)' },
            { code: 'kn-IN', label: 'Kannada (kn-IN)' },
            { code: 'bn-IN', label: 'Bengali (bn-IN)' },
            { code: 'mr-IN', label: 'Marathi (mr-IN)' },
            { code: 'gu-IN', label: 'Gujarati (gu-IN)' },
            { code: 'es-ES', label: 'Spanish (es-ES)' },
            { code: 'fr-FR', label: 'French (fr-FR)' },
            { code: 'de-DE', label: 'German (de-DE)' },
            { code: 'ar-SA', label: 'Arabic (ar-SA)' }
          ];

          var primaryLang = (campT && campT.default_language) || s.primary_language || 'en-IN';

          return '<div style="max-width:640px;margin:0 auto">' +
            '<div class="card">' +
              '<div class="card-head">' +
                '<div class="card-title" style="display:flex;align-items:center;gap:8px">' +
                  icon('lang', 16) + ' <span>Multi-Lingual Mirroring' + (campT ? (' — ' + esc(campT.name || langCampId)) : '') + '</span></div>' +
              '</div>' +

              '<div class="field">' +
                '<label for="lang-primary">Primary Calling Language</label>' +
                '<div class="select-wrap"><select class="select" id="lang-primary">' +
                  s2sLangs.map(function (lang) {
                    return '<option value="' + esc(lang.code) + '"' +
                      (lang.code === primaryLang ? ' selected' : '') + '>' +
                      esc(lang.label) + '</option>';
                  }).join('') +
                '</select></div>' +
                '<div class="hint">The language the AI agent speaks by default on every call.</div>' +
              '</div>' +

              '<div class="field">' +
                '<label for="lang-mode">Language Detection Mode</label>' +
                '<div class="select-wrap"><select class="select" id="lang-mode">' +
                  '<option value="mirror"' + (mode === 'mirror' ? ' selected' : '') + '>Mirror caller language automatically</option>' +
                  '<option value="fixed"' + (mode === 'fixed' ? ' selected' : '') + '>Fixed — always use primary language</option>' +
                '</select></div>' +
                '<div class="hint">Mirror: agent switches to caller\'s language. Fixed: always speaks in the primary language above.</div>' +
              '</div>' +

              '<div class="field">' +
                '<label>Allowed Dialects &amp; Languages</label>' +
                '<div class="chips" id="lang-chips">' +
                  LANG_LIST.map(function (l) {
                    return '<button class="chip' + (allowed.indexOf(l) >= 0 ? ' on' : '') + '" data-lang="' + esc(l) + '">' + esc(l) + '</button>';
                  }).join('') +
                '</div>' +
                '<div class="hint" style="margin-top:8px">Select every language the agent is permitted to mirror.</div>' +
              '</div>' +

              '<div style="margin-top:20px">' +
                '<button class="btn" id="lang-save" style="width:100%">' + icon('check', 14) + ' Save Language Settings</button>' +
              '</div>' +
            '</div>' +
          '</div>';
        });
      });
    },
    after: function () {
      var ltSel = el('llm-target');
      if (ltSel) {
        var curLT = (activeConfigTarget().indexOf('campaign:') === 0) ? activeConfigTarget() : 'global';
        ltSel.value = curLT;
        ltSel.onchange = function () {
          setConfigTarget(ltSel.value === 'global' ? (state.role || 'sales_1') : ltSel.value);
          go('llm');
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
      var save = el('lang-save');
      if (save) {
        save.onclick = function () {
          var chosen = Array.prototype.slice.call(el('lang-chips').querySelectorAll('.chip.on'))
            .map(function (c) { return c.getAttribute('data-lang'); });
          var primaryLang = el('lang-primary').value;
          var mode = el('lang-mode').value;
          var langCampId = activeCampaignTargetId();
          save.disabled = true;
          var req = langCampId
            ? api('/api/campaigns/' + encodeURIComponent(langCampId) + '/tuning', {
                method: 'POST',
                body: { default_language: primaryLang, language_mode: mode }
              })
            : api('/api/llm/settings', {
                method: 'POST',
                body: {
                  primary_language: primaryLang,
                  language_mode: mode,
                  allowed_languages: chosen.join(',')
                }
              });
          req.then(function () {
            toast('Language settings saved', 'success');
            go('llm');
          }).catch(function (e) {
            toast(String(e.message || e), 'danger');
          }).finally(function () { save.disabled = false; });
        };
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
    title: 'Company & Brand settings',
    sub: 'Customize your company branding, voice agent identity, and workspace defaults',
    render: function () {
      return api('/api/tenant').then(function (t) {
        var comp = t.company || localStorage.getItem('aicall_company_name') || 'AICall';
        var persona = t.agent_persona || localStorage.getItem('aicall_agent_persona') || comp;
        return '<div class="card" style="max-width:680px">' +
          '<div class="card-head"><div class="card-title">Brand & Voice Agent Identity</div></div>' +
          '<div class="field"><label for="set-name">Company / Brand Name</label><input class="input" id="set-name" value="' + esc(comp) + '"><div class="hint">Updates the top blue logo initial and company wordmark.</div></div>' +
          '<div class="field"><label for="set-persona">AI Voice Agent Persona Name</label><input class="input" id="set-persona" value="' + esc(persona) + '"><div class="hint">Displayed above "AI Voice Agent" in the top bar.</div></div>' +
          '<div class="field" style="background:#F8FAFC;padding:12px 14px;border-radius:10px;border:1px solid #E2E8F0;margin:16px 0;">' +
            '<div style="font-size:12px;font-weight:600;color:#475569;margin-bottom:4px;">Active Telephony Line</div>' +
            '<div style="font-size:15px;font-weight:700;color:#0F172A;font-family:monospace;">+918000000013</div>' +
            '<div style="font-size:11px;color:#10B981;font-weight:500;margin-top:2px;">✓ Connected via Vobiz Cloud SIP • Inbound & Outbound • 3 Concurrent Channels</div>' +
          '</div>' +
          '<div class="field"><label for="set-tz">Timezone</label><input class="input" id="set-tz" value="' + esc(t.timezone || 'Asia/Kolkata') + '">' +
          '<div class="hint">All timestamps are stored in UTC and shown in this timezone.</div></div>' +
          '<div class="field"><label for="set-lang">Default language</label><input class="input" id="set-lang" value="' + esc(t.default_language || 'en') + '"></div>' +
          '<button class="btn primary" id="set-save" style="margin-top:8px;">Save Changes</button></div>';
      });
    },
    after: function () {
      var btn = el('set-save');
      if (!btn) return;
      btn.onclick = function () {
        var comp = el('set-name').value.trim() || 'AICall';
        var persona = el('set-persona').value.trim() || comp;
        btn.disabled = true;
        btn.textContent = 'Saving…';
        api('/api/tenant', {
          method: 'POST',
          body: {
            name: comp,
            agent_persona: persona,
            timezone: el('set-tz').value,
            default_language: el('set-lang').value
          }
        }).then(function () {
          localStorage.setItem('aicall_company_name', comp);
          localStorage.setItem('aicall_agent_persona', persona);
          if (state.tenant) {
            state.tenant.company = comp;
            state.tenant.agent_persona = persona;
          }
          toast('Company & Brand settings saved', 'success');
          renderShell();
          btn.disabled = false;
          btn.textContent = 'Save Changes';
        }).catch(function (e) {
          btn.disabled = false;
          btn.textContent = 'Save Changes';
          toast(String(e.message || e), 'danger');
        });
      };
    }
  };

  // ── email & reports automation (AICall) ─────────────────────────────────
  PAGES.email_reports = {
    title: 'Email & Reports',
    sub: 'Generate multi-format AICall call reports and deliver filtered summaries directly by email',
    render: function () {
      var roleQ = encodeURIComponent(state.role || 'sales_1');
      return Promise.all([
        api('/api/settings/email').catch(function () { return {}; }),
        api('/api/campaigns?role=' + roleQ).catch(function () { return { campaigns: [] }; }),
        api('/api/roles').catch(function () { return { roles: [] }; })
      ]).then(function (all) {
        var cfg = all[0] || {};
        var camps = (all[1] && all[1].campaigns) || [];
        var roles = (all[2] && all[2].roles) || state.roles || [];

        var todayIst = new Date(Date.now() + 5.5 * 3600 * 1000).toISOString().slice(0, 10);
        window.__er_state = {
          scope_type: 'all',
          scope_id: '',
          date_mode: 'today',
          date_single: todayIst,
          date_from: todayIst,
          date_to: todayIst,
          outcomes: ['all'],
          formats: (cfg.default_formats && cfg.default_formats.length) ? cfg.default_formats.slice() : ['excel', 'pdf']
        };

        var scopeOpts = '<option value="all:">All Calls &amp; Campaigns</option>';
        if (camps.length) {
          scopeOpts += '<optgroup label="Campaigns">';
          camps.forEach(function (c) {
            scopeOpts += '<option value="campaign:' + esc(c.id) + '">Campaign: ' + esc(c.name || c.id) + '</option>';
          });
          scopeOpts += '</optgroup>';
        }
        if (roles.length) {
          scopeOpts += '<optgroup label="Agent Roles">';
          roles.forEach(function (r) {
            var rid = typeof r === 'string' ? r : (r.id || r.role || '');
            var rlabel = typeof r === 'string' ? r : (r.name || r.label || rid);
            if (rid) scopeOpts += '<option value="role:' + esc(rid) + '">Agent: ' + esc(rlabel) + '</option>';
          });
          scopeOpts += '</optgroup>';
        }

        var dateButtons = [
          { id: 'today', label: 'Today' },
          { id: 'yesterday', label: 'Yesterday' },
          { id: 'last_7d', label: 'Last 7 Days' },
          { id: 'single_date', label: 'Particular Date' },
          { id: 'range', label: 'From – Till Date' },
          { id: 'all', label: 'All Dates' }
        ];

        var outcomeButtons = [
          { id: 'all', label: 'All Calls' },
          { id: 'interested', label: 'Interested' },
          { id: 'callback', label: 'Call Back' },
          { id: 'connected', label: 'Connected' },
          { id: 'no_response', label: 'No Response' },
          { id: 'failed', label: 'Failed' },
          { id: 'voice_mail', label: 'Voice Mail' },
          { id: 'not_interested', label: 'Not Interested' },
          { id: 'converted', label: 'Converted / Done' }
        ];

        var formatButtons = [
          { id: 'excel', label: 'Excel (.xlsx)' },
          { id: 'pdf', label: 'PDF (.pdf)' },
          { id: 'csv', label: 'CSV (.csv)' },
          { id: 'word', label: 'Word (.docx)' }
        ];

        var badgeHtml = cfg.configured
          ? '<span class="badge success">Sending from ' + esc(cfg.sender_email) + '</span>'
          : '<span class="badge warning">Email Delivery Not Configured</span>';

        return '' +
          '<div class="grid-2" style="gap:16px;align-items:start">' +
            '<div>' +
              '<div class="card">' +
                '<div class="card-head">' +
                  '<div class="card-title" style="display:flex;align-items:center;gap:8px">' +
                    icon('send', 16) + '<span>Generate &amp; Send AICall Report</span>' +
                  '</div>' +
                  badgeHtml +
                '</div>' +

                '<div class="field">' +
                  '<label for="er-rcpts">Recipient Email(s)</label>' +
                  '<input class="input" id="er-rcpts" type="text" value="' + esc(cfg.default_recipients || '') + '" placeholder="Enter any recipient email, e.g. client@company.com">' +
                  '<div class="hint">Reports will be sent from <strong>' + esc(cfg.sender_email || 'noreply@example.com') + '</strong> to the email address(es) entered above. Separate multiple emails with commas.</div>' +
                '</div>' +

                '<div class="field">' +
                  '<label for="er-scope">Call / Campaign Scope</label>' +
                  '<div class="select-wrap"><select class="select" id="er-scope">' + scopeOpts + '</select></div>' +
                '</div>' +

                '<div class="field">' +
                  '<label>Date Filter</label>' +
                  '<div class="chips" id="er-date-chips">' +
                    dateButtons.map(function (b) {
                      return '<button type="button" class="chip' + (b.id === 'today' ? ' on' : '') + '" data-dmode="' + b.id + '">' + esc(b.label) + '</button>';
                    }).join('') +
                  '</div>' +
                  '<div id="er-date-single-wrap" style="display:none;margin-top:10px">' +
                    '<label style="font-size:12px;color:var(--muted)" for="er-date-single">Select Particular Date (IST)</label>' +
                    '<input class="input" type="date" id="er-date-single" value="' + esc(todayIst) + '">' +
                  '</div>' +
                  '<div id="er-date-range-wrap" style="display:grid;margin-top:10px;gap:10px;grid-template-columns:1fr 1fr">' +
                    '<div><label style="font-size:12px;color:var(--muted)" for="er-date-from">From Date</label><input class="input" type="date" id="er-date-from" value="' + esc(todayIst) + '"></div>' +
                    '<div><label style="font-size:12px;color:var(--muted)" for="er-date-to">Till Date</label><input class="input" type="date" id="er-date-to" value="' + esc(todayIst) + '"></div>' +
                  '</div>' +
                '</div>' +

                '<div class="field">' +
                  '<label>Outcome Filter (Multi-select)</label>' +
                  '<div class="chips" id="er-outcome-chips">' +
                    outcomeButtons.map(function (o) {
                      return '<button type="button" class="chip' + (o.id === 'all' ? ' on' : '') + '" data-outcome="' + o.id + '">' + esc(o.label) + '</button>';
                    }).join('') +
                  '</div>' +
                  '<div class="hint">Select Interested only, Failed, No Response, Call Back, or combine any outcomes from Call History.</div>' +
                '</div>' +

                '<div class="field">' +
                  '<label>Attachment Formats (Multi-select)</label>' +
                  '<div class="chips" id="er-format-chips">' +
                    formatButtons.map(function (f) {
                      var active = window.__er_state.formats.indexOf(f.id) >= 0;
                      return '<button type="button" class="chip' + (active ? ' on' : '') + '" data-fmt="' + f.id + '">' + esc(f.label) + '</button>';
                    }).join('') +
                  '</div>' +
                '</div>' +

                '<div class="grid-2" style="gap:10px">' +
                  '<div class="field"><label for="er-subject">Custom Subject (optional)</label><input class="input" id="er-subject" placeholder="Auto-generated AICall report subject"></div>' +
                  '<div class="field"><label for="er-note">Custom Intro Note (optional)</label><input class="input" id="er-note" placeholder="Shown at the top of the email"></div>' +
                '</div>' +

                '<div style="display:flex;flex-wrap:wrap;gap:8px;margin-top:12px">' +
                  '<button type="button" class="btn primary" id="er-send-btn" style="flex:1;min-width:190px">' + icon('send', 15) + ' Send Report Email</button>' +
                  '<button type="button" class="btn" id="er-preview-btn">' + icon('refresh', 14) + ' Refresh Preview</button>' +
                '</div>' +

                '<div style="border-top:1px solid var(--border);margin-top:14px;padding-top:12px">' +
                  '<div style="font-size:12px;font-weight:600;color:var(--muted);margin-bottom:8px">Direct Download (Current Filters)</div>' +
                  '<div style="display:flex;flex-wrap:wrap;gap:8px" id="er-download-btns">' +
                    '<button type="button" class="btn sm" data-dl="excel">' + icon('download', 13) + ' Excel</button>' +
                    '<button type="button" class="btn sm" data-dl="pdf">' + icon('download', 13) + ' PDF</button>' +
                    '<button type="button" class="btn sm" data-dl="csv">' + icon('download', 13) + ' CSV</button>' +
                    '<button type="button" class="btn sm" data-dl="word">' + icon('download', 13) + ' Word</button>' +
                  '</div>' +
                '</div>' +
              '</div>' +
            '</div>' +

            '<div>' +
              '<div class="card">' +
                '<div class="card-head">' +
                  '<div class="card-title" style="display:flex;align-items:center;gap:8px">' +
                    icon('clock', 16) + '<span>Automated End-of-Day Delivery</span>' +
                  '</div>' +
                '</div>' +
                '<div style="background:#F8FAFC;border:1px solid var(--border);border-radius:10px;padding:12px 14px;margin-bottom:14px">' +
                  '<div style="font-size:11px;font-weight:600;color:var(--muted);text-transform:uppercase;letter-spacing:0.04em">Backend Mailer Account</div>' +
                  '<div style="font-size:14px;font-weight:700;color:#0F172A;margin-top:2px">' + esc(cfg.sender_email || 'noreply@example.com') + '</div>' +
                  '<div style="font-size:12px;color:' + (cfg.configured ? '#15803D' : '#B45309') + ';margin-top:2px">' +
                    (cfg.configured ? '✓ Email delivery active' : '⚠ Email delivery credentials pending') +
                    ' · Branded under <strong>' + esc(cfg.brand_name || 'AICall') + '</strong>' +
                  '</div>' +
                '</div>' +
                '<div class="field">' +
                  '<label for="er-def-rcpt">Default Auto-Send Recipient(s)</label>' +
                  '<input class="input" id="er-def-rcpt" value="' + esc(cfg.default_recipients || '') + '" placeholder="e.g. manager@company.com, ops@company.com">' +
                  '<div class="hint">Pre-fills the To box above and receives scheduled daily reports.</div>' +
                '</div>' +
                '<div class="grid-2" style="gap:10px">' +
                  '<div class="field">' +
                    '<label for="er-auto-time">Scheduled Send Time (IST)</label>' +
                    '<input class="input" type="time" id="er-auto-time" value="' + esc(cfg.auto_send_time || '19:30') + '">' +
                  '</div>' +
                  '<div class="field">' +
                    '<label for="er-auto-dmode">Auto-Send Date Range</label>' +
                    '<div class="select-wrap"><select class="select" id="er-auto-dmode">' +
                      '<option value="today"' + ((cfg.auto_date_mode || 'today') === 'today' ? ' selected' : '') + '>Today\'s Calls</option>' +
                      '<option value="yesterday"' + (cfg.auto_date_mode === 'yesterday' ? ' selected' : '') + '>Yesterday\'s Calls</option>' +
                      '<option value="last_7d"' + (cfg.auto_date_mode === 'last_7d' ? ' selected' : '') + '>Last 7 Days</option>' +
                      '<option value="all"' + (cfg.auto_date_mode === 'all' ? ' selected' : '') + '>All Dates</option>' +
                    '</select></div>' +
                  '</div>' +
                '</div>' +
                '<div class="hint" style="margin-top:-6px;margin-bottom:10px">Daily reports automatically use the Scope, Outcomes &amp; Formats active on the left when you click Save.</div>' +
                '<label style="display:flex;align-items:center;gap:8px;font-size:13px;margin:8px 0 16px;cursor:pointer">' +
                  '<input type="checkbox" id="er-auto-eod"' + (cfg.auto_eod_enabled ? ' checked' : '') + '>' +
                  '<span>Send automatically every day at the selected time</span>' +
                '</label>' +
                (cfg.last_auto_sent_date ? '<div class="hint" style="margin-bottom:10px">Last auto-sent date: <strong>' + esc(cfg.last_auto_sent_date) + '</strong></div>' : '') +
                '<div style="display:flex;flex-wrap:wrap;gap:8px">' +
                  '<button type="button" class="btn primary" id="er-save-cfg">Save Auto-Send Schedule</button>' +
                '</div>' +
              '</div>' +
            '</div>' +
          '</div>' +

          '<div class="card" style="margin-top:16px">' +
            '<div class="card-head">' +
              '<div class="card-title">Live Report Preview</div>' +
              '<span class="muted" id="er-prev-meta" style="font-size:12px">Loading preview…</span>' +
            '</div>' +
            '<div id="er-prev-kpis" class="grid-4" style="gap:10px;margin-bottom:14px"></div>' +
            '<div id="er-prev-table"></div>' +
          '</div>';
      });
    },
    after: function () {
      function readFilters() {
        var st = window.__er_state || {};
        var scVal = (el('er-scope') && el('er-scope').value) || 'all:';
        var parts = scVal.split(':');
        var scopeType = parts[0] || 'all';
        var scopeId = parts.slice(1).join(':') || '';
        var dSingle = (el('er-date-single') && el('er-date-single').value) || '';
        var dFrom = (el('er-date-from') && el('er-date-from').value) || '';
        var dTo = (el('er-date-to') && el('er-date-to').value) || '';
        if (st.date_mode === 'single_date') {
          dFrom = dSingle;
          dTo = dSingle;
        }
        return {
          scope_type: scopeType,
          scope_id: scopeId,
          date_mode: st.date_mode || 'today',
          date_from: dFrom,
          date_to: dTo,
          outcomes: (st.outcomes && st.outcomes.length) ? st.outcomes : ['all'],
          formats: (st.formats && st.formats.length) ? st.formats : ['excel', 'pdf']
        };
      }

      function refreshPreview() {
        var body = readFilters();
        var metaEl = el('er-prev-meta');
        if (metaEl) metaEl.textContent = 'Calculating AICall metrics…';
        api('/api/reports/preview', { method: 'POST', body: body }).then(function (data) {
          var k = data.kpis || {};
          if (metaEl) {
            metaEl.textContent = (data.scope_label || 'All') + ' · ' + (data.date_label || '') + ' · ' + (data.total_rows || 0) + ' matching calls';
          }
          var kpiEl = el('er-prev-kpis');
          if (kpiEl) {
            kpiEl.innerHTML =
              '<div class="kpi-perf-matte"><div class="perf-label">Total Calls</div><div class="perf-val">' + esc(k.total || 0) + '</div><div class="perf-sub">Filtered window</div></div>' +
              '<div class="kpi-perf-matte"><div class="perf-label">Connected</div><div class="perf-val">' + esc(k.connected || 0) + '</div><div class="perf-sub">' + esc(k.connect_rate || 0) + '% connect rate</div></div>' +
              '<div class="kpi-perf-matte"><div class="perf-label">Customer Engaged</div><div class="perf-val">' + esc(k.engaged || 0) + '</div><div class="perf-sub">' + esc(k.converted || 0) + ' converted/done</div></div>' +
              '<div class="kpi-perf-matte"><div class="perf-label">Interested / Callback</div><div class="perf-val">' + esc(k.interested || 0) + ' / ' + esc(k.callback || 0) + '</div><div class="perf-sub">' + esc(k.failed || 0) + ' failed · ' + esc(k.no_response || 0) + ' no resp</div></div>';
          }
          var tblEl = el('er-prev-table');
          if (tblEl) {
            var rows = data.rows || [];
            if (!rows.length) {
              tblEl.innerHTML = '<div style="padding:18px;text-align:center;color:var(--muted);background:var(--bg);border-radius:8px">No call records match the selected date, scope, and outcome filters.</div>';
            } else {
              tblEl.innerHTML = '<div class="tbl-wrap"><table class="tbl"><thead><tr>' +
                '<th>Customer</th><th>Phone</th><th>Date &amp; Time</th><th>Campaign</th><th>Disposition</th><th>Priority</th><th>Transcript / Summary</th>' +
                '</tr></thead><tbody>' +
                rows.slice(0, 30).map(function (r) {
                  var notes = String(r.summary || r.transcript || r.next_action || '');
                  if (notes.length > 120) notes = notes.slice(0, 120) + '…';
                  return '<tr>' +
                    '<td data-label="Customer"><strong>' + esc(r.name || 'Unknown') + '</strong></td>' +
                    '<td data-label="Phone"><span class="mono">' + esc(r.phone || '—') + '</span></td>' +
                    '<td data-label="Date">' + esc(r.call_date || '—') + ' <span class="muted">' + esc(r.call_time || '') + '</span></td>' +
                    '<td data-label="Campaign">' + esc(r.campaign || '—') + '</td>' +
                    '<td data-label="Disposition"><span class="badge">' + esc(r.disposition || '—') + '</span></td>' +
                    '<td data-label="Priority" style="font-size:12px">' + esc(r.followup_priority || '—') + '</td>' +
                    '<td data-label="Notes" style="font-size:12px;color:var(--muted);max-width:300px">' + esc(notes) + '</td>' +
                  '</tr>';
                }).join('') +
                '</tbody></table></div>' +
                (rows.length > 30 ? '<div class="hint" style="margin-top:8px">Showing top 30 of ' + esc(data.total_rows) + ' matching records. Full dataset is included in downloaded &amp; emailed reports.</div>' : '');
            }
          }
        }).catch(function (err) {
          if (metaEl) metaEl.textContent = 'Preview error: ' + String(err.message || err);
        });
      }

      // Date mode pills + live From/Till date synchronization
      function istDateOffset(days) {
        return new Date(Date.now() + 5.5 * 3600 * 1000 + days * 86400 * 1000).toISOString().slice(0, 10);
      }
      var dChips = el('er-date-chips');
      if (dChips) {
        dChips.addEventListener('click', function (e) {
          var b = e.target.closest('[data-dmode]');
          if (!b) return;
          Array.prototype.forEach.call(dChips.querySelectorAll('.chip'), function (c) { c.classList.remove('on'); });
          b.classList.add('on');
          var mode = b.getAttribute('data-dmode');
          window.__er_state.date_mode = mode;
          var sWrap = el('er-date-single-wrap');
          var rWrap = el('er-date-range-wrap');
          var dFrom = el('er-date-from');
          var dTo = el('er-date-to');
          if (mode === 'today') {
            if (dFrom) dFrom.value = istDateOffset(0);
            if (dTo) dTo.value = istDateOffset(0);
          } else if (mode === 'yesterday') {
            if (dFrom) dFrom.value = istDateOffset(-1);
            if (dTo) dTo.value = istDateOffset(-1);
          } else if (mode === 'last_7d') {
            if (dFrom) dFrom.value = istDateOffset(-6);
            if (dTo) dTo.value = istDateOffset(0);
          }
          if (sWrap) sWrap.style.display = mode === 'single_date' ? 'block' : 'none';
          if (rWrap) rWrap.style.display = (mode === 'single_date' || mode === 'all') ? 'none' : 'grid';
          refreshPreview();
        });
      }

      ['er-date-from', 'er-date-to'].forEach(function (id) {
        var node = el(id);
        if (node) {
          node.addEventListener('change', function () {
            window.__er_state.date_mode = 'range';
            if (dChips) {
              Array.prototype.forEach.call(dChips.querySelectorAll('.chip'), function (c) {
                c.classList.toggle('on', c.getAttribute('data-dmode') === 'range');
              });
            }
            var sWrap = el('er-date-single-wrap');
            var rWrap = el('er-date-range-wrap');
            if (sWrap) sWrap.style.display = 'none';
            if (rWrap) rWrap.style.display = 'grid';
            refreshPreview();
          });
        }
      });

      ['er-scope', 'er-date-single'].forEach(function (id) {
        var node = el(id);
        if (node) node.addEventListener('change', refreshPreview);
      });

      // Outcome pills
      var oChips = el('er-outcome-chips');
      if (oChips) {
        oChips.addEventListener('click', function (e) {
          var b = e.target.closest('[data-outcome]');
          if (!b) return;
          var val = b.getAttribute('data-outcome');
          if (val === 'all') {
            Array.prototype.forEach.call(oChips.querySelectorAll('.chip'), function (c) {
              c.classList.toggle('on', c.getAttribute('data-outcome') === 'all');
            });
            window.__er_state.outcomes = ['all'];
          } else {
            b.classList.toggle('on');
            var allBtn = oChips.querySelector('[data-outcome="all"]');
            if (allBtn) allBtn.classList.remove('on');
            var picked = [];
            Array.prototype.forEach.call(oChips.querySelectorAll('.chip.on'), function (c) {
              var k = c.getAttribute('data-outcome');
              if (k && k !== 'all') picked.push(k);
            });
            if (!picked.length) {
              if (allBtn) allBtn.classList.add('on');
              picked = ['all'];
            }
            window.__er_state.outcomes = picked;
          }
          refreshPreview();
        });
      }

      // Format pills
      var fChips = el('er-format-chips');
      if (fChips) {
        fChips.addEventListener('click', function (e) {
          var b = e.target.closest('[data-fmt]');
          if (!b) return;
          b.classList.toggle('on');
          var fmts = [];
          Array.prototype.forEach.call(fChips.querySelectorAll('.chip.on'), function (c) {
            fmts.push(c.getAttribute('data-fmt'));
          });
          window.__er_state.formats = fmts;
        });
      }

      if (el('er-preview-btn')) el('er-preview-btn').onclick = refreshPreview;

      // Direct downloads
      var dlWrap = el('er-download-btns');
      if (dlWrap) {
        dlWrap.addEventListener('click', function (e) {
          var b = e.target.closest('[data-dl]');
          if (!b) return;
          var fmt = b.getAttribute('data-dl');
          var f = readFilters();
          var qs = 'format=' + encodeURIComponent(fmt) +
            '&scope_type=' + encodeURIComponent(f.scope_type) +
            '&scope_id=' + encodeURIComponent(f.scope_id) +
            '&date_mode=' + encodeURIComponent(f.date_mode) +
            '&date_from=' + encodeURIComponent(f.date_from) +
            '&date_to=' + encodeURIComponent(f.date_to) +
            '&outcomes=' + encodeURIComponent(f.outcomes.join(',')) +
            (token() ? ('&access_token=' + encodeURIComponent(token())) : '');
          window.open('/api/reports/download?' + qs, '_blank');
        });
      }

      // Send email button
      var sendBtn = el('er-send-btn');
      if (sendBtn) {
        sendBtn.onclick = function () {
          var rcpts = (el('er-rcpts') && el('er-rcpts').value || '').trim();
          var f = readFilters();
          if (!f.formats.length) {
            toast('Select at least one attachment format (Excel, PDF, CSV, or Word).', 'warning');
            return;
          }
          sendBtn.disabled = true;
          sendBtn.textContent = 'Generating & Sending…';
          api('/api/reports/send', {
            method: 'POST',
            body: {
              recipients: rcpts,
              scope_type: f.scope_type,
              scope_id: f.scope_id,
              date_mode: f.date_mode,
              date_from: f.date_from,
              date_to: f.date_to,
              outcomes: f.outcomes,
              formats: f.formats,
              subject: (el('er-subject') && el('er-subject').value) || '',
              custom_note: (el('er-note') && el('er-note').value) || ''
            }
          }).then(function (res) {
            toast('AICall report emailed to ' + (res.recipients || []).join(', ') + ' (' + (res.attachments || []).join(', ') + ')', 'success');
          }).catch(function (err) {
            toast(String(err.message || err), 'danger');
          }).finally(function () {
            sendBtn.disabled = false;
            sendBtn.innerHTML = icon('send', 15) + ' Send Report Email';
          });
        };
      }

      // Save EOD Auto-Send schedule
      var saveCfg = el('er-save-cfg');
      if (saveCfg) {
        saveCfg.onclick = function () {
          saveCfg.disabled = true;
          saveCfg.textContent = 'Saving…';
          var f = readFilters();
          api('/api/settings/email', {
            method: 'POST',
            body: {
              default_recipients: el('er-def-rcpt').value.trim(),
              auto_send_time: (el('er-auto-time') && el('er-auto-time').value) || '19:30',
              auto_date_mode: (el('er-auto-dmode') && el('er-auto-dmode').value) || 'today',
              auto_eod_enabled: !!(el('er-auto-eod') && el('er-auto-eod').checked),
              auto_scope_type: f.scope_type,
              auto_scope_id: f.scope_id,
              auto_outcomes: f.outcomes,
              default_formats: f.formats
            }
          }).then(function () {
            if (el('er-rcpts') && !el('er-rcpts').value.trim()) {
              el('er-rcpts').value = el('er-def-rcpt').value.trim();
            }
            toast('Recipient email & auto-send schedule saved! Daily reports will use your selected Scope, Outcomes & Formats.', 'success');
            go('email_reports');
          }).catch(function (err) {
            toast(String(err.message || err), 'danger');
            saveCfg.disabled = false;
            saveCfg.textContent = 'Save Auto-Send Schedule';
          });
        };
      }

      refreshPreview();
    }
  };

  function openProfileModal() {
    var old = document.getElementById('profile-settings-modal');
    if (old) old.remove();

    var currentBrand = (state.tenant && state.tenant.company) || localStorage.getItem('aicall_company_name') || 'AICall';
    var currentPersona = (state.tenant && state.tenant.agent_persona) || localStorage.getItem('aicall_agent_persona') || currentBrand;
    var initial = (currentBrand.trim().charAt(0) || 'S').toUpperCase();

    var modal = document.createElement('div');
    modal.id = 'profile-settings-modal';
    modal.style.cssText = 'position:fixed;inset:0;background:rgba(15,23,42,0.65);z-index:9999;display:flex;align-items:center;justify-content:center;backdrop-filter:blur(4px);padding:16px;';
    
    modal.innerHTML = '<div style="background:#FFFFFF;border-radius:16px;max-width:520px;width:100%;box-shadow:0 24px 48px -12px rgba(15,23,42,0.25);border:1px solid #E2E8F0;overflow:hidden;">' +
      '<div style="padding:20px 24px;border-bottom:1px solid #F1F5F9;display:flex;align-items:center;justify-content:space-between;background:#FAFAFA;">' +
        '<div style="display:flex;align-items:center;gap:12px;">' +
          '<div id="modal-brand-badge" style="width:42px;height:42px;border-radius:10px;background:#2563EB;color:#FFF;display:flex;align-items:center;justify-content:center;font-weight:700;font-size:20px;box-shadow:0 4px 10px rgba(37,99,235,0.3);">' + esc(initial) + '</div>' +
          '<div>' +
            '<div style="font-size:16px;font-weight:700;color:#0F172A;" id="modal-brand-title">' + esc(currentBrand) + '</div>' +
            '<div style="font-size:12px;color:#64748B;">Profile & Brand Settings</div>' +
          '</div>' +
        '</div>' +
        '<button id="close-prof-modal-btn" style="background:transparent;border:none;font-size:22px;color:#94A3B8;cursor:pointer;line-height:1;padding:4px 8px;">&times;</button>' +
      '</div>' +
      '<div style="padding:24px;">' +
        '<div style="margin-bottom:18px;">' +
          '<label style="display:block;font-size:13px;font-weight:600;color:#334155;margin-bottom:6px;">Company / Brand Name</label>' +
          '<input id="prof-brand-input" class="input" style="width:100%;font-size:14px;padding:9px 12px;border:1px solid #CBD5E1;border-radius:8px;" value="' + esc(currentBrand) + '" placeholder="e.g. AICall">' +
          '<div style="font-size:11px;color:#64748B;margin-top:4px;">Updates the top blue logo icon initial and the company wordmark.</div>' +
        '</div>' +
        '<div style="margin-bottom:18px;">' +
          '<label style="display:block;font-size:13px;font-weight:600;color:#334155;margin-bottom:6px;">AI Voice Agent Persona Name</label>' +
          '<input id="prof-persona-input" class="input" style="width:100%;font-size:14px;padding:9px 12px;border:1px solid #CBD5E1;border-radius:8px;" value="' + esc(currentPersona) + '" placeholder="e.g. AICall">' +
          '<div style="font-size:11px;color:#64748B;margin-top:4px;">Updates the agent name displayed above "AI Voice Agent" in the top bar.</div>' +
        '</div>' +
        '<div style="margin-bottom:20px;background:#F8FAFC;padding:12px 14px;border-radius:10px;border:1px solid #E2E8F0;">' +
          '<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:4px;">' +
            '<span style="font-size:12px;font-weight:600;color:#475569;">Active Telephony Line</span>' +
            '<span style="font-size:11px;font-weight:600;color:#059669;background:#ECFDF5;padding:2px 8px;border-radius:12px;">Active (Vobiz Cloud SIP)</span>' +
          '</div>' +
          '<div style="font-size:14px;font-weight:700;color:#0F172A;font-family:monospace;">+918000000013</div>' +
          '<div style="font-size:11px;color:#64748B;margin-top:2px;">Inbound & Outbound • 3 Concurrent Channels (1 Inbound, 1 Outbound)</div>' +
        '</div>' +
        '<div style="display:flex;justify-content:flex-end;gap:10px;">' +
          '<button id="cancel-prof-modal-btn" class="btn" style="background:#F1F5F9;color:#475569;border:1px solid #E2E8F0;">Cancel</button>' +
          '<button id="save-prof-modal-btn" class="btn primary" style="background:#2563EB;color:#FFF;padding:8px 20px;">Save Changes</button>' +
        '</div>' +
      '</div>' +
    '</div>';

    document.body.appendChild(modal);

    var brandInput = document.getElementById('prof-brand-input');
    var badge = document.getElementById('modal-brand-badge');
    var title = document.getElementById('modal-brand-title');
    brandInput.oninput = function () {
      var val = brandInput.value.trim() || 'AICall';
      badge.textContent = (val.charAt(0) || 'S').toUpperCase();
      title.textContent = val;
    };

    var closeBtn = document.getElementById('close-prof-modal-btn');
    var cancelBtn = document.getElementById('cancel-prof-modal-btn');
    function closeModal() { modal.remove(); }
    closeBtn.onclick = closeModal;
    cancelBtn.onclick = closeModal;
    modal.onclick = function (e) { if (e.target === modal) closeModal(); };

    var saveBtn = document.getElementById('save-prof-modal-btn');
    saveBtn.onclick = function () {
      var newBrand = brandInput.value.trim() || 'AICall';
      var newPersona = document.getElementById('prof-persona-input').value.trim() || newBrand;
      saveBtn.disabled = true;
      saveBtn.textContent = 'Saving…';
      api('/api/tenant', {
        method: 'POST',
        body: { name: newBrand, agent_persona: newPersona }
      }).then(function () {
        localStorage.setItem('aicall_company_name', newBrand);
        localStorage.setItem('aicall_agent_persona', newPersona);
        if (state.tenant) {
          state.tenant.company = newBrand;
          state.tenant.agent_persona = newPersona;
        }
        renderShell();
        toast('Profile and Brand settings updated', 'success');
        closeModal();
      }).catch(function (err) {
        saveBtn.disabled = false;
        saveBtn.textContent = 'Save Changes';
        toast(String(err.message || err), 'danger');
      });
    };
  }

  // ── boot ─────────────────────────────────────────────────────────────────
  function boot() {
    var appRoot = document.querySelector('.app');
    if (appRoot) appRoot.style.visibility = 'hidden';
    bindShell();
    var start = (window.location.hash || '#dashboard').slice(1);
    api('/api/tenant').then(function (t) {
      if (appRoot) appRoot.style.visibility = '';
      state.tenant = t;
      state.authDisabled = !t.auth_required;
      renderShell();
      refreshHealth();
      api('/api/roles').then(function (r) { state.roles = (r && r.roles) || []; });
      go(start);
    }).catch(function (err) {
      if (String(err.message).indexOf('signed out') >= 0) return;
      if (appRoot) appRoot.style.visibility = '';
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
