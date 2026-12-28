# Scoping memo: front desk

Dana, here is what I propose to do first.

## The problem, as we currently understand it
You see bookings as the main cost, Kim sees "is my bike ready" calls, and Marta sees missed bookings. We cannot tell from memory, so week one is measurement: two shops keep a tally of every contact and its minutes, Monday to Sunday, including the ones too busy for the ticket log.

## Slice
If the tally agrees with Kim: repair status contacts, two shops. They are frequent, have one right answer, and a mistake is cheap to correct.

## Success
Metric: desk minutes per week spent on status contacts. Baseline: the week-one tally. Target: half of it, six weeks after launch. Guard: customers told a bike is ready when it is not, which must stay at zero.

## The constraint that matters
Jobs are marked done at close of day, so the screen is wrong for most of the day. Anything that reads it, human or AI, will give stale answers. Mechanics need to mark a job done when they rack the bike.

## Riskiest assumption
Mechanics will do that. Test: one shop, one week, a single tap per finished job, and someone compares the screen with the rack twice a day. If more than one in ten is wrong, we stop and fix the workflow.

## The boring option
Send an automatic text when a job is marked done. No model. I expect this removes most calls; an assistant has to earn its place on what is left.

## Out of scope
Price quotes, complaints, phone voice, bookings, the other 38 shops, and any reduction in desk hours.

## Who decides
You run the trial. Marta approves the wording and sending of customer messages before anything goes out. You and Marta review the number at week six.
