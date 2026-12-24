import { LONG_DATE, MONTH } from "./dates";
import type { Charges, DishType, Menu, Priced } from "./places";

const HEADINGS: [DishType, string][] = [
  ["Main", "Mains"],
  ["Side", "Sides"],
  ["Dessert", "Desserts"],
  ["Drink", "Drinks"],
  ["Other", "Other"],
];

// These are the rules in _charges in nettworth/menus.py. Keep them the same.
const EXPLAINED: Record<Charges, string> = {
  "Nett on menu": "The menu’s own prices already include any charges.",
  "Charges added": "Service charge and GST have been added to the menu’s prices.",
  "Assumed nett": "The menu does not mention charges. Hawker stalls rarely have any.",
  "Charges estimated":
    "The menu does not say if service charge and GST are extra, so these prices include both.",
};

interface Props {
  menu: Menu | null;
  googleMaps: string;
  now: Date;
}

/** The nett menu of one place, and any promotions. */
export function NettMenu({ menu, googleMaps, now }: Props) {
  return (
    <section aria-labelledby="menu">
      <h2 id="menu">Nett menu</h2>
      {!menu ? (
        <p>Unknown</p>
      ) : menu.dishes.length === 0 ? (
        <p>
          No menu found. There may be one on{" "}
          <a href={googleMaps} target="_blank" rel="noopener noreferrer">
            Google Maps
          </a>
          .
        </p>
      ) : (
        <>
          <Source menu={menu} now={now} />
          {menu.charges ? (
            <p>
              <strong>{menu.charges}.</strong> {EXPLAINED[menu.charges]}
            </p>
          ) : null}
          <Dishes dishes={menu.dishes} />
          <Promotions promotions={menu.promotions} />
        </>
      )}
      {menu ? (
        <p className="updated">Menu last updated {LONG_DATE.format(new Date(menu.updated))}</p>
      ) : null}
    </section>
  );
}

function Source({ menu, now }: { menu: Menu; now: Date }) {
  if (menu.website) {
    return (
      <p>
        From{" "}
        <a href={menu.website} target="_blank" rel="noopener noreferrer">
          the place’s website
        </a>
        , read on {LONG_DATE.format(new Date(menu.updated))}
      </p>
    );
  }
  if (!menu.photo_posted) return <p>Photo date unknown</p>;
  return (
    <>
      <p>Menu photo posted: {MONTH.format(new Date(menu.photo_posted))}</p>
      {isOverAYearOld(menu.photo_posted, now) ? (
        <p className="warning">This photo is more than 12 months old. Prices may be higher now.</p>
      ) : null}
    </>
  );
}

function isOverAYearOld(date: string, now: Date): boolean {
  const yearAgo = new Date(now);
  yearAgo.setUTCFullYear(yearAgo.getUTCFullYear() - 1);
  return date < yearAgo.toISOString().slice(0, 10);
}

/** Each type opens by itself, because a menu can have over 200 prices. The first starts open. */
function Dishes({ dishes }: { dishes: Menu["dishes"] }) {
  return HEADINGS.map(([type, heading]) => ({
    heading,
    groups: groupSizes(dishes.filter((dish) => dish.type === type)),
  }))
    .filter(({ groups }) => groups.length > 0)
    .map(({ heading, groups }, index) => (
      <details key={heading} open={index === 0}>
        <summary>
          {heading} ({groups.length})
        </summary>
        <ul className="prices" aria-label={heading}>
          {groups.map((group) => (
            <DishGroup key={group.key} group={group} />
          ))}
        </ul>
      </details>
    ));
}

function DishGroup({ group: { name, sizes } }: { group: Group }) {
  const [first] = sizes;
  if (first && sizes.length === 1) return <DishRow name={first.dish.name} dish={first.dish} />;
  return (
    <li>
      {name}
      <ul>
        {sizes.map(({ size, dish }) => (
          <DishRow key={dish.name} name={size} dish={dish} />
        ))}
      </ul>
    </li>
  );
}

function DishRow({ name, dish }: { name: string; dish: Priced }) {
  return (
    <li className="row">
      <span>{name}</span> <Price dish={dish} />
    </li>
  );
}

function Price({ dish }: { dish: Priced }) {
  return (
    <span className="price">
      ${dish.nett_price.toFixed(2)}
      {dish.estimated ? " est." : ""}
    </span>
  );
}

interface Group {
  key: string;
  name: string;
  sizes: { size: string; dish: Priced }[];
}

/** Puts "Laksa (Small)" and "Laksa (Large)" together. The AI writes sizes in brackets at the end. */
function groupSizes(dishes: Priced[]): Group[] {
  const groups = new Map<string, Group>();
  for (const dish of dishes) {
    const [, name, size] = /^(.*\S)\s*\(([^()]+)\)$/.exec(dish.name) ?? [];
    // A dish with no size stays apart from its sizes, because which size it is is not known.
    const key = name ? `${name} (` : dish.name;
    const group = groups.get(key) ?? { key, name: name ?? dish.name, sizes: [] };
    group.sizes.push({ size: size ?? dish.name, dish });
    groups.set(key, group);
  }
  return [...groups.values()];
}

function Promotions({ promotions }: { promotions: Menu["promotions"] }) {
  if (promotions.length === 0) return null;
  return (
    <>
      <h3 id="promotions">Promotions</h3>
      <p>These may have ended. The month is when each was posted.</p>
      <ul className="prices" aria-labelledby="promotions">
        {promotions.map((one) => (
          <li className="row" key={one.name}>
            <span>
              {one.name}{" "}
              <span className="month">
                {one.month ? MONTH.format(new Date(one.month)) : "date unknown"}
              </span>
            </span>{" "}
            <Price dish={one} />
          </li>
        ))}
      </ul>
    </>
  );
}
