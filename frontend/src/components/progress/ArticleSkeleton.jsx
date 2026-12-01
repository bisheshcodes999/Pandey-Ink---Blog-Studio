/** Shimmering placeholder in the shape of an article. */
export default function ArticleSkeleton({ withImage = true }) {
  const widths = ["96%", "88%", "92%", "70%"];
  return (
    <div className="bwa-skeleton-doc" aria-hidden="true">
      <div className="bwa-skeleton bwa-skeleton-title" />
      {withImage ? <div className="bwa-skeleton bwa-skeleton-img" /> : null}
      {widths.map((w, i) => (
        <div key={i} className="bwa-skeleton bwa-skeleton-line" style={{ width: w }} />
      ))}
      <div className="bwa-skeleton bwa-skeleton-line" style={{ width: "40%", height: 18, marginTop: 10 }} />
      {widths.slice(0, 3).map((w, i) => (
        <div key={`b${i}`} className="bwa-skeleton bwa-skeleton-line" style={{ width: w }} />
      ))}
    </div>
  );
}
