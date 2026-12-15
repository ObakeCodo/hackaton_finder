import { useCallback, useEffect, useState } from "react";
import { api } from "./api";
import type { Country, EventView, EventsResponse, FailedSource, Home, Scope } from "./api";
import { CountrySelect } from "./components/CountrySelect";
import { EmptyState } from "./components/EmptyState";
import { EventCard } from "./components/EventCard";
import { EventDetail } from "./components/EventDetail";
import { OnlineToggle } from "./components/OnlineToggle";
import { ScopeSwitch } from "./components/ScopeSwitch";
import { SourceNotice } from "./components/SourceNotice";

export function App() {
  const [scope, setScope] = useState<Scope>("region");
  const [country, setCountry] = useState<string | null>(null);
  const [online, setOnline] = useState(true);
  const [home, setHome] = useState<Home | null>(null);
  const [countries, setCountries] = useState<Country[]>([]);
  const [data, setData] = useState<EventsResponse | null>(null);
  const [detail, setDetail] = useState<EventView | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [refreshing, setRefreshing] = useState(false);

  const loadEvents = useCallback(async () => {
    try {
      setData(await api.events({ scope, country, online }));
      setError(null);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not load events.");
    }
  }, [scope, country, online]);

  useEffect(() => {
    api.home().then(setHome).catch(() => setError("Could not load your home location."));
    api.countries().then((r) => setCountries(r.countries)).catch(() => setCountries([]));
  }, []);

  useEffect(() => {
    if (country === null && home) setCountry(home.country_code);
  }, [home, country]);

  useEffect(() => {
    if (country !== null) void loadEvents();
  }, [country, loadEvents]);

  async function refresh() {
    setRefreshing(true);
    try {
      await api.refresh();
      await loadEvents();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Refresh failed.");
    } finally {
      setRefreshing(false);
    }
  }

  const events = data?.events ?? [];
  const failed: FailedSource[] = data?.failed_sources ?? [];

  return (
    <main>
      <header className="topbar">
        <ScopeSwitch value={scope} onChange={setScope} />
        {countries.length > 0 && country !== null && (
          <CountrySelect countries={countries} value={country} onChange={setCountry} />
        )}
        <OnlineToggle checked={online} onChange={setOnline} />
        <div className="refresh">
          <span>
            {data?.last_refreshed
              ? `Last refreshed ${new Date(data.last_refreshed).toLocaleString()}`
              : "Never refreshed"}
          </span>
          <button type="button" onClick={refresh} disabled={refreshing}>
            {refreshing ? "Refreshing…" : "Refresh"}
          </button>
        </div>
      </header>

      {home && (
        <p className="home-line">
          Home: {home.display_name}
          {data?.radius_km ? ` · within ${data.radius_km} km` : ""}
        </p>
      )}

      <SourceNotice failed={failed} />
      {error && <p className="error" role="alert">{error}</p>}

      {data && events.length === 0 && (
        <EmptyState scope={scope} canWiden={scope !== "country"} onWiden={() => setScope(scope === "city" ? "region" : "country")} />
      )}

      <section className="grid">
        {events.map((event) => (
          <EventCard key={event.id} event={event} onOpen={setDetail} />
        ))}
      </section>

      {detail && <EventDetail event={detail} onClose={() => setDetail(null)} />}
    </main>
  );
}
