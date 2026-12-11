"""Exercise the real presenter and Realtime adapter with simulated audio devices."""

import unittest

if __package__:
    from . import test_speech_browser as speech
else:
    import test_speech_browser as speech


@unittest.skipIf(not speech.sync_playwright, "Requires Playwright with Chromium")
class MicRecovery(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        speech.NativeMicrophone.setUpClass()

    @classmethod
    def tearDownClass(cls):
        speech.NativeMicrophone.tearDownClass()

    def setUp(self):
        fixture = speech.NativeMicrophone()
        fixture.setUp()
        self.addCleanup(fixture.tearDown)
        self.run_js = fixture.run_js
        self.wait = fixture.wait
        self.start_mic = fixture.start
        self.run_js("""() => {
          const open = navigator.mediaDevices.getUserMedia;
          window.constraints = [];
          navigator.mediaDevices.getUserMedia = async options => {
            constraints.push(options.audio);
            if (window.deny) throw new DOMException('Cannot capture', deny);
            const stream = await open();
            const t = stream.getAudioTracks()[0];
            t.label = 'Default - USB Headset';
            t.readyState = 'live';
            return stream;
          };
          window.AudioContext = class extends AudioContext {
            constructor() { super(); window.context = this; }
            state = 'running';
            attempts = 0;
            resume() { this.attempts++; return Promise.resolve(); }
          };
        }""")

    def test_explicit_device_loss_and_retry(self):
        self.run_js("LIVE.L.micId='usb-headset'")
        self.start_mic()
        self.assertEqual(self.run_js("constraints[0].deviceId.exact"), "usb-headset")
        self.assertEqual(self.run_js("LIVE.L.micLabel"), "USB Headset")
        self.run_js("framesIn(2)")
        self.assertAlmostEqual(self.run_js("LIVE.L.inputLevel"), 0.1)
        self.run_js("() => {tracks[0].muted=true; tracks[0].onmute()}")
        self.assertTrue(
            self.run_js("LIVE.L.inputMuted && LIVE.L.inputLevel===0 && LIVE.L.on")
        )
        self.run_js("""() => {
          tracks[0].muted=false; tracks[0].onunmute();
          window.oldLost = tracks[0].onended; oldLost();
        }""")
        self.wait("!LIVE.L.on && LIVE.L.trouble==='disconnected'")
        self.assertTrue(self.run_js("tracks[0].stopped && LIVE.L.how==='live'"))
        self.run_js("""() => {
          sockets[0].ack('a'); sockets[0].done('a','Last words.');
        }""")
        self.wait("requests.at(-1)==='off'")
        self.assertEqual(self.run_js("requests.slice(-2)"), ["Last words.", "off"])
        self.run_js("() => {LIVE.L.micId=''; LIVE.pause(true)}")
        self.wait("sockets.length===2 && STT.stats().state==='listening'")
        self.run_js("oldLost()")
        self.assertTrue(
            self.run_js("LIVE.L.on && !LIVE.L.trouble && !constraints[1].deviceId")
        )
        self.assertEqual(self.run_js("tracks.filter(t=>!t.stopped).length"), 1)

    def test_device_errors_do_not_switch_engines(self):
        for reason, message in [
            ("NotAllowedError", "blocked"),
            ("OverconstrainedError", "nomic"),
            ("NotReadableError", "disconnected"),
        ]:
            self.run_js(
                """reason => {
                window.deny=reason;
                if (LIVE.L.started) LIVE.pause(true); else LIVE.start();
            }""",
                reason,
            )
            self.wait(f"!LIVE.L.on && LIVE.L.trouble==='{message}'")
            self.assertTrue(self.run_js("LIVE.L.how==='live' && !sockets.length"))
        self.run_js("() => {window.deny=''; LIVE.pause(true)}")
        self.wait("sockets.length===1 && STT.stats().state==='listening'")

    def test_suspension_resume_then_stalled_input(self):
        self.start_mic()
        self.run_js("""() => {
            context.state='suspended'; context.onstatechange();
            context.state='running'; context.onstatechange();
            framesIn(1);
        }""")
        self.assertEqual(self.run_js("context.attempts"), 1)
        self.assertTrue(self.run_js("LIVE.L.on"))
        # A live audio stream sends frames even if every sample is zero.
        self.run_js("""() => {
            window.silence=setInterval(() => tap.port.onmessage({
              data:{pcm:new Int16Array(2400),level:0}
            }),100);
        }""")
        self.wait("LIVE.L.frameAt - LIVE.L.audioAt > 5100", timeout=7000)
        self.assertTrue(self.run_js("LIVE.L.on && !LIVE.L.trouble"))
        self.run_js("clearInterval(silence)")
        self.wait("tracks[0].stopped && LIVE.L.trouble==='disconnected'", timeout=8000)
        self.assertFalse(self.run_js("LIVE.L.on"))

    def test_pause_during_worklet_start_releases_capture(self):
        self.run_js("""() => {
          const Context = AudioContext;
          window.AudioContext = class extends Context {
            audioWorklet = {addModule: () => new Promise(resolve => window.finishLoad=resolve)};
          };
          LIVE.start();
        }""")
        self.wait("!!window.finishLoad")
        self.run_js("LIVE.pause(false)")
        self.assertTrue(self.run_js("tracks[0].stopped"))
        self.run_js("finishLoad()")
        self.assertTrue(self.run_js("!LIVE.L.on && !sockets.length"))

    def test_wake_reuses_current_track_and_respects_mute_and_pause(self):
        self.start_mic()
        self.run_js("""() => {
          context.state='interrupted';
          tracks[0].muted=true; // The page missed the mute event while asleep.
          STT.resumeAfterSleep();
          framesIn(2);
        }""")
        self.assertEqual(self.run_js("context.attempts"), 1)
        self.assertTrue(self.run_js("LIVE.L.inputMuted && LIVE.L.inputLevel===0"))
        self.assertTrue(self.run_js("tracks.length===1 && sockets.length===1"))
        self.run_js("""() => {
          LIVE.pause(false);
          STT.resumeAfterSleep(); // The final has not arrived yet.
          sockets[0].ack('a'); sockets[0].done('a','End.');
        }""")
        self.wait("requests.at(-1)==='off'")
        self.run_js("STT.resumeAfterSleep()")
        self.assertTrue(self.run_js("!LIVE.L.on && tracks[0].stopped"))
        self.assertEqual(
            self.run_js("[tracks.length,sockets.length,context.attempts]"), [1, 1, 1]
        )

    def test_wake_does_not_replace_lost_input(self):
        self.start_mic()
        self.run_js("""() => {
          tracks[0].readyState='ended'; STT.resumeAfterSleep();
        }""")
        self.wait("!LIVE.L.on && LIVE.L.trouble==='disconnected'")
        self.assertTrue(self.run_js("tracks.length===1 && tracks[0].stopped"))

    def test_wake_retires_socket_without_waiting_for_close(self):
        self.start_mic()
        self.run_js("""() => {
          const s=sockets[0]; framesIn(150); s.ack('a'); s.done('a','First.');
          s.close=()=>{s.readyState=2}; // Broken route with no close callback.
          const wall=Date.now;
          Date.now=()=>wall()+12000; STT.resumeAfterSleep(); Date.now=wall;
          s.ack('b'); s.done('b','Late old response.');
        }""")
        self.wait("sockets.length===2 && STT.stats().state==='listening'")
        self.assertEqual(
            self.run_js("sockets[1].packets.filter(t=>t.endsWith('append')).length"), 80
        )
        self.run_js("""() => {
          sockets[0].onclose({});
          sockets[1].ack('c'); sockets[1].done('c','Next.');
        }""")
        self.wait("sent.at(-1)?.text==='Next.'")
        self.assertEqual(self.run_js("sent.map(r=>r.text)"), ["First.", "Next."])
        self.assertEqual(self.run_js("[tracks.length,sockets.length]"), [1, 2])

    def test_wake_cancels_overdue_token_request(self):
        self.run_js("""() => {
          const fetch0=fetch; window.holdToken=true;
          window.fetch=(p,o)=>{
            if (p.startsWith('sttlive') && !window.firstSignal) window.firstSignal=o.signal;
            return fetch0(p,o);
          };
          LIVE.start();
        }""")
        self.wait("!!window.firstSignal")
        self.run_js("""() => {
          const wall=Date.now;
          Date.now=()=>wall()+20000; STT.resumeAfterSleep(); Date.now=wall;
          holdToken=false;
        }""")
        self.wait("window.STT?.stats().state==='listening'")
        self.assertTrue(
            self.run_js(
                "firstSignal.aborted && tracks.length===1 && sockets.length===1"
            )
        )

    def test_old_spare_expires_even_if_only_wall_time_advanced(self):
        self.run_js("""() => {
          const timeout=setTimeout, fetch0=fetch;
          window.setTimeout=(f,ms,...arg)=>timeout(f,ms===3000?30:ms,...arg);
          window.issued=0;
          window.WebSocket=class extends WebSocket {
            constructor(...args){super(...args); this.tokenCount=issued}
          };
          window.fetch=(p,o)=>{
            if (p.startsWith('sttlive')) issued++;
            return fetch0(p,o);
          };
        }""")
        self.start_mic()
        self.wait("issued===2")
        self.run_js("""() => {
          const wall=Date.now;
          Date.now=()=>wall()+600000; STT.resumeAfterSleep(); Date.now=wall;
        }""")
        self.assertEqual(self.run_js("sockets.length"), 1)
        self.run_js("STT.drop()")
        self.wait("sockets.length===2 && STT.stats().state==='listening'")
        self.assertEqual(self.run_js("sockets[1].tokenCount"), 3)

    def test_hung_handshake_times_out_and_late_socket_is_ignored(self):
        self.run_js("""() => {
          const timeout=setTimeout, Base=WebSocket;
          window.setTimeout=(f,ms,...arg)=>timeout(f,ms===10000?50:ms,...arg);
          window.WebSocket=class {
            constructor(...args){
              if (sockets.length) return new Base(...args);
              this.readyState=0; sockets.push(this);
            }
            close(){this.readyState=3}
          };
          LIVE.start();
        }""")
        self.wait("sockets.length===2 && STT.stats().state==='listening'")
        self.run_js("""() => {
          sockets[0].onopen(); sockets[0].onclose({});
          framesIn(2);
        }""")
        self.assertTrue(self.run_js("sockets[0].readyState===3 && tracks.length===1"))
        self.assertEqual(self.run_js("sockets[1].packets.length"), 2)
