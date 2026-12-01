/** PandeyInk's mark: a drop of royal-blue ink with a pen-nib slit, on
 * white with a fine ink keyline. Colors are fixed (brand), so it reads
 * the same in both themes. */
export default function BrandMark({ className = "bwa-brand-mark" }) {
  return (
    <svg className={className} viewBox="0 0 32 32" aria-hidden="true">
      <rect x="0.75" y="0.75" width="30.5" height="30.5" rx="7.25" fill="#FFFFFF" stroke="#2B3FA8" strokeWidth="1.5" />
      <path d="M16 6c-3 4-6 8-6 11.6a6 6 0 0 0 12 0C22 14 19 10 16 6Z" fill="#2B3FA8" />
      <path d="M16 13.4v7.4" stroke="#FFFFFF" strokeWidth="1.5" strokeLinecap="round" />
      <circle cx="16" cy="13.2" r="1.5" fill="#FFFFFF" />
    </svg>
  );
}
