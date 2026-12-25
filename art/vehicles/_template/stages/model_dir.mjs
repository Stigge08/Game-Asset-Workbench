/** Prints the scripts folder of the vehicle an asset is built from (follows `extends`). node model_dir.mjs <asset dir> */
import { readFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';

let dir = resolve(process.argv[2]);
for (let base; (base = JSON.parse(readFileSync(join(dir, 'vehicle.json'), 'utf8')).extends); ) dir = dirname(resolve(dir, base));
console.log(join(dir, 'scripts').replaceAll('\\', '/'));
