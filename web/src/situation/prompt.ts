/** The prompt's files, `demo/situation/prompts/`, as the measurement and the build read them. The function itself never loads this. */
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { LIVE } from "./live";
import type { Prompt } from "./request";

export function loadPrompt(root: string, version: string): Prompt & { sha256: string } {
  const folder = join(root, "demo/situation/prompts", version);
  const [system, user] = ["system.txt", "user.txt"].map((name) => readFileSync(join(folder, name), "utf8"));
  const sha256 = createHash("sha256").update(`${system}\0${user}`).digest("hex");
  return { version, system: system!, user: user!, sha256 };
}

/** The one the live function asks with, for the build to pack beside it. */
export function livePrompt(root: string): Prompt {
  const { sha256, ...prompt } = loadPrompt(root, LIVE.prompt);
  if (sha256 !== LIVE.prompt_sha256)
    throw new Error(`prompt ${LIVE.prompt} is not the one that was measured`);
  return prompt;
}
