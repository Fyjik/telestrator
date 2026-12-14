// props.js - ready-made things for a model, so a watcher can show the object it is talking about in one line.
// Each is a function of its height H (metres) returning ordinary model parts (see partLight in index.html): it stands on y 0, is H tall and is centred on x and z.
// A part with no colour of its own takes the prop's "color". Add a new one by adding a function here; nothing else needs to change.
(function () {
  const vc = (r, cx, cy, n, z) => { const a = []; for (let i = 0; i < (n || 28); i++) { const t = i / (n || 28) * Math.PI * 2; a.push([cx + Math.cos(t) * r, cy + Math.sin(t) * r, z || 0]); } return a; };   // a circle standing upright, facing him
  const hc = (r, y, n) => { const a = []; for (let i = 0; i < (n || 28); i++) { const t = i / (n || 28) * Math.PI * 2; a.push([Math.cos(t) * r, y, Math.sin(t) * r]); } return a; };                 // a circle lying flat
  const ell = (rx, ry, cy, tilt, turn, n) => { const a = [], ct = Math.cos(tilt), st = Math.sin(tilt), cu = Math.cos(turn), su = Math.sin(turn); for (let i = 0; i < (n || 36); i++) { const t = i / (n || 36) * Math.PI * 2, x = Math.cos(t) * rx, z = Math.sin(t) * ry, y = z * st, z2 = z * ct; a.push([x * cu - z2 * su, cy + y, x * su + z2 * cu]); } return a; };
  // Each wing is a pair of curved membranes with a small phase lag.
  // The long axis of each blade starts at its attachment to the body.
  function paintedWings(H,p) {
    const ink='#332441', f=p.finish, dur=typeof p.flap==='number'?p.flap:.53;
    const parts=[];
    for(const side of [-1,1]){
      const wing=(upper)=>({
        kind:'petal',profile:'wing',finish:f,solid:true,
        size:upper?[.91*H,.56*H]:[.59*H,.51*H],
        curl:upper ? .12:-.06,cup:.13,ruffle:upper ? .023:.047,
        seed:upper?1.5+.02*side:3.1+.06*side,
        color:upper?p.color||'#008083':p.shade||'#434497', tint:p.tint||'#72e0ee',
        rot:[0,0,-side*(upper?54:110)],pos:[0,(upper ? .51:.49)*H,0],
        ...(!upper&&p.flap?{swing:[0,side*8,0],dur,phase:.24}:{})
      });
      parts.push({kind:'group',name:side<0?'left':'right',rot:[0,-side*25,0],
        ...(p.flap?{swing:[0,-side*38,0],dur}:{}),parts:[wing(false),wing(true)]});
      parts.push({kind:'path',pts:[[0,.66*H,0],[side*.055*H,.79*H,.08*H],[side*.158*H,.91*H,.1*H]],
        color:ink,thick:.008*H,solid:true,finish:f});
    }
    for(const [y,r,h] of [[.32,.032,.21],[.55,.053,.124],[.69,.047,.046]])
      parts.push({kind:'sphere',size:[r*H,h*H,r*H],pos:[0,y*H,0],color:ink,tint:'#835041',finish:f});
    return parts;
  }
  // A little asymmetry in the corolla, the veins and the angle of each petal.
  function wildflower(H,p) {
    const finish=p.finish||'watercolor', green='#236b62', light='#a1b658';
    const head=[], parts=[{kind:'path',solid:true,finish,color:green,tint:light,thick:.009*H,
      pts:[[0,0,0],[-.04*H,.28*H,.076*H],[-.03*H,.44*H,.09*H],[.039*H,.64*H,.055*H],[0,.88*H,0]]}];
    for(const [i,x,y,z,r] of [[1,-.04,.28,.076,-58],[2,-.03,.44,.09,57],[3,.039,.64,.055,-34]]){
      parts.push({kind:'petal',profile:'leaf',finish,solid:true,seed:i,rot:[21-i*13,i*23,r],
        size:[(.48-.075*i)*H,.115*H],curl:i===1?-.44:.29,pos:[x*H,y*H,z*H],color:green,tint:light});
    }
    for(let i=0;i<8;i++) head.push({
      kind:'group',rot:[0,0,i*137.508],parts:[{
        kind:'petal',finish,solid:true,seed:2.18*i,
        size:[H*(.318-.014*i+.022*Math.sin(i*6.8)),H*(.265+.033*Math.cos(i*4))],
        rot:[3+i*4.7,17*Math.sin(i*8),0],cup:.16,curl:.19*Math.sin(i*3.7)+.06,ruffle:.07,
        color:p.color||'#bd1b46',tint:p.tint||'#ff9378'}]});
    head.push({kind:'sphere',size:[.076*H,.076*H,.05*H],pos:[0,0,.056*H],color:'#692b43',finish});
    for(let i=0;i<15;i++){
      const a=i*2.4, r=Math.sqrt(i)*.018;
      head.push({kind:'sphere',size:[.012*H,.013*H,.022*H],pos:[r*H*Math.cos(a),r*H*Math.sin(a),(.119-.45*r)*H],
        color:i%3?'#ffce55':'#ff9d18',finish});
    }
    parts.push({kind:'group',name:'bloom',pos:[0,.88*H,0],rot:[-19,18,-7],parts:head});
    return parts;
  }
  const P = {
    wildflower,
    bulb: H => [
      { kind: 'lathe', profile: [[.13 * H, .3 * H], [.2 * H, .38 * H], [.33 * H, .58 * H], [.36 * H, .74 * H], [.3 * H, .9 * H], [.16 * H, .985 * H], [.002, H]], rings: 5, ribs: 6, color: 'cream' },
      { kind: 'lathe', profile: [[.11 * H, 0], [.13 * H, .04 * H], [.13 * H, .3 * H]], rings: 5, ribs: 4, smooth: false, color: '#b9c0c8' },
      { kind: 'path', name: 'filament', pts: [[-.05 * H, .3 * H, 0], [-.08 * H, .58 * H, 0], [-.04 * H, .66 * H, 0], [0, .58 * H, 0], [.04 * H, .66 * H, 0], [.08 * H, .58 * H, 0], [.05 * H, .3 * H, 0]], color: 'orange' }],
    lamp: H => [
      { kind: 'lathe', profile: [[.2 * H, 0], [.2 * H, .03 * H], [.03 * H, .06 * H]], rings: 3, ribs: 6, smooth: false, color: '#b9c0c8' },
      { kind: 'path', pts: [[0, .05 * H, 0], [0, .62 * H, 0]], color: '#b9c0c8' },
      { kind: 'lathe', profile: [[.3 * H, .56 * H], [.17 * H, H]], rings: 2, ribs: 8, smooth: false, color: 'cream' },
      { kind: 'sphere', size: .06 * H, pos: [0, .7 * H, 0], color: 'orange' }],
    candle: H => [
      { kind: 'cylinder', size: [.1 * H, .7 * H], pos: [0, .35 * H, 0], color: 'cream' },
      { kind: 'path', pts: [[0, .7 * H, 0], [.005 * H, .78 * H, 0]], color: '#b9c0c8' },
      { kind: 'lathe', profile: [[.002, .74 * H], [.06 * H, .8 * H], [.07 * H, .86 * H], [.03 * H, .95 * H], [.002, H]], rings: 3, ribs: 4, color: 'orange' }],
    plug: H => [
      { kind: 'box', size: [.62 * H, .5 * H, .34 * H], pos: [0, .25 * H, 0], color: 'cream' },
      { kind: 'box', size: [.03 * H, .5 * H, .16 * H], pos: [-.17 * H, .75 * H, 0], color: '#b9c0c8' },
      { kind: 'box', size: [.03 * H, .5 * H, .2 * H], pos: [.17 * H, .75 * H, 0], color: '#b9c0c8' },
      { kind: 'path', pts: [[0, 0, 0], [0, -.2 * H, 0], [.1 * H, -.42 * H, 0], [.4 * H, -.5 * H, 0]], color: 'cream' }],
    socket: H => [
      { kind: 'box', size: [.6 * H, H, .03 * H], pos: [0, .5 * H, 0], color: 'cream' },
      ...[.72, .28].flatMap(y => [
        { kind: 'box', size: [.025 * H, .11 * H, .01 * H], pos: [-.09 * H, y * H, .02 * H], color: 'orange' },
        { kind: 'box', size: [.025 * H, .15 * H, .01 * H], pos: [.09 * H, y * H, .02 * H], color: 'blue' },
        { kind: 'path', closed: true, pts: vc(.035 * H, 0, (y - .13) * H, 12, .02 * H), color: 'green' }])],
    battery: H => [
      { kind: 'cylinder', size: [.22 * H, .88 * H], pos: [0, .44 * H, 0], color: 'cream' },
      { kind: 'cylinder', size: [.08 * H, .12 * H], pos: [0, .94 * H, 0], color: '#b9c0c8' },
      { kind: 'path', pts: [[-.08 * H, .7 * H, .23 * H], [.08 * H, .7 * H, .23 * H]], smooth: false, color: 'orange' },
      { kind: 'path', pts: [[0, .62 * H, .23 * H], [0, .78 * H, .23 * H]], smooth: false, color: 'orange' },
      { kind: 'path', pts: [[-.08 * H, .16 * H, .23 * H], [.08 * H, .16 * H, .23 * H]], smooth: false, color: 'blue' }],
    magnet: H => [
      { kind: 'path', pts: [[-.3 * H, .62 * H, 0], [-.3 * H, .32 * H, 0], [-.2 * H, .09 * H, 0], [0, 0, 0], [.2 * H, .09 * H, 0], [.3 * H, .32 * H, 0], [.3 * H, .62 * H, 0]], thickK: 2.6, color: '#b9c0c8' },
      { kind: 'path', pts: [[-.3 * H, .62 * H, 0], [-.3 * H, H, 0]], smooth: false, thickK: 2.6, color: 'red' },
      { kind: 'path', pts: [[.3 * H, .62 * H, 0], [.3 * H, H, 0]], smooth: false, thickK: 2.6, color: 'blue' }],
    gear: (H, p) => { const n = Math.max(6, Math.min(20, Math.round(+p.teeth || 10))), R = .5 * H, pts = []; for (let i = 0; i < n * 4; i++) { const r = i % 4 < 2 ? R : R * .8, t = (i - .5) / (n * 4) * Math.PI * 2; pts.push([Math.cos(t) * r, .5 * H + Math.sin(t) * r, 0]); }
      return [{ kind: 'path', closed: true, smooth: false, pts }, { kind: 'path', closed: true, pts: vc(.14 * H, 0, .5 * H, 16) }]; },
    wheel: (H, p) => { const n = Math.max(3, Math.min(12, Math.round(+p.spokes || 6))), out = [{ kind: 'path', closed: true, pts: vc(.5 * H, 0, .5 * H, 40), thickK: 1.8 }, { kind: 'path', closed: true, pts: vc(.08 * H, 0, .5 * H, 12) }];
      for (let i = 0; i < n; i++) { const t = i / n * Math.PI * 2; out.push({ kind: 'path', smooth: false, pts: [[Math.cos(t) * .08 * H, .5 * H + Math.sin(t) * .08 * H, 0], [Math.cos(t) * .5 * H, .5 * H + Math.sin(t) * .5 * H, 0]] }); } return out; },
    fan: (H, p) => { const n = Math.max(2, Math.min(6, Math.round(+p.blades || 3))), out = [{ kind: 'path', closed: true, pts: vc(.07 * H, 0, .5 * H, 12) }];
      for (let i = 0; i < n; i++) { const t = i / n * Math.PI * 2, c = Math.cos(t), s = Math.sin(t), q = (r, w) => [c * r - s * w, .5 * H + s * r + c * w, 0]; out.push({ kind: 'path', closed: true, pts: [q(.07 * H, 0), q(.2 * H, .1 * H), q(.42 * H, .12 * H), q(.5 * H, .02 * H), q(.42 * H, -.06 * H), q(.2 * H, -.04 * H)] }); } return out; },
    person: H => [
      { kind: 'sphere', size: .085 * H, pos: [0, .9 * H, 0] },
      { kind: 'path', smooth: false, pts: [[0, .81 * H, 0], [0, .45 * H, 0]] },
      { kind: 'path', smooth: false, pts: [[-.2 * H, .52 * H, 0], [0, .74 * H, 0], [.2 * H, .52 * H, 0]] },
      { kind: 'path', smooth: false, pts: [[-.13 * H, 0, 0], [0, .45 * H, 0], [.13 * H, 0, 0]] }],
    house: H => [
      { kind: 'box', size: [.9 * H, .58 * H, .7 * H], pos: [0, .29 * H, 0] },
      ...[-.35, .35].map(z => ({ kind: 'path', smooth: false, pts: [[-.45 * H, .58 * H, z * H], [0, H, z * H], [.45 * H, .58 * H, z * H]] })),
      { kind: 'path', smooth: false, pts: [[0, H, -.35 * H], [0, H, .35 * H]] },
      { kind: 'path', smooth: false, pts: [[-.08 * H, 0, .351 * H], [-.08 * H, .3 * H, .351 * H], [.08 * H, .3 * H, .351 * H], [.08 * H, 0, .351 * H]], color: 'orange' }],
    tree: H => [
      { kind: 'path', smooth: false, pts: [[0, 0, 0], [0, .42 * H, 0]], thickK: 2.4, color: '#c9a070' },
      { kind: 'lathe', profile: [[.002, .32 * H], [.27 * H, .46 * H], [.33 * H, .66 * H], [.22 * H, .88 * H], [.002, H]], rings: 4, ribs: 6, color: 'green' }],
    cloud: H => [
      { kind: 'sphere', size: .42 * H, pos: [-.45 * H, .42 * H, 0], color: 'white' },
      { kind: 'sphere', size: .5 * H, pos: [.05 * H, .5 * H, 0], color: 'white' },
      { kind: 'sphere', size: .36 * H, pos: [.55 * H, .38 * H, 0], color: 'white' }],
    drop: H => [{ kind: 'lathe', profile: [[.002, 0], [.24 * H, .1 * H], [.32 * H, .3 * H], [.2 * H, .62 * H], [.002, H]], rings: 4, ribs: 6, color: 'blue' }],
    flame: H => [
      { kind: 'lathe', profile: [[.002, 0], [.2 * H, .1 * H], [.27 * H, .3 * H], [.14 * H, .66 * H], [.002, H]], rings: 4, ribs: 6, color: 'orange' },
      { kind: 'lathe', profile: [[.002, .04 * H], [.1 * H, .1 * H], [.12 * H, .22 * H], [.05 * H, .42 * H], [.002, .56 * H]], rings: 3, ribs: 4, color: 'cream' }],
    sun: H => { const out = [{ kind: 'sphere', size: .26 * H, pos: [0, .5 * H, 0], color: 'orange' }]; for (let i = 0; i < 10; i++) { const t = i / 10 * Math.PI * 2; out.push({ kind: 'path', smooth: false, pts: [[Math.cos(t) * .33 * H, .5 * H + Math.sin(t) * .33 * H, 0], [Math.cos(t) * .5 * H, .5 * H + Math.sin(t) * .5 * H, 0]], color: 'cream' }); } return out; },
    atom: H => [
      { kind: 'sphere', size: .07 * H, pos: [0, .5 * H, 0], color: 'orange' },
      ...[[0, 0], [1.05, .4], [-1.05, 2.2]].map(([tilt, turn], i) => ({ kind: 'path', closed: true, pts: ell(.5 * H, .5 * H, .5 * H, tilt, turn), flow: .5 * H * (2.2 + i * .5), beads: 1, flowColor: 'blue', ghost: true }))],
    speaker: H => [   /* a driver facing him (its mouth toward +z), as a speaker does: magnet at the back, coil, cone. The cone pumps along z */
      { kind: 'cylinder', name: 'magnet', size: [.26 * H, .2 * H], pos: [0, .5 * H, -.4 * H], rot: [90, 0, 0], color: '#b9c0c8' },
      { kind: 'spring', name: 'coil', size: [.13 * H, .2 * H], coils: 7, pos: [0, .5 * H, -.2 * H], rot: [90, 0, 0], color: 'orange' },
      { kind: 'lathe', name: 'cone', profile: [[.14 * H, .38 * H], [.3 * H, .6 * H], [.5 * H, H]], smooth: false, ribs: 12, rings: 4, pos: [0, .5 * H, -.5 * H], rot: [90, 0, 0] }],
    lens: H => [{ kind: 'lathe', profile: [[.002, -.09 * H], [.25 * H, -.07 * H], [.42 * H, -.035 * H], [.5 * H, 0], [.42 * H, .035 * H], [.25 * H, .07 * H], [.002, .09 * H]], rings: 5, ribs: 6, rot: [90, 0, 0], pos: [0, .5 * H, 0], color: 'blue' }],
    cup: H => [
      { kind: 'lathe', profile: [[.3 * H, 0], [.34 * H, .03 * H], [.4 * H, H]], smooth: false, rings: 3, ribs: 8 },
      { kind: 'path', pts: [[.38 * H, .78 * H, 0], [.62 * H, .74 * H, 0], [.64 * H, .4 * H, 0], [.36 * H, .26 * H, 0]] }],
    bottle: H => [{ kind: 'lathe', profile: [[.17 * H, 0], [.19 * H, .03 * H], [.19 * H, .52 * H], [.12 * H, .68 * H], [.065 * H, .76 * H], [.065 * H, .96 * H], [.08 * H, H]], rings: 7, ribs: 6 }],
    piston: H => [
      { kind: 'cylinder', name: 'barrel', size: [.3 * H, H], pos: [0, .5 * H, 0], ghost: true },
      { kind: 'cylinder', name: 'head', size: [.27 * H, .16 * H], pos: [0, .55 * H, 0], color: 'orange' },
      { kind: 'path', name: 'rod', smooth: false, pts: [[0, .47 * H, 0], [0, .05 * H, 0]], thickK: 2, color: '#b9c0c8' }],
    thermometer: H => [
      { kind: 'capsule', size: [.06 * H, .76 * H], pos: [0, .56 * H, 0], color: 'cream' },
      { kind: 'sphere', size: .11 * H, pos: [0, .11 * H, 0], color: 'red' },
      { kind: 'path', smooth: false, pts: [[0, .2 * H, 0], [0, .6 * H, 0]], thickK: 2.2, color: 'red' }],
    bell: H => [
      { kind: 'lathe', profile: [[.5 * H, 0], [.42 * H, .08 * H], [.3 * H, .3 * H], [.24 * H, .62 * H], [.14 * H, .84 * H], [.002, .9 * H]], rings: 5, ribs: 6, color: 'orange' },
      { kind: 'sphere', size: .06 * H, pos: [0, .05 * H, 0], color: 'cream' },
      { kind: 'path', closed: true, pts: vc(.06 * H, 0, .95 * H, 10), color: 'orange' }],
    rocket: H => [
      { kind: 'lathe', profile: [[.1 * H, .16 * H], [.15 * H, .3 * H], [.15 * H, .7 * H], [.09 * H, .9 * H], [.002, H]], rings: 5, ribs: 6, color: 'cream' },
      ...[0, 2.094, 4.189].map(t => ({ kind: 'path', closed: true, smooth: false, pts: [[Math.cos(t) * .14 * H, .4 * H, Math.sin(t) * .14 * H], [Math.cos(t) * .3 * H, .12 * H, Math.sin(t) * .3 * H], [Math.cos(t) * .12 * H, .18 * H, Math.sin(t) * .12 * H]], color: 'red' })),
      { kind: 'lathe', name: 'jet', profile: [[.08 * H, .15 * H], [.06 * H, .07 * H], [.002, 0]], rings: 2, ribs: 4, color: 'orange' }],
    eye: H => [
      { kind: 'sphere', size: .5 * H, pos: [0, .5 * H, 0], color: 'cream' },
      { kind: 'path', closed: true, pts: vc(.22 * H, 0, .5 * H, 24, .45 * H), color: 'blue' },
      { kind: 'path', closed: true, pts: vc(.09 * H, 0, .5 * H, 14, .49 * H), color: 'white' }],
    car: H => [
      { kind: 'path', closed: true, pts: [[-1.2 * H, .22 * H, 0], [-1.2 * H, .5 * H, 0], [-.7 * H, .56 * H, 0], [-.4 * H, H, 0], [.45 * H, H, 0], [.8 * H, .58 * H, 0], [1.2 * H, .5 * H, 0], [1.2 * H, .22 * H, 0]], smooth: false },
      { kind: 'path', closed: true, pts: vc(.22 * H, -.7 * H, .22 * H, 20), color: 'cream' },
      { kind: 'path', closed: true, pts: vc(.22 * H, .7 * H, .22 * H, 20), color: 'cream' }],
    plane: H => [
      { kind: 'path', closed: true, smooth: false, pts: [[0, .5 * H, -H], [-.8 * H, .5 * H, H], [0, .42 * H, .7 * H], [.8 * H, .5 * H, H]] },
      { kind: 'path', smooth: false, pts: [[0, .5 * H, -H], [0, .42 * H, .7 * H], [0, .2 * H, H]] }],
    boat: H => [
      { kind: 'path', closed: true, pts: [[-.8 * H, .22 * H, 0], [-.55 * H, 0, 0], [.55 * H, 0, 0], [.9 * H, .24 * H, 0]], smooth: false },
      { kind: 'path', smooth: false, pts: [[0, .1 * H, 0], [0, H, 0]], color: '#c9a070' },
      { kind: 'path', closed: true, smooth: false, pts: [[.04 * H, .96 * H, 0], [.04 * H, .3 * H, 0], [.62 * H, .3 * H, 0]], color: 'cream' }],
    fish: H => [
      { kind: 'path', closed: true, pts: [[-.9 * H, .5 * H, 0], [-.4 * H, .92 * H, 0], [.3 * H, .8 * H, 0], [.7 * H, .5 * H, 0], [.3 * H, .2 * H, 0], [-.4 * H, .08 * H, 0]] },
      { kind: 'path', closed: true, smooth: false, pts: [[.7 * H, .5 * H, 0], [1.1 * H, .85 * H, 0], [1.1 * H, .15 * H, 0]] },
      { kind: 'sphere', size: .04 * H, pos: [-.55 * H, .6 * H, 0], color: 'white' }],
    lantern: H => [
      { kind: 'lathe', profile: [[.2 * H, .08 * H], [.42 * H, .3 * H], [.46 * H, .52 * H], [.4 * H, .76 * H], [.2 * H, .92 * H]], rings: 5, ribs: 8, color: 'orange' },
      { kind: 'lathe', profile: [[.2 * H, .92 * H], [.2 * H, H]], smooth: false, rings: 2, ribs: 4, color: 'red' },
      { kind: 'lathe', profile: [[.2 * H, 0], [.2 * H, .08 * H]], smooth: false, rings: 2, ribs: 4, color: 'red' },
      { kind: 'sphere', size: .07 * H, pos: [0, .45 * H, 0], color: 'cream' }],
    jellyfish: H => [
      { kind: 'lathe', profile: [[.45 * H, .6 * H], [.42 * H, .78 * H], [.28 * H, .93 * H], [.002, H]], rings: 3, ribs: 8, color: 'pink' },
      ...[-.3, -.1, .1, .3].map((x, i) => ({ kind: 'path', pts: [[x * H, .6 * H, 0], [(x + .06) * H, .42 * H, .03 * H], [(x - .05) * H, .24 * H, -.03 * H], [(x + .04) * H, (.02 + .05 * (i % 2)) * H, 0]], color: 'purple' }))],
    kite: H => [
      { kind: 'path', closed: true, smooth: false, pts: [[0, H, 0], [.32 * H, .62 * H, 0], [0, .2 * H, 0], [-.32 * H, .62 * H, 0]], color: 'pink' },
      { kind: 'path', smooth: false, pts: [[0, H, 0], [0, .2 * H, 0]], color: 'cream' }, { kind: 'path', smooth: false, pts: [[-.32 * H, .62 * H, 0], [.32 * H, .62 * H, 0]], color: 'cream' },
      { kind: 'path', pts: [[0, .2 * H, 0], [.1 * H, .1 * H, .05 * H], [-.06 * H, 0, .1 * H], [.08 * H, -.14 * H, .16 * H], [-.04 * H, -.3 * H, .22 * H]], color: 'cream' }],
    // The same two hinges work in light or in layered colour. Keep the
    // "left" and "right" part names so earlier animations still fit.
    butterfly: (H, p = {}) => {
      if (['watercolor','impressionist'].includes(p.finish)) return paintedWings(H,p);
      const ink = '#17243e', pigment = p.color || '#3bd7dc', gold = '#ffbb63';
      const parts = [], filled = p.solid || p.finish;
      const line = (pts, color, weight, closed = false) => ({
        kind: 'path', pts: pts.map(xyz => xyz.map(v => v*H)), color, closed, thick: weight*H
      });
      const upper = [[.018,.51],[.22,.79],[.62,.99],[.76,.96],[.71,.69],[.56,.51],[.22,.43]];
      const lower = [[.02,.5],[.23,.56],[.54,.45],[.52,.25],[.42,.14],[.34,.13],[.28,.04],[.18,.13],[.09,.28]];
      for (const side of [-1,1]) {
        const wing = [];
        for (const [i, shape] of [lower,upper].entries()) {
          const outline = shape.map(([x,y]) => [side*x,y]);
          if (filled) {
            const patch = (pts, z, color) => ({kind:'relief', pts:pts.map(([x,y])=>[x*H,y*H]),
              depth:.016*H, bevel:0, pos:[0,0,z*H], color, finish:'clean'});
            wing.push(patch(outline, .04*i, ink));
            wing.push(patch(outline.map(([x,y])=>[.84*x+.035*side, .84*y+(i ? .104 : .054)]), .04*i+.016, i ? pigment : '#3069ad'));
          } else wing.push(line(outline.map(([x,y])=>[x,y,.02*i]), p.color || gold, .014, true));
        }
        for (const [x,y] of [[.64,.94],[.68,.73],[.5,.55],[.42,.22],[.25,.17]]) {
          const z = y > .5 ? .068 : .026;
          wing.push(line([[side*.027,.48,z],[side*x*.54,(y+.53)/2,z],[side*x,y,z]], filled ? ink : 'cream', .006));
        }
        for (const [x,y,r] of [[.68,.90,.037],[.69,.81,.019],[.61,.64,.023],[.36,.27,.073],[.21,.19,.025]]) {
          wing.push({kind:'sphere', solid:true, finish:'clean', pos:[side*x*H,y*H,(y > .5 ? .067 : .028)*H],
                     size:[r*H,r*H,.011*H],color:y<.4?gold:'#fff3c9'});
        }
        parts.push({kind:'group',name:side<0?'left':'right',about:[0,.5*H,0],parts:wing,
          ...(p.flap ? {swing:[0,-side*46,0],dur:typeof p.flap==='number'?p.flap:.54} : {})});
        parts.push(line([[0,.69,.083],[side*.042,.817,.086],[side*.125,.86,.087]],gold,.011));
      }
      parts.push({kind:'sphere',solid:true,finish:'clean',size:[.036*H,.248*H,.036*H],pos:[0,.46*H,.07*H],color:filled?ink:'cream'});
      parts.push({kind:'sphere',solid:true,finish:'clean',size:.049*H,pos:[0,.706*H,.07*H],color:gold});
      return parts;
    },
    star: H => { const pts = []; for (let i = 0; i < 10; i++) { const r = i % 2 ? .2 * H : .5 * H, t = Math.PI / 2 + i / 10 * Math.PI * 2; pts.push([Math.cos(t) * r, .5 * H + Math.sin(t) * r, 0]); } return [{ kind: 'path', closed: true, smooth: false, pts, color: 'cream' }]; },
    saturn: H => [
      { kind: 'sphere', size: .3 * H, pos: [0, .5 * H, 0], color: 'orange' },
      { kind: 'path', closed: true, pts: ell(.5 * H, .5 * H, .5 * H, .35, 0), color: 'cream' }, { kind: 'path', closed: true, pts: ell(.42 * H, .42 * H, .5 * H, .35, 0), color: 'cream', ghost: true }],
    top: H => [
      { kind: 'lathe', profile: [[.002, 0], [.08 * H, .2 * H], [.42 * H, .55 * H], [.42 * H, .62 * H], [.1 * H, .72 * H], [.04 * H, H]], smooth: false, rings: 5, ribs: 6, color: 'pink' }],
    football: H => { const W = .58 * H, R = W / 2, pr = []; for (let i = 0; i <= 12; i++) { const t = i / 12; pr.push([Math.max(.0006, R * Math.pow(Math.sin(Math.PI * t), .8)), (t - .5) * H]); }   /* a pointed ball lying on its side, H long: laces on top, a stripe near each end */
      const st = x => ({ kind: 'path', pts: [[x, 2 * R + .004 * H, -.028 * H], [x, 2 * R + .004 * H, .028 * H]], color: 'cream', thick: .012 * H });
      return [{ kind: 'lathe', profile: pr, rings: 5, ribs: 6, rot: [0, 0, 90], pos: [0, R, 0], color: '#d9965a' },
        { kind: 'path', pts: [[-.17 * H, 2 * R + .004 * H, 0], [.17 * H, 2 * R + .004 * H, 0]], color: 'cream', thick: .014 * H }, st(-.12 * H), st(-.04 * H), st(.04 * H), st(.12 * H),
        { kind: 'path', closed: true, pts: Array.from({ length: 22 }, (_, i) => { const a = i / 22 * Math.PI * 2, r = R * Math.pow(Math.sin(Math.PI * .18), .8); return [-.32 * H, R + Math.cos(a) * r, Math.sin(a) * r]; }), color: 'cream' },
        { kind: 'path', closed: true, pts: Array.from({ length: 22 }, (_, i) => { const a = i / 22 * Math.PI * 2, r = R * Math.pow(Math.sin(Math.PI * .18), .8); return [.32 * H, R + Math.cos(a) * r, Math.sin(a) * r]; }), color: 'cream' }]; },
    ball: H => { const R = H / 2, seam = []; for (let i = 0; i <= 60; i++) { const t = i / 60 * Math.PI * 2, a = .42, x = Math.cos(t) * Math.cos(a * Math.cos(2 * t)), z = Math.sin(t) * Math.cos(a * Math.cos(2 * t)), y = Math.sin(a * Math.cos(2 * t)) * 1.9; const n = Math.hypot(x, y, z); seam.push([x / n * R * 1.01, R + y / n * R * 1.01, z / n * R * 1.01]); }   /* a round ball with the one winding seam of a tennis ball or a baseball */
      return [{ kind: 'sphere', size: R, pos: [0, R, 0], color: '#e9f27a' }, { kind: 'path', pts: seam, color: 'cream' }]; },
    hourglass: H => [
      { kind: 'lathe', profile: [[.3 * H, 0], [.3 * H, .08 * H], [.26 * H, .2 * H], [.04 * H, .5 * H], [.26 * H, .8 * H], [.3 * H, .92 * H], [.3 * H, H]], rings: 7, ribs: 6, color: 'cream' },
      { kind: 'path', pts: [[0, .5 * H, 0], [0, .12 * H, 0]], smooth: false, flow: .12 * H * 4, beads: 3, flowColor: 'orange', ghost: true }],
  };
  // ---- toys: solid figures coloured in crayon with an inked edge, to stand in the room and be walked round. Each faces +z (toward him), stands on y 0 and is H tall.
  // Options come from the part itself: "pose" (stand, walk, wave, cheer, sit, fly), and colours ("color", "top", "legs", "hair", "skin"). Limbs carry names (bear.armR, cat.tail, dino.jaw) and rock by themselves.
  const num2 = (v, d) => (typeof v === 'number' && isFinite(v) ? v : d);
  const S = (size, pos, color, more) => ({ kind: 'sphere', solid: true, size, pos, color, ...(more || {}) });
  const C = (r, len, pos, color, more) => ({ kind: 'capsule', solid: true, size: [r, len], pos, color, ...(more || {}) });
  let MOOD = null;   /* "mood" on a figure, or on eyes and a smile: happy (as drawn), sad, surprised, sleepy, laugh */
  const lid = (x, y, z, r, up) => ({ kind: 'path', solid: true, pts: [[x - r, y, z + r * .3], [x, y + (up ? r * .55 : -r * .45), z + r * .75], [x + r, y, z + r * .3]], thick: r * .26, color: '#5a6cff', outline: false });
  const eyes = (x, y, z, r) => { const m = MOOD; if (m === 'sleepy' || m === 'asleep' || m === 'laugh') return [lid(-x, y, z, r, m === 'laugh'), lid(x, y, z, r, m === 'laugh')]; const R = m === 'surprised' ? r * 1.3 : r, pr = m === 'surprised' ? r * .3 : r * .45, dy = m === 'sad' ? -r * .32 : 0; return [S(R, [-x, y, z], '#ffffff', { outline: false, plain: true }), S(R, [x, y, z], '#ffffff', { outline: false, plain: true }), S(pr, [-x, y + dy, z + R - pr * .55], '#5a6cff', { outline: false, plain: true }), S(pr, [x, y + dy, z + R - pr * .55], '#5a6cff', { outline: false, plain: true })]; };
  const biped = (H, o, c) => { /* c: { body:[rx,ry,rz], by, head r, hy, armR, armL, legR, legL lengths ... } */ const pose = String(o.pose || 'stand').toLowerCase(), walk = pose === 'walk' || pose === 'run', fast = pose === 'run' ? .34 : .55, up = pose === 'wave' || pose === 'cheer' || pose === 'dance', upL = pose === 'cheer' || pose === 'dance', sit = pose === 'sit', dance = pose === 'dance', out = [];
    const leg = (sx, ph) => C(c.lr, c.ll, [sx * c.lx, sit ? c.hip : c.hip - c.ll / 2 - c.lr * .4, sit ? c.ll / 2 + c.lr : c.lz || 0], c.legc, { name: sx < 0 ? 'legL' : 'legR', about: [sx * c.lx, c.hip, 0], rot: sit ? [90, 0, 0] : [0, 0, 0], swing: walk ? [26, 0, 0] : dance ? [0, 0, 9] : undefined, dur: dance ? .5 : fast, phase: dance ? 0 : ph });
    const arm = (sx, raised, ph) => C(c.ar, c.al, [sx * (c.ax + (raised ? c.al * .34 : c.al * .2)), raised ? c.sh + c.al * .5 : c.sh - c.al * .5, 0], c.armc, { name: sx < 0 ? 'armL' : 'armR', about: [sx * c.ax, c.sh, 0], rot: [0, 0, raised ? -sx * 28 : sx * 18], swing: raised ? [0, 0, 16] : walk ? [24, 0, 0] : [0, 0, 3], dur: raised ? .42 : walk ? fast : 1.9, phase: ph });
    out.push(leg(-1, 0), leg(1, 3.14), S(c.body, [0, c.by, 0], c.bodyc, { name: 'body', ...(dance ? { about: [0, c.hip, 0], swing: [0, 0, 5], dur: .5 } : {}) }), arm(-1, upL, 3.14), arm(1, up, 0)); return out; };
  const bear = (H, o) => { o = o || {}; const fur = o.color || '#f0c056', top = o.top || o.shirt || fur, c = { body: [.25 * H, .26 * H, .21 * H], by: .36 * H, bodyc: top, lr: .075 * H, ll: .1 * H, lx: .12 * H, lz: .03 * H, hip: .2 * H, legc: fur, ar: .058 * H, al: .2 * H, ax: .21 * H, sh: .52 * H, armc: top };
    const hy = .77 * H, hr = .2 * H; return [...biped(H, o, c), ...(top !== fur ? [S([.2 * H, .12 * H, .17 * H], [0, .2 * H, 0], fur, { outline: false })] : []), S(.07 * H, [-.155 * H, hy + .15 * H, 0], fur), S(.07 * H, [.155 * H, hy + .15 * H, 0], fur), S([hr, hr * .93, hr * .95], [0, hy, 0], fur, { name: 'head' }), S([.095 * H, .07 * H, .07 * H], [0, hy - .05 * H, .16 * H], '#ffe9b0'), S(.022 * H, [0, hy - .02 * H, .225 * H], '#ff9a8a', { outline: false }), ...eyes(.075 * H, hy + .04 * H, .165 * H, .031 * H)]; };
  const kid = grown => (H, o) => { o = o || {}; const skin = o.skin || '#f1c7a1', top = o.top || o.shirt || o.color || '#e2574c', lg = o.legs || '#6f8fe0', hair = o.hair || '#c98f5a', hr = (grown ? .1 : .145) * H, hy = H - hr * 1.02, sh = hy - hr - .05 * H, hip = (grown ? .46 : .36) * H, c = { body: [(grown ? .12 : .125) * H, (sh - hip) / 2 + .06 * H, .085 * H], by: (sh + hip) / 2 + .01 * H, bodyc: top, lr: .048 * H, ll: hip - .075 * H, lx: .06 * H, hip, legc: lg, ar: .036 * H, al: (sh - hip) * .95, ax: (grown ? .13 : .135) * H, sh, armc: top };
    const out = biped(H, o, c); if (o.dress) out.push({ kind: 'cone', solid: true, size: [.2 * H, .3 * H], pos: [0, hip + .02 * H, 0], color: top });
    out.push(S([hr * 1.06, hr * .82, hr * 1.06], [0, hy + hr * .3, -hr * .12], hair), S(hr, [0, hy, 0], skin, { name: 'head' }), ...eyes(hr * .38, hy + hr * .05, hr * .84, hr * .175), S([hr * .22, hr * .07, hr * .05], [0, hy - hr * .42, hr * .88], '#ff9a8a', { outline: false })); if (o.long) out.push(S([hr * 1.1, hr * 1.3, hr * .5], [0, hy - hr * .5, -hr * .65], hair)); return out; };
  const four = kind => (H, o) => { o = o || {}; const dog = kind === 'dog', rab = kind === 'rabbit', col = o.color || (dog ? '#d9b085' : rab ? '#efe9dd' : '#f2a65a'), walk = String(o.pose || '').toLowerCase() === 'walk' || o.pose === 'run', bl = .5 * H, by = (rab ? .34 : .45) * H, hy = (rab ? .58 : .7) * H, hz = .36 * H, hr = .19 * H, out = [];
    const leg = (sx, sz, ph) => C(.05 * H, by - .14 * H, [sx * .12 * H, (by - .06 * H) / 2, sz * .2 * H], col, { name: 'leg' + (sz > 0 ? 'F' : 'B') + (sx < 0 ? 'L' : 'R'), about: [sx * .12 * H, by - .06 * H, sz * .2 * H], swing: walk ? [24, 0, 0] : undefined, dur: .5, phase: ph });
    out.push(leg(-1, 1, 0), leg(1, 1, 3.14), leg(-1, -1, 3.14), leg(1, -1, 0), C(.19 * H, bl - .2 * H, [0, by, 0], col, { rot: [90, 0, 0], name: 'body' }));
    if (rab) out.push(S(.075 * H, [0, by + .02 * H, -.34 * H], '#ffffff')); else out.push(C(dog ? .035 * H : .03 * H, dog ? .16 * H : .34 * H, [0, by + (dog ? .14 : .2) * H, -(dog ? .3 : .34) * H], col, { name: 'tail', about: [0, by + .04 * H, -.26 * H], rot: [dog ? -30 : -22, 0, 0], swing: dog ? [0, 0, 26] : [0, 0, 12], dur: dog ? .26 : 1.0 }));
    out.push(S([hr, hr * .92, hr], [0, hy, hz], col, { name: 'head' }));
    if (rab) out.push(C(.035 * H, .22 * H, [-.07 * H, hy + .26 * H, hz - .03 * H], col, { name: 'earL', about: [-.07 * H, hy + .12 * H, hz], swing: [5, 0, 4], dur: 1.2 }), C(.035 * H, .22 * H, [.07 * H, hy + .26 * H, hz - .03 * H], col, { name: 'earR', about: [.07 * H, hy + .12 * H, hz], swing: [5, 0, -4], dur: 1.2, phase: 1 }));
    else if (dog) out.push(S([.045 * H, .11 * H, .07 * H], [-.19 * H, hy - .02 * H, hz], '#b98a5e', { name: 'earL', about: [-.17 * H, hy + .1 * H, hz], swing: [0, 0, 7], dur: .5 }), S([.045 * H, .11 * H, .07 * H], [.19 * H, hy - .02 * H, hz], '#b98a5e', { name: 'earR', about: [.17 * H, hy + .1 * H, hz], swing: [0, 0, -7], dur: .5 }));
    else out.push({ kind: 'cone', solid: true, size: [.06 * H, .13 * H], pos: [-.11 * H, hy + .19 * H, hz], color: col }, { kind: 'cone', solid: true, size: [.06 * H, .13 * H], pos: [.11 * H, hy + .19 * H, hz], color: col });
    out.push(S(dog ? [.09 * H, .075 * H, .1 * H] : [.07 * H, .05 * H, .05 * H], [0, hy - .05 * H, hz + (dog ? .19 : .16) * H], dog ? col : '#ffe9d6'), S(.022 * H, [0, hy - (dog ? .02 : .03) * H, hz + (dog ? .29 : .21) * H], '#ff9a8a', { outline: false }), ...eyes(.075 * H, hy + .04 * H, hz + .15 * H, .031 * H)); return out; };
  const bird = (H, o) => { o = o || {}; const col = o.color || '#7fc8ff', wing = o.wing || '#b7e1ff', fly = String(o.pose || '').toLowerCase() === 'fly', by = .45 * H, out = [];
    if (!fly) out.push(C(.015 * H, .2 * H, [-.07 * H, .12 * H, 0], '#ffb347', { outline: false }), C(.015 * H, .2 * H, [.07 * H, .12 * H, 0], '#ffb347', { outline: false }));
    out.push({ kind: 'cone', solid: true, size: [.1 * H, .3 * H], pos: [0, by + .02 * H, -.34 * H], rot: [-80, 0, 0], color: col, name: 'tail' }, S([.2 * H, .2 * H, .28 * H], [0, by, 0], col, { name: 'body' }), S(.14 * H, [0, by + .26 * H, .2 * H], col, { name: 'head' }), { kind: 'cone', solid: true, size: [.045 * H, .14 * H], pos: [0, by + .25 * H, .39 * H], rot: [90, 0, 0], color: '#ffb347' }, ...eyes(.07 * H, by + .3 * H, .3 * H, .028 * H));
    for (const sx of [-1, 1]) out.push(S([.2 * H, .025 * H, .16 * H], [sx * .36 * H, by + .06 * H, -.02 * H], wing, { name: sx < 0 ? 'wingL' : 'wingR', about: [sx * .17 * H, by + .06 * H, 0], rot: [0, 0, fly ? 0 : -sx * 62], swing: [0, 0, fly ? sx * 38 : sx * 4], dur: fly ? .24 : 1.6 })); return out; };
  const dino = (H, o) => { o = o || {}; const col = o.color || '#8fd18a', dk = '#6fb872', walk = /walk|run/.test(String(o.pose || '').toLowerCase()), hipY = .5 * H, out = [];
    const leg = (sx, ph) => [C(.085 * H, .26 * H, [sx * .15 * H, hipY - .2 * H, .02 * H], sx < 0 ? dk : col, { name: sx < 0 ? 'legL' : 'legR', about: [sx * .15 * H, hipY, 0], swing: walk ? [20, 0, 0] : undefined, dur: .7, phase: ph }), S([.07 * H, .035 * H, .13 * H], [sx * .15 * H, .035 * H, .09 * H], sx < 0 ? dk : col, { about: [sx * .15 * H, hipY, 0], swing: walk ? [20, 0, 0] : undefined, dur: .7, phase: ph })];
    out.push(...leg(-1, 3.14), ...leg(1, 0), { kind: 'cone', solid: true, size: [.14 * H, .75 * H], pos: [0, .5 * H, -.62 * H], rot: [-96, 0, 0], color: col, name: 'tail', about: [0, .54 * H, -.25 * H], swing: [0, 7, 0], dur: 1.5 }, S([.19 * H, .2 * H, .36 * H], [0, .57 * H, 0], col, { name: 'body', rot: [-12, 0, 0] }), C(.11 * H, .2 * H, [0, .74 * H, .3 * H], col, { rot: [42, 0, 0] }));
    out.push(S([.12 * H, .1 * H, .2 * H], [0, .92 * H, .46 * H], col, { name: 'head' }), S([.1 * H, .04 * H, .17 * H], [0, .82 * H, .47 * H], dk, { name: 'jaw', about: [0, .84 * H, .32 * H], swing: [7, 0, 0], dur: .8 }), ...eyes(.085 * H, .96 * H, .5 * H, .027 * H));
    for (const sx of [-1, 1]) out.push(C(.02 * H, .09 * H, [sx * .13 * H, .56 * H, .33 * H], col, { rot: [60, 0, 0], about: [sx * .13 * H, .6 * H, .28 * H], swing: [10, 0, 0], dur: .5, phase: sx })); return out; };
  // a face for anything: put eyes (and a smile) on a kettle, a bottle, a planet, and it is a character. "size" is one eye's height; "gap" the distance between their centres
  const eyesP = (H, o) => { o = o || {}; const g = num2(o.gap, H * 1.7) / 2; return eyes(g, H / 2, 0, H / 2).map((q, i) => i > 1 && o.color ? { ...q, color: o.color } : q); };
  const smileP = (H, o) => { o = o || {}; const m = MOOD; if (m === 'surprised') return [{ kind: 'path', solid: true, closed: true, pts: Array.from({ length: 10 }, (_, i) => [Math.cos(i / 10 * 6.2832) * H * .17, H * .22 + Math.sin(i / 10 * 6.2832) * H * .2, H * .03]), thick: H * .07, color: o.color || '#ff9a8a', outline: false }]; if (m === 'sleepy' || m === 'asleep') return [{ kind: 'path', solid: true, pts: [[-H * .2, H * .22, H * .03], [0, H * .2, H * .05], [H * .2, H * .22, H * .03]], thick: H * .06, color: o.color || '#ff9a8a', outline: false }]; const d = (o.sad || m === 'sad') ? -1 : 1; return [{ kind: 'path', solid: true, pts: [[-H / 2, H * .22 * d + H * .22, 0], [-H * .25, H * .22 - H * .16 * d + (d < 0 ? H * .1 : 0), H * .04], [0, H * .22 - H * .22 * d, H * .06], [H * .25, H * .22 - H * .16 * d + (d < 0 ? H * .1 : 0), H * .04], [H / 2, H * .22 * d + H * .22, 0]], thick: H * .07, color: o.color || '#ff9a8a', outline: false }]; };
  Object.assign(P, { eyes: eyesP, smile: smileP });
  Object.assign(P, { bear, teddy: bear, kid: kid(false), child: kid(false), grownup: kid(true), adult: kid(true), cat: four('cat'), dog: four('dog'), rabbit: four('rabbit'), bunny: four('rabbit'), bird, dino, trex: dino });
  for (const k of Object.keys(P)) { const f = P[k]; if (typeof f === 'function') P[k] = function (H, o) { const was = MOOD; if (o && typeof o.mood === 'string') MOOD = o.mood.toLowerCase(); try { return f.apply(this, arguments); } finally { MOOD = was; } }; }
  window.PROPS = P; window.PROP_NAMES = Object.keys(P);
})();
