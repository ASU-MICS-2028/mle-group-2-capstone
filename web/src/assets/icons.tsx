import type { SVGProps } from "react";

type P = SVGProps<SVGSVGElement>;

/** Line icons: 24px grid, currentColor, decorative unless given a title by the caller. */
const Line = ({ children, ...p }: P) => (
  <svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" strokeWidth="2"
    strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" {...p}>
    {children}
  </svg>
);

export const HomeIcon = (p: P) => <Line {...p}><path d="M3 11 12 4l9 7" /><path d="M5 10v10h14V10" /><path d="M10 20v-6h4v6" /></Line>;
export const ChartIcon = (p: P) => <Line {...p}><path d="M4 20h16" /><path d="M7 16v-5M12 16V7M17 16v-8" /></Line>;
export const GearIcon = (p: P) => (
  <Line {...p}>
    <circle cx="12" cy="12" r="3" />
    <path d="M12 2v3M12 19v3M2 12h3M19 12h3M4.9 4.9 7 7M17 17l2.1 2.1M4.9 19.1 7 17M17 7l2.1-2.1" />
  </Line>
);
export const ChevronDown = (p: P) => <Line {...p}><path d="m6 9 6 6 6-6" /></Line>;
export const ChevronRight = (p: P) => <Line {...p}><path d="m9 6 6 6-6 6" /></Line>;
export const CheckIcon = (p: P) => <Line {...p}><circle cx="12" cy="12" r="9" /><path d="m8 12 3 3 5-6" /></Line>;
export const TrendUp = (p: P) => <Line {...p}><path d="m3 17 6-6 4 4 8-8" /><path d="M15 7h6v6" /></Line>;
export const InfoIcon = (p: P) => <Line {...p}><circle cx="12" cy="12" r="9" /><path d="M12 11v5M12 8h.01" /></Line>;
export const WifiOff = (p: P) => (
  <Line {...p}>
    <path d="m3 3 18 18" /><path d="M8.5 16.5a5 5 0 0 1 7 0" /><path d="M5 12.5a10 10 0 0 1 5-2.7" />
    <path d="M14 9.8a10 10 0 0 1 5 2.7" /><path d="M2 8.8a15 15 0 0 1 4.2-2.6" /><path d="M10.7 5.1A15 15 0 0 1 22 8.8" />
    <path d="M12 20h.01" />
  </Line>
);
export const PhoneIcon = (p: P) => <Line {...p}><rect x="7" y="2" width="10" height="20" rx="2" /><path d="M11 18h2" /></Line>;
export const MonitorIcon = (p: P) => <Line {...p}><rect x="3" y="4" width="18" height="12" rx="2" /><path d="M8 20h8M12 16v4" /></Line>;
export const CloseIcon =(p: P) => <Line {...p}><path d="M6 6l12 12M18 6 6 18" /></Line>;

/** Brand mark: rising bars with an upward arrow. */
export const LogoMark = (p: P) => (
  <svg viewBox="0 0 32 32" width="32" height="32" aria-hidden="true" {...p}>
    <rect x="4" y="18" width="5" height="10" rx="1.5" fill="#166534" />
    <rect x="13.5" y="13" width="5" height="15" rx="1.5" fill="#15803d" />
    <rect x="23" y="8" width="5" height="20" rx="1.5" fill="#22c55e" />
    <path d="M3 15 12 8l4 3 10-8" fill="none" stroke="#14532d" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" />
    <path d="M21 2.6h5.4V8" fill="none" stroke="#14532d" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" />
  </svg>
);

export function Logo({ dark = false }: { dark?: boolean }) {
  return (
    <span className="flex items-center gap-2">
      <span className={dark ? "rounded-lg bg-white p-1" : ""}><LogoMark width={28} height={28} /></span>
      <span className="leading-none">
        <span className={`block text-lg font-extrabold tracking-tight ${dark ? "text-white" : "text-brand-900"}`}>PriceWise</span>
        <span className={`block text-xs font-medium ${dark ? "text-green-200" : "text-stone-500"}`}>Ghana</span>
      </span>
    </span>
  );
}

/* Crop icons: 48px grid, full colour. */
const Crop = ({ children, ...p }: P) => (
  <svg viewBox="0 0 48 48" width="48" height="48" aria-hidden="true" {...p}>{children}</svg>
);

export const MaizeIcon = (p: P) => (
  <Crop {...p}>
    <path d="M24 44c-6-4-12-12-13-24 5 4 8 10 10 17z" fill="#4d7c0f" />
    <path d="M24 44c6-4 12-12 13-24-5 4-8 10-10 17z" fill="#65a30d" />
    <path d="M24 4c5 0 8 7 8 17s-3 19-8 19-8-9-8-19 3-17 8-17z" fill="#facc15" />
    <path d="M17 13h14M16.3 19h15.4M16.3 25h15.4M17 31h14M18.6 37h10.8M21 6.5c-1 6-1 26 1 33M27 6.5c1 6 1 26-1 33M24 4v36"
      stroke="#ca8a04" strokeWidth="1.2" fill="none" />
    <path d="M24 46c-3-6-4-12-3-18l3 4 3-4c1 6 0 12-3 18z" fill="#84cc16" />
  </Crop>
);

export const RiceIcon = (p: P) => (
  <Crop {...p}>
    <path d="M9 22c0-8 7-12 15-12s15 4 15 12z" fill="#fafaf9" stroke="#d6d3d1" strokeWidth="1" />
    <g fill="#e7e5e4">
      <ellipse cx="17" cy="17" rx="1.6" ry=".8" transform="rotate(-30 17 17)" />
      <ellipse cx="23" cy="14" rx="1.6" ry=".8" transform="rotate(20 23 14)" />
      <ellipse cx="29" cy="17" rx="1.6" ry=".8" transform="rotate(40 29 17)" />
      <ellipse cx="25" cy="19" rx="1.6" ry=".8" />
      <ellipse cx="33" cy="20" rx="1.6" ry=".8" transform="rotate(-20 33 20)" />
    </g>
    <path d="M6 22h36c0 9-7 16-18 16S6 31 6 22z" fill="#b45309" />
    <path d="M8 25h32" stroke="#facc15" strokeWidth="2" />
    <path d="M17 38h14l-2 4H19z" fill="#92400e" />
  </Crop>
);

export const YamIcon = (p: P) => (
  <Crop {...p}>
    <path d="M8 30c-3-6 1-13 8-16 8-4 16-7 21-5 5 2 5 8 1 12-4 5-12 8-19 11-5 2-9 1-11-2z" fill="#8a5a2b" />
    <path d="M14 21c4-2 9-4 13-5M12 27c5-2 12-5 18-8M20 30c3-1 7-3 10-5" stroke="#6b4423" strokeWidth="1.3" fill="none" strokeLinecap="round" />
    <ellipse cx="39" cy="13" rx="4" ry="5.5" transform="rotate(35 39 13)" fill="#f5ecd7" stroke="#8a5a2b" strokeWidth="1.5" />
    <path d="M9 32l-3 3M13 34l-1 4M22 31l1 4" stroke="#6b4423" strokeWidth="1.2" strokeLinecap="round" />
  </Crop>
);

export const CassavaIcon = (p: P) => (
  <Crop {...p}>
    <path d="M21 3h5l-1 11h-3z" fill="#7c5a3a" />
    <path d="M26 6l6-3M21 7l-5-3" stroke="#4d7c0f" strokeWidth="2.2" strokeLinecap="round" />
    <path d="M17 12C10 19 5 30 4 43c8-6 15-17 21-28z" fill="#8a5a2b" />
    <path d="M20 13c-2 11-1 22 4 33 4-11 6-22 5-33z" fill="#a0672f" />
    <path d="M27 12c8 5 14 15 17 28-8-5-14-14-19-25z" fill="#7c4a24" />
    <path d="M12 26l3 2M9 34l3 1M23 24h3M23 33h3M34 22l-3 2M38 30l-3 1" stroke="#5a3418" strokeWidth="1.4" strokeLinecap="round" />
    <ellipse cx="23.5" cy="13" rx="7.5" ry="3" fill="#f5ecd7" stroke="#6b3e1d" strokeWidth="1.4" />
  </Crop>
);

/** Fallback for any crop id we have no drawing for: a grain sack. */
export const SackIcon = (p: P) => (
  <Crop {...p}>
    <path d="M17 12c-6 6-9 14-9 21 0 6 5 9 16 9s16-3 16-9c0-7-3-15-9-21z" fill="#d6b88a" stroke="#a16207" strokeWidth="1.5" />
    <path d="M17 12l-2-5h18l-2 5z" fill="#c9a36b" stroke="#a16207" strokeWidth="1.5" />
    <path d="M16 12h16" stroke="#78350f" strokeWidth="2.5" />
    <path d="M24 24v10M20 28c2-1 3-2 4-4 1 2 2 3 4 4" stroke="#4d7c0f" strokeWidth="2" fill="none" strokeLinecap="round" />
  </Crop>
);

const CROP_ICONS: Record<string, (p: P) => React.JSX.Element> = {
  maize: MaizeIcon,
  "local rice": RiceIcon,
  rice: RiceIcon,
  yam: YamIcon,
  cassava: CassavaIcon,
};

export function CropIcon({ id, ...p }: P & { id: string }) {
  const Icon = CROP_ICONS[id] ?? SackIcon;
  return <Icon {...p} />;
}
