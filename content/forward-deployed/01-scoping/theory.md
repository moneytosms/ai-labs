# Scoping

Spoke's operations lead opens the call with: "We want AI for the front desk."

That is a wish. There is no user, task or number in it. You cannot build it, and worse, you cannot tell whether you succeeded. Your first job is to turn it into something that can be true or false.

![From wish to build: watch, find the costly step, slice, baseline, test, build](assets/scoping.svg)

## Watch the work

Sit at a desk for a morning. Write down what people actually do: who asks, what the clerk looks up, where they walk, what they retype. People describe the job they remember, and they remember the hard cases. The expensive part is often a dull one that happens forty times a day.

Then get data. A ticket export, a call log or a tally sheet. It will be messy: three spellings of one category, the same ticket twice, blank fields. Cleaning it is not a chore before the work. The choices you make while cleaning (what counts as a duplicate, what a blank means) change the answer, so write them down.

<details class="predict"><summary>Predict: booking questions are the most common ticket. Are they the best thing to automate?</summary>

Not necessarily. Sixty bookings at one minute each cost less than thirty "where is my bike?" calls at five minutes each. Rank by minutes, not by count. Then ask which of those minutes a tool could really remove.

</details>

## Find the costly step, then pick one slice

A slice is narrow enough to finish and measure: one kind of request, one group of users, one outcome. "Answer repair status questions by text message at three shops" is a slice. "Help the front desk" is not.

A good slice has volume (enough to matter and to measure), a clear right answer, and cheap mistakes. Complaints fail the last two. Leave them with people.

[[exercise: build-baseline]]

## Set the number before you build

Write three things down and get the person who pays to agree:

| | Example |
|---|---|
| Metric | desk minutes per week spent on status calls |
| Baseline | what it is today, measured over named dates |
| Target | what would make this worth keeping, and by when |

Add one guard metric, the thing that must not get worse, such as wrong answers given to customers. A tool that saves minutes by being confidently wrong has not helped.

If you skip the baseline you can never recover it. Once the tool is live, the old process is gone.

## Compare with the boring option

Before reaching for a model, ask what a form, a keyword rule, an automatic text message or a changed habit would do. Google's ML guidance opens with "don't be afraid to launch a product without machine learning". The same holds here. The boring option is your second baseline: a model has to beat it by enough to pay for its cost, delay and odd failures.

## Test the riskiest assumption first

List what must be true for the slice to work. The data exists and is current. Customers will use the channel. The clerk will trust the answer. Pick the one that is both doubtful and fatal, and test it in days, not months. Checking twenty recent status records against the real state of each bike takes an afternoon and no code.

## Say what is out, and who decides

Out of scope is a list you write on purpose: no price quotes, no complaints, no phone voice, not all 40 shops yet. Each line prevents an argument later.

Name one person who accepts the result and one who can stop it. If nobody can say "this is done", it never is.

[[exercise: design-scope]]

## Where it breaks

- **The demo becomes the scope.** A quick prototype impresses, and now you are maintaining whatever it happened to do.
- **The baseline is a guess.** "About sixty calls a day" comes from memory. Count a week.
- **The data describes the logging, not the work.** Busy clerks skip the ticket. The quietest hour can look like the busiest.
- **The hidden constraint.** A system that is updated once a day, a rule about who may contact customers, a shop that owns its own records. These come out in asides, rarely in answer to "any constraints?".
- **Contradictions smoothed over.** Two people give different accounts and you keep the convenient one. Write both down and measure.
- **Proxy success.** "Messages handled" rises while customers still call, now annoyed.
