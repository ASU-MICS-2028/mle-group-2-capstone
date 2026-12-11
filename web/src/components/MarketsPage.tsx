import { useState } from "react";
import type { Sel } from "../App";
import { money, pct } from "../lib/advice";
import type { Advice } from "../lib/types";
import { verdictFor } from "./Advice";
import { AsOf, Card, Select, StatusPill } from "./ui";

type Key = "crop" | "market" | "region" | "price_now" | "forecast" | "p_rise" | "status";
const COLS: { key: Key; label: string }[] = [
  { key: "crop", label: "Crop" }, { key: "market", label: "Market" }, { key: "region", label: "Region" },
  { key: "price_now", label: "Price" }, { key: "forecast", label: "Forecast" },
  { key: "p_rise", label: "Chance of rise" }, { key: "status", label: "Status" },
];

/** Every series in one sortable table. */
export function MarketsPage({ s }: { s: Sel }) {
  const { data } = s;
  const [filter, setFilter] = useState("all");
  const [sort, setSort] = useState<{ key: Key; asc: boolean }>({ key: "market", asc: true });
  const label = (id: string) => data.crops.find((c) => c.id === id)?.label ?? id;
  const status = (a: Advice) => {
    const crop = data.crops.find((c) => c.id === a.crop);
    return crop ? verdictFor(crop, a) : "none";
  };
  const val = (a: Advice, k: Key) => (k === "status" ? status(a) : k === "crop" ? label(a.crop) : a[k]);

  const rows = data.advice
    .filter((a) => filter === "all" || a.crop === filter)
    .sort((a, b) => {
      const [x, y] = [val(a, sort.key), val(b, sort.key)];
      const c = x == null ? 1 : y == null ? -1 : typeof x === "number" ? x - (y as number) : String(x).localeCompare(String(y));
      return sort.asc ? c : -c;
    });

  return (
    <div className="space-y-4">
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-extrabold text-stone-900 lg:text-3xl">Markets</h1>
          <AsOf data={data} />
        </div>
        <Select label="Filter by crop" value={filter} onChange={setFilter}
          options={[{ value: "all", label: "All crops" }, ...data.crops.map((c) => ({ value: c.id, label: c.label }))]} />
      </header>
      <Card className="overflow-x-auto p-0">
        <table className="w-full min-w-[640px] text-left text-sm">
          <thead className="text-xs uppercase text-stone-500">
            <tr>
              {COLS.map(({ key, label: l }) => (
                <th key={key} className="px-3" aria-sort={sort.key === key ? (sort.asc ? "ascending" : "descending") : undefined}>
                  <button type="button" className="min-h-11 font-semibold uppercase"
                    onClick={() => setSort((p) => ({ key, asc: p.key === key ? !p.asc : true }))}>
                    {l}{sort.key === key ? (sort.asc ? " ▲" : " ▼") : ""}
                  </button>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((a) => (
              <tr key={`${a.crop}|${a.market}`} className="border-t border-stone-100">
                <td className="px-3 py-2">{label(a.crop)}</td>
                <td className="px-3 font-semibold">{a.market}</td>
                <td className="px-3">{a.region}</td>
                <td className="px-3">{money(a.price_now)}</td>
                <td className="px-3">{money(a.forecast)}</td>
                <td className="px-3">{pct(a.p_rise)}</td>
                <td className="px-3"><StatusPill v={status(a)} /></td>
              </tr>
            ))}
          </tbody>
        </table>
      </Card>
      <p className="text-xs text-stone-500">Prices in GHS per {data.bag_kg}-kg bag. Chance of rise = chance of a rise over 10% next month.</p>
    </div>
  );
}
