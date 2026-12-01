/** Mirrors ui/components.py's empty_state(). */
export default function EmptyState({ title, description, icon: Icon, small = false }) {
  return (
    <div className={`bwa-empty ${small ? "small" : ""}`}>
      {Icon ? (
        <div className="bwa-empty-icon">
          <Icon />
        </div>
      ) : null}
      <div className="bwa-empty-title">{title}</div>
      {description ? <div className="bwa-empty-desc">{description}</div> : null}
    </div>
  );
}
