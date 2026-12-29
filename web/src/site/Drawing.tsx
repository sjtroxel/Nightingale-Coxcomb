import { DRAWINGS } from "./drawings";
import type { Crayon, Mark, StoryId } from "./drawings";

// Crayon strokes run at a slightly different slant for each color, as a hand's would.
const SLANT: Record<Crayon, number> = { wood: -38, gold: -28, blue: -52, sage: -34, ink: -45, paper: 0 };

function CrayonMark({ mark, id }: { mark: Mark; id: string }) {
  const { kind, color, d } = mark;
  if (kind === "line") return <path className={`crayon-line crayon-${color}`} d={d} />;
  if (kind === "dot") return <path className={`crayon-dot crayon-${color}`} d={d} />;
  return (
    <>
      <path className="crayon-under" d={d} />
      {color !== "paper" && (
        <>
          <path className={`crayon-tint crayon-${color}`} d={d} />
          <path d={d} fill={`url(#crayon-${id}-${color})`} />
        </>
      )}
      <path className={`crayon-line crayon-edge-${color}`} d={d} />
    </>
  );
}

/**
 * One story's drawing, in crayon. Colors come from drawings.css, so it follows morning and night. It has no style
 * attribute: the site's security policy forbids them. The wobble and the wax grain are an SVG filter, which the browser
 * draws once: about a tenth of a second for the largest on a slowed-down processor (Part A doc section 14.5).
 */
interface DrawingProps {
  story: StoryId;
  /** The drawing is on the page already, so this one needs ids of its own. */
  again?: boolean;
}

export function Drawing({ story, again = false }: DrawingProps) {
  const id = again ? `${story}-again` : story;
  const { alt, marks } = DRAWINGS[story];
  const filled = [...new Set(marks.filter((m) => m.kind === "shape").map((m) => m.color))].filter(
    (color) => color !== "paper",
  );
  return (
    <svg className="crayon" viewBox="0 0 240 180" role="img" aria-label={alt}>
      <defs>
        {filled.map((color) => (
          <pattern
            key={color}
            id={`crayon-${id}-${color}`}
            width="7"
            height="7"
            patternUnits="userSpaceOnUse"
            patternTransform={`rotate(${SLANT[color]})`}
          >
            <path className={`crayon-stroke crayon-${color}`} d="M0 3.5H7" />
          </pattern>
        ))}
        <filter id={`crayon-${id}`} x="-5%" y="-5%" width="110%" height="110%">
          <feTurbulence type="fractalNoise" baseFrequency="0.035" numOctaves="2" seed="4" result="wobble" />
          <feDisplacementMap in="SourceGraphic" in2="wobble" scale="7" result="drawn" />
          <feTurbulence type="fractalNoise" baseFrequency="0.5" numOctaves="3" seed="9" />
          <feColorMatrix values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 -3.2 2.55" result="grain" />
          <feComposite in="drawn" in2="grain" operator="in" />
        </filter>
      </defs>
      <g filter={`url(#crayon-${id})`}>
        {marks.map((mark, index) => (
          <CrayonMark key={index} mark={mark} id={id} />
        ))}
      </g>
    </svg>
  );
}
