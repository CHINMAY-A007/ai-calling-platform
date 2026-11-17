/* Voice settings page logic. Depends on api()/escapeHtml() from console.html. */
(function () {
  var VS = { data: null, filter: 'all', audio: null, poll: null };

  // Display-only names and descriptions. Voice IDs, clips, APIs and selection
  // behaviour are unchanged: data-voice / play / select still use v.id.
  // Descriptions are based on the measured pitch, energy and pacing of each clip.
  var VOICE_DISPLAY = {
    // Female
    Pulcherrima:   { name: 'Lakshmi',  desc: 'Deep, calm, velvety female voice.' },
    Gacrux:        { name: 'Gauri',    desc: 'Warm, full-toned female voice.' },
    Laomedeia:     { name: 'Kavya',    desc: 'Bright, energetic female voice.' },
    Vindemiatrix:  { name: 'Ananya',   desc: 'Clear, confident female voice.' },
    Aoede:         { name: 'Nandini',  desc: 'Soft, airy female voice.' },
    Callirrhoe:    { name: 'Meera',    desc: 'Smooth, warm female voice.' },
    Erinome:       { name: 'Aadhya',   desc: 'Balanced, natural female voice.' },
    Zephyr:        { name: 'Ishita',   desc: 'Light, friendly female voice.' },
    Leda:          { name: 'Deepthi',  desc: 'Clear, professional female voice.' },
    Sulafat:       { name: 'Jaya',     desc: 'Calm, measured female voice.' },
    Autonoe:       { name: 'Harini',   desc: 'Bright, expressive female voice.' },
    Despina:       { name: 'Charu',    desc: 'Crisp, precise female voice.' },
    Kore:          { name: 'Bhavana',  desc: 'Soft, gentle female voice.' },
    Achernar:      { name: 'Esha',     desc: 'High, delicate female voice.' },
    // Male
    Algieba:       { name: 'Devendra', desc: 'Deep, rich, confident male voice.' },
    Algenib:       { name: 'Bhaskar',  desc: 'Deep, smooth male voice.' },
    Rasalgethi:    { name: 'Omkar',    desc: 'Calm, low-toned male voice.' },
    Puck:          { name: 'Arjun',    desc: 'Warm, natural male voice.' },
    Charon:        { name: 'Karthik',  desc: 'Clear, measured male voice.' },
    Iapetus:       { name: 'Naveen',   desc: 'Calm, deliberate male voice.' },
    Sadachbia:     { name: 'Jatin',    desc: 'Smooth, balanced male voice.' },
    Alnilam:       { name: 'Gaurav',   desc: 'Warm, confident male voice.' },
    Enceladus:     { name: 'Vikram',   desc: 'Strong, energetic male voice.' },
    Umbriel:       { name: 'Harish',   desc: 'Bright, crisp male voice.' },
    Orus:          { name: 'Pranav',   desc: 'Balanced, friendly male voice.' },
    Zubenelgenubi: { name: 'Farhan',   desc: 'Energetic, expressive male voice.' },
    Fenrir:        { name: 'Chetan',   desc: 'Bright, brisk male voice.' },
    Sadaltager:    { name: 'Manoj',    desc: 'Confident, clear male voice.' },
    Achird:        { name: 'Aarav',    desc: 'Light, youthful male voice.' },
    Schedar:       { name: 'Irfan',    desc: 'Soft, airy male voice.' }
  };

  function esc(v) {
    if (typeof escapeHtml === 'function') return escapeHtml(String(v == null ? '' : v));
    return String(v == null ? '' : v).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }

  function token() {
    return localStorage.getItem('vernika_token') || (window.state && state.token) || '';
  }

  window.loadVoices = async function () {
    var grid = document.getElementById('voice-grid');
    if (!grid) return;
    try {
      var d = await api('/api/settings/voices');
      VS.data = d;
      var ta = document.getElementById('voice-sample-text');
      if (ta && document.activeElement !== ta) ta.value = d.text || '';
      var meta = document.getElementById('voice-sample-meta');
      if (meta) {
        meta.textContent = (d.supported_count || 0) + ' voices · ' + (d.language || 'en-IN') +
          (d.stale ? ' · re-record needed' : ' · ready') +
          (d.regenerating ? ' · recording…' : '');
      }
      var counts = d.counts || {};
      ['all', 'female', 'male'].forEach(function (g) {
        var el = document.getElementById('vf-' + g);
        if (el) el.textContent = counts[g] == null ? '' : counts[g];
      });
      renderVoices();
      schedulePoll(!!d.regenerating || !!d.stale);
    } catch (e) {
      console.error('loadVoices failed', e);
      grid.innerHTML = '<div class="inbound-empty">Could not load voices. ' + esc(e.message || '') + '</div>';
    }
  };

  function schedulePoll(active) {
    if (VS.poll) { clearInterval(VS.poll); VS.poll = null; }
    if (!active) return;
    VS.poll = setInterval(function () {
      var page = document.getElementById('page-voice');
      if (!page || !page.classList.contains('active')) return;
      window.loadVoices();
    }, 4000);
  }

  window.filterVoices = function (gender, btn) {
    VS.filter = gender || 'all';
    var bar = document.getElementById('voice-filters');
    if (bar) Array.prototype.forEach.call(bar.querySelectorAll('button'), function (b) {
      b.classList.toggle('active', b.getAttribute('data-gender') === VS.filter);
    });
    renderVoices();
  };

  function renderVoices() {
    var grid = document.getElementById('voice-grid');
    if (!grid || !VS.data) return;
    var voices = (VS.data.voices || []).filter(function (v) {
      if (!v.supported) return false;
      if (VS.filter === 'all') return true;
      return String(v.gender || '').toLowerCase() === VS.filter;
    });
    if (!voices.length) {
      grid.innerHTML = '<div class="inbound-empty">No voices in this filter yet.</div>';
      return;
    }
    var selected = VS.data.selected || '';
    grid.innerHTML = voices.map(function (v) {
      var isSel = String(v.id) === String(selected);
      var gender = String(v.gender || '').toLowerCase();
      var disp = VOICE_DISPLAY[v.id] || { name: v.label || v.id, desc: '' };
      var state = isSel ? '<span class="vc-state is-selected">Selected</span>' : '<span class="vc-state">Ready</span>';
      return '<div class="voice-card' + (isSel ? ' selected' : '') + '" data-voice="' + esc(v.id) + '">' +
        '<div class="vc-top"><span class="vc-name">' + esc(disp.name) + '</span>' +
          '<span class="vc-gender ' + esc(gender) + '">' + esc(gender || 'voice') + '</span></div>' +
        '<div class="vc-desc">' + esc(disp.desc) + '</div>' +
        '<div class="vc-actions">' +
          '<button class="btn btn-ghost play" title="Play sample" onclick="playVoiceSample(\'' + esc(v.id) + '\', this)">▶</button>' +
          '<button class="btn ' + (isSel ? 'btn-ghost' : 'btn-primary') + '" onclick="selectVoice(\'' + esc(v.id) + '\')">' +
            (isSel ? '<span class="vc-check">✓</span> Selected' : 'Select') + '</button>' +
        '</div>' +
        '<div>' + state + (v.duration_sec ? ' · ' + Number(v.duration_sec).toFixed(1) + 's' : '') + '</div>' +
      '</div>';
    }).join('');
  }

  window.playVoiceSample = function (id, btn) {
    try {
      if (VS.audio) { VS.audio.pause(); VS.audio = null; }
      var url = '/api/settings/voice-samples/' + encodeURIComponent(id) + '/play?access_token=' + encodeURIComponent(token());
      var a = new Audio(url);
      VS.audio = a;
      if (btn) btn.textContent = '⏸';
      a.onended = function () { if (btn) btn.textContent = '▶'; };
      a.onerror = function () { if (btn) btn.textContent = '▶'; };
      a.play().catch(function () { if (btn) btn.textContent = '▶'; });
    } catch (e) {
      console.warn('play sample failed', e);
    }
  };

  window.selectVoice = async function (id) {
    try {
      await api('/api/settings/voice', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ voice: id })
      });
      if (VS.data) VS.data.selected = id;
      renderVoices();
    } catch (e) {
      alert('Could not select voice: ' + (e.message || 'unknown error'));
    }
  };

  window.saveVoiceSampleText = async function () {
    var ta = document.getElementById('voice-sample-text');
    if (!ta) return;
    var text = (ta.value || '').trim();
    if (!text) { alert('Enter the line the voices should record.'); return; }
    var btn = document.getElementById('voice-save-btn');
    if (btn) { btn.disabled = true; btn.textContent = 'Saving…'; }
    try {
      var d = await api('/api/settings/voice-sample-text', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text: text })
      });
      alert(d.message || 'Saved. Re-recording all voices.');
      window.loadVoices();
    } catch (e) {
      alert('Could not save the sample text: ' + (e.message || 'unknown error'));
    } finally {
      if (btn) { btn.disabled = false; btn.textContent = 'Save & re-record'; }
    }
  };

  window.refreshVoiceList = async function () {
    try {
      await api('/api/settings/voices/refresh', { method: 'POST' });
      alert('Refreshing the voice list and re-recording samples.');
      window.loadVoices();
    } catch (e) {
      alert('Could not refresh: ' + (e.message || 'unknown error'));
    }
  };
})();
