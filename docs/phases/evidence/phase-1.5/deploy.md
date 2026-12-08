# Phase 1.5: the deploy, 2026-12-08

The record of step 7 (IMPLEMENTATION doc §12.7, §14a). Every command but the deploy was run by Claude (Opus) on his
laptop; the deploy command was his, typed.

## Before

- **Commit deployed:** `5980a243474723a199197581cd35521d9695bbcc` (`phase 1.5: deploy-check, npm ci install (step
  7)`), pushed: `HEAD` equal to `origin/main`. Its parent `b960498` is CI-green (run 48171651827: 1,733 pytest passed,
  8 skipped (the tests that read the TREC inputs, which CI does not fetch, by design), `score-check` matched both
  files, Vitest 144 of 144, `check-dist: ok`).
- **Link (his, from `web/`):** `npx vercel@68.6.0 link` to `sjtroxels-projects/nightingale-coxcomb`, then `npx
  vercel@68.6.0 pull --yes --environment=production`. The link wrote `web/.env.local` (a Vercel OIDC token) and a
  `web/.gitignore` of its own (`.vercel`, `.env*`). **Both secrets files are ignored by the repo's root `.gitignore`
  already** (`.env.*` at line 3, `.vercel/` at line 35; `git check-ignore -v` shows it), so Vercel's `web/.gitignore`
  was redundant and was moved out of the tree, leaving it clean.

## `make deploy-check`

Exit 0. Tree clean before and after the build; `HEAD` `5980a24` is `origin/main`; the folder linked. `npx --yes
vercel@68.6.0 build --prod` installed with `npm ci` (0 vulnerabilities) and ran `vite build` (one script, 73.00 kB
gzipped by Vite's count). In `web/.vercel/output`:

- `static/index.html` carries `<meta name="robots" content="noindex" />`;
- **`config.json`'s first route (`^(?:/(.*))$`, `continue: true`) carries all four headers of `vercel.json`, value for
  value**: `X-Robots-Tag: noindex`, the content security policy, `X-Content-Type-Options: nosniff`, `Referrer-Policy:
  no-referrer`. This closes §18's open item: `vercel build` does carry `vercel.json`'s headers into the prebuilt output.
- no `[his:` in any built file;
- the script holds `commit:` `5980a243474723a199197581cd35521d9695bbcc` and `dirty:!1` (a clean tree).

## The deploy (his)

`npx vercel@68.6.0 deploy --prebuilt --prod` from `web/`, about 4:15 PM CST: production deployment
`nightingale-coxcomb-p3i80urdw-sjtroxels-projects.vercel.app`, **aliased to `https://nightingale-coxcomb.vercel.app`**,
ready in 5 s. Vercel built nothing: the upload is the output checked above.

## The live check (2026-12-08 22:15 UTC)

`https://nightingale-coxcomb.vercel.app/`:

- **HTTP 200**, with `x-robots-tag: noindex`, `content-security-policy: default-src 'none'; script-src 'self';
  style-src 'self'; img-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'`,
  `x-content-type-options: nosniff`, `referrer-policy: no-referrer`;
- the HTML carries the robots `noindex` meta tag;
- the one script, `/assets/index-DpDV-yhB.js`, answers 200 with the same `x-robots-tag` and policy, and is **byte-for-byte
  the script `make deploy-check` inspected** (`cmp`);
- it holds commit `5980a24...` with `dirty:!1`, so the page shows the commit just deployed and no "not committed" line;
- **no `[his:` placeholder** in it; Phase 0's name-only placeholder page is gone (replaced by this deployment);
- his figure sentence is in it, with its slots filled at render from `page.json` (886 of 1,015, 87.3%, 83.4% to 90.7%,
  95%).

Spent: $0 (`docs/spend-ledger.csv` unchanged since Phase 1's close, `a3e8fcd`).
