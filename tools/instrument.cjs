// PORT=8822 node tools/instrument.cjs with Playwright. A virtual hand, real drawing and sound.
const { chromium } = require('playwright');
const path = require('path'), assert = require('node:assert/strict');
const root = 'http://127.0.0.1:' + (process.env.PORT || 8822);
const cam = process.env.TELE_CAM || path.join(__dirname, '../test/cam.y4m');
const ask = async (url, body) => (await fetch(root + url, body && { method:'POST', body:JSON.stringify(body) })).json();
const score = {hold:90, items:[
  { type:'model', name:'wand', at:'near', wield:'right', beat:{parts:[{at:'player',notes:'strings D4+F4 A4 G4 F4'}, 'cello D3 A2 C3 D3']},
    parts:[{kind:'cylinder',size:[.004,.30],pos:[0,.15,0],color:'#fffad4'}, {kind:'sphere',size:.012,pos:[0,.30,0],color:'#ffcb51'}] },
  { type:'model', name:'player', at:'around', distance:1.3, yaw:-12,pitch:2,
    parts:[{kind:'cylinder',size:[.009,.4],name:'bow',pos:[0,.1,0],about:[0,-.1,0],color:'#ffcb51'}],
    animate:[{part:'bow', rot:[0,0,75], with:'wand.beat'}] },
  { type:'model', name:'behind', at:'around', distance:2, yaw:180, parts:[{kind:'sphere',size:.06}] }
]};
(async () => {
  const browser = await chromium.launch({args:['--use-fake-device-for-media-stream','--use-fake-ui-for-media-stream','--use-file-for-fake-video-capture='+cam, '--autoplay-policy=no-user-gesture-required']});
  let look;
  try {
    const p = await browser.newPage({permissions:['camera','microphone'],viewport:{width:1280,height:720}});
    const errs = [];
    p.on('pageerror', e => errs.push(e.message));
    p.on('console', m => { if (m.type() === 'warning' && /drawn|buildItem|roomAt|item|wield/i.test(m.text())) console.log(m.text().slice(0,160)); });
    await p.goto(root+'/?test=1&nomic=1&beds=0');
    await p.click('#goWin');
    await p.waitForTimeout(2200);
    const ready = ask('/next?who=Z&wait=8');
    await p.mouse.click(640,300,{delay:100});
    ({look} = await ready);
    assert(look,'camera');
    const wand = score.items[0], makeLive = {name:'wand', wield:wand.wield, beat:wand.beat};
    const liveLater = process.argv.includes('--later');
    if (liveLater) { delete wand.wield; delete wand.beat; }
    const result = await ask('/draw?look='+look,score);
    assert(result.ok,JSON.stringify(result));
    await p.waitForTimeout(2900);
    if (liveLater) {
      assert(await p.evaluate(()=>T.S.groups.flatMap(g=>g.items).some(b=>b.name==='wand' && !b.stroke)));
      const change=await ask('/draw?look='+look,{keep:true, act:makeLive});
      assert(change.ok,JSON.stringify(change));
      await p.waitForTimeout(1100);
    }
    const test = await p.evaluate(async () => {
      const s=T.S, V=T.THREE.Vector3, items=s.groups.flatMap(g => g.items);
      const get=nm=>items.find(b=>b.name===nm);
      const w=get('wand'), a=get('player'), back=get('behind');
      if (!w || !a || !back) throw Error('missing models '+items.map(b=>b.name));
      const z=back.obj.position.z, x=a.obj.position.x;
      const hand={hand:'right',tip:new V(.08,0,-.45)};
      s.rays=new Map([['h',hand]]);
      const frame=async y=>{hand.tip.y=y;await new Promise(requestAnimationFrame);};
      const play=[], tones=[], pans=[];
      const pan = AudioContext.prototype.createStereoPanner;
      AudioContext.prototype.createStereoPanner = function(){const node=pan.call(this);pans.push(node);return node;};
      const start=AudioBufferSourceNode.prototype.start;
      AudioBufferSourceNode.prototype.start=function(...args){
        const sample=Object.keys(T.SND.buf).find(k=>T.SND.buf[k]===this.buffer);
        if (sample && sample.startsWith('i-')) tones.push(sample);
        return start.apply(this,args);
      };
      const bow=()=>a.obj.children[0].children[0].rotation.z;
      for(let i=0;i<20;i++) await frame(-.05+Math.sin(i)*.004);
      const still=w.stroke.n, before=bow();
      let after;
      for(let j=0;j<5;j++){
        for(let i=1;i<=7;i++) await frame(-.05-.02*i);
        if (!j && w.stroke.n) throw Error("early beat");
        for(let i=0;i<10;i++) await frame(-.19);
        if(!j) after=bow();
        play.push([w.stroke.n,w.stroke.step,+w.obj.position.y.toFixed(2)]);
        for(let i=1;i<=7;i++) await frame(-.19+.02*i);
      }
      s.rays.clear(); await frame(-.05); await frame(-.05);
      const hidden=!w.obj.visible;
      s.rays.set('h',hand); await frame(-.26); await frame(-.26);
      return {z,x,still,play,tones,pan:pans[0]?.pan.value,tempo:w.stroke.tempo,side:w.stroke.side,hidden,total:w.stroke.n,did:s.did?.at(-1)?.what,before,after};
    });
    console.log(JSON.stringify(test).slice(0,780));
    assert(test.z>1.9 && test.x<-.2,'left and behind in the room');
    assert.equal(test.still,0);
    assert.deepEqual(test.play.map(r=>r[0]),[1,2,3,4,5]);
    assert.deepEqual(test.play.map(r=>r[1]),[0,1/3,2/3,1,0]);
    assert(test.play.every(r=>Math.abs(r[2]+.19)<.01));
    assert(test.hidden && test.total===5);
    assert.match(test.did,/5 strokes/);
    assert.equal(test.tones.length,12);
    assert(test.pan<0 && test.tempo>0 && test.side>.5);
    assert(test.after>test.before+.1);
    assert.deepEqual(errs,[]);
    console.log('all passed');
  } finally {
    await browser.close();
    if (look) await ask('/cancel',{look});
  }
})().catch(e=>{ console.error(e); process.exitCode=1; });
