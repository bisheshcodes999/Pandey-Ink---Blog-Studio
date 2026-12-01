import axios from "axios";

// Empty base URL -> requests go to relative "/api/..." paths, which
// Vite's dev proxy (vite.config.js) forwards to the FastAPI server at
// http://127.0.0.1:8000. Set VITE_API_BASE_URL to point at a real
// deployed API origin for a production build instead.
const baseURL = import.meta.env.VITE_API_BASE_URL || "";

export const apiClient = axios.create({ baseURL });

export default apiClient;
