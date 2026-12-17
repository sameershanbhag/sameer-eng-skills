import { createHash } from "node:crypto";
import { access, cp, lstat, mkdir, readFile, readdir, rename, rm, symlink, writeFile } from "node:fs/promises";
import { homedir } from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");

export function packageRoot() {
  return root;
}

export function homeDir() {
  return process.env.SAMEER_HOME || homedir();
}

function skillsRoot() {
  return path.join(homeDir(), ".sameer-skills");
}

export function statePath() {
  return path.join(skillsRoot(), "state.json");
}

export function canonicalDir(name) {
  return path.join(skillsRoot(), "skills", name);
}

const AGENTS = [
  { id: "claude", label: "Claude", detect: ".claude", skills: ".claude/skills" },
  { id: "copilot", label: "Copilot", detect: ".copilot", skills: ".copilot/skills" },
  { id: "cursor", label: "Cursor", detect: ".cursor", skills: ".cursor/skills" },
  { id: "codex", label: "Codex", detect: ".codex", skills: ".agents/skills" },
];

async function exists(target) {
  try {
    await access(target);
    return true;
  } catch {
    return false;
  }
}

async function present(target) {
  try {
    await lstat(target);
    return true;
  } catch {
    return false;
  }
}

export async function loadCatalog() {
  const file = path.join(root, "catalog.json");
  const raw = await readFile(file, "utf8");
  const bundled = path.join(root, "skills", "ask-sameer", "references", "catalog.json");
  const bundledRaw = await readFile(bundled, "utf8");
  if (raw !== bundledRaw) {
    throw new Error("skills/ask-sameer/references/catalog.json must match catalog.json");
  }
  return JSON.parse(raw);
}

export async function hashDir(dir) {
  if (!(await exists(dir))) return null;
  const files = [];
  async function walk(rel) {
    const entries = await readdir(path.join(dir, rel), { withFileTypes: true });
    for (const entry of entries) {
      if (entry.name === ".DS_Store") continue;
      const child = path.join(rel, entry.name);
      if (entry.isDirectory()) await walk(child);
      else files.push(child.split(path.sep).join("/"));
    }
  }
  await walk("");
  files.sort();
  const hash = createHash("sha256");
  for (const file of files) {
    const buf = await readFile(path.join(dir, file));
    hash.update(file);
    hash.update("\0");
    hash.update(String(buf.length));
    hash.update("\0");
    hash.update(buf);
  }
  return hash.digest("hex");
}

export async function detectAgents() {
  const home = homeDir();
  const found = [];
  for (const agent of AGENTS) {
    if (await exists(path.join(home, agent.detect))) {
      found.push({ ...agent, skillsDir: path.join(home, agent.skills) });
    }
  }
  return found;
}

export async function readState() {
  try {
    return JSON.parse(await readFile(statePath(), "utf8"));
  } catch {
    return { skills: {} };
  }
}

async function writeState(state) {
  await mkdir(skillsRoot(), { recursive: true });
  await writeFile(statePath(), `${JSON.stringify(state, null, 2)}\n`);
}

async function installedHash(name) {
  const hashes = [];
  const canonical = await hashDir(canonicalDir(name));
  if (canonical) hashes.push(canonical);
  for (const agent of await detectAgents()) {
    const hash = await hashDir(path.join(agent.skillsDir, name));
    if (hash) hashes.push(hash);
  }
  if (hashes.length === 0) return null;
  return hashes.every((hash) => hash === hashes[0]) ? hashes[0] : `mixed:${hashes.join(",")}`;
}

// Detected agents that have no copy or link of an installed skill, for example
// after a link failed or an agent was set up later.
async function unlinkedAgents(name) {
  if (!(await present(canonicalDir(name)))) return [];
  const missing = [];
  for (const agent of await detectAgents()) {
    if (!(await present(path.join(agent.skillsDir, name)))) missing.push(agent.label);
  }
  return missing;
}

export async function classifySkills(catalog) {
  const state = await readState();
  const rows = [];
  for (const skill of catalog.skills) {
    const source = path.join(root, "skills", skill.name);
    const packageHash = await hashDir(source);
    if (!packageHash) throw new Error(`Missing skill folder: skills/${skill.name}`);
    const diskHash = await installedHash(skill.name);
    const recorded = state.skills[skill.name];
    const base = { ...skill, packageHash, diskHash };
    if (diskHash && recorded && diskHash !== recorded.hash) {
      rows.push({ ...base, kind: "choice", note: "replaces your edits", replacesEdits: true });
    } else if (diskHash && recorded && diskHash === recorded.hash && diskHash === packageHash) {
      rows.push(await keptOrLink(base));
    } else if (diskHash && recorded && diskHash === recorded.hash && diskHash !== packageHash) {
      rows.push({ ...base, kind: "choice", note: "update" });
    } else if (!diskHash) {
      rows.push({ ...base, kind: "choice", note: "new" });
    } else if (diskHash === packageHash) {
      rows.push(await keptOrLink(base));
    } else {
      rows.push({ ...base, kind: "choice", note: "replaces your edits", replacesEdits: true });
    }
  }
  return rows;
}

// Replace dest without a moment where a failure leaves nothing there.
// fill(staged) builds the new content beside dest. Only once that has worked
// is the old content moved aside, and it is moved back if the swap fails.
async function replaceDir(dest, fill) {
  const parent = path.dirname(dest);
  const staged = path.join(parent, `.${path.basename(dest)}.new`);
  const backup = path.join(parent, `.${path.basename(dest)}.old`);
  await mkdir(parent, { recursive: true });
  // A run that was killed mid-swap leaves the old content under the backup name. Put it back.
  if (!(await present(dest)) && (await present(backup))) await rename(backup, dest);
  await rm(staged, { recursive: true, force: true });
  let result;
  try {
    result = await fill(staged);
  } catch (err) {
    await rm(staged, { recursive: true, force: true }).catch(() => {});
    throw err;
  }
  const had = await present(dest);
  if (had) {
    await rm(backup, { recursive: true, force: true });
    await rename(dest, backup);
  }
  try {
    await rename(staged, dest);
  } catch (err) {
    if (had) await rename(backup, dest).catch(() => {});
    await rm(staged, { recursive: true, force: true }).catch(() => {});
    throw err;
  }
  if (had) await rm(backup, { recursive: true, force: true }).catch(() => {});
  return result;
}

async function keptOrLink(base) {
  const missing = await unlinkedAgents(base.name);
  if (missing.length === 0) return { ...base, kind: "kept" };
  return { ...base, kind: "choice", note: `link into ${missing.join(" and ")}` };
}

async function linkAgent(agent, name, canonical) {
  return replaceDir(path.join(agent.skillsDir, name), async (staged) => {
    try {
      await symlink(canonical, staged);
      return "link";
    } catch {
      await cp(canonical, staged, { recursive: true });
      return "copy";
    }
  });
}

export async function installSkills(names) {
  const catalog = await loadCatalog();
  const selected = catalog.skills.filter((skill) => names.includes(skill.name));
  const unknown = names.filter((name) => !selected.some((skill) => skill.name === name));
  if (unknown.length) throw new Error(`Not in the catalog: ${unknown.join(", ")}`);
  const agents = await detectAgents();
  const state = await readState();
  const installed = [];
  const unlinked = [];
  for (const skill of selected) {
    const source = path.join(root, "skills", skill.name);
    const dest = canonicalDir(skill.name);
    await replaceDir(dest, (staged) => cp(source, staged, { recursive: true }));
    // Record the copy as soon as it is on disk. A link that fails below must not
    // leave state.json describing the old copy.
    state.skills[skill.name] = { version: skill.version, hash: await hashDir(dest) };
    await writeState(state);
    const links = [];
    for (const agent of agents) {
      try {
        const mode = await linkAgent(agent, skill.name, dest);
        links.push({ id: agent.id, label: agent.label, mode });
      } catch (err) {
        unlinked.push(`${skill.name} into ${agent.label} (${err.code || err.message})`);
      }
    }
    installed.push({ name: skill.name, links });
  }
  if (unlinked.length) throw new Error(`Saved, but could not link ${unlinked.join(", ")}.`);
  return { installed, agents };
}

