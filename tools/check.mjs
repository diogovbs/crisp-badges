// Checks every pack: rules, pictures, sizes and example results.
// Usage: node tools/check.mjs
import { existsSync, readdirSync, readFileSync, statSync } from 'node:fs';

const root = new URL('../', import.meta.url);
const read = (path) => readFileSync(new URL(path, root), 'utf8');
const BASE = 'https://raw.githubusercontent.com/diogovbs/crisp-badges/main/';
const problems = [];
const fail = (text) => problems.push(text);

const packs = ['badges.json', 'compact.json', ...['languages', 'compact'].flatMap((folder) => readdirSync(new URL(`${folder}/`, root)).map((file) => `${folder}/${file}`))];
const loaded = new Map(packs.map((path) => [path, JSON.parse(read(path)).badges]));

const used = new Set();
for (const [path, badges] of loaded) {
  for (const { label, match, fields, group, image } of badges) {
    if (!label || !match || !fields?.length || !group) fail(`${path}: ${label} is incomplete`);
    if (!image.startsWith(BASE)) fail(`${path}: ${label} has a picture outside this project`);
    used.add(image.slice(BASE.length));
    try {
      new RegExp(match, 'i');
    } catch (error) {
      fail(`${path}: ${label}: ${error.message}`);
    }
  }
}

for (const file of used) if (!existsSync(new URL(file, root))) fail(`${file} is missing`);
const pictures = readdirSync(new URL('badges/', root)).map((name) => `badges/${name}`);
for (const file of pictures.filter((name) => used.has(name))) {
  const [, width, height] = read(file).match(/width="(\d+)" height="(\d+)"/) ?? [];
  if (!width || (width / height) * 16 > 88.01) fail(`${file} is wider than the app allows`);
  if (statSync(new URL(file, root)).size > 20000) fail(`${file} is over 20 KB`);
}

const long = ['a'.repeat(4000), '2160p '.repeat(700), 'S01 '.repeat(1000), '2024 final '.repeat(400), 'DV HDR10 '.repeat(450), 'TrueHD '.repeat(570), 'DD+ 2024 '.repeat(440)];
for (const { label, match } of loaded.get('badges.json')) {
  const pattern = new RegExp(match, 'i');
  for (const text of long) {
    // The best of three, so a busy computer doesn't fail the check.
    const times = [1, 2, 3].map(() => {
      const start = performance.now();
      pattern.test(text);
      return performance.now() - start;
    });
    if (Math.min(...times) > 50) fail(`${label} is slow on long names`);
  }
}

// The app joins a badge's fields with spaces. Patterns with ^ or $ are also tried on each value.
function labels(version, path = 'badges.json') {
  const groups = new Set();
  return loaded.get(path).filter(({ match, fields, group }) => {
    if (groups.has(group)) return false;
    const values = fields.flatMap((field) => version[field] ?? []);
    const texts = [values.join(' '), ...(/[$^]/.test(match) ? values : [])];
    const hit = values.length > 0 && texts.some((text) => new RegExp(match, 'i').test(text));
    if (hit) groups.add(group);
    return hit;
  }).map(({ label }) => label);
}

const examples = JSON.parse(read('tools/examples.json'));
for (const { version, shows = [], hides = [], order = [], pack } of examples) {
  const got = labels(version, pack);
  for (const label of shows) if (!got.includes(label)) fail(`${JSON.stringify(version)} should show ${label}, got ${got}`);
  for (const label of hides) if (got.includes(label)) fail(`${JSON.stringify(version)} should not show ${label}`);
  if (got.filter((label) => order.includes(label)).join() !== order.join()) fail(`${JSON.stringify(version)} should show ${order} in that order, got ${got}`);
}

if (problems.length) {
  console.error(problems.join('\n'));
  process.exit(1);
}
console.log(`${packs.length} packs, ${used.size} pictures and ${examples.length} examples are fine, with ${pictures.length - used.size} older pictures kept`);
