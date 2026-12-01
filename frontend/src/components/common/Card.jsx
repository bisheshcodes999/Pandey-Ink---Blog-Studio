/** Titled card container; `aside` renders right-aligned in the title row. */
export default function Card({ title, icon: Icon, aside, flat = false, className = "", children }) {
  return (
    <div className={`${flat ? "bwa-card-flat" : "bwa-card"} ${className}`}>
      {title ? (
        <div className="bwa-card-title">
          {Icon ? <Icon aria-hidden="true" /> : null}
          {title}
          {aside ? <span className="bwa-card-aside">{aside}</span> : null}
        </div>
      ) : null}
      {children}
    </div>
  );
}
