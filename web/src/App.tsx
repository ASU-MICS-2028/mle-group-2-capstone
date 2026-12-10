import { useEffect, useState } from "react";
import { ChartIcon, GearIcon, HomeIcon, Logo } from "./assets/icons";
import { Dashboard } from "./components/Dashboard";
import { FarmerHome } from "./components/FarmerHome";
import { MarketsPage } from "./components/MarketsPage";
import { SettingsPage } from "./components/SettingsPage";
import { OfflineBanner } from "./components/ui";
import { defaultCosts, type Costs } from "./lib/advice";
import { useBootstrap, useStored } from "./lib/data";
import type { Advice, Bootstrap, Crop } from "./lib/types";

/** Everything a page needs about the current selection. */
export interface Sel {
  data: Bootstrap;
  crop: Crop;
  market: string;
  savedMarket: string | null;
  row: Advice | undefined;
  history: [string, number | null][];
  costs: Costs | null;
  setCrop: (id: string) => void;
  setMarket: (m: string) => void;
  setCosts: (c: Costs | null) => void; // null = back to defaults
}

const ROUTES = [
  { hash: "#/", label: "Dashboard", mobileLabel: "Home", Icon: HomeIcon },
  { hash: "#/markets", label: "Markets", mobileLabel: "Markets", Icon: ChartIcon },
  { hash: "#/settings", label: "Settings", mobileLabel: "Settings", Icon: GearIcon },
];

function useHash() {
  const [hash, setHash] = useState(() => location.hash || "#/");
  useEffect(() => {
    const on = () => { setHash(location.hash || "#/"); window.scrollTo(0, 0); };
    addEventListener("hashchange", on);
    return () => removeEventListener("hashchange", on);
  }, []);
  return ROUTES.some((r) => r.hash === hash) ? hash : "#/";
}

function useMedia(q: string) {
  const [on, setOn] = useState(() => matchMedia(q).matches);
  useEffect(() => {
    const m = matchMedia(q);
    const f = () => setOn(m.matches);
    m.addEventListener("change", f);
    return () => m.removeEventListener("change", f);
  }, [q]);
  return on;
}

export default function App() {
  const { state, refresh } = useBootstrap();
  if (state.status === "loading") {
    return <p className="p-8 text-center text-stone-500" role="status">Loading prices…</p>;
  }
  if (state.status === "error") {
    return (
      <div className="mx-auto max-w-sm p-8 text-center">
        <Logo />
        <p className="mt-6 text-stone-700">Could not load prices, and no saved copy is on this phone yet. Connect to the internet once and try again.</p>
        <button type="button" onClick={refresh} className="mt-4 min-h-11 rounded-full bg-brand-900 px-6 font-semibold text-white">Try again</button>
      </div>
    );
  }
  return <Shell data={state.data} offline={state.offline} refresh={refresh} />;
}

function Shell({ data, offline, refresh }: { data: Bootstrap; offline: boolean; refresh: () => void }) {
  const route = useHash();
  const desktop = useMedia("(min-width: 1024px)");
  const fallbackCrop = (data.crops.find((c) => c.hold_advice) ?? data.crops[0])?.id ?? "";
  const [cropId, setCrop] = useStored("pw:crop", fallbackCrop);
  const [savedMarket, setMarket] = useStored<string | null>("pw:market", null);
  const [allCosts, setAllCosts] = useStored<Record<string, Costs>>("pw:costs", {});

  const crop = data.crops.find((c) => c.id === cropId) ?? data.crops.find((c) => c.id === fallbackCrop);
  if (!crop) return <p className="p-8 text-center">No crops in this data.</p>;
  const market = savedMarket && crop.markets.includes(savedMarket) ? savedMarket : [...crop.markets].sort()[0];

  const sel: Sel = {
    data, crop, market, savedMarket,
    row: data.advice.find((a) => a.crop === crop.id && a.market === market),
    history: data.history[`${crop.id}|${market}`] ?? [],
    costs: allCosts[crop.id] ?? defaultCosts(crop),
    setCrop, setMarket,
    setCosts: (c) => setAllCosts((all) => {
      const next = { ...all };
      if (c) next[crop.id] = c; else delete next[crop.id];
      return next;
    }),
  };

  const page = route === "#/markets" ? <MarketsPage s={sel} />
    : route === "#/settings" ? <SettingsPage s={sel} />
    : desktop ? <Dashboard s={sel} /> : <FarmerHome s={sel} />;

  const banner = offline && <OfflineBanner data={data} onRetry={refresh} />;

  if (desktop) {
    return (
      <div className="flex min-h-dvh">
        <nav aria-label="Main" className="sticky top-0 flex h-dvh w-60 shrink-0 flex-col gap-1 bg-brand-900 p-4">
          <div className="mb-8 px-2 pt-2"><Logo dark /></div>
          {ROUTES.map(({ hash, label, Icon }) => (
            <a key={hash} href={hash} aria-current={route === hash ? "page" : undefined}
              className={`flex min-h-11 items-center gap-3 rounded-xl px-3 font-semibold ${route === hash ? "bg-brand-800 text-white" : "text-green-100 hover:bg-brand-950"}`}>
              <Icon className="h-5 w-5" /> {label}
            </a>
          ))}
        </nav>
        <div className="min-w-0 flex-1">
          {banner}
          <main className="mx-auto max-w-6xl p-8">{page}</main>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-dvh pb-20">
      {banner}
      <main className="mx-auto max-w-xl px-4 pt-4">{page}</main>
      <nav aria-label="Main" className="fixed inset-x-0 bottom-0 z-10 flex border-t border-stone-200 bg-white pb-[env(safe-area-inset-bottom)]">
        {ROUTES.map(({ hash, mobileLabel, Icon }) => (
          <a key={hash} href={hash} aria-current={route === hash ? "page" : undefined}
            className={`flex min-h-14 flex-1 flex-col items-center justify-center gap-0.5 text-xs font-semibold ${route === hash ? "text-brand-900" : "text-stone-500"}`}>
            <Icon className="h-5 w-5" /> {mobileLabel}
          </a>
        ))}
      </nav>
    </div>
  );
}
