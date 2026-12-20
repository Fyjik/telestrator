const { chromium } = require('playwright');
(async () => { const b = await chromium.launch({ args: ['--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream', '--mute-audio'] }); const p = await b.newPage({ viewport: { width: 1280, height: 720 } }); const posts = [], errs = [];
  p.on('pageerror', e => errs.push(String(e))); p.on('request', r => { const u = new URL(r.url()); if (u.pathname === '/look/said') { try { const d = JSON.parse(r.postData()); posts.push({ look: d.look, said: d.said, so_far: d.so_far, final: d.final, cont: !!d.continues, seq: d.stream_seq, offer: d.offer_showing, drop: d.drop, audio: !!d.audio }); } catch (e) {} } });
  await p.addInitScript(() => { window.__made = 0; window.__SR = class { start() { window.__made++; window.__sr = this; if (window.__deny) setTimeout(() => { this.onerror({ error: 'not-allowed' }); this.onend(); }, 20); } stop() {} }; window.__res = (list, from) => window.__sr.onresult({ resultIndex: from || 0, results: list.map(([t, f]) => Object.assign([{ transcript: t }], { isFinal: !!f })) }); });
  const origin = 'http://127.0.0.1:' + (process.env.PORT || 8828);
  const state = await (await fetch(origin + '/state')).json();
  if (state.queued.length || state.watcher_waiting) throw new Error('Use a fresh rehearsal server');
  // Use the real shell watcher's negotiation for a text-only session.
  require('child_process').execFileSync(__dirname + '/wait.sh', ['Stream', '0'], {
    env: { ...process.env, TELE_PORT: new URL(origin).port }
  });
  await p.goto(origin + '/?test=1&mic=1&company=0&hf=1&beds=0');
  await p.click('#more');
  await p.waitForSelector('#liveChoice');
  await p.click('#goWin'); await p.waitForTimeout(2500);
  let failures = 0; const ok = (name, c) => (c || failures++, console.log((c ? 'ok   ' : 'FAIL ') + name)); const w = ms => p.waitForTimeout(ms);
  const flushed = async () => { await w(700); await p.evaluate(() => T.WS.q); await w(100); };
  const said = () => posts.filter(x => x.said); const last = () => said()[said().length - 1];
  ok('a shell watcher gets live words by default', await p.evaluate(() => T.S.liveWords && !document.getElementById('liveChoice').hidden && document.getElementById('optLive').checked));
  ok('the recogniser was started with the ear', await p.evaluate(() => window.__made) === 1);
  await p.evaluate(() => {
    T.S.offer = {text:'why is the sky blue?', until:T.S.now+1};
    __res([['why is', 0]]);
    T.S.offer = null; // the hint fades before the first words go out
  }); await flushed(); ok('two words go while unfinished, marked so_far', said().length === 1 && last().said === 'why is' && last().so_far && !last().cont && last().seq === 1);
  ok('the offered question survives the hint fading', last().offer === 'why is the sky blue?');
  await p.evaluate(() => {
    window.__line = {on:true};
    T.playAudio('sounds/a-bells.mp3',T.WS.first);
  });
  await p.waitForFunction(()=>T.S.voiceEl && !T.S.voiceEl.paused, null, {timeout:3000});
  ok('can speak during an unfinished phrase',await p.evaluate(()=>!!T.WS.first && T.sameSpeech(__line)));
  ok('a new question can still interrupt',await p.evaluate(()=>!T.sameSpeech({on:false})));
  await p.evaluate(()=>{T.S.voiceEl.pause(); T.S.voiceUntil=0;});
  await p.evaluate(() => __res([['why is the ski', 0]])); await w(1100); ok('a longer sentence follows as a continuation', said().length === 2 && last().said === 'why is the ski' && last().cont);
  await p.evaluate(() => __res([['why is the sky', 0]])); await w(1100); ok('a same-length correction is sent', said().length === 3 && last().said === 'why is the sky');
  await p.evaluate(() => __res([['why is the sky blue', 1]])); await w(1100); ok('the settled sentence goes as final', said().length === 4 && last().final && !last().so_far && last().cont);
  await p.evaluate(() => __res([['why is the sky blue', 1], ['and the sea', 1], ['what about', 0]], 1)); await w(2500); let l = said().slice(4); ok('several results in one event: a final, then a new sentence that does not continue the old', l.length === 2 && l[0].said === 'and the sea' && l[0].final && !l[0].cont && l[1].said === 'what about' && !l[1].cont);
  ok('the next question starts without the old suggestion', !l[0].offer);
  await p.evaluate(() => { __sr.onerror({ error: 'network' }); __sr.onend(); }); await w(1800); ok('after an error it sends what it held as final and starts again', last().said === 'what about' && last().final && await p.evaluate(() => window.__made) === 2);
  let n0 = said().length; await p.evaluate(() => { window.__old = __sr; T.control('pause'); try { window.__old.onresult && window.__old.onresult({ resultIndex: 0, results: [Object.assign([{ transcript: 'words after leaving' }], { isFinal: false })] }); } catch (e) {} T.hfWords('more words after leaving', false); }); await w(1500); ok('after it is let go, no words become looks and it is not restarted', said().length === n0 && await p.evaluate(() => window.__made) === 2 && await p.evaluate(() => !window.__old.onresult));
  await p.evaluate(() => T.control('pause')); await w(300); await p.evaluate(() => __res([['back again now', 0]])); await flushed(); ok('it resumes', await p.evaluate(() => window.__made) === 3 && last().said === 'back again now');
  n0 = said().length; await p.evaluate(() => { T.echoNote({ say: 'Rayleigh scattering sends the blue light every which way.' }); T.S.voiceUntil = performance.now() + 4000; __res([['scattering sends the blue', 0]]); }); await w(900); await p.evaluate(() => __res([['scattering sends the blue light every which way', 1]])); await w(900); ok('our own line coming back through the speakers is not sent', said().length === n0);
  await p.evaluate(() => __res([['wait what about sunsets', 0]])); await flushed(); ok('his own words over our voice still go', last().said === 'wait what about sunsets'); await p.evaluate(() => { __res([['wait what about sunsets', 1]]); T.S.voiceUntil = 0; }); await w(900);
  n0 = said().length; await p.evaluate(() => { T.WS.soundAt = performance.now(); __res([['late words for sound already sent', 0]]); }); await w(900); ok('words that trail a stretch already sent as sound are not a second question', said().length === n0); await p.evaluate(() => { T.WS.soundAt = 0; __res([['', 1]]); T.WS.text = ''; });
  await p.evaluate(() => { window.__deny = true; __sr.onerror({ error: 'aborted' }); __sr.onend(); }); await w(1800); n0 = posts.length; ok('refused: it gives up', await p.evaluate(() => window.__made) === 4 && await p.evaluate(() => T.WS.dead === true));
  // A subsequent rehearsal on this same server should not receive our last question.
  if (last()?.look) await p.evaluate(look => fetch('cancel?look=' + look, {method:'POST',body:'{}'}).then(r => r.json()),last().look);
  // Direct sound and recognition share a control, but never a preference or a microphone.
  await fetch(origin + '/next?who=Stream&listen=1&stream=1&wait=0');
  const home = origin + '/?test=1&mic=1&company=0&hf=1&beds=0';
  async function settings(query = '') {
    await p.goto(home + query);
    await p.click('#more');
    await p.waitForFunction(() => document.querySelector('#liveLabel').textContent.includes('Join in'));
    return p.isChecked('#optLive');
  }
  ok('direct sound starts live', await settings() && await p.isVisible('#liveChoice'));
  await p.click('#liveChoice');
  ok('choosing to wait for pauses survives a reload', !(await settings()));
  ok('stream=audio overrides the opt-out for one visit', await settings('&stream=audio'));
  ok('the opt-out is still remembered', !(await settings()));
  await p.click('#liveChoice');
  ok('stream=0 overrides the preference for this visit', !(await settings('&stream=0')) && !(await p.isVisible('#liveChoice')));
  ok('a normal visit restores the preference', await settings());
  await p.click('#goWin'); await w(1800);
  ok('direct sound leaves browser recognition off', await p.evaluate(() => window.__made === 0));
  await p.goto(home.replace('hf=1', 'classic=1'));
  await p.waitForFunction(() => window.T && T.S.hearsDirect);
  ok('Original hears audio without starting the hands-free stream', await p.evaluate(() => !liveAudio() && !wantsWords() && !T.S.liveWords));
  ok('no page errors', !errs.length); if (errs.length) console.log(errs.slice(0, 3)); console.log(JSON.stringify(posts)); await b.close(); if (failures) process.exitCode = 1; else console.log('all passed'); })();
