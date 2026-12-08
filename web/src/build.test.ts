// @vitest-environment node
import { describe, expect, it } from "vitest";
import { BUILD, REPOSITORY, commitUrl } from "./build";
import { configFor, readBuildState } from "../vite.config";
import type { Git } from "../vite.config";

const SHA = "89abcdef0123456789abcdef0123456789abcdef";

/** A git that answers as a checkout would, with the given `status --porcelain` output. */
function git(status: string, head = `${SHA}\n`): Git {
  return (args) => {
    if (args[0] === "rev-parse") return head;
    if (args[0] === "status") return status;
    throw new Error(`unexpected git ${args.join(" ")}`);
  };
}

const notACheckout: Git = () => {
  throw new Error("fatal: not a git repository (or any of the parent directories): .git\nmore");
};

describe("readBuildState", () => {
  it("reads the commit, and says the tree was clean when status prints nothing", () => {
    expect(readBuildState(git(""))).toEqual({ commit: SHA, dirty: false });
  });

  it.each([
    [" M web/src/App.tsx\n", "a changed file"],
    ["M  web/src/App.tsx\n", "a staged file"],
    ["?? web/new.txt\n", "an untracked file"],
  ])("says the tree was not clean for %j (%s)", (status) => {
    expect(readBuildState(git(status)).dirty).toBe(true);
  });

  it("asks git for exactly HEAD and the porcelain status", () => {
    const asked: string[] = [];
    readBuildState((args) => {
      asked.push(args.join(" "));
      return args[0] === "rev-parse" ? SHA : "";
    });
    expect(asked).toEqual(["rev-parse HEAD", "status --porcelain"]);
  });

  it("refuses a tree that is not a git checkout, with a clear message", () => {
    expect(() => readBuildState(notACheckout)).toThrow(/not inside a git checkout/);
    expect(() => readBuildState(notACheckout)).toThrow(/Build from a clone/);
  });

  it("refuses an answer that is not a commit SHA", () => {
    expect(() => readBuildState(git("", "HEAD\n"))).toThrow(/did not return a commit SHA/);
    expect(() => readBuildState(git("", ""))).toThrow(/did not return a commit SHA/);
  });
});

describe("the build's configuration", () => {
  it("defines the two constants from the git state", () => {
    expect(configFor(git("")).define).toEqual({
      __BUILD_COMMIT__: JSON.stringify(SHA),
      __BUILD_DIRTY__: "false",
    });
    expect(configFor(git(" M x\n")).define?.["__BUILD_DIRTY__"]).toBe("true");
  });

  it("is not built at all outside a git checkout", () => {
    expect(() => configFor(notACheckout)).toThrow(/not inside a git checkout/);
  });
});

describe("the constants in a real build", () => {
  // The page's own tests hand it a made-up build; this one test only proves the config's `define` reaches the code.
  it("are defined: a full SHA and a boolean", () => {
    expect(BUILD.commit).toMatch(/^[0-9a-f]{40}$/);
    expect(typeof BUILD.dirty).toBe("boolean");
  });
});

describe("commitUrl", () => {
  it("links the commit on GitHub", () => {
    expect(REPOSITORY).toBe("https://github.com/sjtroxel/Nightingale-Coxcomb");
    expect(commitUrl(SHA)).toBe(`https://github.com/sjtroxel/Nightingale-Coxcomb/commit/${SHA}`);
  });
});
