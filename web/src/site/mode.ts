/**
 * Morning or night (Phase 6 Part A IMPLEMENTATION doc section 4.1 item 6). The page follows the reader's device
 * (`prefers-color-scheme`, in site.css) until the reader uses the switch. The choice stays on the reader's device, in
 * `localStorage`, and is removed when it is the same as the device's setting, so the page follows the device again.
 * Nothing is sent anywhere. Storage that is blocked, or holds anything else, means the device's setting.
 *
 * Every page has this script; a trial page has one more (page.ts). It is built as a classic script in the head, so it holds no import and no
 * export, and it runs before the body exists: the choice is applied to the root element at once, the button when the
 * page has been read.
 */
(() => {
  const KEY = "mode";
  type Mode = "morning" | "night";

  const root = document.documentElement;
  const device = window.matchMedia("(prefers-color-scheme: dark)");
  const deviceMode = (): Mode => (device.matches ? "night" : "morning");

  function stored(): Mode | null {
    try {
      const value = window.localStorage.getItem(KEY);
      return value === "morning" || value === "night" ? value : null;
    } catch {
      return null;
    }
  }

  function keep(mode: Mode | null): void {
    try {
      if (mode === null) window.localStorage.removeItem(KEY);
      else window.localStorage.setItem(KEY, mode);
    } catch {
      // Blocked storage: the choice holds for this page only.
    }
  }

  // The reader's choice on this page; null while the page follows the device.
  let choice = stored();
  const current = (): Mode => choice ?? deviceMode();

  // The browser's bar takes the colors of the tag whose media matches; a choice sets both tags to it.
  const colors = new Map<string, string>();
  function paintBar(): void {
    const tags = document.querySelectorAll<HTMLMetaElement>('meta[name="theme-color"]');
    for (const tag of tags) {
      const mode = tag.dataset["mode"] ?? "";
      if (!colors.has(mode)) colors.set(mode, tag.content);
    }
    for (const tag of tags) tag.content = colors.get(choice ?? tag.dataset["mode"] ?? "") ?? tag.content;
  }

  function show(): void {
    if (choice === null) delete root.dataset["mode"];
    else root.dataset["mode"] = choice;
    paintBar();
    const button = document.querySelector<HTMLButtonElement>("button.switch");
    if (button === null) return;
    // The button names the view it goes to.
    button.textContent = current() === "night" ? button.dataset["morning"]! : button.dataset["night"]!;
    button.hidden = false;
  }

  function press(): void {
    const next: Mode = current() === "night" ? "morning" : "night";
    choice = next === deviceMode() ? null : next;
    keep(choice);
    show();
  }

  function start(): void {
    show();
    document.querySelector("button.switch")?.addEventListener("click", press);
  }

  show();
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start);
  else start();

  device.addEventListener("change", show);
  // A page brought back by the Back button was drawn before a later choice; read it again.
  window.addEventListener("pageshow", (event) => {
    if (!event.persisted) return;
    choice = stored();
    show();
  });
})();
