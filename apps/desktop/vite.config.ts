import { defineConfig } from "vite";

export default defineConfig({
  build: {
    rolldownOptions: {
      output: { entryFileNames: "workspace.js", chunkFileNames: "[name].js", assetFileNames: "workspace[extname]" },
    },
  },
});
