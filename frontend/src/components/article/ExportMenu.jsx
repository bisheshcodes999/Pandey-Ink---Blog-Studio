import { useEffect, useRef, useState } from "react";
import { ChevronDown, ClipboardCopy, Code2, Download, FileArchive, FileText, FileType2 } from "lucide-react";
import { downloadUrl } from "../../api/generate";
import { useToast } from "../../context/ToastContext";

async function copyText(text) {
  if (navigator.clipboard?.writeText) {
    await navigator.clipboard.writeText(text);
    return;
  }
  // Fallback for non-secure contexts.
  const ta = document.createElement("textarea");
  ta.value = text;
  ta.style.position = "fixed";
  ta.style.opacity = "0";
  document.body.appendChild(ta);
  ta.select();
  document.execCommand("copy");
  ta.remove();
}

/** One "Export" button with a popover: copy Markdown / HTML, and the
 * three server-side downloads (api/routes_downloads.py). */
export default function ExportMenu({ jobId, markdown, html }) {
  const [open, setOpen] = useState(false);
  const rootRef = useRef(null);
  const toast = useToast();

  useEffect(() => {
    if (!open) return undefined;
    function onDoc(e) {
      if (!rootRef.current?.contains(e.target)) setOpen(false);
    }
    function onKey(e) {
      if (e.key === "Escape") setOpen(false);
    }
    document.addEventListener("mousedown", onDoc);
    document.addEventListener("keydown", onKey);
    rootRef.current?.querySelector(".bwa-menu-item")?.focus();
    return () => {
      document.removeEventListener("mousedown", onDoc);
      document.removeEventListener("keydown", onKey);
    };
  }, [open]);

  async function copy(kind) {
    try {
      await copyText(kind === "markdown" ? markdown : html);
      toast({ tone: "success", title: kind === "markdown" ? "Markdown copied" : "HTML copied", body: "Paste it into your CMS or editor." });
    } catch {
      toast({ tone: "error", title: "Couldn't copy", body: "Your browser blocked clipboard access.", duration: 4000 });
    }
    setOpen(false);
  }

  return (
    <div className="bwa-menu" ref={rootRef}>
      <button
        type="button"
        className="bwa-btn bwa-btn-primary"
        aria-haspopup="menu"
        aria-expanded={open}
        onClick={() => setOpen((o) => !o)}
      >
        <Download aria-hidden="true" /> Export <ChevronDown aria-hidden="true" />
      </button>
      {open ? (
        <div className="bwa-menu-pop" role="menu" aria-label="Export this post">
          <div className="bwa-menu-label">Copy</div>
          <button type="button" role="menuitem" className="bwa-menu-item" onClick={() => copy("markdown")}>
            <ClipboardCopy aria-hidden="true" /> Copy Markdown
          </button>
          <button type="button" role="menuitem" className="bwa-menu-item" onClick={() => copy("html")}>
            <Code2 aria-hidden="true" /> Copy HTML
          </button>
          <div className="bwa-menu-sep" />
          <div className="bwa-menu-label">Download</div>
          <a role="menuitem" className="bwa-menu-item" href={downloadUrl(jobId, "markdown")} onClick={() => setOpen(false)}>
            <FileText aria-hidden="true" /> Markdown <small>.md</small>
          </a>
          <a role="menuitem" className="bwa-menu-item" href={downloadUrl(jobId, "docx")} onClick={() => setOpen(false)}>
            <FileType2 aria-hidden="true" /> Word document <small>.docx</small>
          </a>
          <a role="menuitem" className="bwa-menu-item" href={downloadUrl(jobId, "bundle")} onClick={() => setOpen(false)}>
            <FileArchive aria-hidden="true" /> Bundle with images <small>.zip</small>
          </a>
        </div>
      ) : null}
    </div>
  );
}
