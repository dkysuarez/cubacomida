import preact from '@preact/preset-vite';
import { defineConfig } from 'vite';

// El resultado va a ../web con nombres fijos y se guarda en Git:
// así el servidor y GitHub Actions no necesitan Node.
export default defineConfig({
  base: './',
  plugins: [preact()],
  server: { proxy: { '/datos.json': 'http://localhost:8000' } },
  build: {
    outDir: '../web', emptyOutDir: true, assetsInlineLimit: 40000, modulePreload: false,
    rollupOptions: { output: { entryFileNames: 'app.js', assetFileNames: 'estilo[extname]' } },
  },
});
