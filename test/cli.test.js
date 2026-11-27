"use strict";
const test = require("node:test");
const assert = require("node:assert");
const fs = require("fs");
const os = require("os");
const path = require("path");
const { spawnSync } = require("child_process");

const CLI = path.join(__dirname, "..", "bin", "cli.js");
const ROOT = path.join(__dirname, "..");
const run = (args, opts = {}) => spawnSync(process.execPath, [CLI, ...args], { encoding: "utf8", ...opts });
const tmp = () => fs.mkdtempSync(path.join(os.tmpdir(), "ascs-"));

test("VERSION and package.json agree", () => {
  const v = fs.readFileSync(path.join(ROOT, "VERSION"), "utf8").trim();
  assert.strictEqual(JSON.parse(fs.readFileSync(path.join(ROOT, "package.json"), "utf8")).version, v);
});

test("install copies the skill, then is idempotent, then --force reinstalls", () => {
  const dir = tmp();
  let r = run(["install", "--dir", dir]);
  assert.strictEqual(r.status, 0, r.stderr);
  const dest = path.join(dir, "agent-software-company-subagents");
  for (const f of ["SKILL.md", "VERSION", "scripts/company.py", "scripts/lib/company_state.py", "templates/organization.json", "references/native-runtime.md"]) {
    assert.ok(fs.existsSync(path.join(dest, f)), `missing ${f}`);
  }
  assert.ok(!fs.existsSync(path.join(dest, "tests")), "tests must not be installed");
  r = run(["install", "--dir", dir]);
  assert.match(r.stdout, /Already installed/);
  r = run(["install", "--dir", dir, "--force"]);
  assert.match(r.stdout, /Installed/);
});

test("project scope installs under cwd/.claude/skills", () => {
  const cwd = tmp();
  const r = run(["install", "--project"], { cwd });
  assert.strictEqual(r.status, 0, r.stderr);
  assert.ok(fs.existsSync(path.join(cwd, ".claude", "skills", "agent-software-company-subagents", "SKILL.md")));
});

test("installed scripts actually run", () => {
  const dir = tmp();
  run(["install", "--dir", dir]);
  const script = path.join(dir, "agent-software-company-subagents", "scripts", "company.py");
  const r = spawnSync("python3", ["-B", script, "--help"], { encoding: "utf8" });
  assert.strictEqual(r.status, 0, r.stderr);
});

test("dry-run changes nothing; uninstall removes", () => {
  const dir = tmp();
  run(["install", "--dir", dir, "--dry-run"]);
  assert.ok(!fs.existsSync(path.join(dir, "agent-software-company-subagents")));
  run(["install", "--dir", dir]);
  const r = run(["uninstall", "--dir", dir]);
  assert.match(r.stdout, /Removed/);
  assert.ok(!fs.existsSync(path.join(dir, "agent-software-company-subagents")));
});

test("bad input fails cleanly", () => {
  assert.strictEqual(run(["install", "--target", "nope"]).status, 1);
  assert.strictEqual(run(["--bogus"]).status, 1);
  assert.strictEqual(run(["--version"]).stdout.trim(), fs.readFileSync(path.join(ROOT, "VERSION"), "utf8").trim());
});
