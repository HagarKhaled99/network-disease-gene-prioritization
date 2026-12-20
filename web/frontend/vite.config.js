import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// During development (npm run dev) the API calls go to the Python backend on port 8000.
export default defineConfig({
  plugins: [react()],
  server: { port: 5173, proxy: { "/api": "http://localhost:8000" } },
  build: { outDir: "dist", chunkSizeWarningLimit: 900 },
});
