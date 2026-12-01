import { BookOpen, ListChecks, Scale, Newspaper, Network, Wand2 } from "lucide-react";

/** Icon/description metadata layered over formOptions.js's value lists
 * (values must stay in sync with backend/config.py). */
export const STRUCTURE_CARDS = [
  { value: "", label: "Auto", desc: "Model picks the best fit", icon: Wand2 },
  { value: "explainer", label: "Explainer", desc: "What it is and why", icon: BookOpen },
  { value: "tutorial", label: "Tutorial", desc: "Step-by-step how-to", icon: ListChecks },
  { value: "comparison", label: "Comparison", desc: "X vs Y, side by side", icon: Scale },
  { value: "news_roundup", label: "News roundup", desc: "What is new lately", icon: Newspaper },
  { value: "system_design", label: "System design", desc: "Architecture deep-dive", icon: Network },
];

export const KIND_LABELS = Object.fromEntries(STRUCTURE_CARDS.map((c) => [c.value, c.label]));

// Tiny inline illustrations so each image style is recognisable at a glance.
const ThumbAuto = (
  <svg viewBox="0 0 160 90" aria-hidden="true">
    <rect width="160" height="90" fill="var(--bwa-surface)" />
    <path d="M80 22l5 13 13 5-13 5-5 13-5-13-13-5 13-5z" fill="var(--bwa-accent)" />
    <path d="M118 52l2.5 6 6 2.5-6 2.5-2.5 6-2.5-6-6-2.5 6-2.5z" fill="var(--bwa-accent)" opacity=".6" />
    <path d="M44 20l2 5 5 2-5 2-2 5-2-5-5-2 5-2z" fill="var(--bwa-accent)" opacity=".5" />
  </svg>
);
const ThumbDiagram = (
  <svg viewBox="0 0 160 90" aria-hidden="true">
    <rect width="160" height="90" fill="#F4F6FB" />
    <rect x="14" y="34" width="34" height="22" rx="4" fill="none" stroke="#3B4A8C" strokeWidth="2" />
    <rect x="63" y="14" width="34" height="22" rx="4" fill="none" stroke="#3B4A8C" strokeWidth="2" />
    <rect x="63" y="54" width="34" height="22" rx="4" fill="#3B4A8C" />
    <rect x="112" y="34" width="34" height="22" rx="4" fill="none" stroke="#C2410C" strokeWidth="2" />
    <path d="M48 45h8l7-20M48 45h8l7 20M97 25l15 18M97 65l15-18" stroke="#3B4A8C" strokeWidth="1.6" fill="none" />
  </svg>
);
const ThumbFlat = (
  <svg viewBox="0 0 160 90" aria-hidden="true">
    <rect width="160" height="90" fill="#FDE9D9" />
    <circle cx="122" cy="26" r="13" fill="#F59E0B" />
    <path d="M0 70l38-30 30 22 26-18 66 30v16H0z" fill="#E8794A" />
    <path d="M0 78l50-20 40 16 30-10 40 14v12H0z" fill="#23214A" />
  </svg>
);
const ThumbSketch = (
  <svg viewBox="0 0 160 90" aria-hidden="true">
    <rect width="160" height="90" fill="#FAFAF7" />
    <path d="M22 62c10-24 24-36 40-34s16 22 34 20 22-20 42-22" stroke="#2B2B2B" strokeWidth="2" fill="none" strokeLinecap="round" />
    <path d="M24 70h112" stroke="#2B2B2B" strokeWidth="1.5" strokeLinecap="round" />
    <circle cx="62" cy="28" r="5" fill="none" stroke="#2563EB" strokeWidth="2" />
    <path d="M100 40l10 8m0-8l-10 8" stroke="#C2410C" strokeWidth="2" strokeLinecap="round" />
  </svg>
);
const ThumbPhoto = (
  <svg viewBox="0 0 160 90" aria-hidden="true">
    <defs>
      <linearGradient id="bwa-ph-sky" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0" stopColor="#F6B48A" />
        <stop offset="1" stopColor="#7C5E8C" />
      </linearGradient>
    </defs>
    <rect width="160" height="90" fill="url(#bwa-ph-sky)" />
    <circle cx="104" cy="50" r="12" fill="#FFE0B8" opacity=".9" />
    <path d="M0 64l30-18 22 12 30-24 34 26 44-14v44H0z" fill="#3A2F4F" />
    <path d="M0 76l40-10 40 8 40-10 40 8v18H0z" fill="#1E1A2C" />
  </svg>
);

export const IMAGE_STYLE_CARDS = [
  { value: "", label: "Auto", thumb: ThumbAuto },
  { value: "diagram", label: "Diagram", thumb: ThumbDiagram },
  { value: "flat", label: "Flat illustration", thumb: ThumbFlat },
  { value: "sketch", label: "Whiteboard sketch", thumb: ThumbSketch },
  { value: "photorealistic", label: "Photorealistic", thumb: ThumbPhoto },
];

export const IDEA_CARDS = [
  { topic: "Jay Nepal", kind: "Explainer", icon: BookOpen },
  { topic: "How does human learn to speak?", kind: "Explainer", icon: BookOpen },
  { topic: "The Roman Empire", kind: "Deep-dive", icon: Network },
  { topic: "Vector databases vs. traditional search for RAG", kind: "Comparison", icon: Scale },
];

export const REVISE_SUGGESTIONS = [
  "Make the tone more casual",
  "Tighten the intro",
  "Add a strong conclusion",
  "Fix grammar and flow",
  "Make it beginner-friendly",
];
