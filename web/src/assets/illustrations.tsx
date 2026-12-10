import type { SVGProps } from "react";

/** Friendly farmer in a straw hat. */
export const FarmerAvatar = (p: SVGProps<SVGSVGElement>) => (
  <svg viewBox="0 0 64 64" width="56" height="56" aria-hidden="true" {...p}>
    <circle cx="32" cy="32" r="32" fill="#dcfce7" />
    <path d="M12 64c1-11 9-17 20-17s19 6 20 17z" fill="#166534" />
    <path d="M27 47l5 7 5-7" fill="#f0fdf4" />
    <rect x="28" y="40" width="8" height="8" rx="3" fill="#7a4a26" />
    <ellipse cx="32" cy="32" rx="11" ry="12" fill="#8d5524" />
    <circle cx="21.5" cy="33" r="2.5" fill="#7a4a26" />
    <circle cx="42.5" cy="33" r="2.5" fill="#7a4a26" />
    <path d="M27 31.5q1.5-1.5 3 0M34 31.5q1.5-1.5 3 0" stroke="#2b1a0e" strokeWidth="1.6" fill="none" strokeLinecap="round" />
    <path d="M27.5 37.5q4.5 4 9 0" stroke="#2b1a0e" strokeWidth="1.6" fill="none" strokeLinecap="round" />
    <circle cx="25.5" cy="35.5" r="1.6" fill="#c0703f" opacity=".6" />
    <circle cx="38.5" cy="35.5" r="1.6" fill="#c0703f" opacity=".6" />
    <ellipse cx="32" cy="25" rx="22" ry="5" fill="#e9c46a" />
    <path d="M20 25c0-9 5-14 12-14s12 5 12 14z" fill="#f4d58d" />
    <path d="M20.3 22h23.4" stroke="#b45309" strokeWidth="3" />
    <path d="M14 25.5q18 4 36 0M24 15l2 8M32 12v10M40 15l-2 8" stroke="#d4a843" strokeWidth=".8" fill="none" />
  </svg>
);

/** Storehouse with grain sacks, for the recommendation card. */
export const Storehouse = (p: SVGProps<SVGSVGElement>) => (
  <svg viewBox="0 0 200 120" width="200" height="120" aria-hidden="true" {...p}>
    <ellipse cx="100" cy="112" rx="92" ry="6" fill="#dcfce7" />
    <path d="M38 50h104v60H38z" fill="#fef3c7" />
    <path d="M30 54 90 18l60 36z" fill="#14532d" />
    <path d="M30 54 90 18l60 36" fill="none" stroke="#0f3d22" strokeWidth="4" strokeLinejoin="round" />
    <rect x="80" y="34" width="20" height="12" rx="2" fill="#fef3c7" />
    <path d="M90 34v12" stroke="#a16207" strokeWidth="2" />
    <path d="M70 110V70h40v40" fill="#a16207" />
    <path d="M70 70l40 40M110 70l-40 40M70 70h40v40H70z" stroke="#78350f" strokeWidth="3" fill="none" />
    <path d="M38 64h28M114 64h28M38 80h28M114 80h28M38 96h28M114 96h28" stroke="#fde68a" strokeWidth="2" />
    <g stroke="#a16207" strokeWidth="1.5">
      <path d="M148 110c-6 0-8-4-7-12s4-14 11-14 11 6 11 14-1 12-8 12z" fill="#d6b88a" />
      <path d="M166 110c-5 0-7-3-6-10s4-11 9-11 9 5 9 11-1 10-6 10z" fill="#e2c799" />
      <path d="M156 92c-5 0-7-3-6-8s3-9 8-9 8 4 8 9-1 8-5 8z" fill="#c9a36b" />
      <path d="M22 110c-5 0-7-3-6-9s4-11 9-11 9 5 9 11-1 9-6 9z" fill="#e2c799" />
    </g>
    <path d="M147 85h11M161 90h8M151 77h9M20 91h9" stroke="#78350f" strokeWidth="2.5" />
    <path d="M178 110V86M178 92l-5-5M178 98l5-5" stroke="#4d7c0f" strokeWidth="2.5" strokeLinecap="round" fill="none" />
  </svg>
);
