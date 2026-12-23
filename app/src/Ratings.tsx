import { LONG_DATE, SHORT_DATE } from "./dates";
import type { ReviewsPlus } from "./places";

/** Reviews+ and the dish lists of one place. */
export function Ratings({ reviewsPlus }: { reviewsPlus: ReviewsPlus | null }) {
  return (
    <section aria-labelledby="reviews-plus">
      <h2 id="reviews-plus">Reviews+</h2>
      {reviewsPlus ? (
        <>
          <Rating reviewsPlus={reviewsPlus} />
          {reviewsPlus.freebies_for_reviews ? <p className="freebies">Freebies for reviews</p> : null}
          <Dishes order={reviewsPlus.order_this} skip={reviewsPlus.maybe_skip} />
        </>
      ) : (
        <p>Unknown</p>
      )}
      <HowItWorks />
      {reviewsPlus ? (
        <p className="updated">
          Ratings and dishes last updated {LONG_DATE.format(new Date(reviewsPlus.updated))}
        </p>
      ) : null}
    </section>
  );
}

function Rating({ reviewsPlus }: { reviewsPlus: ReviewsPlus }) {
  const { rating, counted, oldest, newest } = reviewsPlus;
  if (rating === null || !oldest || !newest) return <p>Not enough data</p>;
  const [from, to] = [oldest, newest].map((date) => SHORT_DATE.format(new Date(date)));
  return (
    <p>
      <span className="rating">
        <strong>{rating.toFixed(1)}</strong> out of 5
      </span>
      From {counted} reviews, {from} to {to}
    </p>
  );
}

function Dishes({ order, skip }: { order: string[] | null; skip: string[] | null }) {
  if (!order || !skip) return <p>Dishes to order or skip: Unknown</p>;
  if (order.length + skip.length === 0) return <p>Not enough dish mentions</p>;
  return (
    <>
      <DishList id="order-this" title="Order this" dishes={order} />
      <DishList id="maybe-skip" title="Maybe skip" dishes={skip} />
    </>
  );
}

function DishList({ id, title, dishes }: { id: string; title: string; dishes: string[] }) {
  if (dishes.length === 0) return null;
  return (
    <>
      <h3 id={id}>{title}</h3>
      <ul className="dishes" aria-labelledby={id}>
        {dishes.map((dish) => (
          <li key={dish}>{dish}</li>
        ))}
      </ul>
    </>
  );
}

// These are the rules in nettworth/reviews_plus.py and nettworth/dishes.py. Keep them the same.
function HowItWorks() {
  return (
    <details>
      <summary>How Reviews+ works</summary>
      <p>
        Reviews+ is the average star rating of up to 50 of a place’s newest reviews that count. It
        needs at least 20. These are left out, however many stars they give:
      </p>
      <ul>
        <li>Stars with no text</li>
        <li>Reviews under 5 words with no specific detail, such as “Nice!”</li>
        <li>Reviews that mention something given or offered in exchange for a review</li>
      </ul>
      <p>
        If a review from the last 12 months mentions such an offer, the place is marked “Freebies for
        reviews”. No stars are taken off.
      </p>
      <p>A dish is listed only if at least 3 reviewers clearly liked or disliked it.</p>
    </details>
  );
}
