import { useRef, useState } from "react";
import { FileText, Loader2, Sparkles, UploadCloud, X } from "lucide-react";
import FormSection from "./FormSection";
import { REVISE_SUGGESTIONS } from "../../constants/visualOptions";

const ACCEPT = [".md", ".txt", ".docx"];
const MAX_BYTES = 5 * 1024 * 1024;

function formatSize(bytes) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(0)} KB`;
  return `${(bytes / 1024 / 1024).toFixed(1)} MB`;
}

/** "Improve draft" mode: drop in your own .md/.txt/.docx draft and say
 * what to change. Mirrors ui/revise_panel.py, posting to /api/revise. */
export default function ReviseForm({ onRevise, disabled }) {
  const [file, setFile] = useState(null);
  const [instruction, setInstruction] = useState("");
  const [dragging, setDragging] = useState(false);
  const [fileError, setFileError] = useState("");
  const inputRef = useRef(null);

  function pick(candidate) {
    if (!candidate) return;
    const ok = ACCEPT.some((ext) => candidate.name.toLowerCase().endsWith(ext));
    if (!ok) {
      setFileError("Use a .md, .txt or .docx file.");
      return;
    }
    if (candidate.size > MAX_BYTES) {
      setFileError("That file is larger than 5 MB.");
      return;
    }
    setFileError("");
    setFile(candidate);
  }

  function onDrop(e) {
    e.preventDefault();
    setDragging(false);
    pick(e.dataTransfer.files?.[0]);
  }

  function handleSubmit(e) {
    e.preventDefault();
    if (!file || !instruction.trim() || disabled) return;
    onRevise(file, instruction.trim());
  }

  const ready = file && instruction.trim();

  return (
    <form className="bwa-form" onSubmit={handleSubmit}>
      <div className="bwa-form-scroll">
        <FormSection title="Your draft">
          {file ? (
            <div className="bwa-file-chip">
              <FileText aria-hidden="true" />
              <div style={{ minWidth: 0 }}>
                <div className="bwa-file-chip-name">{file.name}</div>
                <div className="bwa-file-chip-meta">{formatSize(file.size)}</div>
              </div>
              <button type="button" className="bwa-icon-btn" aria-label="Remove file" onClick={() => setFile(null)}>
                <X aria-hidden="true" />
              </button>
            </div>
          ) : (
            <div
              className={`bwa-dropzone ${dragging ? "dragging" : ""}`}
              role="button"
              tabIndex={0}
              aria-label="Upload a draft: drop a file here or press Enter to browse"
              onClick={() => inputRef.current?.click()}
              onKeyDown={(e) => {
                if (e.key === "Enter" || e.key === " ") {
                  e.preventDefault();
                  inputRef.current?.click();
                }
              }}
              onDragOver={(e) => {
                e.preventDefault();
                setDragging(true);
              }}
              onDragLeave={() => setDragging(false)}
              onDrop={onDrop}
            >
              <span className="bwa-dropzone-icon">
                <UploadCloud aria-hidden="true" />
              </span>
              <strong>Drop your draft here</strong>
              <span>or click to browse (.md, .txt or .docx)</span>
            </div>
          )}
          <input
            ref={inputRef}
            type="file"
            accept={ACCEPT.join(",")}
            hidden
            onChange={(e) => {
              pick(e.target.files?.[0]);
              e.target.value = "";
            }}
          />
          {fileError ? <p className="bwa-caption error">{fileError}</p> : null}
        </FormSection>

        <FormSection title="What should change?">
          <textarea
            className="bwa-textarea"
            aria-label="What should change?"
            placeholder="e.g. Make the tone more casual, add a conclusion, shorten the intro"
            value={instruction}
            onChange={(e) => setInstruction(e.target.value)}
          />
          <div className="bwa-example-row">
            {REVISE_SUGGESTIONS.map((s) => (
              <button
                type="button"
                key={s}
                className="bwa-chip"
                onClick={() => setInstruction((prev) => (prev.trim() ? `${prev.trim().replace(/\.$/, "")}. ${s}.` : `${s}.`))}
              >
                + {s}
              </button>
            ))}
          </div>
        </FormSection>
      </div>

      <div className="bwa-form-footer">
        <button type="submit" className="bwa-btn bwa-btn-primary bwa-btn-block bwa-btn-lg" disabled={disabled || !ready}>
          {disabled ? <Loader2 className="bwa-spin" aria-hidden="true" /> : <Sparkles aria-hidden="true" />}
          {disabled ? "Improving your draft..." : "Improve draft"}
        </button>
        {!ready && !disabled ? (
          <p className="bwa-caption">{file ? "Describe what you want changed." : "Upload a draft to continue."}</p>
        ) : null}
      </div>
    </form>
  );
}
