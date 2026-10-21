import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// base "./" keeps asset paths relative so the build works from any URL
// subpath (needed for the GitHub Pages deploy at /<repo>/<game>/).
export default defineConfig({
  plugins: [react()],
  base: './',
  // peter-app: Peter's port table gives this game 42201 for dev, preview and the smoke scripts.
  server: { port: 42201, strictPort: true, host: '127.0.0.1' },
  preview: { port: 42201, strictPort: true, host: '127.0.0.1' },
});
