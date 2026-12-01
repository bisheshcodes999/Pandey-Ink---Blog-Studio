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

/** Ask for a reset link. The reply is the same whether or not the email
 * has an account. */
export async function requestPasswordReset(email) {
  const { data } = await apiClient.post("/api/auth/forgot-password", { email });
  return data.message;
}

export async function verifyResetToken(token) {
  const { data } = await apiClient.post("/api/auth/reset-password/verify", { token });
  return data.valid;
}

export async function resetPassword(token, password) {
  const { data } = await apiClient.post("/api/auth/reset-password", { token, password });
  return data.message;
}
