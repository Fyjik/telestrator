// Opt-in voice. Use the very same mic as the artist. No second capture or server audio relay.
class LiveVoice {
  constructor(key, status, onSpeech) {
    this.key = key;
    this.source = Symbol('source item'); // follows copies through room placement, never serialized
    this.status = status;
    this.onSpeech = onSpeech;
    this.current = null;
    addEventListener('pagehide', () => this.close());
  }

  async post(c, op, fields = {}) {
    const result = await fetch('live-voice', {method:'POST', keepalive:op === 'stop',
      body:JSON.stringify({key:this.key, call:c.id, op, ...fields}),
      signal:AbortSignal.timeout?.(op === 'offer' ? 18000 : 6000)});
    const reply = await result.json();
    if (!reply.ok) throw new Error('Live voice disconnected');
    return reply;
  }

  close(failed = false) {
    const c = this.current;
    if (!c) return;
    this.current = null;
    clearInterval(c.pulse);
    clearTimeout(c.timeout);
    c.audio.pause();
    c.audio.srcObject = null;
    c.pc?.close(); // the camera and mic belong to the page
    this.post(c, 'stop').catch(() => {});
    this.failedCall = failed ? c.id : null;
    if (failed) this.status('using the regular voice');
  }

  sync(track, proactive) {
    if (this.current && this.current.track !== track) this.close();
    if (!track || this.failedCall || this.current) return;
    const c = this.current = {id:crypto.randomUUID(), track, audio:new Audio(), sent:Promise.resolve()};
    const fail = () => { if (this.current === c) this.close(true); };
    c.timeout = setTimeout(fail, 20000);
    this.connect(c, proactive, fail).catch(fail);
  }

  async connect(c, proactive, fail) {
    const pc = c.pc = new RTCPeerConnection();
    const channel = pc.createDataChannel('oai-events');
    pc.addTrack(c.track, new MediaStream([c.track]));
    pc.onconnectionstatechange = () => {
      if (pc.connectionState === 'failed' || pc.connectionState === 'closed') fail();
    };
    channel.onclose = channel.onerror = fail;
    pc.ontrack = e => {
      if (this.current !== c || e.track.kind !== 'audio') return;
      c.audio.srcObject = new MediaStream([e.track]);
      e.track.onended = fail;
      c.audio.play().then(() => { c.playing = true; ready(); }, fail);
    };
    const ready = () => {
      if (this.current !== c || !c.started || !c.playing || c.ready) return;
      clearTimeout(c.timeout);
      c.ready = true;
      this.status('live voice on');
      c.pulse = setInterval(() => {
        if (pc.connectionState !== 'connected') fail();
        else this.post(c, 'alive').catch(fail);
      }, 6500);
    };
    channel.onmessage = e => {
      if (this.current !== c) return;
      let event;
      try { event = JSON.parse(e.data); } catch { return; }
      if (event.type === 'session.started') { c.started = true; ready(); }
      if (event.type === 'output_transcript.added') this.onSpeech();
      if (event.type === 'session.closed' || event.type === 'error') fail();
    };
    await pc.setLocalDescription(await pc.createOffer());
    if (this.current !== c) return;
    const answer = await this.post(c, 'offer', {sdp:pc.localDescription.sdp, proactive});
    if (this.current === c) await pc.setRemoteDescription({type:'answer', sdp:answer.sdp});
  }

  get id() { return this.current?.ready ? this.current.id : undefined; }

  // Only a dropped connection may finish its pending scene locally. Never
  // replay old work after an intentional stop or into a different call.
  accepts(id) { return !!id && (id === this.id || id === this.failedCall); }

  fallback(cmd, part = cmd) {
    return cmd.live_call && cmd.live_call === this.failedCall && part.live_line;
  }

  update(op, fields) {
    const c = this.current;
    if (!c?.ready) return;
    // Ordered feedback, independent of the render loop. A late acknowledgment
    // must never leak a line to a new conversation.
    c.sent = c.sent.then(() => {
      if (this.current === c) return this.post(c, op, fields);
    }).catch(() => { if (this.current === c) this.close(true); });
  }

  presented(cmd, group, step = -1) {
    if (!this.id || cmd.live_call !== this.id) return;
    if (group?.items.length) group.voiceCue = {cmd, step};
    else this.update('presented', {seq:cmd.seq, step, visible:[]});
  }

  // The group exists before the pen touches the surface. Report the first
  // visible mark, then the finished set, even on a staggered reveal.
  visible(group) {
    const cue = group.voiceCue, {cmd, step} = cue;
    if (cmd.live_call !== this.id) { group.voiceCue = null; return; }
    const shown = group.items.filter(b => b.obj?.visible && !b.gone);
    const complete = shown.length === group.items.length;
    if (!shown.length || (cue.started && !complete)) return;
    const visible = [...new Set(shown.map(b => b.it?.[this.source]).filter(Number.isInteger))];
    this.update('presented', {seq:cmd.seq, step, visible, complete});
    cue.started = true;
    if (complete) group.voiceCue = null;
  }
}
