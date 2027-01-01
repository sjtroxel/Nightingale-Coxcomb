/** The commit the page was built from, as `vite.config.ts` read it from git. Tests never use these: they hand the
 * page a made-up `Build` (src/build.test.ts), so no test depends on the real git state of the tree. */
export interface Build {
  /** The full 40-character SHA. */
  commit: string;
  /** True when the tree had changes, staged files or untracked files at build time. */
  dirty: boolean;
}

export const BUILD: Build = { commit: __BUILD_COMMIT__, dirty: __BUILD_DIRTY__ };

export const REPOSITORY = "https://github.com/sjtroxel/Nightingale-Coxcomb";

export function commitUrl(commit: string): string {
  return `${REPOSITORY}/commit/${commit}`;
}
