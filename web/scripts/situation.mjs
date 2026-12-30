// The measurement's two free steps (Phase 6.6 IMPLEMENTATION doc section 10), run by `npm run situation -- <command>`:
//   cut                                                                                         writes demo/situation/cases/cut.json
//   requests <run> --sets a,b --prompt pair-v1 --efforts low,medium [--copies 2]   writes demo/situation/requests/<run>.json
//   read <run>                                                                                  writes demo/situation/runs/<run>/read.json
// What they do is src/situation/bench.ts's. Nothing is sent. A request file is never written over once a run has sent it.
import { existsSync, mkdirSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { parseArgs } from "node:util";

const WEB = fileURLToPath(new URL("../", import.meta.url));
const ROOT = join(WEB, "..");
const bench = await import(pathToFileURL(join(WEB, "node_modules/.situation-build/bench.js")).href);

const { values, positionals } = parseArgs({
  allowPositionals: true,
  options: {
    sets: { type: "string" },
    prompt: { type: "string" },
    efforts: { type: "string" },
    model: { type: "string", default: "claude-haiku-5-5" },
    copies: { type: "string", default: "1" },
  },
});
const [command, run] = positionals;
const stop = (why) => {
  console.error(`situation: ${why}`);
  process.exit(1);
};
if (command !== "cut" && !/^[a-z0-9][a-z0-9-]{0,63}$/.test(run ?? "")) stop("name the run, such as dev-1");

const write = (file, value) => {
  mkdirSync(dirname(file), { recursive: true });
  writeFileSync(file, bench.written(value));
  console.log(`situation: wrote ${file.slice(ROOT.length)}`);
};

if (command === "requests") {
  const { sets, prompt, efforts, model } = values;
  const copies = Number(values.copies);
  if (![1, 2, 3].includes(copies)) stop("--copies is 1, 2 or 3");
  if (!sets || !prompt || !efforts) stop("requests needs --sets, --prompt and --efforts");
  if (existsSync(join(ROOT, "demo/situation/runs", run))) stop(`${run} was sent: a change is a new run`);
  const asking = { run, sets: sets.split(","), prompt, model, efforts: efforts.split(","), copies };
  const bad = [
    ...asking.sets.filter((set) => !bench.SETS.includes(set)),
    ...asking.efforts.filter((effort) => !["low", "medium", "high"].includes(effort)),
  ];
  if (bad.length > 0) stop(`no set or effort is called ${bad.join(", ")}`);
  const made = bench.requestsFor(ROOT, bench.packedFrom(ROOT), asking);
  write(bench.requestsFile(ROOT, run), made);
  console.log(`situation: ${made.requests.length} requests`);
} else if (command === "read") {
  const read = bench.readReplies(ROOT, run);
  write(bench.readFile(ROOT, run), read);
  const all = Object.values(read.replies);
  console.log(
    `situation: ${all.length} replies, ${all.filter(({ beside }) => beside === null).length} thrown away`,
  );
} else if (command === "cut") write(bench.cutFile(ROOT), bench.cutCases(ROOT));
else stop("the commands are: cut, requests, read");
