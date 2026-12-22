// node tools/instrument.cjs [--later] -> a wand that keeps time: a virtual hand beats it, each stroke plays the next note and moves the player's bow. --later: the wand is
// put up as a plain drawing first and made into an instrument afterwards.
const score = {hold:90, items:[
  { type:'model', name:'wand', at:'near', wield:'right', beat:{parts:[{at:'player',notes:'strings D4+F4 A4 G4 F4'}, 'cello D3 A2 C3 D3']},
    parts:[{kind:'cylinder',size:[.004,.30],pos:[0,.15,0],color:'#fffad4'}, {kind:'sphere',size:.012,pos:[0,.30,0],color:'#ffcb51'}] },
  { type:'model', name:'player', at:'around', distance:1.3, yaw:-12,pitch:2,
    parts:[{kind:'cylinder',size:[.009,.4],name:'bow',pos:[0,.1,0],about:[0,-.1,0],color:'#ffcb51'}],
    animate:[{part:'bow', rot:[0,0,75], with:'wand.beat'}] },
  { type:'model', name:'behind', at:'around', distance:2, yaw:180, parts:[{kind:'sphere',size:.06}] }
]};
const { suite, open, ok, req, draw } = require('./harness.cjs');
suite(async () => {
  const { p, W, look } = await open('&beds=0'), id = await look(); ok('a pinch is a look', !!id);
  const wand = score.items[0], makeLive = {name:'wand', wield:wand.wield, beat:wand.beat};
  const liveLater = process.argv.includes('--later');
  if (liveLater) { delete wand.wield; delete wand.beat; }
  const result = await draw(id, score); ok('the score is taken', result.ok, result.warnings); await W(2900);
  if (liveLater) {
    ok('the wand stands there as a plain drawing', await p.evaluate(() => T.S.groups.flatMap(g => g.items).some(b => b.name === 'wand' && !b.stroke)));
    const change = await draw(id, { keep: true, act: makeLive }); ok('and is then made into an instrument', change.ok, change.warnings); await W(1100);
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
  ok('left and behind are found in the room', test.z > 1.9 && test.x < -.2, [test.x, test.z]);
  ok('a hand held still beats nothing', test.still === 0, test.still);
  ok('each stroke counts once, and the bar comes round again', test.play.map(r => r[0]).join() === '1,2,3,4,5' && test.play.every((r, i) => Math.abs(r[1] - [0, 1 / 3, 2 / 3, 1, 0][i]) < .001), test.play);
  ok('the wand goes with the hand', test.play.every(r => Math.abs(r[2] + .19) < .01), test.play.map(r => r[2]));
  ok('it is hidden with no hand, and the count is kept', test.hidden && test.total === 5, { hidden: test.hidden, total: test.total });
  ok('the watcher is told of the strokes', /5 strokes/.test(test.did), test.did);
  ok('every part sounds its notes, from where the player stands', test.tones.length === 12 && test.pan < 0, { tones: test.tones, pan: test.pan });
  ok('tempo and side are read from the hand', test.tempo > 0 && test.side > .5, { tempo: test.tempo, side: test.side });
  ok('the bow moves with the beat', test.after > test.before + .1, [test.before, test.after]);
  if (id) await req('POST', '/cancel', { look: id });
});
