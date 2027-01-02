// node --test tools/claude/venoxal.test.mjs   (or npm run test:venoxal)
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import test from 'node:test';
import { fileURLToPath } from 'node:url';
import { findFlow, listPaths, match, ROOT } from './venoxal.mjs';

const HUB = path.join(path.dirname(fileURLToPath(import.meta.url)), 'venoxal.mjs');
const tmp = () => fs.mkdtempSync(path.join(os.tmpdir(), 'venoxal-'));
const write = (f, text = 'x') => { fs.mkdirSync(path.dirname(f), { recursive: true }); fs.writeFileSync(f, text); };
const git = (dir, ...a) => assert.equal(spawnSync('git', ['-C', dir, ...a]).status, 0);
/** A small app and a small library, next to each other. */
function world() {
  const dir = tmp(), flow = path.join(dir, 'VENOXAL-Flow-'), lib = path.join(dir, 'lib');
  write(path.join(flow, 'scripts/video.mjs'), 'console.log(process.cwd(), process.argv.slice(2).join(" ")); process.exit(3);');
  write(path.join(flow, 'scripts/lib/repos.mjs'), `export const workspace = () => ({ blender: { repo: 'o/blender' }, library: { repo: 'o/lib' }, sdf: { repo: 'o/sdf' } });\nexport const repoDir = (k) => (k === 'library' ? ${JSON.stringify(lib)} : null);`);
  write(path.join(flow, 'node_modules/tsx/package.json'), '{}');
  write(path.join(lib, 'models/red-boat.glb'), 'boat'); write(path.join(lib, 'skills/boat/SKILL.md'), 'skill'); write(path.join(lib, 'secret.txt'));
  git(lib, 'init', '-q'); git(lib, 'add', 'models', 'skills');
  return { dir, flow, lib };
}
const hub = (w, cwd, ...args) => spawnSync(process.execPath, [HUB, ...args], { cwd, encoding: 'utf8', env: { ...process.env, VENOXAL_FLOW: w.flow, INIT_CWD: '' } });

test('the app is found next to this folder, also in lower case, else in the home folder', () => {
  const d = tmp(), root = path.join(d, 'blender'), o = { root, env: {}, home: path.join(d, 'home') };
  assert.equal(findFlow(o), null);
  for (const p of ['home/.venoxal/repos/VENOXAL-Flow-', 'venoxal-flow-', 'VENOXAL-Flow-']) { write(path.join(d, p, 'scripts/video.mjs')); assert.ok(fs.existsSync(path.join(findFlow(o), 'scripts/video.mjs'))); }
  assert.equal(path.dirname(findFlow(o)), d);
});
test('a command of the app runs in the folder of the person and its exit code comes back', () => {
  const w = world(), r = hub(w, w.dir, 'video', 'videos/a', '--make');
  assert.equal(r.status, 3);
  assert.match(r.stdout, new RegExp(`${path.basename(w.dir)} videos/a --make`));
  assert.equal(hub(w, w.dir, 'nothing-like-this').status, 2);
});
test('bring lists, copies a file or a whole folder, and never overwrites', () => {
  const w = world(), list = hub(w, w.dir, 'bring', 'boat');
  assert.match(list.stdout, /library: skills\/boat\//);
  assert.match(list.stdout, /library: models\/red-boat\.glb/);
  assert.match(list.stdout, /not on this computer: .*sdf/);
  assert.equal(hub(w, w.dir, 'bring', 'red boat', '--pick', '1', '--to', 'here').status, 0);
  assert.equal(fs.readFileSync(path.join(w.dir, 'here/red-boat.glb'), 'utf8'), 'boat');
  assert.equal(hub(w, w.dir, 'bring', 'red boat', '--pick', '1', '--to', 'here').status, 1);
  assert.equal(hub(w, w.dir, 'bring', 'skills/boat', '--pick', '1', '--to', 'here').status, 0);
  assert.ok(fs.existsSync(path.join(w.dir, 'here/boat/SKILL.md')));
  assert.equal(hub(w, w.dir, 'bring', 'red boat', '--pick', '9').status, 1);
});
test('only files that git knows are offered, a name before a folder', () => {
  const w = world(), all = listPaths(w.lib);
  assert.ok(!all.includes('secret.txt'));
  assert.deepEqual(match(all, 'boat')[0], 'skills/boat/');
  assert.deepEqual(match(all, 'skill.md boat'), ['skills/boat/SKILL.md']);
});
test('every command in package.json exists in the hub', () => {
  const { scripts } = JSON.parse(fs.readFileSync(path.join(ROOT, 'package.json'), 'utf8'));
  for (const [k, v] of Object.entries(scripts)) if (!['flow', 'test:venoxal'].includes(k)) assert.ok(v.endsWith(`venoxal.mjs ${k}`), k);
});
