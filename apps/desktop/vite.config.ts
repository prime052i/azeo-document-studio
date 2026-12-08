import { defineConfig } from "vite";

export default defineConfig({
  build: {
    rolldownOptions: {
      output: { entryFileNames: "workspace.js", assetFileNames: "workspace[extname]" },
    },
  },
});
