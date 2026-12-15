import { createHash } from "node:crypto";
import { access, cp, mkdir, readFile, readdir, rm, symlink, writeFile } from "node:fs/promises";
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
      rows.push({ ...base, kind: "kept" });
    } else if (diskHash && recorded && diskHash === recorded.hash && diskHash !== packageHash) {
      rows.push({ ...base, kind: "choice", note: "update" });
    } else if (!diskHash) {
      rows.push({ ...base, kind: "choice", note: "new" });
    } else if (diskHash === packageHash) {
      rows.push({ ...base, kind: "kept" });
    } else {
      rows.push({ ...base, kind: "choice", note: "replaces your edits", replacesEdits: true });
    }
  }
  return rows;
}

async function linkAgent(agent, name, canonical) {
  await mkdir(agent.skillsDir, { recursive: true });
  const dest = path.join(agent.skillsDir, name);
  await rm(dest, { recursive: true, force: true });
  try {
    await symlink(canonical, dest);
    return "link";
  } catch {
    await cp(canonical, dest, { recursive: true });
    return "copy";
  }
}

export async function installSkills(names) {
  const catalog = await loadCatalog();
  const selected = catalog.skills.filter((skill) => names.includes(skill.name));
  const agents = await detectAgents();
  const state = await readState();
  const installed = [];
  for (const skill of selected) {
    const source = path.join(root, "skills", skill.name);
    const dest = canonicalDir(skill.name);
    await rm(dest, { recursive: true, force: true });
    await mkdir(path.dirname(dest), { recursive: true });
    await cp(source, dest, { recursive: true });
    const hash = await hashDir(dest);
    const links = [];
    for (const agent of agents) {
      const mode = await linkAgent(agent, skill.name, dest);
      links.push({ id: agent.id, label: agent.label, mode });
    }
    state.skills[skill.name] = { version: skill.version, hash };
    installed.push({ name: skill.name, links });
  }
  await writeState(state);
  await writeFile(path.join(skillsRoot(), "catalog.json"), `${JSON.stringify(catalog, null, 2)}\n`);
  return { installed, agents };
}

