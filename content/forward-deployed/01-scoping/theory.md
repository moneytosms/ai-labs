# Scoping

Spoke runs 40 bike repair shops. Its operations lead opens the call with: "We want AI for the front desk."

That is a wish. **Scoping** means turning it into a small job that can turn out to have worked or not.

[[scene: wish]]

## Start by watching

Sit at a desk for a morning. Write down who asks, what the clerk looks up, where they walk and what they retype.

People describe the job they remember, and they remember the hard cases. The expensive part is often dull and happens thirty times a day.

[[scene: desk-walk]]

## Then count

Memory is not enough, so get the desk's log. Each line in it is a **ticket**: one customer contact, a label such as `booking`, and the minutes it took.

People type it in a hurry. The same label shows up as `Booking`, `booking ` and `BOOKING`. Your first job with any data is to make equal things look equal.

[[exercise: warmup-label]]

That was cleaning. Real logs have more of it: the same ticket twice, two ways to write a date, blank minutes. What you decide a blank means will change your answer, so write each decision down.

[[exercise: build-clean]]

## Where do the minutes go?

<details class="predict"><summary>Predict: bookings are the most common ticket. Are they the best thing to automate?</summary>

Not necessarily. Rank by minutes, not by count.

[[scene: minutes]]

</details>

Before trying a model, try the plainest thing: if the message contains "book", call it a booking. Such a **keyword rule** gives you a score that anything fancier has to beat. Its **coverage** is how often it answers at all. Its **accuracy** is how often those answers are right.

[[exercise: build-baseline]]

## Pick one slice

A **slice** is one kind of request, for a few shops, with one outcome. A good one happens often, has a clear right answer, and costs little when wrong. Complaints fail the last two, so they stay with people.

[[scene: slice]]

## Say what success means, before building

Agree with the person who pays on a **baseline** (today's number, over named dates) and a **target**. Add a **guard metric**.

[[scene: baseline]]

Once the new tool is live, the old way is gone. A baseline you skipped cannot be recovered.

## Ask what needs no AI

Google's advice on machine learning starts with "don't be afraid to launch a product without machine learning". Would a form, a rule, an automatic message or a changed habit do the job?

[[scene: boring]]

## Test the shakiest belief first

Every plan assumes things: the data is up to date, customers will read a text, the clerk will trust the answer. Find the one that is both doubtful and able to sink the plan. Test it in days, not months.

[[scene: screen-test]]

## Say what is out, and who decides

List what you will not do. Each line prevents an argument later.

Name one person who accepts the result and one who can stop it. If nobody can say "this is done", it never is.

[[exercise: design-scope]]

## Where it breaks

- **The demo becomes the scope.** A quick trial version impresses people, and now you look after whatever it happened to do.
- **The baseline is a guess.** "About sixty calls a day" comes from memory. Count a week.
- **The log shows the logging, not the work.** Busy clerks skip the ticket, so the busiest hour can look quiet.
- **The hidden limit.** A system updated once a day, or a rule about who may contact customers. These come out in passing remarks, rarely when you ask for them.
- **Disagreement smoothed over.** Two people tell it differently and you keep the handy version. Write both down and measure.
- **The wrong thing goes up.** "Messages handled" rises while customers still call, now annoyed.
