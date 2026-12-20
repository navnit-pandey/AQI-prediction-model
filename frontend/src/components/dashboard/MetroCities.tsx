"use client";

import React, { useEffect, useState } from "react";
import { fetchMetroCities } from "@/lib/api";
import { MetroCity } from "@/types";

const cityIcons: Record<string, string> = {
  Ahmedabad: "🕌",
  Bangalore: "🏛️",
  Chennai: "⛪",
  Hyderabad: "🏰",
  Kolkata: "🌉",
  Mumbai: "🌊",
  "New Delhi": "🏛️",
  Pune: "⛰️",
};

function getAqiColor(aqi: number): string {
  if (aqi <= 50) return "#22c55e";
  if (aqi <= 100) return "#eab308";
  if (aqi <= 150) return "#f97316";
  if (aqi <= 200) return "#ef4444";
  if (aqi <= 300) return "#a855f7";
  return "#991b1b";
}

export default function MetroCities({
  onCityClick,
}: {
  onCityClick?: (city: string) => void;
}) {
  const [cities, setCities] = useState<MetroCity[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [retryCount, setRetryCount] = useState(0);

  useEffect(() => {
    const controller = new AbortController();

    async function load() {
      setLoading(true);
      setError(null);
      try {
        const data = await fetchMetroCities({ signal: controller.signal });
        if (!controller.signal.aborted) {
          setCities(data.cities ?? []);
        }
      } catch (err) {
        if (!controller.signal.aborted) {
          setError(
            err instanceof Error
              ? err.message
              : "Unable to load live metro city AQI right now."
          );
        }
      } finally {
        if (!controller.signal.aborted) {
          setLoading(false);
        }
      }
    }

    load();
    return () => controller.abort();
  }, [retryCount]);

  return (
    <section
      aria-label="India metro AQI snapshot"
      style={{
        marginBottom: "48px",
        animation: "fadeInUp 0.6s ease 0.2s forwards",
        opacity: 0,
      }}
    >
      <header style={{ marginBottom: "8px" }}>
        <h2
          style={{
            fontSize: "1.3rem",
            fontWeight: 700,
            letterSpacing: "-0.01em",
            display: "flex",
            alignItems: "center",
            gap: "10px",
          }}
        >
          <span style={{ fontSize: "1.2rem" }}>🇮🇳</span> India&apos;s Metro Cities
        </h2>
        <p
          style={{
            fontSize: "0.85rem",
            color: "var(--accent-blue)",
            fontWeight: 500,
            marginTop: "4px",
            marginBottom: "20px",
          }}
        >
          Live AQI, temperature, and humidity snapshot
        </p>
      </header>

      {loading && (
        <div
          id="metro-cities-grid"
          role="status"
          aria-live="polite"
          style={{
            display: "grid",
            gridTemplateColumns: "repeat(4, 1fr)",
            gap: "16px",
          }}
        >
          {Array.from({ length: 8 }).map((_, i) => (
            <div key={i} className="skeleton" style={{ height: "160px", borderRadius: "20px" }} />
          ))}
        </div>
      )}

      {!loading && error && (
        <div
          className="glass-card"
          role="status"
          style={{
            borderRadius: "20px",
            padding: "24px",
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            gap: "16px",
            flexWrap: "wrap",
          }}
        >
          <span style={{ color: "var(--text-secondary)", fontSize: "0.9rem" }}>
            {error}
          </span>
          <button
            type="button"
            onClick={() => setRetryCount((c) => c + 1)}
            style={{
              padding: "8px 18px",
              borderRadius: "100px",
              border: "1px solid var(--glass-border)",
              background: "var(--bg-input)",
              color: "var(--text-primary)",
              fontSize: "0.82rem",
              fontWeight: 600,
              cursor: "pointer",
            }}
          >
            Retry
          </button>
        </div>
      )}

      {!loading && cities.length > 0 && (
        <div
          id="metro-cities-grid"
          style={{
            display: "grid",
            gridTemplateColumns: "repeat(4, 1fr)",
            gap: "16px",
          }}
        >
          {cities.map((city, index) => {
            const aqiColor = city.aqi !== null ? getAqiColor(city.aqi) : "#4f8cff";

            return (
              <button
                key={city.name}
                type="button"
                className="glass-card"
                style={{
                  borderRadius: "20px",
                  padding: "24px",
                  cursor: onCityClick ? "pointer" : "default",
                  position: "relative",
                  overflow: "hidden",
                  animation: `fadeInUp 0.5s ease ${0.05 * index}s forwards`,
                  opacity: 0,
                  transition: "all 0.3s cubic-bezier(0.4, 0, 0.2, 1)",
                  textAlign: "left",
                }}
                aria-label={`Load forecast for ${city.name}`}
                onClick={() => onCityClick?.(city.name)}
                disabled={!onCityClick}
              >
                <div
                  style={{
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "space-between",
                    marginBottom: "12px",
                  }}
                >
                  <div style={{ display: "flex", alignItems: "center", gap: "10px" }}>
                    <div
                      style={{
                        width: "42px",
                        height: "42px",
                        borderRadius: "12px",
                        background: "rgba(255, 255, 255, 0.05)",
                        border: "1px solid rgba(255, 255, 255, 0.08)",
                        display: "flex",
                        alignItems: "center",
                        justifyContent: "center",
                        fontSize: "20px",
                      }}
                    >
                      {cityIcons[city.name] || "🏙️"}
                    </div>
                    <span
                      style={{
                        fontSize: "0.92rem",
                        fontWeight: 700,
                        color: "var(--text-primary)",
                      }}
                    >
                      {city.name}
                    </span>
                  </div>

                  {onCityClick && (
                    <span style={{ color: "var(--text-muted)", opacity: 0.7 }}>↗</span>
                  )}
                </div>

                <div
                  style={{
                    fontSize: "2rem",
                    fontWeight: 800,
                    color: aqiColor,
                    lineHeight: 1.1,
                    marginBottom: "14px",
                    letterSpacing: "-0.02em",
                  }}
                >
                  {city.aqi !== null ? Math.round(city.aqi) : "—"}
                </div>

                <div
                  style={{
                    display: "flex",
                    gap: "16px",
                    fontSize: "0.75rem",
                    color: "var(--text-muted)",
                  }}
                >
                  <div>
                    <div style={{ fontWeight: 500, marginBottom: "2px", fontSize: "0.68rem", textTransform: "uppercase", letterSpacing: "0.05em" }}>
                      Temp.
                    </div>
                    <div style={{ fontWeight: 700, fontSize: "0.85rem", color: "var(--text-primary)" }}>
                      {city.temp !== null ? `${city.temp}°C` : "—"}
                    </div>
                  </div>
                  <div>
                    <div style={{ fontWeight: 500, marginBottom: "2px", fontSize: "0.68rem", textTransform: "uppercase", letterSpacing: "0.05em" }}>
                      Hum.
                    </div>
                    <div style={{ fontWeight: 700, fontSize: "0.85rem", color: "var(--text-primary)" }}>
                      {city.humidity !== null ? `${city.humidity}%` : "—"}
                    </div>
                  </div>
                </div>
              </button>
            );
          })}
        </div>
      )}
    </section>
  );
}
