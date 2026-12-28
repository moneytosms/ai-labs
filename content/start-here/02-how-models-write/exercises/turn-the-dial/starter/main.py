"""Your tiny text generator. No model or internet needed. Run: python main.py"""

import random

from dial import turn_dial
from pairs import count_pairs

NOTES = [
    "check the brake pads",
    "check the brake pads",
    "check the brake pads",
    "check the brake cable",
    "check the chain for rust",
    "replace the brake pads today",
    "replace the chain today",
    "oil the chain and test the bell",
    "test the brake before the customer leaves",
]


def write(counts, start, temperature):
    words = [start]
    while len(words) < 12 and words[-1] in counts:
        chances = turn_dial(counts[words[-1]], temperature)
        words += random.choices(list(chances), weights=list(chances.values()))
    return " ".join(words)


counts = count_pairs(NOTES)
for temperature in (0.2, 1, 3):
    print(f"\ntemperature {temperature}")
    for _ in range(4):
        print("  " + write(counts, "check", temperature))
