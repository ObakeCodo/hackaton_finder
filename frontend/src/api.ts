export type Scope = "city" | "region" | "country";
export type RegistrationStatus = "open" | "closing_soon" | "closed" | "unknown";

export interface EventView {
  id: number;
  title: string;
  url: string;
  sources: string[];
  start_local: string;
  timezone_name: string;
  days_until_start: number;
  format: string;
  venue_text: string | null;
  city_text: string | null;
  country_code: string | null;
  distance_km: number | null;
  registration_status: RegistrationStatus;
  days_to_register: number | null;
  prize_text: string | null;
}

export interface FailedSource {
  source: string;
  ran_at: string;
  error: string | null;
}

export interface EventsResponse {
  events: EventView[];
  scope: Scope;
  radius_km: number | null;
  failed_sources: FailedSource[];
  last_refreshed: string | null;
}

export interface Country {
  code: string;
  name: string;
  count: number;
}

export interface Home {
  display_name: string;
  country_code: string;
  lat: number;
  lng: number;
}

export interface RefreshResult {
  sources: { source: string; ok: boolean; count: number; error: string | null; ran_at: string }[];
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...init,
  });
  if (!response.ok) {
    let detail = `Request failed (${response.status})`;
    try {
      const body = (await response.json()) as { detail?: string };
      if (body.detail) detail = body.detail;
    } catch {
      // Non-JSON error body: keep the generic message.
    }
    throw new Error(detail);
  }
  return (await response.json()) as T;
}

export const api = {
  events(params: { scope: Scope; country: string | null; online: boolean }) {
    const query = new URLSearchParams({ scope: params.scope, online: String(params.online) });
    if (params.country) query.set("country", params.country);
    return request<EventsResponse>(`/api/events?${query.toString()}`);
  },
  countries() {
    return request<{ countries: Country[] }>("/api/countries");
  },
  home() {
    return request<Home>("/api/home");
  },
  refresh() {
    return request<RefreshResult>("/api/refresh", { method: "POST" });
  },
};
