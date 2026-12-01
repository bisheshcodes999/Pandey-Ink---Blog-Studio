import apiClient from "./client";

/* Session lives in an HttpOnly cookie set by the API, so nothing
 * token-like is ever stored or readable in the browser. */

export async function fetchMe() {
  const { data } = await apiClient.get("/api/auth/me");
  return data.user;
}

export async function signIn(email, password) {
  const { data } = await apiClient.post("/api/auth/login", { email, password });
  return data.user;
}

export async function signUp(name, email, password) {
  const { data } = await apiClient.post("/api/auth/signup", { name, email, password });
  return data.user;
}

export async function signOut() {
  await apiClient.post("/api/auth/logout");
}
