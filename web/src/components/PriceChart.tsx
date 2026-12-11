import { monthLabel } from "../lib/advice";

interface Props {
  history: [string, number | null][];
  forecastMonth: string;
  forecast: number | null;
  low: number | null;
  high: number | null;
  /** "YYYY-MM" from which prices are suspect (D-7): shaded amber and left out of the y-scale. */
  suspectFrom?: string | null;
  height?: number;
  width?: number;
  label: string;
}

const PAD = { l: 48, r: 18, t: 14, b: 28 };
const GREEN = "#166534";
const AMBER = "#b45309";

function niceStep(span: number) {
  const raw = span / 4;
  const mag = 10 ** Math.floor(Math.log10(raw || 1));
  return [1, 2, 2.5, 5, 10].map((m) => m * mag).find((s) => s >= raw) ?? raw;
}

const short = (ym: string) => `${monthLabel(ym, true)} ${ym.slice(2, 4)}`;

interface Pt { i: number; x: number; y: number; v: number; suspect: boolean; off: "up" | "down" | null }

/**
 * Hand-rolled area chart: history line, dashed step to next month's forecast, shaded 80% range.
 * Missing months are never filled: they are bridged with a faint dotted line. Suspect months (D-7)
 * are shaded amber, drawn dashed, and kept out of the y-scale so the trusted trend stays readable;
 * points beyond the scale are pinned to the edge with a marker that shows the real value on hover.
 */
export function PriceChart({ history, forecastMonth, forecast, low, high, suspectFrom = null, height = 220, width: W = 600, label }: Props) {
  const n = history.length;
  const isSuspect = (m: string) => suspectFrom != null && m >= suspectFrom;
  const lastIdx = history.map(([, v]) => v).findLastIndex((v) => v != null);
  const scaleVals = [
    ...history.flatMap(([m, v], i) => (v == null || (isSuspect(m) && i !== lastIdx) ? [] : [v])),
    ...[forecast, low, high].filter((v): v is number => v != null),
  ];
  if (!scaleVals.length) return <p className="text-sm text-stone-500">No price history for this market.</p>;

  const step = niceStep(Math.max(...scaleVals) - Math.min(...scaleVals) || Math.max(...scaleVals) * 0.2 || 1);
  const yMin = Math.floor(Math.min(...scaleVals) / step) * step;
  const yMax = Math.ceil(Math.max(...scaleVals) / step) * step || step;
  const dx = (W - PAD.l - PAD.r) / Math.max(n, 1);
  const x = (i: number) => PAD.l + i * dx;
  const y = (v: number) => PAD.t + ((yMax - Math.min(Math.max(v, yMin), yMax)) * (height - PAD.t - PAD.b)) / (yMax - yMin || 1);
  const base = height - PAD.b;

  // Split into runs of consecutive observed months; never draw a solid line across a gap.
  const segments: Pt[][] = [];
  history.forEach(([m, v], i) => {
    if (v == null) return;
    if (i === 0 || history[i - 1][1] == null) segments.push([]);
    segments[segments.length - 1].push({ i, x: x(i), y: y(v), v, suspect: isSuspect(m), off: v > yMax ? "up" : v < yMin ? "down" : null });
  });
  const pts = segments.flat();
  const last = lastIdx >= 0 ? pts[pts.length - 1] : null;
  const fx = x(n);
  const firstSuspect = suspectFrom == null ? -1 : history.findIndex(([m]) => isSuspect(m));

  const ticks: number[] = [];
  for (let v = yMin; v <= yMax + 1e-9; v += step) ticks.push(v);
  const xLabels = history.map(([m], i) => [m, i] as const).filter(([, i]) => i > 0 && (n - i) % (W < 500 ? 8 : 6) === 0);
  const line = (a: Pt, b: Pt) => `M${a.x},${a.y}L${b.x},${b.y}`;

  return (
    <svg viewBox={`0 0 ${W} ${height}`} className="h-auto w-full" role="img" aria-label={label}>
      <defs>
        <linearGradient id="pw-area" x1="0" x2="0" y1="0" y2="1">
          <stop offset="0" stopColor="#16a34a" stopOpacity=".22" />
          <stop offset="1" stopColor="#16a34a" stopOpacity="0" />
        </linearGradient>
      </defs>
      {firstSuspect >= 0 && (
        <g>
          <rect x={x(firstSuspect) - dx / 2} y={PAD.t} width={fx - x(firstSuspect) + dx / 2} height={base - PAD.t} fill="#f59e0b" fillOpacity=".1" />
          <text x={x(firstSuspect) - dx / 2 + 6} y={base - 6} fontSize="11" fontWeight="600" fill={AMBER}>Unreliable data</text>
        </g>
      )}
      {ticks.map((t) => (
        <g key={t}>
          <line x1={PAD.l} x2={W - PAD.r} y1={y(t)} y2={y(t)} stroke="#e7e5e4" />
          <text x={PAD.l - 8} y={y(t) + 4} textAnchor="end" fontSize="12" fill="#78716c">{Math.round(t)}</text>
        </g>
      ))}
      {segments.slice(1).map((s, k) => (
        <path key={`gap${k}`} d={line(segments[k][segments[k].length - 1], s[0])} stroke="#a8a29e" strokeWidth="1.5" strokeDasharray="2 4" fill="none" />
      ))}
      {segments.map((s, k) => {
        const trusted = s.filter((p) => !p.suspect);
        return (
          <g key={k}>
            {trusted.length > 1 && (
              <path d={`M${trusted[0].x},${base}L${trusted.map((p) => `${p.x},${p.y}`).join("L")}L${trusted[trusted.length - 1].x},${base}Z`} fill="url(#pw-area)" />
            )}
            {s.slice(1).map((p, j) => {
              const bad = p.suspect || s[j].suspect;
              return <path key={j} d={line(s[j], p)} fill="none" stroke={bad ? AMBER : GREEN} strokeWidth="2.5" strokeLinecap="round" strokeDasharray={bad ? "5 4" : undefined} />;
            })}
            {s.length === 1 && !s[0].suspect && <circle cx={s[0].x} cy={s[0].y} r="2.5" fill={GREEN} />}
          </g>
        );
      })}
      {pts.filter((p) => p.suspect && p !== last).map((p) =>
        p.off ? (
          <path key={p.i} d={p.off === "up" ? `M${p.x - 5},${p.y + 7}L${p.x + 5},${p.y + 7}L${p.x},${p.y - 1}Z` : `M${p.x - 5},${p.y - 7}L${p.x + 5},${p.y - 7}L${p.x},${p.y + 1}Z`} fill={AMBER}>
            <title>{`${short(history[p.i][0])}: GHS ${Math.round(p.v).toLocaleString()} (off scale, suspect)`}</title>
          </path>
        ) : (
          <circle key={p.i} cx={p.x} cy={p.y} r="3.5" fill="#fff" stroke={AMBER} strokeWidth="2">
            <title>{`${short(history[p.i][0])}: GHS ${Math.round(p.v).toLocaleString()} (suspect)`}</title>
          </circle>
        ),
      )}
      {last && low != null && high != null && (
        <path d={`M${last.x},${last.y}L${fx},${y(high)}L${fx},${y(low)}Z`} fill="#86efac" fillOpacity=".35" />
      )}
      {last && forecast != null && (
        <>
          <path d={`M${last.x},${last.y}L${fx},${y(forecast)}`} stroke={GREEN} strokeWidth="2.5" strokeDasharray="6 5" fill="none" />
          <circle cx={last.x} cy={last.y} r="4" fill={GREEN} />
          <circle cx={fx} cy={y(forecast)} r="5" fill="#fff" stroke={GREEN} strokeWidth="2.5" />
        </>
      )}
      {xLabels.map(([m, i]) => (
        <text key={m} x={x(i)} y={height - 8} textAnchor="middle" fontSize="12" fill="#78716c">{short(m)}</text>
      ))}
      <text x={fx} y={height - 8} textAnchor="end" fontSize="12" fontWeight="600" fill={GREEN}>{short(forecastMonth)}</text>
    </svg>
  );
}
