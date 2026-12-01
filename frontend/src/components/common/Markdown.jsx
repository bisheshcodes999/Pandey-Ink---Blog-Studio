import { useMemo } from "react";
import { marked } from "marked";
import DOMPurify from "dompurify";

marked.setOptions({ gfm: true, breaks: false });

/** Renders streamed (possibly half-finished) model Markdown safely. */
export default function Markdown({ text, className = "bwa-live-md", caret = false }) {
  const html = useMemo(() => DOMPurify.sanitize(marked.parse(text || "")), [text]);
  return (
    <div className={className}>
      {/* eslint-disable-next-line react/no-danger */}
      <div dangerouslySetInnerHTML={{ __html: html }} />
      {caret ? <span className="bwa-caret" aria-hidden="true" /> : null}
    </div>
  );
}
