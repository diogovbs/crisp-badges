// Runs every pack and example through AIOStreams' own badge code.
// Usage: node tools/app-check.mjs path/to/AIOStreams
import { readdirSync, readFileSync } from 'node:fs';
import { registerHooks } from 'node:module';
import { resolve as path } from 'node:path';
import { pathToFileURL } from 'node:url';

if (!process.argv[2]) throw new Error('Usage: node tools/app-check.mjs path/to/AIOStreams');

// AIOStreams leaves the extension out of its imports. packs.ts only downloads packs, and needs the whole app.
const packsFile = 'data:text/javascript,export const readPackLinks = () => [];';
registerHooks({
  resolve: (name, context, next) =>
    name === './packs' ? { url: packsFile, shortCircuit: true } : next(name.startsWith('.') && !/\.\w+$/.test(name) ? `${name}.ts` : name, context),
});
const lib = pathToFileURL(`${path(process.argv[2])}/packages/web/src/lib/`);
const { readBadges, compileBadges, matchBadges } = await import(new URL('badges.ts', lib));
const { versionText } = await import(new URL('versions.ts', lib));

const root = new URL('../', import.meta.url);
const read = (file) => JSON.parse(readFileSync(new URL(file, root), 'utf8'));
const problems = [];

const packs = ['badges.json', 'compact.json', ...['languages', 'compact'].flatMap((folder) => readdirSync(new URL(`${folder}/`, root)).map((file) => `${folder}/${file}`))];
const compiled = new Map();
for (const file of packs) {
  const data = read(file);
  const badges = compileBadges(readBadges(data) ?? []);
  compiled.set(file, badges);
  const same = badges.length === data.badges.length && badges.every(({ badge }, i) => Object.entries(data.badges[i]).every(([key, value]) => JSON.stringify(badge[key]) === JSON.stringify(value)));
  if (!same) problems.push(`${file}: AIOStreams drops or changes some badges`);
}

const examples = read('tools/examples.json');
for (const { version, shows = [], hides = [], order = [], pack = 'badges.json' } of examples) {
  const aiostreams = { ...version, ...(version.seadex && { seadex: version.seadex.includes('SeaDex Best') ? 'best' : 'listed' }) };
  const got = matchBadges(versionText({ Name: '', aiostreams }), compiled.get(pack)).map(({ label }) => label);
  for (const label of shows) if (!got.includes(label)) problems.push(`${JSON.stringify(version)} should show ${label}, got ${got}`);
  for (const label of hides) if (got.includes(label)) problems.push(`${JSON.stringify(version)} should not show ${label}`);
  if (got.filter((label) => order.includes(label)).join() !== order.join()) problems.push(`${JSON.stringify(version)} should show ${order} in that order, got ${got}`);
}

if (problems.length) {
  console.error(problems.join('\n'));
  process.exit(1);
}
console.log(`AIOStreams reads all ${packs.length} packs and agrees with ${examples.length} examples`);
