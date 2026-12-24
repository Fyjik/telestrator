/* Present the same audience page as the second-window link. Chrome can
   render that URL itself on a wireless display, even on a loopback board.
   Never pass the presenter's query string or start a second microphone. */
function installCasting({L, $, audienceURL}) {
  const buttons = document.querySelectorAll('button.cast'), dialog = $('castHelp');
  const apple = /iPhone|iPad|iPod/.test(navigator.userAgent) ||
    (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
  const android = /Android/.test(navigator.userAgent);
  const mirror = apple || android || !!window.TELE_WEB;
  let pending, connection;

  function display() {
    const label = pending ? 'Choose a display…' : connection ? 'Stop casting' : apple ? 'AirPlay' : 'Cast';
    for (const button of buttons) {
      button.querySelector('span').textContent = button.id && !apple ? label.toLowerCase() : label;
      // Keep keyboard focus on Cast while the browser owns the picker.
      button.setAttribute('aria-disabled', String(!!pending));
      button.setAttribute('aria-pressed', String(!!connection));
      button.title = connection ? 'Stop casting' : 'Show the board on a TV or projector';
    }
  }
  function help(missing) {
    $('castTitle').textContent = apple ? 'Mirror with AirPlay' : android ? 'Cast your screen' :
      missing ? 'No display found' : 'Cast from Chrome';
    $('castSteps').textContent = apple ?
      'On the same Wi-Fi as your TV, open Control Center, tap Screen Mirroring and choose your TV.' :
      android ? 'Join the TV’s Wi-Fi. In Google Home, hold down the TV tile. Tap Cast → Cast my screen. If asked, choose this browser.' :
      mirror ? 'In Chrome, open the ⋮ menu, choose Cast and select your TV. Choose this tab as the source.' :
      'In Chrome, open the audience tab below. In that tab, open the ⋮ menu and choose Cast, save, and share → Cast. Select your TV.';
    $('castTip').textContent = mirror ?
      'Mirroring can show your whole screen. Hide the controls, then tap the board to bring them back.' :
      'Use the same Wi-Fi as the TV. Keep speaking in this tab. Only the drawings go on the TV.';
    $('castTab').hidden = mirror;
    $('castHide').hidden = !mirror;
    $('castHide').textContent = document.body.classList.contains('mirroring') ? 'Show controls' :
      L.started ? 'Hide controls' : 'Hide controls at start';
    dialog.showModal();
  }
  $('castTab').href = audienceURL;
  $('castTab').onclick = $('castDone').onclick = () => dialog.close();
  $('castHide').onclick = () => {
    dialog.close();
    $('panel').classList.remove('open');
    document.body.classList.toggle('mirroring');
  };
  function restore(e) {
    if (!L.started || !document.body.classList.contains('mirroring')) return;
    document.body.classList.remove('mirroring');
    e.preventDefault();
    e.stopImmediatePropagation();
    document.querySelector('[data-a="cast"]').focus({preventScroll:true});
  }
  if (mirror) {
    addEventListener('click', restore, true);
    addEventListener('keydown', e => {
      if (!e.metaKey && !e.altKey && !e.ctrlKey && !e.repeat) restore(e);
    }, true);
  }

  function stop() {
    pending = null;
    const old = connection;
    connection = null;
    display();
    old?.terminate();
  }
  async function cast() {
    if (connection) return stop();
    if (pending) return;
    // The private Site needs its signed-in tab. An Artifact has no second
    // board. A receiver launched by Chrome can have isolated storage.
    if (apple || window.TELE_WEB || typeof Site !== 'undefined' || !window.PresentationRequest) return help(false);
    const attempt = pending = {};
    display();
    try {
      const screen = await new PresentationRequest([audienceURL]).start();
      if (pending !== attempt) return screen.terminate();
      const ended = () => {
        if (connection === screen) { connection = null; display(); }
      };
      connection = screen;
      screen.addEventListener('close', ended);
      screen.addEventListener('terminate', ended);
      if (['closed','terminated'].includes(screen.state)) ended();
    } catch (error) {
      // Dismissing the picker is normal. Don't interrupt a talk with a second dialog.
      if (pending === attempt && error.name !== 'NotAllowedError' && error.name !== 'AbortError')
        help(error.name === 'NotFoundError');
    } finally {
      if (pending === attempt) pending = null;
      display();
    }
  }
  for (const button of buttons) {
    button.onclick = cast;
    if (apple) button.querySelector('svg').innerHTML =
      '<g fill="none" stroke="currentColor" stroke-width="1.8"><rect x="2" y="4" width="15" height="11" rx="2"/><rect x="7" y="9" width="15" height="11" rx="2" fill="var(--bg)"/></g>';
  }
  $('finish').addEventListener('click', stop);
  addEventListener('pagehide', stop);
  display();
}

/* A phone gives its microphone to one listener at a time. */
const PHONE = /Android|iPhone|iPad|iPod/.test(navigator.userAgent);

function micConstraints(L) {
  const audio = {channelCount:1};
  if (L.micId) audio.deviceId = {exact:L.micId};
  return {audio};
}

// The browser's recognizer, meter and Tom should hear the same microphone.
// Closing a permission prompt after pause must never resume the old talk.
async function openBrowserMic({L, active, stopMic, hud}) {
  if (L.browserStream) return; // A new board can reuse the current input.
  Object.assign(L, {audioAt:0, soundAt:0, micLabel:'', inputLevel:0, inputMuted:false});
  try {
    const stream = await navigator.mediaDevices.getUserMedia(micConstraints(L));
    const track = stream.getAudioTracks()[0];
    if (!active() || !track || track.readyState === 'ended') {
      stream.getTracks().forEach(t => t.stop());
      if (active()) stopMic('nomic');
      return;
    }
    L.browserStream = stream;
    L.micLabel = track.label || 'Browser default';
    track.onended = () => { if (L.browserStream === stream) stopMic('disconnected'); };
    track.onmute = track.onunmute = () => {
      if (L.browserStream !== stream) return;
      L.inputMuted = !!track.muted || track.enabled === false;
      hud();
    };
    track.onmute();
  } catch (e) {
    if (active()) stopMic(['NotAllowedError','SecurityError'].includes(e.name) ? 'blocked' :
      ['NotFoundError','OverconstrainedError'].includes(e.name) ? 'nomic' : 'disconnected');
  }
}

// Meter locally. Supply 16 kHz mono to the board only when Tom requested it.
function monitorRoom(L, browserMic) {
  let current;
  function close(tap) {
    if (!tap) return;
    if (current === tap) current = null;
    tap.node?.disconnect();
    tap.ctx?.close().catch(() => {});
    if (!tap.shared) tap.stream?.getTracks().forEach(t => t.stop());
  }
  async function open(tap) {
    try {
      tap.stream = tap.shared || await navigator.mediaDevices.getUserMedia(micConstraints(L));
      if (current !== tap) return close(tap);
      const ctx = tap.ctx = new AudioContext();
      const src = ctx.createMediaStreamSource(tap.stream), mute = ctx.createGain();
      mute.gain.value = 0;
      const node = tap.node = ctx.createScriptProcessor(4096, 1, 1);
      const step = ctx.sampleRate / 16000;
      let acc = 0, sum = 0, count = 0, buf = [];
      node.onaudioprocess = e => {
        if (current !== tap) return;
        const d = e.inputBuffer.getChannelData(0);
        if (tap.shared) {
          let squares = 0;
          for (const sample of d) squares += sample * sample;
          L.inputLevel = L.inputMuted ? 0 : Math.sqrt(squares / d.length);
          if (L.inputLevel > .012) L.soundAt = performance.now();
        }
        if (!L.st.hear || L.inputMuted) { buf = []; return; }
        for (const sample of d) {
          sum += sample; count++; acc++;
          if (acc >= step) {
            acc -= step; buf.push(Math.max(-1, Math.min(1, sum / count)));
            sum = count = 0;
          }
        }
        if (buf.length >= 16000) {
          const pcm = Int16Array.from(buf, n => n * 32767);
          buf = [];
          fetch('sound?pid=' + L.pid, {method:'POST', headers:{'Content-Type':'application/octet-stream'}, body:pcm.buffer}).catch(() => {});
        }
      };
      src.connect(node); node.connect(mute); mute.connect(ctx.destination);
      if (ctx.state === 'suspended') await ctx.resume();
    } catch (_) { close(tap); }
  }
  return () => {
    const listening = L.on && !L.clean && !L.demo && !L.ended;
    const shared = listening && browserMic && L.how === 'browser';
    if (!shared && L.browserStream) {
      const old = L.browserStream;
      L.browserStream = null;
      L.inputLevel = 0;
      L.inputMuted = false;
      old.getTracks().forEach(t => t.stop());
    }
    // Live transcription and recording already have the chosen mic. Wait
    // for their track instead of racing them for a second capture on phones.
    const source = shared ? L.browserStream : L.how === 'live' ? L.liveStream :
      L.how === 'record' ? L.segmentStream : null;
    const want = shared ? !!source : listening && L.st.hear && (source || L.how === 'browser' && !PHONE);     // never a second capture beside a phone's recogniser, which would then hear nothing
    if (current && (!want || current.shared !== source || current.id !== L.micId)) close(current);
    if (want && !current) open(current = {shared:source, id:L.micId});
  };
}

/* Private microphone controls. The projector never constructs them. */
function installPresenter({L, $, pause, panel, browserMic}) {
  const dialog = $('micCheck'), tools = $('micTools'), input = $('inputSource');
  const action = $('micAction'), hint = $('checkHint'), meter = $('inputLevel');
  const devices = navigator.mediaDevices;
  let preview = null, revision = 0, lastDevice = '', poll = 0;

  async function refreshInputs() {
    if (!devices?.enumerateDevices) return;
    const request = ++revision;
    try {
      const list = (await devices.enumerateDevices()).filter(d => d.kind === 'audioinput' && d.deviceId && d.deviceId !== 'communications');
      if (request !== revision) return;
      const options = [new Option('Browser default', '')];
      list.forEach(d => {
        if (d.deviceId !== 'default') options.push(new Option(d.label || 'Microphone ' + options.length, d.deviceId));
      });
      if (L.micId && !options.some(o => o.value === L.micId)) options.push(new Option('Selected input unavailable', L.micId));
      input.replaceChildren(...options);
      input.value = L.micId || '';
    } catch (_) { /* Permission may not be granted yet. Default still works. */ }
  }

  function drawMeter(value) {
    const level = Math.min(1, Math.sqrt(Math.max(0, value || 0)) * 2.6);
    meter.style.transform = 'scaleX(' + level + ')';
  }

  function endPreview() {
    const p = preview;
    preview = null;
    if (p) {
      clearTimeout(p.timer);
      cancelAnimationFrame(p.raf);
      p.stream?.getTracks().forEach(t => t.stop());
      p.ctx?.close().catch(() => {});
    }
    drawMeter(0);
  }

  // Local level check only. No WebSocket, transcript, recording or board events.
  async function check() {
    endPreview();
    if (L.started || !dialog.open) return;
    const p = preview = {};
    action.textContent = 'Stop test';
    hint.textContent = 'Waiting for the microphone…';
    const finish = msg => {
      if (p !== preview) return;
      endPreview();
      action.textContent = 'Test again';
      hint.textContent = msg;
    };
    try {
      const stream = await devices.getUserMedia(micConstraints(L));
      if (preview !== p) { stream.getTracks().forEach(t => t.stop()); return; }
      p.stream = stream;
      const track = stream.getAudioTracks()[0];
      track.onended = () => finish('Mic disconnected. Choose another input and test again.');
      refreshInputs();
      p.timer = setTimeout(() => finish(p.heard ? 'Sound detected. Test finished.' : 'No sound detected. Check mute or try a different input.'), 15000);
      p.ctx = new AudioContext();
      const analyser = p.ctx.createAnalyser();
      analyser.fftSize = 1024;
      const samples = new Float32Array(analyser.fftSize);
      p.ctx.createMediaStreamSource(stream).connect(analyser);
      if (p.ctx.state === 'suspended') await p.ctx.resume();
      if (p !== preview) return;
      hint.textContent = 'Say a few words and watch the level.';
      const tick = () => {
        if (preview !== p) return;
        analyser.getFloatTimeDomainData(samples);
        let sum = 0;
        for (const x of samples) sum += x * x;
        const volume = Math.sqrt(sum / samples.length);
        drawMeter(volume);
        if (!p.heard && volume > .012) {
          hint.textContent = 'Sound detected on ' + (track.label || 'the selected mic') + '.';
          p.heard = true;
        }
        p.raf = requestAnimationFrame(tick);
      };
      tick();
    } catch (e) {
      finish(e.name === 'NotAllowedError' ? 'Allow the microphone in site settings, then try again.' : 'This input is unavailable. Choose another microphone and try again.');
    }
  }

  function closeCheck() {
    endPreview();
    if (dialog.open) dialog.close();
    $('micSlot').append(tools);
    action.textContent = 'Start mic';
  }

  function reconnect() {
    if (!L.started || L.clean) return;
    if (L.on) pause(false);
    L.noLive = browserMic;
    L.wantLive = !browserMic;
    L.how = browserMic ? 'browser' : 'live';
    L.trouble = '';
    pause(true);
    panel();
  }

  input.onchange = () => {
    L.micId = input.value;
    input.blur();
    if (dialog.open) check();
    else if (L.on) reconnect();
    else panel();
  };
  action.onclick = () => {
    if (dialog.open) {
      if (!preview) return check();
      endPreview();
      hint.textContent = 'Test stopped.';
      action.textContent = 'Test again';
    } else {
      reconnect();
      action.blur();
    }
  };

  $('checkMic').hidden = false;
  $('checkMic').onclick = () => {
    if (L.started) return;
    $('levelBar').hidden = false;
    $('checkSlot').append(tools);
    dialog.showModal();
    refreshInputs();
    check();
  };
  $('checkDone').onclick = closeCheck;
  dialog.oncancel = e => { e.preventDefault(); closeCheck(); };
  dialog.onclick = e => { if (e.target === dialog) closeCheck(); };
  devices?.addEventListener?.('devicechange', refreshInputs);
  addEventListener('pagehide', closeCheck);
  document.addEventListener('visibilitychange', () => {
    if (document.hidden && dialog.open) closeCheck();
  });
  return {
    closeCheck,
    update(visible) {
      if (dialog.open) return;
      if (!visible) { clearInterval(poll); poll = 0; return; }
      if (!poll || (L.micLabel || '') !== lastDevice) {
        lastDevice = L.micLabel || '';
        refreshInputs();
      }
      if (!poll) poll = setInterval(() => drawMeter(L.on && !L.inputMuted ? L.inputLevel : 0), 90);
      action.textContent = L.on ? 'Reconnect mic' : L.trouble ? 'Retry mic' : 'Start mic';
      $('levelBar').hidden = !(L.on && (L.how === 'live' || L.browserStream));
    }
  };
}

/* A local request can hang across Wi-Fi changes or a suspended laptop.
   Bound the entire exchange, including the body, and keep one feed reader. */
async function boardJSON(path, options = {}, ms = 5000, controller = new AbortController()) {
  const timer = setTimeout(() => controller.abort(), ms);
  try {
    const response = await fetch(path, {...options, signal: controller.signal});
    if (!response.ok) throw Object.assign(new Error('Board unavailable'), {status:response.status});
    const result = await response.json();
    if (controller.signal.aborted) throw new Error('Request expired');
    return result;
  } finally { clearTimeout(timer); }
}

/* The projector has no controls. Both pages protect the visible screen.
   The Mac launcher also covers a presenter who switches to the meeting. */
function presentationLife({L, $, resume, stopMic, refresh}) {
  let away = false, screen = null, pending = false, retry = 0, retryMs = 1500;
  let mac = false, renewal = 0, version = 0, last = Date.now(), tick = performance.now();
  let timer = 0, channel;
  const live = () => L.started && !away && !L.ended && !L.offline;
  const visible = () => live() && document.visibilityState === 'visible';
  function unlock() {
    clearTimeout(retry); retry = 0;
    const held = screen; screen = null;
    if (held) held.release().catch(() => {});
  }
  function later() {
    if (!visible() || retry) return;
    retry = setTimeout(() => { retry = 0; lock(); }, retryMs);
    retryMs = Math.min(30000, retryMs * 2);
  }
  async function lock() {
    if (!visible()) return unlock();
    if (!navigator.wakeLock || pending || retry || screen && !screen.released) return;
    pending = true;
    try {
      const held = await navigator.wakeLock.request('screen');
      if (!visible()) return void held.release().catch(() => {});
      if (held.released) return later();
      screen = held; retryMs = 1500;
      held.addEventListener('release', () => {
        if (screen !== held) return;
        screen = null;
        later();
      }, {once:true});
    } catch (_) { later(); }
    finally { pending = false; }
  }
  function native(active) {
    if (!L.macDisplay || !L.instance) return;
    const body = JSON.stringify({pid:L.pid, instance:L.instance, active});
    const request = ++version;
    if (!active) {
      renewal = 0; mac = false;
      try { if (navigator.sendBeacon?.('display', body)) return; } catch (_) {}
    } else renewal = Date.now() + 12000;
    boardJSON('display', {method:'POST', body, keepalive:!active}).then(r => {
      if (version === request) mac = !!(r.awake && active);
    }).catch(() => { if (version === request) mac = false; });
  }
  function update(force = false) {
    if (!live()) { unlock(); if (renewal) native(false); return; }
    if (force) { clearTimeout(retry); retry = 0; }
    lock();
    if (L.macDisplay && (force || Date.now() >= renewal)) native(true);
  }
  function finish(broadcast) {
    if (L.ended) return;
    L.ended = true;
    stopMic();
    update();
    if (broadcast) channel?.postMessage({instance:L.instance, active:false});
  }
  function begin(broadcast) {
    L.ended = false;
    update(true);
    if (broadcast) channel?.postMessage({instance:L.instance, active:true});
  }
  function check(explicit = false) {
    const now = Date.now(), mono = performance.now();
    // Background tabs can throttle timers without sleeping. A wall-clock
    // jump or a long gap in a visible page is a reason to check, not reset.
    const slept = now-last-(mono-tick)>3500 || (!document.hidden && now-last>12000);
    last = now; tick = mono;
    if (!L.started || away) return;
    if (L.connBad && mono - L.connBad > 20000 && !L.offline) {
      L.offline = true;
      stopMic('server');
    }
    update(explicit || slept);
    if (slept || explicit) {
      refresh();
      if (live() && L.on) resume();
      requestAnimationFrame(() => BOARD.fit());
    }
  }
  function start() {
    if (timer) return begin(true);
    if (window.BroadcastChannel) {
      channel = new BroadcastChannel('telestrator-presentation');
      channel.onmessage = ({data}) => {
        if (!L.clean || !L.instance || data?.instance !== L.instance) return;
        if (data.active === false) finish(false);
        else if (data.active === true) begin(false);
      };
    }
    timer = setInterval(check, 2500);
    if (!L.ended) begin(false);
  }
  function connected(r) {
    const changed = L.instance !== r.instance;
    const retry = changed || L.offline;
    L.offline = false; L.instance = r.instance; L.macDisplay = !!r.macDisplay;
    if (retry) update(true);
    if (changed && !L.clean && L.instance && live()) channel?.postMessage({instance:L.instance, active:true});
  }
  addEventListener('pagehide', () => {
    away = true; stopMic(); update(); refresh();
    channel?.close(); channel = null;
    clearInterval(timer); timer = 0;
  });
  addEventListener('pageshow', e => {
    if (!e.persisted || !L.started) return;
    away = false;
    start();
    check(true);
  });
  document.addEventListener('visibilitychange', () => {
    if (!document.hidden) check(true);
    else unlock();
  });
  document.addEventListener('resume', () => check(true));
  addEventListener('online', () => check(true));
  addEventListener('focus', () => { if (live()) update(); });
  return {
    start, begin, finish, connected, away: () => away,
    status: () => L.ended ? 'Presentation ended' : L.offline ? 'Disconnected' :
      mac ? 'Mac and display kept awake' : screen && !screen.released ? 'Screen kept awake' :
      pending ? 'Checking…' : document.hidden ? 'In background' : 'Check display sleep settings'
  };
}

/* Record the mic that is already listening. The last packet must arrive
   before End rotates the session id. Each mic change starts a playable file. */
function talkRecorder(L) {
  let current, pending = Promise.resolve();
  const closing = new Set();
  function close() {
    const take = current;
    current = null;
    if (!take) return;
    if (take.rec?.state === 'recording') {
      const done = new Promise(resolve => {
        take.rec.onstop = () => resolve(pending);
        take.rec.stop();
      });
      closing.add(done);
      done.finally(() => closing.delete(done));
    }
    if (take.owned) take.stream?.getTracks().forEach(t => t.stop());
  }
  async function update() {
    const key = L.st?.record_key;
    if (!L.started || !L.on || L.ended || L.inputMuted || L.clean || L.demo ||
        !L.recordAudio || !L.sid || !key || !window.MediaRecorder) return close();
    const shared = L.how === 'live' ? L.liveStream : L.how === 'record' ? L.segmentStream : L.browserStream;
    // Some older recognizers own the input and do not expose a MediaStream.
    if (!shared && (L.how !== 'browser' || L.usesBrowserTrack)) return close();
    if (current && current.shared === shared && current.key === key && current.device === L.micId) return;
    close();
    const take = current = {device:L.micId, shared, key, owned:!shared};
    const query = new URLSearchParams({talk:L.sid, key, pid:L.pid, r:Math.random().toString(36).slice(2,12)});
    try {
      const stream = shared || await navigator.mediaDevices.getUserMedia(micConstraints(L));
      if (take !== current) { if (!shared) stream.getTracks().forEach(t => t.stop()); return; }
      take.stream = stream;
      const mimeType = MediaRecorder.isTypeSupported?.('audio/webm') === false ? 'audio/mp4' : 'audio/webm';
      const rec = take.rec = new MediaRecorder(stream, {mimeType});
      rec.ondataavailable = e => {
        if (!e.data?.size) return;
        pending = pending.then(async () => {
          const r = await fetch('audio?' + query, {method:'POST', body:e.data, headers:{'Content-Type':mimeType}});
          if (!r.ok) throw new Error('Audio unavailable');
        }).catch(() => { if (L.st.record_key === key) L.audioError = true; });
      };
      rec.onerror = () => { L.audioError = true; };
      rec.start(4000);
    } catch (_) {
      L.audioError = true;
      if (take.owned) take.stream?.getTracks().forEach(t => t.stop());
    }
  }
  update.finish = () => {
    close();
    let timer;
    const timeout = new Promise(resolve => {
      timer = setTimeout(() => { L.audioError = true; resolve(); }, 3500);
    });
    return Promise.race([Promise.all([pending, ...closing]), timeout]).finally(() => clearTimeout(timer));
  };
  return update;
}
