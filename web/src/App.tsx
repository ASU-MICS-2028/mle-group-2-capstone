import { useEffect, useState } from "react";
import { ChartIcon, GearIcon, HomeIcon, Logo, MonitorIcon, PhoneIcon } from "./assets/icons";
import { Dashboard } from "./components/Dashboard";
import { FarmerHome } from "./components/FarmerHome";
import { MarketsPage } from "./components/MarketsPage";
import { SettingsPage } from "./components/SettingsPage";
import { OfflineBanner } from "./components/ui";
import { defaultCosts, type Costs } from "./lib/advice";
import { useBootstrap, useStored } from "./lib/data";
import type { Advice, Bootstrap, Crop } from "./lib/types";
import { asExplain, asMode, EXPLAIN_KEY, hashMode, MODE_HASH, resolveView, type Explain, type Mode } from "./lib/view";

/** Everything a page needs about the current selection. */
export interface Sel {
  data: Bootstrap;
  crop: Crop;
  market: string;
  savedMarket: string | null;
  row: Advice | undefined;
  history: [string, number | null][];
  costs: Costs | null;
  mode: Mode; // layout choice: auto (by width), farmer or dashboard
  explain: Explain; // simple (plain words, default) or technical (all the numbers)
  setExplain: (e: Explain) => void;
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
  return ROUTES.some((r) => r.hash === hash) || hashMode(hash) ? hash : "#/";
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
  const hash = useHash();
  const wide = useMedia("(min-width: 1024px)");
  const [storedMode, setMode] = useStored<Mode>("pw:view", "auto");
  const forced = hashMode(hash); // #/farmer, #/dashboard, #/auto: remember the choice, show Home
  useEffect(() => { if (forced) setMode(forced); }, [forced, setMode]);
  const mode = forced ?? asMode(storedMode);
  const desktop = resolveView(mode, wide, hash) === "dashboard";
  const route = forced ? "#/" : hash;
  const fallbackCrop = (data.crops.find((c) => c.hold_advice) ?? data.crops[0])?.id ?? "";
  const [cropId, setCrop] = useStored("pw:crop", fallbackCrop);
  const [savedMarket, setMarket] = useStored<string | null>("pw:market", null);
  const [allCosts, setAllCosts] = useStored<Record<string, Costs>>("pw:costs", {});
  const [explain, setExplain] = useStored<Explain>(EXPLAIN_KEY, "simple");

  const crop = data.crops.find((c) => c.id === cropId) ?? data.crops.find((c) => c.id === fallbackCrop);
  if (!crop) return <p className="p-8 text-center">No crops in this data.</p>;
  const market = savedMarket && crop.markets.includes(savedMarket) ? savedMarket : [...crop.markets].sort()[0];

  const sel: Sel = {
    data, crop, market, savedMarket,
    row: data.advice.find((a) => a.crop === crop.id && a.market === market),
    history: data.history[`${crop.id}|${market}`] ?? [],
    costs: allCosts[crop.id] ?? defaultCosts(crop),
    mode,
    explain: asExplain(explain), setExplain,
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
      <div className="flex min-h-dvh flex-col lg:flex-row">
        <nav aria-label="Main" className="flex shrink-0 items-center gap-1 overflow-x-auto bg-brand-900 p-2 lg:sticky lg:top-0 lg:h-dvh lg:w-60 lg:flex-col lg:items-stretch lg:overflow-visible lg:p-4">
          <div className="shrink-0 px-2 lg:mb-8 lg:pt-2"><Logo dark /></div>
          {ROUTES.map(({ hash, label, Icon }) => (
            <a key={hash} href={hash} aria-current={route === hash ? "page" : undefined}
              className={`flex min-h-11 shrink-0 items-center gap-3 whitespace-nowrap rounded-xl px-3 font-semibold ${route === hash ? "bg-brand-800 text-white" : "text-green-100 hover:bg-brand-950"}`}>
              <Icon className="h-5 w-5" /> {label}
            </a>
          ))}
          <a href={MODE_HASH.farmer} className="flex min-h-11 shrink-0 items-center gap-3 whitespace-nowrap rounded-xl px-3 font-semibold text-green-100 hover:bg-brand-950 lg:mt-auto">
            <PhoneIcon className="h-5 w-5" /> Farmer view
          </a>
        </nav>
        <div className="min-w-0 flex-1">
          {banner}
          <main className="mx-auto max-w-[1600px] p-4 lg:p-8 2xl:px-12">{page}</main>
        </div>
      </div>
    );
  }

  return (
    <div className={`min-h-dvh pb-20 ${wide ? "mx-auto max-w-[430px] border-x border-stone-200" : ""}`}>
      {banner}
      <main className="mx-auto max-w-xl px-4 pt-1">
        <div className="flex justify-end">
          <a href={MODE_HASH.dashboard} className="inline-flex min-h-11 items-center gap-1.5 text-sm font-semibold text-brand-800 hover:underline">
            <MonitorIcon className="h-4 w-4" /> Dashboard view
          </a>
        </div>
        {page}
      </main>
      <nav aria-label="Main" className={`fixed inset-x-0 bottom-0 z-10 flex border-t ${wide ? "mx-auto max-w-[430px]" : ""} border-stone-200 bg-white pb-[env(safe-area-inset-bottom)]`}>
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
