import { describe, expect, it } from "vitest";
import type { PlanDay, Weather } from "../api/api.types.ts";
import { tripWeather } from "./tripWeather.ts";

// A day with only the weather set
function day(weather: Weather | null): PlanDay {
  return { date: "2026-12-01", theme: "", weather, items: [] };
}

describe("tripWeather", () => {
  it("uses_only_days_with_weather_and_sums_rain", () => {
    const days = [
      day({ summary: "", temp_min_c: 15, temp_max_c: 22, precip_mm: 2, basis: "forecast" }),
      day(null),
      day({ summary: "", temp_min_c: 14, temp_max_c: 23, precip_mm: 10.04, basis: "typical" }),
    ];
    expect(tripWeather(days)).toEqual({ minC: 14, maxC: 23, precipMm: 12, isTypical: true });
  });

  it("is_null_when_no_day_has_weather", () => {
    expect(tripWeather([day(null), day(null)])).toBeNull();
  });
});
