# Booking on a bad model day

## Slow

A chat turn has a deadline of 8 seconds. The page shows that it is working at once, and after 4 seconds offers a "book with the form" link. At most 8 of the 20 workers may wait on the model. Normally about 2 are in use. When all 8 are taken, new messages get the form immediately, so booking, search and shop pages always have 12 workers.

## Retries

Only the server's model client retries: one extra attempt on a timeout, 429 or 5xx, after a jittered pause, and only if time is left in the 8 seconds. Retries may be at most 10% of calls. The browser does not retry by itself.

## Down

After 5 failed attempts in a row the breaker opens for 30 seconds, then allows one trial. While open, the chat box is replaced by the booking form, filled in with what the customer already typed. The form reads slots straight from the database and never calls the model. The message is honest: "The assistant is unavailable. You can still book here."

## No double booking

When the customer is shown a slot to confirm, the server creates a booking intent id. Confirming sends that id. The booking table has a unique constraint on it, so a double click or a retried request returns the existing booking. A second unique constraint on shop and slot stops two customers taking one slot.

## Wrong

The model proposes; code decides. `find_slots` reads opening hours from the shop record, so Sunday has no slots. `create_booking` is not run by the model directly: it produces a confirmation card with shop, day, time and name, and only the customer's click books it. The shop comes from the page the customer is on. Arguments that fail validation are returned to the model once, then the customer gets the form.

## Noticing and recovering

We alert when the 95th percentile turn is over 6 seconds for 5 minutes, when the breaker opens, and when more than 2% of proposed slots are rejected by validation. Recovery needs no action: the trial call closes the breaker. A test in CI runs booking with a model that times out, and once a month we switch the model off in staging and book a repair by hand.
