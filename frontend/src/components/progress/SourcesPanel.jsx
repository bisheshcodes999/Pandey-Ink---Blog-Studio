import { Globe2 } from "lucide-react";
import Card from "../common/Card";

const AVATAR_COLORS = ["#B8431A", "#3B4A8C", "#2F7A4F", "#7C3AED", "#A1620A", "#0E7490", "#BE185D"];

export function domainOf(url) {
  try {
    return new URL(url).hostname.replace(/^www\./, "");
  } catch {
    return url || "";
  }
}

function colorFor(domain) {
  let h = 0;
  for (let i = 0; i < domain.length; i += 1) h = (h * 31 + domain.charCodeAt(i)) >>> 0;
  return AVATAR_COLORS[h % AVATAR_COLORS.length];
}

/** Research sources as they stream in (live "sources" events). Uses a
 * colored letter avatar per domain instead of fetching favicons, so no
 * third-party requests leak which sites were researched. */
export default function SourcesPanel({ sources, researching }) {
  return (
    <Card title="Sources" icon={Globe2} aside={sources.length ? `${sources.length} found` : null}>
      {sources.length === 0 ? (
        researching ? (
          <div className="bwa-skeleton-doc" aria-label="Searching for sources">
            {[0, 1, 2].map((i) => (
              <div key={i} className="bwa-skeleton" style={{ height: 44, borderRadius: 8 }} />
            ))}
          </div>
        ) : (
          <p className="bwa-caption" style={{ margin: 0 }}>
            No web research for this topic. The model is writing from its own knowledge.
          </p>
        )
      ) : (
        <ul className="bwa-source-list">
          {sources.map((s, i) => {
            const domain = domainOf(s.url);
            return (
              <li key={`${s.url}-${i}`} style={{ animationDelay: `${Math.min(i, 8) * 50}ms` }}>
                <a className="bwa-source" href={s.url} target="_blank" rel="noreferrer noopener">
                  <span className="bwa-source-avatar" style={{ background: colorFor(domain) }} aria-hidden="true">
                    {domain.charAt(0) || "?"}
                  </span>
                  <span style={{ minWidth: 0 }}>
                    <span className="bwa-source-title">{s.title || domain}</span>
                    <span className="bwa-source-domain" style={{ display: "block" }}>
                      {domain}
                      {s.published_at ? ` · ${s.published_at}` : ""}
                    </span>
                  </span>
                </a>
              </li>
            );
          })}
        </ul>
      )}
    </Card>
  );
}
