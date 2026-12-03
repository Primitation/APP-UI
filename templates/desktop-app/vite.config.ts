import { defineConfig } from "vite";
import solid from "vite-plugin-solid";

// Quag comes from the package @primitation/quag-solid (its TypeScript is compiled here, like the app's own).
export default defineConfig({
  plugins: [solid()],
  resolve: { preserveSymlinks: true, dedupe: ["solid-js"] },
});
