import { createContext, useCallback, useContext, useMemo, useState } from "react";

/**
 * Replaces bwa_frontend.py's st.session_state: the current run's status
 * and live progress (steps, streamed sources/plan/draft), the finished
 * result, plus a few UI bits shared across the sidebar, hero and
 * results view (topic text, sidebar mode, mobile drawer).
 */
const AppContext = createContext(null);

const EMPTY_STEPS = { order: [], timings: {} };

export function AppProvider({ children }) {
  const [jobId, setJobId] = useState(null);
  const [runStatus, setRunStatus] = useState("idle"); // idle | running | done | error
  const [runKind, setRunKind] = useState("generate"); // generate | revise
  const [runStartedAt, setRunStartedAt] = useState(null);
  const [steps, setSteps] = useState(EMPTY_STEPS);
  const [liveDraft, setLiveDraft] = useState({}); // { [task_id]: string }
  const [liveSources, setLiveSources] = useState([]);
  const [livePlan, setLivePlan] = useState(null);
  const [result, setResult] = useState(null); // serialize_final_state() shape from the API
  const [timingSummary, setTimingSummary] = useState(null);
  const [runError, setRunError] = useState(null);

  const [topic, setTopic] = useState("");
  const [sidebarMode, setSidebarMode] = useState("write"); // write | improve
  const [drawerOpen, setDrawerOpen] = useState(false);

  const resetForNewRun = useCallback((newJobId, kind = "generate") => {
    setJobId(newJobId);
    setRunKind(kind);
    setRunStatus("running");
    setRunStartedAt(Date.now());
    setSteps(EMPTY_STEPS);
    setLiveDraft({});
    setLiveSources([]);
    setLivePlan(null);
    setRunError(null);
  }, []);

  const showResult = useCallback((newJobId, newResult, newTiming = null, kind = null) => {
    setJobId(newJobId);
    if (kind) setRunKind(kind);
    setResult(newResult);
    setTimingSummary(newTiming);
    setRunStatus("done");
    setRunError(null);
  }, []);

  const clearResults = useCallback(() => {
    setJobId(null);
    setRunStatus("idle");
    setSteps(EMPTY_STEPS);
    setLiveDraft({});
    setLiveSources([]);
    setLivePlan(null);
    setResult(null);
    setTimingSummary(null);
    setRunError(null);
  }, []);

  const value = useMemo(
    () => ({
      jobId,
      runStatus,
      setRunStatus,
      runKind,
      runStartedAt,
      steps,
      setSteps,
      liveDraft,
      setLiveDraft,
      liveSources,
      setLiveSources,
      livePlan,
      setLivePlan,
      result,
      setResult,
      timingSummary,
      setTimingSummary,
      runError,
      setRunError,
      topic,
      setTopic,
      sidebarMode,
      setSidebarMode,
      drawerOpen,
      setDrawerOpen,
      resetForNewRun,
      showResult,
      clearResults,
    }),
    [
      jobId, runStatus, runKind, runStartedAt, steps, liveDraft, liveSources, livePlan,
      result, timingSummary, runError, topic, sidebarMode, drawerOpen,
      resetForNewRun, showResult, clearResults,
    ]
  );

  return <AppContext.Provider value={value}>{children}</AppContext.Provider>;
}

export function useAppState() {
  const ctx = useContext(AppContext);
  if (!ctx) throw new Error("useAppState must be used inside <AppProvider>");
  return ctx;
}
