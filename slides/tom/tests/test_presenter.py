"""Private controls and audience view, with no real devices or live services."""

import unittest

if __package__:
    from . import test_speech_browser as speech
else:
    import test_speech_browser as speech


@unittest.skipIf(not speech.sync_playwright, "Requires Playwright with Chromium")
class Presenter(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        speech.NativeMicrophone.setUpClass()

    @classmethod
    def tearDownClass(cls):
        speech.NativeMicrophone.tearDownClass()

    def setUp(self):
        self.f = speech.NativeMicrophone()
        self.f.setUp()
        self.addCleanup(self.f.tearDown)
        self.p = self.f.page
        self.ev = self.f.run_js
        self.wait = self.f.wait
        self.ev("""() => {
          const md=navigator.mediaDevices, open=md.getUserMedia;
          md.enumerateDevices=async()=>[{kind:'audioinput',deviceId:'default',label:'System'},{kind:'audioinput',deviceId:'usb',label:'USB Headset'}];
          md.getUserMedia=async(options)=>{
            window.lastConstraint=options.audio;
            if(window.deny) throw new DOMException("test","NotAllowedError");
            const stream=await open(); stream.getTracks()[0].label=options.audio?.deviceId?'USB Headset':'Built-in mic';return stream;
          };
          AudioContext.prototype.createAnalyser=()=>({getFloatTimeDomainData: data=>data.fill(.075)});
        }""")

    def test_check_is_local_and_closes_before_talk(self):
        self.p.click("#options")
        self.p.click("#checkMic")
        self.wait(
            "document.querySelector('#checkHint').textContent.includes('Sound detected')"
        )
        self.p.select_option("#inputSource", "usb")
        self.wait("tracks.length===2 && tracks[0].stopped")
        self.assertTrue(
            self.ev(
                "sockets.length===0 && sent.length===0 && requests.length===0 && !LIVE.L.started"
            )
        )
        self.p.keyboard.press("Escape")
        self.wait(
            "tracks.every(t=>t.stopped) && !document.querySelector('#micCheck').open"
        )
        self.p.click("#go")
        self.wait("LIVE.L.micLabel==='USB Headset' && STT.stats().state==='listening'")
        self.assertEqual(self.ev("lastConstraint.deviceId.exact"), "usb")

    def browser_mic(self):
        # The launcher without an API key opens the plain URL.
        self.p.add_init_script("""window.SpeechRecognition = class {
          start(track) { (window.recognized ||= []).push(track); }
          stop() {}
        };""")
        self.p.goto("http://127.0.0.1:8351/")
        self.ev("""() => {
          const md=navigator.mediaDevices, open=md.getUserMedia;
          md.enumerateDevices=async()=>[{kind:'audioinput',deviceId:'usb',label:'USB mic'}];
          md.getUserMedia=async({audio})=>{
            if (window.deny) throw new DOMException('denied','NotAllowedError');
            if (window.hold) await new Promise(done=>window.approve=done);
            const stream=await open();
            stream.getTracks()[0].label=audio.deviceId?.exact==='usb'?'USB mic':'Built-in';
            return stream;
          };
          AudioContext.prototype.createAnalyser=()=>({getFloatTimeDomainData: a=>a.fill(.1)});
          AudioContext.prototype.createGain=()=>({gain:{},connect(){}});
          AudioContext.prototype.createScriptProcessor=()=>window.processor={connect(){},disconnect(){}};
          window.feedStatus={hear:true};
        }""")

    def test_plain_url_uses_one_selected_mic_for_recognition_and_sound(self):
        self.browser_mic()
        self.p.click("#options")
        self.p.click("#checkMic")
        self.p.select_option("#inputSource", "usb")
        self.wait("document.querySelector('#checkHint').innerText.includes('USB mic')")
        self.p.click("#checkDone")
        self.assertTrue(self.ev("tracks.every(t=>t.stopped) && !window.recognized"))
        self.p.click("#go")
        self.wait("LIVE.L.st.hear && window.recognized?.length===1 && window.processor")
        self.assertTrue(self.ev("recognized[0]===tracks.at(-1) && recognized[0].label==='USB mic'"))
        self.ev("""() => {
          processor.onaudioprocess({inputBuffer:{getChannelData:()=>new Float32Array(128).fill(.08)}});
          LIVE.L.rec.onend();
        }""")
        self.wait("recognized.length===2")
        self.assertTrue(self.ev("recognized[1]===recognized[0] && LIVE.L.inputLevel>.07"))
        self.assertEqual(self.ev("tracks.filter(t=>!t.stopped).length"), 1)
        self.ev("LIVE.pause(false)")
        self.assertTrue(self.ev("tracks.every(t=>t.stopped) && !LIVE.L.browserStream"))

    def test_plain_url_permission_retry_and_mic_switch_stay_in_browser(self):
        self.browser_mic()
        self.ev("window.deny=true")
        self.p.click("#go")
        self.wait("LIVE.L.trouble==='blocked' && !LIVE.L.on")
        self.p.keyboard.press("s")
        self.ev("window.deny=false")
        self.p.click("#micAction")
        self.wait("window.recognized?.length===1")
        self.p.select_option("#inputSource", "usb")
        self.wait("recognized.length===2 && LIVE.L.micLabel==='USB mic'")
        self.assertTrue(self.ev("tracks[0].stopped && !tracks[1].stopped && !sockets.length && !window.STT"))
        self.ev("tracks[1].onended()")
        self.wait("!LIVE.L.on && LIVE.L.trouble==='disconnected' && tracks[1].stopped")

    def test_plain_url_late_permission_cannot_start_paused_mic(self):
        self.browser_mic()
        self.ev("window.hold=true")
        self.p.click("#go")
        self.wait("window.approve && LIVE.trouble()?.[0] === 'starting mic'")
        self.ev("() => {LIVE.pause(false); approve()}")
        self.wait("tracks.length===1 && tracks[0].stopped")
        self.assertTrue(self.ev("!LIVE.L.on && !window.recognized && !LIVE.L.browserStream"))

    def capture_notes(self):
        self.ev("""() => {
            const original = fetch;
            window.notes = [];
            window.fetch = (path, opts) => {
              if (path === 'note') notes.push(JSON.parse(opts.body));
              return original(path, opts);
            };
        }""")

    def test_style_previews_without_a_startup_form(self):
        self.p.locator("#way").press("Enter")
        self.wait("document.querySelector('#ways').open")
        self.assertTrue(self.p.is_visible("#looks"))
        self.assertTrue(self.ev("document.querySelector('#switchStyle button').id === 'paper'"))
        self.assertTrue(self.ev("document.activeElement.id === 'paper'"))
        self.assertFalse(self.p.is_visible("#waysPage"))
        self.p.keyboard.press("Tab")
        self.p.keyboard.press("Enter")
        self.wait("[...document.querySelectorAll('#waysGrid img')].every(i=>i.naturalWidth)")
        self.assertEqual(self.p.locator("#waysGrid img").count(), 6)
        self.p.keyboard.press("Escape")
        self.assertTrue(self.ev("document.activeElement.id==='way'"))
        self.p.keyboard.press("Space")
        self.p.click("#approach")
        self.p.locator('[data-way="pictures"]').press("Enter")
        self.p.click("#way")
        self.p.click('[data-look="chalk"]')
        self.assertFalse(self.ev("LIVE.L.started || tracks.length || sockets.length"))
        self.p.reload()
        self.assertIn("Picture book", self.p.locator("#approach").text_content())
        self.capture_notes()
        self.assertEqual(self.p.locator("#start input").count(), 0)
        self.p.click("#go")
        self.wait("notes.length===1")
        self.assertEqual(self.ev("notes[0]"), dict(approach="pictures", look="chalk", text=""))
        self.assertFalse(self.ev("sent.length"))

    def test_default_and_watch_only_do_not_override_the_speaker(self):
        self.p.click("#way")
        self.p.click("#approach")
        self.p.click('[data-way="motion"]')
        self.p.click("#way")
        self.p.click("#approach")
        self.p.click('[data-way=""]')
        self.assertIsNone(self.ev("localStorage.getItem('tom-approach')"))
        self.capture_notes()
        self.p.click("#options")
        self.p.click("#show")
        self.wait("LIVE.L.sid")
        self.assertFalse(self.ev("notes.length || tracks.length || sent.length"))

    def test_dropdown_below_trigger_in_landscape_and_arrow_navigation(self):
        p = self.p
        p.set_viewport_size({"width": 740, "height": 355})
        p.locator("#way").press("Enter")
        p.wait_for_timeout(220)
        trigger, menu = [p.locator(s).bounding_box() for s in ("#way", "#ways")]
        self.assertGreaterEqual(menu["y"], trigger["y"] + trigger["height"])
        self.assertLessEqual(menu["y"] + menu["height"], 355)
        p.keyboard.press("ArrowRight")
        self.assertTrue(p.is_visible("#waysPage"))
        p.keyboard.press("ArrowDown")
        p.keyboard.press("End")
        self.assertTrue(self.ev("document.activeElement === document.querySelector('#waysGrid').lastElementChild"))
        p.keyboard.press("Escape")
        self.wait("document.activeElement.id === 'way'")
        self.assertFalse(self.ev("LIVE.L.started || tracks.length"))

    def test_touch_hold_explains_without_toggling_and_tap_selects(self):
        p = self.p
        p.set_viewport_size({"width": 390, "height": 760})
        client = p.context.new_cdp_session(p)
        client.send("Emulation.setTouchEmulationEnabled", {"enabled": True})
        def touch(selector, hold=False):
            el = p.locator(selector)
            el.scroll_into_view_if_needed()
            bounds = el.bounding_box()
            point = {k: bounds[k] + bounds[d] / 2 for k, d in (("x", "width"), ("y", "height"))}
            client.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [point]})
            if hold:
                p.wait_for_selector("#helpBubble")
            client.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
        touch("#priv", True)
        self.assertTrue(p.is_visible("#helpBubble"))
        self.assertEqual(p.get_attribute("#priv", "aria-pressed"), "false")
        touch("#way")
        p.wait_for_selector("#paper")
        touch("#approach")
        p.wait_for_selector("#waysPage")
        touch("[data-way=notes]")
        self.wait("LIVE.L.approach === 'notes'")
        self.assertFalse(self.ev("LIVE.L.started || tracks.length"))

    def test_picker_fits_a_phone_even_when_storage_is_blocked(self):
        self.p.add_init_script("""Object.defineProperty(window, 'localStorage',
          {get(){throw Error("unavailable")}})""")
        self.p.set_viewport_size({"width": 375, "height": 650})
        self.p.reload()
        self.p.click("#way")
        self.assertTrue(self.ev("document.querySelector('#ways .picker').scrollWidth <= innerWidth"))
        self.p.click("#approach")
        self.p.click('[data-way="notes"]')
        self.assertEqual(self.ev("LIVE.L.approach"), "notes")
        self.assertFalse(self.ev("LIVE.L.started || tracks.length"))

    def test_captions_in_bar_and_keyboard_stay_in_sync(self):
        self.p.goto("http://127.0.0.1:8351/")
        self.p.click("#options")
        self.p.click("#show")
        self.p.keyboard.press("s")
        self.p.click("#capt")
        self.assertTrue(self.ev("LIVE.L.capOn"))
        self.assertEqual(self.p.locator("#capt").get_attribute("aria-pressed"), "true")
        self.p.keyboard.press("Escape")
        self.p.keyboard.press("c")
        self.assertFalse(self.ev("LIVE.L.capOn"))
        self.assertEqual(self.p.locator("#capt").get_attribute("aria-pressed"), "false")

    def test_typed_request_and_spoken_timings_are_in_presenter_status(self):
        self.p.click("#options")
        self.p.click("#show")
        self.p.keyboard.press("t")
        self.p.fill("#type", "Tom, draw a square.")
        self.p.keyboard.press("Enter")
        self.wait("sent.some(x=>x.typed && x.text.includes('square'))")
        self.p.keyboard.press("Escape")
        self.ev("window.feedStatus={hand:'listening',next_mark_s:{spoken:2,typed:1.5}}")
        self.wait("LIVE.L.st.next_mark_s")
        self.p.keyboard.press("s")
        self.p.click("#panel summary")
        rows = self.p.locator("#rows").inner_text()
        self.assertIn("spoken 2.0 s", rows)
        self.assertIn("typed 1.5 s", rows)
        self.assertIn("Next mark", rows)
        self.assertFalse(self.ev("tracks.length || sockets.length"))

    def test_missing_author_explains_what_to_do_and_recovers(self):
        self.p.add_init_script("window.simStatus = {author: false}")
        self.p.reload()
        self.wait("document.querySelector('#line').textContent.includes('Waiting for Tom')")
        self.ev("window.simStatus.author=true")
        self.wait("document.querySelector('#line').textContent.includes('Tom draws')")
        self.assertFalse(self.ev("LIVE.L.started || tracks.length"))

    def test_keyboard_setup_does_not_go_live(self):
        self.p.locator("#options").press("Enter")
        self.p.locator("#checkMic").press("Space")
        self.wait("document.querySelector('#micCheck').open && tracks.length===1")
        self.p.keyboard.press("Escape")
        self.wait("tracks[0].stopped")
        self.ev("() => {window.open=url=>{window.opened=url;return {focus(){}}}}")
        self.p.locator("#projector").press("Enter")
        self.wait("window.opened && opened.includes('mic=0')")
        self.assertFalse(self.ev("sockets.length || LIVE.L.started || sent.length"))

    def test_retry_does_not_clear_or_submit_the_board(self):
        self.ev("window.deny=true")
        self.p.click("#go")
        self.wait("LIVE.L.trouble==='blocked' && !LIVE.L.on && LIVE.L.sid")
        self.assertTrue(self.p.is_visible('#type'))
        self.assertFalse(self.ev("document.activeElement.id==='type'"))
        self.p.keyboard.press("s")
        self.assertIn("allow", self.p.locator("#ptr").inner_text())
        self.ev("window.deny=false")
        self.p.click("#micAction")
        self.wait("LIVE.L.on && STT.stats().state==='listening'")
        self.assertEqual(self.ev("LIVE.L.sid"), "old")
        self.assertFalse(self.p.is_visible("#type"))
        self.assertEqual(self.ev("sent.length"), 0)
        self.p.select_option("#inputSource", "usb")
        self.wait("LIVE.L.micLabel==='USB Headset' && STT.stats().state==='listening'")
        self.assertEqual(self.ev("tracks.filter(t=>!t.stopped).length"), 1)
        self.assertEqual(self.ev("LIVE.L.sid"), "old")

    def test_all_openings_match_their_surface_and_can_be_disabled(self):
        self.p.emulate_media(reduced_motion="no-preference")
        self.p.goto("http://127.0.0.1:8351/?go=1&clean=1&mic=0")
        self.wait("window.LIVE && LIVE.L.sid && !document.querySelector('#firstInk').hidden")
        seen = set()
        for look in self.ev("BOARD.LOOKS"):
            active = self.p.evaluate("""look => {
                BOARD.setTheme(look);
                const host = document.getElementById('firstInk');
                const groups = [...host.querySelectorAll('svg > g')].filter(
                  g => getComputedStyle(g).display !== 'none');
                return groups.map(g => [
                  g.getAttribute('class'), g.getBBox().width,
                  g.getAnimations({subtree:true}).length
                ]);
            }""", look)
            self.assertEqual(len(active), 1, look)
            name, width, motion = active[0]
            self.assertGreater(width, 45, look)
            self.assertGreater(motion, 0, look)
            seen.add(name)
        self.assertEqual(len(seen), len(self.ev("BOARD.LOOKS")))
        self.p.goto("http://127.0.0.1:8351/?go=1&clean=1&mic=0&opening=off")
        self.wait("window.LIVE && LIVE.L.openingSid")
        self.assertFalse(self.p.locator("#firstInk").is_visible())

    def test_automatic_openings_use_the_room_drawing_and_yield_to_ink(self):
        self.p.goto("http://127.0.0.1:8351/?go=1&clean=1&mic=0")
        self.wait("window.LIVE && LIVE.L.openingSid")
        for name in ("harbour", "hills", "flight", "tale", "sunrise", "marker"):
            self.p.evaluate("""opening => {
              window.sid = opening;
              window.queuedOps = [{op:{op:'look',name:'whiteboard',opening,over:0}}];
            }""", name)
            self.wait(f"LIVE.L.openingSid === '{name}'")
            self.assertEqual(self.ev("""[...document.querySelectorAll('#firstInk svg > g')]
                .filter(g => getComputedStyle(g).display !== 'none')
                .map(g => g.getAttribute('class'))"""), [name])
        self.p.emulate_media(reduced_motion="reduce")
        self.ev("window.queuedOps = [{op:{op:'look',name:'whiteboard',opening:'harbour',over:0}}]")
        self.wait("document.querySelector('#firstInk').dataset.opening === 'harbour'")
        self.assertEqual(self.ev("document.querySelector('#firstInk').getAnimations({subtree:true}).length"), 0)
        self.ev("window.queuedOps = [{op:{op:'add',kind:'art',id:'sun',svg:\"<svg><circle cx='30' cy='30' r='10'/></svg>\"}}]")
        self.wait("document.querySelector('#firstInk').hidden")

    def test_opening_yields_once_even_if_the_connection_stalls(self):
        self.p.emulate_media(reduced_motion="reduce")
        self.p.goto("http://127.0.0.1:8351/?go=1&clean=1&mic=0")
        self.wait(
            "window.LIVE && LIVE.L.sid && !document.querySelector('#firstInk').hidden"
        )
        self.assertEqual(self.ev(
            "document.querySelector('#firstInk').getAnimations({subtree:true}).length"
        ), 0)
        self.ev(
            """() => {window.queuedOps=[{op:{op:'look',name:'chalk'}},{op:{op:'title',text:'A calm board'}}]}"""
        )
        self.wait("document.querySelector('#firstInk').hidden")
        self.ev("() => {window.fetch=async()=>{throw Error('simulated interruption')}}")
        self.wait("LIVE.L.connBad > 0")
        self.assertFalse(self.p.locator("#firstInk").is_visible())
        self.assertIn("A calm board", self.p.locator("#slides").text_content())

    def test_reply_that_wraps_fits_on_the_audience_screen(self):
        self.p.goto("http://127.0.0.1:8351/?go=1&clean=1&mic=0")
        self.wait("window.LIVE && LIVE.L.sid")
        self.ev("""async () => {
          BOARD.apply({op:'look',name:'night',over:0});
          await document.fonts.ready;
          BOARD.apply({op:'add',kind:'text',id:'answer',at:'bottom',aside:true,
                       card:'veil',size:'large',fast:true,text:'Got it. Keeping the order as it is.'});
        }""")
        self.wait("document.querySelector('.thing.aside')?.offsetHeight > 0")
        self.assertTrue(self.ev("""() => {
          const a = document.querySelector('.thing.aside');
          return a.offsetTop + a.offsetHeight <= a.parentElement.clientHeight;
        }"""))

    def test_typing_and_bottom_reply_clear_the_controls(self):
        self.f.start()
        self.ev("""() => {
          BOARD.apply({op:'add',kind:'text',id:'answer',text:'Here you go.',at:'bottom',card:'veil'});
          Object.assign(LIVE.L,{audioAt:performance.now()-12000, soundAt:0});
        }""")
        self.assertFalse(self.ev("LIVE.trouble()?.[0] === 'microphone silent'"))
        self.ev("LIVE.L.audioAt = performance.now() - 21000")
        self.assertTrue(self.ev("LIVE.trouble()?.[0] === 'microphone silent'"))
        self.p.keyboard.press("t")
        self.wait("""() => {
          const bottom = document.querySelector('.bottom-reply').getBoundingClientRect().bottom;
          return bottom > 0 && bottom < document.querySelector('#type').getBoundingClientRect().top;
        }""")
        self.assertFalse(self.ev("LIVE.trouble()?.[0] === 'microphone silent'"))
        self.p.fill("#type", "a little higher")
        self.p.keyboard.press("Enter")
        self.p.keyboard.press("Escape")
        self.assertFalse(self.ev("LIVE.trouble()?.[0] === 'microphone silent'"))

    def test_examples_and_typing_work_without_a_microphone(self):
        self.p.emulate_media(reduced_motion="reduce")
        self.p.set_viewport_size({"width": 375, "height": 760})
        self.browser_mic()
        p = self.p
        first = p.inner_text("#nextTip")
        p.locator("#nextTip").focus()
        p.keyboard.press("Enter")
        self.assertNotEqual(first, p.inner_text("#nextTip"))
        self.assertFalse(self.ev("LIVE.L.started || sent.length || tracks.length"))
        self.assertFalse(self.ev("document.documentElement.scrollWidth > innerWidth"))
        p.click("#options")
        p.click("#show")
        self.wait("LIVE.L.sid")
        self.ev("LIVE.panel()")
        self.assertEqual(p.inner_text("#note"), "")
        self.assertIn("Coming Soon", self.ev("getComputedStyle(document.querySelector('#bar')).fontFamily"))
        p.click("[data-a=type]")
        p.fill("#type", "Tom, trace the route.")
        p.click("#writeLine [type=submit]")
        self.wait("sent.some(s=>s.typed && s.text==='Tom, trace the route.')")
        p.click("#closeLine")
        self.assertFalse(p.is_visible("#writeLine"))
        self.assertFalse(self.ev("LIVE.L.on || tracks.length"))

    def test_first_screen_and_full_window_controls(self):
        p = self.p
        self.assertFalse(p.locator("#bar").is_visible())
        self.assertFalse(p.locator("#hud").is_visible())
        self.assertEqual(p.locator("#start :is(input,textarea)").count(), 0)
        self.assertIn("Coming Soon", self.ev("getComputedStyle(document.getElementById('line')).fontFamily"))
        p.click("#go")
        self.wait("LIVE.L.sid && document.querySelector('#bar.up')")
        self.assertTrue(self.ev("""() => {
          const box = document.querySelector('#stage').getBoundingClientRect();
          return box.width === innerWidth && box.height === innerHeight;
        }"""))
        p.click('#bar [data-a="full"]')
        self.wait("!!document.fullscreenElement")
        self.assertEqual(p.inner_text('#bar [data-a="full"]'), "Exit full screen")
        p.keyboard.press("f")
        self.wait("!document.fullscreenElement")
        p.click('#bar [data-a="type"]')
        p.fill('#type', 'keep this drawing')
        p.keyboard.press('Enter')
        p.keyboard.press('Escape')
        self.wait("sent.some(s=>s.text==='keep this drawing' && s.typed)")
        self.assertFalse(p.locator("#type").is_visible())
        self.wait("!document.querySelector('#bar.up')", timeout=6500)
        p.mouse.move(240, 270)
        self.wait("!!document.querySelector('#bar.up')")
        p.click('#bar [data-a="finish"]')
        self.assertTrue(self.ev("LIVE.L.on && !LIVE.L.ended"))
        self.assertFalse(p.is_visible("#panel"))
        p.keyboard.press("Escape")
        self.assertFalse(p.is_visible("#endChoice"))
        self.assertTrue(self.ev("LIVE.L.on && !LIVE.L.ended"))

    def test_words_and_restart_after_end(self):
        self.browser_mic()
        self.p.click("#go")
        self.wait("LIVE.L.sid && document.querySelector('#bar.up')")
        self.p.click('[data-a="words"]')
        self.assertEqual(self.p.get_attribute('#capt', 'aria-pressed'), 'true')
        self.p.keyboard.press('c')
        self.assertEqual(self.p.get_attribute('[data-a="words"]', 'aria-pressed'), 'false')
        self.p.click('[data-a="finish"]')
        self.p.click('#keepGoing')
        self.assertEqual(self.ev('sid'), 'old')
        self.p.keyboard.press('n')
        self.p.click('#finish')
        self.wait("sid==='new' && LIVE.L.ended && !LIVE.L.started && !LIVE.L.on")
        self.assertFalse(self.p.is_visible('#panel'))
        self.assertTrue(self.p.is_visible('#go'))
        self.p.click('#go')
        self.wait("LIVE.L.sid==='new' && !LIVE.L.ended && LIVE.L.on")
        self.assertFalse(self.p.is_visible('#endChoice'))

    def test_explanations_and_styles_stay_on_the_same_page(self):
        p = self.p
        self.wait("document.querySelector('#privacyHint').textContent.length > 0")
        self.assertFalse(p.is_visible('#privacyHint'))
        p.hover('#priv')
        self.assertFalse(p.is_visible('#helpBubble'))
        p.wait_for_selector('#helpBubble')
        self.assertIn('only on this computer', p.inner_text('#helpBubble'))
        p.hover('#projector')
        self.wait("document.querySelector('#helpBubble:not([hidden])')?.textContent.includes('Zoom')")
        p.click('#way')
        self.assertTrue(p.is_visible('#ways'))
        self.assertFalse(self.ev("document.querySelector('#ways').matches(':modal')"))
        self.assertFalse(p.is_visible('#helpBubble'))
        p.click('#way')
        self.assertFalse(p.is_visible('#ways'))
        self.assertFalse(self.ev('LIVE.L.started || tracks.length'))

    def test_audio_can_be_disabled_separately(self):
        self.ev("""() => {
          window.feedStatus={record_key:'take'};
          window.recorders=[];
          window.MediaRecorder=class {constructor(){recorders.push(this)}};
        }""")
        self.p.click('#options')
        self.p.click('#saveAudio')
        self.assertEqual(self.p.get_attribute('#saveAudio', 'aria-pressed'), 'false')
        self.assertEqual(self.p.get_attribute('#priv', 'aria-pressed'), 'false')
        self.f.start()
        self.wait("LIVE.L.st.record_key === 'take'")
        self.assertFalse(self.ev('recorders.length || LIVE.L.recordAudio'))

    def test_recent_talk_and_private_mode_on_home_screen(self):
        self.browser_mic()
        self.ev("""() => {
          const get = window.fetch;
          window.fetch = async (path, opts) => {
            const body = JSON.parse(opts?.body || '{}');
            if (path === 'private') return Response.json({private:body.on});
            if (path === 'recent') return Response.json({talk:'now',
              items:[{id:'past',title:'Planets',slides:2,ended:100,pdf:'ready'}]});
            if (path === 'new') window.restored = body;
            return get(path, opts);
          };
        }""")
        self.assertEqual(self.p.get_attribute('#priv', 'aria-pressed'), 'false')
        self.assertIn('Ultra privacy mode', self.p.inner_text('#priv'))
        self.assertEqual(self.p.inner_text('#priv b'), 'Off')
        self.p.click('#priv')
        self.wait("LIVE.L.st.private")
        self.assertEqual(self.p.inner_text('#priv b'), 'On')
        self.assertIn('No local history', self.p.inner_text('#helpBubble'))
        self.assertTrue(self.p.is_visible('#helpBubble'))
        self.assertFalse(self.p.is_visible('#recent'))
        self.p.click('#priv')
        self.p.wait_for_selector('#recent button')
        self.assertIn('only on this computer', self.p.inner_text('#helpBubble'))
        self.assertIn('Planets', self.p.inner_text('#recent'))
        self.assertEqual(self.p.get_attribute('#recent a', 'href'), 'deck.pdf?talk=past')
        self.p.click('#recent button')
        self.wait("LIVE.L.started && LIVE.L.on")
        self.assertEqual(self.ev('restored'), {'talk':'now','resume':'past'})

    def test_projector_fullscreen_and_private_elements(self):
        self.p.goto("http://127.0.0.1:8351/?go=1&clean=1&mic=1&keep=1&cap=1")
        self.wait("window.LIVE && LIVE.L.sid")
        self.p.mouse.dblclick(450, 260)
        self.wait("!!document.fullscreenElement")
        self.ev("document.exitFullscreen()")
        self.wait("!document.fullscreenElement")
        self.p.keyboard.press("f")
        self.wait("!!document.fullscreenElement")
        self.p.keyboard.press("f")
        self.wait("!document.fullscreenElement")
        self.p.set_viewport_size({"width": 570, "height": 910})
        self.p.keyboard.press("s")
        self.p.keyboard.press("Space")
        self.assertEqual(self.ev("tracks.length"), 0)
        self.assertEqual(self.ev("document.querySelector('#stage').offsetHeight"), 910)
        for selector in (
            "#note",
            "#panel",
            "#hud",
            "#cap",
            "#bar",
            "#start",
            "#micCheck",
        ):
            self.assertFalse(self.p.locator(selector).is_visible())

    def test_projector_can_join_after_private_style_choice(self):
        self.ev("""() => {
          window.testBus = new BroadcastChannel('telestrator-look');
          testBus.onmessage = e => window.received = e.data;
        }""")
        initial = self.ev("BOARD.look()")
        self.p.click("#way")
        self.assertEqual(self.p.locator("#looksGrid [data-look]").count(), len(self.ev("BOARD.LOOKS")) + 1)
        self.p.click(".lk[data-look='storybook']")
        self.wait("window.received && BOARD.look() === received.look")
        chosen = self.ev("BOARD.look()")
        self.assertNotEqual(initial, chosen)
        self.assertEqual(chosen, "storybook")
        # A starting look is shown on the projector but not pinned there: the author may still change it.
        self.assertEqual(self.ev("received"), {"look": chosen, "start": True})
        self.assertFalse(self.ev("LIVE.L.pinned"))
        self.ev("window.received = null; testBus.postMessage({request:true})")
        self.wait("!!window.received")
        self.assertEqual(self.ev("received"), {"look": chosen, "start": True})
        self.ev("testBus.close()")

    def test_muted_meeting_key_does_not_start_a_board_mic(self):
        self.p.click("#options")
        self.p.click("#show")
        self.p.keyboard.press("Meta+Space")
        self.p.keyboard.press("Control+m")
        self.assertFalse(self.ev("LIVE.L.on || LIVE.L.sound || tracks.length"))

    def fake_display(self):
        self.ev("""() => {
          window.holds=[]; window.dropLater=false;
          Object.defineProperty(navigator,'wakeLock',{configurable:true,value:{
            async request(kind){
              if(kind!=='screen') throw Error('wrong lock');
              let lock=new EventTarget(); lock.released=false;
              lock.release=async()=>{lock.released=true;lock.dispatchEvent(new Event('release'))};
              holds.push(lock);
              if(window.dropLater) await new Promise(r=>window.admit=r);
              return lock;
            }
          }});
        }""")

    def test_wake_lock_single_held_reacquired_and_released(self):
        self.fake_display()
        self.assertEqual(self.ev("holds.length"), 0)
        self.f.start()
        self.wait("holds.length===1")
        self.ev("() => { for(let i=0;i<4;i++) dispatchEvent(new Event('focus')); }")
        self.assertEqual(self.ev("holds.length"), 1)
        self.p.keyboard.press("Space")
        self.assertFalse(self.ev("LIVE.L.on || holds[0].released"))
        self.ev("holds[0].release()")
        self.wait("holds.length===2 && !holds[1].released")
        self.ev("""() => {
          Object.defineProperty(document,'visibilityState',{configurable:true,value:'hidden'});
          document.dispatchEvent(new Event('visibilitychange'));
        }""")
        self.wait("holds[1].released")
        self.ev("""() => {
          delete document.visibilityState;
          document.dispatchEvent(new Event('visibilitychange'));
          document.dispatchEvent(new Event('resume'));
        }""")
        self.wait("holds.length===3")
        self.assertEqual(self.ev("tracks.length"), 1)
        self.assertFalse(self.ev("LIVE.L.on"))
        self.p.click('[data-a="finish"]')
        self.p.click("#finish")
        self.wait("holds[2].released && LIVE.L.ended && !LIVE.L.started")
        self.p.click("#options")
        self.p.click("#show")
        self.wait("holds.length===4 && !LIVE.L.on && !LIVE.L.ended")
        self.assertEqual(self.ev("tracks.length"), 1)

    def test_late_lock_after_pagehide_and_return_leave_mic_off(self):
        self.fake_display()
        self.ev("window.dropLater=true")
        self.f.start()
        self.ev("""() => {
          dispatchEvent(new PageTransitionEvent('pagehide',{persisted:true}));
          dropLater=false; admit();
        }""")
        self.wait("holds[0].released && tracks.every(t=>t.stopped) && !LIVE.L.on")
        self.ev("dispatchEvent(new PageTransitionEvent('pageshow',{persisted:true}))")
        self.wait("holds.length===2 && !holds[1].released")
        self.assertEqual(self.ev("tracks.length"), 1)

    def test_visibility_aborts_a_stuck_feed_and_preserves_the_board(self):
        self.f.start()
        self.ev("""() => {
          window.queuedOps=[{op:{op:'title',text:'Still here'}}];
        }""")
        self.wait("BOARD.state.slides[0]?.title === 'Still here'")
        self.ev("""() => {
          window.f0=fetch; window.attempt=0;
          window.fetch=(path,opt={})=>{
            if(path.startsWith('feed?')){
              attempt++;
              if(attempt===1) return new Promise((resolve,reject)=>{
                opt.signal.addEventListener('abort',()=>reject(Error('lost link')));
              });
              if(attempt===2) return Promise.resolve({ok:true,json:async()=>({error:'oops'})});
            }
            return f0(path,opt);
          };
        }""")
        self.wait("window.attempt===1")
        self.ev("dispatchEvent(new Event('online'))")
        self.wait("LIVE.L.connBad > 0")
        self.assertEqual("Still here", self.ev("BOARD.state.slides[0].title"))
        self.ev("""() => {
          window.queuedOps=[{op:{op:'add',id:'ok',kind:'text',text:'Back online'}}];
          document.dispatchEvent(new Event('resume'));
        }""")
        self.wait("!LIVE.L.connBad && !!BOARD.state.slides[0].things.ok")
        self.assertEqual("Still here", self.ev("BOARD.state.slides[0].title"))
        self.assertEqual(self.ev("tracks.length"), 1)

    def test_no_mic_takeover_after_server_replacement(self):
        self.f.start()
        self.ev("""() => {
          LIVE.L.instance='old-process';
          const saved=window.fetch;
          window.fetch=(path,opts)=>path.startsWith('feed?')
            ? saved(path,opts).then(async r=>{
              const data=await r.json();return {ok:true,json:async()=>({...data,instance:'other-process',sid:'new-room'})}
            }) :saved(path,opts);
        }""")
        self.wait("LIVE.L.sid==='new-room' && !LIVE.L.on && tracks[0].stopped")
        self.assertEqual(self.ev("tracks.length"), 1)
        self.p.keyboard.press("Space")
        self.wait("LIVE.L.on && tracks.length===2")

    def test_default_recorder_only_follows_live_mic(self):
        self.p.goto("http://127.0.0.1:8351/?stt=live&engine=openai")
        self.ev("""() => {
          window.feedStatus={record_key:'take'}; window.recorders=[];
          window.MediaRecorder=class{
            constructor(stream){this.stream=stream;recorders.push(this)}
            start(){this.state='recording'}
            stop(){this.state='inactive'}
          };
        }""")
        self.p.click("#way")
        self.p.keyboard.press("Escape")
        self.assertEqual(self.ev("tracks.length"), 0)
        self.f.start()
        self.wait("recorders.length===1 && recorders[0].state==='recording'")
        self.p.keyboard.press("Space")
        self.wait("tracks.every(t=>t.stopped) && recorders[0].state==='inactive'")

    def install_display(self):
        self.ev("""() => {
          window.picks = [];
          window.PresentationRequest = class {
            constructor([url]) { this.url = url; }
            start() {
              if (window.castError) return Promise.reject(new DOMException('picker', castError));
              return new Promise(resolve => {
                const link = new EventTarget();
                link.terminate = () => { link.done = true; link.dispatchEvent(new Event('terminate')); };
                picks.push({url:this.url, link, connect:()=>resolve(link)});
              });
            }
          };
        }""")

    def test_cast_before_start_then_stop_in_talk(self):
        self.install_display()
        self.p.locator("#cast").press("Enter")
        self.assertTrue(self.p.locator("#cast").is_disabled())
        self.ev("document.getElementById('cast').click()")
        self.assertEqual(self.ev("picks.length"), 1)
        self.assertEqual(self.ev("picks[0].url"), "http://127.0.0.1:8351/?go=1&clean=1&mic=0")
        self.assertTrue(self.ev("!LIVE.L.started && tracks.length===0 && !requests.length"))
        self.ev("picks[0].connect()")
        self.wait("document.querySelector('#cast').ariaPressed==='true'")
        self.p.click("#go")
        self.wait("LIVE.L.on && LIVE.L.sid")
        live = self.p.locator('[data-a="cast"]')
        self.assertEqual(live.inner_text(), "Stop casting")
        live.click()
        self.assertTrue(self.ev("picks[0].link.done && LIVE.L.on"))
        self.p.keyboard.press("Space")
        self.assertTrue(self.ev("!LIVE.L.on && picks.length===1"))
        self.p.keyboard.press("Space")
        live.click()
        self.ev("picks[1].connect()")
        self.ev("picks[1].link.dispatchEvent(new Event('close'))")
        self.assertEqual(live.inner_text(), "Cast")
        self.assertTrue(self.ev("LIVE.L.on && !LIVE.L.ended"))

    def test_cast_cannot_reopen_after_end(self):
        self.install_display()
        self.p.click("#go")
        self.wait("LIVE.L.started && LIVE.L.sid")
        self.p.click('[data-a="cast"]')
        self.p.click('[data-a="finish"]')
        self.p.click("#finish")
        self.ev("picks[0].connect()")
        self.wait("picks[0].link.done")
        self.assertTrue(self.ev("LIVE.L.ended && !LIVE.L.on"))

    def test_cancel_cast_quietly_and_offer_a_tab_if_no_display(self):
        self.install_display()
        self.ev("window.castError='NotAllowedError'")
        self.p.click("#cast")
        self.assertFalse(self.p.locator("#castHelp").is_visible())
        self.ev("window.castError='NotFoundError'")
        self.p.click("#cast")
        self.assertTrue(self.p.locator("#castTab").is_visible())
        self.assertEqual(self.ev("document.querySelector('#castTab').href"),
                         "http://127.0.0.1:8351/?go=1&clean=1&mic=0")
        self.p.keyboard.press("Escape")
        self.assertTrue(self.ev("!LIVE.L.started && tracks.length===0"))

    def test_phone_mirror_mode_keeps_microphone_and_tap_restores_controls(self):
        self.p.set_viewport_size({"width": 375, "height": 680})
        self.p.add_init_script("""window.PresentationRequest=undefined;
          Object.defineProperty(navigator,'userAgent',{value:'Android'});""")
        self.p.reload()
        self.p.click("#cast")
        self.assertIn("Google Home", self.p.inner_text("#castSteps"))
        self.p.click("#castHide")
        self.p.click("#go")
        self.wait("LIVE.L.on && LIVE.L.sid")
        self.assertFalse(self.p.locator("#bar").is_visible())
        self.assertFalse(self.p.locator("#panel").is_visible())
        self.p.mouse.click(100,100)
        self.assertTrue(self.p.locator("#bar").is_visible())
        self.assertTrue(self.ev("LIVE.L.on && tracks.length===1"))

    def test_iphone_offers_screen_mirroring_without_picking_a_display(self):
        self.p.add_init_script("Object.defineProperty(navigator,'userAgent',{value:'iPhone'})")
        self.p.reload()
        self.assertEqual(self.p.inner_text("#cast"), "AirPlay")
        self.p.click("#cast")
        self.assertIn("Screen Mirroring", self.p.inner_text("#castSteps"))
        self.assertFalse(self.p.locator("#castTab").is_visible())
        self.p.click("#castDone")
        self.assertTrue(self.ev("!LIVE.L.started && tracks.length===0"))

    def test_open_projector_again_focuses_without_reloading(self):
        self.ev("""() => {
          window.opens=0;window.focuses=0;
          window.open=()=>{opens++;return {closed:false,location:location,LIVE:{L:{clean:true}},focus:()=>focuses++}};
        }""")
        self.assertFalse(self.p.is_visible("#extras"))
        self.p.click("#projector")
        self.p.click("#projector")
        self.assertEqual(self.ev("[opens,focuses]"), [1, 2])

    def test_extended_board_outage_pauses_mic_and_restores_only_the_display(self):
        self.fake_display()
        self.f.start()
        self.ev("""() => {
          window.original=fetch;
          window.fetch=(p,o)=>p.startsWith('feed?') ? Promise.reject(Error('offline')) : original(p,o);
        }""")
        self.wait("LIVE.L.connBad>0")
        self.ev("""() => {
          LIVE.L.connBad=performance.now()-21000;
          document.dispatchEvent(new Event('resume'));
        }""")
        self.wait("!LIVE.L.on && LIVE.L.offline && tracks[0].stopped && holds[0].released")
        self.ev("""() => {
          window.fetch=original;
          dispatchEvent(new Event('online'));
        }""")
        self.wait("!LIVE.L.offline && !LIVE.L.connBad && holds.length===2")
        self.assertFalse(self.ev("LIVE.L.on"))
        self.assertEqual(self.ev("tracks.length"), 1)

    def test_selected_mic_service_failure_never_opens_default_recognition(self):
        self.ev("""() => {
          window.browserRecognition=false;
          window.SpeechRecognition=class {constructor(){window.browserRecognition=true}};
          LIVE.L.micId='usb';
        }""")
        self.f.start()
        self.ev("sockets[0].emit({type:'error',error:{code:'invalid_request_error'}})")
        self.wait("!LIVE.L.on && tracks[0].stopped")
        self.assertFalse(self.ev("window.browserRecognition"))
        self.assertEqual(self.ev("LIVE.L.trouble"), "service")

    def test_slow_board_skips_obsolete_partials_but_never_skips_a_final(self):
        self.f.start()
        self.ev("""async () => {
          const real=fetch;
          window.fetch=async(path,options)=>{
            if(path==='say'&&!window.blocked){
              window.blocked=true;
              await new Promise(r=>window.unblock=r);
            }
            return real(path,options);
          };
          LIVE.say('The',false);
          await new Promise(r=>setTimeout(r,40));
          for (const t of ['The first','The first issue','The first issue is']) {
            LIVE.say(t,false);
            await new Promise(r=>setTimeout(r,145));
          }
          LIVE.say('The first issue is cost.',true);
          LIVE.say('The second is time.',true);
          unblock();
        }""")
        self.wait("sent.filter(v=>v.final).length===2")
        self.assertEqual(self.ev("sent.map(v=>v.text)"), [
            "The", "The first issue is", "The first issue is cost.", "The second is time."
        ])

    def test_old_pages_settle_once_and_still_respond_to_new_ink(self):
        self.p.add_init_script("""const tick=window.setInterval;
          window.setInterval=(fn,ms,...args)=>{
            if(fn.name==='rest'&&ms===500){window.settle=fn;return 0}
            return tick(fn,ms,...args);
          };
        """)
        self.p.goto("http://127.0.0.1:8351/?go=1&clean=1&mic=0")
        self.wait("window.settle && window.LIVE?.L.sid")
        self.ev("""() => {
          window.put=op=>BOARD.apply(op,'Tom');
          BOARD.quickly(()=>{
            put({op:'add',kind:'text',id:'a',text:'Earlier'});
            put({op:'slide',title:'Now'});
          });
          window.earlier=BOARD.state.slides[0].things.a.el;
          window.checks=0;
          const original=earlier.getAnimations.bind(earlier);
          earlier.getAnimations=(...args)=>{checks++;return original(...args)};
          settle();settle();settle();
        }""")
        self.assertEqual(self.ev("checks"), 1)
        self.ev("""() => {
          let n=document.createElement('span'); earlier.append(n);
          window.loop=n.animate([{opacity:0},{opacity:1}],{duration:1000,iterations:Infinity});
        }""")
        self.ev("settle(); settle()")
        self.assertEqual(self.ev("checks"), 2)
        self.assertTrue(self.ev("Number.isFinite(loop.effect.getTiming().iterations)"))
        self.ev("put({op:'show',slide:1}); put({op:'show',slide:2}); settle()")
        self.assertGreaterEqual(self.ev("checks"), 3)
