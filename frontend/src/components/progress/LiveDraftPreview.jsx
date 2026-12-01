import { ListTree } from "lucide-react";
import Card from "../common/Card";
import Markdown from "../common/Markdown";
import ArticleSkeleton from "./ArticleSkeleton";

/**
 * Live outline + streamed section drafts. Sections come from the live
 * "plan" event (falling back to the task ids seen in token events), and
 * each one renders its streamed Markdown as formatted text with a
 * typing caret on the section currently being written.
 */
export default function LiveDraftPreview({ plan, liveDraft, stillRunning }) {
  const tasks = plan?.tasks?.length
    ? plan.tasks.map((t) => ({ id: String(t.id), title: t.title, target: t.target_words }))
    : Object.keys(liveDraft)
        .sort((a, b) => Number(a) - Number(b))
        .map((id) => ({ id, title: `Section ${id}` }));

  if (tasks.length === 0) {
    return (
      <Card title="Draft" icon={ListTree}>
        <ArticleSkeleton />
      </Card>
    );
  }

  const ids = Object.keys(liveDraft);
  // Highest section id with any text = the one most recently being written.
  const latest = ids.filter((id) => liveDraft[id]).sort((a, b) => Number(b) - Number(a))[0] ?? null;
  const totalWords = ids.reduce((n, id) => n + (liveDraft[id] || "").split(/\s+/).filter(Boolean).length, 0);

  return (
    <Card title="Outline & draft" icon={ListTree} aside={totalWords ? `${totalWords.toLocaleString()} words` : null}>
      <ol className="bwa-outline" aria-live="off">
        {tasks.map((t, i) => {
          const text = liveDraft[t.id] || "";
          const writing = stillRunning && text && t.id === latest;
          const words = text.split(/\s+/).filter(Boolean).length;
          return (
            <li key={t.id} className={`bwa-outline-item ${writing ? "writing" : ""}`} style={{ animationDelay: `${i * 40}ms` }}>
              <div className="bwa-outline-head">
                <span className="bwa-outline-num" aria-hidden="true" />
                <span className="bwa-outline-title">{t.title}</span>
                <span className="bwa-outline-status">
                  {text ? `${words}${t.target ? ` / ${t.target}` : ""} words` : t.target ? `~${t.target} words` : "queued"}
                </span>
              </div>
              {text ? (
                <div className="bwa-outline-body" tabIndex={0} aria-label={`Draft of ${t.title}`}>
                  <Markdown text={text} caret={writing} />
                </div>
              ) : null}
            </li>
          );
        })}
      </ol>
    </Card>
  );
}
