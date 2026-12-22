"""Finite motion must leave the board exactly where the listener saw it."""
import unittest

if __package__:
    from . import test_speech_browser as speech
else:
    import test_speech_browser as speech


@unittest.skipIf(not speech.sync_playwright, 'Requires Playwright with Chromium')
class Motion(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        speech.NativeMicrophone.setUpClass()

    @classmethod
    def tearDownClass(cls):
        speech.NativeMicrophone.tearDownClass()

    def setUp(self):
        f = speech.NativeMicrophone()
        f.setUp()
        self.addCleanup(f.tearDown)
        self.ev = f.run_js
        self.ev("""() => {
          window.ink = op => BOARD.apply(op, 'Tom');
          BOARD.reset();
          BOARD.quickly(() => {
            ink({op:'add',kind:'sketch',id:'fig',at:[20,20],w:76,
              shapes:[{s:'circle',id:'wheel',p:[80,35,9]}]});
          });
          window.fig = BOARD.state.slides[0].things.fig;
          window.wheel = fig.shapes.wheel;
          window.motion = (id,motion,by) =>
            ink({op:'draw',id,motion,by,dur:4,times:2,fast:true});
          window.pos = el => {
            const b=el.getBoundingClientRect();
            return [b.x+b.width/2,b.y+b.height/2,b.width,b.height];
          };
          window.seek = (el,t=2000) => {
            const a=el.getAnimations().find(q=>q.id==='board-motion');
            a.pause();
            a.currentTime=t;
            return a;
          };
        }""")

        # BOARD.quickly skips handwriting. The whole slide still glides in
        # by 7% of the viewport, which changes every screen-space coordinate.
        f.wait("""() => {
          const slide = BOARD.state.slides[0].el;
          return !slide.classList.contains('in')
            && getComputedStyle(slide).transform === 'none'
            && document.fonts.status === 'loaded';
        }""")

    def test_a_word_moved_to_a_point_is_where_it_would_be_written(self):
        gap = self.ev("""async () => {
          const at = (id, x, y) => `<text id='${id}' x='${x}' y='${y}' font-size='17'>right atrium</text>`;
          BOARD.quickly(() => {
            ink({op:'add',kind:'art',id:'cut',at:[20,20],w:100,svg:`<svg viewBox='0 0 320 185'>${at('moved',86,42)}${at('written',150,138)}</svg>`});
            ink({op:'move',parts:[{id:'cut.moved',to:[150,98]}]});
          });
          await new Promise(r => setTimeout(r, 400));
          const s = BOARD.state.slides[0].things.cut.shapes, [a, b] = [s.moved, s.written].map(e => e.getBoundingClientRect());
          return Math.abs(a.x - b.x) / a.width;
        }""")
        self.assertLess(gap, .03)

    def test_a_word_moved_a_little_over_the_edge_stays_whole(self):
        over = self.ev("""async () => {
          BOARD.quickly(() => {
            ink({op:'add',kind:'art',id:'wide',at:[6,14],w:148,svg:`<svg viewBox='0 0 300 146'><path d='M8 124H292' stroke='grey'/><text id='bill' x='242' y='14' font-size='17' text-anchor='middle'>the interest bill</text></svg>`});
            ink({op:'move',parts:[{id:'wide.bill',by:[40,0]}]});
          });
          await new Promise(r => setTimeout(r, 400));
          const s = BOARD.state.slides[0], w = s.things.wide;
          return w.shapes.bill.getBoundingClientRect().right - w.el.parentElement.getBoundingClientRect().right;
        }""")
        self.assertLessEqual(over, 1)

    def test_a_label_stays_put_for_a_drawing_on_its_way_out_from_under_it(self):
        moved = self.ev("""async () => {
          BOARD.quickly(() => ink({op:'add',kind:'art',id:'small',at:[4,16],w:88,svg:`<svg viewBox='0 0 300 240'><path d='M10 10H290V230H10Z' stroke-width='4'/></svg>`}));
          await new Promise(r => setTimeout(r, 300));
          ink({op:'move',id:'small',at:[131,14],w:28});
          ink({op:'add',kind:'art',id:'big',at:[2,13],w:120,fast:true,svg:`<svg viewBox='0 0 440 260'><path d='M20 250H420'/><text id='word' x='140' y='60' font-size='17'>muscular</text></svg>`});
          await new Promise(r => setTimeout(r, 2500));
          const t = BOARD.state.slides[0].things.big.svg.querySelector('text');
          return [t.getAttribute('x'), t.getAttribute('y')];
        }""")
        self.assertEqual(moved, ['140', '60'])

    def test_a_word_on_a_painted_sign_stays_on_it(self):
        moved = self.ev("""async () => {
          BOARD.quickly(() => ink({op:'add',kind:'art',id:'shop',at:[4,16],w:140,svg:`<svg viewBox='0 0 304 130'><path d='M12 118L12 60L30 46L30 60L48 46L48 60L66 46L66 118Z'/><path d='M10 75H70M10 82H70'/><rect x='17' y='70' width='56' height='18' fill='#fff'/><text id='shut' x='45' y='84' font-size='13' text-anchor='middle'>closed</text></svg>`}));
          await new Promise(r => setTimeout(r, 600));
          const t = BOARD.state.slides[0].things.shop.svg.querySelector('text');
          return [t.getAttribute('x'), t.getAttribute('y')];
        }""")
        self.assertEqual(moved, ['45', '84'])

    def test_lines_stay_where_they_were_broken(self):
        tall = self.ev("""async () => {
          const say = (id, x, text, more) => ink({op:'add',kind:'text',id,at:[x,20],text,fast:true,...more});
          say('one', 4, 'milk'); say('three', 34, 'milk\\ntea\\n\\njam'); say('pen', 70, 'milk\\ntea', {pen:true});
          await new Promise(r => setTimeout(r, 1500));
          const th = BOARD.state.slides[0].things, h = id => th[id].el.getBoundingClientRect().height;
          return [h('three') / h('one'), th.three.el.textContent.replace(/\\s+/g, ' ').trim(), th.pen.el.querySelectorAll('svg.pen').length];
        }""")
        self.assertGreater(tall[0], 2.4)
        self.assertEqual(tall[1:], ["milk tea jam", 2])

    def test_a_reply_goes_beside_what_is_written_and_in_one_size_of_hand(self):
        at = self.ev("""async () => {
          for (const [i, x] of [4, 4, 4, 4].entries()) ink({op:'add',kind:'text',id:'t' + i,at:[x, 30 + i * 14],text:'a line of the list',fast:true});
          ink({op:'add',kind:'text',id:'low',at:[50,78],w:60,text:'a note along the foot of the board',fast:true});
          await new Promise(r => setTimeout(r, 900));
          ink({op:'add',kind:'text',id:'me',at:'bottom',aside:true,pen:true,card:'veil',size:'large',fast:true,w:104,text:'I had not thought of it like that before, and now I would raise my odds.'});
          await new Promise(r => setTimeout(r, 900));
          const box = id => BOARD.state.slides[0].things[id].el.getBoundingClientRect(), a = box('me');
          const hits = ['t0','t1','t2','t3','low'].filter(id => { const b = box(id); return Math.min(a.right,b.right) - Math.max(a.left,b.left) > 16 && Math.min(a.bottom,b.bottom) - Math.max(a.top,b.top) > 16; });
          return [hits, new Set([...document.querySelectorAll('.aside svg.pen')].map(q => q.viewBox.baseVal.width)).size, document.querySelectorAll('.aside svg.pen').length > 1];
        }""")
        self.assertEqual(at, [[], 1, True])

    def test_a_line_inked_again_in_a_colour_takes_that_colour(self):
        left = self.ev("""async () => {
          ink({op:'look',name:'paper'});
          ink({op:'add',kind:'art',id:'arrows',at:[10,16],w:60,svg:"<svg viewBox='0 0 160 72'><path id='plain' d='M10 20H150' stroke='red' stroke-width='4' fill='none'/><path id='inked' d='M10 50H150' stroke='nib:red' stroke-width='4' fill='none'/></svg>"});
          await new Promise(r => setTimeout(r, 3500));
          ink({op:'draw',id:'arrows',svg:"<svg viewBox='0 0 160 72'><paint on='plain inked' stroke='nib:green'/></svg>"});
          await new Promise(r => setTimeout(r, 4500));
          const svg = BOARD.state.slides[0].things.arrows.el.querySelector('svg'), inks = [...svg.querySelectorAll('.ink-m')];
          return [inks.length, new Set(inks.map(k => k.getAttribute('fill'))).size, inks.every(k => k.style.mixBlendMode === 'normal'), inks.every(k => k._inkOf.getAttribute('stroke-opacity') === '0')];
        }""")
        self.assertEqual(left, [2, 1, True, True])

    def test_a_mark_on_a_row_goes_with_the_row_and_rows_are_not_lifted_out(self):
        left = self.ev("""async () => {
          const rows = t => t.map(x => ({id:x, text:x}));
          ink({op:'add',kind:'list',id:'rank',at:[10,16],w:80,rows:rows(['tea','milk','jam'])});
          ink({op:'add',kind:'text',id:'why',text:'too hot',at:[110,20]});
          await new Promise(r => setTimeout(r, 900));
          ink({op:'mark',on:'rank.tea',how:'strike'}); ink({op:'mark',on:'rank.jam',how:'check'}); ink({op:'link',id:'l',from:'why',to:'rank.tea'});
          await new Promise(r => setTimeout(r, 900));
          ink({op:'move',parts:[{id:'rank.milk',to:[10,10]}]});
          ink({op:'edit',id:'rank',rows:rows(['milk','jam']),named:[]});
          await new Promise(r => setTimeout(r, 900));
          const s = BOARD.state.slides[0], th = s.things.rank;
          return [s.marks.map(m => m.on), s.links.length, th.shapes.milk.parentNode === th.grid];
        }""")
        self.assertEqual(left, [['rank.jam'], 0, True])

    def test_a_picture_is_never_sent_up_over_the_heading(self):
        top = self.ev("""async () => {
          const box = (id, at, w, W, H) => ink({op:'add',kind:'art',id,at,w,svg:`<svg viewBox='0 0 ${W} ${H}'><path d='M2 2H${W-2}V${H-2}H2Z' stroke-width='3'/></svg>`});
          BOARD.quickly(() => { ink({op:'title',text:'2008 next to the Depression'}); box('left',[3,32],88,300,144); box('right',[93,22],64,300,190); });
          await new Promise(r => setTimeout(r, 500));
          BOARD.quickly(() => box('late',[90,55],50,184,112));
          await new Promise(r => setTimeout(r, 2500));
          return BOARD.state.slides[0].things.late.y;
        }""")
        self.assertGreater(top, 9)

    def test_pulse_stays_centered_then_rests(self):
        for el, target in [('wheel', 'fig.wheel'), ('fig.el', 'fig')]:
            x, y, w, h = self.ev(f'pos({el})')
            self.ev(f"motion('{target}', 'pulse')")
            self.assertEqual(self.ev(f'seek({el}).effect.getTiming().iterations'), 2)
            a, b, width, height = self.ev(f'pos({el})')
            self.assertAlmostEqual(a, x, delta=.5)
            self.assertAlmostEqual(b, y, delta=.5)
            self.assertGreater(width, w)
            self.assertGreater(height, h)
            self.ev(f'seek({el}).finish()')
            self.assertEqual(self.ev(f'pos({el})'), [x, y, w, h])

    def test_staggered_reaction_has_a_shared_clock_and_returns_to_rest(self):
        self.ev("""() => {
          BOARD.quickly(()=>ink({op:'draw',id:'fig',shapes:[
            {s:'rect',id:'bin',p:[10,30,10,9]}]}));
          window.bin = fig.shapes.bin;
          window.ripple = {op:'draw', id:'fig', motion:'hop',
            parts:['wheel',{id:'bin',delay:.1,dur:1.4}], lift:6,
            stagger:.25,delay:.3,fast:true};
          BOARD.quickly(()=>ink(ripple));
        }""")
        self.assertFalse(self.ev("bin.getAnimations().length"))
        y = self.ev("pos(wheel)[1]")
        self.ev("ink(ripple)")
        self.assertEqual(self.ev("seek(wheel,300).effect.getTiming().delay"), 300)
        self.assertEqual(self.ev("seek(bin,650).effect.getTiming().delay"), 650)
        self.assertEqual(self.ev("seek(bin,650).effect.getTiming().duration"), 1400)
        self.ev("seek(wheel,300+.38*850)")
        self.assertLess(self.ev("pos(wheel)[1]"), y-2)
        self.ev("seek(wheel).finish()")
        self.assertAlmostEqual(self.ev("pos(wheel)[1]"), y, delta=.5)

    def test_throw_lands_and_late_projector_sees_the_result(self):
        self.ev("""() => {
          BOARD.quickly(()=>ink({op:'draw',id:'fig',shapes:[
            {s:'rect',id:'pan',p:[10,30,10,9]}]}));
          window.pan = fig.shapes.pan;
          window.sendParcel = {op:'move', parts:[
            {id:'fig.wheel',by:[-20,0],arc:12,dur:2},
            {id:'fig.pan',by:[0,5],delay:1.7,dur:.4}], stagger:.2};
        }""")
        x, y = self.ev("pos(wheel)")[:2]
        self.ev("""() => {
          ink(sendParcel);
          void wheel.getBoundingClientRect();
          window.trip = wheel._w.getAnimations();
          for(const a of trip){a.pause();a.currentTime=a.effect.getTiming().delay+1000}
        }""")
        self.assertTrue(self.ev("trip.some(a=>a.id==='board-arc')"))
        self.assertEqual(self.ev("pan._w.style.transitionDuration"), '0.4s')
        # Both movements wait for the same live pen. Measure the offset from it.
        gap = self.ev("""parseFloat(getComputedStyle(pan._w).transitionDelay) -
                         parseFloat(getComputedStyle(wheel._w).transitionDelay)""")
        self.assertAlmostEqual(gap, 1.9, delta=.002)
        mid = self.ev("pos(wheel)")
        self.assertLess(mid[1], y-5)
        self.ev("trip.forEach(a=>a.finish())")
        end = self.ev("pos(wheel)")
        self.assertAlmostEqual(end[1], y, delta=.5)
        self.assertAlmostEqual(mid[0], (x+end[0])/2, delta=1)
        self.ev("BOARD.quickly(()=>ink(sendParcel))")
        self.assertFalse(self.ev("wheel._w.getAnimations().some(a=>a.id==='board-arc')"))
        self.assertAlmostEqual(self.ev("pos(wheel)[0]"), 2*end[0]-x, delta=.6)

    def test_new_art_layer_carries_a_moving_part_with_its_parent(self):
        result = self.ev("""() => {
          BOARD.quickly(() => {
            ink({op:'add',kind:'art',id:'scene',at:[104,20],w:42,
              svg:"<svg viewBox='0 0 100 60'><path d='M0 55H100'/></svg>"});
            ink({op:'draw',id:'scene',
              svg:"<svg><g id='cart'><path d='M10 35H45'/><g id='box'><rect x='18' y='22' width='12' height='12'/></g></g></svg>",
              animate:[{id:'cart',move:[[0,0],[30,0]],dur:2,loop:true},
                       {id:'box',move:[[0,0],[0,-8]],dur:2,loop:true}]});
          });
          const {cart,box}=BOARD.state.slides[0].things.scene.shapes;
          const moves=[cart,box].map(g=>g.getAnimations()[0]);
          for(const m of moves){ m.pause(); m.currentTime=0; }
          const start=box.getCTM();
          moves[0].currentTime=1000;
          const middle=box.getCTM();
          moves[1].currentTime=1000;
          const end=box.getCTM();
          return [(middle.e-start.e)/start.a, (end.e-start.e)/start.a, (end.f-start.f)/start.d];
        }""")
        for got, expected in zip(result, [15, 15, -4]):
            self.assertAlmostEqual(got, expected, delta=.1)

    def test_a_new_shape_can_move_in_the_same_draw(self):
        self.ev("""() => {
          ink({op:'draw',id:'fig',shapes:[{s:'circle',id:'ball',p:[22,30,5]}],
               motion:'hop',parts:['ball'],lift:7,dur:2});
          window.ball=fig.shapes.ball;
        }""")
        self.assertTrue(self.ev("ball.getAnimations().some(a=>a.id==='board-motion')"))
        self.assertFalse(self.ev("wheel.getAnimations().length"))

    def test_permanent_travel_respects_parent_and_late_join(self):
        self.ev("""() => {
          BOARD.quickly(()=>ink({op:'add',kind:'sketch',id:'other',at:[105,20],w:38,
              shapes:[{s:'circle',id:'wheel',p:[30,35,9]}]}));
          window.other=BOARD.state.slides[0].things.other.shapes.wheel;
          window.go={op:'draw',id:'fig',parts:['wheel'],motion:'travel',by:[8,0],stay:true};
          ink(go);
        }""")
        self.assertEqual(self.ev("wheel._mv[0]"), 8)
        self.assertFalse(self.ev("!!other._mv"))
        self.ev("""() => BOARD.quickly(()=>ink({
          ...go,id:'other',parts:['new'],shapes:[{s:'rect',id:'new',p:[10,10,3,3]}]
        }))""")
        self.assertEqual(self.ev("BOARD.state.slides[0].things.other.shapes.new._mv[0]"), 8)
        self.assertFalse(self.ev("!!other._mv"))

    def test_travel_units_replacement_and_late_join(self):
        self.ev("BOARD.quickly(()=>motion('fig.wheel','sway'))")
        self.assertFalse(self.ev("wheel.getAnimations().length"))
        x = self.ev("pos(wheel)[0]")
        self.ev("motion('fig.wheel','bob'); motion('fig.wheel','travel',[8,0])")
        self.assertEqual(self.ev("wheel.getAnimations().length"), 1)
        self.ev("seek(wheel)")
        self.assertAlmostEqual(self.ev("pos(wheel)[0]")-x,
                               self.ev("8*fig.svg.getScreenCTM().a"), delta=.5)

    def test_late_flow_uses_existing_drawing_clock_and_vanishes(self):
        self.ev("""() => {
          fig.svg.pauseAnimations();
          fig.svg.setCurrentTime(20);
          ink({op:'draw',id:'fig',shapes:[{s:'arrow',id:'pipe',flow:1,
              dur:2,times:1,p:[20,12,60,12]}]});
          window.bead = fig.svg.querySelector('.bead');
          window.startAt = parseFloat(bead.querySelector('animateMotion').getAttribute('begin'));
        }""")
        self.assertGreaterEqual(self.ev("startAt"), 20)
        self.ev("fig.svg.setCurrentTime(startAt+1)")
        self.assertGreater(self.ev("Number(getComputedStyle(bead).opacity)"), .9)
        self.ev("fig.svg.setCurrentTime(startAt+2.1)")
        self.assertEqual(self.ev("Number(getComputedStyle(bead).opacity)"), 0)

    def test_illustration_follows_each_key_and_lands(self):
        self.ev("""() => {
          BOARD.quickly(() => ink({op:'add',kind:'art',id:'scene',at:[105,18],w:42,
            svg:"<svg viewBox='0 0 500 270'><g id='pea'><circle cx='390' cy='12' r='14'/></g><g id='leaf'><path d='M0 40 L25 10'/></g></svg>"}));
          window.scene = BOARD.state.slides[0].things.scene;
          ink({op:'draw',id:'scene',animate:[
            {id:'pea', move:[[0,0],[0,153],[0,142],[0,148]], dur:.85, loop:false},
            {id:'leaf', rotate:[0,37,-15,0], scale:[1,1.3,1], move:[18,9],
             about:[10,15], dur:1.3, loop:true}
          ]});
          window.pea = scene.shapes.pea.getAnimations()[0];
          window.leaf = scene.shapes.leaf.getAnimations({subtree:true})[0];
          window.sample = (anim, fraction) => {
            const t = anim.effect.getTiming();
            anim.pause();
            anim.currentTime = t.delay + fraction * t.duration;
            const m = new DOMMatrix(getComputedStyle(anim.effect.target).transform);
            return [m.e, m.f, Math.atan2(m.b,m.a)*180/Math.PI, Math.hypot(m.a,m.b)];
          };
        }""")
        self.assertEqual(self.ev("pea.effect.getTiming().duration"), 850)
        # Seek exact waypoint fractions independently of the global easing curve.
        self.ev("pea.effect.updateTiming({easing:'linear'})")
        for i, expected in enumerate([0, 153, 142, 148]):
            self.assertAlmostEqual(self.ev(f"sample(pea,{i}/3)[1]"), expected, delta=.01)
        self.ev("pea.finish()")
        self.assertAlmostEqual(self.ev("new DOMMatrix(getComputedStyle(scene.shapes.pea).transform).f"),
                               148, delta=.01)
        self.assertTrue(self.ev("leaf.effect.getTiming().iterations===Infinity"))
        self.assertEqual(self.ev("leaf.effect.getTiming().duration"), 1300)
        self.assertEqual(self.ev("leaf.effect.target.style.transformOrigin"), "10px 15px")
        for fraction, expected in [(1/3, [6,3,37,1.2]), (.5, [9,4.5,11,1.3]), (2/3, [12,6,-15,1.2])]:
            for value, goal in zip(self.ev(f"sample(leaf,{fraction})"), expected):
                self.assertAlmostEqual(value, goal, delta=.01)

    def test_journey_lands_and_return_is_a_choice(self):
        self.ev("""() => {
          BOARD.quickly(() => ink({op:'add',kind:'art',id:'woods',at:[100,15],w:50,
            svg:"<svg viewBox='0 0 100 60'><g id='friends'><circle cx='20' cy='20' r='5'/></g><path id='wing' d='M0 0L5 5'/></svg>"}));
          window.cast = BOARD.state.slides[0].things.woods.shapes;
          ink({op:'draw',id:'woods',animate:[
            {id:'friends',move:[[0,0],[8,-4],[14,-6]],scale:[1,.8],about:[65,74],dur:4},
            {id:'wing',rotate:[0,40],swing:true,times:3,dur:.3}
          ]});
          window.trip = cast.friends.getAnimations({subtree:true})[0];
          window.flap = cast.wing.getAnimations()[0];
        }""")
        self.assertEqual(self.ev("trip.effect.getTiming().iterations"), 1)
        self.assertEqual(self.ev("flap.effect.getTiming().iterations"), 6)
        self.assertEqual(self.ev("flap.effect.getTiming().direction"), 'alternate')
        self.ev("trip.finish(); flap.finish()")
        self.assertEqual(self.ev("""() => {
          const m = new DOMMatrix(getComputedStyle(trip.effect.target).transform);
          return [m.e,m.f,m.a];
        }"""), [14, -6, .8])
        self.assertTrue(self.ev("new DOMMatrix(getComputedStyle(cast.wing).transform).isIdentity"))
        self.ev("BOARD.quickly(()=>ink({op:'draw',id:'fig',motion:'travel',parts:['wheel'],by:[8,0]}))")
        self.assertEqual(self.ev("wheel._mv[0]"), 8)

    def test_flipbook_has_one_pose_even_on_a_late_projector(self):
        self.ev("""() => {
          const poses = ['up','out','down'];
          window.bird = {op:'add',kind:'art',id:'bird',at:[102,15],w:50,
            svg:"<svg viewBox='0 0 100 60'><g id='body'>" +
              poses.map((id,i)=>"<path id='"+id+"' d='M10 20L40 "+(10+i*10)+"'/>").join('')+"</g></svg>",
            animate:[{poses,dur:1.5,delay:.2},{id:'body',move:[36,0],steps:3,dur:1.5,delay:.2}]};
          window.seen = () => poses.filter(id=>getComputedStyle(BOARD.state.slides[0].things.bird.shapes[id]).visibility==='visible');
          ink(bird);
          const parts = BOARD.state.slides[0].things.bird.shapes;
          window.anim = parts.body.getAnimations({subtree:true}).filter(a=>a.id.startsWith('art-'));
          window.atFrame = t => {
            for (const a of anim) {a.pause();a.currentTime = a.effect.getTiming().delay + t}
            return seen();
          };
        }""")
        self.assertEqual(self.ev("anim.length"), 4)
        for t, pose in [(-100, 'up'), (205, 'up'), (650, 'out'), (1150, 'down'), (1900, 'down')]:
            self.assertEqual(self.ev(f"atFrame({t})"), [pose])
        self.assertEqual(self.ev("""() => {
          atFrame(690);
          return new DOMMatrix(getComputedStyle(anim.find(a=>a.id==='art-transform').effect.target).transform).e;
        }"""), 12)
        self.ev("""() => {
          BOARD.reset();
          BOARD.quickly(()=>ink(bird));
        }""")
        self.assertEqual(self.ev("seen()"), ['down'])

    def test_a_line_can_change_shape_between_turns_and_come_back(self):
        self.ev("""() => {
          window.shore = {op:'add',kind:'art',id:'water',at:[100,16],w:50,
            svg:"<svg viewBox='0 0 100 60'><path id='tide' d='M10 36H90' fill='none'/></svg>"};
          BOARD.quickly(()=>ink(shore));
          window.line = BOARD.state.slides[0].things.water.shapes.tide.firstElementChild;
          window.depth = () => line.getPointAtLength(line.getTotalLength()/2).y;
          window.bend = morph=>ink({op:'draw',id:'water', animate:[{id:'tide',morph,dur:4}]});
          bend('M90 36 Q50 -12 10 36');
          window.bent = line.getAnimations().find(a=>a.id==='art-morph');
          bent.pause();
        }""")
        for t, y in [(0,36), (2000,24), (4000,12)]:
            self.assertAlmostEqual(self.ev(f"bent.currentTime={t}; depth()"),y,delta=.12)
        self.ev("bend('M10 22H90'); window.nextBend=line.getAnimations().find(a=>a.id==='art-morph'); nextBend.pause()")
        self.assertAlmostEqual(self.ev("nextBend.currentTime=0; depth()"),12,delta=.15)
        self.assertAlmostEqual(self.ev("nextBend.finish(); depth()"),22,delta=.15)
        self.ev("bend('original'); window.back=line.getAnimations().find(a=>a.id==='art-morph'); back.pause()")
        self.assertAlmostEqual(self.ev("back.currentTime=0; depth()"),22,delta=.15)
        self.assertAlmostEqual(self.ev("back.finish(); depth()"),36,delta=.15)

    def test_bending_a_wet_stroke_follows_the_pen(self):
        self.ev("""() => {
          ink({op:'add',kind:'art',id:'sheet',at:[100,16],w:50,
            svg:"<svg viewBox='0 0 100 60'><path id='edge' d='M5 10H95' fill='none'/></svg>"});
          ink({op:'draw',id:'sheet',animate:[{id:'edge',morph:'M5 40H95',dur:.15}]});
          window.edge = BOARD.state.slides[0].things.sheet.shapes.edge.firstElementChild;
          window.wet = edge.getAnimations().find(a=>a.id==='art-morph');
          window.edgeY = ()=>edge.getPointAtLength(40).y;
        }""")
        self.assertGreater(self.ev("wet.effect.getTiming().delay"), 0)
        self.assertAlmostEqual(self.ev("edgeY()"),10,delta=.1)
        self.ev("Promise.all(edge.getAnimations().map(a=>a.finished)).then(()=>true)")
        self.assertAlmostEqual(self.ev("edgeY()"),40,delta=.1)

    def test_reversing_a_closed_outline_and_changing_its_start_preserves_area(self):
        self.ev("""() => {
          BOARD.quickly(()=>ink({op:'add',kind:'art',id:'box',at:[100,16],w:50,
            svg:"<svg viewBox='0 0 100 60'><path id='rim' d='M30 10H70V50H30Z'/></svg>"}));
          window.outline=BOARD.state.slides[0].things.box.shapes.rim.firstElementChild;
          window.turn = morph=>ink({op:'draw',id:'box',animate:[{id:'rim',morph,dur:1}]});
          turn('M70 50V10H30V50Z');
          window.track=outline.getAnimations()[0];track.pause();track.currentTime=500;
        }""")
        self.assertAlmostEqual(self.ev("outline.getTotalLength()"),160,delta=.25)
        for bad in ['M2 2L3', 'M1 1L10 10M3 4L5 6', 'M3 4', 'url(#bad)']:
            self.ev(f"turn('{bad}')")
        self.assertTrue(self.ev("outline.getAnimations()[0] === track"))

    def test_iris_and_letter_spacing_share_the_clock_and_replay(self):
        self.ev("""() => {
          window.scene = {op:'add',kind:'art',id:'dawn',at:[100,16],w:50,
            svg:"<svg viewBox='0 0 100 60'><g id='sky'><rect width='100' height='60' fill='#ff8000'/></g>"+
                "<text id='word' x='50' y='32' text-anchor='middle' font-size='8'>DAWN</text></svg>"};
          window.closeup = {op:'draw',id:'dawn',animate:[
            {id:'sky',iris:[[50,30,60,40],[50,30,10,20]],dur:4},
            {id:'word',tracking:[0,4],dur:4}]};
          window.parts = ()=>BOARD.state.slides[0].things.dawn.shapes;
          window.read = ()=>[getComputedStyle(parts().sky).clipPath,
            parseFloat(getComputedStyle(parts().word.firstElementChild).letterSpacing)];
          BOARD.quickly(()=>ink(scene));
          ink(closeup);
          for (const a of parts().sky.parentNode.getAnimations({subtree:true})) {
            if (a.id.startsWith('art-')) {a.pause();a.currentTime=a.effect.getTiming().delay+2000}
          }
        }""")
        self.assertEqual(self.ev("read()"), ['ellipse(35px 30px at 50px 30px)',2])
        self.ev("BOARD.reset(); BOARD.quickly(()=>{ink(scene);ink(closeup)})")
        self.assertEqual(self.ev("read()"), ['ellipse(10px 20px at 50px 30px)',4])

    def test_dark_type_on_a_light_prop_in_a_dark_scene(self):
        self.ev("""() => BOARD.quickly(()=>{
          ink({op:'look',name:'cutout',over:0});
          ink({op:'add',kind:'art',id:'card',at:[100,15],w:50,
            svg:"<svg viewBox='0 0 100 40'><text x='20' y='20' font-size='6' fill='#40243f'>Speaker</text></svg>"});
          window.nameplate=BOARD.state.slides[0].things.card.svg.querySelector('text');
        })""")
        self.assertEqual(self.ev("nameplate.getAttribute('stroke')"), '#fffdf5')
        self.assertLess(self.ev("Number(nameplate.getAttribute('stroke-width'))"), 1)

    def test_connector_vocabulary_and_materials(self):
        result = self.ev("""() => {
          BOARD.reset();
          BOARD.setTheme('press');
          BOARD.quickly(()=>{
            ink({op:'add',kind:'text',id:'a',text:'Input',at:[5,24],card:'tab'});
            ink({op:'add',kind:'text',id:'z',text:'Output',at:[105,47],card:'plaque'});
            for (const style of ['straight','elbow','trail','compare','bar','bold'])
              ink({op:'link',style,from:'a',to:'z'});
            ink({op:'add',kind:'art',id:'pen',at:[35,65],w:60,
              svg:"<svg viewBox='0 0 300 70'><g stroke='none'><text x='5' y='20'>Ink</text>"+
                "<path d='M0 30H75' stroke='fine:teal'/><path d='M85 30H160' stroke='felt:teal'/>"+
                "<path d='M175 30H270' stroke='highlighter:teal'/></g></svg>"});
          });
          return new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(()=>{
            const s = BOARD.state.slides[0], svg = s.things.pen.svg;
            resolve({
              cards:['a','z'].map(id=>s.things[id].el.className),
              ink:svg.querySelector('text').getAttribute('fill'),
              widths:[...svg.querySelectorAll('path')].map(e=>+e.getAttribute('stroke-width')),
              links:s.links.map(({g})=>{
                const paths=g.querySelectorAll('path.ink'), p=paths[0];
                return [paths.length,p?.getAttribute('d'),p?.getAttribute('stroke-dasharray'),+p?.getAttribute('stroke-width')];
              })
            });
          })));
        }""")
        self.assertIn('card-tab', result['cards'][0])
        self.assertIn('card-plaque', result['cards'][1])
        self.assertNotEqual(result['ink'], 'none')
        self.assertEqual(result['widths'], [1.2, 5, 13])
        straight, elbow, trail, compare, bar, bold = result['links']
        self.assertEqual(straight[1].count('L'), 1)
        self.assertEqual(elbow[1].count('L'), 3)
        self.assertTrue(trail[2])
        self.assertEqual(compare[0], 5)
        self.assertEqual(bar[0], 2)
        self.assertGreater(bold[3], straight[3])
