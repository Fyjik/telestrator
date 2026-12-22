"""Test the real board with fake inputs and no service connections."""

import sys
import unittest
from unittest.mock import patch

if __package__:
    from . import test_speech_browser as speech
else:
    import test_speech_browser as speech


with patch.object(sys, "path", [str(speech.ROOT / "slides"), *sys.path]):
    import scenes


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

    def test_placed_lines_can_use_the_space_over_a_picture(self):
        boxes = self.ev("""() => {
          BOARD.quickly(() => {
            ink({op:'look',name:'paper'});
            const line = {op:'add',kind:'text',font:'print',size:1.25,over:true};
            ink({...line,id:'first',at:[10,8],text:'By the rude bridge that arched the flood,'});
            ink({...line,id:'next',at:[10,17],text:'Their flag to April’s breeze unfurled,'});
            ink({...line,id:'narrow',at:[10,50],w:34,text:'Their flag to April’s breeze unfurled,'});
          });
          return ['first','next','narrow'].map(id=>{
            const r = sheet.things[id].el.getBoundingClientRect();
            return {top:r.top,bottom:r.bottom,height:r.height};
          });
        }""")
        a, b, narrow = boxes
        self.assertLess(a["bottom"], b["top"])
        self.assertGreater(narrow["height"], b["height"] * 1.5)

    def test_region_highlight_tracks_a_moving_map_and_leaves_text_alone(self):
        art, _, _ = scenes.map_art(dict(op="add", id="m", of="us mexico border", at=[35, 12],
                                        w=72, color={"United States": "sky", "Mexico": "coral"}))
        self.ev("""art => BOARD.quickly(() => {
            ink(art);
            ink({op:'mark',on:'m.mexico',how:'highlight',stay:true});
            ink({op:'mark',on:'a',how:'highlight',stay:true});
        })""", art)
        self.wait("sheet.marks[0]?.g.querySelector('clipPath path')")
        self.assertFalse(self.ev("sheet.marks[1].g.hasAttribute('clip-path')"))
        self.ev("""() => {
            window.aligned = () => {
                const m=sheet.marks[0], g=m.g, mask=g.querySelector('clipPath path');
                const region=sheet.things.m.shapes.mexico.querySelector('path[data-region]');
                if (!mask || g.getAttribute('clip-path')!=='url(#'+mask.parentNode.id+')' ||
                    mask.getAttribute('d')!==region.getAttribute('d')) return false;
                const a=region.getScreenCTM(), b=g.getScreenCTM().multiply(mask.transform.baseVal.getItem(0).matrix);
                return ['a','b','c','d','e','f'].every(k=>Math.abs(a[k]-b[k])<0.02);
            };
            window.oldLeft=sheet.things.m.svg.getBoundingClientRect().left;
            window.maskId=sheet.marks[0].clipId;
        }""")
        self.wait("aligned()")
        self.ev("BOARD.quickly(()=>ink({op:'move',id:'m',at:[65,10],w:58}))")
        self.wait("Math.abs(sheet.things.m.svg.getBoundingClientRect().left-oldLeft)>20 && aligned()")
        self.ev("ink({op:'unmark',on:'m.mexico'})")
        self.wait("!document.getElementById(maskId)")
        self.ev("ink({op:'mark',on:['m.united-states','m.mexico'],how:'scribble',stay:true})")
        self.wait("sheet.marks.at(-1).g.querySelectorAll('clipPath path').length===2")

    def test_routes_added_later_leave_town_names_clear(self):
        towns = ["Boston", "Lexington, Massachusetts", "Concord, Massachusetts"]
        art, _, frame = scenes.map_art(dict(op="add", id="m", w=105, at=[15, 23],
                                             of=[-71.46, 42.25, -70.9, 42.57], cities=towns[::-1]))
        routes = [{"from": a, "to": b} for a, b in zip(towns, towns[1:])]
        layer, warning = scenes.map_draw(dict(op="draw", id="m", routes=routes), frame)
        self.assertIsNone(warning)
        self.ev("""ops => {
            BOARD.reset();
            BOARD.quickly(()=>ops.forEach(ink));
            window.sheet=BOARD.state.slides[0];
        }""", [art, layer])
        self.ev("document.fonts.ready")
        self.wait("""() => {
            const svg=sheet.things.m.svg;
            const labels=[...svg.querySelectorAll('text')].map(t=>t.getBoundingClientRect());
            const lines=[...svg.querySelectorAll('[data-route] path')];
            return labels.length===3 && lines.length>=2 && lines.every(line=>{
                const m=line.getScreenCTM();
                for(let i=0; i<=50; i++) {
                    const p=line.getPointAtLength(line.getTotalLength()*i/50).matrixTransform(m);
                    if(labels.some(r=>p.x>r.left && p.x<r.right && p.y>r.top && p.y<r.bottom)) return false;
                }
                return true;
            });
        }""")

    def test_captions_under_unequal_bars_keep_their_column(self):
        self.ev("""() => BOARD.quickly(()=>ink({
          op:'add',kind:'sketch',id:'bars',at:[11,50],w:54,box:[54,32],shapes:[
            {s:'rect',p:[2,1,25,25]}, {s:'rect',p:[41,23.5,2.5,2.5]},
            {s:'text',p:[14,30],t:'U.S.',size:3}, {s:'text',p:[42,30],t:'Mozambique',size:3}
          ]}))""")
        self.ev("document.fonts.ready")
        self.wait("""() => {
          const svg=sheet.things.bars.svg;
          const [a,b]=[...svg.querySelectorAll('text')].map(e=>e.getBoundingClientRect());
          const bottom=Math.max(...[...svg.querySelectorAll('path')].map(p=>p.getBoundingClientRect().bottom));
          return a.right+4 < b.left && Math.min(a.top,b.top) > bottom-3;
        }""")

    def test_border_cities_added_later_stay_legible_in_geographic_order(self):
        art, _, frame = scenes.map_art(dict(op="add", id="m", of="us mexico border", w=105,
                                             color={"United States": "sky", "Mexico": "coral"},
                                             cities=["San Diego", "El Paso", "Laredo"]))
        layer, _ = scenes.map_draw(dict(op="draw", id="m", cities=["Tijuana", "Ciudad Juárez", "Nuevo Laredo"]), frame)
        self.ev("""ops => {
            BOARD.reset();
            BOARD.quickly(()=>ops.forEach(ink));
            window.sheet=BOARD.state.slides[0];
        }""", [art, layer])
        self.ev("document.fonts.ready")
        self.wait("""() => {
            const svg=sheet.things.m.svg, parts=sheet.things.m.shapes;
            const box=e=>e.getBoundingClientRect(), labels=[...svg.querySelectorAll('text')].map(box);
            const dots=[...svg.querySelectorAll('circle[data-city]')].map(box);
            const apart=(a,b)=>a.right<=b.left||b.right<=a.left||a.bottom<=b.top||b.bottom<=a.top;
            const label=id=>box(parts[id].querySelector('text'));
            return dots.length===6 && labels.length===8 && labels.every((l,i)=>l.width>0 &&
              [...labels.slice(i+1),...dots].every(o=>apart(l,o))) &&
              label('el-paso').top<label('ciudad-juarez').top &&
              label('san-diego').top<label('tijuana').top &&
              label('nuevo-laredo').left<label('laredo').left;
        }""")

    def test_a_city_name_prefers_its_own_side_of_a_border(self):
        art, warning, _ = scenes.map_art(dict(op="add", id="m", of=[-118, 24, -96, 35], w=120,
                                              at=[20, 17], color={"Mexico": "orange", "United States": "teal"},
                                              cities=["Tijuana", "Ciudad Juárez", "Nuevo Laredo"]))
        self.assertIsNone(warning)
        self.ev("""art => {
            BOARD.reset();
            BOARD.quickly(()=>{ ink({op:'look',name:'paper'}); ink(art); });
            window.sheet=BOARD.state.slides[0];
        }""", art)
        self.ev("document.fonts.ready")
        self.wait("""() => {
            const parts=sheet.things.m.shapes, mexico=parts.mexico.querySelector('path[data-region]');
            const b=parts['ciudad-juarez'].querySelector('text').getBoundingClientRect();
            const center=new DOMPoint(b.left+b.width/2,b.top+b.height/2);
            return mexico.isPointInFill(center.matrixTransform(mexico.getScreenCTM().inverse()));
        }""")

    def test_no_name_on_a_map_stands_on_a_neighbour(self):
        south = "Texas Arkansas Louisiana Mississippi Alabama Florida Georgia Tennessee Virginia".split() + ["South Carolina", "North Carolina"]
        balkans = "Greece Bulgaria Serbia Montenegro Albania Romania Turkey".split()
        for places, more in ((south, {"cities": ["Vicksburg"]}), (balkans, {})):
            art, warning, _ = scenes.map_art({"op": "add", "kind": "map", "id": "m", "at": [7, 12], "w": 140, "color": dict.fromkeys(places, "red"), **more})
            self.assertFalse(warning)
            wrong = self.ev("""op => {
              BOARD.quickly(()=>{ ink({op:'erase',id:'m'}); ink(op); });
              const svg=sheet.things.m.svg, lands=[...svg.querySelectorAll('path[data-region]')].map(e=>({e,t:e.closest('[data-aid]').querySelector('text')}));
              const on=(e,x,y)=>e.isPointInFill(new DOMPoint(x,y).matrixTransform(e.getScreenCTM().inverse())), bad=[];
              for (const {t} of lands) { const r=t.getBoundingClientRect(), x=r.x+r.width/2, y=r.y+r.height/2;
                for (const o of lands) if (o.t!==t) { if (on(o.e,x,y)) bad.push(t.textContent+' stands on '+o.t.textContent);
                  const q=o.t.getBoundingClientRect(); if (Math.abs(q.x+q.width/2-x)<(q.width+r.width)*.45 && Math.abs(q.y+q.height/2-y)<(q.height+r.height)*.3) bad.push(t.textContent+' runs over '+o.t.textContent); } }
              return lands.length ? bad : ['no lands'];
            }""", art)
            self.assertEqual(wrong, [])

    def test_ink_sits_on_solid_paint_and_a_marker_runs_along_a_line(self):
        self.ev("""() => BOARD.quickly(()=>{ ink({op:'look',name:'porcelain',over:0}); ink({op:'add',kind:'art',id:'p',at:[40,20],w:80,svg:
          "<svg viewBox='0 0 200 120'><path id='pale' d='M5 5H60V60H5Z' fill='gouache:red' fill-opacity='.5' stroke='none'/><path id='slab' d='M70 5H195V115H70Z' fill='gouache:red' stroke='none'/><path id='way' d='M80 15L185 105' stroke='brush:gold' stroke-width='5' fill='none'/><path id='bare' d='M5 80L60 110' stroke='brush:gold' fill='none'/></svg>"});
          ink({op:'mark',on:'p.way',how:'highlight',color:'gold',secs:60}); })""")
        self.wait("() => sheet.marks.some(m=>m.how==='highlight'&&m.g.querySelector('path')) && sheet.things.p.svg.querySelectorAll('.ink-m').length>3")
        pale, solid, on_paint, on_paper, marker, line = self.ev("""() => { const v=sheet.things.p.svg, all=[...v.querySelectorAll('.ink-m')];
          const of=id=>all.filter(e=>e._inkOf.closest(`[data-aid="${id}"]`)||e._inkOf.dataset.aid===id), paint=id=>+of(id)[0].querySelector('[fill-opacity]').getAttribute('fill-opacity');
          const m=sheet.marks.find(m=>m.how==='highlight').g.querySelector('path'), l=of('way')[0].getBoundingClientRect();
          return [paint('pale'),paint('slab'),of('way')[0].style.mixBlendMode,of('bare')[0].style.mixBlendMode,m.getTotalLength(),Math.hypot(l.width,l.height)]; }""")
        self.assertLess(pale, .6 * solid)
        self.assertEqual((on_paint, on_paper), ("", "multiply"))
        self.assertLess(abs(marker / line - 1), .25)   # one pass from end to end, not a sweep over the box

    def test_long_words_on_an_arrow_are_all_there(self):
        said = "From a shared achievement to a shared identity"
        self.ev("said => BOARD.quickly(()=>ink({op:'link',from:'a',to:'b',label:said,id:'l'}))", said)
        self.wait("() => sheet.links.length && sheet.links.at(-1).g.querySelector('text')")
        rows, wide = self.ev("""() => { const t=sheet.links.at(-1).g.querySelector('text');
          return [[...t.children].map(r=>r.textContent), t.getBoundingClientRect().width/innerWidth]; }""")
        self.assertEqual(" ".join(rows), said)
        self.assertGreater(len(rows), 1)
        self.assertLess(wide, .25)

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

    def test_diagram_labels_use_bundled_fonts_with_a_plain_fallback(self):
        families = self.ev("""async () => {
          BOARD.quickly(() => {
            ink({op:'look',name:'blueprint'});
            ink({op:'add',kind:'text',id:'named',text:'Output',font:'draft',at:[65,45]});
          });
          await document.fonts.load('20px "Architects Daughter"');
          return ['a','named'].map(id =>
            getComputedStyle(sheet.things[id].el.querySelector('.txt')).fontFamily);
        }""")
        for family in families:
            self.assertIn("Architects Daughter", family)
            self.assertNotIn("cursive", family)
            self.assertTrue(family.endswith("sans-serif"))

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
              {t:5,op:{op:'add',kind:'sketch',id:'fig',at:[30,10],w:70}},
              {t:6,op:{op:'draw',id:'fig',shapes:[{s:'circle',id:'ball',p:[10,20,4]}],
                        motion:'hop',parts:['ball'],dur:1}},
              {t:8,op:{op:'draw',id:'fig',motion:'travel',parts:['ball'],by:[32,0],stay:true,dur:2}},
              {t:18,op:{op:'add',kind:'text',id:'b',text:'Just arrived',life:8}}
            ];
            return {ok:true,json:async()=>({sid:'late',seq:9,elapsed:20,
              ops:path.includes('sid=late')?[]:events})};
          };
        }""")
        self.p.click("#options")
        self.p.click("#show")
        self.wait("LIVE.L.sid==='late' && LIVE.L.seq===9")
        self.ev("window.liveSlide=BOARD.state.slides[0]")
        self.assertEqual(self.ev("Object.keys(liveSlide.things).sort()"), ["a", "b", "fig"])
        self.assertTrue(self.ev("!!liveSlide.things.fig.shapes.ball"))
        self.assertEqual(self.ev("liveSlide.things.fig.shapes.ball._mv[0]"), 32)
        self.assertFalse(self.ev("liveSlide.things.fig.shapes.ball.getAnimations().length"))
        self.assertFalse(self.ev("liveSlide.marks.length || liveSlide.zoomed"))
        self.assertEqual(self.ev("liveSlide.things.a.el.style.opacity"), "")
