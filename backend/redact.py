"""Keep the creator's spoken words out of anything published."""

from __future__ import annotations

import re

# analysis/detect_placements.py writes evidence as parts joined by " | ".
SPOKEN_QUOTE = re.compile(r'Transcript \((\d+)s\): ".*?"(?= \| |$)', re.S)


def strip_spoken_quotes(evidence: str) -> str:
    """Swap each transcript quote for the moment it was said."""

    def moment(match: re.Match[str]) -> str:
        minutes, seconds = divmod(int(match.group(1)), 60)
        return f"Said aloud at {minutes}:{seconds:02d}"

    return SPOKEN_QUOTE.sub(moment, evidence)
