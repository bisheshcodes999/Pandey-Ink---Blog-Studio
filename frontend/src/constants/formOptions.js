/**
 * Form option lists, ported verbatim from ui/sidebar.py's
 * _LENGTH_OPTIONS/_TONE_OPTIONS/etc dicts -- same labels, same
 * internal values sent to the API (which forwards them unchanged into
 * backend/config.py's LENGTH_PRESETS/AUDIENCE_OPTIONS/etc). Kept as
 * plain arrays here (not imported from Python) since this is a
 * separate runtime; if backend/config.py's option keys ever change,
 * this file needs a matching manual update, same as ui/sidebar.py's
 * own header comment already warns about for itself.
 */

export const LENGTH_OPTIONS = [
  { label: "Short (about 700 words)", value: "short" },
  { label: "Medium (about 1,400 words)", value: "medium" },
  { label: "Long (about 3,000 words)", value: "long" },
];

export const LENGTH_SUMMARY = {
  short: "about 700 words across 3-4 sections",
  medium: "about 1,400 words across 5-7 sections",
  long: "about 3,000 words across 7-9 sections",
};

// Word-count-only text, used when the user pins an exact section count
// (LENGTH_SUMMARY above mentions a section range that no longer applies then).
export const LENGTH_WORDS = {
  short: "about 700 words",
  medium: "about 1,400 words",
  long: "about 3,000 words",
};

// Section count: 0 = Auto (model picks within the length's range, see
// LENGTH_SUMMARY); 2-10 pins the exact number. Matches
// backend/config.py MIN_SECTIONS_CHOICE/MAX_SECTIONS_CHOICE.
export const SECTION_OPTIONS = [
  { label: "Auto", value: "0" },
  ...[2, 3, 4, 5, 6, 7, 8, 9, 10].map((n) => ({ label: `${n} sections`, value: String(n) })),
];

export const TONE_OPTIONS = [
  { label: "Auto (Model decides)", value: "" },
  { label: "Professional", value: "professional" },
  { label: "Casual / Conversational", value: "casual and conversational" },
  { label: "Funny / Witty", value: "funny and witty" },
  { label: "Beginner-Friendly", value: "beginner-friendly, simple language" },
  { label: "Technical / Expert", value: "technical and expert-level" },
];

export const LANGUAGE_OPTIONS = [
  { label: "English", value: "english" },
  { label: "Nepali (नेपाली)", value: "nepali" },
];

export const AUDIENCE_OPTIONS = [
  { label: "Auto (let the model decide)", value: "" },
  { label: "Complete beginners", value: "beginners" },
  { label: "Practitioners / engineers", value: "practitioners" },
  { label: "Executives / decision-makers", value: "executives" },
  { label: "Students", value: "students" },
];

export const STRUCTURE_OPTIONS = [
  { label: "Auto (let the model decide)", value: "" },
  { label: "Explainer", value: "explainer" },
  { label: "Tutorial / how-to", value: "tutorial" },
  { label: "Comparison (X vs Y)", value: "comparison" },
  { label: "News roundup", value: "news_roundup" },
  { label: "System design deep-dive", value: "system_design" },
];

export const CITATION_OPTIONS = [
  { label: "Auto (based on research)", value: "auto" },
  { label: "Always cite sources", value: "always" },
  { label: "Never cite sources", value: "never" },
];

export const IMAGE_STYLE_OPTIONS = [
  { label: "Auto (let the model decide)", value: "" },
  { label: "Technical diagram", value: "diagram" },
  { label: "Flat illustration", value: "flat" },
  { label: "Whiteboard sketch", value: "sketch" },
  { label: "Photorealistic", value: "photorealistic" },
];

export const EXAMPLE_TOPICS = ["Jay Nepal", "How does human learn to speak?", "The Roman Empire"];

export const NODE_LABELS = {
  router: "Route",
  research: "Research",
  orchestrator: "Plan",
  worker: "Write sections",
  reducer: "Finalize + images",
};

export const NODE_ORDER_HINT = ["router", "research", "orchestrator", "worker", "reducer"];
