/** A sentence with a slot that holds more than text, such as the name of a field set as code. */
import { Fragment } from "react";
import type { ReactNode } from "react";

interface FilledProps {
  /** The sentence, its `{slots}` left in. */
  text: string;
  /** What goes into each; a slot that is missing, or one that the sentence lacks, is refused. */
  slots: Readonly<Record<string, ReactNode>>;
}

export function Filled({ text, slots }: FilledProps) {
  const pieces = text.split(/\{(\w+)\}/);
  const names = new Set(pieces.filter((_, index) => index % 2 === 1));
  for (const name of Object.keys(slots))
    if (!names.has(name)) throw new Error(`Filled: the sentence has no slot {${name}}`);
  return pieces.map((piece, index) => {
    if (index % 2 === 0) return piece;
    if (!(piece in slots)) throw new Error(`Filled: no value for the slot {${piece}}`);
    return <Fragment key={index}>{slots[piece]}</Fragment>;
  });
}
