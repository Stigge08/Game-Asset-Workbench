// The drawing of a whole base:  npx vite --config docs/base-buildings/vite.config.ts --port 5196 --strictPort
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import base from '../../workbench/vite.config';
const here = dirname(fileURLToPath(import.meta.url));
export default { ...base, root: here, server: { fs: { allow: [resolve(here, '../../..')] } } };   // (the tank and the guns are read from the folders beside this one while they are not in main)
