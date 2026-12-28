Write the temperature dial for your generator.

In `dial.py`, write `turn_dial(followers, temperature)`. `followers` is one row of counts, such as `{"pads": 3, "cable": 1}`. It returns the chance of each word, and the chances add up to 1.

The rule has two steps:

1. Give each word a weight: `count ** (1 / temperature)`
2. A word's chance is its weight divided by the total of all weights.

| temperature | pads | cable | what happened |
|---|---|---|---|
| 1 | 0.75 | 0.25 | as counted |
| 0.5 | 0.9 | 0.1 | sharper: the favorite wins more |
| 2 | about 0.63 | about 0.37 | flatter: closer to even |

`temperature` is always above 0.

You get a fresh working copy of `pairs.py` and `main.py`, so your `pairs.py` from the last exercise is replaced. That is fine: `main.py` calls the `turn_dial` function you write in `dial.py`. When the check passes, run `lab run turn-the-dial` (or `python main.py`) to watch your generator write.
