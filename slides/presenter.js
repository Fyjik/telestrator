/* Private microphone controls. The projector never constructs them. */
function installPresenter({L, $, pause, panel}) {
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
      const stream = await devices.getUserMedia({audio: L.micId ? {deviceId: {exact: L.micId}} : true});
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
    L.noLive = false;
    L.wantLive = true;
    L.how = 'live';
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
  $('panelClose').onclick = () => $('panel').classList.remove('open');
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
      if (!poll) poll = setInterval(() => drawMeter(L.on && L.how === 'live' && !L.inputMuted ? L.inputLevel : 0), 90);
      action.textContent = L.on ? 'Reconnect mic' : L.trouble ? 'Retry mic' : 'Start mic';
      $('levelBar').hidden = !(L.on && L.how === 'live');
    }
  };
}

/* A local request can hang across Wi-Fi changes or a suspended laptop.
   Bound the entire exchange, including the body, and keep one feed reader. */
async function boardJSON(path, options = {}, ms = 5000, controller = new AbortController()) {
  const timer = setTimeout(() => controller.abort(), ms);
  try {
    const response = await fetch(path, {...options, signal: controller.signal});
    if (!response.ok) throw new Error('Board unavailable');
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
      if (live() && L.on && L.how === 'live') resume();
      requestAnimationFrame(() => BOARD.fit());
    }
  }
  function start() {
    if (timer) return;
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
    $('finish').onclick = () => {
      if (L.ended) begin(true);
      else {
        finish(true);
        /* A private session ends here: the server takes away what the talk put on disk. */
        if (L.st && L.st.private) boardJSON('private', {method:'POST', body:JSON.stringify({end:true})}).catch(() => {});
        else if (L.st?.handout && !L.clean && ['localhost','127.0.0.1','[::1]'].includes(location.hostname)) {
          const note = $('deckStatus'), link = $('deckLink');
          delete link.dataset.talk;
          link.hidden = true;
          note.hidden = false;
          note.textContent = 'Saving PDF…';
          boardJSON('deck', {method:'POST', body:JSON.stringify({talk:L.sid}), keepalive:true}, 55000).then(({saved}) => {
            if (saved && saved === L.sid) {
              link.href = 'deck.pdf?talk=' + encodeURIComponent(saved);
              link.download = 'Telestrator-' + saved + '.pdf';
              link.dataset.talk = saved;
              link.hidden = !L.ended || L.st.private;
              note.textContent = '';
            } else note.textContent = 'No PDF saved. A handout needs a board and Chrome or Edge.';
          }).catch(() => { note.textContent = 'Could not confirm the PDF was saved.'; });
        }
      }
      $('finish').blur();
    };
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
    start, begin, connected, away: () => away,
    status: () => L.ended ? 'Presentation ended' : L.offline ? 'Disconnected' :
      mac ? 'Mac and display kept awake' : screen && !screen.released ? 'Screen kept awake' :
      pending ? 'Checking…' : document.hidden ? 'In background' : 'Check display sleep settings'
  };
}

/* The optional keep=1 recorder must follow the live mic. A key or click on
   setup controls is not a request to start recording the room. */
function talkRecorder(L) {
  let current;
  function close() {
    const previous = current;
    current = null;
    if (!previous) return;
    if (previous.rec?.state === 'recording') previous.rec.stop();
    previous.stream?.getTracks().forEach(t => t.stop());
  }
  async function update() {
    if (!L.started || !L.on || L.ended || L.inputMuted || L.clean || L.demo) return close();
    if (current && current.device === L.micId) return;
    close();
    const take = current = {device:L.micId};
    try {
      const stream = await navigator.mediaDevices.getUserMedia({audio:L.micId ? {deviceId:{exact:L.micId}} : true});
      if (take !== current) { stream.getTracks().forEach(t => t.stop()); return; }
      take.stream = stream;
      const id = Math.random().toString(36).slice(2,12);
      const rec = take.rec = new MediaRecorder(stream, {mimeType:'audio/webm'});
      rec.ondataavailable = e => {
        if (e.data?.size) fetch('/audio?r=' + id, {method:'POST', body:e.data, headers:{'Content-Type':'audio/webm'}}).catch(() => {});
      };
      rec.start(4000);
    } catch (_) {
      take.stream?.getTracks().forEach(t => t.stop());
      // Wait for a manual retry instead of prompting repeatedly.
    }
  }
  return update;
}
