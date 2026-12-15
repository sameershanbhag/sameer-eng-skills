#!/usr/bin/env node
// Feel demo. Writes nothing.

import readline from "node:readline";
import { wordmark } from "../bin/mark.mjs";

const dim = (s) => `\x1b[2m${s}\x1b[0m`;
const bold = (s) => `\x1b[1m${s}\x1b[0m`;
const warn = (s) => `\x1b[33m${s}\x1b[0m`;

const LATER = [
  {
    name: "ask-sameer",
    kind: "kept",
    blurb: "What you can install, and what is already there.",
  },
  {
    name: "pr-review",
    kind: "choice",
    note: "update",
    blurb: "Say what you would block, then stop.",
  },
  {
    name: "debug-loop",
    kind: "choice",
    note: "replaces your edits",
    blurb: "Start from the failing command, not a theory.",
    replacesEdits: true,
  },
  {
    name: "ship-small",
    kind: "choice",
    note: "new",
    blurb: "One change, then prove it still works.",
  },
];

const FIRST = [
  {
    name: "ask-sameer",
    kind: "choice",
    note: "new",
    blurb: "What you can install, and what is already there.",
  },
  {
    name: "pr-review",
    kind: "choice",
    note: "new",
    blurb: "Say what you would block, then stop.",
  },
  {
    name: "ship-small",
    kind: "choice",
    note: "new",
    blurb: "One change, then prove it still works.",
  },
];

function choices(skills) {
  return skills.filter((skill) => skill.kind === "choice");
}

function box(on) {
  return on ? "[*]" : "[ ]";
}

function row(skill, on, hot) {
  const body = `${box(on)}  ${skill.name.padEnd(12)}  ${skill.note}`;
  return hot ? bold(`> ${body}`) : `  ${body}`;
}

function listScreen(skills, cursor, selected, mode, hint) {
  const kept = skills.filter((skill) => skill.kind === "kept");
  const pick = choices(skills);
  const picked = pick.filter((skill) => selected.has(skill.name));
  const asking = mode === "confirm" || mode === "done";
  const lines = [wordmark(), "Check what you want. Nothing is written until you say yes.", ""];
  if (kept.length) {
    lines.push(dim("Up to date"));
    for (const skill of kept) lines.push(dim(`  ${skill.name}`));
    lines.push("");
  }
  pick.forEach((skill, i) => lines.push(row(skill, selected.has(skill.name), !asking && i === cursor)));
  if (!asking) {
    const current = pick[cursor];
    lines.push("", current.blurb);
    if (current.replacesEdits) lines.push(warn("Checking this replaces your edits."));
    if (hint) lines.push("", hint);
    lines.push("", dim("space check    enter continue    q quit"));
  } else if (mode === "done") {
    lines.push("", bold("Done."), dim("Wrote nothing. This is a demo."), "", dim("q quit"));
  } else {
    const label = picked.length === 1 ? "Write this?" : `Write these ${picked.length}?`;
    lines.push("", bold(label), dim("y yes    n back"));
  }
  lines.push("");
  return lines.join("\n");
}

function strip(text) {
  return text.replace(/\x1b\[[0-9;]*m/g, "");
}

function paint(text) {
  process.stdout.write(`\x1b[2J\x1b[H${text}`);
}

function dump() {
  process.stdout.write(strip(listScreen(LATER, 0, new Set(["pr-review", "debug-loop"]), "confirm", "")));
}

async function interact(which) {
  const skills = which === "first" ? FIRST : LATER;
  const pick = choices(skills);
  const selected = new Set();
  let cursor = 0;
  let mode = "list";
  let hint = "";

  readline.emitKeypressEvents(process.stdin);
  process.stdin.setRawMode(true);
  process.stdin.resume();

  const draw = () => paint(listScreen(skills, cursor, selected, mode, hint));

  await new Promise((resolve) => {
    const finish = (text) => {
      process.stdin.setRawMode(false);
      process.stdin.pause();
      if (text) process.stdout.write(`\x1b[2J\x1b[H${text}`);
      resolve();
    };
    process.stdin.on("keypress", (str, key) => {
      if (key.ctrl && key.name === "c") return finish("\nNothing changed.\n");
      hint = "";
      if (mode === "done") {
        if (key.name === "q" || key.name === "return") return finish();
        return;
      }
      if (mode === "confirm") {
        if (str === "y" || str === "Y") mode = "done";
        else if (str === "n" || str === "N" || key.name === "q" || key.name === "return") mode = "list";
        draw();
        return;
      }
      if (key.name === "q") return finish("\nNothing changed.\n");
      if (key.name === "up") cursor = (cursor - 1 + pick.length) % pick.length;
      if (key.name === "down") cursor = (cursor + 1) % pick.length;
      if (key.name === "space") {
        const name = pick[cursor].name;
        if (selected.has(name)) selected.delete(name);
        else selected.add(name);
      }
      if (str === "a" || key.name === "a") {
        selected.clear();
        for (const skill of pick) selected.add(skill.name);
      } else if (str === "n" || key.name === "n") {
        selected.clear();
      }
      if (key.name === "return") {
        if (selected.size === 0) hint = "Check at least one.";
        else mode = "confirm";
      }
      draw();
    });
    draw();
  });
}

const arg = process.argv[2] || "later";
if (arg === "dump") dump();
else if (arg === "later" || arg === "first") {
  if (!process.stdin.isTTY) {
    process.stdout.write(`${strip(listScreen(arg === "first" ? FIRST : LATER, 0, new Set(), "list", ""))}\n(no tty. run this in a terminal.)\n`);
  } else {
    interact(arg).catch((err) => {
      if (process.stdin.isTTY) process.stdin.setRawMode(false);
      console.error(err);
      process.exit(1);
    });
  }
} else {
  process.stderr.write("usage: node prototype/cli-demo.mjs [later|first|dump]\n");
  process.exit(1);
}
