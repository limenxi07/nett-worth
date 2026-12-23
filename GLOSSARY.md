# Glossary

The words this project uses, in code, tests and the app. Rules are in `.scratch/mvp/spec.md`.

- **Listing**: one business as Google Maps describes it, before any rules are applied.
- **Candidate**: a listing that qualifies: open, serves food or drink, in the area, and with enough reviews.
- **Place**: a candidate picked for the app. There are at most 200.
- **Trial place**: one of the 20 places (8 hawker stalls, 12 others) used to test the pipeline in slice 0. They are spread evenly from most to least reviewed.
- **Hawker stall**: a place inside Amoy Street Food Centre, Maxwell Food Centre or Lau Pa Sat. It needs 20 Google reviews to qualify, where other places need 100.
- **Counted review**: a review that Reviews+ uses. Blank, low-detail and freebie reviews are not counted, whatever their star rating.
- **Reviews+**: the app's stricter rating. It is the mean star rating of a place's newest 50 counted reviews.
- **Nett**: the price actually paid, with any service charge and GST included.
- **Typical spend**: the nett price range for one main and one drink.
- **Starting point**: where the user is travelling from. The default is Raffles Place MRT.
