import axe from "axe-core";

/** What axe-core finds in a page with every section open. For the tests: it takes over the document it runs in. */
export async function axeFaults(html: string): Promise<string[]> {
  const doc = new DOMParser().parseFromString(html, "text/html");
  for (const section of doc.querySelectorAll("details")) section.open = true;
  document.replaceChild(document.importNode(doc.documentElement, true), document.documentElement);
  // jsdom has no layout, so the color contrast rule cannot run here; it is run in a real browser (scripts/screens.mjs).
  const results = await axe.run(document, { rules: { "color-contrast": { enabled: false } } });
  return results.violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target.join(" ")).join("; ")}`);
}
