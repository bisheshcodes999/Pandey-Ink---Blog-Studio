import { Check } from "lucide-react";

/** Radio group rendered as selectable cards. options: [{ value, label,
 * desc?, icon?, thumb? }]. Arrow keys move between cards. */
export default function OptionCards({ value, onChange, options, ariaLabel }) {
  function onKeyDown(e, idx) {
    const delta = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key];
    if (!delta) return;
    e.preventDefault();
    const nextIdx = (idx + delta + options.length) % options.length;
    onChange(options[nextIdx].value);
    e.currentTarget.parentElement.children[nextIdx]?.focus();
  }

  return (
    <div className="bwa-option-grid" role="radiogroup" aria-label={ariaLabel}>
      {options.map((o, idx) => {
        const Icon = o.icon;
        const checked = value === o.value;
        return (
          <button
            type="button"
            key={o.value || "auto"}
            role="radio"
            aria-checked={checked}
            tabIndex={checked ? 0 : -1}
            className="bwa-option"
            onClick={() => onChange(o.value)}
            onKeyDown={(e) => onKeyDown(e, idx)}
          >
            <Check className="bwa-option-check" aria-hidden="true" />
            {o.thumb ? <span className="bwa-option-thumb">{o.thumb}</span> : null}
            {Icon ? (
              <span className="bwa-option-icon">
                <Icon aria-hidden="true" />
              </span>
            ) : null}
            <span>
              <span className="bwa-option-label" style={{ display: "block" }}>{o.label}</span>
              {o.desc ? <span className="bwa-option-desc" style={{ display: "block" }}>{o.desc}</span> : null}
            </span>
          </button>
        );
      })}
    </div>
  );
}
