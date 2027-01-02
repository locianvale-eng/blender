#!/usr/bin/env node
// This repository is the main place for Venoxal videos. This one file connects it to the other eight:
//   node tools/claude/venoxal.mjs ready                     fetch the other repositories, install Blender (bpy), test all nine
//   node tools/claude/venoxal.mjs bring "<words>" [--from <repo>] [--pick 2] [--to <folder>]   copy any file or folder from any repository
//   node tools/claude/venoxal.mjs <command> ...             every other command is a script of VENOXAL-Flow-, run from this folder
// The same commands exist as `npm run <command> -- ...` (package.json). Nothing of the app is copied into this repository.
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath, pathToFileURL } from 'node:url';

export const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const FLOW = 'VENOXAL-Flow-', NEEDS = 'scripts/video.mjs';
const PY = process.env.BLENDER_PYTHON || path.join(os.homedir(), '.venoxal/bpyenv/bin/python');
const last = (t) => String(t ?? '').trim().split('\n').at(-1)?.slice(0, 200) ?? '';
const die = (m, code = 1) => { console.error(m); process.exit(code); };
const canWrite = (d) => { try { fs.accessSync(d, fs.constants.W_OK); return true; } catch { return false; } };

/** Where the app can be: named by hand, next to this folder (a clone can be in lower case), or in the home folder. */
export const flowDirs = ({ root = ROOT, env = process.env, home = os.homedir() } = {}) => [
  env.VENOXAL_FLOW, path.resolve(root, '..', FLOW), path.resolve(root, '..', FLOW.toLowerCase()), path.join(home, '.venoxal/repos', FLOW),
].filter(Boolean);
export const findFlow = (o) => flowDirs(o).find((d) => fs.existsSync(path.join(d, NEEDS))) ?? null;

function fetchFlow() {
  const have = findFlow();
  if (have) return have;
  const beside = path.dirname(ROOT), parent = canWrite(beside) ? beside : path.join(os.homedir(), '.venoxal/repos');
  fs.mkdirSync(parent, { recursive: true });
  const g = spawnSync('git', ['clone', '-q', '--depth', '1', `https://github.com/locianvale-eng/${FLOW}`, path.join(parent, FLOW)], { encoding: 'utf8', env: { ...process.env, GIT_TERMINAL_PROMPT: '0' } });
  if (g.status) die(`${FLOW} could not be fetched: ${last(g.stderr)}\nIn a cloud chat: add the repository locianvale-eng/${FLOW} to the chat, then run this again.`);
  return path.join(parent, FLOW);
}

/** Runs a script of the app from the folder the person is in, so videos/<name> means a folder of this repository. */
function runFlow(flow, script, args, opt = {}) {
  const keep = (name, dir) => process.env[name] || path.join(flow, dir);   // what the app stores in its own folder stays there
  return spawnSync(process.execPath, [path.join(flow, 'scripts', `${script}.mjs`), ...args], {
    cwd: process.env.INIT_CWD || process.cwd(), stdio: 'inherit', ...opt,
    env: { ...process.env, BLENDER_PYTHON: PY, VENOXAL_VOICES_DIR: keep('VENOXAL_VOICES_DIR', '.venoxal-voices'), VENOXAL_DRIVE_DIR: keep('VENOXAL_DRIVE_DIR', '.venoxal-drive'), VENOXAL_YOUTUBE_DIR: keep('VENOXAL_YOUTUBE_DIR', '.venoxal-youtube'), VENOXAL_BRAND_DIR: keep('VENOXAL_BRAND_DIR', 'brand') },
  }).status ?? 1;
}
const scriptsOf = (flow) => fs.readdirSync(path.join(flow, 'scripts')).filter((f) => f.endsWith('.mjs') && !f.endsWith('.test.mjs')).map((f) => f.slice(0, -4)).sort();

function installBlender() {
  const works = () => spawnSync(PY, ['-c', 'import bpy; print("v" + bpy.app.version_string)'], { encoding: 'utf8' }).stdout?.match(/^v(.+)$/m)?.[1];
  let v = works();
  if (!v && process.env.BLENDER_PYTHON) return { ok: false, text: `BLENDER_PYTHON=${PY} has no bpy` };
  if (!v) {
    const env = path.join(os.homedir(), '.venoxal/bpyenv'), steps = [['python3', ['-m', 'venv', env]], [PY, ['-m', 'pip', 'install', '-q', 'bpy']]];
    for (const [c, a] of steps) { const r = spawnSync(c, a, { encoding: 'utf8' }); if (r.status) return { ok: false, text: `Blender could not be installed: ${last(r.stderr || r.error?.message)}` }; }
    v = works();
  }
  return v ? { ok: true, text: `Blender ${v}` } : { ok: false, text: 'Blender was installed but does not start' };
}
/** Bloom and mist need EGL. Only on a Linux computer where this user may install packages; without it everything else still works. */
function installEgl() {
  if (process.platform !== 'linux' || /libEGL\.so\.1/.test(spawnSync('ldconfig', ['-p'], { encoding: 'utf8' }).stdout ?? '')) return '';
  const pk = ['libegl1', 'libegl-mesa0', 'libgl1-mesa-dri', 'mesa-vulkan-drivers'], by = `apt-get install -y ${pk.join(' ')}`;
  if (process.getuid?.() !== 0) return `bloom and mist need: sudo ${by}`;
  const apt = (...a) => spawnSync('apt-get', a, { stdio: 'ignore', env: { ...process.env, DEBIAN_FRONTEND: 'noninteractive' } }).status;
  if (apt('install', '-y', '-qq', ...pk) && (apt('update', '-qq'), apt('install', '-y', '-qq', ...pk))) return `bloom and mist need: ${by}`;
  return '';
}

/** Files and folders of a git clone as paths, without what git ignores. */
export function listPaths(dir) {
  const files = (spawnSync('git', ['-C', dir, 'ls-files', '-z'], { encoding: 'utf8', maxBuffer: 1 << 28 }).stdout ?? '').split('\0').filter(Boolean), dirs = new Set();
  for (const f of files) for (let d = path.posix.dirname(f); d !== '.'; d = path.posix.dirname(d)) dirs.add(`${d}/`);
  return [...dirs, ...files];
}
/** Best matches first: every word is in the path, words in the last part count more, short paths before long ones. */
export function match(paths, query) {
  const words = query.toLowerCase().split(/\s+/).filter(Boolean), rows = [];
  for (const p of paths) {
    const low = p.toLowerCase(), name = path.posix.basename(low);
    if (!words.every((w) => low.includes(w))) continue;
    const inName = words.filter((w) => name.includes(w)).length;
    if (!inName) continue;   // only a folder above has the words: the folder itself is offered
    rows.push({ p, n: inName * 100 + (words.some((w) => name === w || name.replace(/\.[^.]+$/, '') === w) ? 50 : 0) - Math.min(40, p.length / 4) });
  }
  return rows.sort((a, b) => b.n - a.n || a.p.localeCompare(b.p)).map((r) => r.p);
}
async function bring(flow, args) {
  const VAL = ['--from', '--pick', '--to'], val = (k) => { const i = args.indexOf(k); return i < 0 ? undefined : args[i + 1]; };
  const query = args.filter((a, i) => !a.startsWith('--') && !VAL.includes(args[i - 1])).join(' ').trim(), from = val('--from'), pick = val('--pick');
  const { repoDir, workspace } = await import(pathToFileURL(path.join(flow, 'scripts/lib/repos.mjs')).href), keys = Object.keys(workspace()).filter((k) => k !== 'blender');
  if (!query) die(`usage: npm run bring -- "<words>" [--from ${keys.join('|')}] [--pick 1] [--to <folder>]`, 2);
  if (from && !keys.includes(from)) die(`no repository "${from}": ${keys.join(', ')}`, 2);
  const hits = [], missing = [];
  for (const k of from ? [from] : keys) {
    const dir = repoDir(k);
    if (!dir) { missing.push(k); continue; }
    const all = listPaths(dir), exact = all.find((p) => p.replace(/\/$/, '') === query.replace(/\/$/, ''));
    hits.push(...(exact ? [exact] : match(all, query).slice(0, from ? 200 : 4)).map((p) => ({ k, dir, p })));
  }
  if (missing.length) console.log(`not on this computer: ${missing.join(', ')} (npm run ready fetches them)`);
  if (!hits.length) die(`nothing named "${query}". Models, sounds and music from the big catalogues: npm run get -- "${query}"`);
  if (pick === undefined) {
    hits.slice(0, 12).forEach((h, i) => console.log(`${i + 1}  ${h.k}: ${h.p}`));
    if (hits.length > 12) console.log(`${hits.length - 12} more: use more words or --from <repo>`);
    return console.log(`copy one: npm run bring -- "${query}"${from ? ` --from ${from}` : ''} --pick 1`);
  }
  const h = hits[Number(pick) - 1];
  if (!h) die(`there is no number ${pick}: 1 to ${hits.length}`);
  const base = process.env.INIT_CWD || process.cwd(), to = val('--to') ? path.resolve(base, val('--to')) : path.join(ROOT, 'brought', h.k), target = path.join(to, path.basename(h.p));
  if (fs.existsSync(target)) die(`${path.relative(base, target)} is there already, nothing was changed`);
  fs.mkdirSync(to, { recursive: true });
  fs.cpSync(path.join(h.dir, h.p), target, { recursive: true });
  console.log(`${path.relative(base, target)}  (from ${workspace()[h.k].repo}, ${h.p})`);
}

async function main([cmd, ...args]) {
  if (!cmd || cmd === 'help') { const f = findFlow(); return console.log(`ready | bring "<words>" | ${f ? scriptsOf(f).join(' | ') : 'run ready first, then all commands of the app are here'}`); }
  if (cmd === 'bring') { const f = findFlow(); return f ? bring(f, args) : die('run this once first: npm run ready'); }
  if (cmd !== 'ready') {
    const flow = findFlow() ?? die('run this once first: npm run ready');
    if (!scriptsOf(flow).includes(cmd)) die(`no command "${cmd}": npm run help shows all`, 2);
    if (!fs.existsSync(path.join(flow, 'node_modules/tsx'))) die('the app is not installed yet: npm run ready');
    process.exit(runFlow(flow, cmd, args));
  }
  const flow = fetchFlow(), b = installBlender(), egl = installEgl();
  console.log(`${b.ok ? '✓' : '✗'} ${b.text}${egl ? ` (${egl})` : ''}`);
  const app = runFlow(flow, 'ready', args), repos = runFlow(flow, 'repos', []);   // fetches the missing ones and tests all nine
  process.exit(b.ok && !app && !repos ? 0 : 1);
}
if (process.argv[1] && fs.realpathSync(process.argv[1]) === fileURLToPath(import.meta.url)) await main(process.argv.slice(2));
