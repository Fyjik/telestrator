"""Distinguish calling the board from discussing a person or a model."""

import re

ADDRESS = re.compile(
    r"(?i)(?:^|[.!?,]\s*|\b(?:hey|okay|ok|thanks|thank you)\s+)"
    r"(?:tom|thom|tommy|tomm|claude|telestrator|board)"
    r"(?=$|[,!?]|\s+(?:show|go|draw|please|can|could|give|make|do|try|put|what|speed|wait|tell|would|zoom|are|how|let|I|you|write|stop|highlight|erase|mark|circle|sketch)\b)"
)

CORRECTION = re.compile(
    r"(?i)\b(?:i misspoke|sorry,? i meant|scratch that|let me correct|strike that|i meant to say)\b"
)
