// The Roamly compass, the drawing of public/favicon.svg in tokens so it follows the theme
export function BrandMark() {
  return (
    <svg width={20} height={20} viewBox="-22 -22 44 44" aria-hidden="true" className="shrink-0">
      <circle r="19" fill="none" strokeWidth="6" className="stroke-primary" />
      <path d="M0 -13L5 0H-5z" className="fill-brand" />
      <path d="M0 13L5 0H-5z" className="fill-primary" />
    </svg>
  );
}
