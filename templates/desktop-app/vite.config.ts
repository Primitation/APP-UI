import { defineConfig } from "vite";
import solid from "vite-plugin-solid";
import { fileURLToPath } from "node:url";

// The app owns its copy of Quag in src/quag/ (tools/copy-quag.sh in APP-UI). Nothing outside this folder is needed.
export default defineConfig({
  plugins: [solid()],
  resolve: {
    alias: { "quag-solid": fileURLToPath(new URL("./src/quag/index.ts", import.meta.url)) },
  },
});
