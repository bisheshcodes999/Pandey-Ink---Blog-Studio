import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowRight, Clock, FileText } from "lucide-react";
import { listBlogs } from "../../api/blogs";
import { relativeTime } from "../../utils/time";

/** Grid of the signed-in user's most recent saved posts
 * (GET /api/blogs). Hidden entirely when there are none. */
export default function RecentPosts({ onOpen }) {
  const [posts, setPosts] = useState(null);

  useEffect(() => {
    let alive = true;
    listBlogs({ limit: 6 })
      .then((d) => alive && setPosts(d.blogs || []))
      .catch(() => alive && setPosts([]));
    return () => {
      alive = false;
    };
  }, []);

  if (posts === null) {
    return (
      <>
        <div className="bwa-block-title">
          <h2>Recent posts</h2>
        </div>
        <div className="bwa-post-grid" aria-hidden="true">
          {[0, 1, 2].map((i) => (
            <div key={i} className="bwa-skeleton" style={{ height: 118, borderRadius: 12 }} />
          ))}
        </div>
      </>
    );
  }
  if (posts.length === 0) return null;

  return (
    <>
      <div className="bwa-block-title">
        <h2>Recent posts</h2>
        <Link to="/blogs" className="bwa-block-link">
          View all <ArrowRight size={13} aria-hidden="true" />
        </Link>
      </div>
      <div className="bwa-post-grid">
        {posts.map((p) => (
          <button type="button" key={p.id} className="bwa-post-card" onClick={() => onOpen(p.id)}>
            <span className="bwa-post-card-title">{p.title}</span>
            {p.excerpt ? <span className="bwa-post-card-excerpt">{p.excerpt}</span> : null}
            <span className="bwa-post-card-meta">
              <span style={{ display: "inline-flex", alignItems: "center", gap: 4 }}>
                <Clock size={12} aria-hidden="true" /> {relativeTime(p.created_at)}
              </span>
              <span style={{ display: "inline-flex", alignItems: "center", gap: 4 }}>
                <FileText size={12} aria-hidden="true" /> {p.words.toLocaleString()} words
              </span>
            </span>
          </button>
        ))}
      </div>
    </>
  );
}
