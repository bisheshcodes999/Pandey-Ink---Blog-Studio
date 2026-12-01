import apiClient from "./client";

/** The signed-in user's saved blogs, newest first -- GET /api/blogs.
 * Returns { blogs, total }. */
export async function listBlogs({ limit = 20, offset = 0 } = {}) {
  const { data } = await apiClient.get("/api/blogs", { params: { limit, offset } });
  return data;
}

/** Reopen one saved blog; returns { job_id, result, blog }. */
export async function openBlog(id) {
  const { data } = await apiClient.get(`/api/blogs/${encodeURIComponent(id)}`);
  return data;
}
