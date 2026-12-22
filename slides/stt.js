/* Live transcription for Telestrator Slides: a second way of listening beside the browser's own recogniser.
   Loaded by index.html only when asked for (?stt=live, or the l key): it spends ElevenLabs (or OpenAI) credits, about 24 a minute.
   Measured and designed in STT-PLAN.md (8 Dec 2026). The page gives it a small bridge and it gives the page words through the
   page's own say(text, final), so /say, the ear and the author see nothing new but how: 'live'.

   window.STT.start(B)   B: { L, say, hud, Q, $, pause(on), fallback(why) }   sets B.L.rec = { start, stop } and listens
   window.STT.stop()     closes the session and the microphone
   window.STT.resumeAfterSleep()   checks the existing listener after a long page suspension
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
      /* Scribe v3 Live tells voices apart, word by word, in a message about a tenth of a second behind the settled phrase. A phrase is held that long and
         passed on in turns, one for each change of voice (a single stray word stays with its neighbours). Ids are per session, so each goes as session:id */
      let held = null, wait = 0;
      const letGo = words => { if (!held) return; clearTimeout(wait); const text = held; held = null; const runs = [];
        for (const w of words || []) { if (w.type === 'spacing' || !(w.text || '').trim()) continue; let id = w.speaker_id || ''; while (merged[id]) id = merged[id]; const last = runs[runs.length - 1]; if (last && last.id === id) last.w.push(w.text.trim()); else runs.push({ id, w: [w.text.trim()] }); }
        for (let i = 1; i < runs.length - 1; i++) if (runs[i].w.length === 1 && runs[i - 1].id === runs[i + 1].id) { runs[i - 1].w.push(...runs[i].w, ...runs[i + 1].w); runs.splice(i--, 2); }
        if (!runs.length) return o.final(text, spk ? ses + ':' + spk : ''); for (const r of runs) o.final(r.w.join(' '), r.id ? ses + ':' + r.id : ''); };
      const begins = t => t.toLowerCase().replace(/[^\p{L}\p{N}]/gu, '').slice(0, 12);
      const voice = ws_ => { const n = {}; for (const w of ws_ || []) if (w.speaker_id && w.type !== 'spacing') n[w.speaker_id] = (n[w.speaker_id] || 0) + 1; return Object.keys(n).sort((a, b) => n[b] - n[a])[0] || ''; };
      const KIND = { auth_error: ['auth', true], quota_exceeded: ['credit', true], unaccepted_terms: ['auth', true], invalid_request: ['input', true],
        rate_limited: ['busy', false], resource_exhausted: ['busy', false], queue_overflow: ['busy', false], session_time_limit_exceeded: ['limit', false],
        commit_throttled: ['busy', false], chunk_size_exceeded: ['input', false], input_error: ['input', false], insufficient_audio_activity: ['limit', false],
        transcriber_error: ['other', false], error: ['other', false], keyterms_update_rejected: ['input', false] };
      return {
        rate: 16000, name: 'ElevenLabs' + (o.model === 'scribe_v3_live' ? ' (Scribe v3 Live)' : ''),
        connect(tok, context) {
          letGo(); first = true; ctx = (context || '').slice(-50); want = false; spk = ''; ses++; merged = {};
          const q = new URLSearchParams({ model_id: o.model || 'scribe_v2_realtime', token: tok.token, audio_format: 'pcm_16000', commit_strategy: 'vad', vad_silence_threshold_secs: '0.8', language_code: o.lang || 'en' });
          for (const k of (tok.keyterms || []).slice(0, 100)) q.append('keyterms', k);
          if (o.voices) q.set('diarize', 'true');
          return new Promise((res, rej) => {
            let up = false; ws = new WebSocket(tok.ws + '?' + q); const me = ws;
            ws.onopen = () => { up = true; res(); };
            ws.onerror = () => { if (!up) rej(new Error('could not connect')); };
            ws.onclose = e => { if (!up) return rej(new Error('connection closed during setup')); if (me === ws) o.closed({ code: e.code, reason: e.reason, wasUp: up }); };
            ws.onmessage = m => { if (me !== ws) return; let d; try { d = JSON.parse(m.data); } catch (e) { return; } const t = d.message_type;
              if (t === 'partial_transcript') { o.partial(d.text || ''); if (o.voices && d.words) spk = voice(d.words); }
              else if (t === 'committed_transcript') { letGo(); if (o.voices && (d.text || '').trim()) { held = d.text; wait = setTimeout(letGo, 400); } else o.final(d.text || ''); }
              else if (t === 'speakers_merged') merged[d.from_speaker_id] = d.to_speaker_id;
              else if (t === 'diarized_transcript') { const heard = begins((d.words || []).filter(w => w.type !== 'spacing').map(w => w.text || '').join('')); if (held && heard && heard === begins(held)) letGo(d.words); }     /* one that comes late belongs to a phrase already passed on */
              else if (KIND[t]) o.problem({ kind: KIND[t][0], fatal: KIND[t][1], detail: t + (d.error ? ': ' + d.error : '') }); };
          });
        },
        audio(i16) { if (!ws || ws.readyState !== 1) return false; const m = { message_type: 'input_audio_chunk', audio_base_64: b64(i16), commit: want, sample_rate: 16000 }; want = false; if (first && ctx) m.previous_text = ctx; first = false; ws.send(JSON.stringify(m)); return true; },
        commit() { want = true; },          /* with the next chunk */
        pause() {},                         /* the service commits by itself after 0.8 s of silence */
        backlog() { return ws ? ws.bufferedAmount * 0.75 / 2 / 16000 : 0; },
        flush() { letGo(); },
        close() { letGo(); const w = ws; ws = null; try { w && w.close(); } catch (e) {} },
        drop() { try { ws && ws.close(4000, 'restart'); } catch (e) {} },
      };
    },
    /* OpenAI realtime transcription (gpt-live-transcribe). Written from developers.openai.com/api/docs/guides/realtime-transcription
       (Dec 2026) The page commits at its own pauses: this model takes no server VAD. */
    openai(o) {
      // The server can finish two consecutive utterances in reverse order.
      // Pair each commit with its original audio boundary and release only a
      // contiguous prefix. Deltas may arrive before the corresponding commit.
      let ws = null, frames = 0, lastCommit = 0;
      const items = new Map(), turns = [];
      // A Mac can suspend the page's monotonic clock while the network moves on.
      const overdue = () => turns.length && Math.max(performance.now() - turns[0].at, Date.now() - turns[0].wall) > 10500;
      function flush() {
        while (turns.length && items.get(turns[0].id)?.done) {
          const {id, end, at} = turns.shift(), {text} = items.get(id);
          items.delete(id);
          o.final(text, undefined, frames - end, performance.now() - at);
        }
        const ordered = turns.map(t => t.id).filter(Boolean);
        for (const id of items.keys()) if (!ordered.includes(id)) ordered.push(id);
        o.partial(ordered.map(id => items.get(id)?.text || '').join(' ').trim());
      }
      return {
        rate: 24000, name: 'OpenAI',
        connect(tok) {
          items.clear(); turns.length = frames = lastCommit = 0;
          return new Promise((res, rej) => {
            let up = false; ws = new WebSocket(tok.ws, ['realtime', 'openai-insecure-api-key.' + tok.token]); const me = ws;
            ws.onopen = () => { up = true;
              // The short-lived credential already carries the session's PCM format and transcription configuration.
              res(); };
            ws.onerror = () => { if (!up) rej(new Error('could not connect')); };
            ws.onclose = e => { if (!up) return rej(new Error('connection closed during setup')); if (me === ws) o.closed({ code: e.code, reason: e.reason, wasUp: up }); };
            ws.onmessage = m => { if (me !== ws) return; let d; try { d = JSON.parse(m.data); } catch (e) { return; } const t = d.type;
              if (t === 'input_audio_buffer.committed' && d.item_id) {
                const pending = turns.find(x => !x.id);
                if (pending && !turns.some(x => x.id === d.item_id)) pending.id = d.item_id;
                flush();
              } else if (t === 'conversation.item.input_audio_transcription.delta') {
                const row = items.get(d.item_id) || {text: ''};
                if (!row.done) { row.text += d.delta || ''; items.set(d.item_id, row); flush(); }
              } else if (t === 'conversation.item.input_audio_transcription.completed') {
                items.set(d.item_id, {text: d.transcript || '', done: true}); flush();
              } else if (t === 'conversation.item.input_audio_transcription.failed') this.drop();
              else if (t === 'error') { const e = d.error || {}, c = String(e.code || e.type || ''), msg = String(e.message || '');
                if (c === 'input_audio_buffer_commit_empty') return;
                const auth = /auth|api_key|unauthor|permission/i.test(c + msg), credit = /quota|billing|insufficient/i.test(c + msg);
                o.problem({ kind: auth ? 'auth' : credit ? 'credit' : /rate/i.test(c) ? 'busy' : 'other', fatal: auth || credit || c === 'invalid_request_error', detail: (c + ' ' + msg).slice(0, 120) }); } };
          });
        },
        audio(i16) {
          if (!ws || ws.readyState !== 1) return false;
          if (overdue()) { this.drop(); return false; }
          ws.send(JSON.stringify({ type: 'input_audio_buffer.append', audio: b64(i16) }));
          if (++frames - lastCommit >= 70) this.commit();
          return true;
        },
        commit() {
          if (ws && ws.readyState === 1 && frames > lastCommit) {
            ws.send(JSON.stringify({ type: 'input_audio_buffer.commit' }));
            turns.push({id: null, end: frames, at: performance.now(), wall: Date.now()});
            lastCommit = frames;
          }
        },
        pending() { return turns.length; },
        resumeAfterSleep() {
          if (!ws || ws.readyState !== 1 || overdue()) return this.drop();
          // Ask for the words already sent. A half-open connection will now
          // be covered by the ordinary outstanding-commit timeout.
          if (frames - lastCommit >= 2) this.commit();
        },
        pause() { this.commit(); },
        backlog() { return ws ? ws.bufferedAmount * 0.75 / 2 / 24000 : 0; },
        close() { const w = ws; ws = null; try { w && w.close(); } catch (e) {} },
        drop() {
          // Closing a broken network route can take longer than the replay
          // buffer. Retire it first so late messages cannot reach the listener.
          const w = ws; if (!w) return;
          ws = null;
          try { w.close(4000, 'restart'); } catch (e) {}
          o.closed();
        },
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
  async function capture(rate, onFrame, L, signal, disconnected) {
    const audio = { echoCancellation: true, noiseSuppression: true, autoGainControl: true, channelCount: 1 };
    // Honor an explicit choice. If the selected device disappears, don't
    // silently start listening through a different microphone in the room.
    if (L.micId && L.micId !== 'default') audio.deviceId = {exact: L.micId};
    const stream = await navigator.mediaDevices.getUserMedia({audio});
    L.liveStream = stream;
    const track = stream.getAudioTracks()[0];
    let ac, src, node, watchdog;
    function release() {
      clearInterval(watchdog);
      if (track) track.onended = track.onmute = track.onunmute = null;
      if (ac) ac.onstatechange = null;
      if (node) node.onprocessorerror = null;
      try { src?.disconnect(); node?.disconnect(); } catch (e) {}
      if (L.liveStream === stream) L.liveStream = null;
      stream.getTracks().forEach(t => t.stop());
      if (ac) ac.close().catch(() => {});
    }
    // A permission prompt or AudioWorklet load can outlive the old talk.
    if (signal.aborted) { release(); return; }
    signal.addEventListener('abort', release, {once: true});
    try {
      if (!track || track.readyState === 'ended') throw new DOMException('Missing microphone', 'NotFoundError');
      track.onended = disconnected;
      const syncMute = track.onmute = track.onunmute = () => {
        L.inputMuted = !!track.muted || track.enabled === false;
        if (L.inputMuted) { L.inputLevel = 0; document.getElementById('mic')?.classList.remove('loud'); }
      };
      syncMute();
      L.micLabel = (track.label || '').replace(/^Default - /, '');
      try { ac = new AudioContext({ sampleRate: rate }); } catch (e) { ac = new AudioContext(); }      /* the browser resamples where it can; else the tap does */
      src = ac.createMediaStreamSource(stream);
      if (ac.audioWorklet) {
        const url = URL.createObjectURL(new Blob([WORKLET], {type: 'text/javascript'}));
        try { await ac.audioWorklet.addModule(url); } finally { URL.revokeObjectURL(url); }
        if (signal.aborted) return;
        node = new AudioWorkletNode(ac, 'tap', { processorOptions: { rate } }); node.port.onmessage = e => onFrame(e.data.pcm, e.data.level);
      } else {     /* old browsers: the script processor (MediaRecorder is no use: both services take raw PCM only) */
        node = ac.createScriptProcessor(4096, 1, 1); const step = ac.sampleRate / rate, n = rate / 10; let buf = new Int16Array(n), k = 0, pos = 0, prev = 0, sq = 0;
        node.onaudioprocess = e => { const ch = e.inputBuffer.getChannelData(0); for (let i = 0; i < ch.length; i++) { const v = ch[i]; sq += v * v; while (pos <= 1) { buf[k++] = Math.max(-32768, Math.min(32767, (prev + (v - prev) * pos) * 32767)); pos += step; if (k === n) { onFrame(buf, Math.sqrt(sq / (n * step))); buf = new Int16Array(n); k = 0; sq = 0; } } pos -= 1; prev = v; } };
        node.connect(ac.destination);
      }
      node.onprocessorerror = disconnected;
      src.connect(node);
      // Input route changes and calls can interrupt the audio context.
      // A suspended context's resume promise may hang until a user gesture.
      const resume = () => {
        if (ac.state === 'suspended' || ac.state === 'interrupted') ac.resume().catch(() => {});
      };
      ac.onstatechange = resume;
      resume();
      // Detect missing frames, not silence. Two checks give queued audio
      // time to arrive after the browser throttles a background tab.
      let began = performance.now();
      let stalled = false;
      watchdog = setInterval(() => {
        if (signal.aborted) return;
        if (track.readyState === 'ended') return disconnected();
        if (track.muted || performance.now() - Math.max(began, L.frameAt) < 3500) { stalled = false; return; }
        if (stalled) return disconnected();
        stalled = true; resume();
      }, 1200);
      return () => {
        if (signal.aborted) return false;
        if (track.readyState === 'ended' || ac.state === 'closed') { disconnected(); return false; }
        // Give the same audio source time to deliver its first post-wake frame.
        stalled = false; began = performance.now();
        syncMute(); resume();
        return true;
      };
    } catch (e) {
      signal.removeEventListener('abort', release);
      if (!signal.aborted) release();
      throw e;
    }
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
    const REPLAY_S = 30, OVERLAP = 15, PREROLL = 15, REST_S = 180, LATE_S = 2.5, FORCE_S = 4, STALL_S = 6;
    const dbg = (...a) => { if (B.Q.get('sttdebug')) console.log('[stt]', ...a); };
    const M = { st: '', hist: [], up: false, tries: 0, heard: '', lastText: 0, lastFinal: performance.now(), dips: [], speechAt: 0, speechRun: 0, quietRun: 0, sent: 0, sessions: 0,
      stalls: 0, resting: false, stopped: false, dead: false, lateAt: 0, afterReplay: false, opening: false };
    const input = new AbortController();
    function stopInput() {
      input.abort();
      L.inputLevel = 0; L.inputMuted = false;
      document.getElementById('mic')?.classList.remove('loud');
    }
    function lostInput(why = 'disconnected') {
      if (input.signal.aborted || M.stopped || M.dead || !L.on) return;
      L.trouble = why;
      const pause = B.pause || window.LIVE?.pause;  // a presenter already open may load stt.js lazily
      if (pause) pause(false);    // release the ear and settle any final phrase
      else { L.on = false; L.rec?.stop(); }
      B.hud();
    }
    const set = (s, why) => { if ((M.stopped && s !== 'stopped') || (M.st === s && !why)) return; M.st = s;
      const live = 'live' + (B.Q.get('engine') === 'openai' ? ' · OpenAI' : '');
      if (s === 'listening') tag(live, ''); else if (s === 'connecting') tag(live + ' · starting', ''); else if (s === 'late') tag(live + ' · words arriving late', 'warn');
      else if (s === 'reconnecting') tag(live + ' · reconnecting', 'warn'); else if (s === 'resting') tag(live + ' · resting in the quiet', '');
      else if (s === 'failed') tag('browser · live stopped: ' + why, 'bad'); else if (s === 'stopped') tag('', ''); };
    const eng = ENGINES[engName]({ model, lang, voices: model === 'scribe_v3_live', dbg: B.Q.get('sttdebug') ? dbg : null,
      partial: t => { if (M.stopped || M.dead || M.draining) return; t = tidy(t); if (!t.trim()) return;      /* empty partials come while a session is warming up: they are not words */
        M.part = t; M.lastText = performance.now(); M.stalls = 0; if (M.st === 'late' || M.st === 'reconnecting') set('listening'); if (M.afterReplay) t = unrepeat(M.heard, t); if (t && L.on) B.say(t, false); },
      final: (t, who, remaining, finalMs) => { if (M.stopped || M.dead) return; t = tidy(t); const now = performance.now(); M.part = ''; M.askAt = 0; M.lastText = M.lastFinal = now; M.dips = []; M.stalls = 0; M.tries = 0;
        // Keep precisely the unconfirmed OpenAI audio. ElevenLabs uses overlap.
        M.hist = M.hist.slice(Math.max(0, M.hist.length - (remaining ?? OVERLAP)));
        if (M.afterReplay) { t = unrepeat(M.heard, t); M.afterReplay = false; }
        if (t && t.trim()) { M.heard = (M.heard + ' ' + t).slice(-400); if (L.on || M.draining || M.flushing) { if (Number.isFinite(finalMs)) B.say(t, true, false, who, finalMs); else if (who) B.say(t, true, false, who); else B.say(t, true); dbg('final', who || '-', t.slice(0, 60)); } }
        if (M.draining && !eng.pending()) M.draining(); },
      closed: () => { if (M.up && performance.now() - M.openAt > 30000) M.tries = 0; M.up = false; if (M.draining) return M.draining(); if (M.stopped || M.resting || M.dead) return; reconnect(); },
      problem: p => { if (p.fatal) fail(p.kind === 'credit' ? 'out of credit' : p.kind === 'auth' ? 'the service refused' : p.detail); } });
    // A pending token or handshake otherwise keeps M.opening true indefinitely.
    // Include wall time because browser timers may pause while the Mac sleeps.
    const pending = new Set();
    async function bounded(ms, work) {
      const c = new AbortController(), abort = () => c.abort(), due = Date.now() + ms;
      const expire = () => { if (Date.now() >= due) abort(); };
      const timer = setTimeout(abort, ms);
      pending.add(expire);
      input.signal.addEventListener('abort', abort, {once: true});
      try {
        const cancelled = new Promise((_, reject) => c.signal.addEventListener('abort',
          () => reject(new Error('transcription setup interrupted')), {once: true}));
        const value = await Promise.race([work(c.signal), cancelled]);
        if (Date.now() >= due || c.signal.aborted) throw new Error('transcription setup expired');
        return value;
      } finally {
        clearTimeout(timer);
        pending.delete(expire);
        input.signal.removeEventListener('abort', abort);
      }
    }
    /* a spare token is fetched as each session opens, so a reconnect does not wait for one (minting took 5 to 13 s at times) */
    function fresh(sp) { return sp && Date.now() >= sp.at && Date.now() - sp.at < 8 * 60000; }
    async function token() { const sp = M.spare; M.spare = null; return fresh(sp) ? sp.tok : fetchToken(); }
    function refill() {
      if (fresh(M.spare) || M.refilling || M.stopped || M.dead) return;
      M.refilling = true;
      const at = Date.now();
      fetchToken().then(tok => { M.spare = {tok, at}; }).catch(() => {}).finally(() => { M.refilling = false; });
    }
    function fetchToken() {
      return bounded(15000, async signal => {
        const r = await fetch('sttlive?engine=' + engName + '&pid=' + encodeURIComponent(L.pid), {method: 'POST', signal});
        let d = {}; try { d = await r.json(); } catch (e) {}
        if (!r.ok) { const e = new Error(d.error || ('the Mac said ' + r.status)); e.status = r.status; throw e; }
        return d;
      });
    }
    async function open() {
      M.opening = true;
      try {
        const tk = await token();
        if (M.stopped || M.dead) return;
        await bounded(10000, () => eng.connect(tk, M.heard));
        if (M.stopped || M.dead) { eng.close(); return; }
      } catch (e) {
        eng.close();
        throw e;
      } finally { M.opening = false; }
      M.up = true; M.sessions++; M.openAt = performance.now(); setTimeout(refill, 3000); M.afterReplay = engName !== 'openai' && M.sessions > 1 && M.hist.length > 0;
      for (const f of M.hist) { if (eng.audio(f)) M.sent += f.length / eng.rate; }      /* everything since the last final (and any gap) again, at once */
    }
    const flush = () => { M.flushing = true; eng.flush?.(); M.flushing = false; };      /* a phrase waiting for its speakers is passed on before the listening ends */
    function fail(why) { if (M.stopped || M.dead) return; if (M.draining) return M.draining(); flush(); M.dead = true; set('failed', why); eng.close(); stopInput(); B.fallback(why); }
    function refused(e) { return e && (e.status === 403 || e.status === 503 || e.status === 502); }      /* 429 and 504 (the service slow to give a token) are tried again */
    function reconnect() {
      if (M.stopped || M.dead || M.opening) return; set('reconnecting');
      const wait = [250, 500, 1000, 2000, 4000, 8000][Math.min(M.tries, 5)]; M.tries++;
      if (M.tries > 7) return fail('cannot reach the service');
      setTimeout(async () => { if (M.stopped || M.dead || M.up || M.resting || M.opening) return; try { await open(); set('listening'); } catch (e) { if (refused(e)) fail(e.message); else reconnect(); } }, wait);
    }
    function frame(pcm, level) {
      if (!M.nf++) dbg('first frame', M.stopped, M.dead, M.up);
      if (M.stopped || M.dead || M.draining) return;
      if (L.inputMuted) { level = 0; pcm.fill(0); }
      const now = performance.now(), loud = level > 0.012;
      L.frameAt = now; L.inputLevel = level;
      if (level > 0.003) L.soundAt = now;
      const mic = document.getElementById('mic'); if (mic) mic.classList.toggle('loud', loud && L.on);
      if (loud) { M.speechRun += 0.1; M.quietRun = 0; if (M.speechRun > 0.2) M.speechAt = now; } else { M.quietRun += 0.1; if (M.quietRun > 0.6 && M.speechRun > 0.3) { eng.pause(); M.speechRun = 0; } }
      M.hist.push(pcm); const cap = (M.resting ? PREROLL : REPLAY_S * 10); if (M.hist.length > cap) M.hist.splice(0, M.hist.length - cap);
      if (M.resting) { if (M.speechAt && now - M.speechAt < 300 && !M.opening) { M.resting = false; set('connecting'); open().then(() => set('listening')).catch(e => refused(e) ? fail(e.message) : reconnect()); } return; }
      if (!M.up) return;
      /* finals often: in a noisy room the service heard no pause for 35 s. After 4 s without one, ask at the next real quiet, a third of a second of it, or 13 s later: who is speaking is known only once a phrase settles. Not while a request to Tom is being said: a cut there once lost the number in it for good */
      if (now - M.lastFinal > FORCE_S * 1000) { M.dips.push(level); const srt = M.dips.slice(-30).sort((a, b) => a - b), med = srt[srt.length >> 1], low = v => v < 0.006 || v < med * 0.35, asking = /\b(?:tom|claude)\b[^.?!]*$/i.test(M.part || ''); M.askAt = asking ? M.askAt || now : 0;
        if ((!(asking && now - M.askAt < 5000) && M.dips.length >= 5 && M.dips.slice(-3).every(low)) || now - M.lastFinal > (FORCE_S + 13) * 1000) { eng.commit(); M.lastFinal = now; M.dips = []; } }
      if (eng.audio(pcm)) M.sent += pcm.length / eng.rate;
      /* silence is billed: after three minutes with no speech and no words, close and wait for the next speech (a 1.5 s pre-roll is kept) */
      if (now - Math.max(M.speechAt, M.lastText, M.startAt) > REST_S * 1000) { M.resting = true; eng.close(); M.up = false; set('resting'); return; }
      /* late: speech going in, nothing coming back; a stalled session (seen in tests) is replaced after 6 s */
      const late = (M.speechAt && now - M.speechAt < 1000 && now - M.lastText > LATE_S * 1000 && M.speechRun > LATE_S) || eng.backlog() > 1;
      if (late && M.st === 'listening') { set('late'); M.lateAt = now; } else if (!late && M.st === 'late') set('listening');
      const since = Math.max(M.lastText, M.openAt || 0, M.startAt);      /* a stalled session: speech going in for a while and no word back. Seen in half the page tests on a session's first minute; a fresh one (spare token, the same audio again) answered at once */
      if (now - since > (STALL_S + 1) * 1000 && M.speechAt - since > 3000 && now - M.speechAt < 1500) { M.lateAt = now; M.openAt = now; M.stalls++; if (M.stalls <= 2) eng.drop(); }      /* twice at most in a row: in a room of babble with nobody speaking, silence back is the right answer */
    }
    return {
      name: eng.name,
      async start() {
        dbg('start'); M.nf = 0; M.stopped = false; M.dead = false; M.resting = false; M.hist = []; M.startAt = performance.now(); set('connecting');
        if (M.starting) return; M.starting = true;
        Object.assign(L, {audioAt: 0, soundAt: 0, frameAt: 0, micLabel: '', inputLevel: 0, inputMuted: false});
        try { M.resumeInput = await capture(eng.rate, frame, L, input.signal, () => lostInput()); }
        catch (e) {
          M.starting = false;
          if (e.name === 'NotAllowedError' || e.name === 'SecurityError') return lostInput('blocked');
          if (e.name === 'NotFoundError' || e.name === 'OverconstrainedError') return lostInput('nomic');
          return lostInput();
        }
        M.starting = false; if (M.stopped) return;
        L.audioAt = performance.now();
        try { await open(); if (M.stopped) { eng.close(); M.up = false; return; } set('listening'); } catch (e) { if (M.stopped) return; if (refused(e)) fail(e.message); else reconnect(); }
        B.hud();
      },
      resumeAfterSleep() {
        if (!L.on || M.stopped || M.dead || M.draining || input.signal.aborted) return;
        if (!M.resumeInput?.()) return;
        // Time asleep counts toward credential expiry, not toward room
        // silence or an unanswered stretch of speech on a healthy socket.
        M.startAt = performance.now();
        M.speechRun = M.quietRun = 0;
        for (const expire of pending) expire();
        if (!fresh(M.spare)) M.spare = null;
        if (M.up && !M.resting) eng.resumeAfterSleep?.();
      },
      stop(drain = false) {
        if (M.stopped) return;
        stopInput();
        // Space stops capturing now, then gives the already-spoken tail a
        // bounded time to settle. New talk, hand-off and resume cancel this.
        if (drain && M.up && eng.pending && !M.draining) {
          eng.commit();
          if (eng.pending()) return new Promise(resolve => {
            const timer = setTimeout(() => this.stop(), 1800);
            M.draining = () => { clearTimeout(timer); M.draining = null; this.stop(); resolve(); };
          });
        }
        if (M.draining) return M.draining();
        if (drain) flush();
        dbg('stop'); M.stopped = true; eng.close(); M.up = false;
        if (!M.dead) set('stopped');
      },
      dead: () => M.dead,
      idle: () => M.stopped,
      drop() { eng.drop(); },      /* as a dropped connection would (for tests and the status view) */
      stats: () => ({ state: M.st, sessions: M.sessions, sent_s: Math.round(M.sent), stalls: M.stalls }),
    };
  }

  window.STT = {
    start(B) {
      const want = B.Q.get('engine') === 'openai' ? 'openai' : 'elevenlabs', model = B.Q.get('model') || (want === 'elevenlabs' ? 'scribe_v3_live' : '');
      if (cur && !cur.dead() && !cur.idle()) { B.L.rec = cur.rec; return cur; }      /* asked twice while starting: one listener */
      if (cur) cur.stop();
      cur = Listener(B, want, model);
      const me = cur; cur.rec = B.L.rec = {
        start: () => { if (cur === me && !me.dead()) { me.stop(); window.STT.start(B); } },
        stop: (drain = false) => me.stop(drain)
      };
      cur.start();
      return cur;
    },
    stop() { if (cur) cur.stop(); cur = null; tag('', ''); },
    resumeAfterSleep() { cur?.resumeAfterSleep(); },
    name() { return cur ? cur.name : ''; },
    stats() { return cur ? cur.stats() : null; },
    drop() { if (cur) cur.drop(); },
  };
})();
