import type { Label as LabelText } from "../read/records";
import { curly } from "../words";

/**
 * A label: its words, with a small shape in a quiet color beside them (his, 2026-12-25). The words carry the meaning; the
 * shape is hidden from a screen reader, and no color stands for good or bad (planning/06 section 8.2).
 */
export const LABEL_CLASS: Record<LabelText, string> = {
  "Doesn't seem to stand in the way": "k-stand",
  "May stand in the way": "k-may",
  "The story doesn't say. Ask the care team.": "k-say",
  "Doesn't seem to apply to this story": "k-apply",
};

const SHAPES: Record<LabelText, React.ReactElement> = {
  "Doesn't seem to stand in the way": (
    <circle cx="8" cy="8" r="5.6" fill="none" stroke="currentColor" strokeWidth="1.6" />
  ),
  "May stand in the way": <path d="M8 1.8 14.2 8 8 14.2 1.8 8Z" fill="currentColor" />,
  "The story doesn't say. Ask the care team.": (
    <>
      <path
        d="M5 5.4c.1-1.9 1.4-3 3.1-3 1.8 0 3.1 1.1 3.1 2.7 0 2.2-2.9 2.4-3 4.9"
        fill="none"
        stroke="currentColor"
        strokeWidth="1.7"
        strokeLinecap="round"
      />
      <circle cx="8.1" cy="13.2" r="1.1" fill="currentColor" />
    </>
  ),
  "Doesn't seem to apply to this story": (
    <path d="M2.5 8h11" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" />
  ),
};

export function Label({ label }: { label: LabelText }) {
  return (
    <p className={`label ${LABEL_CLASS[label]}`}>
      <svg viewBox="0 0 16 16" width="18" height="18" aria-hidden="true">
        {SHAPES[label]}
      </svg>
      {curly(label)}
    </p>
  );
}
