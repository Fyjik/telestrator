/* Live transcription for Telestrator Slides: a second way of listening beside the browser's own recogniser.
   Loaded by index.html only when asked for (?stt=live, or the l key): it spends ElevenLabs (or OpenAI) credits, about 24 a minute.
   Measured and designed in STT-PLAN.md (8 Dec 2026). The page gives it a small bridge and it gives the page words through the
   page's own say(text, final), so /say, the ear, the scribe and the artist see nothing new but how: 'live'.

   window.STT.start(B)   B: { L, say, hud, Q, $, fallback(why) }   sets B.L.rec = { start, stop } and listens
   window.STT.stop()     closes the session and the microphone
   window.STT.name()     the engine in words, for the status view

   Inside: ENGINES (one adapter per service, the same small contract), capture() (microphone to 100 ms Int16 frames at the
   engine's rate, AudioWorklet or the old script processor), and Listener (tokens, the replay buffer, reconnects, forced finals,
   stalls, rest in long quiet, the state shown in a small tag beside the light). Never a key here: the server hands out a
   single-use (ElevenLabs) or ten-minute (OpenAI) token for each session, and only to the Mac itself unless he turned that on. */
(function () {
  'use strict';
  const b64 = i16 => { const u = new Uint8Array(i16.buffer, i16.byteOffset, i16.byteLength); let s = ''; for (let i = 0; i < u.length; i += 0x8000) s += String.fromCharCode.apply(null, u.subarray(i, i + 0x8000)); return btoa(s); };

  /* ---- the engines: rate, connect(token, context), audio(int16), commit(), pause(), backlog(), close(), drop();
     they call o.partial(text), o.final(text), o.closed(info), o.problem({kind, fatal, detail}) */
  const ENGINES = {
    /* ElevenLabs realtime Scribe: elevenlabs.io/docs/api-reference/speech-to-text/v-1-speech-to-text-realtime */
    elevenlabs(o) {
      let ws = null, first = true, ctx = '', want = false, spk = '', ses = 0, merged = {};
      /* ?voices=1: Scribe v3 Live tells voices apart. The phrase's voice is the commonest speaker_id in its last partial, so a final waits for nothing;
         ids are per session, so each is sent as session:id, and the server marks a phrase in a voice not the session's main one */
      const voice = ws_ => { const n = {}; for (const w of ws_ || []) { let id = w.speaker_id; while (id && merged[id]) id = merged[id]; if (id && w.type !== 'spacing') n[id] = (n[id] || 0) + 1; }
        const top = Object.keys(n).sort((a, b) => n[b] - n[a])[0]; return top ? ses + ':' + top : ''; };
      const KIND = { auth_error: ['auth', true], quota_exceeded: ['credit', true], unaccepted_terms: ['auth', true], invalid_request: ['input', true],
        rate_limited: ['busy', false], resource_exhausted: ['busy', false], queue_overflow: ['busy', false], session_time_limit_exceeded: ['limit', false],
        commit_throttled: ['busy', false], chunk_size_exceeded: ['input', false], input_error: ['input', false], insufficient_audio_activity: ['limit', false],
        transcriber_error: ['other', false], error: ['other', false], keyterms_update_rejected: ['input', false] };
      return {
        rate: 16000, name: 'ElevenLabs' + (o.model === 'scribe_v3_live' ? ' (Scribe v3 Live)' : ''),
        connect(tok, context) {
          first = true; ctx = (context || '').slice(-50); want = false; spk = ''; ses++; merged = {};
          const q = new URLSearchParams({ model_id: o.model || 'scribe_v2_realtime', token: tok.token, audio_format: 'pcm_16000', commit_strategy: 'vad', vad_silence_threshold_secs: '0.8', language_code: o.lang || 'en' });
          for (const k of (tok.keyterms || []).slice(0, 100)) q.append('keyterms', k);
          if (o.voices) q.set('diarize', 'true');
          return new Promise((res, rej) => {
            let up = false; ws = new WebSocket(tok.ws + '?' + q); const me = ws;
            ws.onopen = () => { up = true; res(); };
            ws.onerror = () => { if (!up) rej(new Error('could not connect')); };
            ws.onclose = e => { if (me === ws || !ws) o.closed({ code: e.code, reason: e.reason, wasUp: up }); };
            ws.onmessage = m => { let d; try { d = JSON.parse(m.data); } catch (e) { return; } const t = d.message_type;
              if (t === 'partial_transcript') { o.partial(d.text || ''); if (o.voices && d.words) spk = voice(d.words); }
              else if (t === 'committed_transcript') { o.final(d.text || '', spk); spk = ''; }
              else if (t === 'speakers_merged') merged[d.from_speaker_id] = d.to_speaker_id;
              else if (t === 'diarized_transcript' && o.dbg) o.dbg('diarized', d.segment_index, voice(d.words), (d.text || '').slice(0, 60));
              else if (KIND[t]) o.problem({ kind: KIND[t][0], fatal: KIND[t][1], detail: t + (d.error ? ': ' + d.error : '') }); };
          });
        },
        audio(i16) { if (!ws || ws.readyState !== 1) return false; const m = { message_type: 'input_audio_chunk', audio_base_64: b64(i16), commit: want, sample_rate: 16000 }; want = false; if (first && ctx) m.previous_text = ctx; first = false; ws.send(JSON.stringify(m)); return true; },
        commit() { want = true; },          /* with the next chunk */
        pause() {},                         /* the service commits by itself after 0.8 s of silence */
        backlog() { return ws ? ws.bufferedAmount * 0.75 / 2 / 16000 : 0; },
        close() { const w = ws; ws = null; try { w && w.close(); } catch (e) {} },
        drop() { try { ws && ws.close(4000, 'restart'); } catch (e) {} },
      };
    },
    /* OpenAI realtime transcription (gpt-live-transcribe). Written from developers.openai.com/api/docs/guides/realtime-transcription
       (Dec 2026) and NOT TESTED: there was no OpenAI key on the Mac. The page commits at its own pauses: this model takes no server VAD. */
    openai(o) {
      let ws = null, items = new Map(), order = [], since = 0;
      const show = () => o.partial(order.filter(id => items.has(id)).map(id => items.get(id)).join(' ').trim());
      return {
        rate: 24000, name: 'OpenAI',
        connect(tok) {
          items = new Map(); order = []; since = 0;
          return new Promise((res, rej) => {
            let up = false; ws = new WebSocket(tok.ws, ['realtime', 'openai-insecure-api-key.' + tok.token]); const me = ws;
            ws.onopen = () => { up = true;
              ws.send(JSON.stringify({ type: 'session.update', session: { type: 'transcription', audio: { input: { format: { type: 'audio/pcm', rate: 24000 },
                transcription: { model: o.model || 'gpt-live-transcribe', languages: [o.lang || 'en'], keywords: (tok.keyterms || []).filter(k => !/[<>\n]/.test(k)).slice(0, 100), delay: 'low' }, turn_detection: null } } } }));
              res(); };
            ws.onerror = () => { if (!up) rej(new Error('could not connect')); };
            ws.onclose = e => { if (me === ws || !ws) o.closed({ code: e.code, reason: e.reason, wasUp: up }); };
            ws.onmessage = m => { let d; try { d = JSON.parse(m.data); } catch (e) { return; } const t = d.type;
              if (t === 'input_audio_buffer.committed' && d.item_id && !items.has(d.item_id)) { items.set(d.item_id, ''); order.push(d.item_id); }
              else if (t === 'conversation.item.input_audio_transcription.delta') { if (!items.has(d.item_id)) { items.set(d.item_id, ''); order.push(d.item_id); } items.set(d.item_id, items.get(d.item_id) + (d.delta || '')); show(); }
              else if (t === 'conversation.item.input_audio_transcription.completed') { items.delete(d.item_id); order = order.filter(i => i !== d.item_id); o.final(d.transcript || ''); show(); }
              else if (t === 'conversation.item.input_audio_transcription.failed') o.problem({ kind: 'other', fatal: false, detail: 'a piece failed' });
              else if (t === 'error') { const e = d.error || {}, c = String(e.code || e.type || ''), msg = String(e.message || '');
                if (c === 'input_audio_buffer_commit_empty') return;
                const auth = /auth|api_key|unauthor|permission/i.test(c + msg), credit = /quota|billing|insufficient/i.test(c + msg);
                o.problem({ kind: auth ? 'auth' : credit ? 'credit' : /rate/i.test(c) ? 'busy' : 'other', fatal: auth || credit || c === 'invalid_request_error', detail: (c + ' ' + msg).slice(0, 120) }); } };
          });
        },
        audio(i16) { if (!ws || ws.readyState !== 1) return false; ws.send(JSON.stringify({ type: 'input_audio_buffer.append', audio: b64(i16) })); since += i16.length / 24000; if (since > 20) this.commit(); return true; },
        commit() { if (ws && ws.readyState === 1 && since > 0.3) { ws.send(JSON.stringify({ type: 'input_audio_buffer.commit' })); since = 0; } },
        pause() { this.commit(); },
        backlog() { return ws ? ws.bufferedAmount * 0.75 / 2 / 24000 : 0; },
        close() { const w = ws; ws = null; try { this.commit && w && w.readyState === 1 && w.send(JSON.stringify({ type: 'input_audio_buffer.commit' })); w && w.close(); } catch (e) {} },
        drop() { try { ws && ws.close(4000, 'restart'); } catch (e) {} },
      };
    },
  };

  /* ---- the microphone, as Int16 frames of 100 ms at the engine's rate */
  const WORKLET = `class Tap extends AudioWorkletProcessor {
    constructor(o) { super(); const p = o.processorOptions; this.step = sampleRate / p.rate; this.n = Math.round(p.rate / 10); this.buf = new Int16Array(this.n); this.k = 0; this.pos = 0; this.prev = 0; this.sq = 0; }
    process(inp) { const ch = inp[0] && inp[0][0]; if (!ch) return true;
      for (let i = 0; i < ch.length; i++) { const v = ch[i]; this.sq += v * v;
        while (this.pos <= 1) { const s = this.prev + (v - this.prev) * this.pos; this.buf[this.k++] = Math.max(-32768, Math.min(32767, s * 32767)); this.pos += this.step;
          if (this.k === this.n) { this.port.postMessage({ pcm: this.buf, level: Math.sqrt(this.sq / (this.n * this.step)) }, [this.buf.buffer]); this.buf = new Int16Array(this.n); this.k = 0; this.sq = 0; } }
        this.pos -= 1; this.prev = v; }
      return true; } }
  registerProcessor('tap', Tap);`;
  async function capture(rate, onFrame) {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true, channelCount: 1 } });
    let ac; try { ac = new AudioContext({ sampleRate: rate }); } catch (e) { ac = new AudioContext(); }      /* the browser resamples where it can; else the tap does */
    const src = ac.createMediaStreamSource(stream); let node;
    if (ac.audioWorklet) {
      await ac.audioWorklet.addModule(URL.createObjectURL(new Blob([WORKLET], { type: 'text/javascript' })));
      node = new AudioWorkletNode(ac, 'tap', { processorOptions: { rate } }); node.port.onmessage = e => onFrame(e.data.pcm, e.data.level);
    } else {     /* old browsers: the script processor (MediaRecorder is no use: both services take raw PCM only) */
      node = ac.createScriptProcessor(4096, 1, 1); const step = ac.sampleRate / rate, n = rate / 10; let buf = new Int16Array(n), k = 0, pos = 0, prev = 0, sq = 0;
      node.onaudioprocess = e => { const ch = e.inputBuffer.getChannelData(0); for (let i = 0; i < ch.length; i++) { const v = ch[i]; sq += v * v; while (pos <= 1) { buf[k++] = Math.max(-32768, Math.min(32767, (prev + (v - prev) * pos) * 32767)); pos += step; if (k === n) { onFrame(buf, Math.sqrt(sq / (n * step))); buf = new Int16Array(n); k = 0; sq = 0; } } pos -= 1; prev = v; } };
      node.connect(ac.destination);
    }
    src.connect(node);
    if (ac.state === 'suspended') { try { await ac.resume(); } catch (e) {} }
    const label = (stream.getAudioTracks()[0] || {}).label || '';
    return { label, stop() { try { src.disconnect(); node.disconnect(); } catch (e) {} stream.getTracks().forEach(t => t.stop()); try { ac.close(); } catch (e) {} } };
  }

  /* ---- words after a replay can repeat the end of the last final (1.5 s of overlap is sent again): drop the repeat */
  const toks = s => s.toLowerCase().replace(/[^a-z0-9' ]+/g, ' ').split(/\s+/).filter(Boolean);
  function unrepeat(prev, text) { const a = toks(prev).slice(-12), words = text.trim().split(/\s+/), b = toks(text);
    for (let k = Math.min(a.length, b.length, 12); k >= 2; k--) { if (a.slice(-k).join(' ') === b.slice(0, k).join(' ')) { let n = 0, out = 0; while (out < words.length && n < k) { if (toks(words[out]).length) n++; out++; } return words.slice(out).join(' '); } }
    return text; }

  /* a segment that begins just after a forced final sometimes opens with an invented murmur ("Mm-hmm ..."): drop it */
  const tidy = t => (t || '').replace(/^\s*(?:(?:mm-?hmm|uh-?huh|mhm|hmm|um|uh)\b[.,!?]*\s*(?:\.\.\.|\u2026)?\s*)+/i, '');

  /* ---- the listener */
  let cur = null, tagEl = null;
  function tag(text, kind) {
    if (!tagEl) { tagEl = document.createElement('span'); tagEl.id = 'livetag'; tagEl.style.cssText = 'opacity:.8;letter-spacing:.02em;white-space:nowrap'; const h = document.getElementById('hud'); if (h) h.insertBefore(tagEl, h.firstChild); }
    tagEl.textContent = text || ''; tagEl.style.color = kind === 'bad' ? '#ff8a7a' : kind === 'warn' ? '#ffb86b' : '';
    if (text && kind) { const h = document.getElementById('hud'); if (h) h.style.opacity = 1; }
  }

  function Listener(B, engName, model) {
    const L = B.L, lang = (B.Q.get('lang') || navigator.language || 'en').slice(0, 2).toLowerCase();
    const REPLAY_S = 30, OVERLAP = 15, PREROLL = 15, REST_S = 180, LATE_S = 2.5, FORCE_S = 6, STALL_S = 6;
    const dbg = (...a) => { if (B.Q.get('sttdebug')) console.log('[stt]', ...a); };
    const M = { st: '', hist: [], up: false, tries: 0, heard: '', lastText: 0, lastFinal: performance.now(), dips: [], speechAt: 0, speechRun: 0, quietRun: 0, sent: 0, sessions: 0,
      stalls: 0, resting: false, stopped: false, dead: false, lateAt: 0, afterReplay: false, cap: null, opening: false };
    const set = (s, why) => { if (M.st === s && !why) return; M.st = s;
      const live = 'live' + (B.Q.get('engine') === 'openai' ? ' · OpenAI' : '');
      if (s === 'listening') tag(live, ''); else if (s === 'connecting') tag(live + ' · starting', ''); else if (s === 'late') tag(live + ' · words arriving late', 'warn');
      else if (s === 'reconnecting') tag(live + ' · reconnecting', 'warn'); else if (s === 'resting') tag(live + ' · resting in the quiet', '');
      else if (s === 'failed') tag('browser · live stopped: ' + why, 'bad'); else if (s === 'stopped') tag('', ''); };
    const eng = ENGINES[engName]({ model, lang, voices: !!B.Q.get('voices') && engName === 'elevenlabs', dbg: B.Q.get('sttdebug') ? dbg : null,
      partial: t => { t = tidy(t); if (!t.trim()) return;      /* empty partials come while a session is warming up: they are not words */
        M.lastText = performance.now(); M.stalls = 0; if (M.st === 'late' || M.st === 'reconnecting') set('listening'); if (M.afterReplay) t = unrepeat(M.heard, t); if (t && L.on) B.say(t, false); },
      final: (t, who) => { t = tidy(t); const now = performance.now(); M.lastText = M.lastFinal = now; M.dips = []; M.stalls = 0; M.hist = M.hist.slice(-OVERLAP);      /* keep 1.5 s: a commit is reported after the next words have begun */
        if (M.afterReplay) { t = unrepeat(M.heard, t); M.afterReplay = false; }
        if (t && t.trim()) { M.heard = (M.heard + ' ' + t).slice(-400); if (L.on) { if (who) B.say(t, true, false, who); else B.say(t, true); dbg('final', who || '-', t.slice(0, 60)); } } },
      closed: () => { M.up = false; if (M.stopped || M.resting || M.dead) return; reconnect(); },
      problem: p => { if (p.fatal) fail(p.kind === 'credit' ? 'out of credit' : p.kind === 'auth' ? 'the service refused' : p.detail); } });
    /* a spare token is fetched as each session opens, so a reconnect does not wait for one (minting took 5 to 13 s at times) */
    async function token() { const sp = M.spare; M.spare = null; if (sp && performance.now() - sp.at < 8 * 60000) return sp.tok; return fetchToken(); }
    function refill() { if (M.spare || M.refilling || M.stopped || M.dead) return; M.refilling = true; fetchToken().then(t => { M.spare = { tok: t, at: performance.now() }; }).catch(() => {}).then(() => { M.refilling = false; }); }
    async function fetchToken() {
      const r = await fetch('sttlive?engine=' + engName + '&pid=' + encodeURIComponent(L.pid), { method: 'POST' }); let d = {}; try { d = await r.json(); } catch (e) {}
      if (!r.ok) { const e = new Error(d.error || ('the Mac said ' + r.status)); e.status = r.status; throw e; } return d; }
    async function open() {
      M.opening = true;
      try { const tk = await token(); await eng.connect(tk, M.heard); } finally { M.opening = false; }
      M.up = true; M.tries = 0; M.sessions++; M.openAt = performance.now(); setTimeout(refill, 3000); M.afterReplay = M.sessions > 1 && M.hist.length > 0;
      for (const f of M.hist) { eng.audio(f); M.sent += f.length / eng.rate; }      /* everything since the last final (and any gap) again, at once */
    }
    function fail(why) { if (M.dead) return; M.dead = true; set('failed', why); eng.close(); if (M.cap) M.cap.stop(); M.cap = null; B.fallback(why); }
    function refused(e) { return e && (e.status === 403 || e.status === 503 || e.status === 502); }      /* 429 and 504 (the service slow to give a token) are tried again */
    function reconnect() {
      if (M.stopped || M.dead || M.opening) return; set('reconnecting');
      const wait = [250, 500, 1000, 2000, 4000, 8000][Math.min(M.tries, 5)]; M.tries++;
      if (M.tries > 7) return fail('cannot reach the service');
      setTimeout(async () => { if (M.stopped || M.dead || M.up || M.resting) return; try { await open(); set('listening'); } catch (e) { if (refused(e)) fail(e.message); else reconnect(); } }, wait);
    }
    function frame(pcm, level) {
      if (!M.nf++) dbg('first frame', M.stopped, M.dead, M.up);
      if (M.stopped || M.dead) return;
      const now = performance.now(), loud = level > 0.012;
      if (level > 0.003) L.soundAt = now;
      const mic = document.getElementById('mic'); if (mic) mic.classList.toggle('loud', loud && L.on);
      if (loud) { M.speechRun += 0.1; M.quietRun = 0; if (M.speechRun > 0.2) M.speechAt = now; } else { M.quietRun += 0.1; if (M.quietRun > 0.6 && M.speechRun > 0.3) { eng.pause(); M.speechRun = 0; } }
      M.hist.push(pcm); const cap = (M.resting ? PREROLL : REPLAY_S * 10); if (M.hist.length > cap) M.hist.splice(0, M.hist.length - cap);
      if (M.resting) { if (M.speechAt && now - M.speechAt < 300 && !M.opening) { M.resting = false; set('connecting'); open().then(() => set('listening')).catch(e => refused(e) ? fail(e.message) : reconnect()); } return; }
      if (!M.up) return;
      /* finals often: in a noisy room the service heard no pause for 35 s. After 6 s without one, ask at the next dip in level (or 3 s later) */
      if (now - M.lastFinal > FORCE_S * 1000) { M.dips.push(level); const srt = M.dips.slice(-30).sort((a, b) => a - b), med = srt[srt.length >> 1];      /* a real dip: near silence, or under half the recent level */
        if ((M.dips.length >= 5 && (level < 0.006 || level < med * 0.5)) || now - M.lastFinal > (FORCE_S + 4) * 1000) { eng.commit(); M.lastFinal = now; M.dips = []; } }
      eng.audio(pcm); M.sent += pcm.length / eng.rate;
      /* silence is billed: after three minutes with no speech and no words, close and wait for the next speech (a 1.5 s pre-roll is kept) */
      if (now - Math.max(M.speechAt, M.lastText, M.startAt) > REST_S * 1000) { M.resting = true; eng.close(); M.up = false; set('resting'); return; }
      /* late: speech going in, nothing coming back; a stalled session (seen in tests) is replaced after 6 s */
      const late = (M.speechAt && now - M.speechAt < 1000 && now - M.lastText > LATE_S * 1000 && M.speechRun > LATE_S) || eng.backlog() > 1;
      if (late && M.st === 'listening') { set('late'); M.lateAt = now; } else if (!late && M.st === 'late') set('listening');
      const since = Math.max(M.lastText, M.openAt || 0);      /* a stalled session: speech going in for a while and no word back. Seen in half the page tests on a session's first minute; a fresh one (spare token, the same audio again) answered at once */
      if (now - since > (STALL_S + 1) * 1000 && M.speechAt - since > 3000 && now - M.speechAt < 1500) { M.lateAt = now; M.openAt = now; M.stalls++; if (M.stalls <= 2) eng.drop(); }      /* twice at most in a row: in a room of babble with nobody speaking, silence back is the right answer */
    }
    return {
      name: eng.name,
      async start() {
        dbg('start'); M.nf = 0; M.stopped = false; M.dead = false; M.resting = false; M.hist = []; M.startAt = performance.now(); set('connecting');
        if (M.starting) return; M.starting = true;
        let cap; try { cap = await capture(eng.rate, frame); } catch (e) { M.starting = false; L.on = false; L.trouble = e && e.name === 'NotAllowedError' ? 'blocked' : 'nomic'; set('stopped'); B.hud(); return; }
        M.starting = false; if (M.stopped) { cap.stop(); return; }      /* stopped while the microphone was opening */
        M.cap = cap; L.audioAt = performance.now(); if (cap.label) L.micLabel = cap.label.replace(/^Default - /, '');
        try { await open(); if (M.stopped) { eng.close(); M.up = false; return; } set('listening'); } catch (e) { if (M.stopped) return; if (refused(e)) fail(e.message); else reconnect(); }
        B.hud();
      },
      stop() { dbg('stop'); M.stopped = true; eng.close(); M.up = false; if (M.cap) M.cap.stop(); M.cap = null; if (!M.dead) set('stopped'); const mic = document.getElementById('mic'); if (mic) mic.classList.remove('loud'); },
      dead: () => M.dead,
      idle: () => M.stopped,
      drop() { eng.drop(); },      /* as a dropped connection would (for tests and the status view) */
      stats: () => ({ state: M.st, sessions: M.sessions, sent_s: Math.round(M.sent), stalls: M.stalls }),
    };
  }

  window.STT = {
    start(B) {
      const want = B.Q.get('engine') === 'openai' ? 'openai' : 'elevenlabs', model = B.Q.get('model') || (B.Q.get('voices') && want === 'elevenlabs' ? 'scribe_v3_live' : '');
      if (cur && !cur.dead() && !cur.idle()) { B.L.rec = cur.rec; return cur; }      /* asked twice while starting: one listener */
      if (cur) cur.stop();
      cur = Listener(B, want, model);
      const me = cur; cur.rec = B.L.rec = { start: () => { if (cur === me && !me.dead()) me.start(); }, stop: () => me.stop() };
      cur.start();
      return cur;
    },
    stop() { if (cur) cur.stop(); cur = null; tag('', ''); },
    name() { return cur ? cur.name : ''; },
    stats() { return cur ? cur.stats() : null; },
    drop() { if (cur) cur.drop(); },
  };
})();
