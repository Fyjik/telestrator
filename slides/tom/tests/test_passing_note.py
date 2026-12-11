"""A brief aside must retire only its own ink, even across page changes."""

import sys
import time
import unittest
from unittest.mock import patch

if __package__:
    from . import test_speech_browser as speech
else:
    import test_speech_browser as speech

sys.path.insert(0, str(speech.ROOT / "slides"))
with patch.object(sys, "argv", ["server.py"]):
    import server as stage


def note(label, **kwargs):
    return dict(op="add", id="note", kind="text", text=label, **kwargs)


class NoteListing(unittest.TestCase):
    def setUp(self):
        for name, value in (
            ("log", lambda *a, **kw: None),
            ("look_seed", lambda: "whiteboard"),
        ):
            stub = patch.object(stage, name, value)
            stub.start()
            self.addCleanup(stub.stop)
        stage.fresh()

    def post(self, *ops):
        return stage.turn(
            dict(name="Tom", role="author", ops=list(ops), post_only=True)
        )

    def later(self):
        with patch.object(stage.time, "time", return_value=time.time() + 4):
            return stage.turn(
                dict(name="Tom", role="author", ops=[], bridge=True, immediate=True)
            )

    def test_expiry_stays_with_accepted_object(self):
        self.post(note("Original"), {"op": "slide"}, note("Aside", life=1))
        self.assertFalse(self.later()["board"]["things"])
        self.assertEqual(stage.S["slides"][0]["things"]["note"]["text"], "Original")

    def test_erased_and_replaced(self):
        self.post(note("Aside", life=1))
        self.post({"op": "erase", "id": "note"}, note("Keep"))
        self.assertEqual(self.later()["board"]["things"][0]["text"], "Keep")

    def test_rejected_duplicate_cannot_expire_original(self):
        self.post(note("Keep"))
        self.assertIn("warnings", self.post(note("Rejected", life=1)))
        self.assertEqual(self.later()["board"]["things"][0]["text"], "Keep")


@unittest.skipIf(not speech.sync_playwright, "Requires Playwright with Chromium")
class PassingNote(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        speech.NativeMicrophone.setUpClass()

    @classmethod
    def tearDownClass(cls):
        speech.NativeMicrophone.tearDownClass()

    def setUp(self):
        browser = speech.NativeMicrophone()
        browser.setUp()
        self.addCleanup(browser.tearDown)
        self.ev = browser.run_js
        self.wait = browser.wait
        self.ev("""() => {
          BOARD.reset();
          window.slides = BOARD.state.slides;
          window.draw = (...ops) => ops.forEach(o => BOARD.apply(o, 'Tom'));
          draw({op:'add', kind:'text', text:'Aside', id:'note', life:1});
          window.aside = slides[0].things.note;
        }""")

    def test_note_retires_while_on_another_slide(self):
        self.ev(
            """() => draw({op:'slide'},{op:'add',kind:'text',id:'note',text:'Keep'})"""
        )
        self.wait("!slides[0].things.note")
        self.assertTrue(self.ev("!!slides[1].things.note"))
        self.ev("draw({op:'show',slide:1})")
        self.assertFalse(self.ev("aside.el.isConnected"))

    def test_turn_during_fade_cannot_erase_next_slide(self):
        self.wait("aside.el.classList.contains('leave-fade')")
        self.ev(
            """() => draw({op:'slide'},{op:'add',kind:'text',id:'note',text:'Keep'})"""
        )
        self.wait("!aside.el.isConnected")
        self.assertTrue(self.ev("!!slides[1].things.note"))

    def test_replacement_survives_and_unrelated_mark_stays(self):
        self.ev("""() => draw(
            {op:'add',id:'fig',kind:'sketch',shapes:[{s:'circle',id:'hub',p:[20,20,10]}]},
            {op:'mark',on:'fig.hub',how:'spotlight',secs:8}
        )""")
        self.wait("aside.el.classList.contains('leave-fade')")
        self.ev(
            """() => draw({op:'erase',id:'note'}, {op:'add',kind:'text',id:'note',text:'Keep'})"""
        )
        self.assertTrue(self.ev("slides[0].marks.some(m=>m.on==='fig.hub')"))
        self.ev("() => new Promise(done=>setTimeout(done,1100))")
        self.assertTrue(self.ev("!!slides[0].things.note"))
        self.ev("draw({op:'erase',id:'fig'})")
        self.assertFalse(self.ev("slides[0].marks.some(m=>m.on==='fig.hub')"))
