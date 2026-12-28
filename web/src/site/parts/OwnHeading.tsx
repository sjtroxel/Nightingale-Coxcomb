import type { Item } from "../trial";

/** A heading of the trial's own, in its place among the rules. */
export function OwnHeading({ item }: { item: Extract<Item, { kind: "heading" }> }) {
  const Heading = item.depth === 0 ? "h3" : "h4";
  return (
    <Heading className="own-heading" data-quoted="" id={item.id}>
      {item.heading.text}
    </Heading>
  );
}
