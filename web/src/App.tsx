import { BUILD, REPOSITORY, commitUrl } from "./build";
import type { Build } from "./build";
import { copy as fileCopy, entryOf, fillSlots } from "./copy";
import type { Copy } from "./copy";
import { page as filePage } from "./data";
import type { Page } from "./data";
import { formatCount, formatInterval, formatLevel, formatPercent } from "./format";

const PAGE = "skeleton";
const NAME = "Nightingale Coxcomb";

interface Props {
  copy?: Copy;
  page?: Page;
  build?: Build;
}

/**
 * The skeleton's one page (Phase 1.5 IMPLEMENTATION doc section 12.1): plain, one column, the browser's own fonts and
 * colors. Every sentence comes from the copy file, by key, in the order the file lists them (the test "renders the
 * entries in the file's order" holds the two equal); the numbers come from the page's data through src/format.ts and
 * are never typed into a sentence. No element carries a style: the policy forbids it (vercel.json).
 *
 * `copy`, `page` and `build` default to the real files and the real git state; a test hands in made-up ones.
 */
export function App({ copy = fileCopy, page = filePage, build = BUILD }: Props) {
  const text = (key: string) => entryOf(copy, PAGE, key).text;
  const { figure } = page;
  const figureText = fillSlots(entryOf(copy, PAGE, "figure"), {
    correct: formatCount(figure.count),
    n: formatCount(figure.of),
    percent: formatPercent(figure.value),
    interval: formatInterval(figure.interval.low, figure.interval.high),
    level: formatLevel(figure.interval.level),
  });
  return (
    <main>
      <h1>{NAME}</h1>
      <p data-copy="what-this-is">{text("what-this-is")}</p>
      <p data-copy="figure">{figureText}</p>
      <p data-copy="caveat">{text("caveat")}</p>
      <p data-copy="notice">{text("notice")}</p>
      <p data-copy="independence">{text("independence")}</p>
      <dl>
        <dt data-copy="citation-label">{text("citation-label")}</dt>
        <dd data-copy="citation">{text("citation")}</dd>
        <dt data-copy="source-code-label">{text("source-code-label")}</dt>
        <dd>
          <a href={REPOSITORY}>{REPOSITORY.replace("https://", "")}</a>
        </dd>
        <dt data-copy="built-from-label">{text("built-from-label")}</dt>
        <dd>
          <a href={commitUrl(build.commit)}>{build.commit.slice(0, 7)}</a>
          {build.dirty && (
            <>
              {" "}
              <span data-copy="built-from-dirty">{text("built-from-dirty")}</span>
            </>
          )}
        </dd>
      </dl>
    </main>
  );
}
