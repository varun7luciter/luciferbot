import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/chat": "http://localhost:10000",
      "/login": "http://localhost:10000",
      "/signin": "http://localhost:10000",
      "/signup": "http://localhost:10000"
    }
  }
});
