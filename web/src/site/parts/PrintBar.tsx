interface PrintBarProps {
  /** "#" stands for the count. */
  one: string;
  many: string;
  all: string;
  chosen: string;
  page: string;
}

/** The count and the two buttons, `hidden` until the page's script (page.ts) runs and fills in the count. */
export function PrintBar({ one, many, all, chosen, page }: PrintBarProps) {
  return (
    <div className="q-print" hidden>
      {/* The page's script fills this in; "#" stands for the count. */}
      <p role="status" data-one={one} data-many={many} />
      <button type="button" className="button" data-print="questions" data-all={all} data-chosen={chosen}>
        {all}
      </button>
      <button type="button" className="button" data-print="page">
        {page}
      </button>
    </div>
  );
}
