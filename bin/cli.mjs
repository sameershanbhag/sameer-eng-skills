#!/usr/bin/env node

import readline from "node:readline";
import { wordmark } from "./mark.mjs";
import { classifySkills, installSkills, loadCatalog } from "./store.mjs";

const dim = (s) => `\x1b[2m${s}\x1b[0m`;
const bold = (s) => `\x1b[1m${s}\x1b[0m`;
const warn = (s) => `\x1b[33m${s}\x1b[0m`;

function choices(rows) {
  return rows.filter((row) => row.kind === "choice");
}

function box(on) {
  return on ? "[*]" : "[ ]";
}

function rowLine(skill, on, hot) {
  const body = `${box(on)}  ${skill.name.padEnd(16)}  ${skill.note}`;
  return hot ? bold(`> ${body}`) : `  ${body}`;
}

function screen(rows, cursor, selected, mode, hint, newer) {
  const kept = rows.filter((row) => row.kind === "kept");
  const pick = choices(rows);
  const picked = pick.filter((row) => selected.has(row.name));
  const asking = mode === "confirm" || mode === "done";
  const lines = [wordmark(), "Check what you want. Nothing is written until you say yes."];
  if (newer) lines.push(dim(newer));
  lines.push("");
  if (kept.length) {
    lines.push(dim("Up to date"));
    for (const skill of kept) lines.push(dim(`  ${skill.name}`));
    lines.push("");
  }
  if (pick.length === 0) {
    lines.push("Nothing to change.", "", dim("q quit"), "");
    return lines.join("\n");
  }
  pick.forEach((skill, i) => lines.push(rowLine(skill, selected.has(skill.name), !asking && i === cursor)));
  if (!asking) {
    const current = pick[cursor];
    lines.push("", current.summary);
    if (current.replacesEdits) lines.push(warn("Checking this replaces your edits."));
    if (hint) lines.push("", hint);
    lines.push("", dim("space check    enter continue    q quit"));
  } else if (mode === "done") {
    lines.push("", bold("Done."), dim(hint || "Wrote nothing. This is a demo."), "", dim("q quit"));
  } else {
    const label = picked.length === 1 ? "Write this?" : `Write these ${picked.length}?`;
    lines.push("", bold(label), dim("y yes    n back"));
  }
  lines.push("");
  return lines.join("\n");
}

function paint(text) {
  process.stdout.write(`\x1b[2J\x1b[H${text}`);
}

async function newerPackage() {
  const catalog = await loadCatalog();
  const local = JSON.parse(await import("node:fs/promises").then((fs) => fs.readFile(new URL("../package.json", import.meta.url), "utf8"))).version;
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), 1200);
  try {
    const res = await fetch(`https://registry.npmjs.org/${catalog.package}/latest`, { signal: ctrl.signal });
    if (!res.ok) return "";
    const remote = (await res.json()).version;
    if (remote && remote !== local) return `A newer package is out (${remote}). Re-run: npx ${catalog.package}@latest`;
  } catch {
    return "";
  } finally {
    clearTimeout(timer);
  }
  return "";
}

async function interact(rows, newer) {
  const pick = choices(rows);
  const selected = new Set();
  let cursor = 0;
  let mode = "list";
  let hint = "";
  let doneHint = "";

  readline.emitKeypressEvents(process.stdin);
  process.stdin.setRawMode(true);
  process.stdin.resume();

  const draw = () => paint(screen(rows, cursor, selected, mode, mode === "done" ? doneHint : hint, newer));

  await new Promise((resolve) => {
    const finish = (text) => {
      process.stdin.setRawMode(false);
      process.stdin.pause();
      if (text) process.stdout.write(`\x1b[2J\x1b[H${text}\n`);
      resolve();
    };
    process.stdin.on("keypress", async (str, key) => {
      if (key.ctrl && key.name === "c") return finish("\nNothing changed.\n");
      if (mode === "done") {
        if (key.name === "q" || key.name === "return") return finish();
        return;
      }
      if (pick.length === 0) {
        if (key.name === "q") return finish("\nNothing changed.\n");
        return;
      }
      if (mode === "confirm") {
        if (str === "y" || str === "Y") {
          try {
            const result = await installSkills([...selected]);
            const labels = result.agents.map((agent) => agent.label);
            doneHint = labels.length ? `Ready in ${labels.join(" and ")}.` : "Saved under ~/.sameer-skills. No agent config dir was found.";
            mode = "done";
          } catch (err) {
            mode = "list";
            hint = err.message;
          }
          draw();
          return;
        }
        if (str === "n" || str === "N" || key.name === "q" || key.name === "return") mode = "list";
        draw();
        return;
      }
      hint = "";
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

const catalog = await loadCatalog();
const rows = await classifySkills(catalog);
if (!process.stdin.isTTY) {
  const pick = choices(rows);
  if (pick.length === 0) {
    console.log("Nothing to change.");
  } else {
    console.log(pick.map((row) => `${row.name}  ${row.note}`).join("\n"));
    console.log("\nRun this in a terminal to choose.");
  }
  process.exit(0);
}

const newer = await newerPackage();
await interact(rows, newer);
