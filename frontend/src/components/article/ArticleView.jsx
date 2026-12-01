import { useMemo, useRef } from "react";
import { BookOpen, Calendar, ChevronDown, Clock, FileText, Globe2, Image as ImageIcon, ListTree, Timer, Zap } from "lucide-react";
import EmptyState from "../common/EmptyState";
import ExportMenu from "./ExportMenu";
import TableOfContents from "./TableOfContents";
import PipelineProgress from "../progress/PipelineProgress";
import { KIND_LABELS } from "../../constants/visualOptions";

function slugify(text, used) {
  let base = text.toLowerCase().replace(/[^\p{L}\p{N}]+/gu, "-").replace(/^-|-$/g, "") || "section";
  let slug = base;
  let n = 2;
  while (used.has(slug)) slug = `${base}-${n++}`;
  used.add(slug);
  return slug;
}

function formatDuration(totalSeconds) {
  if (totalSeconds == null) return null;
  if (totalSeconds < 60) return `${totalSeconds.toFixed(0)}s`;
  return `${Math.floor(totalSeconds / 60)}m ${Math.round(totalSeconds % 60)}s`;
}

/**
 * Pulls the pieces the reading view shows itself out of the server-
 * rendered article (api/rendering.py -> ui/blog_viewer.py): the H1
 * (shown in our own header), the "$0 API cost" blockquote (shown as a
 * byline item), and the first image + caption (shown as a hero). Also
 * gives every H2 an id for the table of contents.
 */
function prepareArticle(articleHtml) {
  const doc = new DOMParser().parseFromString(articleHtml, "text/html");
  const article = doc.querySelector(".bwa-article");
  if (!article) return { html: articleHtml, headings: [] };

  const h1 = article.querySelector("h1");
  const title = h1?.textContent?.trim() || "";
  h1?.remove();

  let localBadge = false;
  article.querySelectorAll("blockquote").forEach((bq) => {
    if (/API cost/i.test(bq.textContent || "")) {
      localBadge = true;
      bq.remove();
    }
  });

  let hero = null;
  const firstImg = article.querySelector("img");
  if (firstImg) {
    const holder = firstImg.closest("p");
    let caption = "";
    const next = holder?.nextElementSibling;
    if (next?.tagName === "P" && next.children.length === 1 && next.firstElementChild?.tagName === "EM" && next.textContent.trim() === next.firstElementChild.textContent.trim()) {
      caption = next.textContent.trim();
      next.remove();
    }
    hero = { src: firstImg.getAttribute("src"), alt: firstImg.getAttribute("alt") || "", caption };
    if (holder && holder.textContent.trim() === "" && holder.querySelectorAll("img").length === 1) holder.remove();
    else firstImg.remove();
  }

  const used = new Set();
  const headings = [];
  article.querySelectorAll("h2").forEach((h2) => {
    if (h2.closest(".bwa-references")) return;
    const text = h2.textContent.trim();
    const id = slugify(text, used);
    h2.id = id;
    headings.push({ id, text });
  });

  return { html: doc.body.innerHTML, headings, title, hero, localBadge };
}

/** The finished post as a published-looking page: kicker, serif title,
 * byline meta, hero image, the article, a sticky TOC and an Export menu. */
export default function ArticleView({ result, timingSummary, jobId, runKind, steps }) {
  const paperRef = useRef(null);
  const articleHtml = result?.article_html || "";
  const prepared = useMemo(() => (articleHtml ? prepareArticle(articleHtml) : null), [articleHtml]);

  if (!result?.final?.trim() || !prepared) {
    return <EmptyState title="Nothing to preview yet" description="This post has no content to render." icon={FileText} />;
  }

  const plan = result.plan || {};
  const title = plan.blog_title || prepared.title || "Untitled post";
  const words = result.final.split(/\s+/).filter(Boolean).length;
  const readMins = Math.max(1, Math.round(words / 220));
  const sources = (result.evidence || []).length;
  const images = (result.image_specs || []).length;
  const sectionCount = (plan.tasks || []).length;
  const duration = formatDuration(timingSummary?.total_seconds);
  const kind = runKind === "revise" ? "Revised draft" : runKind === "saved" ? "Saved post" : KIND_LABELS[plan.blog_kind] || plan.blog_kind || "Blog post";
  const dateLabel = new Date(result.as_of || Date.now()).toLocaleDateString(undefined, { year: "numeric", month: "long", day: "numeric" });

  const stats = [
    { label: "Words", value: words.toLocaleString() },
    sectionCount ? { label: "Sections", value: sectionCount } : null,
    { label: "Sources", value: sources },
    { label: "Images", value: images },
    duration ? { label: "Run time", value: duration } : null,
  ].filter(Boolean);

  return (
    <div className="bwa-reader">
      <div className="bwa-reader-main">
        <div className="bwa-reader-bar">
          <div className="bwa-reader-bar-left">
            <span className="bwa-pill accent">
              <BookOpen aria-hidden="true" /> Reading view
            </span>
            {result.mode ? <span className="bwa-pill muted">{`mode: ${result.mode}`}</span> : null}
          </div>
          <ExportMenu jobId={jobId} markdown={result.final} html={articleHtml} />
        </div>

        <article className="bwa-paper" ref={paperRef} aria-labelledby="bwa-post-title">
          <header className="bwa-paper-head">
            <div className="bwa-kicker">
              <span className="bwa-kicker-kind">{kind}</span>
              <span className="bwa-ready">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                  <path d="M4 12.5l5 5L20 6.5" />
                </svg>
                Ready
              </span>
            </div>
            <h1 id="bwa-post-title" className="bwa-paper-title">
              {title}
            </h1>
            <div className="bwa-byline">
              <span>
                <Calendar aria-hidden="true" /> {dateLabel}
              </span>
              <span>
                <Clock aria-hidden="true" /> {readMins} min read
              </span>
              {sources ? (
                <span>
                  <Globe2 aria-hidden="true" /> {sources} {sources === 1 ? "source" : "sources"}
                </span>
              ) : null}
              {images ? (
                <span>
                  <ImageIcon aria-hidden="true" /> {images} {images === 1 ? "image" : "images"}
                </span>
              ) : null}
              {prepared.localBadge || duration ? (
                <span className="bwa-local">
                  <Zap aria-hidden="true" /> Made locally{duration ? ` in ${duration}` : ""}, free
                </span>
              ) : null}
            </div>
          </header>

          {prepared.hero?.src ? (
            <figure className="bwa-hero-figure">
              <img src={prepared.hero.src} alt={prepared.hero.alt} />
              {prepared.hero.caption ? <figcaption>{prepared.hero.caption}</figcaption> : null}
            </figure>
          ) : null}

          {/* eslint-disable-next-line react/no-danger */}
          <div dangerouslySetInnerHTML={{ __html: prepared.html }} />
        </article>

        <div className="bwa-metric-strip" aria-label="Post stats">
          {stats.map((s) => (
            <div className="bwa-metric" key={s.label}>
              <div className="bwa-metric-label">{s.label}</div>
              <div className="bwa-metric-value">{s.value}</div>
            </div>
          ))}
        </div>

        {steps?.order?.length ? (
          <details className="bwa-disclosure">
            <summary>
              <ListTree size={16} aria-hidden="true" /> How this post was made
              {duration ? (
                <span className="bwa-run-timer" style={{ marginLeft: 8 }}>
                  <Timer aria-hidden="true" /> {duration}
                </span>
              ) : null}
              <ChevronDown className="bwa-section-chevron" aria-hidden="true" />
            </summary>
            <div className="bwa-disclosure-body">
              <PipelineProgress order={steps.order} timings={steps.timings} stillRunning={false} />
            </div>
          </details>
        ) : null}
      </div>

      <TableOfContents headings={prepared.headings} targetRef={paperRef} />
    </div>
  );
}
