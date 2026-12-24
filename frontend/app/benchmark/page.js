"use client";

import { useEffect, useMemo, useState } from "react";
import { API, getModules } from "../../lib/api";

const SLOTS = [
  { key: "lighting", title: "Lighting", note: "Dark / bright compared with the original" },
  { key: "angle", title: "Angle", note: "Rotated 15° and 30°" },
  { key: "resolution", title: "Resolution", note: "Half size and quarter size" },
  { key: "baseline", title: "WIDER FACE", note: "Share of images with at least one face" },
];

const SCENARIO_LABELS = {
  baseline: "Baseline (original)",
  lighting_dark: "Lighting · Dark (0.4x)",
  lighting_bright: "Lighting · Bright (1.6x)",
  angle_15deg: "Angle · 15°",
  angle_30deg: "Angle · 30°",
  resolution_50pct: "Resolution · 50%",
  resolution_25pct: "Resolution · 25%",
};

export default function BenchmarkPage() {
  const [ready, setReady] = useState(false);
  const [data, setData] = useState(null);

  useEffect(() => {
    getModules()
      .then((mod) => {
        const isReady = Boolean(mod.benchmark);
        setReady(isReady);
        if (!isReady) return null;
        return fetch(`${API}/benchmark`).then((res) => (res.ok ? res.json() : null));
      })
      .then((payload) => {
        if (payload) setData(payload);
      })
      .catch(() => {
        setReady(false);
        setData(null);
      });
  }, []);

  const rows = useMemo(() => {
    if (!data?.scenarios) return [];
    return Object.entries(data.scenarios).map(([key, stats]) => ({
      key,
      label: SCENARIO_LABELS[key] || key,
      ...stats,
    }));
  }, [data]);

  const cardMetrics = useMemo(() => {
    if (!rows.length) return {};

    const avgRetention = (category) => {
      const items = rows.filter((r) => r.category === category);
      if (!items.length) return "—";
      const avg =
        items.reduce((sum, item) => sum + (item.retention_vs_baseline || 0), 0) /
        items.length;
      return `${(avg * 100).toFixed(1)}%`;
    };

    const baseline = rows.find((r) => r.key === "baseline");

    return {
      lighting: avgRetention("lighting"),
      angle: avgRetention("angle"),
      resolution: avgRetention("resolution"),
      baseline: baseline
        ? `${(baseline.detection_rate * 100).toFixed(1)}% (${baseline.total_faces_detected} faces)`
        : "—",
    };
  }, [rows]);

  return (
    <main className="wrap page">
      <h1>Face detection benchmark</h1>
      <p className="lead">
        {data?.model
          ? `Model: YuNet. ${data.total_images} test images in total.`
          : "This page shows results from `backend/benchmark.py`. Cards and the table fill in once the results are available."}
      </p>

      <div className={ready ? "banner ok" : "banner wait"}>
        {ready
          ? "Benchmark module is ready. Results were loaded from `benchmarks/results/summary.json`."
          : "Benchmark results are not available. Start the API and run the benchmark first."}
      </div>

      <div className="module-grid">
        {SLOTS.map((slot) => (
          <article key={slot.key} className="module-card">
            <span className={ready ? "pill ok-pill" : "pill muted-pill"}>
              {ready ? "Ready" : "Waiting"}
            </span>
            <h3>{slot.title}</h3>
            <p>{slot.note}</p>
            <strong className="metric">{cardMetrics[slot.key] || "—"}</strong>
          </article>
        ))}
      </div>

      <div className="table-card">
        <h3>Results table</h3>
        <table>
          <thead>
            <tr>
              <th>Run</th>
              <th>Images</th>
              <th>Detections</th>
              <th>Avg. score</th>
              <th>Time</th>
            </tr>
          </thead>
          <tbody>
            {rows.length === 0 ? (
              <tr>
                <td colSpan="5">
                  No records yet. Output from `benchmarks/results` will appear here.
                </td>
              </tr>
            ) : (
              rows.map((row) => (
                <tr key={row.key}>
                  <td>{row.label}</td>
                  <td>{row.images_tested}</td>
                  <td>
                    {row.total_faces_detected} (
                    {(row.retention_vs_baseline * 100).toFixed(1)}%)
                  </td>
                  <td>{row.avg_score.toFixed(3)}</td>
                  <td>{row.avg_latency_ms.toFixed(2)} ms</td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </main>
  );
}
