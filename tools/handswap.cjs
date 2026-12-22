// node tools/handswap.cjs -> his own hand in the picture, in an emulated headset with a made-up tracked hand. When it comes up beside the thing, a picture from before
// is sent instead; when no earlier one is clear, the same view is taken again once the hand drops, and swapped in, or offered to a watcher who has already opened the first.
const fs = require('fs'), path = require('path');
const { suite, open, ok, req, dir } = require('./harness.cjs');
suite(async () => {
  { const { p, W, J, pinch } = await open('', { xr: true, start: null });
    await J(() => { document.getElementById('optGlance').checked = false; }); await p.click('#goSkip'); await W(2500);
    // a made-up tracked hand: first resting low out of view, then raised right beside what the pinch aims at
    await J(() => { XD.controllers.right.position.set(.2, .75, -.35); XD.controllers.left.position.set(-.2, .75, -.35); });   // the emulator's controller counts as a hand: rest it below the picture, as a hand in a lap is
    await J(() => { window.__hand = 'low'; setInterval(() => { const S = T.S, ctl = [...S.rays.values()].find(r => r.o && r.d && !r.fake); if (!ctl) return; const tgt = ctl.o.clone().addScaledVector(ctl.d, 3), dir = tgt.clone().sub(S.headPos).normalize();
        const tip = window.__hand === 'low' ? S.headPos.clone().addScaledVector(S.headDir, .4).add(S.headPos.clone().set(0, -.7, 0)) : S.headPos.clone().addScaledVector(dir, .45); const down = S.headPos.clone().set(0, -.18, 0);
        S.rays.set('fake', { fake: true, tip, thumb: tip.clone().add(S.headPos.clone().set(.01, 0, 0)), wrist: tip.clone().add(down), o: tip.clone(), d: dir, t: S.now, hand: 'right' }); }, 30); });
    await W(3000); const kept = await J(() => T.RING.a.filter(f => f && f.t).length); await J(() => { window.__hand = 'up'; }); await W(500);
    const watcher = req('GET', '/next?wait=20'); await W(200); await pinch(120);
    const look = await watcher; await W(600); const log = fs.readFileSync(path.join(dir, 'crumbs.log'), 'utf8').trim().split('\n').slice(-12).filter(l => /his hand|before his hand|earlier picture/.test(l)).map(l => l.slice(9, 200));
    ok('with his hand raised beside the thing, a picture from before it came up is sent', log.some(l => /before his hand came up/.test(l)), { kept, log, look: look.look, hand_in_the_way: look.hand_in_the_way });
    // a long held pinch with the hand up the whole time: the ordinary recent pictures all have the hand in them, so the kept hand-free one is used
    await J(() => { T.S.waitingFor = null; window.__hand = 'low'; }); await W(2500); await J(() => { window.__hand = 'up'; }); await W(600);
    const w2 = req('GET', '/next?wait=20'); await W(200); await pinch(4300);
    const look2 = await w2; await W(600); const log2 = fs.readFileSync(path.join(dir, 'crumbs.log'), 'utf8').trim().split('\n').slice(-8).filter(l => /his hand|before his hand|earlier picture/.test(l)).map(l => l.slice(9, 220)), m2 = (log2.join(' ').match(/"age_s":([\d.]+)/g) || []).map(x => +x.slice(8)).pop();
    ok('after a four second hold with the hand up (longer, with no words, is taken for a hand holding something), the kept hand-free picture is sent', m2 > 3.6, { log2, look: look2.look, hand_in_the_way: look2.hand_in_the_way });
    await p.close(); }

  { const { p, W, J, pinch } = await open('', { xr: true, start: null });
    const crumbs = re => fs.readFileSync(path.join(dir, 'crumbs.log'), 'utf8').trim().split('\n').slice(-14).filter(l => re.test(l)).map(l => l.slice(9, 240));
    await J(() => { document.getElementById('optGlance').checked = false; }); await p.click('#goSkip'); await W(2200);
    await J(() => { XD.controllers.right.position.set(.2, .75, -.35); XD.controllers.left.position.set(-.2, .75, -.35); });
    // a made-up hand, up in the middle of the view from the start, so that no hand-free picture has been kept
    await J(() => { window.__hand = 'up'; setInterval(() => { const S = T.S; if (window.__hand === 'gone') { S.rays.delete('fake'); return; } const tip = S.headPos.clone().addScaledVector(S.headDir, .45), down = S.headPos.clone().set(0, -.18, 0);
        S.rays.set('fake', { fake: true, tip, thumb: tip.clone().add(S.headPos.clone().set(.01, 0, 0)), wrist: tip.clone().add(down), o: tip.clone(), d: S.headDir.clone(), t: S.now, hand: 'right' }); }, 30); });
    await W(1500); 
    // 1. nobody is watching: the look waits on the Mac, and the clearer picture takes its place
    await pinch(120); await W(1600); const id1 = await J(() => T.S.lastLookId), f1 = path.join(dir, 'looks', id1 + '.jpg'), before = fs.statSync(f1).mtimeMs; const c1 = crumbs(/no earlier picture was clear|his hand was over/);
    ok('with his hand up and no clear picture to fall back on, the look goes at once and says so', c1.length > 0 && !!id1, { id1, c1: c1.slice(-1) });
    await J(() => { window.__hand = 'gone'; }); await W(2200); const s1 = crumbs(/second picture/), after = fs.statSync(f1).mtimeMs;
    ok('once his hand drops, the same view is taken again and swapped in before any watcher has opened it', s1.some(l => /"swapped":true/.test(l)) && after !== before, { s1: s1.slice(-1), before, after });
    ok('he is told, briefly', await J(() => /second look/.test((T.S.note && T.S.note.text) || '')), await J(() => T.S.note && T.S.note.text));
    const lk1 = await req('GET', '/next?who=Z&wait=5'); ok('the watcher is handed the clear one and is not told a hand is in the way', lk1.look === id1 && !lk1.hand_in_the_way, { look: lk1.look, hand_in_the_way: lk1.hand_in_the_way });
    await req('POST', '/draw?raw=1', { look: id1, skip: true }); await W(600);
    // 2. a watcher takes the look at once: the clearer picture is offered with its next reply
    await J(() => { T.S.waitingFor = null; window.__hand = 'up'; }); await W(900); const w = req('GET', '/next?who=Z&wait=20'); await W(200); await pinch(120); const lk2 = await w; await W(1200);
    ok('a watcher who was waiting gets the first picture straight away, hand and all', !!lk2.look && lk2.look !== id1 && lk2.hand_in_the_way === true, { look: lk2.look, hand_in_the_way: lk2.hand_in_the_way });
    await J(() => { window.__hand = 'gone'; }); await W(2200); const s2 = crumbs(/second picture/);
    ok('the second picture is then offered, not swapped', s2.some(l => /"offered":true/.test(l) && l.includes(lk2.look)), s2.slice(-1));
    const d = await req('POST', '/draw?raw=1', { look: lk2.look, more: true, say: 'A first mark.', subject: [.5, .5], depth: 2, items: [{ type: 'circle', at: [.5, .5], r: .01 }] });
    ok('and the watcher hears of it with its next reply', typeof d.clearer_picture === 'string' && fs.existsSync(d.clearer_picture), { clearer_picture: d.clearer_picture });
  }
});
