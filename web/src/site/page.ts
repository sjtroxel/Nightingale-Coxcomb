/**
 * The trial page's script (Phase 6 Part A IMPLEMENTATION doc section 4.1 items 2 and 4), in two parts. First, as the reader moves down a long page, the
 * "on this page" list says which section they are in and marks it. On a wide screen the list stays at the top of the
 * window (site.css); choosing a link, pressing Escape or clicking elsewhere closes it there. Second,
 * choosing questions and printing them. Every word and link is in the page without this script. Nothing is stored or sent.
 *
 * It is built as a classic script and deferred, so it holds no import and no export and runs once the page is read.
 */
(() => {
  const nav = document.querySelector<HTMLElement>(".on-page");
  const list = nav?.querySelector("details");
  const here = nav?.querySelector<HTMLElement>(".here");
  if (!nav || !list || !here) return;

  const wide = window.matchMedia("(min-width: 960px)");
  const stops = [...nav.querySelectorAll<HTMLAnchorElement>("a[href^='#']")].flatMap((link) => {
    const target = document.getElementById(link.hash.slice(1));
    return target === null ? [] : [{ link, target }];
  });

  /** The section being read: the last one whose heading has passed the top part of the window. */
  function mark(): void {
    const line = window.innerHeight * 0.3;
    // A section whose script has not come is `hidden`, and has no place on the page.
    const current = stops
      .filter(({ target }) => !target.closest("[hidden]") && target.getBoundingClientRect().top <= line)
      .at(-1);
    for (const { link } of stops) {
      if (link === current?.link) link.setAttribute("aria-current", "location");
      else link.removeAttribute("aria-current");
    }
    // A trial can have "Cohort 2 only" on both lists, so a heading is named after the list it is on.
    const list = current?.link.closest("ul ul")?.closest("li")?.querySelector("a");
    const names = [list, current?.link].map((link) => link?.textContent).filter(Boolean);
    here!.textContent = names.join(" ");
  }

  let waiting = false;
  function soon(): void {
    if (waiting) return;
    waiting = true;
    window.requestAnimationFrame(() => {
      waiting = false;
      mark();
    });
  }

  function close(): void {
    if (wide.matches) list!.open = false;
  }

  nav.addEventListener("click", (event) => {
    if ((event.target as Element).closest("a") !== null) close();
  });
  document.addEventListener("click", (event) => {
    if (!nav.contains(event.target as Node)) close();
  });
  nav.addEventListener("keydown", (event) => {
    if (event.key !== "Escape" || !list.open) return;
    list.open = false;
    list.querySelector("summary")?.focus();
  });
  window.addEventListener("scroll", soon, { passive: true });
  window.addEventListener("resize", soon);
  mark();
})();

/**
 * Choosing and printing (section 8). The style sheet for print does the work: `data-print="questions"` on the page's root
 * leaves only what a family would carry, and of the questions only the checked ones, if any are. The browser's own print
 * command always prints the whole page.
 */
(() => {
  const root = document.documentElement;
  const section = document.querySelector<HTMLElement>(".questions");
  const bar = section?.querySelector<HTMLElement>(".q-print");
  const status = bar?.querySelector<HTMLElement>("[role='status']");
  const button = bar?.querySelector<HTMLElement>("button[data-print='questions']");
  if (!section || !bar || !status || !button) return;

  function count(): void {
    const chosen = section!.querySelectorAll("input:checked").length;
    const words = chosen === 1 ? status!.dataset.one : status!.dataset.many;
    status!.textContent = chosen === 0 ? "" : words!.replace("#", String(chosen));
    button!.textContent = (chosen === 0 ? button!.dataset.all : button!.dataset.chosen)!;
  }

  /** True from a press of a button until the browser starts to print, so its own print command can be told apart. */
  let pressed = false;
  let opened: HTMLDetailsElement[] = [];

  bar.addEventListener("click", (event) => {
    const kind = (event.target as Element).closest("button")?.dataset.print;
    if (kind === undefined) return;
    if (kind === "questions") root.dataset.print = kind;
    else delete root.dataset.print;
    pressed = true;
    window.print();
  });
  window.addEventListener("beforeprint", () => {
    if (!pressed) delete root.dataset.print;
    pressed = false;
    if (root.dataset.print !== undefined) return;
    // Every rule of the trial is on the paper, the closed section's too.
    const more = [...document.querySelectorAll<HTMLDetailsElement>(".not-applying:not([open])")];
    for (const details of more) details.open = true;
    opened = [...opened, ...more];
  });
  window.addEventListener("afterprint", () => {
    for (const details of opened) details.open = false;
    opened = [];
  });

  // A question's link may lead to a rule in the closed section, which not every browser opens by itself.
  section.addEventListener("click", (event) => {
    const link = (event.target as Element).closest<HTMLAnchorElement>("a[href^='#']");
    const closed = link && document.getElementById(link.hash.slice(1))?.closest("details");
    if (closed) closed.open = true;
  });

  section.addEventListener("change", count);
  window.addEventListener("pageshow", count);
  for (const part of section.querySelectorAll<HTMLElement>(".q-choose, .q-print")) part.hidden = false;
  count();
})();
