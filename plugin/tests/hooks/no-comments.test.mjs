import { spawnSync } from "node:child_process";
import { existsSync, mkdirSync, mkdtempSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";
import assert from "node:assert/strict";

const HOOK = fileURLToPath(new URL("../../hooks/no-comments.mjs", import.meta.url));
const project = mkdtempSync(join(tmpdir(), "omi-nc-"));

function run(toolName, toolInput) {
  const result = spawnSync("node", [HOOK], {
    input: JSON.stringify({ tool_name: toolName, tool_input: toolInput, cwd: project }),
    env: { ...process.env, CLAUDE_PROJECT_DIR: project },
    encoding: "utf8",
  });
  return { code: result.status, stderr: result.stderr };
}

const edit = (file, oldString, newString) => run("Edit", { file_path: join(project, file), old_string: oldString, new_string: newString });
const write = (file, content) => run("Write", { file_path: join(project, file), content });

test("blocks a new python comment", () => {
  const result = edit("app.py", "x = 1", "# set x\nx = 1");
  assert.equal(result.code, 2);
  assert.match(result.stderr, /# set x/);
});

test("blocks typescript line, block and jsdoc comments", () => {
  assert.equal(write("a.ts", "// hi\nconst a = 1;").code, 2);
  assert.equal(write("b.ts", "/* hi */\nconst b = 1;").code, 2);
  assert.equal(write("c.ts", "/**\n * Docs\n */\nexport const c = 1;").code, 2);
});

test("blocks comments in go, rust, csharp, css and html", () => {
  assert.equal(write("main.go", "package main\n// note\nfunc main() {}").code, 2);
  assert.equal(write("lib.rs", "/// docs\npub fn f() {}").code, 2);
  assert.equal(write("Program.cs", "// note\nclass P {}").code, 2);
  assert.equal(write("styles.css", "/* theme */\nbody { color: red; }").code, 2);
  assert.equal(write("index.html", "<!-- nav -->\n<nav></nav>").code, 2);
});

test("allows code without comments, including hash colours and urls", () => {
  assert.equal(write("ok.ts", 'const url = "https://example.com";\nconst colour = "#fff";').code, 0);
  assert.equal(write("ok.css", "#add-button { background: #2563eb; }").code, 0);
  assert.equal(edit("ok.py", "x = 1", "x = 2").code, 0);
});

test("allows tool pragmas, shebangs and license headers", () => {
  assert.equal(write("p.py", "#!/usr/bin/env python3\nimport os  \nx = 1  # type: ignore").code, 0);
  assert.equal(write("q.py", "# type: ignore\nx = 1").code, 0);
  assert.equal(write("r.ts", "// @ts-expect-error\nconst r: number = 'x';").code, 0);
  assert.equal(write("s.go", "//go:build linux\npackage s").code, 0);
  assert.equal(write("t.ts", "// SPDX-License-Identifier: MIT\nexport {};").code, 0);
  assert.equal(write("u.ts", "// eslint-disable-next-line no-console\nconsole.log(1);").code, 0);
});

test("does not flag comments that already existed in the replaced text", () => {
  assert.equal(edit("keep.py", "# old\nx = 1", "# old\nx = 2").code, 0);
});

test("skips generated, vendored, lock and migration paths", () => {
  assert.equal(write("node_modules/pkg/index.js", "// vendored").code, 0);
  assert.equal(write("db/migrations/0001_init.py", "# auto").code, 0);
  assert.equal(write("dist/app.min.js", "/* min */").code, 0);
  assert.equal(write("types/global.d.ts", "// decl").code, 0);
});

test("honours .omi/no-comments-ignore", () => {
  mkdirSync(join(project, ".omi"), { recursive: true });
  writeFileSync(join(project, ".omi", "no-comments-ignore"), "docs/**\nscripts/*.sh\n");
  assert.equal(write("docs/guide/example.py", "# shown in docs").code, 0);
  assert.equal(write("scripts/setup.sh", "# setup").code, 0);
  assert.equal(write("src/setup.sh", "# setup").code, 2);
});

test("ignores unknown file types and bad input", () => {
  assert.equal(write("notes.txt", "# heading").code, 0);
  assert.equal(spawnSync("node", [HOOK], { input: "not json", encoding: "utf8" }).status, 0);
});

test("MultiEdit counts every edit", () => {
  const result = run("MultiEdit", {
    file_path: join(project, "multi.py"),
    edits: [{ old_string: "a = 1", new_string: "a = 2" }, { old_string: "b = 1", new_string: "# why\nb = 2" }],
  });
  assert.equal(result.code, 2);
});

function stopHook(projectDir, extra = {}) {
  const result = spawnSync("node", [HOOK], {
    input: JSON.stringify({ hook_event_name: "Stop", cwd: projectDir, ...extra }),
    env: { ...process.env, CLAUDE_PROJECT_DIR: projectDir },
    encoding: "utf8",
  });
  return { code: result.status, stderr: result.stderr };
}

function gitRepo() {
  const dir = mkdtempSync(join(tmpdir(), "omi-stop-"));
  for (const args of [["init", "-q"], ["-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "--allow-empty", "-m", "seed"]]) {
    spawnSync("git", args, { cwd: dir });
  }
  return dir;
}

test("stop hook catches comments written outside Edit/Write, e.g. by a shell redirect", () => {
  const dir = gitRepo();
  writeFileSync(join(dir, "calc.py"), "# adds two numbers\ndef add(a, b):\n    return a + b\n");
  const result = stopHook(dir);
  assert.equal(result.code, 2);
  assert.match(result.stderr, /calc\.py: # adds two numbers/);
});

test("stop hook passes clean changes and never loops", () => {
  const dir = gitRepo();
  writeFileSync(join(dir, "calc.py"), "def add(a, b):\n    return a + b\n");
  assert.equal(stopHook(dir).code, 0);
  writeFileSync(join(dir, "other.py"), "# note\n");
  assert.equal(stopHook(dir, { stop_hook_active: true }).code, 0);
});

test("stop hook ignores comments that were already committed", () => {
  const dir = gitRepo();
  writeFileSync(join(dir, "old.py"), "# legacy\nx = 1\n");
  spawnSync("git", ["add", "-A"], { cwd: dir });
  spawnSync("git", ["-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "-m", "old"], { cwd: dir });
  writeFileSync(join(dir, "old.py"), "# legacy\nx = 2\n");
  assert.equal(stopHook(dir).code, 0);
});

test("blocks trailing comments and python docstrings", () => {
  assert.equal(write("trail.py", "x = 1  # why").code, 2);
  assert.equal(write("trail.ts", "const x = 1; // why").code, 2);
  assert.equal(write("trail.go", "x := 1 /* why */").code, 2);
  assert.equal(write("doc.py", 'def f():\n    """Explain f."""\n    return 1').code, 2);
  assert.equal(write("doc2.py", "def f():\n    '''Explain f.'''\n    return 1").code, 2);
});

test("does not mistake strings, urls, selectors or tool pragmas for comments", () => {
  assert.equal(write("s.py", 'tag = "#work"\nurl = "http://x.io/#a"\nquery = """\nselect 1\n"""').code, 0);
  assert.equal(write("s.ts", 'const url = "https://x.io//a"; const re = "a//b";\nconst t = `#${id}`;').code, 0);
  assert.equal(write("s.css", "#tag-filter { width: 10rem; }\n.tag { margin: 0 4px; }").code, 0);
  assert.equal(write("s2.py", "x = compute()  # type: ignore[attr-defined]\ny = 1  # noqa: E501").code, 0);
  assert.equal(write("s2.ts", "const y = z as any; // eslint-disable-line").code, 0);
  assert.equal(write("s.sh", "#!/bin/sh\necho ${#arr[@]}").code, 0);
});

test("comments already uncommitted when the session started are not blamed on the agent", () => {
  const dir = gitRepo();
  writeFileSync(join(dir, "draft.py"), "# user's own draft note\nx = 1\n");
  const start = spawnSync("node", [HOOK], {
    input: JSON.stringify({ hook_event_name: "SessionStart", session_id: "s1", cwd: dir }),
    env: { ...process.env, CLAUDE_PROJECT_DIR: dir }, encoding: "utf8",
  });
  assert.equal(start.status, 0);
  assert.equal(spawnSync("git", ["status", "--porcelain", ".omi"], { cwd: dir, encoding: "utf8" }).stdout, "");
  assert.equal(stopHook(dir, { session_id: "s1" }).code, 0);
  writeFileSync(join(dir, "agent.py"), "# agent comment\ny = 2\n");
  const result = stopHook(dir, { session_id: "s1" });
  assert.equal(result.code, 2);
  assert.match(result.stderr, /agent\.py/);
  assert.doesNotMatch(result.stderr, /draft\.py/);
  spawnSync("node", [HOOK], { input: JSON.stringify({ hook_event_name: "SessionEnd", session_id: "s1", cwd: dir }), env: { ...process.env, CLAUDE_PROJECT_DIR: dir } });
  assert.equal(existsSync(join(dir, ".omi", "comment-baseline-s1.json")), false);
});

test("pointer dereference and multiplication lines are code, not comment continuations", () => {
  assert.equal(write("deref.rs", "fn f(n: &mut u32) {\n    *n = 2;\n}").code, 0);
  assert.equal(write("deref.go", "func f(n *int) {\n\t*n = 2\n}").code, 0);
  assert.equal(write("block.ts", "/*\n * still a comment\n */\nexport {};").code, 2);
});
