#!/usr/bin/env node
"use strict";
// Zero-dependency installer for the agent-software-company-subagents skill.
const fs = require("fs");
const os = require("os");
const path = require("path");
const { spawnSync } = require("child_process");

const SKILL_NAME = "agent-software-company-subagents";
const PKG_ROOT = path.resolve(__dirname, "..");
const PAYLOAD = ["SKILL.md", "VERSION", "LICENSE", "references", "scripts", "templates", "examples"];
const TARGETS = {
  claude: (scope, cwd) => path.join(scope === "project" ? cwd : os.homedir(), ".claude", "skills"),
  codex: (scope, cwd) => path.join(scope === "project" ? cwd : os.homedir(), ".codex", "skills"),
};

const HELP = `agent-software-company ${version()}

Install the "software company" skill into your AI coding agent.

Usage:
  npx agent-software-company-subagents <command> [options]

Commands:
  install     Copy the skill into your agent's skills folder (default)
  uninstall   Remove the installed skill
  doctor      Check Python and show where the skill is installed
  path        Print the packaged skill directory
  help        Show this help

Options:
  --target <claude|codex>   Agent to install for (default: claude)
  --project                 Install into ./.<agent>/skills instead of your home folder
  --dir <path>              Install into <path>/${SKILL_NAME} (overrides --target)
  --force                   Overwrite an existing install of the same or newer version
  --dry-run                 Show what would happen without changing anything
  -v, --version             Print version
`;

function version() {
  try { return fs.readFileSync(path.join(PKG_ROOT, "VERSION"), "utf8").trim(); }
  catch (_) { return "unknown"; }
}

function parse(argv) {
  const opts = { command: "install", target: "claude", scope: "global", dir: null, force: false, dryRun: false };
  const args = argv.slice();
  if (args[0] && !args[0].startsWith("-")) opts.command = args.shift();
  while (args.length) {
    const a = args.shift();
    if (a === "--target") opts.target = need(args, a);
    else if (a === "--dir") opts.dir = need(args, a);
    else if (a === "--project") opts.scope = "project";
    else if (a === "--force") opts.force = true;
    else if (a === "--dry-run") opts.dryRun = true;
    else if (a === "-v" || a === "--version") opts.command = "version";
    else if (a === "-h" || a === "--help") opts.command = "help";
    else fail(`Unknown option: ${a}`);
  }
  return opts;
}

function need(args, flag) {
  const v = args.shift();
  if (!v || v.startsWith("-")) fail(`${flag} needs a value`);
  return v;
}

function fail(msg) { console.error(`error: ${msg}`); process.exit(1); }

function destination(opts) {
  if (opts.dir) return path.join(path.resolve(opts.dir), SKILL_NAME);
  const base = TARGETS[opts.target];
  if (!base) fail(`Unknown target "${opts.target}". Use: ${Object.keys(TARGETS).join(", ")} or --dir <path>`);
  return path.join(base(opts.scope, process.cwd()), SKILL_NAME);
}

function installedVersion(dest) {
  try { return fs.readFileSync(path.join(dest, "VERSION"), "utf8").trim(); }
  catch (_) { return null; }
}

function cmp(a, b) {
  const pa = a.split(".").map(Number), pb = b.split(".").map(Number);
  for (let i = 0; i < 3; i++) { const d = (pa[i] || 0) - (pb[i] || 0); if (d) return d; }
  return 0;
}

function python() {
  for (const bin of ["python3", "python"]) {
    const r = spawnSync(bin, ["-c", "import sys;print('%d.%d.%d'%sys.version_info[:3])"], { encoding: "utf8" });
    if (r.status === 0) {
      const v = r.stdout.trim();
      return { bin, version: v, ok: cmp(v, "3.10.0") >= 0 };
    }
  }
  return null;
}

function copyPayload(dest) {
  fs.mkdirSync(dest, { recursive: true });
  for (const item of PAYLOAD) {
    const src = path.join(PKG_ROOT, item);
    if (!fs.existsSync(src)) continue;
    fs.cpSync(src, path.join(dest, item), {
      recursive: true,
      filter: (p) => !p.includes("__pycache__") && !p.endsWith(".pyc"),
    });
  }
}

function install(opts) {
  const dest = destination(opts);
  const have = installedVersion(dest);
  const mine = version();
  if (have && cmp(have, mine) >= 0 && !opts.force) {
    console.log(`Already installed (v${have}) at ${dest}. Use --force to reinstall.`);
    return;
  }
  if (opts.dryRun) {
    console.log(`[dry-run] would ${have ? `upgrade v${have} -> v${mine}` : `install v${mine}`} at ${dest}`);
    return;
  }
  if (have) fs.rmSync(dest, { recursive: true, force: true });
  copyPayload(dest);
  console.log(`Installed ${SKILL_NAME} v${mine} -> ${dest}`);
  const py = python();
  if (!py) console.warn("warning: Python 3.10+ not found. The skill's local journal needs it (the skill still loads).");
  else if (!py.ok) console.warn(`warning: Python ${py.version} found; the journal needs 3.10+.`);
  console.log(`\nNext: start a new ${opts.target === "codex" ? "Codex" : "Claude Code"} session and ask for an outcome, e.g.\n  "Use the agent-software-company-subagents skill to build a customer portal where customers can view invoices and request support."`);
}

function uninstall(opts) {
  const dest = destination(opts);
  if (!fs.existsSync(dest)) { console.log(`Nothing installed at ${dest}`); return; }
  if (!installedVersion(dest) && !fs.existsSync(path.join(dest, "SKILL.md"))) fail(`${dest} does not look like this skill; refusing to delete`);
  if (opts.dryRun) { console.log(`[dry-run] would remove ${dest}`); return; }
  fs.rmSync(dest, { recursive: true, force: true });
  console.log(`Removed ${dest}`);
}

function doctor(opts) {
  const py = python();
  console.log(`package   v${version()}`);
  console.log(`node      ${process.version}`);
  console.log(`python    ${py ? `${py.version} (${py.bin})${py.ok ? "" : "  <-- need 3.10+"}` : "NOT FOUND (need 3.10+)"}`);
  for (const t of Object.keys(TARGETS)) {
    for (const scope of ["global", "project"]) {
      const dest = path.join(TARGETS[t](scope, process.cwd()), SKILL_NAME);
      const v = installedVersion(dest);
      console.log(`${t.padEnd(7)} ${scope.padEnd(8)} ${v ? `v${v}  ${dest}` : "not installed"}`);
    }
  }
  if (!py || !py.ok) process.exitCode = 1;
}

function main() {
  const opts = parse(process.argv.slice(2));
  switch (opts.command) {
    case "install": return install(opts);
    case "uninstall": return uninstall(opts);
    case "doctor": return doctor(opts);
    case "path": return console.log(PKG_ROOT);
    case "version": return console.log(version());
    case "help": return console.log(HELP);
    default: fail(`Unknown command "${opts.command}". Run with --help.`);
  }
}

main();
