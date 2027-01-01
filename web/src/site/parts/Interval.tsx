/**
 * The results page's two charts, as rows of SVG drawn when the site is built (Phase 6 Part B IMPLEMENTATION doc section 5): a dot for
 * a share or a difference, and a line through it for its interval. Places are in percent of the row's width, so a row
 * fits any screen and its words keep their size. Every value is also in the words beside its row, so the drawings are
 * hidden from a screen reader. One quiet color for every setup: a color each, or a shade by score, would rank them.
 */
import type { Interval } from "../read/results";

/** The ends of the scores' scale, which the page names in words. */
export const SCALE = { from: 0.5, to: 0.95 } as const;
/** How far the differences' scale goes to each side of "the same". */
export const REACH = 0.25;

const EDGE = 2;
const place = (share: number) => `${(EDGE + share * (100 - 2 * EDGE)).toFixed(2)}%`;

/** Where a share stands on the scores' scale. A value off the scale would be drawn off the page, so it is refused. */
function onScale(value: number): string {
  if (value < SCALE.from || value > SCALE.to) throw new Error(`Interval: ${value} is off the chart's scale`);
  return place((value - SCALE.from) / (SCALE.to - SCALE.from));
}

function onReach(value: number): string {
  if (Math.abs(value) > REACH) throw new Error(`Interval: a difference of ${value} is off the chart's scale`);
  return place((value + REACH) / (2 * REACH));
}

const DRAWN = { className: "strip", width: "100%", "aria-hidden": true, focusable: false } as const;

interface Marked {
  value: number;
  interval: Interval;
}

function Mark({ value, interval, at, y }: Marked & { at: (value: number) => string; y: number }) {
  return (
    <>
      <line className="range" x1={at(interval.low)} x2={at(interval.high)} y1={y} y2={y} />
      <circle className="dot" cx={at(value)} cy={y} r="7" />
    </>
  );
}

interface Landmarks {
  floor: number;
  band: { low: number; high: number };
}

/** One setup's share, with the two landmarks every row has. */
export function ScoreRow({ floor, band, ...marked }: Marked & Landmarks) {
  return (
    <svg {...DRAWN} height="44">
      {/* A rectangle has a width, which no place can give it: a thick line from end to end is the same shape. */}
      <svg
        x={onScale(band.low)}
        width={`${((band.high - band.low) / (SCALE.to - SCALE.from)) * (100 - 2 * EDGE)}%`}
      >
        <rect className="band-mark" width="100%" height="44" />
      </svg>
      <line className="floor" x1={onScale(floor)} x2={onScale(floor)} y1="0" y2="44" />
      <Mark {...marked} at={onScale} y={22} />
    </svg>
  );
}

/** What the two landmarks are, over the rows. Each name is two lines, and the second is at the right end. */
export function ScoreHeads({ floor, names }: { floor: number; names: { floor: string[]; band: string[] } }) {
  return (
    <svg {...DRAWN} height="50">
      {names.floor.map((line, index) => (
        <text key={line} x={onScale(floor)} y={18 + index * 21} textAnchor="middle">
          {line}
        </text>
      ))}
      {names.band.map((line, index) => (
        <text key={line} x="100%" y={18 + index * 21} textAnchor="end">
          {line}
        </text>
      ))}
    </svg>
  );
}

/** The scores' scale, under the rows. */
export function ScoreAxis({ ticks }: { ticks: readonly { value: number; name: string }[] }) {
  return (
    <svg {...DRAWN} height="32">
      <line className="tick" x1={place(0)} x2={place(1)} y1="0.5" y2="0.5" />
      {ticks.map(({ value, name }) => (
        <g key={name}>
          <line className="tick" x1={onScale(value)} x2={onScale(value)} y1="0" y2="7" />
          <text x={onScale(value)} y="26" textAnchor="middle">
            {name}
          </text>
        </g>
      ))}
    </svg>
  );
}

/** One difference, on a scale with "the same" in its middle. */
export function DifferenceRow({ names, ...marked }: Marked & { names: [string, string, string] }) {
  return (
    <svg {...DRAWN} height="68">
      <line className="floor" x1={onReach(0)} x2={onReach(0)} y1="0" y2="40" />
      <Mark {...marked} at={onReach} y={20} />
      {names.map((name, index) => (
        <text
          key={name}
          x={`${index * 50}%`}
          y="62"
          textAnchor={(["start", "middle", "end"] as const)[index]}
        >
          {name}
        </text>
      ))}
    </svg>
  );
}
