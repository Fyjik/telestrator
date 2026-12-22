// node tools/handsfree.cjs -> hands-free in a window: no gesture to begin, a short talk-first opening, a look that goes ahead as he begins to speak and is completed by his words, a dropped utterance, a quiet glint unless the watcher chooses something else, and classic left as it was. The server's side of look/said is stood in for here.
const { suite, open, ok, req } = require('./harness.cjs');
suite(async () => {
  const begin = async (query, tut) => { const posts = []; let seq = 0;
    const page = await open(query, { start: null, before: async p => {
      await p.route('**/look/said', async r => { const d = JSON.parse(r.request().postData() || '{}'); posts.push({ said: d }); await r.fulfill({ contentType: 'application/json', body: JSON.stringify(d.drop ? { look: d.look } : /^(yeah|ok)$/i.test(d.said || '') ? { ignored: true } : { look: d.look, stt: 'ok' }) }); });
      await p.route('**/look', async r => { let d = {}; try { d = JSON.parse(r.request().postData() || '{}'); } catch (e) {} if (d.why === 'hearing') { posts.push({ hearing: { live: d.live, utter: d.utter, gaze: d.gaze, settled_s: d.settled_s, handsfree: d.handsfree, while: d.while, of: d.of, jpeg: (d.jpeg || '').length } }); return r.fulfill({ contentType: 'application/json', body: JSON.stringify({ look: 'hf-' + (++seq), watching: true }) }); } return r.continue(); });
    } });
    if (tut) await page.p.evaluate(() => { document.getElementById('optTut').checked = true; }); await page.p.click('#goWin'); await page.W(1800); return { ...page, posts }; };
  // 1. classic is as it was
  { const { p, ctx } = await begin(''); ok('a test page without ?hf=1 is classic', await p.evaluate(() => T.HF === false)); ok('classic: the conversation is closed before a pinch', !await p.evaluate(() => T.convOpen())); await ctx.close(); }
  // 2. the opening, with no gesture
  { const { p, W, shot, ctx } = await begin('&hf=1', true); const step = () => p.evaluate(() => T.TUT.step); ok('hands-free is on', await p.evaluate(() => T.HF === true));
    ok('the opening begins by itself', await step() === 'intro1', await step()); let s = '', t0 = Date.now(); while (Date.now() - t0 < 14000 && (s = await step()) === 'intro1') await W(300);
    ok('then the quick examples', s === 'demo', s); t0 = Date.now(); while (Date.now() - t0 < 45000 && (s = await step()) === 'demo') await W(300); ok('then his turn: just ask (no pinch practice)', s === 'ask', { s, after_s: Math.round((Date.now() - t0) / 1000) }); await shot('hf-ask');
    await p.evaluate(() => T.hfUtter('what is that on the wall?')); await W(900); ok('his first question ends the opening', await p.evaluate(() => !T.TUT.on)); await ctx.close(); }
  // 3. a question with no pinch at all
  { const { p, W, shot, posts, ctx } = await begin('&hf=1'); const J = f => p.evaluate(f);
    req('GET', '/next?who=Z&wait=40').catch(() => {}); await W(2500);   /* a watcher is at its post */
    const reuse = await J(() => {
      const s = T.S, at = {look:Promise.resolve('ready'),pos:s.headPos.clone(),dir:s.headDir.clone(),
        hand:s.did?.at(-1),ink:s.lastAnswerAt,thumb:lastThumb};
      const old = {...at, pos:at.pos.clone()}; old.pos.x += .5; const lean = {...at, pos:at.pos.clone()}; lean.pos.x += .15;
      return [!!sameView(at), !!sameView(old), !!sameView({...at,dir:at.dir.clone().negate()}),
              !!sameView({...at,point:[.2,.35]}), !!sameView({...at,hand:{}}), !!sameView({...at,thumb:[0]}), !!sameView(lean)];
    });
    ok('an early view serves until he moves off, turns away, points or the scene changes; a small lean is nothing', reuse[0] && reuse.at(-1) && !reuse.slice(1,-1).some(Boolean), reuse);
    await J(() => T.hfUtter('hey what is that?')); await W(700); const h = posts.find(q => q.hearing), sd = posts.find(q => q.said);
    ok('as he begins to speak a look goes ahead with the picture', !!h && h.hearing.live === true && h.hearing.jpeg > 5000 && !!h.hearing.utter, h && h.hearing);
    ok('it says where he was looking and for how long', !!h && Array.isArray(h.hearing.gaze) && h.hearing.settled_s === 1.5);
    ok('his words complete the same look', !!sd && sd.said.look === 'hf-1' && sd.said.utter === h.hearing.utter && sd.said.said === 'hey what is that?', sd && { look: sd.said.look, said: sd.said.said });
    ok('only then does the page wait for an answer', await J(() => T.S.waitingFor === 'hf-1'));
    await W(3500); ok('no waiting show by itself: no notes, no company, no music', await J(() => !T.COMPANY?.grp && !(T.NOTE?.live || []).some(n => n.waiting && !n.puffAt)), await J(() => ({ company: !!T.COMPANY?.grp, notes: (T.NOTE?.live || []).length })));
    ok('a quiet glint after a pause', await J(() => T.S.hudKind === 1 && T.S.busy > .8));
    await shot('hf-glint');
    await J(() => T.handle({look:'hf-1',more:true,wait:false,wait_only:true}));
    await W(1300);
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
    await W(650);
    ok('the requested butterfly arrives alone, without replacing the scene', await p.evaluate(n =>
      T.COMPANY.guests.length === 1 && T.COMPANY.guests[0].name === 'butterfly' && T.S.groups.length === n, before));
    await J(() => T.handle({look:'hf-1', more:true, keep:true, items:[{type:'circle', at:[.5,.4], r:.04}]}));
    ok('a real mark immediately takes over from the wait',await J(() => !T.S.waitAsk && T.S.groups.length > 0));
    await W(1400);
    ok('the butterfly leaves without a dismissal command',await J(() => !T.COMPANY.grp));
    await J(() => T.handle({ look: 'hf-1', more: true, wait: 'company', wait_only:true })); await W(3200); ok('the watcher may ask for company while it works', await J(() => !!T.COMPANY?.grp)); await shot('hf-company');
    posts.length = 0; await J(() => T.hfUtter('no, I meant the lamp')); await W(700); const h2 = posts.find(q => q.hearing); ok('a correction while it waits goes ahead marked as such', !!h2, h2 && h2.hearing); ok('and the page now waits for the newer question', await J(() => /^hf-/.test(T.S.waitingFor) && T.S.waitingFor !== 'hf-1'), await J(() => T.S.waitingFor));
    await J(() => { T.S.waitingFor = null; }); await W(1500);
    posts.length = 0; await J(() => T.hfUtter('yeah')); await W(600); ok('talk that is not for it: the look is let go and nothing waits', posts.some(q => q.said) && await J(() => !T.S.waitingFor));
    posts.length = 0; await J(() => T.hfUtter('', false)); await W(600); const dr = posts.find(q => q.said); ok('a cough: the look that went ahead is dropped', !!dr && dr.said.drop === true, dr && dr.said);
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
    ok('temporary work gets ordinary time once the answer ends', lifetime.building < lifetime.explicit && lifetime.quiet === lifetime.building, lifetime);
    ok('holding it renews it and a chosen lifetime stays intact', lifetime.held > lifetime.quiet &&
      lifetime.explicit === 60, lifetime);
    // Two streamed lines can finish synthesizing in either order. Neither
    // should block the drawing queue or be replaced by a newer voice URL.
    const timing = await J(async () => {
      const old = window.Audio, history = [], prepared = [], events = [];
      window.Audio = class extends EventTarget {
        constructor(url) {
          super(); prepared.push(url); events.push('new '+url); this.url = url; this.duration = .1;
          setTimeout(() => { this.readyState = 1; this.dispatchEvent(new Event('loadedmetadata')); }, 5);
        }
        async play() {
          history.push(this.url);
          this.timer = setTimeout(() => { events.push('ended '+this.url); this.dispatchEvent(new Event('ended')); }, this.url === 'superseded' ? 400 : 50);
        }
        pause() { clearTimeout(this.timer); events.push('pause '+this.url); }
      };
      try {
        for (const seq of [71,72]) await T.handle({seq, keep:true, say:'line '+seq, voice_coming:true, voice:'voice'+seq, est:.1});
        await T.S.audioQ;
        const early = events.indexOf('new voice72') >= 0 && events.indexOf('new voice72') < events.indexOf('ended voice71');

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
        await T.handle({...line, seq:75, voice:'opening'});
        const notYet = !question.openingLine;
        await T.handle({...ink, phrase:'question', seq:76});
        await T.S.audioQ;
        const opening = notYet && question.openingLine === 'Here.';
        T.S.pending.delete('question');
        await T.handle({...line, seq:77, voice:'superseded'});
        await T.handle({...ink, phrase:'correction', seq:78});
        await new Promise(r => setTimeout(r, 80));
        await T.handle({...line, seq:79, voice:'stale'});
        await T.handle({...line, now:true, phrase:'new', seq:80, voice:'new'});
        await T.S.audioQ;
        const cut = events.includes('pause superseded') && !events.includes('ended superseded');
        // Barge in with a second sentence already buffered. Answering
        // that interruption should retire both parts of the old speech.
        await T.handle({...line, seq:81, voice:'held'});
        await T.handle({...line, seq:82, voice:'queued'});
        await new Promise(r => setTimeout(r, 20));
        const asks = id => { const a = asking(false); partNamed(a, askPart(a), id); return a; };
        T.S.heldEl = T.S.voiceEl;
        const followup = T.S.heldBy = asks('followup');
        await T.handle({look:'followup', phrase:'followup', so_far:true, skip:true, seq:82.5});
        const stillHeld = !!T.S.heldEl;
        const priorUtterance = T.EAR.utt;
        T.EAR.utt = {on:true, over:true, chain:{root:'followup', ask:followup}};
        T.S.overNow = true;
        T.duck(true);
        await T.handle({...line, seq:83, look:'followup', phrase:'followup', more:false, voice:'reply'});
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
        await T.handle({...line,seq:87,phrase:'bottle',now:true,voice:'bottle'});
        await oldFilm;
        await T.S.audioQ;
        const interruption = history.splice(prior);
        const stayed = !scene.retired && scene.hold>=30 && scene.hold<40 && scene.items[0]?.name==='sky';
        // A very fast answer can arrive before the upload has returned the phrase ID.
        const chain = {ask:{id:'moon'}, gen:T.WS.gen};
        T.S.pending.set('moon', {why:'hearing'});
        T.EAR.utt = {on:true, chain};
        const opens = (answers, voice, more) => T.handle({...line, seq:88+Math.random(), phrase:'moon', at_pause:true, so_far:true, answers, voice, ...more});
        await opens('u1', 'withdrawn');
        await T.handle({seq:88.5,phrase:'moon',at_pause:false,more:true});
        releaseOpening(chain,performance.now());
        await opens('u1', 'first guess');
        await opens('u2', 'one');                       // a newer update starts the opening again
        await opens('u2', 'two');                       // and the rest of it follows on
        await T.handle({...ink,seq:89.5,phrase:'moon'});
        releaseOpening(chain,performance.now());
        releaseOpening(chain,performance.now());
        T.EAR.utt = priorUtterance;
        await opens('u2', 'three');                     // written before the pause, here just after it
        await opens('u1', 'late');
        await T.S.audioQ;
        await opens('u1', 'later still');
        await T.S.audioQ;
        T.S.pending.delete('moon');
        const deferred = history.splice(prior);
        // A breath in the middle of a sentence. The answer begun there joins
        // the words still waiting, whether it lands before or in the next dip.
        const breath = {ask:{id:'clock'}, gen:T.WS.gen}, U = {on:true, chain:breath};
        const says = (answers, voice, more) => T.handle({...line, seq:90+Math.random(), phrase:'clock', answers, voice, so_far:false, ...more});
        const drafts = (answers, voice) => says(answers, voice, {at_pause:true, so_far:true});
        T.S.pending.set('clock', {why:'hearing'});
        T.EAR.utt = U;
        await drafts('c1', 'escapement');
        U.resumed = true;
        await says('c2', 'tooth');
        U.dip = 1;
        await says('c2', 'tick');
        releaseOpening(breath, performance.now());
        U.dip = 0;
        await T.S.audioQ;
        const joined = history.splice(prior);
        T.S.pending.set('clock', {why:'hearing'});
        await drafts('c3', 'not for you');
        await T.handle({seq:91,phrase:'clock',at_pause:false,more:true});
        releaseOpening(breath, performance.now());
        await T.S.audioQ;
        const takenBack = !history.splice(prior).length;
        // They have resumed after a breath. An explicit interjection should still get through now.
        await drafts('c4', 'old draft');
        await says('c5', 'right away', {now:true, so_far:true});
        await T.S.audioQ;
        const interjected = history.splice(prior);
        releaseOpening(breath, performance.now());
        await T.S.audioQ;
        const afterInterjection = history.splice(prior);
        // Something new asked in a rest of an answer that is written already.
        const S = T.S, ruled = [S.waitingFor, S.giveWay];
        const old = (n, more) => T.handle({seq:n, look:'tides', say:'old', voice:'old'+n, voice_coming:true, keep:true, more:true, ...more});
        const asked = async (id, reply) => {
          const view = await grabNext();
          for (const q of ['tides', id]) { S.cancelled.delete(q); S.pending.set(q, {...view, why:'heard'}); }
          await old(1); await old(2, {pause:.4}); await old(3); await old(4);
          while (!history.includes('old2')) await new Promise(r => setTimeout(r, 5));
          await new Promise(r => setTimeout(r, 120));
          S.waitingFor = null; yields(asks(id));
          await T.handle(reply);
          for (let i = 0; i < 200 && S.linesAhead + S.cues > 0; i++) await new Promise(r => setTimeout(r, 10));
          S.pending.delete('tides'); S.pending.delete(id); stopVoice(); return history.splice(prior).join();
        };
        T.EAR.utt = null;
        const swapped = await asked('why', {seq:5, look:'why', say:'new', voice:'new', voice_coming:true, keep:true, more:true});
        const resumed = await asked('hm', {seq:6, look:'hm', skip:true});
        [S.waitingFor, S.giveWay] = ruled;
        T.EAR.utt = priorUtterance;
        T.S.pending.delete('clock');
        return {history, prepared, early, cut, joined, takenBack, interjected, afterInterjection, swapped, resumed, opening, deferred, interruption, stayed, audible, stillHeld, strokes:mark?.lines?.length, waiting, appeared, apart, inside, edge, cleared, namedPath};
      } finally { window.Audio = old; }
    });
    const room = await J(() => { const S = T.S, keep = [S.waitingFor, S.giveWay], out = [];
      const asks = id => { const a = asking(false); partNamed(a, askPart(a), id); return a; }, ask = (id, olds) => { S.giveWay = {olds: new Set(olds), by: asks(id)}; S.pending.set(id, {why:'heard'}); }, answer = look => { S.paused = true; T.handle({look, items:[], more:true}); S.paused = false; };   /* (paused, so that nothing of it is built here) */
      ask('nice', ['moonlight']); T.handle({look:'nice', skip:true, so_far:true}); out.push(!!S.giveWay, S.cancelled.has('moonlight'));
      T.handle({look:'nice', skip:true}); out.push(!!S.giveWay, S.cancelled.has('moonlight'));
      ask('and mars', ['moonlight']); T.handle({look:'and mars', at_pause:false, more:true}); out.push(!!S.giveWay, S.cancelled.has('moonlight')); answer('and mars'); out.push(!!S.giveWay, S.cancelled.has('moonlight'));
      { const [el, was] = [S.voiceEl, S.voiceUntil]; S.voiceEl = S.heldEl = { phrase: 'saturn', held: 1, currentTime: 0, play: async () => {} }; S.heldBy = asks('and pluto'); voiceResume('no word back'); out.push(S.cancelled.has('saturn'));
        S.pending.set('and pluto', {why:'heard'}); answer('and pluto'); out.push(S.cancelled.has('saturn')); [S.voiceEl, S.voiceUntil] = [el, was]; S.pending.delete('and pluto'); S.cancelled.delete('saturn'); }
      for (const id of ['nice', 'and mars']) S.pending.delete(id); S.cancelled.delete('moonlight'); [S.waitingFor, S.giveWay] = keep; return out; });
    ok('something said in the room ends the answer being given only if the agent answers it: not by a skip, nor by taking back a draft', JSON.stringify(room.slice(0, 8)) === '[true,false,false,false,true,false,false,true]', room);
    ok('an answer taken up again for want of a word back gives way when the word comes', JSON.stringify(room.slice(8)) === '[false,true]', room);
    ok('the next line loads while the first is spoken', timing.early, timing.prepared);
    ok('an answer begun at a breath joins the words that wait, in order', timing.joined.join() === 'escapement,tooth,tick', timing.joined);
    ok('a new question in a rest of the old answer is answered next, and the old one ends', timing.swapped === 'old1,old2,new', timing.swapped);
    ok('if the agent lets it pass, the old answer goes on', timing.resumed === 'old1,old2,old3,old4', timing.resumed);
    ok('waiting words can be taken back after a breath', timing.takenBack);
    ok('an intentional interruption speaks during the resumed sentence', timing.interjected.join() === 'right away', timing.interjected);
    ok('neither the replacement nor the draft repeats at the pause', !timing.afterInterjection.length, timing.afterInterjection);
    ok('an opening can be withdrawn or begun again; the last update\'s sentences play once, in order, at the pause', timing.deferred.join() === 'one,two,three', timing.deferred);
    ok('both spoken lines play once in the intended order', timing.history.slice(0,3).join() === 'voice71,voice72,test', timing.history);
    ok('a drawing preserves its own opening, a replacement cancels the old line', timing.cut && timing.history.slice(3,4).join() === 'opening', timing.history);
    ok('the agent can take the floor while keeping the drawing', timing.history.slice(4,6).join() === 'superseded,new', timing.history);
    ok('a new answer cancels future narration while leaving the drawing in place',
      timing.interruption.join()==='sky,bottle' && timing.stayed, timing.interruption);
    ok('the opening is recorded only when playback starts', timing.opening);
    ok('a partial skip keeps the earlier line held until a decision', timing.stillHeld);
    ok('replying mid-sentence to the interruption restores normal volume', timing.audible);
    ok('answering a spoken interruption retires buffered speech', timing.history.slice(6).join() === 'held,reply', timing.history);
    ok('separate pen strokes draw without a connecting line during speech', timing.strokes === 2, timing);
    ok('two labels offset from a new model land twenty centimetres apart', timing.apart);
    ok('the camera can report a model extending below the view', timing.inside && timing.edge,timing);
    ok('erasing a model also retires its unnamed labels', timing.cleared);
    ok('a flow path can start at a named object and end at the wearer', timing.namedPath);
    ok('a narrated step waits for its own line', timing.waiting && timing.appeared, timing); await ctx.close(); }
  // No network calls or account required. Exercise the handoff through the real renderer.
  { const { p, ctx } = await begin('&hf=1#voice=test-only');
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
    ok('captions omit spoken delivery directions', trial.caption==='A caption',trial); await ctx.close(); }
});
