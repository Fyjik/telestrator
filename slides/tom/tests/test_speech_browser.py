"""Native presenter speech-path tests. Chromium, no account, network or actual mic."""

from pathlib import Path
import unittest
from urllib.parse import urlsplit

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None

ROOT = Path(__file__).resolve().parents[3]  # the repository root
FAKES = """
window.sockets = []; window.sent = []; window.requests = []; window.sid = 'old';
window.tracks = []; window.holdToken = false; window.delay = 0;
const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));
window.fetch = async (path, opts={}) => {
 const body = opts.body ? JSON.parse(opts.body) : {};
 const response = data => ({ok:true, json:async()=>data});
 switch(path.split('?')[0]) {
 case 'new': sid='new'; return response({sid});
 case 'feed': await sleep(20); return response({sid, seq:0, ops:window.queuedOps?.splice(0)||[], status:{author:true, ear:'', ...window.feedStatus}});
 case 'sttlive': while(holdToken) await sleep(10); return response({ws:'fake', token:'fake'});
 case 'demos': return response([]);
 case 'status': return response(window.simStatus || {});
 case 'ear': requests.push(body.off?'off':'on'); return response({ear:body.off?'':'here'});
 case 'say':
   if (delay) {const ms=delay; delay=0; await sleep(ms)}
   sent.push(body); requests.push(body.text); return response({ok:true});
 default: return response({});
 }
};
Object.defineProperty(navigator, 'mediaDevices', {value:{
 getUserMedia: async () => {
   const track={stopped:false,stop(){this.stopped=true}}; tracks.push(track);
   return {getTracks:()=>[track],getAudioTracks:()=>[track]};
 }
}});
window.AudioContext = class {
 audioWorklet={addModule:async()=>{}};
 createMediaStreamSource(){return {connect(){},disconnect(){}}}
 close(){return Promise.resolve()}
};
window.AudioWorkletNode = class {
 constructor(){window.tap=this; this.port={}}
 disconnect(){}
};
window.WebSocket=class {
 constructor(){sockets.push(this); this.packets=[]; this.readyState=1; this.bufferedAmount=0;
   setTimeout(()=>{this.onopen();this.emit({type:'session.created'})},0)}
 close(){this.readyState=3;this.onclose({})}
 send(s){this.packets.push(JSON.parse(s).type)}
 emit(d){this.onmessage({data:JSON.stringify(d)})}
 ack(item_id){this.emit({type:'input_audio_buffer.committed',item_id})}
 delta(item_id,delta){this.emit({type:'conversation.item.input_audio_transcription.delta',item_id,delta})}
 done(item_id,transcript){this.emit({type:'conversation.item.input_audio_transcription.completed',item_id,transcript})}
};
window.framesIn = n => {
 for(let i=0;i<n;i++) tap.port.onmessage({data:{pcm:new Int16Array(2400),level:0.1}});
};
"""


@unittest.skipIf(not sync_playwright, "Requires Playwright with Chromium")
class NativeMicrophone(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pw = sync_playwright().start()
        shell = next(
            Path.home().glob(
                "Library/Caches/ms-playwright/chromium_headless_shell-*/chrome-headless-shell-mac-arm64/chrome-headless-shell"
            ),
            None,
        )
        cls.browser = cls.pw.chromium.launch(
            executable_path=str(shell) if shell else None
        )

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()

    def setUp(self):
        self.page = self.browser.new_page()
        self.errors = []
        self.page.on("pageerror", lambda e: self.errors.append(str(e)))
        self.page.set_default_timeout(3500)
        self.page.add_init_script(FAKES)

        def serve(route):
            path = urlsplit(route.request.url).path[1:] or "index.html"
            p = ROOT / "slides" / path
            if not p.is_file():
                p = ROOT / path
            if p.is_file() and p.resolve().is_relative_to(ROOT):
                route.fulfill(path=str(p))
            else:
                route.abort()

        self.serve = serve
        self.page.route("**/*", serve)
        self.page.goto("http://127.0.0.1:8351/?stt=live&engine=openai&cap=1")
        self.run_js = self.page.evaluate
        self.wait = self.page.wait_for_function

    def tearDown(self):
        self.page.close()
        self.assertFalse(self.errors)

    def start(self):
        self.run_js("LIVE.start()")
        self.wait("LIVE.L.sid==='old' && window.STT?.stats()?.state==='listening'")

    def test_projector_is_distinct_and_has_no_mic_or_controls(self):
        self.assertEqual(self.page.title(), "Telestrator — Presenter (private)")
        self.page.goto("http://127.0.0.1:8351/?go=1&clean=1&mic=1&cap=1&stt=live")
        self.wait("LIVE.L.started")
        self.page.keyboard.press("Space")
        self.page.keyboard.press("t")
        self.assertEqual(self.page.title(), "Telestrator — Audience")
        self.assertFalse(self.run_js("LIVE.L.on || LIVE.L.wantMic || LIVE.L.capOn"))
        for selector in ("#bar", "#panel", "#hud", "#type"):
            self.assertFalse(self.page.locator(selector).is_visible())

    def live_voices(self):
        self.page.goto("http://127.0.0.1:8351/?stt=live&cap=1")
        self.start()
        self.run_js("""() => { window.say = (t, words) => { sockets.at(-1).emit({message_type:'committed_transcript', text:t});
          if (words) sockets.at(-1).emit({message_type:'diarized_transcript', text:t, words}) };
          window.by = s => s.split('|').flatMap((run,i) => run.trim().split(' ').map(text => ({text, speaker_id:'speaker_' + 'ab'[i % 2]}))) }""")
        return lambda: self.run_js("sent.filter(x => x.final).map(x => [x.text, x.voice || x.speaker || ''])")

    def test_a_phrase_two_people_share_arrives_as_two_turns(self):
        said = self.live_voices()
        self.run_js("say('How about April? Tom, swap those two. Okay.', by('How about April? | Tom, swap those two. | Okay.'))")
        self.wait("sent.filter(x => x.final).length === 3")
        got = said()
        self.assertEqual([x[0] for x in got], ["How about April?", "Tom, swap those two.", "Okay."])
        self.assertEqual([x[1][-1] for x in got], ["a", "b", "a"])

    def test_a_phrase_still_arrives_if_its_voices_never_do(self):
        said = self.live_voices()
        self.run_js("say('No labels came.')")
        self.wait("sent.filter(x => x.final).length === 1")
        self.assertEqual(said()[0][0], "No labels came.")

    def test_a_late_label_is_not_given_to_the_next_phrase(self):
        said = self.live_voices()
        self.run_js("say('Phrase one here.')")
        self.wait("sent.filter(x => x.final).length === 1")
        self.run_js("""() => { say('Another thing entirely.'); sockets.at(-1).emit({message_type:'diarized_transcript', words:by('Phrase one here.')});
            sockets.at(-1).emit({message_type:'diarized_transcript', words:by('Another | thing entirely.')}); }""")
        self.wait("sent.filter(x => x.final).length === 3")
        self.assertEqual([x[0] for x in said()], ["Phrase one here.", "Another", "thing entirely."])

    def test_a_phrase_waiting_for_its_voices_is_kept_when_he_pauses(self):
        said = self.live_voices()
        self.run_js("() => { say('One last thing.'); LIVE.pause(); }")
        self.wait("sent.filter(x => x.final).length === 1")
        self.assertEqual(said()[0][0], "One last thing.")

    def test_hearing_shares_the_transcription_mic(self):
        self.run_js("""() => {
            window.feedStatus = {hear:true};
            AudioContext.prototype.createGain = () => ({gain:{},connect(){}});
            AudioContext.prototype.createScriptProcessor = () => {
                window.roomTap = true;
                return {connect(){},disconnect(){}};
            };
        }""")
        self.start()
        self.wait("window.roomTap")
        self.assertEqual(self.run_js("tracks.length"), 1)
        self.run_js("window.feedStatus.hear=false")
        self.wait("!LIVE.L.st.hear")
        self.assertFalse(self.run_js("tracks[0].stopped"))

    def test_browser_end_keeps_interim_prefix_and_never_repeats_finals(self):
        self.page.add_init_script("""
            window.SpeechRecognition = class {
                start(){ this.onstart() }
                stop(){}
            }
        """)
        self.page.goto("http://127.0.0.1:8351/?cap=1")
        self.run_js("LIVE.start()")
        self.wait("LIVE.L.sid==='old' && LIVE.L.rec")
        self.run_js("""() => {
            const rec=LIVE.L.rec;
            const phrase=(transcript,isFinal=false)=>({0:{transcript},isFinal});
            const settled=phrase("First.",true), start=phrase("Next ");
            rec.onresult({resultIndex:0,results:[settled,start,phrase("one")]});
            rec.onresult({resultIndex:2,results:[settled,start,phrase("two")]});
            rec.onend();
        }""")
        self.wait("sent.filter(p=>p.final).length===2")
        self.assertEqual(self.run_js("sent.filter(p=>p.final).map(p=>p.text)"), ["First.", "Next two"])
        self.assertEqual(self.run_js("sent.at(-1).kept"), 1)
        self.assertEqual(self.run_js("sent.at(-1).ends"), 1)

    def phone(self):
        """A page on an Android phone, whose recogniser is moved by hand: starts counts its beginnings, borrow refuses it the microphone."""
        self.page.close()
        self.page = self.browser.new_page(user_agent="Mozilla/5.0 (Linux; Android 16; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/159.0.0.0 Mobile Safari/537.36", viewport={"width": 412, "height": 915})
        self.page.on("pageerror", lambda e: self.errors.append(str(e)))
        self.page.set_default_timeout(6000)
        self.page.add_init_script(FAKES + """
            window.starts = 0; window.borrow = '';
            window.SpeechRecognition = class {
                start(){ starts++; setTimeout(() => {
                    if (borrow) { this.onerror({error:borrow}); this.onend(); } else { this.onstart(); this.onaudiostart(); } }, 0) }
                stop(){} abort(){ setTimeout(() => this.onend(), 0) }
            }
        """)
        self.page.route("**/*", self.serve)
        self.page.goto("http://127.0.0.1:8351/?cap=1")
        self.run_js, self.wait = self.page.evaluate, self.page.wait_for_function
        self.run_js("LIVE.start()")
        self.wait("LIVE.L.sid==='old' && LIVE.L.audioAt")

    def hears(self, text):
        self.run_js("t => LIVE.L.rec.onresult({resultIndex:0, results:[{0:{transcript:t}, isFinal:true}]})", text)
        self.wait("sent.some(x => x.final && x.text === " + repr(text) + ")")

    def test_a_page_opened_again_offers_to_continue(self):
        for words, label in ((0, "start"), (90, "continue")):
            self.page.add_init_script("window.simStatus = {author:true, ear:'', words:%d}" % words)
            self.page.goto("http://127.0.0.1:8351/")
            self.wait("document.querySelector('#go').textContent.trim() === '%s'" % label)

    def test_a_phone_never_opens_its_microphone_twice(self):
        self.phone()
        opened = self.run_js("tracks.length")
        self.run_js("window.feedStatus = {hear:true}")
        self.wait("LIVE.L.st.hear")
        self.page.wait_for_timeout(1000)     # the page looks at its microphone every 700 ms
        self.assertEqual(self.run_js("tracks.length"), opened)
        self.hears("Still here.")

    def test_a_borrowed_microphone_comes_back_by_itself(self):
        for why in ("not-allowed", "audio-capture"):
            self.phone()
            self.run_js("why => { borrow = why; LIVE.L.rec.abort(); }", why)
            self.wait("LIVE.L.trouble")
            self.assertTrue(self.run_js("LIVE.L.on"))
            self.run_js("borrow = ''")
            self.wait("!LIVE.L.trouble")
            self.hears("Back again.")

    def test_a_microphone_never_allowed_is_not_asked_for_again(self):
        self.phone()
        self.run_js("() => { LIVE.pause(false); LIVE.L.audioAt = 0; borrow = 'not-allowed'; LIVE.pause(true); }")
        self.wait("LIVE.L.trouble === 'blocked'")
        self.assertFalse(self.run_js("LIVE.L.on"))

    def test_a_phone_listens_afresh_after_another_app(self):
        self.phone()
        n = self.run_js("starts")
        self.run_js("document.dispatchEvent(new Event('visibilitychange'))")
        self.wait("starts > %d" % n)
        self.hears("After the cast.")

    def test_a_phone_gone_deaf_is_begun_again_within_seconds(self):
        self.phone()
        n = self.run_js("starts")
        self.page.wait_for_timeout(800)
        self.wait("starts > %d" % n, timeout=17000)
        self.hears("There you are.")

    def test_ending_twice_never_stops_the_listening(self):
        self.phone()
        self.run_js("""() => { const start = SpeechRecognition.prototype.start; let going = false;
            SpeechRecognition.prototype.start = function () { if (going) throw new DOMException('already started', 'InvalidStateError'); going = true; start.call(this); };
            const r = LIVE.L.rec; r.onend(); r.onend(); }""")
        self.page.wait_for_timeout(700)
        self.assertTrue(self.run_js("LIVE.L.on && !LIVE.L.trouble"))
        self.hears("Still listening.")

    def test_ordered_finals_and_trailing_partial(self):
        self.start()
        self.run_js("""() => {
            const s=sockets[0];
            delay=200; s.delta('a','Tom'); s.delta('a',', draw the sun');
        }""")
        self.wait("sent.length===2")
        self.assertEqual(
            self.run_js("sent.map(r=>r.text)"), ["Tom", "Tom, draw the sun"]
        )
        self.run_js("""() => {
            const s=sockets[0]; framesIn(140); s.ack('a'); s.ack('b');
            s.done('b','Then the moon.'); s.done('a','Tom, draw the sun.');
        }""")
        self.wait("sent.filter(r=>r.final).length===2")
        self.assertEqual(
            self.run_js("sent.filter(r=>r.final).map(r=>r.text)"),
            ["Tom, draw the sun.", "Then the moon."],
        )
        self.assertTrue(self.run_js("sent.every(r=>r.expected_talk==='old')"))
        self.run_js(
            "() => {delay=250; LIVE.say('partial',false); LIVE.say('settled',true)}"
        )
        self.wait("sent.at(-1).text==='settled'")
        self.assertEqual(
            self.run_js("sent.slice(-2).map(r=>r.text)"), ["partial", "settled"]
        )

    def test_reconnect_replays_only_unconfirmed_frames(self):
        self.start()
        self.run_js("""() => {
          const s=sockets[0]; framesIn(110); s.ack('a'); s.done('a','First.'); STT.drop();
        }""")
        self.wait("sockets.length===2 && STT.stats().state==='listening'")
        self.assertEqual(
            self.run_js("sockets[1].packets.filter(k=>k.endsWith('append')).length"), 40
        )
        self.run_js("""() => {
          sockets[0].done('stale','Old socket.'); framesIn(30);
          sockets[1].ack('b'); sockets[1].done('b','Next.');
        }""")
        self.wait("sent.at(-1)?.text==='Next.'")
        self.assertEqual(self.run_js("sent.map(r=>r.text)"), ["First.", "Next."])

    def test_pause_drains_and_new_talk_isolated(self):
        self.start()
        self.run_js("""() => {
          framesIn(10); LIVE.pause(false); sockets[0].ack('a'); sockets[0].done('a','Last.');
        }""")
        self.wait("requests.at(-1)==='off'")
        self.assertEqual(self.run_js("requests.slice(-2)"), ["Last.", "off"])
        self.assertTrue(self.run_js("tracks[0].stopped"))
        self.run_js("LIVE.pause(true)")
        self.wait("sockets.length===2 && STT.stats().state==='listening'")
        self.run_js(
            "() => {framesIn(70); sockets[1].ack('b'); sockets[1].delta('b','Before');}"
        )
        self.page.keyboard.press("n")
        self.page.click("#finish")
        self.wait("!LIVE.L.started && LIVE.L.ended")
        self.page.click("#go")
        self.wait(
            "LIVE.L.sid==='new' && sockets.length===3 && STT.stats().state==='listening'"
        )
        self.run_js("""() => {
          sockets[1].done('b','Before reset.'); framesIn(70);
          sockets[2].ack('c'); sockets[2].done('c','Fresh.');
        }""")
        self.wait("sent.at(-1)?.text==='Fresh.'")
        self.assertEqual(
            self.run_js("sent.filter(r=>r.expected_talk==='new').map(r=>r.text)"),
            ["Fresh."],
        )
        self.assertNotIn(
            "Before", self.run_js("document.querySelector('#cap').textContent")
        )
        self.assertEqual(self.run_js("tracks.filter(t=>!t.stopped).length"), 1)

    def test_resume_can_still_recover_from_realtime_error(self):
        self.start()
        self.run_js("""() => {
          window.SpeechRecognition = class {start(){} stop(){}};
          LIVE.pause(false); LIVE.pause(true);
        }""")
        self.wait("sockets.length===2 && STT.stats().state==='listening'")
        self.run_js("sockets[1].emit({type:'error',error:{code:'auth_error'}})")
        self.wait("LIVE.L.how==='browser' && LIVE.L.on")
        self.assertTrue(self.run_js("tracks.every(t=>t.stopped)"))

    def test_stop_while_token_in_flight(self):
        self.run_js("() => {holdToken=true; LIVE.start()}")
        self.wait("tracks.length===1")
        self.run_js("() => {LIVE.pause(false); LIVE.pause(true); holdToken=false}")
        self.wait("tracks.length===2 && STT.stats().state==='listening'")
        self.assertEqual(self.run_js("sockets.length"), 1)
        self.assertEqual(self.run_js("tracks.filter(t=>!t.stopped).length"), 1)


if __name__ == "__main__":
    unittest.main()
