import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import serviceWorker from "./vite-plugin-sw.js";

export default defineConfig({
  plugins: [react(), serviceWorker()],
  server: {
    proxy: {
      "/api": "http://localhost:8090",
    },
  },
  build: {
    outDir: "dist",
  },
});
