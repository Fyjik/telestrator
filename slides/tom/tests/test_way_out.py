"""Room on the real board: what is on its way out, a scene that fills it, an arrow to a town."""

import unittest

import test_speech_browser as speech


@unittest.skipIf(not speech.sync_playwright, "Requires Playwright with Chromium")
class WayOut(unittest.TestCase):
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
          window.ink = op => BOARD.apply(op,'Tom'); BOARD.reset();
          window.art = (id,w) => ({op:'add',kind:'art',id,w,at:'center',svg:"<svg viewBox='0 0 160 80'><rect x='2' y='2' width='156' height='76' stroke='blue' fill='none'/></svg>"});
          BOARD.quickly(()=>ink(art('old',150)));
          window.sheet=BOARD.state.slides[0];
        }""")

    def test_a_picture_sent_with_the_wipe_has_the_whole_board(self):
        w = self.ev("() => { ink({op:'wipe'}); ink(art('next',140)); return sheet.things.next.wU; }")
        self.assertGreater(w, 130)

    def test_a_name_used_again_at_once_is_not_rubbed_out_with_the_old_one(self):
        kept = self.ev("""async () => { ink({op:'wipe'}); ink(art('old',120));
          await new Promise(r=>setTimeout(r,900)); return !!sheet.things.old && !sheet.things.old.el.classList.contains('gone'); }""")
        self.assertTrue(kept)

    def test_a_scene_that_fills_the_board_is_a_stage(self):
        got = self.ev("""async () => { ink(art('note',40)); sheet.things.note.over = false; sheet.things.old.over = false;
          for (let i=0;i<30 && !sheet.things.note.over;i++) await new Promise(r=>setTimeout(r,200));
          return {w:sheet.things.old.wU, on:sheet.things.note.over, said:(sheet.kcSaid||[]).join(' ')}; }""")
        self.assertEqual(got["w"], 150)
        self.assertTrue(got["on"], got)

    def test_an_arrow_to_a_town_ends_at_its_dot(self):
        got = self.ev("""async () => { BOARD.quickly(()=>{ ink({op:'wipe'});
            ink({op:'add',kind:'text',id:'a',text:'Here',at:[6,60]});
            ink({op:'add',kind:'art',id:'us',w:90,at:[60,20],svg:"<svg viewBox='0 0 100 50'><g id='cheyenne-wyoming'><circle data-city='' cx='20' cy='20' r='3'/><text x='27' y='24' font-size='9'>Cheyenne, Wyoming</text></g></svg>"}); });
          ink({op:'link',from:'a',to:'us.cheyenne'}); await new Promise(r=>setTimeout(r,1500));
          const l=BOARD.state.slides[BOARD.state.cur].links[0].g.getBoundingClientRect(), c=document.querySelector('circle[data-city]').getBoundingClientRect(), u=c.width;
          return {gap:Math.hypot(Math.max(0,l.left-c.right,c.left-l.right),Math.max(0,l.top-c.bottom,c.top-l.bottom)), u, drawn:l.width}; }""")
        self.assertGreater(got["drawn"], 5, got)
        self.assertLess(got["gap"], got["u"] * 2.5, got)
