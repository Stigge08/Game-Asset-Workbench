/**
 * Start a new character from an existing one's spec (humanoid template).
 *
 *   npm run char:new -- <name> [--from <character>] [--title "<Title>"]
 *
 * Creates art/characters/<name>/ with character.json copied from --from (default: the reference
 * character of the source's body class, i.e. rugged_operator), package version 0.1.0, a README and
 * an empty reviews/ folder. Edit character.json (face, look, palette, references), then build with
 * npm run char -- <name>. Nothing else is copied: renders, sources and exports belong to the build.
 */
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';

const root = resolve(import.meta.dirname, '..');
const chars = resolve(root, 'art/characters');
const usage = 'usage: npm run char:new -- <name> [--from <character>] [--title "<Title>"]';
const fail = (msg: string): never => { console.error(`${msg}\n${usage}`); process.exit(2); };

const argv = process.argv.slice(2).filter((a, i) => !(i === 0 && a === '--'));
let name: string | undefined;
let from = 'rugged_operator';
let title: string | undefined;
for (let i = 0; i < argv.length; i++) {
  const a = argv[i];
  if (a === '--from') from = argv[++i] ?? fail('--from needs a character');
  else if (a === '--title') title = argv[++i] ?? fail('--title needs text');
  else if (a.startsWith('--')) fail(`unknown option ${a}`);
  else if (!name) name = a;
  else fail(`unexpected argument ${a}`);
}
if (!name) fail('missing name');
if (!/^[a-z][a-z0-9_]*$/.test(name!)) fail(`'${name}' is not lower snake case (it becomes the asset id character.${name})`);
const dir = resolve(chars, name!);
if (existsSync(dir)) fail(`art/characters/${name} already exists`);
const srcSpec = resolve(chars, from, 'character.json');
if (!existsSync(srcSpec)) fail(`art/characters/${from}/character.json not found`);

const spec = JSON.parse(readFileSync(srcSpec, 'utf8'));
const template = JSON.parse(readFileSync(resolve(chars, '_template/template.json'), 'utf8')) as { id: string; version: string };
title ??= name!.split('_').map((w) => w[0].toUpperCase() + w.slice(1)).join(' ');
spec.title = title;
spec.references = '';
spec.package = {
  version: '0.1.0',
  changelog: [{ version: '0.1.0', notes: `first build: spec started from ${from}, ${template.id}@${template.version}` }],
};

mkdirSync(resolve(dir, 'reviews'), { recursive: true });
writeFileSync(resolve(dir, 'reviews/.gitkeep'), '');
// Same layout as the existing specs: short number lists on one line.
const json = JSON.stringify(spec, null, 2).replace(/\[\s+([^[\]{}]*?)\s+\]/g, (_, inner: string) => `[${inner.replace(/,\s+/g, ', ')}]`);
writeFileSync(resolve(dir, 'character.json'), json + '\n');
writeFileSync(resolve(dir, 'README.md'), `# character.${name}

${title}. Built from the humanoid template ([_template/README.md](../_template/README.md)) on the
\`${spec.body_class}\` body class; spec started from [${from}](../${from}/README.md).

- **References:** set \`references\` in [character.json](character.json) to its sheet folder in \`Image Reference Library/\`.
- **Spec:** [character.json](character.json): face, look, camo and wear palette, package version.
- **Build:** \`npm run char -- ${name}\` (about 35 minutes: it uses the class clips, so the 08 stages are skipped).
- **Reviews:** \`reviews/<stage>_pass<n>.md\`.

## Build log

| Stage | Status | Notes |
|---|---|---|
`);
console.log(`created art/characters/${name}/ (character.json from ${from}, version 0.1.0)
next:
  1. edit art/characters/${name}/character.json: title, references, face, look, palette
  2. npm run char -- ${name}
  3. review each stage (AGENTS.md), then npm run validate`);
