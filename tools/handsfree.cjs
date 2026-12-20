// node tools/handsfree.cjs -> hands-free in a window: no gesture to begin, a short talk-first opening, a look that goes ahead as he begins to speak and is completed by his words, a dropped utterance, a quiet glint unless the watcher chooses something else, and classic left as it was. The server's side of look/said is stood in for here.
const { chromium } = require('playwright'); const path = require('path'), http = require('http');
const dir = (process.env.TELE_DIR || path.join(__dirname, '..')), PORT = +(process.env.PORT || 8822), cam = process.env.TELE_CAM || path.join(dir, 'test/cam.y4m');
const req = (method, p, body) => new Promise((res, rej) => { const r = http.request({ host: '127.0.0.1', port: PORT, path: p, method, headers: body ? { 'Content-Length': Buffer.byteLength(body) } : {} }, x => { let s = ''; x.on('data', d => s += d); x.on('end', () => { try { res(JSON.parse(s || '{}')); } catch (e) { res({}); } }); }); r.on('error', rej); if (body) r.write(body); r.end(); });
(async () => {
  const b = await chromium.launch({ args: ['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream', '--use-file-for-fake-video-capture=' + cam, '--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'] });
  let fails = 0; const ok = (n, v, x) => { if (!v) fails++; console.log((v ? 'ok   ' : 'FAIL ') + n + (x !== undefined ? '  ' + JSON.stringify(x) : '')); };
  const open = async (q, tut) => { const ctx = await b.newContext({ permissions: ['camera', 'microphone'], viewport: { width: 1280, height: 720 } }), p = await ctx.newPage(), errs = [], posts = []; let seq = 0;
    p.on('console', m => { if (m.type() === 'error' && !/Failed to load resource/.test(m.text())) errs.push(m.text()); }); p.on('pageerror', e => errs.push(String(e.stack || e)));
    await p.route('**/look/said', async r => { const d = JSON.parse(r.request().postData() || '{}'); posts.push({ said: d }); await r.fulfill({ contentType: 'application/json', body: JSON.stringify(d.drop ? { look: d.look } : /^(yeah|ok)$/i.test(d.said || '') ? { ignored: true } : { look: d.look, stt: 'ok' }) }); });
    await p.route('**/look', async r => { let d = {}; try { d = JSON.parse(r.request().postData() || '{}'); } catch (e) {} if (d.why === 'hearing') { posts.push({ hearing: { live: d.live, utter: d.utter, gaze: d.gaze, settled_s: d.settled_s, handsfree: d.handsfree, while: d.while, of: d.of, jpeg: (d.jpeg || '').length } }); return r.fulfill({ contentType: 'application/json', body: JSON.stringify({ look: 'hf-' + (++seq), watching: true }) }); } return r.continue(); });
    await p.goto('http://127.0.0.1:' + PORT + '/?nomic=1&test=1' + q); await p.waitForTimeout(1000); if (tut) await p.evaluate(() => { document.getElementById('optTut').checked = true; }); await p.click('#goWin'); await p.waitForTimeout(1800); return { p, errs, posts, ctx }; };
  // 1. classic is as it was
  { const { p, errs, ctx } = await open('', false); ok('a test page without ?hf=1 is classic', await p.evaluate(() => T.HF === false)); ok('classic: the conversation is closed before a pinch', !await p.evaluate(() => T.convOpen())); ok('classic: no page errors', !errs.length, errs.slice(0, 2)); await ctx.close(); }
  // 2. the opening, with no gesture
  { const { p, errs, ctx } = await open('&hf=1', true); const step = () => p.evaluate(() => T.TUT.step); ok('hands-free is on', await p.evaluate(() => T.HF === true));
    ok('the opening begins by itself', await step() === 'intro1', await step()); let s = '', t0 = Date.now(); while (Date.now() - t0 < 14000 && (s = await step()) === 'intro1') await p.waitForTimeout(300);
    ok('then the quick examples', s === 'demo', s); t0 = Date.now(); while (Date.now() - t0 < 45000 && (s = await step()) === 'demo') await p.waitForTimeout(300); ok('then his turn: just ask (no pinch practice)', s === 'ask', { s, after_s: Math.round((Date.now() - t0) / 1000) }); await p.screenshot({ path: path.join(dir, 'shots', 'hf-ask.png') }).catch(() => {});
    await p.evaluate(() => T.hfUtter('what is that on the wall?')); await p.waitForTimeout(900); ok('his first question ends the opening', await p.evaluate(() => !T.TUT.on)); ok('opening: no page errors', !errs.length, errs.slice(0, 2)); await ctx.close(); }
  // 3. a question with no pinch at all
  { const { p, errs, posts, ctx } = await open('&hf=1', false); const J = f => p.evaluate(f);
    req('GET', '/next?who=Z&wait=40').catch(() => {}); await p.waitForTimeout(2500);   /* a watcher is at its post */
    const reuse = await J(() => {
      const s = T.S, at = {look:Promise.resolve('ready'),pos:s.headPos.clone(),dir:s.headDir.clone(),
        hand:s.did?.at(-1),ink:s.lastAnswerAt,thumb:lastThumb};
      const old = {...at, pos:at.pos.clone()}; old.pos.x += .2;
      return [!!sameView(at), !!sameView(old), !!sameView({...at,dir:at.dir.clone().negate()}),
              !!sameView({...at,point:[.2,.35]}), !!sameView({...at,hand:{}}), !!sameView({...at,ink:-919}), !!sameView({...at,thumb:[0]})];
    });
    ok('reuse an early view only while the pose, hands, ink and picture agree', reuse[0] && !reuse.slice(1).some(Boolean), reuse);
    await J(() => T.hfUtter('hey what is that?')); await p.waitForTimeout(700); const h = posts.find(q => q.hearing), sd = posts.find(q => q.said);
    ok('as he begins to speak a look goes ahead with the picture', !!h && h.hearing.live === true && h.hearing.jpeg > 5000 && !!h.hearing.utter, h && h.hearing);
    ok('it says where he was looking and for how long', !!h && Array.isArray(h.hearing.gaze) && h.hearing.settled_s === 1.5);
    ok('his words complete the same look', !!sd && sd.said.look === 'hf-1' && sd.said.utter === h.hearing.utter && sd.said.said === 'hey what is that?', sd && { look: sd.said.look, said: sd.said.said });
    ok('only then does the page wait for an answer', await J(() => T.S.waitingFor === 'hf-1'));
    await p.waitForTimeout(3500); ok('no waiting show by itself: no notes, no company, no music', await J(() => !T.COMPANY?.grp && !(T.NOTE?.live || []).some(n => n.waiting && !n.puffAt)), await J(() => ({ company: !!T.COMPANY?.grp, notes: (T.NOTE?.live || []).length })));
    ok('a quiet glint after a pause', await J(() => T.S.hudKind === 1 && T.S.busy > .8));
    await p.screenshot({ path: path.join(dir, 'shots', 'hf-glint.png') });
    await J(() => T.handle({look:'hf-1',more:true,wait:false,wait_only:true}));
    await p.waitForTimeout(1300);
    ok('the agent can leave the wait completely quiet',await J(() => T.S.busy < .03));
    const before = await J(() => T.S.groups.length);
    const written = await J(async () => {
      await T.handle({look:'hf-1',note:'checking the mark',more:true});
      const note = T.NOTE.cur;
      await T.handle({look:'hf-1',more:true,wait:false,wait_only:true});
      return note?.text === 'checking the mark' && !!note.puffAt;
    });
    ok('the agent can dismiss its handwriting before it finishes', written);
    await J(() => T.handle({look:'hf-1', more:true, wait:'company', guest:'butterfly', wait_only:true}));
    await p.waitForTimeout(650);
    ok('the requested butterfly arrives alone, without replacing the scene', await p.evaluate(n =>
      T.COMPANY.guests.length === 1 && T.COMPANY.guests[0].name === 'butterfly' && T.S.groups.length === n, before));
    await J(() => T.handle({look:'hf-1', more:true, keep:true, items:[{type:'circle', at:[.5,.4], r:.04}]}));
    ok('a real mark immediately takes over from the wait',await J(() => !T.S.waitAsk && T.S.groups.length > 0));
    await p.waitForTimeout(1400);
    ok('the butterfly leaves without a dismissal command',await J(() => !T.COMPANY.grp));
    await J(() => T.handle({ look: 'hf-1', more: true, wait: 'company', wait_only:true })); await p.waitForTimeout(3200); ok('the watcher may ask for company while it works', await J(() => !!T.COMPANY?.grp)); await p.screenshot({ path: path.join(dir, 'shots', 'hf-company.png') }).catch(() => {});
    posts.length = 0; await J(() => T.hfUtter('no, I meant the lamp')); await p.waitForTimeout(700); const h2 = posts.find(q => q.hearing); ok('a correction while it waits goes ahead marked as such', !!h2, h2 && h2.hearing); ok('and the page now waits for the newer question', await J(() => /^hf-/.test(T.S.waitingFor) && T.S.waitingFor !== 'hf-1'), await J(() => T.S.waitingFor));
    await J(() => { T.S.waitingFor = null; }); await p.waitForTimeout(1500);
    posts.length = 0; await J(() => T.hfUtter('yeah')); await p.waitForTimeout(600); ok('talk that is not for it: the look is let go and nothing waits', posts.some(q => q.said) && await J(() => !T.S.waitingFor));
    posts.length = 0; await J(() => T.hfUtter('', false)); await p.waitForTimeout(600); const dr = posts.find(q => q.said); ok('a cough: the look that went ahead is dropped', !!dr && dr.said.drop === true, dr && dr.said);
    ok('a live graph and timeline can start with one observation', await J(async () => {
      const g = addAnswer({items:[
        {type:'timeline',at:[.25,.3],points:[['1600s','Indian prints']],now:0},
        {type:'graph',at:[.75,.3],pts:[[2009,.73]],mark:[2009,.73,'$0.73M']}
      ]},await grabNext(),null);
      return g.items.length === 2 && g.items.every(it => it.lines?.length && Number.isFinite(it.dur));
    }));
    const lifetime = await J(async () => {
      const cue = {look:'hf-1', phrase:'objects', keep:true};
      const frame = () => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
      const item = {type:'circle', at:[.5,.4], r:.04};
      await T.handle({...cue, more:true, items:[{...item,name:'ring'}]});
      const ring = T.S.groups.at(-1);
      await T.handle({...cue, more:true, hold:60, items:[{...item,name:'long'}]});
      const long = T.S.groups.at(-1);
      ring.born -= 5;
      await frame();
      const building = ring.hold;
      await T.handle({...cue, skip:true});
      ring.born -= 2;
      await frame();
      const quiet = ring.hold;
      ring.items[0].handy = {inHand:() => true};
      await frame();
      const held = ring.hold;
      ring.items[0].handy = null;
      return {building, quiet, held, explicit:long.hold};
    });
    ok('temporary work gets ordinary time once the answer ends', lifetime.building > 24 &&
      lifetime.building < 32 && lifetime.quiet === lifetime.building, lifetime);
    ok('holding it renews it and a chosen lifetime stays intact', lifetime.held > lifetime.quiet &&
      lifetime.explicit === 60, lifetime);
    // Two streamed lines can finish synthesizing in either order. Neither
    // should block the drawing queue or be replaced by a newer voice URL.
    const timing = await J(async () => {
      const old = window.Audio, history = [], prepared = [];
      window.Audio = class extends EventTarget {
        constructor(url) {
          super(); prepared.push(url); this.url = url; this.duration = .1;
          setTimeout(() => { this.readyState = 1; this.dispatchEvent(new Event('loadedmetadata')); }, 5);
        }
        async play() {
          history.push(this.url);
          setTimeout(() => this.dispatchEvent(new Event('ended')), 50);
        }
        pause() {}
      };
      try {
        for (const seq of [71,72]) await T.handle({seq, keep:true, say:'line '+seq, voice_coming:true});
        for (const id of [72,71]) await T.handle({type:'audio', for:id, audio:'voice'+id, est:.1});
        await T.S.audioQ;

        let finish;
        T.S.audioQ = new Promise(r => { finish = r; });
        const svg = "<svg viewBox='0 0 100 50'><path d='M5 5 L20 20 M65 5 L80 20'/></svg>";
        await T.handle({seq:73, keep:true, items:[{type:'sketch', svg}]});
        const mark = T.S.groups.find(g => g.seq === 73)?.items[0];
        await T.handle({seq:74, keep:true, steps:[{say:'Here.', pause:0, items:[{type:'ring', name:'narrated', at:[.5,.5]}]}]});
        await T.handle({type:'audio', for:74, step:0, audio:'test'});
        await new Promise(r => setTimeout(r, 40));
        const narrated = () => T.S.groups.some(g => g.items.some(b => b.name === 'narrated'));
        const waiting = !narrated();
        finish();
        await T.S.filmQ;
        const appeared = narrated();
        // Astra sends a spoken opening before the marks from that same piece.
        // The visual replacement can arrive before the audio file does.
        const line = {phrase:'question', keep:true, more:true, say:'Here.', voice_coming:true};
        const ink = {items:[{type:'circle', at:[.5,.5]}]};
        const question = {why:'hearing'};
        T.S.pending.set('question', question);
        await T.handle({...line, seq:75});
        const notYet = !question.openingLine;
        await T.handle({...ink, phrase:'question', seq:76});
        await T.handle({type:'audio', for:75, audio:'opening'});
        await T.S.audioQ;
        const opening = notYet && question.openingLine === 'Here.';
        T.S.pending.delete('question');
        await T.handle({...line, seq:77});
        await T.handle({...ink, phrase:'correction', seq:78});
        await T.handle({type:'audio', for:77, audio:'superseded'});
        await new Promise(r => setTimeout(r, 80));
        await T.handle({...line, seq:79});
        await T.handle({...line, now:true, phrase:'new', seq:80});
        await T.handle({type:'audio', for:80, audio:'new'});
        await T.handle({type:'audio', for:79, audio:'stale'});
        await T.S.audioQ;
        // Barge in with a second sentence already buffered. Answering
        // that interruption should retire both parts of the old speech.
        await T.handle({...line, seq:81});
        await T.handle({...line, seq:82});
        await T.handle({type:'audio', for:81, audio:'held'});
        await T.handle({type:'audio', for:82, audio:'queued'});
        await new Promise(r => setTimeout(r, 20));
        T.S.heldEl = T.S.voiceEl;
        T.S.heldFor = 'followup';
        await T.handle({look:'followup', phrase:'followup', so_far:true, skip:true, seq:82.5});
        const stillHeld = !!T.S.heldEl;
        const priorUtterance = T.EAR.utt;
        T.EAR.utt = {on:true, over:true, chain:{root:'followup'}};
        T.S.overNow = true;
        T.duck(true);
        await T.handle({...line, seq:83, look:'followup', phrase:'followup', more:false});
        await T.handle({type:'audio', for:83, audio:'reply'});
        await T.S.audioQ;
        const audible = !T.S.ducked && !T.S.overNow && !T.EAR.utt.over;
        T.EAR.utt = priorUtterance;
        await T.handle({seq:84, items:[
          {type:'model',name:'rack',at:'near',parts:[{kind:'sphere',size:.025,solid:true}]},
          {type:'label',at:'rack',off:[-.1,.04,0],text:'left'},
          {type:'label',at:'rack',off:[.1,.04,0],text:'right'}]});
        const [left,right] = T.S.groups.at(-1).items.slice(-2).map(b=>b.it.at);
        const apart = left?.w && right?.w && left[0] < right[0] && Math.abs(left.w.distanceTo(right.w)-.2) < .005;
        const rack = T.S.groups.at(-1);
        const ray = pathOf(rack.P, {pts:['rack','me']}, 2).pts;
        const namedPath = ray.length === 2 && ray[0].distanceTo(namedPoint('rack')) < .001 &&
          ray[0].distanceTo(ray[1]) > .01 && pathOf(rack.P, {pts:['missing','me']}, 2).pts.length === 1;
        const box = new THREE.Box3().setFromObject(rack.items[0].obj);
        const inside = !frameEdges(rack.P, box);
        box.translate(new THREE.Vector3(0,-3,0));
        const edge = frameEdges(rack.P, box)?.includes('bottom');
        await T.handle({seq:85,keep:true,erase:'rack'});
        const cleared = rack.items.every(b=>b.life>0);
        const prior = history.length;
        await T.handle({seq:86,phrase:'sky',keep:true,hold:30,steps:[
          {say:'First',items:[{type:'circle',name:'sky',at:[.3,.3],dur:.1}],pause:.1},
          {say:'Stale',pause:0}]});
        for (const [step,audio] of ['sky','stale'].entries())
          await T.handle({type:'audio',for:86,step,audio});
        const oldFilm = T.S.filmQ;
        for (let n=0; n<100 && history.length===prior; n++) await new Promise(r=>setTimeout(r,10));
        const scene = T.S.groups.at(-1);
        await T.handle({...line,seq:87,phrase:'bottle',now:true});
        await T.handle({type:'audio',for:87,audio:'bottle'});
        await oldFilm;
        await T.S.audioQ;
        const interruption = history.splice(prior);
        const stayed = !scene.retired && scene.hold>=30 && scene.hold<40 && scene.items[0]?.name==='sky';
        // A very fast answer can arrive before the upload has returned the phrase ID.
        const chain = {first:'moon', gen:T.WS.gen};
        T.S.pending.set('moon', {why:'hearing'});
        T.EAR.utt = {on:true, chain};
        for (const seq of [88,89]) {
          await T.handle({...line,seq,phrase:'moon',at_pause:true,so_far:true});
          await T.handle({type:'audio',for:seq,audio:'prepared'+seq});
          if (seq===88) await T.handle({seq:88.5,phrase:'moon',at_pause:false,more:true});
          if (seq===89) await T.handle({...ink,seq:89.5,phrase:'moon'});
          releaseOpening(chain,performance.now());
          releaseOpening(chain,performance.now());
          await T.S.audioQ;
        }
        T.EAR.utt = priorUtterance;
        await T.handle({...line,seq:89.6,phrase:'moon',at_pause:true,so_far:true,say:'Late rewrite.'});
        await T.handle({type:'audio',for:89.6,audio:'late'});
        await T.S.audioQ;
        T.S.pending.delete('moon');
        const deferred = history.splice(prior);
        return {history, prepared, opening, deferred, interruption, stayed, audible, stillHeld, strokes:mark?.lines?.length, waiting, appeared, apart, inside, edge, cleared, namedPath};
      } finally { window.Audio = old; }
    });
    ok('the next line can load before the opening is ready', timing.prepared.slice(0,2).join() === 'voice72,voice71', timing.prepared);
    ok('a prepared line can be withdrawn, or survive a drawing and play once at the pause', timing.deferred.join() === 'prepared89', timing.deferred);
    ok('both spoken lines play once in the intended order', timing.history.slice(0,3).join() === 'voice71,voice72,test', timing.history);
    ok('a drawing preserves its own opening, a replacement cancels the old line', timing.history.slice(3,4).join() === 'opening', timing.history);
    ok('the agent can take the floor while keeping the drawing', timing.history.slice(4,5).join() === 'new', timing.history);
    ok('a new answer cancels future narration while leaving the drawing in place',
      timing.interruption.join()==='sky,bottle' && timing.stayed, timing.interruption);
    ok('the opening is recorded only when playback starts', timing.opening);
    ok('a partial skip keeps the earlier line held until a decision', timing.stillHeld);
    ok('replying mid-sentence to the interruption restores normal volume', timing.audible);
    ok('answering a spoken interruption retires buffered speech', timing.history.slice(5).join() === 'held,reply', timing.history);
    ok('separate pen strokes draw without a connecting line during speech', timing.strokes === 2, timing);
    ok('two labels offset from a new model land twenty centimetres apart', timing.apart);
    ok('the camera can report a model extending below the view', timing.inside && timing.edge,timing);
    ok('erasing a model also retires its unnamed labels', timing.cleared);
    ok('a flow path can start at a named object and end at the wearer', timing.namedPath);
    ok('a narrated step waits for its own line', timing.waiting && timing.appeared, timing);
    ok('hands-free: no page errors', !errs.length, errs.slice(0, 2)); await ctx.close(); }
  // No network calls or account required. Exercise the handoff through the real renderer.
  { const {p, errs, ctx} = await open('&hf=1#voice=test-only', false);
    const trial = await p.evaluate(async () => {
      const spoken = [], receipts = [];
      speechSynthesis.speak = u => spoken.push(u.text);
      duet.sync = () => {};
      duet.post = async () => ({});
      duet.update = (_, data) => receipts.push(data);
      duet.current = {id:'test-call',ready:true,audio:new Audio()};
      const cmd = {live_call:'test-call',keep:true};
      await T.handle({...cmd,seq:90,items:[{type:'label',at:'near',text:'start',dur:.1}]});
      await new Promise(r=>setTimeout(r,600));
      duet.close(true);
      await T.handle({...cmd,seq:91,live_call:'stale-call',live_line:'Stale'});
      await T.handle({...cmd,seq:92,live_line:'[warmly] Here',items:[{type:'label',at:[.3,.4],text:'end'}]});
      const mark = T.S.groups.at(-1).items[0]?.it.text;
      await T.handle({seq:93,keep:true,say:'[softly] A caption',caption:true});
      return {spoken,mark,receipts,caption:T.S.note?.text};
    });
    ok('room placement preserves the voice receipt', trial.receipts.some(r=>r.seq===90 && r.visible[0]===0),trial);
    ok('only the dropped call can finish its drawing and speak locally', trial.mark==='end' && trial.spoken.join()==='Here',trial);
    ok('captions omit spoken delivery directions', trial.caption==='A caption',trial);
    ok('voice fallback: no page errors', !errs.length, errs.slice(0,2)); await ctx.close(); }
  console.log(fails ? fails + ' FAILED' : 'ALL GOOD'); await b.close(); process.exit(fails ? 1 : 0);
})();
