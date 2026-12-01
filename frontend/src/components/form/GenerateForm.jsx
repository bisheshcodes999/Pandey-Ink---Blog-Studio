import { useState } from "react";
import { Loader2, Wand2 } from "lucide-react";
import FormSection from "./FormSection";
import Segmented from "./Segmented";
import OptionCards from "./OptionCards";
import { useAppState } from "../../context/AppContext";
import {
  LENGTH_SUMMARY,
  LENGTH_WORDS,
  SECTION_OPTIONS,
  TONE_OPTIONS,
  AUDIENCE_OPTIONS,
  CITATION_OPTIONS,
  EXAMPLE_TOPICS,
} from "../../constants/formOptions";
import { STRUCTURE_CARDS, IMAGE_STYLE_CARDS } from "../../constants/visualOptions";

export const GENERATE_FORM_ID = "bwa-generate-form";

const LENGTH_SEGMENTS = [
  { label: "Short", value: "short" },
  { label: "Medium", value: "medium" },
  { label: "Long", value: "long" },
];
const LANGUAGE_SEGMENTS = [
  { label: "English", value: "english" },
  { label: "नेपाली", value: "nepali" },
];

function Select({ id, label, value, onChange, options }) {
  return (
    <div className="bwa-field">
      <label className="bwa-label" htmlFor={id}>
        {label}
      </label>
      <select id={id} className="bwa-select" value={value} onChange={(e) => onChange(e.target.value)}>
        {options.map((o) => (
          <option key={o.value} value={o.value}>
            {o.label}
          </option>
        ))}
      </select>
    </div>
  );
}

/**
 * Sidebar form for the one-shot "Generate blog" run. Same fields,
 * defaults and request payload as api/schemas.py GenerateRequest. The
 * topic lives in app context so the hero composer on the main page
 * edits the same value and submits this form (via GENERATE_FORM_ID).
 */
export default function GenerateForm({ onGenerate, disabled }) {
  const { topic, setTopic } = useAppState();
  const [length, setLength] = useState("medium");
  const [sections, setSections] = useState("0"); // "0" = auto
  const [tone, setTone] = useState("");
  const [language, setLanguage] = useState("english");
  const [audience, setAudience] = useState("");
  const [blogKind, setBlogKind] = useState("");
  const [citationMode, setCitationMode] = useState("auto");
  const [includeImages, setIncludeImages] = useState(true);
  const [imageStyle, setImageStyle] = useState("");
  const [asOf, setAsOf] = useState(() => new Date().toISOString().slice(0, 10));

  function handleSubmit(e) {
    e.preventDefault();
    if (!topic.trim() || disabled) return;
    onGenerate({
      topic: topic.trim(),
      length,
      sections: Number(sections),
      tone,
      language,
      audience,
      blog_kind: blogKind,
      citation_mode: citationMode,
      include_images: includeImages,
      image_style: includeImages ? imageStyle : "",
      as_of: asOf,
    });
  }

  return (
    <form id={GENERATE_FORM_ID} className="bwa-form" onSubmit={handleSubmit}>
      <div className="bwa-form-scroll">
        <FormSection title="Topic">
          <textarea
            id="gf-topic"
            className="bwa-textarea"
            aria-label="Topic"
            aria-describedby="gf-topic-help"
            placeholder="e.g. Vector databases for retrieval-augmented generation"
            value={topic}
            onChange={(e) => setTopic(e.target.value)}
          />
          <p id="gf-topic-help" className="bwa-caption">
            A specific topic gives a tighter outline than a single keyword.
          </p>
          <div className="bwa-example-row">
            <span className="bwa-example-label">Try:</span>
            {EXAMPLE_TOPICS.map((example) => (
              <button type="button" key={example} className="bwa-chip" onClick={() => setTopic(example)}>
                {example}
              </button>
            ))}
          </div>
        </FormSection>

        <FormSection title="Format">
          <OptionCards value={blogKind} onChange={setBlogKind} options={STRUCTURE_CARDS} ariaLabel="Post format" />
        </FormSection>

        <FormSection title="Basics">
          <div className="bwa-field">
            <span className="bwa-label">Length</span>
            <Segmented value={length} onChange={setLength} options={LENGTH_SEGMENTS} ariaLabel="Length" />
            <p className="bwa-caption">{sections === "0" ? LENGTH_SUMMARY[length] : LENGTH_WORDS[length]}</p>
          </div>
          <div className="bwa-field">
            <label className="bwa-label" htmlFor="gf-sections">
              Sections
            </label>
            <select id="gf-sections" className="bwa-select" value={sections} onChange={(e) => setSections(e.target.value)}>
              {SECTION_OPTIONS.map((o) => (
                <option key={o.value} value={o.value}>
                  {o.label}
                </option>
              ))}
            </select>
            <p className="bwa-caption">
              {sections === "0"
                ? "Auto lets the model choose within the range for this length."
                : `The outline will have exactly ${sections} sections.`}
            </p>
          </div>
          <div className="bwa-field">
            <span className="bwa-label">Language</span>
            <Segmented value={language} onChange={setLanguage} options={LANGUAGE_SEGMENTS} ariaLabel="Language" />
          </div>
          <Select id="gf-tone" label="Tone" value={tone} onChange={setTone} options={TONE_OPTIONS} />
        </FormSection>

        <FormSection title="Images" collapsible defaultOpen>
          <label className="bwa-switch-row" htmlFor="gf-images">
            <span>Include images</span>
            <input
              id="gf-images"
              type="checkbox"
              className="bwa-switch"
              checked={includeImages}
              onChange={(e) => setIncludeImages(e.target.checked)}
            />
          </label>
          {includeImages ? (
            <OptionCards value={imageStyle} onChange={setImageStyle} options={IMAGE_STYLE_CARDS} ariaLabel="Image style" />
          ) : (
            <p className="bwa-caption">This post will skip illustrations.</p>
          )}
        </FormSection>

        <FormSection title="Audience & sources" hint="Optional" collapsible defaultOpen={false}>
          <Select id="gf-audience" label="Audience" value={audience} onChange={setAudience} options={AUDIENCE_OPTIONS} />
          <Select id="gf-citations" label="Citations" value={citationMode} onChange={setCitationMode} options={CITATION_OPTIONS} />
          <div className="bwa-field">
            <label className="bwa-label" htmlFor="gf-as-of">
              Facts as of
            </label>
            <input id="gf-as-of" type="date" className="bwa-input" value={asOf} onChange={(e) => setAsOf(e.target.value)} />
            <p className="bwa-caption">For time-sensitive topics.</p>
          </div>
        </FormSection>
      </div>

      <div className="bwa-form-footer">
        <button type="submit" className="bwa-btn bwa-btn-primary bwa-btn-block bwa-btn-lg" disabled={disabled || !topic.trim()}>
          {disabled ? <Loader2 className="bwa-spin" aria-hidden="true" /> : <Wand2 aria-hidden="true" />}
          {disabled ? "Writing your post..." : "Generate blog"}
        </button>
        {!topic.trim() && !disabled ? <p className="bwa-caption">Enter a topic to continue.</p> : null}
      </div>
    </form>
  );
}
