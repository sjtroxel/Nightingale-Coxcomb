/**
 * The trial page's script (Phase 6 Part A IMPLEMENTATION doc section 4.1 item 4): as the reader moves down a long page, the
 * "on this page" list says which section they are in and marks it. On a wide screen the list stays at the top of the
 * window (site.css); choosing a link, pressing Escape or clicking elsewhere closes it there. Every word and link is in the
 * page without this script. Nothing is stored or sent.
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
    const current = stops.filter(({ target }) => target.getBoundingClientRect().top <= line).at(-1);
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
