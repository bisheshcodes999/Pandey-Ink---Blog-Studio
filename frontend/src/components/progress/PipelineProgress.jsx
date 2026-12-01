import { Check, Compass, ListTree, Minus, PenLine, Route, Search, Sparkles } from "lucide-react";
import { NODE_LABELS, NODE_ORDER_HINT } from "../../constants/formOptions";

const NODE_META = {
  router: { icon: Route, desc: "Decide if research is needed" },
  research: { icon: Search, desc: "Gather and rank sources" },
  orchestrator: { icon: ListTree, desc: "Outline the sections" },
  worker: { icon: PenLine, desc: "Draft every section" },
  reducer: { icon: Sparkles, desc: "Merge, polish, illustrate" },
};

/**
 * Horizontal stepper over the pipeline's LangGraph nodes. Every node in
 * NODE_ORDER_HINT renders as pending / active / done, plus any extra
 * node that shows up in `order`. `stillRunning=false` (finished or
 * errored run) marks anything never reached as skipped.
 */
export default function PipelineProgress({ order, timings, stillRunning }) {
  const extra = order.filter((n) => !NODE_ORDER_HINT.includes(n));
  const allNodes = [...NODE_ORDER_HINT, ...extra];
  const lastSeen = order[order.length - 1];
  // The node *after* the last completed one is what's running now.
  const lastIdx = allNodes.indexOf(lastSeen);
  const activeNode = stillRunning ? allNodes.find((n, i) => i > lastIdx && !order.includes(n)) : null;

  return (
    <ol className="bwa-stepper" style={{ "--steps": allNodes.length }} aria-label="Pipeline progress">
      {allNodes.map((node, idx) => {
        const seen = order.includes(node);
        const info = timings[node];
        let state = "pending";
        if (seen) state = "done";
        else if (node === activeNode) state = "active";
        // Passed over (e.g. research when the router says it isn't needed).
        else if (!stillRunning || idx < lastIdx) state = "skipped";

        const meta = NODE_META[node] || { icon: Compass, desc: "" };
        const Icon = state === "done" ? Check : state === "skipped" ? Minus : meta.icon;
        const label = NODE_LABELS[node] || node;

        return (
          <li key={node} className={`bwa-stepper-step ${state}`} aria-current={state === "active" ? "step" : undefined}>
            <span className="bwa-stepper-dot">
              <Icon aria-hidden="true" />
            </span>
            <span className="bwa-stepper-label">
              {label}
              <span className="bwa-sr-only">{` (${state})`}</span>
            </span>
            {meta.desc ? <span className="bwa-stepper-desc">{meta.desc}</span> : null}
            <span className="bwa-stepper-time">{info ? `${info.total.toFixed(1)}s` : state === "active" ? "working…" : ""}</span>
          </li>
        );
      })}
    </ol>
  );
}
