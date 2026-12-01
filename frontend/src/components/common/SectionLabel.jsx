/** Mirrors ui/components.py's section_label(). */
export default function SectionLabel({ children, icon: Icon }) {
  return (
    <div className="bwa-section-label">
      {Icon ? <Icon /> : null}
      {children}
    </div>
  );
}
