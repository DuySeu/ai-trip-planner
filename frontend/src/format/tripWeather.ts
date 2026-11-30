import type { PlanDay } from "../api/api.types.ts";

export interface TripWeather {
  minC: number;
  maxC: number;
  precipMm: number;
  isTypical: boolean;
}

// The whole trip's weather from the days that have it: lowest and highest temperature, total rain
export function tripWeather(days: readonly PlanDay[]): TripWeather | null {
  const known = days.flatMap((day) => (day.weather ? [day.weather] : []));
  if (known.length === 0) return null;
  return {
    minC: Math.min(...known.map((w) => w.temp_min_c)),
    maxC: Math.max(...known.map((w) => w.temp_max_c)),
    precipMm: Math.round(known.reduce((sum, w) => sum + w.precip_mm, 0) * 10) / 10,
    isTypical: known.some((w) => w.basis === "typical"),
  };
}
