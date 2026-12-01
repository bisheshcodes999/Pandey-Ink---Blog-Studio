import { useEffect, useLayoutEffect, useRef } from "react";
import { SlidersHorizontal, Wand2 } from "lucide-react";
import { useAppState } from "../../context/AppContext";
import { GENERATE_FORM_ID } from "../form/GenerateForm";
import { IDEA_CARDS } from "../../constants/visualOptions";
import RecentPosts from "./RecentPosts";

const COMPOSER_ID = "bwa-composer-input";
const PIPELINE = ["Research sources", "Outline the sections", "Draft each section", "Illustrate and polish"];

/** Grow the composer with its text, up to the CSS max-height. */
function useAutoGrow(ref, value) {
  useLayoutEffect(() => {
    const el = ref.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${el.scrollHeight}px`;
  }, [ref, value]);
}

function isTyping(target) {
  const tag = target?.tagName;
  return tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT" || target?.isContentEditable;
}

/** Idle first screen: a big composer bound to the same topic as the
 * sidebar form (submitting it submits that form, so every sidebar
 * setting applies), topic ideas and recent posts. */
export default function Hero({ onOpenPost }) {
  const { topic, setTopic, setSidebarMode, setDrawerOpen } = useAppState();
  const inputRef = useRef(null);
  useAutoGrow(inputRef, topic);

  // "/" anywhere on the page jumps to the composer.
  useEffect(() => {
    const onKey = (e) => {
      if (e.key !== "/" || e.ctrlKey || e.metaKey || e.altKey || isTyping(e.target)) return;
      e.preventDefault();
      inputRef.current?.focus();
    };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, []);

  function submit() {
    if (!topic.trim()) return;
    setSidebarMode("write");
    // The sidebar form owns every other setting -- let it build the payload.
    requestAnimationFrame(() => document.getElementById(GENERATE_FORM_ID)?.requestSubmit());
  }

  function pickIdea(idea) {
    setTopic(idea);
    const el = inputRef.current;
    if (!el) return;
    el.focus({ preventScroll: true });
    el.scrollIntoView({ behavior: "smooth", block: "nearest" });
    // Caret at the end once React has written the new value.
    setTimeout(() => el.setSelectionRange(idea.length, idea.length), 0);
  }

  /** Small screens: open the settings drawer. Wide screens: the panel is
   * already on the left, so point at it. */
  function showSettings(mode = "write") {
    setSidebarMode(mode);
    if (window.matchMedia("(max-width: 860px)").matches) {
      setDrawerOpen(true);
      return;
    }
    const panel = document.querySelector(".bwa-sidebar-panel");
    if (!panel) return;
    panel.classList.remove("bwa-flash");
    void panel.offsetWidth; // restart the animation
    panel.classList.add("bwa-flash");
  }

  return (
    <div>
      <section className="bwa-hero" aria-labelledby="bwa-hero-title">
        <h1 id="bwa-hero-title">What should we write today?</h1>
        <p className="bwa-hero-sub">
          Give PandeyInk a topic. It researches, outlines, writes and illustrates the post on your own machine, and saves it
          to My Blogs.
        </p>

        <form
          className="bwa-composer"
          onSubmit={(e) => {
            e.preventDefault();
            submit();
          }}
        >
          <label htmlFor={COMPOSER_ID} className="bwa-sr-only">
            Blog topic
          </label>
          <textarea
            id={COMPOSER_ID}
            ref={inputRef}
            rows={2}
            placeholder="A topic, a question, or a working title"
            value={topic}
            onChange={(e) => setTopic(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && (e.metaKey || e.ctrlKey)) {
                e.preventDefault();
                submit();
              }
            }}
          />
          <div className="bwa-composer-bar">
            <button type="button" className="bwa-composer-settings" onClick={() => showSettings()}>
              <SlidersHorizontal aria-hidden="true" /> Format, length and images
            </button>
            <span className="bwa-composer-keys" aria-hidden="true">
              <span className="bwa-kbd">Ctrl</span>
              <span className="bwa-kbd">Enter</span>
            </span>
            <button type="submit" className="bwa-btn bwa-btn-primary" disabled={!topic.trim()}>
              <Wand2 aria-hidden="true" /> Generate
            </button>
          </div>
        </form>

        <ol className="bwa-flow" aria-label="What happens when you generate">
          {PIPELINE.map((step) => (
            <li key={step}>{step}</li>
          ))}
        </ol>
      </section>

      <section className="bwa-ideas" aria-labelledby="bwa-ideas-title">
        <div className="bwa-block-title">
          <h2 id="bwa-ideas-title">Or start from an idea</h2>
          <span>Picking one fills in the topic. You can still edit it.</span>
        </div>
        <ul className="bwa-idea-list">
          {IDEA_CARDS.map(({ topic: idea, kind }) => (
            <li key={idea}>
              <button type="button" className="bwa-idea" onClick={() => pickIdea(idea)}>
                <span className="bwa-idea-title">{idea}</span>
                <span className="bwa-idea-kind">{kind}</span>
              </button>
            </li>
          ))}
          <li>
            <button type="button" className="bwa-idea" onClick={() => showSettings("improve")}>
              <span className="bwa-idea-title">Improve a draft you already have</span>
              <span className="bwa-idea-kind">Upload .md, .txt or .docx</span>
            </button>
          </li>
        </ul>
      </section>

      <RecentPosts onOpen={onOpenPost} />
    </div>
  );
}
