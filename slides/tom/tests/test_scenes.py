"""The ready-made scenes (a real map, a crowd) become ordinary art the page can read."""

import json
import re
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import scenes  # noqa: E402


class MapTests(unittest.TestCase):
    def test_a_region_outlined_in_degrees_lies_on_the_land(self):
        outline = [[-91, 29], [-94, 39], [-91, 48], [-79, 52], [-66, 50], [-72, 45], [-80, 41]]
        op = {"op": "add", "kind": "map", "id": "m", "of": "north america",
              "areas": [{"name": "New France", "color": "sky", "points": outline}]}
        art, warning, frame = scenes.map_art(op)
        self.assertIsNone(warning)
        self.assertIn("<g id='new-france'>", art["svg"])
        self.assertNotIn("areas", art)
        layer, warning = scenes.map_draw({"op": "draw", "id": "m", "areas": [{"name": "nowhere", "points": [[1, 2]]}]}, frame)
        self.assertIn("three or more", warning)
        west, south, east, north = scenes.frame_for({"areas": op["areas"]}).box
        self.assertTrue(west < -94 and east > -66 and south < 29 and north > 52)

    def test_a_city_is_found_by_its_everyday_name_and_at_the_very_edge(self):
        self.assertEqual(scenes.city_point("Quebec City"), scenes.city_point("Quebec"))
        self.assertNotEqual(scenes.city_point("New York City"), None)
        frame = scenes.Frame((-100, 30, -60, 55))          # New Orleans is at 29.95
        svg, warning = scenes.city_svg(frame, "New Orleans")
        self.assertIsNone(warning)
        self.assertIn("New Orleans", svg)
        self.assertIn('perhaps "Philadelphia', scenes.city_svg(frame, "Philadelfia")[1])

    def test_date_line_keeps_both_coasts_and_distant_regional_crops(self):
        # The same mainland outline reaches all three windows. It used to
        # disappear, leaving only offshore islands on the regional maps.
        for layer in ('hi', 'lo'):
            for box in [(34, 50, 45, 56), (166, 63, 180, 72), (-180, 63, -165, 72)]:
                with self.subTest(layer=layer, box=box):
                    frame = scenes.Frame(box)
                    self.assertIn('M', frame.path(layer, 'Russia', near=True))
            for country in ('Russia', 'Fiji'):
                for r in scenes.rings(layer, country):
                    self.assertTrue(all(abs(p[0] - r[i-1][0]) <= 180 for i, p in enumerate(r)))
        box = scenes.frame_for({'of': 'Russia'}).box
        self.assertGreater(box[0], 0)
        self.assertEqual(box[2], 180)

    def test_a_close_map_is_a_coast_and_not_the_edge_of_the_picture(self):
        art, warning, frame = scenes.map_art({"op": "add", "kind": "map", "id": "m", "cities": ["Leicester", "Oxford"]})
        self.assertIsNone(warning)
        self.assertGreater(frame.box[2] - frame.box[0], 10)
        land = re.search(r"<g id='land'.*?</g>", art["svg"]).group(0)
        self.assertIn("Q", land)
        for run in re.findall(r"M[^MZ']+", land):
            at = [float(n) for n in re.findall(r"-?\d+(?:\.\d+)?", run)]
            for x0, x1 in zip(at[0::2], at[2::2]):
                self.assertFalse(x0 == x1 == 0 or x0 == x1 == frame.W, run[:60])
        self.assertNotIn("Q", scenes.Frame((-112, 35, -100, 43)).path("states", "Utah"))

    def test_a_map_fits_what_the_page_reads(self):
        for op in (
            {"of": "world", "color": {"China": "coral", "India": "gold", "Brazil": "mint"}},
            {"of": "europe", "color": {"France": "sky", "Britain": "coral"}},
            {"of": "usa", "color": {"Texas": "coral"}},
            {"color": {"United States": "sky", "Mexico": "coral"}, "cities": ["Tijuana"]},
        ):
            art, warning, _ = scenes.map_art({"op": "add", "kind": "map", "id": "m", **op})
            self.assertIsNone(warning)
            self.assertEqual(art["kind"], "art")
            self.assertLess(len(art["svg"]), 60000)
            self.assertLess(max(map(len, re.findall(r" d='([^']*)'", art["svg"]))), 6000)
            self.assertIn("id='land'", art["svg"])

    def test_places_and_later_layers(self):
        art, _, frame = scenes.map_art({"op": "add", "kind": "map", "id": "m", "of": "atlantic",
                                 "routes": [{"from": "London", "to": "Boston", "flow": True}]})
        self.assertIn("id='to-boston'", art["svg"])
        self.assertIn("name='beads'", art["svg"])
        later, warning = scenes.map_draw({"op": "draw", "id": "m", "color": {"Spain": "gold"}, "cities": ["Atlantis"]}, frame)
        self.assertIn("id='spain'", later["svg"])
        self.assertIn("Atlantis", warning)
        self.assertEqual(len(scenes.homeland("hi", "France")), 2)  # the mainland and Corsica, not Guiana

    def test_state_qualified_towns_on_a_local_map(self):
        art, warning, frame = scenes.map_art({
            "of": [-71.47, 42.24, -70.9, 42.56],
            "cities": ["Boston", "Lexington, Massachusetts", "Concord, Massachusetts"],
        })
        self.assertIsNone(warning)
        self.assertEqual(art["svg"].count("data-city="), 3)
        self.assertIn(">Concord</text>", art["svg"])
        self.assertIn(">Lexington</text>", art["svg"])
        self.assertEqual(frame.points["concord massachusetts"], scenes.city_point("Concord, MA"))
        self.assertLess(frame.points["concord massachusetts"][0], frame.points["lexington massachusetts"][0])
        self.assertLess(frame.points["lexington massachusetts"][0], frame.points["boston"][0])
        self.assertAlmostEqual(scenes.city_point("Paris, TX")[0], -95.55, delta=.05)
        self.assertAlmostEqual(scenes.city_point("Paris")[0], 2.35, delta=.05)

    def test_historical_city_name_and_map_lettering_survive_a_later_layer(self):
        art, warning, frame = scenes.map_art({
            "of": [98, 7, 113, 24], "w": 60, "cities": ["Hanoi"], "color": {"Vietnam": "teal"},
        })
        self.assertIsNone(warning)
        self.assertGreater(frame.letter, 13)
        layer, warning = scenes.map_draw({
            "cities": ["Saigon"], "routes": [{"from": "Hanoi", "to": "Saigon"}],
        }, frame)
        self.assertIsNone(warning)
        self.assertIn(">Saigon</text>", layer["svg"])
        self.assertEqual(frame.points["saigon"], scenes.city_point("Ho Chi Minh City"))
        for op in [art, layer]:
            self.assertIn("font-size='%g'" % frame.letter, op["svg"])
        city, _ = scenes.city_svg(frame, {"name": "Saigon", "label": "Sài Gòn"})
        self.assertIn(">Sài Gòn</text>", city)

    def test_city_index_preserves_history_and_accepts_qualified_places(self):
        self.assertEqual(scenes.city_point("Ciudad Juárez"), scenes.city_point("Ciudad Juarez"))
        self.assertEqual(scenes.city_point("Waterloo"), (4.4, 50.68))
        self.assertAlmostEqual(scenes.city_point("Nuevo Laredo")[0], -99.5, delta=.1)
        self.assertAlmostEqual(scenes.city_point("Rochester, Minnesota")[0], -92.5, delta=.1)
        self.assertAlmostEqual(scenes.city_point("Rochester, New York")[0], -77.6, delta=.1)
        frame = scenes.frame_for({"of": "usa"})
        for city, why in [("Rochester", "several places"), ("Paris", "outside"), ("Atlantis", "no place")]:
            svg, warning = scenes.city_svg(frame, city)
            self.assertFalse(svg)
            self.assertIn(why, warning)

    def test_georgia_is_the_state_on_an_american_map_and_the_country_elsewhere(self):
        import scenes
        for op, layer in [({"of": "usa", "color": {"Georgia": "coral"}}, "states"), ({"color": {"Alabama": "sky", "Georgia": "coral"}}, "states"),
                          ({"of": "Georgia, USA", "color": {"Georgia, USA": "coral"}}, "states"), ({"color": {"Georgia": "coral", "Turkey": "sky"}}, "hi"), ({"of": "Georgia"}, "hi")]:
            art, warned, frame = scenes.map_art(dict(op, kind="map", id="m"))
            self.assertIsNone(warned)
            lon = (frame.box[0] + frame.box[2]) / 2
            self.assertEqual("states" if lon < -50 else "hi", layer, op)

    def test_pins_and_states_are_independent_and_routes_remember_pins(self):
        art, warning, frame = scenes.map_art({"of": "usa", "color": {"New York": "mint"},
                                              "cities": ["New York", "Washington"]})
        self.assertIsNone(warning)
        self.assertIn("id='new-york'", art["svg"])
        self.assertIn("id='new-york-city'", art["svg"])
        self.assertAlmostEqual(frame.points["new york"][1], 40.7, delta=.1)
        self.assertAlmostEqual(frame.points["washington"][1], 38.9, delta=.1)
        later, warning = scenes.map_draw({"routes": [["New York", "Washington"]]}, frame)
        self.assertIsNone(warning)
        self.assertIn("from='%g,%g'" % frame.xy(*frame.points["new york"]), later["svg"])
        self.assertIn("to='%g,%g'" % frame.xy(*frame.points["washington"]), later["svg"])

    def test_custom_pin_also_sets_the_frame_for_its_route(self):
        art, warning, frame = scenes.map_art({"cities": [{"name": "Paris", "at": [-95.55, 33.66]}],
                                              "routes": [["Paris", "Dallas"]]})
        self.assertIsNone(warning)
        self.assertLess(frame.box[2], -90)
        self.assertIn("from='%g,%g'" % frame.xy(-95.55, 33.66), art["svg"])


class CrowdTests(unittest.TestCase):
    def test_a_crowd_rearranges_without_losing_anyone(self):
        op = {"op": "add", "kind": "crowd", "id": "c", "arrange": "bell",
              "groups": [{"n": 50, "label": "a", "center": 0.4, "spread": 0.1}, {"n": 30, "label": "b"}]}
        art, _, crowd = scenes.crowd_art(op)
        self.assertEqual(len(re.findall(r"<g id='m\d+'>", art["svg"])), 80)
        for how in ("split", "bars", "grid", "line", "ring", "pile", "scatter", "bell"):
            ops, _ = scenes.crowd_draw({"op": "draw", "id": "c", "arrange": how}, crowd)
            moved = [p for o in ops if o["op"] == "move" for p in o["parts"]]
            self.assertLessEqual(len(moved), 80)
            self.assertTrue(all(len(o["parts"]) <= 30 for o in ops if o["op"] == "move"))
            self.assertEqual(len(crowd["pos"]), 80)
        ops, _ = scenes.crowd_draw({"op": "draw", "id": "c", "tint": {"n": 5, "where": "right", "color": "gold"}}, crowd)
        self.assertIn("<paint on='", ops[0]["svg"])

    def test_long_names_under_bars_stay_in_their_own_column(self):
        names = ["Yes I took it out", "No", "I set it on fire last night", "0 times", "Laundry"]
        words = scenes.crowd_words(scenes.crowd_spec({"id": "c", "groups": [{"n": 4, "label": n} for n in names]}), "bars", 190)
        found = re.findall(r"x='([\d.]+)' y='([\d.]+)'.*?font-size='([\d.]+)'[^>]*>([^<]*)", words)
        self.assertGreater(len(found), len(names))
        for _, y, size, line in found:
            self.assertLessEqual(len(line) * float(size) * .54, scenes.CW / len(names))
            self.assertLessEqual(float(y), 190)
        for size in re.findall(r"font-size='([\d.]+)'", words):
            self.assertGreaterEqual(float(size), 9)

    def test_a_large_crowd_is_scaled_down(self):
        art, _, _ = scenes.crowd_art({"op": "add", "kind": "crowd", "id": "big", "n": 5000})
        self.assertLessEqual(len(re.findall(r"<g id='m\d+'>", art["svg"])), 240)


class SceneTurns(unittest.TestCase):
    def setUp(self):
        with patch.object(sys, "argv", ["server.py"]):
            import server as stage
        self.stage = stage
        isolated = patch.multiple(stage, S={}, TOUCH={}, PAGES={}, log=lambda *a, **kw: None)
        isolated.start()
        self.addCleanup(isolated.stop)
        stage.fresh()

    def post(self, *ops):
        body = dict(name="Tom", role="author", ops=list(ops), post_only=True)
        warnings = self.stage.icons_in(body)
        return warnings + self.stage.turn(body).get("warnings", [])

    def test_spoken_animation_can_land_on_interim_words_only_once(self):
        self.post(dict(op='add', kind='art', id='sea', svg="<path id='tide' d='M0 4H90'/>"))
        tracks = [dict(id='tide', morph='M0 2Q45 8 90 2')]
        s = self.stage
        s.said('high tide', False)
        self.assertFalse(self.post(dict(op='cue', when=['high tide'], on='sea', animate=tracks)))
        before = s.S['seq']
        s.said('high tide was yesterday', True)
        self.assertEqual(s.S['seq'], before)
        s.said('another high tide', False)
        self.assertEqual(s.S['feed'][-1]['op'], dict(op='draw', id='sea', fast=True, animate=tracks))
        s.said('another high tide', True)
        self.assertEqual(s.S['seq'], before + 1)

    def test_motion_cue_belongs_to_the_original_drawing(self):
        art = dict(op='add',kind='art',id='sea',svg="<path id='tide' d='M0 4H90'/>")
        cue = dict(op='cue',when='dawn',on='sea',animate=[dict(id='tide',move=[0,8])])
        self.assertTrue(self.post(cue))
        self.assertFalse(self.post(art, cue))
        self.post(dict(op='slide'),art)
        before = self.stage.S['seq']
        self.stage.said('at dawn',True)
        self.assertEqual(self.stage.S['seq'],before)

    def test_a_held_board_goes_up_on_the_words_themselves(self):
        self.post(dict(op="add", kind="text", id="q", text="soon", hold="next"))
        self.assertFalse(self.post(dict(op="cue", when=["second experiment"], reveal="next", slide="The second")))
        with patch.object(self.stage.threading, "Thread") as thread:
            self.stage.said("and in the second", False)
            thread.assert_not_called()
            self.stage.said("and in the second experiment", False)
        thread.call_args.kwargs["target"](*thread.call_args.kwargs["args"])
        self.assertNotIn("next", self.stage.S["held_ops"])
        self.assertEqual(self.stage.S["cur"], 1)
        self.assertIn("q", self.stage.S["slides"][1]["things"])

    def test_a_held_board_can_come_in_without_a_heading(self):
        for slide in (True, ""):
            self.post(dict(op="add", kind="text", id="q", text="soon", hold="next"))
            board = self.stage.S["cur"]
            self.assertFalse(self.post(dict(op="reveal", id="next", slide=slide)))
            self.assertEqual(self.stage.S["cur"], board + 1)

    def test_a_cue_can_do_anything(self):
        self.assertFalse(self.post(dict(op="cue", when="housing", do=[dict(op="add", kind="text", id="h", text="houses")])))
        with patch.object(self.stage.threading, "Thread") as thread:
            self.stage.said("it was the housing", False)
        thread.call_args.kwargs["target"](*thread.call_args.kwargs["args"])
        self.assertIn("h", self.stage.S["slides"][0]["things"])

    def test_a_cue_goes_at_once_if_its_words_went_by_while_it_was_written(self):
        s, cue = self.stage, lambda word: dict(op="cue", when=[word], do=[dict(op="add", kind="text", id=word, text=word)])
        s.said("they had seen the farm", True)
        s.said("and the mill", False)
        s.turn(dict(name="Tom", role="author", ops=[], wait=0, pull="wait", parg=0.5))
        s.said("and the mill then the factory", True)
        s.said("and a war", False)
        with patch.object(s.threading, "Thread") as thread:
            self.post(cue("farm"), cue("mill"))
            thread.assert_not_called()
            self.post(cue("factory"))
            thread.assert_called_once()
            self.post(cue("war"))
            self.assertEqual(thread.call_count, 2)

    def test_an_area_named_again_bends_into_its_new_outline(self):
        land = lambda west: dict(name="Dust Bowl", points=[[west, 33], [-96, 33], [-95, 41], [west, 42]])
        self.post(dict(op="add", kind="map", id="m", of="usa", areas=[land(-104)]))
        self.assertFalse(self.post(dict(op="draw", id="m", areas=[land(-110)], dur=4)))
        op = self.stage.S["feed"][-1]["op"]
        self.assertNotIn("svg", op)
        self.assertEqual([(m["id"], m["dur"]) for m in op["animate"]], [("dust-bowl", 4)])
        self.assertTrue(op["animate"][0]["morph"].startswith("M"))

    def test_return_to_a_map_with_id_reused_on_the_next_board(self):
        self.post(dict(op="add", kind="map", id="m", of="europe"))
        self.post(dict(op="slide"), dict(op="add", kind="map", id="m", of="usa"))
        self.assertFalse(self.post(dict(op="show", slide=1), dict(op="draw", id="m", cities=["Paris"])))
        svg = self.stage.S["feed"][-1]["op"]["svg"]
        self.assertIn("cx='%g'" % scenes.frame_for({"of": "europe"}).xy(*scenes.city_point("Paris"))[0], svg)
        thing = self.stage.listing()["things"][0]
        self.assertEqual((thing["scene"], thing["bounds"]), ("map", list(scenes.frame_for({"of": "europe"}).box)))
        self.assertEqual(len(thing["size"]), 2)      # known before the page has measured it
        self.assertNotIn("_scene", json.dumps([thing, self.stage.S["feed"]]))
        self.assertFalse(self.post(dict(op="show", slide=2), dict(op="draw", id="m", cities=["Boston"])))

    def test_rejected_and_held_scenes_do_not_replace_the_live_map(self):
        self.post(dict(op="add", kind="map", id="m", of="europe"))
        self.assertTrue(self.post(dict(op="add", kind="map", id="m", of="usa")))
        self.post(dict(op="add", kind="map", id="m", of="usa", hold="idea", cities=["Boston"], cues=True))
        self.assertFalse(self.stage.S.get("cues"))
        self.assertFalse(self.post(dict(op="draw", id="m", cities=["Paris"])))
        self.assertIn("Paris", self.stage.S["feed"][-1]["op"]["svg"])
        self.assertFalse(self.post(dict(op="reveal", id="idea", slide=True),
                                   dict(op="draw", id="m", cities=["Chicago"])))
        self.assertIn("Chicago", self.stage.S["feed"][-1]["op"]["svg"])
        self.assertEqual(self.stage.S["cues"][-1]["mark"]["on"], "m.boston")

    def test_crowds_retain_their_own_numbers_and_stop_on_swap(self):
        self.post(dict(op="add", kind="crowd", id="c", n=75))
        self.post(dict(op="slide"), dict(op="add", kind="crowd", id="c", n=4))
        self.assertFalse(self.post(dict(op="show", slide=1), dict(op="draw", id="c", arrange="ring")))
        moves = [e["op"] for e in self.stage.S["feed"] if e["op"]["op"] == "move"]
        self.assertGreater(sum(len(m["parts"]) for m in moves), 70)
        self.assertEqual(self.stage.listing()["things"][0]["scene"], "crowd")
        self.post(dict(op="swap", kind="text", id="c", text="Next"))
        self.assertNotIn("scene", self.stage.listing()["things"][0])

    def test_an_unnamed_map_can_be_extended_by_its_issued_id(self):
        self.post(dict(op="add", kind="map", of="europe"))
        tid = self.stage.listing()["things"][0]["id"]
        self.assertFalse(self.post(dict(op="draw", id=tid, cities=["Rome"])))
        self.assertIn("Rome", self.stage.S["feed"][-1]["op"]["svg"])


class LaterTests(unittest.TestCase):
    def test_ops_with_after_are_kept_back_in_order(self):
        with patch.object(sys, "argv", ["server.py"]):
            import server as stage
        stage.fresh()
        body = {"name": "K", "role": "author", "ops": [
            {"op": "title", "text": "now"},
            {"op": "add", "kind": "text", "id": "a", "text": "later", "after": 170},
            {"op": "mark", "on": "a", "after": 170},
            {"op": "add", "kind": "text", "id": "b", "text": "not a time", "after": True},
        ]}
        stage.later_ops(body)
        self.assertEqual([o.get("id", o.get("text")) for o in body["ops"]], ["now", "b"])


if __name__ == "__main__":
    unittest.main()
