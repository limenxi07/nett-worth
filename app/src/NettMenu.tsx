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
  "Service charge added":
    "The menu says only service charge is extra. GST is either in its prices already or not charged.",
  "GST added": "The menu says only GST is extra, so no service charge has been added.",
  "Assumed nett":
    "The menu does not mention charges. For a hawker place, that is taken to mean there are none.",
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
      ) : menu.dishes.length === 0 && menu.website ? (
        <p>
          No prices to show.{" "}
          <a href={menu.website} target="_blank" rel="noopener noreferrer">
            See the menu online
          </a>
          .
        </p>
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

/** Each type opens by itself, because a menu can have over 200 prices. */
function Dishes({ dishes }: { dishes: Menu["dishes"] }) {
  const sections = HEADINGS.map(([type, heading]) => ({
    type,
    heading,
    groups: groupVersions(dishes.filter((dish) => dish.type === type)),
  })).filter(({ groups }) => groups.length > 0);
  const longest = Math.max(...sections.map(({ groups }) => groups.length));
  // Mains start open or, with none, the longest section, such as a bakery's desserts.
  const first =
    sections.find(({ type }) => type === "Main") ??
    sections.find(({ groups }) => groups.length === longest);
  return sections.map((section) => (
    <details key={section.type} open={section === first}>
      <summary>
        {section.heading} ({section.groups.length})
      </summary>
      <ul className="prices" aria-label={section.heading}>
        {section.groups.map((group) => (
          <DishGroup key={group.key} group={group} />
        ))}
      </ul>
    </details>
  ));
}

function DishGroup({ group: { name, versions } }: { group: Group }) {
  const [first] = versions;
  if (first && versions.length === 1) return <DishRow name={first.dish.name} dish={first.dish} />;
  // Sizes usually share a description. If they do, it is shown once, under the dish's name.
  const shared = versions.every(({ dish }) => dish.description === first?.dish.description);
  return (
    <li>
      {name}
      {shared ? <Note text={first?.dish.description} /> : null}
      <ul>
        {versions.map(({ version, dish }) => (
          <DishRow
            key={dish.name}
            name={version}
            dish={shared ? { ...dish, description: null } : dish}
          />
        ))}
      </ul>
    </li>
  );
}

function DishRow({ name, dish, month }: { name: string; dish: Priced; month?: string }) {
  return (
    <li className="row">
      <span>
        {name}
        <Note text={dish.description} />
        <Note text={month} />
      </span>{" "}
      <Price dish={dish} />
    </li>
  );
}

function Note({ text }: { text: string | null | undefined }) {
  return text ? <span className="note"> {text}</span> : null;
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
  versions: { version: string; dish: Priced }[];
}

/** Puts "Laksa (Small)" and "Laksa (Large)" together. The AI is told to write a dish's size or
 * version in brackets at the end. */
function groupVersions(dishes: Priced[]): Group[] {
  const groups = new Map<string, Group>();
  for (const dish of dishes) {
    const [, name, version] = /^(.*\S)\s*\(([^()]+)\)$/.exec(dish.name) ?? [];
    // A dish with nothing in brackets stays apart, because which version it is is not known.
    const key = name ? `${name} (` : dish.name;
    const group = groups.get(key) ?? { key, name: name ?? dish.name, versions: [] };
    group.versions.push({ version: version ?? dish.name, dish });
    groups.set(key, group);
  }
  return [...groups.values()];
}

function Promotions({ promotions }: { promotions: Menu["promotions"] }) {
  if (promotions.length === 0) return null;
  return (
    <>
      <h3 id="promotions">Promotions</h3>
      <p>These may have ended. The month is when each was posted, or its web page last changed.</p>
      <ul className="prices" aria-labelledby="promotions">
        {promotions.map((one) => (
          <DishRow
            key={one.name}
            name={one.name}
            dish={one}
            month={one.month ? MONTH.format(new Date(one.month)) : "date unknown"}
          />
        ))}
      </ul>
    </>
  );
}
