// node tools/walk.cjs with Playwright, IWER, and a local server on PORT.
// Install iwer next to Playwright, or set IWER to the path of build/iwer.min.js.
// Use --whole to try one complete utterance without browser recognition.
// Use --notice to check spontaneous observations while changing direction.
// The camera and spoken words are stand-ins. Real XR transforms, live queue,
// follow/peek, drawing commands, edits, and animation run on the real page.
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path'), assert = require('assert/strict');
const origin = 'http://127.0.0.1:' + (process.env.PORT || 8822);
const cam = process.env.TELE_CAM || path.join(process.env.TELE_DIR || path.join(__dirname, '..'), 'test/cam.y4m');
async function ask(route, body) {
  const r = await fetch(origin + '/' + route, body ? { method: 'POST', body: JSON.stringify(body) } : {});
  assert.ok(r.ok, route + ' returned ' + r.status);
  return r.json();
}
function ok(label, condition, value) {
  assert.ok(condition, label + ' ' + JSON.stringify(value));
  console.log('ok   ' + label, value || '');
}
(async () => {
  const browser = await chromium.launch({ args: ['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream',
    '--use-file-for-fake-video-capture=' + cam, '--autoplay-policy=no-user-gesture-required'] });
  try {
    const page = await browser.newPage({permissions: ['camera','microphone'], viewport:{width:1280,height:720}});
    const errors = [];
    page.on('pageerror', e => { errors.push(e.message); console.error(e.message); });
    page.on('console', m => {if (m.type() === 'warning' && /item skipped|act failed|TypeError/.test(m.text())) errors.push(m.text());});
    const iwer = process.env.IWER || path.join(path.dirname(require.resolve('iwer')), '..', 'build', 'iwer.min.js');
    await page.addInitScript(fs.readFileSync(iwer, 'utf8') + ';window.XD=new IWER.XRDevice(IWER.metaQuest3);XD.installRuntime({forceInstall:true});XD.position.set(0,1.5,0);');
    const next = (extra='') => ask('next?who=Walk&stream=1&wait=6'+extra);
    assert.equal((await ask('state')).queued.length,0,'Use an idle rehearsal server with no prior questions queued.');
    const first = next();
    const notice = process.argv.includes('--notice');
    await page.goto(origin + '/?test=1&hf=1&nomic=1&beds=0&company=0' + (notice ? '&glance=1' : ''));
    await page.waitForFunction(() => window.T && T.S.liveWords);
    const whole = process.argv.includes("--whole");
    await page.evaluate(([whole, notice]) => {
      document.getElementById('optGlance').checked=notice;
      document.getElementById('optLive').checked=!whole;
    },[whole, notice]);
    await page.click('#goSkip');
    await page.waitForFunction(() => T.S.started && T.S.mode==='xr');
    const wait = ms => page.waitForTimeout(ms);
    if (notice) {
      const firstView = await first;
      ok('the first settled view is available', firstView.why === 'glance', firstView.settled_s);
      const skip = view => ask('draw?look='+view.look, {skip:true});
      await skip(firstView);
      await page.waitForFunction(()=>!T.S.openGlance);
      await page.evaluate(()=>{T.S.skips=10; XD.quaternion.set(0,Math.SQRT1_2,0,Math.SQRT1_2);});
      const turned = await next();
      ok('a new view gets through even after many skips', turned.why==='glance' && turned.look!==firstView.look);
      await page.evaluate(()=>{T.S.did=[{t:Date.now(),what:'lifted the cup'}];});
      await wait(300);
      ok('hand play waits for the observer to be free', !(await ask('state')).queued.length);
      await skip(turned);
      const play = await next();
      ok('the latest hand action survives the wait', play.hands_did?.includes('lifted the cup'));
      await skip(play);
      await page.waitForFunction(()=>!T.S.openGlance);
      await page.evaluate(()=>{T.S.lastGlanceAt=T.S.lastLookAt=-999;});
      await wait(1000);
      ok('time alone does not keep sending an unchanged room', !(await ask('state')).queued.length);
      // A queued aside may still be synthesizing when the wearer starts
      // asking something. It no longer reflects what the agent has heard.
      const stale = await page.evaluate(async id=>{
        let ready;
        const old = T.S.voiceEl;
        const pending = T.playAudio(new Promise(r=>{ready=r;}), id);
        await T.hfUtter('Which one is it?');
        ready('sounds/a-bells.mp3');
        await pending;
        return T.S.voiceEl !== old;
      },play.look);
      ok('an aside overtaken by speech never starts playing', !stale);
      const question = await next();
      ok('the question still reaches the agent', question.said==='Which one is it?');
      ok('no page errors', !errors.length, errors);
      return;
    }
    const words = (s, final) => page.evaluate(([s,final]) => { T.hfWords(s,final); return T.WS.q; }, [s,final]);
    await wait(800);
    const sentence = 'Draw a flower and a butterfly, only the butterfly comes along';
    let root, last;
    if (whole) {
      await page.evaluate(s=>T.hfUtter(s),sentence);
      root = last = await first;
      ok('one complete utterance without recognition',root.live && !root.stream && root.said===sentence,root.look);
    } else {
      await words('Draw a flower and', false);
      root = await first;
      ok('the normal hands-free link accepts unfinished words', root.so_far, root.look);
      await words(sentence, true);
      await page.evaluate(id=>T.handle({look:id, phrase:id, skip:true, so_far:true}),root.look);
      ok('a late skip of unfinished words leaves the whole question open',await page.evaluate(id=>T.S.waitingFor===id,root.look));
      last = await next('&follow='+root.look);
      ok('the new picture completed one request', last.final && last.continues===root.look, last.look);
    }
    const draw = d => ask('draw?look='+last.look, d);
    await draw({scene:whole?'watercolor':'butterfly',hold:25,more:true});
    const position = name => page.evaluate(n => {
      for (const g of T.S.groups) for (const b of g.items) if (b.name===n && !b.gone && !g.retired) {
        b.obj.updateWorldMatrix(true,true);
        const c=new THREE.Box3().setFromObject(b.obj).getCenter(new THREE.Vector3());
        const v=c.clone().sub(T.S.headPos);
        return {p:c.toArray(), d:v.length(), ahead:v.normalize().dot(T.S.headDir), follow:b.frame?.follow};
      }
      return null;
    },name);
    await wait(1800);
    const start = await position('flower');
    ok('both came in together', start && (await position('butterfly'))?.follow, start);
    if (whole) {
      const folded = await page.evaluate(()=>{
        const depths=[];
        for (const g of T.S.groups) for(const b of g.items) b.obj.traverse(o=>{
          if (!(o.material?.uniforms?.bladeKind?.value>0)) return;
          o.geometry.computeBoundingBox();
          const box=o.geometry.boundingBox;
          depths.push(box.max.z-box.min.z);
        });
        return depths.filter(d=>Number.isFinite(d)&&d>.001).length;
      });
      ok('the four wings, petals and leaves have real depth', folded>=15,folded);
    }
    const move = async (steps, distance) => {
      for(let i=1;i<=steps;i++) {
        await page.evaluate(d => {XD.position.z-=d;},distance/steps);
        await wait(95);
      }
    };
    const dist = (a,b) => Math.hypot(...a.p.map((x,i)=>x-b.p[i]));
    await move(26,2.8);
    await wait(500);
    const a = await position('butterfly'), b = await position('flower');
    ok('a portable object stays within reach after a walk', a.d<1.2 && a.ahead>.7, a);
    ok('its neighbour stays in the room', dist(start,b)<.015, b);
    const feedback = await draw({keep:true,more:true,act:{name:'butterfly',hold:60}});
    await page.waitForFunction(()=>T.S.groups.some(g=>g.items.some(b=>b.name==='butterfly') && g.end+g.hold+g.born-T.S.now>50), null, {timeout:4000});
    ok('editing the butterfly renews its lifetime', true);
    ok('the answer sees motion since the original phrase',feedback.he_has_moved?.moved_m>.4,feedback.he_has_moved);
    await page.evaluate(() => XD.quaternion.set(0, Math.SQRT1_2, 0, Math.SQRT1_2));
    await wait(1500);
    // The previous walking sample may occupy the two-second camera window.
    await page.waitForFunction(() => T.VW.dir.x < -.9 && !T.VW.busy, null, {timeout:5000});
    const turned = await position('butterfly');
    ok('the portable object comes round the corner', turned.ahead>.65 && turned.d<1.2, turned);
    const view = await next('&follow='+root.look);
    ok('a settled turn gives a fresh view, never a new utterance', view.view && !view.look && Math.abs(view.view_change?.left_deg)>70, view.view_change);
    ok('the agent sees the names of both objects', view.in_room?.length===2,view.in_room);
    ok('motion left the speech queue empty', !(await ask('state')).queued.length);
    await draw({act:{name:'butterfly',follow:false},more:true});
    // The body still bobs and its wings keep beating when pinned.
    // Measure its parent in world space, not the changing bounding box.
    const anchor = () => page.evaluate(() => {
      const item = T.S.groups.flatMap(g=>g.items).find(b=>b.name==='butterfly');
      item.obj.parent.updateWorldMatrix(true,false);
      return item.obj.parent.matrixWorld.toArray();
    });
    await page.waitForFunction(()=>T.S.groups.some(g=>g.items.some(b=>b.name==='butterfly' && b.frame?.follow===false)));
    const parked=await anchor();
    await move(11,1.2); await wait(400);
    ok('the agent can pin it right where it was',(await anchor()).every((v,i)=>Math.abs(parked[i]-v)<.0001));
    await draw({act:{name:'flower',bring:true,follow:true},more:true});
    await wait(500);
    const returned=await position('flower');
    ok('bring a distant drawing back by name',returned.ahead>.8 && returned.d<1.1,returned);
    await draw({erase:'butterfly'});
    await wait(1300);
    ok('a targeted erase keeps its neighbour', !await position('butterfly') && await position('flower'));
    ok('final ink releases the first request',await page.evaluate(()=>!T.S.waitingFor));
    ok('no drawing errors',!errors.length,errors);
    console.log('all passed');
  } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
