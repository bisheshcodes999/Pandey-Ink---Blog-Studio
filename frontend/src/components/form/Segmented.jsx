/** Compact segmented control for short, mutually exclusive choices
 * (Length, Language). Replaces a dropdown where there are only 2-3
 * options so everything is visible at a glance. */
export default function Segmented({ value, onChange, options, ariaLabel }) {
  return (
    <div className="bwa-segmented" role="radiogroup" aria-label={ariaLabel}>
      {options.map((o) => (
        <button
          type="button"
          key={o.value}
          role="radio"
          aria-checked={value === o.value}
          className={`bwa-segment ${value === o.value ? "active" : ""}`}
          onClick={() => onChange(o.value)}
        >
          {o.label}
        </button>
      ))}
    </div>
  );
}
