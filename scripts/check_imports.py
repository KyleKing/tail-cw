"""Check that all imports work as expected in the built package."""

from pprint import pprint

import tail_cw

pprint(vars(tail_cw))  # ruff: ignore[p-print]
