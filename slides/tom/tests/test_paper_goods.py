"""An object keeps its shape, ink and legibility as the board changes."""
import pathlib
import unittest

if __package__:
    from . import test_speech_browser as speech
else:
    import test_speech_browser as speech


ROOT = pathlib.Path(__file__).resolve().parents[2]
GOODS = ("tag", "ticket", "label", "badge", "stamp")


class PaperGoods(unittest.TestCase):
    def test_reference_and_briefs_agree(self):
        for doc in ("BOARD.md", "AUTHOR.md", "tom/tom_brief.py"):
            words = (ROOT / doc).read_text(encoding="utf-8")
            for name in (*GOODS, '"enter":"stick"'):
                self.assertIn(name, words, "%s is missing from %s" % (name, doc))


@unittest.skipIf(not speech.sync_playwright, "Requires Playwright with Chromium")
class PaperOnBoard(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        speech.NativeMicrophone.setUpClass()

    @classmethod
    def tearDownClass(cls):
        speech.NativeMicrophone.tearDownClass()

    def test_cards_and_stamp_in_both_motion_modes(self):
        f = speech.NativeMicrophone()
        f.setUp()
        self.addCleanup(f.tearDown)
        for reduce in (False, True):
            f.page.emulate_media(reduced_motion="reduce" if reduce else "no-preference")
            result = f.run_js("""cards => {
                const ink = op => BOARD.apply(op, 'Tom');
                BOARD.reset();
                ink({op:'look', name:'lecture', over:0});
                const rows = cards.map((card,i) => {
                    const id = 'c'+i;
                    ink({op:'add', id, kind:i ? 'text':'big', text:i ? 'OK':'42', card,
                         color:'red', enter:card==='stamp' ? 'stamp':'stick'});
                    const el = BOARD.state.slides[0].things[id].el;
                    return [el.classList.contains('card-'+card), getComputedStyle(el).animationName];
                });
                const stamp = BOARD.state.slides[0].things.c4.el;
                const color = () => getComputedStyle(stamp.querySelector('.main')).color;
                const before = color();
                ink({op:'look',name:'chalk',over:0});
                const after = color();
                ink({op:'edit',id:'c4',card:'label'});
                return [rows, before, after, stamp.classList.contains('card-stamp'),
                        stamp.classList.contains('card-label')];
            }""", list(GOODS))
            rows, before, after, old, new = result
            for name, (present, animation) in zip(GOODS, rows):
                self.assertTrue(present, name)
                entrance = "stamp" if name == "stamp" else "stick"
                self.assertEqual(animation, "none" if reduce else entrance)
            self.assertNotEqual(before, after)
            self.assertFalse(old)
            self.assertTrue(new)
