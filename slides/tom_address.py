"""Is someone talking to the board, or about a person or a model of that name?"""

import re

NAME = r"(?:tom|thom|tommy|tomm|claude|telestrator)"  # a recogniser may hear Claude, or a near miss

# Where a call can begin: a new phrase, a break in one (a live transcriber joins people who
# talk over each other with a dash or an ellipsis), or a word said on the way to a name.
ADDRESS = re.compile(
    r"(?i)(?:^|[.!?,;:\u2026\u2014-]\s*|\b(?:hey|hi|okay|ok|thanks|thank you|so|and|but|oh|wait|please|go on|come on)\s+)"
    r"(?:" + NAME + r"|board)"
    r"(?=$|\s*[.,!?\u2026-]|\s+(?:show|go|draw|please|can|could|give|make|do|try|what|speed|wait|tell|would|zoom|are|how|let|I|you|write|stop|highlight|erase|mark|circle|sketch)\b)"
)

CORRECTION = re.compile(
    r"(?i)\b(?:i misspoke|sorry,? i meant|scratch that|let me correct|strike that|i meant to say)\b"
)

# Tom spoken of rather than called. Not Tom Cruise, and not Claude, who comes up in talks of his own.
MENTION = re.compile(r"\b[Tt](?:om|hom|ommy|omm)\b(?!'|\s+[A-Z][a-z])")

# "What do you think Tom" may be for the board, and so may a request with no name in it.
TRAILING = re.compile(r"(?i)\b" + NAME + r"[.!?]*$")
REQUEST = re.compile(
    r"\b(speed (it |things )?up|you're (too )?slow|next slide|previous slide|new slide|change (the )?slide|go back to (the )?(last|previous|first|other) (board|slide|one)|(write|put|draw) (that|this|it) (on|down|up)|on the board please|are you (still )?(there|listening|awake|with us|following)|can you hear (us|me)|(want|need) you to (draw|show|put|write|sketch|add)|(can|could|would|will) (you|the board|we) (please )?(draw|show|sketch|illustrate|put|write|add|make|zoom|go back|bring|clear|erase|redo|fix|label|highlight|point|explain|give)|(hey|okay|ok|so) (board|telestrator)|telestrator|the board (should|could|can|is)|(show|draw|give) (us|me) (a|an|the|that|this|some)|(that|this) (drawing|picture|diagram|board|slide) (is|was|isn't|wasn't|looks)|thank you board|thanks board|nice drawing|good drawing)\b",
    re.I,
)


def bare(text):
    """What was said, without the letter that says who said it in a group."""
    return re.sub(r"\(voice [A-Z]\) ", "", text)


def heard(text, final=True):
    """"sure" when the board is called by name, "maybe" when the author should judge, else None."""
    text = text.strip()
    named = ADDRESS.search(text)
    if named and (final or named.end() < len(text)):  # an unfinished "Tom" can still become Tom Cruise
        return "sure"
    if REQUEST.search(text) or (final and (TRAILING.search(text) or CORRECTION.search(text))):
        return "maybe"
    said = MENTION.search(text)
    if said and (final or len(text[said.end():].split()) > 2):  # spoken of, or to: the author can tell
        return "maybe"
    return None


def said_since(text):
    """How many words have followed the last time the board was called."""
    calls = list(re.finditer(r"(?i)\b" + NAME + r"\b", text))
    return len(re.findall(r"[\w'%]+", text[calls[-1].end():] if calls else text))


def whole_request(text):
    """Whether a request to the board already reads as a finished sentence ("Tom, swap those two."), and whether the talk has gone on past it."""
    calls = list(re.finditer(r"(?i)\b" + NAME + r"\b", text))
    end = calls and re.match(r"\W*(?:[\w'%-]+[^\w.?!'%-]+)+[\w'%-]+[.?!](?=\s|$)", text[calls[-1].end():])
    return "" if not end else "and more" if text[calls[-1].end() + end.end():].strip() else "whole"
