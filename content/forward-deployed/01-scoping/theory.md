# Scoping

Spoke's operations lead opens the call with: "We want AI for the front desk."

That is a wish. Your first job is to turn it into something that can turn out true or false.

[[scene: wish]]

## Watch the work

Sit at a desk for a morning. Write down who asks, what the clerk looks up, where they walk and what they retype.

People describe the job they remember, and they remember the hard cases. The expensive part is often dull and happens forty times a day.

[[scene: desk-walk]]

Then get data: a ticket export, a call log, a tally sheet. It will be messy. What counts as a duplicate and what a blank means will change your answer, so write those choices down.

<details class="predict"><summary>Predict: booking questions are the most common ticket. Are they the best thing to automate?</summary>

Not necessarily. Rank by minutes, not by count. Then ask which of those minutes a tool could really remove.

[[scene: minutes]]

</details>

## Pick one slice

A good slice has volume, a clear right answer and cheap mistakes. Complaints fail the last two, so they stay with people.

"Help the front desk" is not a slice. This is:

[[scene: slice]]

[[exercise: build-baseline]]

## Set the number before you build

Agree three things with the person who pays: the metric, today's value over named dates, and the target. Add one guard metric.

[[scene: baseline]]

A tool that saves minutes by being confidently wrong has not helped. And once it is live, the old process is gone, so a skipped baseline cannot be recovered.

## Compare with the boring option

Google's ML guidance starts with "don't be afraid to launch a product without machine learning". Ask what a form, a keyword rule, an automatic message or a changed habit would do.

[[scene: boring]]

## Test the riskiest assumption first

List what must be true: the data is current, customers use the channel, the clerk trusts the answer. Pick the one that is both doubtful and fatal. Test it in days, not months.

[[scene: screen-test]]

## Say what is out, and who decides

Each line on the out-of-scope list prevents an argument later.

Name one person who accepts the result and one who can stop it. If nobody can say "this is done", it never is.

[[exercise: design-scope]]

## Where it breaks

- **The demo becomes the scope.** A quick prototype impresses, and now you maintain whatever it happened to do.
- **The baseline is a guess.** "About sixty calls a day" comes from memory. Count a week.
- **The data describes the logging, not the work.** Busy clerks skip the ticket, so the busiest hour can look quiet.
- **The hidden constraint.** A system updated once a day, a rule about who may contact customers, a shop that owns its records. These come out in asides, rarely when you ask "any constraints?".
- **Contradictions smoothed over.** Two people disagree and you keep the convenient account. Write both down and measure.
- **Proxy success.** "Messages handled" rises while customers still call, now annoyed.
