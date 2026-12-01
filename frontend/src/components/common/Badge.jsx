/** Small pill with an optional lucide icon; tone: accent | muted | success. */
export default function Badge({ children, tone = "accent", icon: Icon }) {
  return (
    <span className={`bwa-pill ${tone}`}>
      {Icon ? <Icon aria-hidden="true" /> : null}
      {children}
    </span>
  );
}
