import { useEffect, useRef, useState } from "react";
import { Sparkles, Timer, X } from "lucide-react";
import TopBar from "../components/layout/TopBar";
import ModeSwitch from "../components/form/ModeSwitch";
import GenerateForm from "../components/form/GenerateForm";
import ReviseForm from "../components/form/ReviseForm";
import Hero from "../components/home/Hero";
import PipelineProgress from "../components/progress/PipelineProgress";
import SourcesPanel from "../components/progress/SourcesPanel";
import LiveDraftPreview from "../components/progress/LiveDraftPreview";
import ArticleSkeleton from "../components/progress/ArticleSkeleton";
import ArticleView from "../components/article/ArticleView";
import Card from "../components/common/Card";
import { useAppState } from "../context/AppContext";
import { useToast } from "../context/ToastContext";
import { startGenerate, streamGenerateEvents } from "../api/generate";
import { reviseDraft } from "../api/library";
import useOpenBlog from "../hooks/useOpenBlog";

function apiError(err, fallback) {
  return err?.response?.data?.detail || err?.message || fallback;
}

/** Ticking "1m 12s" since the run started. */
function useElapsed(startedAt, running) {
  const [now, setNow] = useState(Date.now());
  useEffect(() => {
    if (!running) return undefined;
    const t = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(t);
  }, [running]);
  if (!startedAt) return "0s";
  const s = Math.max(0, Math.floor((now - startedAt) / 1000));
  return s < 60 ? `${s}s` : `${Math.floor(s / 60)}m ${String(s % 60).padStart(2, "0")}s`;
}

export default function HomePage() {
  const app = useAppState();
  const {
    jobId, runStatus, runKind, runStartedAt, setSteps, steps, liveDraft, setLiveDraft,
    liveSources, setLiveSources, livePlan, setLivePlan, result, setResult, timingSummary,
    setTimingSummary, setRunError, resetForNewRun, setRunStatus, showResult, topic,
    sidebarMode, setSidebarMode, drawerOpen, setDrawerOpen,
  } = app;
  const toast = useToast();
  const handleOpenPost = useOpenBlog();
  const controllerRef = useRef(null);
  const isRunning = runStatus === "running";
  const elapsed = useElapsed(runStartedAt, isRunning);

  useEffect(() => () => controllerRef.current?.abort(), []);

  // Close the mobile drawer on Escape; lock page scroll while it's open.
  useEffect(() => {
    if (!drawerOpen) return undefined;
    const onKey = (e) => e.key === "Escape" && setDrawerOpen(false);
    document.addEventListener("keydown", onKey);
    const prev = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => {
      document.removeEventListener("keydown", onKey);
      document.body.style.overflow = prev;
    };
  }, [drawerOpen, setDrawerOpen]);

  function fail(title, message) {
    setRunError(message);
    setRunStatus("error");
    toast({ tone: "error", title, body: message });
  }

  async function handleGenerate(payload) {
    controllerRef.current?.abort();
    setDrawerOpen(false);
    window.scrollTo({ top: 0, behavior: "smooth" });
    try {
      const newJobId = await startGenerate(payload);
      resetForNewRun(newJobId, "generate");

      controllerRef.current = streamGenerateEvents(
        newJobId,
        (event) => {
          switch (event.type) {
            case "tick":
              setSteps({ order: event.order, timings: event.timings });
              break;
            case "sources":
              setLiveSources(event.evidence || []);
              break;
            case "plan":
              setLivePlan(event.plan);
              break;
            case "token":
              setLiveDraft((prev) => ({ ...prev, [event.task_id]: (prev[event.task_id] || "") + event.delta }));
              break;
            case "done":
              setResult(event.result);
              setTimingSummary(event.timing_summary);
              setRunStatus("done");
              toast({
                tone: "success",
                title: "Your post is ready",
                body: event.blog_id
                  ? `${event.result?.plan?.blog_title || "Your post"} is saved to My Blogs.`
                  : event.result?.plan?.blog_title,
              });
              break;
            case "error":
              fail("Generation failed", event.message);
              break;
            default:
              break; // "step" carries nothing the UI needs beyond "tick"
          }
        },
        { onOpenError: (err) => fail("Lost connection", `Lost connection to the server: ${err.message}`) }
      );
    } catch (err) {
      fail("Couldn't start the run", apiError(err, "Couldn't start the run."));
    }
  }

  async function handleRevise(file, instruction) {
    controllerRef.current?.abort();
    setDrawerOpen(false);
    resetForNewRun(null, "revise");
    try {
      const data = await reviseDraft(file, instruction);
      showResult(data.job_id, data.result, null, "revise");
      toast({
        tone: "success",
        title: "Draft improved",
        body: data.blog_id ? "Saved to My Blogs." : `Saved as ${data.filename}`,
      });
    } catch (err) {
      fail("Couldn't improve the draft", apiError(err, "The revise request failed."));
    }
  }

  const hasResult = runStatus === "done" && result;
  const researching = isRunning && !steps.order.includes("research") && !steps.order.includes("orchestrator");
  const showSources = liveSources.length > 0 || researching;

  return (
    <div className="bwa-app">
      <a className="bwa-skip" href="#main">
        Skip to main content
      </a>
      <TopBar studio />

      <div className="bwa-body">
        <div className={`bwa-scrim ${drawerOpen ? "open" : ""}`} onClick={() => setDrawerOpen(false)} aria-hidden="true" />
        <aside className={`bwa-sidebar-panel ${drawerOpen ? "open" : ""}`} aria-label="Post settings">
          <div className="bwa-drawer-head">
            <strong>Post settings</strong>
            <button type="button" className="bwa-icon-btn" aria-label="Close settings" onClick={() => setDrawerOpen(false)}>
              <X aria-hidden="true" />
            </button>
          </div>
          <ModeSwitch mode={sidebarMode} onChange={setSidebarMode} />
          {/* Both stay mounted so switching tabs never loses what you typed. */}
          <div hidden={sidebarMode !== "write"} style={{ display: sidebarMode === "write" ? "contents" : "none" }}>
            <GenerateForm onGenerate={handleGenerate} disabled={isRunning} />
          </div>
          <div hidden={sidebarMode !== "improve"} style={{ display: sidebarMode === "improve" ? "contents" : "none" }}>
            <ReviseForm onRevise={handleRevise} disabled={isRunning} />
          </div>
        </aside>

        <main id="main" className="bwa-main-panel">
          <div className="bwa-main-inner">
            {isRunning && runKind === "generate" ? (
              <div role="status" aria-live="polite" aria-busy="true">
                <div className="bwa-run-head">
                  <div>
                    <div className="bwa-eyebrow" style={{ marginBottom: 0 }}>
                      <span className="bwa-live-dot" aria-hidden="true" /> Writing your post
                    </div>
                    <h1>{livePlan?.blog_title || topic || "Your new post"}</h1>
                  </div>
                  <span className="bwa-run-timer">
                    <Timer aria-hidden="true" /> {elapsed}
                  </span>
                </div>
                <Card>
                  <PipelineProgress order={steps.order} timings={steps.timings} stillRunning />
                </Card>
                <div className="bwa-run-grid" style={showSources ? undefined : { gridTemplateColumns: "minmax(0, 1fr)" }}>
                  <LiveDraftPreview plan={livePlan} liveDraft={liveDraft} stillRunning />
                  {showSources ? <SourcesPanel sources={liveSources} researching={researching} /> : null}
                </div>
              </div>
            ) : null}

            {isRunning && runKind === "revise" ? (
              <div className="bwa-main-narrow" role="status" aria-live="polite" aria-busy="true">
                <div className="bwa-run-head">
                  <div>
                    <div className="bwa-eyebrow" style={{ marginBottom: 0 }}>
                      <span className="bwa-live-dot" aria-hidden="true" /> Improving your draft
                    </div>
                    <h1>Reading, rethinking, rewriting…</h1>
                  </div>
                  <span className="bwa-run-timer">
                    <Timer aria-hidden="true" /> {elapsed}
                  </span>
                </div>
                <Card title="Revised draft" icon={Sparkles}>
                  <ArticleSkeleton withImage={false} />
                </Card>
              </div>
            ) : null}

            {hasResult ? (
              <ArticleView result={result} timingSummary={timingSummary} jobId={jobId} runKind={runKind} steps={steps} />
            ) : null}

            {!isRunning && !hasResult ? <Hero onOpenPost={handleOpenPost} /> : null}
          </div>
        </main>
      </div>
    </div>
  );
}
