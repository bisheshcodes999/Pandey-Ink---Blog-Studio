import { ChevronDown } from "lucide-react";

/** One titled group in the sidebar. `collapsible` groups use a native
 * <details> element (keyboard accessible, no extra state) and start
 * closed unless `defaultOpen`; plain groups are always visible. */
export default function FormSection({
  title,
  hint,
  collapsible = false,
  defaultOpen = true,
  children,
}) {
  if (collapsible) {
    return (
      <details className="bwa-section" open={defaultOpen}>
        <summary className="bwa-section-head">
          <span className="bwa-section-title">{title}</span>
          {hint ? <span className="bwa-section-hint">{hint}</span> : null}
          <ChevronDown className="bwa-section-chevron" />
        </summary>
        <div className="bwa-section-body">{children}</div>
      </details>
    );
  }
  return (
    <section className="bwa-section">
      <div className="bwa-section-head static">
        <span className="bwa-section-title">{title}</span>
        {hint ? <span className="bwa-section-hint">{hint}</span> : null}
      </div>
      <div className="bwa-section-body">{children}</div>
    </section>
  );
}
