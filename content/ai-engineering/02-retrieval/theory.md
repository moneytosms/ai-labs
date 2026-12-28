A Spoke mechanic asks "what torque for the stem faceplate on the Metro E3?" (Torque is how hard to tighten a bolt, measured in Nm.) The assistant answers "8 Nm" without hesitating. That figure belongs to a different bike, and on the E3 it could crack the handlebar.

## Give it the page

The model never read the E3 manual. It wrote a likely number, because likely text is what it writes. You already know how to give it facts: put them in the request, in the system message, and tell it to answer only from them.

Spoke has manuals for hundreds of bikes, too much to send each time. So first find the few pieces that matter, then send those. This is **retrieval**, and the full name of the method is retrieval-augmented generation, or RAG. (If all your documents are small, send everything and skip this lesson's machinery.)

A piece of a manual is called a **chunk**. Each chunk has an **id**, a short name saying where it came from, such as `metro-e3/cockpit`.

## The simplest search

Count how many words of the question appear in each chunk. Highest count wins. Searching by the words themselves is called **term scoring**. Try writing that first.

[[exercise: shared-words]]

## Is the search any good?

When an answer is wrong, either the search missed the right chunk or the model misread it. You can test the search alone, without any model. Write down real questions, and for each the ids of the chunks that answer it.

**recall@k** is the share of those chunks that show up in the first `k` results, averaged over your questions. If `k` is 3, it asks: did the right chunk make the top three?

[[scene: recall]]

[[exercise: build-recall]]

## Better scoring: BM25

Counting shared words has two weak spots. "bolt" is in most chunks, so matching it tells you little. And a long chunk matches more words only because it has more of them.

**BM25** is a well-known formula that fixes both. For each question word found in a chunk, it adds this much:

```
idf = ln(1 + (N - df + 0.5) / (df + 0.5))
add = idf * tf * (k1 + 1) / (tf + k1 * (1 - b + b * length / average_length))
```

`N` is how many chunks there are, `df` how many of them contain the word, `tf` how often it appears in this chunk, and `length` the chunk's word count. `average_length` is the average word count across all chunks. `idf` is the weight for a rare word: the fewer chunks contain it, the higher it is. `k1 = 1.2` and `b = 0.75` are the usual settings. `ln` is the natural logarithm.

One worked example. There are 4 chunks, and the word appears once in one chunk of average length:

The 2.2 on top is `k1 + 1`, which is 1.2 + 1. The chunk has average length and the word appears once, so the bottom also works out to 2.2, and the two cancel.

```
df = 1:  idf = ln(1 + 3.5 / 1.5) = 1.20,  add = 1.20 * 2.2 / 2.2 = 1.20
df = 4:  idf = ln(1 + 0.5 / 4.5) = 0.11,  add = 0.11
```

The rare word is worth about eleven times the common one. That is the whole idea; the rest of the formula handles repeats and length.

[[scene: bm25]]

[[exercise: build-search]]

## When the words differ

A mechanic types "handlebar clamp screws". The manual says "stem faceplate bolts". No word is shared, so BM25 finds nothing.

An **embedding** is a long list of numbers that a second kind of model makes from a text, so that texts with similar meaning get similar numbers. You search for the chunks whose numbers are closest to the question's.

<details class="predict"><summary>Predict: the Metro E3 and Metro E5 manuals are nearly identical. Which search is more likely to mix them up?</summary>

Embeddings. The two chunks mean almost the same. BM25 sees that `e3` and `e5` are different words, and rare ones. Many systems use both.

</details>

## Cutting the manuals

Somebody has to cut the manuals into chunks. Too big, and one chunk covers five topics. Too small, and "5 Nm" is separated from "faceplate bolts". So neighbouring chunks usually **overlap**: each one repeats the last few words of the one before.

[[scene: overlap]]

[[exercise: debug-chunker]]

## Show where it came from

Put each chunk's id before its text, and ask the model to name the id it used. That name is a **citation**.

```
Answer only from the sources. Cite the source id.
If they do not contain the answer, say "Not in the manuals".

[metro-e3/cockpit] Metro E3 stem faceplate bolts: 5 Nm...
```

Here is the whole path for one question, and then for one the manuals cannot answer:

[[scene: one-question]]

<details class="predict"><summary>Predict: a bug puts each id next to another chunk's text. What does the mechanic see?</summary>

A confident citation to the wrong page. That is worse than no citation, because people trust it. No error appears anywhere.

</details>

[[exercise: debug-prompt]]

## Where it breaks

- **Common words match everything.** "What is the warranty?" shares "the" with most chunks, so scores are small but not zero. Real systems ignore such words or require a minimum score.
- **Lost context.** A chunk saying "tighten to 5 Nm" does not say which bike. Put the manual's name in every chunk.
- **Tables** turn into word soup when cut by word count. Handle them separately.
- **Old pages.** The manual changes and the old chunks still answer.
- **Wrong citations.** A model can name a real id that does not say what it claims. Check some by hand.
- **Easy tests.** Questions written by whoever built the search use the manual's own words. Collect questions from mechanics.
