/** PandeyInk's mark: an ink drop with a pen-nib slit, on an ink-indigo
 * tile. Colors are fixed (brand), so it reads the same in both themes. */
export default function BrandMark({ className = "bwa-brand-mark" }) {
  return (
    <svg className={className} viewBox="0 0 32 32" aria-hidden="true">
      <rect width="32" height="32" rx="9" fill="#23214A" />
      <path d="M16 5c-3.2 4.3-6.5 8.6-6.5 12.5a6.5 6.5 0 0 0 13 0C22.5 13.6 19.2 9.3 16 5Z" fill="#E8794A" />
      <path d="M16 13v8.5" stroke="#23214A" strokeWidth="1.6" strokeLinecap="round" />
      <circle cx="16" cy="13" r="1.6" fill="#23214A" />
      <path d="M12.6 19.5a3.6 3.6 0 0 0 2 2.6" stroke="#FBEDE5" strokeOpacity="0.7" strokeWidth="1.2" strokeLinecap="round" fill="none" />
    </svg>
  );
}
