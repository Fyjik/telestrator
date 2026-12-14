/* Claude supplies the model and dictation. The board lives in this tab. */
(() => {
  'use strict';
  const W = window.TELE_WEB = {
    ready: false, tom: 'starting', note: '', dictation: false, tier: 'default',
    micHint: '', warning: '', canStart: () => W.tom === 'here'
  };
  const $ = id => document.getElementById(id);
  const real = window.fetch.bind(window);
  if (['quick', 'default', 'complex'].includes(location.hash.slice(1))) W.tier = location.hash.slice(1);
  document.head.append(Object.assign(document.createElement('style'), {textContent:
    '#options, #projector, #bar [data-a="project"], #checkMic { display:none !important } #go:disabled {opacity:.55; cursor:wait} #go:enabled {cursor:pointer}'
  }));

  function opening() {
    if (!$('show')) return;
    const ready = W.canStart();
    $('line').textContent = W.note || (ready ?
      W.dictation ? 'Tom draws as you talk.' :
        'Tom is ready. Press start to type.' :
      'Getting the board ready…');
    $('go').disabled = !ready;
    $('show').hidden = !ready || !W.dictation;
    $('show').textContent = 'type instead';
    $('choices').appendChild($('show'));
  }
  W.opening = opening;
  W.bind = L => {
    $('type').addEventListener('focus', () => {
      W.micHint = '';
      if (!L.on) L.wantMic = false;
    });
    opening();
  };
  W.typeLine = () => {
    $('type').hidden = false;
    $('type').focus();
  };
  function fail(reason) {
    W.tom = 'failed';
    W.note = reason;
    opening();
  }
  const timeout = (promise, ms) => {
    let timer;
    const limit = new Promise((_, reject) => {
      timer = setTimeout(() => reject(new Error('Timed out')), ms);
    });
    return Promise.race([promise, limit]).finally(() => clearTimeout(timer));
  };

  /* bundled board */
  let state = {session:'first',data:JSON.stringify(empty())}
  let cursor = 0, after = 0, busy = false, pending = false, layout, ask, timer
  let history = [], failures = 0, direction, stopped = false
  const send = (action, args={}) => {
    const {reply,write} = step(state,action,{session:state.session,...args},Date.now())
    if (write) state = write
    return reply
  }
  function schedule(delay=220) {
    pending = true
    clearTimeout(timer)
    timer = setTimeout(draw,delay)
  }

  // Emit complete objects while Claude is drawing, including nested SVG
  // labels, escapes and braces split across streaming chunks.
  function reader(emit) {
    let buf = '', depth = 0, quoted = false, escaped = false
    return delta => {
      for (const ch of delta) {
        if (depth || ch === '{') buf += ch
        if (escaped) { escaped = false; continue }
        if (ch === '\\' && quoted) { escaped = true; continue }
        if (ch === '"') quoted = !quoted
        if (quoted) continue
        if (ch === '{') depth++
        if (ch === '}' && depth && !--depth) {
          const raw = buf
          buf = ''
          emit(JSON.parse(raw))
        }
      }
      return depth
    }
  }
  async function draw() {
    if (busy || !pending || !ask || stopped || window.LIVE.L.ended) return
    busy = true
    pending = false
    const id = state.session
    const current = () => id === state.session && !window.LIVE.L.ended
    let sent = 0, invalid = false, data
    try {
      data = send('turn',{after,cursor,ops:[]})
      direction = data.direction || direction
      const post = op => {
        if (!current()) return
        try {
          const r = send('turn',{cursor:data.cursor,after,ops:[expand(op,icons)]})
          after = r.after
          sent++
        } catch { invalid = true }
      }
      const display = JSON.parse(state.data).ink.slice(-12).map(m =>
        ({id:m.id,op:m.op,kind:m.kind,text:m.text?.slice?.(0,120)}))
      const message = JSON.stringify({new:data.speech,direction,layout,display})
      const input = [{role:'user',content:guideText+'\n\n'+(history.length ? history[0].content : message)}, ...history.slice(1)]
      if (history.length) input.push({role:'user',content:message})
      const stream = reader(post)
      const answer = await ask(input, chunk => {
        try { stream(chunk) } catch { invalid = true }
      })
      if (!current()) return
      if (!sent && !invalid) reader(post)(answer)
      if (invalid || (sent && stream('')) || (!sent && !/^\s*\[\s*\]\s*$/.test(answer)))
        W.warning = 'Part of that drawing was unclear. Try asking Tom again.'
      cursor = data.cursor
      history = [...history,{role:'user',content:JSON.stringify({said:data.speech.slice(-700)})},
        {role:'assistant',content:answer.slice(0,1600)}].slice(-6)
      failures = 0
      if (data.more) pending = true
    } catch (e) {
      if (!current()) return
      stopped = ['not_granted','sampling_disabled'].includes(e.message)
      if (sent && data) cursor = data.cursor
      else if (!stopped && failures++ < 1) pending = true
    } finally {
      busy = false
      if (pending && !stopped) schedule(failures ? 1800 : 100)
    }
  }

  // Keep the stock presenter on the same protocol as the local board.
  window.fetch = async (input, init={}) => {
    if (input === 'demo/welcome') return Response.json(welcome)
    if (input === 'demos') return Response.json(['welcome'])
    if (typeof input !== 'string' || !/^(feed|page|status|ear|say|note|new)(\?|$)/.test(input))
      return real(input,init)
    const [action,query] = input.split('?')
    const q = new URLSearchParams(query), body = JSON.parse(init.body || '{}')
    if (action === 'new') {
      send('reset')
      history = []
      cursor = after = failures = 0
      pending = false
      layout = direction = undefined
      return Response.json({})
    }
    if (action === 'page') {
      if (body.talk === state.session) layout = {
        visible:Object.keys(body.boxes || {}).slice(0,24),
        room:body.free?.slice(0,4),warnings:body.notes?.slice(0,4)}
      return Response.json({})
    }
    if (action === 'feed') {
      await new Promise(done => setTimeout(done, busy ? 90 : 300))
      if (init.signal?.aborted) throw new DOMException('Aborted','AbortError')
      const r = send('feed',{session:q.get('sid'),after:+q.get('after'),pid:q.get('pid'),listening:!!window.LIVE?.L.on})
      r.status.author = !!ask && !stopped
      r.status.hand = busy ? 'drawing' : 'listening'
      return Response.json(r)
    }
    if (action === 'say' && window.LIVE.L.ended) return Response.json({ok:false})
    if (action === 'say' && !body.final && !body.typed) return Response.json({ok:true})
    const r = send(action,{pid:q.get('pid'),...body})
    if (action === 'say' && r.ok) schedule()
    return Response.json(r)
  }

  // A gesture must start dictation. No permission requests on page load
  // and no restarting the microphone from an unrelated click.
  function useMic(d) {
    let current = null;
    function pause(message) {
      if (!current) return;
      W.micHint = message;
      window.LIVE?.pause(false);
      if (message === blocked) { $('type').hidden = false; $('type').dataset.fallback = '1'; }
    }
    const retry = 'Dictation paused. Press Space to listen again, or T to type.';
    const blocked = 'Allow the microphone in Claude and press Space, or press T to type.';
    W.Recognizer = class {
      start() {
        current = this;
        W.micHint = '';
        const report = () => {
          if (current !== this) return;
          this.onstart?.();
          this.onaudiostart?.();
        };
        if (d.active()) return report();
        // Call immediately, before returning to the event loop.
        try {
          Promise.resolve(d.start()).then(report, error => {
            if (current === this) pause(error?.code === 'not_granted' ? blocked : retry);
          });
        } catch (_) { pause(retry); }
      }
      stop() {
        if (current !== this) return;
        current = null;
        try { Promise.resolve(d.stop()).catch(() => {}); } catch (_) {}
      }
      abort() { this.stop(); }
      give(text,final) {
        if (!text?.trim()) return;
        const r = [{transcript:text}];
        r.isFinal = final;
        this.onspeechstart?.();
        this.onresult?.({resultIndex:0,results:[r]});
      }
    };
    d.onPartial(({text}) => current?.give(text,false));
    d.onFinal(({text}) => current?.give(text,true));
    d.onState(({state,reason}) => {
      W.mic = state;
      if (state === 'idle' && current) pause(reason === 'not_granted' ? blocked : retry);
    });
    W.dictation = true;
  }

  async function author() {
    if (!window.claude?.use) return fail('Open the private Artifact in Claude to draw live. You can still watch the example here.');
    W.tom = 'asking';
    W.note = 'Allow Claude to draw when asked.';
    opening();
    try {
      // Leave time for the presenter to read the host's permission prompt.
      const sample = await timeout(window.claude.use('sample'),180000);
      if (!sample) return fail('This copy can’t use Claude. Open your own AI-powered Artifact in Claude.');
      const hello = await timeout(sample('Reply with the single word: ready',
        {modelTier:'quick',cache:false}),180000);
      if (!/^ready[.!]?$/i.test(hello.text.trim())) throw Error('No ready reply');
      ask = async (messages,onDelta) => {
        let active = true;
        try {
          const r = await timeout(sample(messages,{
            cache:false,modelTier:W.tier,effort:'low',
            onText:({delta}) => { if (active && delta) onDelta(delta); }
          }),90000);
          W.applied = r.modelTierApplied;
          W.warning = '';
          return r.text;
        } catch (e) {
          const disabled = ['not_granted','sampling_disabled'].includes(e?.code);
          W.warning = disabled ? 'Claude access stopped. Reopen the Artifact and allow Claude.' :
            'Claude could not finish that turn. Check your connection and Claude usage.';
          if (disabled) window.LIVE?.pause(false);
          throw Error(e?.code || 'sampling failed');
        } finally { active = false; }
      };
      try {
        const d = await timeout(window.claude.use('dictation'),10000);
        if (d) useMic(d);
      } catch (_) { /* typing is always available */ }
      if (!W.dictation) {
        document.querySelector('#bar [data-a="listen"]').hidden = true;
        $('spokenTip').querySelector('span').textContent = 'You can guide Tom by typing.';
      }
      W.ready = true;
      W.tom = 'here';
      W.note = '';
      opening();

    } catch (e) {
      fail(e?.code === 'not_granted' ? 'Reopen this Artifact and allow Claude to draw.' :
        'Tom couldn’t connect. Check your Claude access and reload the Artifact.');
    }
  }
  // Let the name and the explanation appear before the first permission prompt.
  addEventListener('DOMContentLoaded', () => setTimeout(author,950), {once:true});
})();
