"""A call to the board, however people really say it."""

import time
import unittest

from test_board_facts import stage
from tom_address import heard, said_since, whole_request

CALLS = (
    "Tom, can you add those", "Hey Tom what do you think", "Okay. Can you move the bridge, Tom?",
    "well, maybe- Tom, what would you do", "that one goes at the top- Tom, swap them round",
    "So, so, so Tom, before we start", "the red one- Tom, read out the list", "... the ink has run. Wait, Tom, can you",
    "No no, no. No, Tom, you see", "Oh, Tom, while you are at it", "The bridge is up \u2026 Tom, tell us",
)
PERHAPS = (
    "No, Tom put the river on the left", "Look, Tom drew the whole map", "I asked Tom about it yesterday",
    "So what does Tom make of all this then",
)
NOT = ("the tomato is on the left", "a custom rule for each row", "it was Tom", "Tom's birthday is a Tuesday", "I saw Tom Cruise in that one last week",
       "a paper about Claude and what it reads")


class Address(unittest.TestCase):
    def test_a_call_is_heard_through_overlapping_talk(self):
        for said in CALLS:
            self.assertEqual(heard(said, False), "sure", said)

    def test_any_other_mention_is_left_to_the_author(self):
        for said in PERHAPS:
            self.assertEqual(heard(said), "maybe", said)

    def test_other_talk_is_not_a_call(self):
        for said in NOT:
            self.assertIsNone(heard(said, False), said)

    def test_words_since_the_name(self):
        self.assertEqual(said_since("Look. Tom, switch the last two please"), 5)

    def test_a_finished_request_is_known_at_its_full_stop(self):
        self.assertEqual([whole_request(x) for x in ("Tom, swap the first two.", "Hey Tom, swap the first two. Oh, okay", "Tom, make number seven", "Tom. What", "and the vote was close.")],
                         ["whole", "and more", "", "", ""])


class LongSentences(unittest.TestCase):
    def test_a_long_unfinished_sentence_is_read_at_once(self):
        began = time.monotonic()
        self.assertEqual(whole_request("Tom, " + "I never said that is where it goes it's nearer " * 12), "")
        self.assertEqual(whole_request("Tom " + "-" * 1400), "")
        self.assertLess(time.monotonic() - began, .5)
        self.assertEqual(whole_request("Tom, swap those two."), "whole")
