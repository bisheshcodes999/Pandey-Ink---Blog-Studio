import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ChevronRight, Clock, FileText, Library, Loader2, PenLine, RefreshCw, Sparkles, Wand2 } from "lucide-react";
import PageShell from "../components/layout/PageShell";
import EmptyState from "../components/common/EmptyState";
import Badge from "../components/common/Badge";
import { listBlogs } from "../api/blogs";
import useOpenBlog from "../hooks/useOpenBlog";
import { formatDate, relativeTime } from "../utils/time";

const PAGE_SIZE = 20;

/** Every blog the signed-in user has generated or improved, newest
 * first. Clicking one reopens it in the studio with exports. */
export default function MyBlogsPage() {
  const openBlog = useOpenBlog();
  const [blogs, setBlogs] = useState(null);
  const [total, setTotal] = useState(0);
  const [error, setError] = useState("");
  const [loadingMore, setLoadingMore] = useState(false);
  const [opening, setOpening] = useState(null);

  const load = useCallback(async () => {
    setError("");
    setBlogs(null);
    try {
      const data = await listBlogs({ limit: PAGE_SIZE });
      setBlogs(data.blogs);
      setTotal(data.total);
    } catch (err) {
      if (err?.response?.status === 401) return;
      setError(err?.response?.data?.detail || "Couldn't load your blogs. Is the API running?");
      setBlogs([]);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  async function loadMore() {
    setLoadingMore(true);
    try {
      const data = await listBlogs({ limit: PAGE_SIZE, offset: blogs.length });
      setBlogs((prev) => [...prev, ...data.blogs]);
      setTotal(data.total);
    } catch {
      setError("Couldn't load more blogs.");
    } finally {
      setLoadingMore(false);
    }
  }

  async function open(id) {
    setOpening(id);
    await openBlog(id);
    setOpening(null);
  }

  return (
    <PageShell>
      <div className="bwa-page-head">
        <div>
          <div className="bwa-eyebrow">
            <Library aria-hidden="true" /> Your library
          </div>
          <h1>My Blogs</h1>
          <p>
            {blogs === null
              ? "Loading your posts…"
              : total
                ? `${total} saved post${total === 1 ? "" : "s"}. Open one to read, copy or export it.`
                : "Posts you generate or improve are saved here automatically."}
          </p>
        </div>
        <Link to="/" className="bwa-btn bwa-btn-primary">
          <Wand2 aria-hidden="true" /> New post
        </Link>
      </div>

      {error ? (
        <div className="bwa-form-error" role="alert" style={{ marginBottom: "1rem" }}>
          <span>{error}</span>
          <button type="button" className="bwa-btn bwa-btn-ghost" onClick={load} style={{ marginLeft: "auto" }}>
            <RefreshCw aria-hidden="true" /> Retry
          </button>
        </div>
      ) : null}

      {blogs === null ? (
        <div className="bwa-blog-list" aria-hidden="true">
          {[0, 1, 2].map((i) => (
            <div key={i} className="bwa-skeleton" style={{ height: 92, borderRadius: 12 }} />
          ))}
        </div>
      ) : blogs.length === 0 && !error ? (
        <EmptyState
          icon={PenLine}
          title="No saved posts yet"
          description="Generate a post in the Blog Studio, or improve one of your drafts. It will show up here when it's done."
        />
      ) : (
        <ul className="bwa-blog-list">
          {blogs.map((b) => (
            <li key={b.id}>
              <button
                type="button"
                className="bwa-blog-row"
                onClick={() => open(b.id)}
                disabled={opening !== null}
                aria-busy={opening === b.id}
              >
                <span className="bwa-blog-row-main">
                  <span className="bwa-blog-row-title">{b.title}</span>
                  {b.topic && b.topic !== b.title ? (
                    <span className="bwa-blog-row-topic">
                      {b.kind === "revise" ? "Instruction: " : "Topic: "}
                      {b.topic}
                    </span>
                  ) : null}
                  {b.excerpt ? <span className="bwa-blog-row-excerpt">{b.excerpt}</span> : null}
                  <span className="bwa-post-card-meta">
                    {b.kind === "revise" ? (
                      <Badge tone="muted" icon={Sparkles}>
                        Improved draft
                      </Badge>
                    ) : null}
                    <span title={formatDate(b.created_at, { dateStyle: "medium", timeStyle: "short" })} style={{ display: "inline-flex", alignItems: "center", gap: 4 }}>
                      <Clock size={12} aria-hidden="true" /> {relativeTime(b.created_at)}
                    </span>
                    <span style={{ display: "inline-flex", alignItems: "center", gap: 4 }}>
                      <FileText size={12} aria-hidden="true" /> {b.words.toLocaleString()} words
                    </span>
                  </span>
                </span>
                {opening === b.id ? (
                  <Loader2 className="bwa-spin bwa-blog-row-chev" aria-hidden="true" />
                ) : (
                  <ChevronRight className="bwa-blog-row-chev" aria-hidden="true" />
                )}
              </button>
            </li>
          ))}
        </ul>
      )}

      {blogs && blogs.length < total ? (
        <div style={{ display: "flex", justifyContent: "center", marginTop: "1rem" }}>
          <button type="button" className="bwa-btn bwa-btn-secondary" onClick={loadMore} disabled={loadingMore}>
            {loadingMore ? <Loader2 className="bwa-spin" aria-hidden="true" /> : null}
            {loadingMore ? "Loading…" : `Show more (${total - blogs.length} left)`}
          </button>
        </div>
      ) : null}
    </PageShell>
  );
}
