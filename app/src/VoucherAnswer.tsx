import { LONG_DATE } from "./dates";
import type { Vouchers } from "./places";

/** Whether a place takes CDC vouchers, by the rules in nettworth/cdc_vouchers.py. */
export function VoucherAnswer({ vouchers }: { vouchers: Vouchers | null }) {
  return (
    <section aria-labelledby="vouchers">
      <h2 id="vouchers">CDC vouchers</h2>
      {vouchers ? (
        <>
          <p>
            <strong>{vouchers.answer}</strong>
          </p>
          <Basis {...vouchers} />
          <a className="maps" href="https://www.gowhere.gov.sg/cdcvouchers" target="_blank" rel="noopener noreferrer">
            CDC Vouchers GoWhere
          </a>
        </>
      ) : (
        <p>Unknown</p>
      )}
    </section>
  );
}

/** What the answer is based on. Being missing from the list never means a place does not take them. */
function Basis({ answer, review_count, date }: Vouchers) {
  const day = date && LONG_DATE.format(new Date(date));
  if (answer === "Reviews say yes" || answer === "Reviews say no") {
    if (review_count === 0) return null; // the owner's own answer
    const reviews = `${review_count} review${review_count === 1 ? "" : "s"}`;
    return <p>{`From ${reviews}${day ? `, the latest on ${day}` : ""}`}</p>;
  }
  return (
    <>
      {answer === "On official list" ? null : (
        <p>It may still take them. Look for a CDC Vouchers sticker, or ask</p>
      )}
      {day ? <p className="updated">List checked {day}</p> : null}
    </>
  );
}
