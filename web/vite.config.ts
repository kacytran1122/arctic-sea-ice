import { defineConfig } from "vite";
export default defineConfig({
  build: {
    rollupOptions: {
      input: ["index.html", "observatory/index.html", "arctic/index.html", "seasonal/index.html"],
    },
  },
});
