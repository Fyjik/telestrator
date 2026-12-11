"""Test the real board with fake inputs and no service connections."""

import unittest

if __package__:
    from . import test_speech_browser as speech
else:
    import test_speech_browser as speech


@unittest.skipIf(not speech.sync_playwright, "Requires Playwright with Chromium")
class Attention(unittest.TestCase):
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
        self.ev, self.wait, self.p = f.run_js, f.wait, f.page
        self.ev("""() => {
          window.ink = op => BOARD.apply(op,'Tom');
          BOARD.reset();
          BOARD.quickly(()=>{
            ink({op:'add',kind:'text',id:'a',at:[25,36],text:'Before'});
            ink({op:'add',kind:'text',id:'b',at:[105,36],text:'After'});
          });
          window.sheet=BOARD.state.slides[0];
        }""")

    def test_erased_stroke_releases_label_position(self):
        y = self.ev("""() => {
          BOARD.quickly(()=>{
            ink({op:'draw',id:'board',shapes:[{s:'text',p:[19,45],t:'x',id:'var'}]});
            ink({op:'erase',ids:['board.var']});
            ink({op:'draw',id:'board',shapes:[{s:'text',p:[19,45],t:'9',id:'value'}]});
          });
          return +sheet.things.board.shapes.value.querySelector('text').getAttribute('y');
        }""")
        self.assertEqual(y, 45)

    def test_draw_into_existing_cells(self):
        # Two separate draw calls, as when the class suggests values later.
        values = self.ev("""() => {
          BOARD.reset();
          BOARD.quickly(()=>{
            ink({op:'look',name:'neon'});
            ink({op:'title',text:'How many axes?'});
            const cells=Array.from({length:12},(_,i)=>[85+i%4*6,36+Math.floor(i/4)*6]);
            ink({op:'draw',id:'board',shapes:cells.map(([x,y],i)=>({
              s:'rect',id:'box'+i,p:[x,y,6,6],c:'sky'
            }))});
            ink({op:'draw',id:'board',shapes:cells.map(([x,y],i)=>({
              s:'text',id:'entry'+i,p:[x+3,y+3],t:String(i+1)
            }))});
          });
          const g=BOARD.state.slides[0].things.board.g;
          return [...g.querySelectorAll('text')].map(e=>[
            Number(e.getAttribute('x')),Number(e.getAttribute('y'))
          ]);
        }""")
        self.assertEqual(len(values), 12)
        for i, (x, y) in enumerate(values):
            self.assertAlmostEqual(x, 88 + i % 4 * 6, delta=0.01)
            self.assertAlmostEqual(y, 39 + i // 4 * 6, delta=0.01)

    def test_credits_follow_the_surface_and_can_be_omitted(self):
        self.ev("""() => {
            BOARD.quickly(()=>{
              ink({op:'look',name:'chalk'});
              ink({op:'add',kind:'image',id:'photo',credit:'long archival data',byline:''});
              ink({op:'add',kind:'image',id:'shown',credit:'long archival data',byline:'Museum · 1927'});
              ink({op:'add',kind:'image',id:'legacy',credit:'Old credit'});
            });
        }""")
        self.assertEqual(self.ev("sheet.things.photo.credit.textContent"), "")
        self.assertEqual(
            self.ev("getComputedStyle(sheet.things.photo.credit).display"), "none"
        )
        self.assertEqual(
            self.ev("sheet.things.shown.credit.textContent"), "Museum · 1927"
        )
        self.assertEqual(
            self.ev("sheet.things.legacy.credit.textContent"), "Old credit"
        )
        for look in ("chalk", "lecture", "neon"):
            self.ev("BOARD.quickly(()=>ink({op:'look',name:'" + look + "'}))")
            self.assertTrue(
                self.ev(
                    "getComputedStyle(sheet.things.shown.credit).fontFamily === getComputedStyle(document.body).fontFamily"
                )
            )
        self.ev("ink({op:'edit',id:'shown',byline:''})")
        self.assertEqual(self.ev("sheet.things.shown.credit.textContent"), "")

    def test_number_belongs_to_its_point(self):
        self.ev("""() => {
          BOARD.state.onChange = v => window.reported = v;
          ink({op:'add', kind:'point', n:1, text:'A numbered point',
            id:'q1', size:'large', at:[14,14]});
          BOARD.fit();
        }""")
        self.wait(
            "window.reported?.boxes?.q1 && sheet.things.q1.bul.querySelector('text')"
        )
        self.assertFalse(any("in q1" in n for n in self.ev("reported.notes")))

    def test_one_light_tracks_new_target(self):
        self.ev("ink({op:'mark',how:'spotlight',on:'a',secs:5})")
        self.wait("sheet.marks[0]?.aperture")
        x = self.ev("sheet.marks[0].aperture[0]")
        self.ev("ink({op:'mark',how:'spotlight',on:'b',dim:true,secs:3})")
        self.wait("sheet.marks[0]?.aperture && !sheet.marks[0].handoff")
        self.assertEqual(self.ev("document.querySelectorAll('.dimmer').length"), 1)
        self.assertGreater(self.ev("sheet.marks[0].aperture[0]"), x)
        self.assertEqual(self.ev("sheet.things.a.el.style.opacity"), "")
        self.ev("ink({op:'unmark',on:'b'})")
        self.wait("!document.querySelector('.dimmer')")

    def test_timed_detail_returns_and_defers_to_new_camera(self):
        self.ev("ink({op:'camera',to:'a',zoom:1.7,for:1})")
        self.assertIn("scale(1.7)", self.ev("sheet.canvas.style.transform"))
        self.wait("!sheet.zoomed && !sheet.canvas.style.transform")
        self.ev("ink({op:'camera',to:'b',zoom:1.4,for:1})")
        self.ev("ink({op:'camera',to:'a',zoom:1.8})")
        self.p.wait_for_timeout(1150)
        self.assertIn("scale(1.8)", self.ev("sheet.canvas.style.transform"))

    def test_leaving_a_detail_restores_saved_page(self):
        self.ev("ink({op:'camera',to:'a',for:5})")
        self.ev("ink({op:'slide',title:'Next'})")
        self.assertFalse(self.ev("sheet.detailTimer || sheet.zoomed"))
        self.ev("ink({op:'show',slide:1})")
        self.assertEqual(self.ev("sheet.canvas.style.transform"), "")

    def test_late_projector_skips_spent_gestures_keeps_current_work(self):
        self.ev("""() => {
          const original=window.fetch;
          window.fetch=async(path,options)=>{
            if (!path.startsWith('feed?')) return original(path,options);
            await new Promise(resolve=>setTimeout(resolve,20));
            const events = [
              {t:1,op:{op:'add',kind:'text',id:'a',text:'Keep this'}},
              {t:2,op:{op:'add',kind:'text',id:'aside',text:'Gone',life:5}},
              {t:3,op:{op:'mark',on:'a',how:'spotlight',secs:5}},
              {t:4,op:{op:'camera',to:'a',for:6}},
              {t:4,op:{op:'fade',id:'a',to:.2,for:4}},
              {t:18,op:{op:'add',kind:'text',id:'b',text:'Just arrived',life:8}}
            ];
            return {ok:true,json:async()=>({sid:'late',seq:6,elapsed:20,
              ops:path.includes('sid=late')?[]:events})};
          };
        }""")
        self.p.click("#show")
        self.wait("LIVE.L.sid==='late' && LIVE.L.seq===6")
        self.ev("window.liveSlide=BOARD.state.slides[0]")
        self.assertEqual(self.ev("Object.keys(liveSlide.things).sort()"), ["a", "b"])
        self.assertFalse(self.ev("liveSlide.marks.length || liveSlide.zoomed"))
        self.assertEqual(self.ev("liveSlide.things.a.el.style.opacity"), "")
