import apiClient from "./client";

/* Saved-post history now comes from the per-user database: see
 * api/blogs.js (GET /api/blogs). */

/** "Improve existing" -- upload a draft + instruction; returns { job_id, result, filename, blog_id }. */
export async function reviseDraft(file, instruction) {
  const form = new FormData();
  form.append("file", file);
  form.append("instruction", instruction);
  const { data } = await apiClient.post("/api/revise", form);
  return data;
}
