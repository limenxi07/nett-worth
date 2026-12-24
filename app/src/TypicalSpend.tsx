import { LONG_DATE } from "./dates";
import type { Spend } from "./places";

/** What a typical meal costs, as one $10 band. */
export function TypicalSpend({ spend }: { spend: Spend | null }) {
  return (
    <section aria-labelledby="spend">
      <h2 id="spend">Typical spend</h2>
      {spend?.band ? (
        <>
          <p>
            <span className="figure">
              <strong>
                {spend.band}
                {spend.estimated ? " est." : ""}
              </strong>{" "}
              for one person
            </span>
            {spend.source}
          </p>
          {spend.may_have_changed ? <p className="warning">Prices may have changed</p> : null}
        </>
      ) : (
        <p>Unknown</p>
      )}
      {spend ? (
        <p className="updated">Spend last updated {LONG_DATE.format(new Date(spend.updated))}</p>
      ) : null}
    </section>
  );
}
