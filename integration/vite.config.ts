import { createReadStream, existsSync, readFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { defineConfig, type Plugin } from 'vite';

// The integration scene is a stand-in for a game: it shares no code with the workbench and
// loads only the published release (release/, served as static files).
const here = dirname(fileURLToPath(import.meta.url));
const repo = resolve(here, '..');

function basisTranscoder(): Plugin {
  const dir = join(repo, 'node_modules/three/examples/jsm/libs/basis');
  const files = ['basis_transcoder.js', 'basis_transcoder.wasm'];
  return {
    name: 'basis-transcoder',
    configureServer(server) {
      server.middlewares.use('/basis', (req, res, next) => {
        const f = (req.url ?? '').replace(/^\//, '').split('?')[0];
        if (!files.includes(f) || !existsSync(join(dir, f))) return next();
        res.setHeader('Content-Type', f.endsWith('.wasm') ? 'application/wasm' : 'text/javascript');
        createReadStream(join(dir, f)).pipe(res);
      });
    },
    generateBundle() {
      for (const f of files) this.emitFile({ type: 'asset', fileName: `basis/${f}`, source: readFileSync(join(dir, f)) });
    },
  };
}

export default defineConfig({
  root: here,
  base: './',
  publicDir: join(repo, 'release'),
  plugins: [basisTranscoder()],
  server: { port: 5180 },
  preview: { port: 4180 },
  build: { rollupOptions: { input: [join(here, 'index.html'), join(here, 'vehicle.html')] }, outDir: join(here, 'dist'), emptyOutDir: true, target: 'es2022', assetsInlineLimit: 0, chunkSizeWarningLimit: 1200 },
});
