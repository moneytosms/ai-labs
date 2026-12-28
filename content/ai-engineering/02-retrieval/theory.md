A Spoke mechanic asks "what torque for the stem faceplate on the Metro E3?" The assistant answers "8 Nm" without hesitating. That figure belongs to a different bike. On the E3 it could crack the handlebar.

The model never saw the E3 manual. It produced a plausible number, because producing plausible text is what it does.

[[scene: wrong-manual]]

## Fetch, then ask

The fix is **retrieval-augmented generation**: find the relevant pieces of your own documents, put them in the request, and tell the model to answer only from them.

[[scene: pipeline]]

If your documents are small, send everything instead. Anthropic suggests that is reasonable below about 200,000 tokens. Spoke has manuals for hundreds of bikes, so it has to choose.

## Chunking

A **chunk** is the unit you search and send. Too large, and one covers five topics. Too small, and "5 Nm" loses "faceplate bolts". Neighbours usually **overlap** by a few words. Splitting on headings is better still when the document has them.

[[scene: overlap]]

Each chunk gets an **id** that says where it came from, such as `metro-e3/cockpit`.

## Scoring by terms

Counting shared words fails quickly: "the" is everywhere, and long chunks match more just by being long. **BM25** repairs both.

[[scene: bm25]]

For each query term in a chunk it adds:

```
idf * tf * (k1 + 1) / (tf + k1 * (1 - b + b * length / average_length))
idf = ln(1 + (N - df + 0.5) / (df + 0.5))
```

`tf` is how often the term appears in this chunk, `df` how many of the `N` chunks contain it, and lengths are in words. Lucene, the library under many search engines, defaults to `k1 = 1.2` and `b = 0.75`.

## Embeddings

A mechanic types "handlebar clamp screws". The manual says "stem faceplate bolts". Term scoring finds nothing in common.

An **embedding model** turns text into a vector, a long list of numbers, so that related meanings are close. You embed every chunk once, embed the question, and take the nearest, usually by cosine similarity. A vector database makes that last step fast.

<details class="predict"><summary>Predict: manuals for the Metro E3 and Metro E5 are nearly identical. Which method is more likely to confuse them?</summary>

Embeddings. The two chunks mean almost the same thing. Term scoring sees that `e3` and `e5` are different tokens, and that a rare token such as a model name is worth a lot. Many systems run both and merge the rankings.

</details>

[[scene: embeddings]]

You will implement term scoring by hand, because you can read why each chunk ranked where it did.

## Measure retrieval alone

A wrong answer has two suspects: the search missed the chunk, or the model misread it. Test the first without the second. Write down real questions with the ids that answer them. **recall@k** is the share of those ids found in the top `k`, averaged over questions.

[[scene: recall]]

[[exercise: build-search]]

## The prompt

Label every chunk with its id and ask for citations:

```
Answer only from the sources. Cite the source id.
If they do not contain the answer, say "Not in the manuals".

[metro-e3/cockpit] Metro E3 stem faceplate bolts: 5 Nm...
[metro-e3/brakes] ...
```

[[scene: citation]]

<details class="predict"><summary>Predict: an off-by-one puts each id next to another chunk's text. What does the mechanic see?</summary>

A confident citation to the wrong page, or a wrong value that appears to come from the right bike. It is worse than no citation, because people trust it. Nothing raises an error.

</details>

"Not in the manuals" needs the instruction above and a search that returns nothing when nothing matches.

[[exercise: debug-chunker]]

## Where it breaks

- **Common words match everything.** "What is the warranty?" shares "the" with most chunks, so scores are small but not zero. Real systems drop stop words or set a score threshold.
- **Lost context.** A chunk reading "tighten to 5 Nm" no longer says which bike. Prefix each chunk with its manual and section.
- **Tables and diagrams** turn into word soup when cut by word count. Parse them deliberately.
- **Stale index.** The manual is revised and the old chunks still answer.
- **Citations are claims.** A model can cite a real id that does not support its sentence. Spot-check them.
- **A tiny test set flatters you.** Questions written by whoever built the search use the manual's own words. Collect questions from mechanics.
