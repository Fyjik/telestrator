"""An ordered list keeps its own order, so a hand only says what changes."""

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import ordered
from test_board_facts import BoardFacts, stage

IDEAS = [{"id": n, "text": n.title(), "by": b} for n, b in (("bees", "Bees"), ("mars", "Ada"), ("ai", "Bo"), ("oil", "Bees"), ("gold", "Lin"))]
ids = lambda rows: [r["id"] for r in rows]


class Rows(unittest.TestCase):
    def setUp(self):
        self.rows = ordered.make(IDEAS)

    def after(self, past=(), **op):
        rows, named, missed = ordered.change(self.rows, op, past)
        return ids(rows), named, missed

    def test_plain_words_are_enough_and_get_names(self):
        self.assertEqual(ids(ordered.make(["Warm up", "Warm up", "Q and A"])), ["warm_up", "warm_up2", "q_and"])

    def test_swap_move_drop_order_and_sort(self):
        self.assertEqual(self.after(swap=["bees", "oil"]), (["oil", "mars", "ai", "bees", "gold"], ["oil", "bees"], []))
        self.assertEqual(self.after(move="gold", to=2)[0], ["bees", "gold", "mars", "ai", "oil"])
        self.assertEqual(self.after(move="bees", to="bottom")[0], ["mars", "ai", "oil", "gold", "bees"])
        self.assertEqual(self.after(drop=["mars", "ai"])[0], ["bees", "oil", "gold"])
        self.assertEqual(self.after(order=["gold", "ai"])[0], ["gold", "ai", "bees", "mars", "oil"])
        self.rows = ordered.make([dict(r, value=v) for r, v in zip(IDEAS, ("3 votes", "1,200", "7", "", "7.5"))])
        self.assertEqual(self.after(sort="high")[0], ["mars", "gold", "ai", "bees", "oil"])

    def test_a_row_is_known_by_its_number_or_the_start_of_its_words(self):
        self.assertEqual(self.after(swap=[1, "Go"])[0], ["gold", "mars", "ai", "oil", "bees"])

    def test_what_cannot_be_found_is_said_and_the_rest_still_happens(self):
        order, _, missed = self.after(order=["gold", "silver"])
        self.assertEqual((order[0], missed), ("gold", ["silver"]))

    def test_the_same_list_again_keeps_the_rows_it_knows(self):
        rows, _, _ = ordered.change(self.rows, {"items": [{"id": "gold", "value": 9}, "bees", "Silver"]})
        self.assertEqual([(r["id"], r["text"], r.get("by")) for r in rows], [("gold", "Gold", "Lin"), ("bees", "Bees", "Bees"), ("silver", "Silver", None)])


    def test_a_new_row_is_not_taken_for_one_that_begins_like_it_and_numbers_are_the_ones_on_the_board(self):
        self.rows = ordered.make(["Car park", "Bus", "Tram", "Ferry"])
        self.assertEqual([r["text"] for r in ordered.change(self.rows, {"items": ["Car", "Car park", "Bus"]})[0]], ["Car", "Car park", "Bus"])
        self.assertEqual([r["text"] for r in ordered.change(self.rows, {"drop": [1, 2]})[0]], ["Tram", "Ferry"])


class OnTheBoard(unittest.TestCase):
    setUp, post = BoardFacts.setUp, BoardFacts.post

    def things(self):
        return {t["id"]: t for t in stage.listing()["things"]}

    def last(self):
        return stage.S["feed"][-1]["op"]

    def test_the_board_remembers_the_order_and_can_put_it_back(self):
        self.post({"op": "add", "kind": "list", "id": "rank", "items": IDEAS})
        self.assertEqual(ids(self.last()["rows"]), ids(IDEAS))
        self.post({"op": "edit", "id": "rank", "swap": ["bees", "ai"]})
        self.assertEqual(self.last()["named"], ["ai", "bees"])
        self.post({"op": "move", "id": "rank.gold", "to": 1})
        self.assertEqual(ids(self.last()["rows"]), ["gold", "ai", "mars", "bees", "oil"])
        self.assertEqual(self.things()["rank"]["rows"][0], "1 gold: Gold (Lin)")
        self.assertEqual(self.things()["rank"]["before"], ["ai", "mars", "bees", "oil", "gold"])
        self.post({"op": "edit", "id": "rank", "back": 2})
        self.assertEqual(ids(self.last()["rows"]), ids(IDEAS))
        self.post({"op": "edit", "id": "rank", "back": True})
        self.assertEqual(ids(self.last()["rows"])[0], "gold")

    def test_one_row_is_changed_pointed_at_and_rubbed_out_alone(self):
        self.post({"op": "add", "kind": "list", "id": "rank", "items": IDEAS}, {"op": "add", "kind": "text", "id": "n", "text": "a note"})
        self.post({"op": "edit", "id": "rank.ai", "text": "Agents", "value": 4}, {"op": "mark", "on": "oil", "how": "ring"})
        self.assertEqual(self.things()["rank"]["rows"][2], "3 ai: Agents (Bo) = 4")
        self.assertEqual(self.last()["on"], "rank.oil")
        self.post({"op": "erase", "ids": ["rank.bees", "n"]})
        self.assertNotIn("n", self.things())
        self.assertEqual(len(self.things()["rank"]["rows"]), 4)

    def test_a_row_is_found_where_it_stands_now(self):
        self.post({"op": "add", "kind": "list", "id": "rank", "items": IDEAS}, {"op": "move", "id": "rank.gold", "to": "top"})
        self.post({"op": "mark", "on": "rank.1", "how": "underline"})
        self.assertEqual(self.last()["on"], "rank.gold")

    def test_what_is_proposed_is_pencilled_in_then_settled(self):
        self.post({"op": "add", "kind": "list", "id": "rank", "items": IDEAS}, {"op": "edit", "id": "rank.ai", "maybe": "6th?", "note": "heard twice"})
        self.assertEqual(self.things()["rank"]["rows"][2], "3 ai: Ai (Bo) [heard twice] maybe: 6th?")
        self.post({"op": "edit", "id": "rank.ai", "maybe": ""}, {"op": "move", "id": "rank.ai", "to": 6})
        self.assertEqual(self.things()["rank"]["rows"][4], "5 ai: Ai (Bo) [heard twice]")

    def test_a_list_that_replaces_something_or_names_a_missing_group_is_a_list(self):
        self.post({"op": "add", "kind": "text", "id": "sk", "text": "a note"}, {"op": "swap", "id": "sk", "kind": "list", "items": ["A", "B"]})
        self.assertEqual(ids(self.last()["rows"]), ["a", "b"])
        self.post({"op": "edit", "id": "sk", "swap": ["a", "b"]}, {"op": "add", "kind": "list", "id": "other", "in": "nowhere", "items": ["C", "D"]}, {"op": "edit", "id": "other", "swap": ["c", "d"]})
        self.assertEqual((ids(self.things_rows("sk")), ids(self.last()["rows"])), (["b", "a"], ["d", "c"]))

    def things_rows(self, name):
        return stage.S["slides"][stage.S["cur"]]["things"][name]["rows"]

    def test_several_rows_go_to_new_places_at_once(self):
        self.post({"op": "add", "kind": "list", "id": "rank", "items": IDEAS})
        self.post({"op": "move", "parts": [{"id": "rank.gold", "to": 1}, {"id": "rank.bees", "to": 5}]})
        self.assertEqual(ids(self.things_rows("rank")), ["gold", "mars", "ai", "oil", "bees"])
        self.assertEqual(self.last()["op"], "edit")

    def test_a_list_read_back_from_the_record_has_its_rows(self):
        self.post({"op": "add", "kind": "list", "id": "rank", "items": IDEAS})
        self.post({"op": "edit", "id": "rank", "swap": ["bees", "ai"]})
        record = [e["op"] for e in stage.S["feed"][-2:]]
        self.post({"op": "erase", "id": "rank", "sure": True})
        for op in record:
            stage.tidy(json.loads(json.dumps(op)), "Tom")
        self.assertEqual(ids(self.things_rows("rank")), ["ai", "mars", "bees", "oil", "gold"])

    def test_values_that_stop_running_in_order_are_pointed_out(self):
        self.post({"op": "add", "kind": "list", "id": "o", "items": [{"id": n, "text": n, "value": v} for n, v in (("a", "90%"), ("b", "65%"), ("c", "5%"))]})
        self.post({"op": "edit", "id": "o", "swap": ["a", "b"]})
        self.assertIn("b 65%, a 90%, c 5%", str([a.get("done") for a in stage.S["agents"].values()]))

    def test_the_whole_list_still_moves_and_erases_as_a_thing(self):
        self.post({"op": "add", "kind": "list", "id": "rank", "items": IDEAS})
        self.post({"op": "move", "id": "rank", "at": "left", "w": 60})
        self.assertEqual(self.last()["op"], "move")
        self.post({"op": "erase", "id": "rank", "sure": True})
        self.assertNotIn("rank", self.things())


del BoardFacts
if __name__ == "__main__":
    unittest.main()
