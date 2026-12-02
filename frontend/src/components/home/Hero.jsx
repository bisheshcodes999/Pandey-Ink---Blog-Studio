import { ArrowUpRight, Feather, Sparkles, Wand2 } from "lucide-react";
import { useAppState } from "../../context/AppContext";
import { GENERATE_FORM_ID } from "../form/GenerateForm";
import { IDEA_CARDS } from "../../constants/visualOptions";
import RecentPosts from "./RecentPosts";

/** Idle first screen: a big composer bound to the same topic as the
 * sidebar form (submitting it submits that form, so every sidebar
 * setting applies), idea cards and recent posts. */
export default function Hero({ onOpenPost }) {
  const { topic, setTopic, setSidebarMode } = useAppState();

  function submit() {
    if (!topic.trim()) return;
    setSidebarMode("write");
    // The sidebar form owns every other setting -- let it build the payload.
    requestAnimationFrame(() => document.getElementById(GENERATE_FORM_ID)?.requestSubmit());
  }

  return (
    <div>
      <section className="bwa-hero" aria-labelledby="bwa-hero-title">
        <div className="bwa-eyebrow">
          <Feather aria-hidden="true" /> Research · Plan · Write · Illustrate
        </div>
        <h1 id="bwa-hero-title">
          What should we <em>write</em> today?
        </h1>
        <p className="bwa-hero-sub">
          Give PandeyInk a topic. It researches sources, drafts an outline, writes every section and illustrates the post,
          all on your own machine.
        </p>

        <form
          className="bwa-composer"
          onSubmit={(e) => {
            e.preventDefault();
            submit();
          }}
        >
          <label htmlFor="bwa-composer-input" className="bwa-sr-only">
            Blog topic
          </label>
          <textarea
            id="bwa-composer-input"
            rows={2}
            placeholder="A topic, a question, or a working title…"
            value={topic}
            onChange={(e) => setTopic(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && (e.metaKey || e.ctrlKey)) {
                e.preventDefault();
                submit();
              }
            }}
          />
          <button type="submit" className="bwa-btn bwa-btn-primary bwa-btn-lg" disabled={!topic.trim()}>
            <Wand2 aria-hidden="true" /> Generate
          </button>
        </form>
        <div className="bwa-composer-hint">
          <span>
            Format, length, tone and images are in the settings panel.
          </span>
          <span>
            <span className="bwa-kbd">Ctrl</span> + <span className="bwa-kbd">Enter</span> to generate
          </span>
        </div>
      </section>

      <div className="bwa-block-title">
        <h2>Need a spark?</h2>
        <span>Click one to use it as your topic</span>
      </div>
      <div className="bwa-idea-grid">
        {IDEA_CARDS.map(({ topic: idea, kind, icon: Icon }) => (
          <button type="button" key={idea} className="bwa-idea" onClick={() => setTopic(idea)}>
            <ArrowUpRight className="bwa-idea-arrow" aria-hidden="true" />
            <span className="bwa-idea-icon">
              <Icon aria-hidden="true" />
            </span>
            <span className="bwa-idea-kind">{kind}</span>
            <span className="bwa-idea-title">{idea}</span>
          </button>
        ))}
        <button type="button" className="bwa-idea" onClick={() => setSidebarMode("improve")}>
          <ArrowUpRight className="bwa-idea-arrow" aria-hidden="true" />
          <span className="bwa-idea-icon">
            <Sparkles aria-hidden="true" />
          </span>
          <span className="bwa-idea-kind">Already have a draft?</span>
          <span className="bwa-idea-title">Upload it and tell PandeyInk what to improve</span>
        </button>
      </div>

      <RecentPosts onOpen={onOpenPost} />
    </div>
  );
}
