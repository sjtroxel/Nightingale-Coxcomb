/**
 * A table of figures that becomes one block a row on a narrow screen, with each column's name before its value (site.css).
 * The roles are written out, because a browser stops treating a table as one when its rows are laid out another way.
 */
import type { ReactNode } from "react";

interface FiguresProps {
  /** What the first column is, then the others. */
  columns: readonly [string, ...string[]];
  rows: readonly { key: string; head: ReactNode; cells: readonly string[] }[];
  labelledBy: string;
}

export function Figures({ columns: [first, ...others], rows, labelledBy }: FiguresProps) {
  return (
    <table className="figures" role="table" aria-labelledby={labelledBy}>
      <thead role="rowgroup">
        <tr role="row">
          {[first, ...others].map((name) => (
            <th key={name} scope="col" role="columnheader">
              {name}
            </th>
          ))}
        </tr>
      </thead>
      <tbody role="rowgroup">
        {rows.map(({ key, head, cells }) => (
          <tr key={key} role="row">
            <th scope="row" role="rowheader">
              {head}
            </th>
            {others.map((name, index) => (
              <td key={name} role="cell" data-column={name}>
                {cells[index]}
              </td>
            ))}
          </tr>
        ))}
      </tbody>
    </table>
  );
}
