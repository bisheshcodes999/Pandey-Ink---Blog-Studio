import { PenLine, Sparkles } from "lucide-react";

/** "Write new | Improve draft" toggle at the top of the sidebar. */
export default function ModeSwitch({ mode, onChange }) {
  const tabs = [
    { value: "write", label: "Write new", icon: PenLine },
    { value: "improve", label: "Improve draft", icon: Sparkles },
  ];
  return (
    <div className="bwa-mode-switch" role="tablist" aria-label="What do you want to do?" data-mode={mode}>
      <span className="bwa-mode-thumb" aria-hidden="true" />
      {tabs.map(({ value, label, icon: Icon }) => (
        <button key={value} type="button" role="tab" aria-selected={mode === value} onClick={() => onChange(value)}>
          <Icon aria-hidden="true" />
          {label}
        </button>
      ))}
    </div>
  );
}
