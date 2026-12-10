import { monthLabel } from "../lib/advice";

interface Props {
  history: [string, number | null][];
  forecastMonth: string;
  forecast: number | null;
  low: number | null;
  high: number | null;
  height?: number;
  width?: number;
  label: string;
}

const PAD = { l: 48, r: 18, t: 14, b: 28 };

function niceStep(span: number) {
  const raw = span / 4;
  const mag = 10 ** Math.floor(Math.log10(raw || 1));
  return [1, 2, 2.5, 5, 10].map((m) => m * mag).find((s) => s >= raw) ?? raw;
}

const short = (ym: string) => `${monthLabel(ym, true)} ${ym.slice(2, 4)}`;

/** Hand-rolled area chart: history line, dashed step to next month's forecast, shaded 80% range. */
export function PriceChart({ history, forecastMonth, forecast, low, high, height = 220, width: W = 600, label }: Props) {
  const n = history.length;
  const values = history.flatMap(([, v]) => (v == null ? [] : [v]));
  const all = [...values, ...[forecast, low, high].filter((v): v is number => v != null)];
  if (!all.length) return <p className="text-sm text-stone-500">No price history for this market.</p>;

  const step = niceStep(Math.max(...all) - Math.min(...all) || Math.max(...all) * 0.2 || 1);
  const yMin = Math.floor(Math.min(...all) / step) * step;
  const yMax = Math.ceil(Math.max(...all) / step) * step || step;
  const x = (i: number) => PAD.l + (i * (W - PAD.l - PAD.r)) / Math.max(n, 1);
  const y = (v: number) => PAD.t + ((yMax - v) * (height - PAD.t - PAD.b)) / (yMax - yMin || 1);
  const base = height - PAD.b;

  // Split the line at missing months; never draw across a gap.
  const segments: [number, number][][] = [];
  history.forEach(([, v], i) => {
    if (v == null) return;
    if (i === 0 || history[i - 1][1] == null) segments.push([]);
    segments[segments.length - 1].push([x(i), y(v)]);
  });
  const lastIdx = history.map(([, v]) => v).findLastIndex((v) => v != null);
  const last = lastIdx >= 0 ? ([x(lastIdx), y(history[lastIdx][1]!)] as const) : null;
  const fx = x(n);

  const ticks: number[] = [];
  for (let v = yMin; v <= yMax + 1e-9; v += step) ticks.push(v);
  const xLabels = history.map(([m], i) => [m, i] as const).filter(([, i]) => i > 0 && (n - i) % (W < 500 ? 8 : 6) === 0);

  return (
    <svg viewBox={`0 0 ${W} ${height}`} className="h-auto w-full" role="img" aria-label={label}>
      <defs>
        <linearGradient id="pw-area" x1="0" x2="0" y1="0" y2="1">
          <stop offset="0" stopColor="#16a34a" stopOpacity=".22" />
          <stop offset="1" stopColor="#16a34a" stopOpacity="0" />
        </linearGradient>
      </defs>
      {ticks.map((t) => (
        <g key={t}>
          <line x1={PAD.l} x2={W - PAD.r} y1={y(t)} y2={y(t)} stroke="#e7e5e4" />
          <text x={PAD.l - 8} y={y(t) + 4} textAnchor="end" fontSize="12" fill="#78716c">{Math.round(t)}</text>
        </g>
      ))}
      {segments.map((s, k) => (
        <g key={k}>
          {s.length > 1 && (
            <path d={`M${s[0][0]},${base}L${s.map((p) => p.join(",")).join("L")}L${s[s.length - 1][0]},${base}Z`} fill="url(#pw-area)" />
          )}
          <path d={`M${s.map((p) => p.join(",")).join("L")}`} fill="none" stroke="#166534" strokeWidth="2.5" strokeLinejoin="round" strokeLinecap="round" />
          {s.length === 1 && <circle cx={s[0][0]} cy={s[0][1]} r="2.5" fill="#166534" />}
        </g>
      ))}
      {last && low != null && high != null && (
        <path d={`M${last[0]},${last[1]}L${fx},${y(high)}L${fx},${y(low)}Z`} fill="#86efac" fillOpacity=".35" />
      )}
      {last && forecast != null && (
        <>
          <path d={`M${last[0]},${last[1]}L${fx},${y(forecast)}`} stroke="#166534" strokeWidth="2.5" strokeDasharray="6 5" fill="none" />
          <circle cx={last[0]} cy={last[1]} r="4" fill="#166534" />
          <circle cx={fx} cy={y(forecast)} r="5" fill="#fff" stroke="#166534" strokeWidth="2.5" />
        </>
      )}
      {xLabels.map(([m, i]) => (
        <text key={m} x={x(i)} y={height - 8} textAnchor="middle" fontSize="12" fill="#78716c">{short(m)}</text>
      ))}
      <text x={fx} y={height - 8} textAnchor="end" fontSize="12" fontWeight="600" fill="#166534">{short(forecastMonth)}</text>
    </svg>
  );
}
