import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// PandeyInk React frontend. Talks to the new api/ FastAPI layer
// (uvicorn api.main:app --port 8000) -- nothing here touches the
// existing Streamlit app, which can keep running side by side.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      // Lets the frontend call same-origin "/api/..." in dev instead of
      // hardcoding http://localhost:8000 everywhere; see src/api/client.js.
      // VITE_PROXY_TARGET lets a second copy of the app point at another
      // API port (e.g. a throwaway test API); defaults to the usual 8000.
      "/api": {
        target: process.env.VITE_PROXY_TARGET || "http://127.0.0.1:8000",
        changeOrigin: true,
      },
    },
  },
});
