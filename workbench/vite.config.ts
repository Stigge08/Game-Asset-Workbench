import { createReadStream, existsSync, readFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { defineConfig, type Plugin } from 'vite';

const here = dirname(fileURLToPath(import.meta.url));
const repo = resolve(here, '..');

/** Serve and emit three's Basis transcoder at /basis/ for KTX2Loader. */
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
  plugins: [basisTranscoder()],
  server: { fs: { allow: [repo] } },
  define: { __REPO__: JSON.stringify(process.argv.includes('build') ? '' : repo.replaceAll('\\', '/')) },             // dev server only: previews of unfinished builds
  build: { rollupOptions: { input: [join(here, 'index.html'), join(here, 'drive.html'), join(here, 'fly.html'), join(here, 'tank.html'), join(here, 'boat.html'), join(here, 'env.html'), join(here, 'effects.html'), join(here, 'houses.html'), join(here, "parachute.html"), join(here, "rappel.html"), join(here, "grapple.html"), join(here, "window.html"), join(here, "ship.html")] }, outDir: join(here, 'dist'), emptyOutDir: true, target: 'es2022', assetsInlineLimit: 0, chunkSizeWarningLimit: 1200 },
});
