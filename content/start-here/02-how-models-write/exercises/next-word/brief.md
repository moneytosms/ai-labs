Now turn counts into a choice, and choices into a sentence.

**`next_word(counts, word, r)`** picks what comes after `word`. `r` is a random number from 0 up to, but not including, 1. Lay the followers out on a line in the order they appear in the dictionary, each as long as its share. Return the one that `r` lands on.

[[scene: slices]]

```python
counts = {"brake": {"pads": 3, "cable": 1}}
next_word(counts, "brake", 0.2)   # "pads"
next_word(counts, "brake", 0.8)   # "cable"
next_word(counts, "brake", 0.75)  # "cable": a border belongs to the next word
next_word(counts, "pads", 0.5)    # None: nothing ever followed "pads"
```

**`write_sentence(counts, start, rand, max_words=12)`** begins with `start` and keeps adding the next word. It calls `rand()` once for each new word to get `r`. It stops when there is no next word, or when the sentence has `max_words` words. It returns the words joined with spaces.

`rand` is a function passed in from outside, so tests can control the "chance".
