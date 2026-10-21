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
      { id: 'telephony', label: 'Telephony', icon: 'headset' },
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
    var d = new Date(value);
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
        var notif = (res[2] && res[2].notifications) || [];
        state.unread = (res[2] && res[2].unread) || 0;
        renderShell();

        var kpiLive = [
          { label: 'Active Calls', value: stats.active_calls || 0, foot: 'Right now' },
          { label: 'In Queue', value: stats.waiting_queue || 0, foot: 'Waiting to dial' },
          { label: 'Answered', value: stats.answered || 0, foot: 'In the selected range' },
          { label: 'Callbacks', value: (stats.callback_queue || queue.length), foot: 'Scheduled' }
        ];
        var kpiPerf = [
          { label: 'Total Calls', value: stats.total_calls || 0, tip: 'Every lead uploaded and dialled in the range, counted once. Manual calls live under the Manual campaign.' },
          { label: "Today's Calls", value: stats.today_calls || 0, tip: 'Calls that started today in the tenant timezone.' },
          { label: 'Bookings', value: stats.today_bookings || 0, tip: 'Calls whose analysis disposition is demo_booked.' },
          { label: 'Interested Leads', value: stats.interested || 0, tip: 'Leads whose analysis disposition is interested, pricing_inquiry or callback_requested.' },
          { label: 'Average Call Duration', value: stats.avg_duration && stats.avg_duration !== '—' ? stats.avg_duration : '0s', tip: 'Total duration of answered calls divided by the number of answered calls.', mono: true },
          { label: 'Satisfaction', value: (stats.satisfaction || 0) + '%', tip: 'Share of analysed calls whose sentiment is Satisfied.' },
          { label: 'Success Rate', value: (stats.success_rate || 0) + '%', tip: 'Positive outcomes only: demo_booked, interested or pricing_inquiry, divided by answered calls.' }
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
    }
  };

  function kpi(k) {
    return '<div class="kpi"><div class="label">' + esc(k.label) + '</div>' +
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
      return '<div class="activity-row"><div class="call-rail ' + (status === 'completed' ? 'answered' : status) + '"></div>' +
        '<div><div class="who">' + esc(c.callee_name || c.to_phone || 'Unknown') + '</div>' +
        '<div class="muted" style="font-size:13px">' + esc(c.disposition || c.status || '') + '</div></div>' +
        '<div style="margin-left:12px">' + badge(c.status || 'unknown', tone) + '</div>' +
        '<div class="when">' + esc(fmtDate(c.started_at || c.created_at)) + '</div></div>';
    }).join('');
  }

  function callbackQueue(queue) {
    if (!queue.length) return emptyState('No callbacks scheduled', 'Leads that ask for a callback land here automatically.', null, null, 'bell');
    return queue.map(function (c) {
      return '<div class="activity-row"><div class="call-rail progress"></div>' +
        '<div><div class="who">' + esc(c.name || c.phone || 'Callback') + '</div>' +
        '<div class="muted mono" style="font-size:13px">' + esc(c.phone || '') + '</div></div>' +
        '<div class="when">' + esc(fmtDate(c.scheduled_at)) + '</div></div>';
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
              return '<tr><td data-label="Name">' + esc(l.name || 'Unnamed') + '</td>' +
                '<td data-label="Number" class="mono">' + esc(l.phone || '') + '</td>' +
                '<td data-label="Company">' + esc(l.company || '') + '</td>' +
                '<td data-label="Status">' + badge(l.status || 'pending', tone) + '</td>' +
                '<td data-label="Added">' + esc(fmtDate(l.created_at)) + '</td></tr>';
            }).join('');
            host.innerHTML = '<div class="tbl-wrap"><table class="tbl"><thead><tr>' +
              '<th>Name</th><th>Number</th><th>Company</th><th>Status</th><th>Added</th>' +
              '</tr></thead><tbody>' + rows + '</tbody></table></div>';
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
      esc(title) + '</div><div class="modal-body"><p class="prose">' + body +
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
