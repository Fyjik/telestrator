"""What an author writes is what the room sees: a scene keeps its look's ink, and words their balloon."""
import unittest

if __package__:
    from . import test_speech_browser as speech
else:
    import test_speech_browser as speech


@unittest.skipIf(not speech.sync_playwright, 'Requires Playwright with Chromium')
class SceneInk(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        speech.NativeMicrophone.setUpClass()

    @classmethod
    def tearDownClass(cls):
        speech.NativeMicrophone.tearDownClass()

    def setUp(self):
        self.page = speech.NativeMicrophone()
        self.page.setUp()
        self.addCleanup(self.page.tearDown)
        self.ev = self.page.run_js

    def test_a_picture_sent_with_its_look_is_drawn_in_that_looks_ink(self):
        self.ev("""() => {
          BOARD.reset();
          BOARD.apply({op:'look', name:'night'});
          BOARD.apply({op:'look', name:'paper'});
          BOARD.apply({op:'add', kind:'art', id:'who', w:60,
            svg:"<svg viewBox='0 0 100 160'><part name='character' at='50,150' h='120'/></svg>"});
        }""")
        self.page.wait("() => BOARD.state.slides[0]?.things.who?.svg && document.body.classList.contains('paper')")
        inks = self.ev("""() => [...BOARD.state.slides[0].things.who.svg.querySelectorAll('[stroke]')]
          .map(e => e.getAttribute('stroke'))""")
        self.assertTrue(inks)
        self.assertNotIn('#fff3d6', inks)

    def test_words_stay_in_the_balloon_they_were_written_in(self):
        self.ev("""() => {
          BOARD.reset();
          BOARD.quickly(() => BOARD.apply({op:'add', kind:'art', id:'talk', at:[10,10], w:130,
            svg:"<svg viewBox='0 0 300 160'><path id='cloud' d='M196 70 Q200 52 226 54 Q254 56 250 70 Q246 81 230 79 L226 87 L221 79 Q198 80 196 70 Z' fill='bg' stroke='nib'/><text x='223' y='71' font-size='11' text-anchor='middle'>Is that all?</text></svg>"}));
        }""")
        self.page.wait("() => document.fonts.status === 'loaded' && BOARD.state.slides[0].things.talk.stuck !== undefined")
        inside = self.ev("""() => {
          const svg = BOARD.state.slides[0].things.talk.svg;
          const w = svg.querySelector('text').getBoundingClientRect();
          const c = svg.querySelector('[data-aid=cloud] path, path[data-aid=cloud]').getBoundingClientRect();
          return [w.left - c.left, c.right - w.right, w.top + w.height / 2 - c.top, c.bottom - w.top - w.height / 2];
        }""")
        self.assertTrue(all(gap > 0 for gap in inside), inside)


    def test_a_small_picture_sits_where_it_was_sent_if_nothing_is_drawn_there(self):
        self.ev("""() => {
          BOARD.reset();
          BOARD.quickly(() => { BOARD.apply({op:'add', kind:'art', id:'field', at:[4,10], w:150,
            svg:"<svg viewBox='0 0 300 140'><path d='M4 20 H296 M4 134 H296' stroke='ink'/></svg>"});
          for (const [id, y] of [['open', 40], ['crossed', 12]]) BOARD.apply({op:'add', kind:'art', id, at:[60,y], w:14,
            svg:"<svg viewBox='0 0 50 50'><circle cx='25' cy='25' r='22' stroke='ink'/></svg>"}); });
        }""")
        x = self.ev("() => ['open', 'crossed'].map(k => { const t = BOARD.state.slides[0].things[k]; return [t.x, t.y]; })")
        self.assertEqual(x[0], [60, 40])
        self.assertNotEqual(x[1], [60, 12])

    def test_a_walker_moves_both_legs_and_rests_in_mid_stride(self):
        self.ev("""() => {
          BOARD.reset();
          BOARD.quickly(() => BOARD.apply({op:'add', kind:'art', id:'who', w:60,
            svg:"<svg viewBox='0 0 100 160'><part name='character' at='50,150' h='120' pose='walk'/></svg>"}));
        }""")
        legs = self.ev("""() => [...BOARD.state.slides[0].things.who.svg.querySelectorAll('.mv')]
          .map(e => e.style.transform).filter(Boolean)""")
        self.assertTrue({'rotate(22deg)', 'rotate(-22deg)'} <= set(legs), legs)


if __name__ == '__main__':
    unittest.main()
