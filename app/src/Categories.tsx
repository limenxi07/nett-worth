import type { Place } from "./places";

/** Coffee, Matcha, Desserts and Drinks. Shows nothing for a place that has none. */
export function Categories({ categories }: Pick<Place, "categories">) {
  if (categories.length === 0) return null;
  return (
    <span className="categories">
      {categories.map((category) => (
        <span key={category}>{category === "Drinks" ? "Drinks (alcohol)" : category}</span>
      ))}
    </span>
  );
}
