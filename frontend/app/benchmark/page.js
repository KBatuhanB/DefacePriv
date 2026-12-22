"use client";

import { useEffect, useMemo, useState } from "react";
import { API, getModules } from "../../lib/api";

const SLOTS = [
  { key: "lighting", title: "Işık", note: "Aydınlık / loş / karşı ışık" },
  { key: "angle", title: "Açı", note: "Önden, yandan, eğik yüz" },
  { key: "resolution", title: "Çözünürlük", note: "Düşük, HD, yüksek çözünürlük" },
  { key: "baseline", title: "WIDER FACE", note: "Alt küme doğruluk özeti" },
];

const SCENARIO_LABELS = {
  baseline: "Baseline (Orijinal)",
  lighting_dark: "Işık · Karanlık (0.4x)",
  lighting_bright: "Işık · Parlak (1.6x)",
  angle_15deg: "Açı · 15°",
  angle_30deg: "Açı · 30°",
  resolution_50pct: "Çözünürlük · %50",
  resolution_25pct: "Çözünürlük · %25",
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
      return `%${(avg * 100).toFixed(1)}`;
    };

    const baseline = rows.find((r) => r.key === "baseline");

    return {
      lighting: avgRetention("lighting"),
      angle: avgRetention("angle"),
      resolution: avgRetention("resolution"),
      baseline: baseline
        ? `%${(baseline.detection_rate * 100).toFixed(1)} (${baseline.total_faces_detected} yüz)`
        : "—",
    };
  }, [rows]);

  return (
    <main className="wrap page">
      <h1>Yüz tespit benchmark</h1>
      <p className="lead">
        {data?.model
          ? `Model: YuNet· Toplam ${data.total_images} test görseli.`
          : "Bu sayfa `backend/benchmark.py` sonuçları için hazırlandı. Ölçümler bağlanınca kartlar ve tablo dolacak."}
      </p>

      <div className={ready ? "banner ok" : "banner wait"}>
        {ready
          ? "Benchmark modülü hazır. Sonuçlar `benchmarks/results/summary.json` dosyasından yüklendi."
          : "Hata"}
      </div>

      <div className="module-grid">
        {SLOTS.map((slot) => (
          <article key={slot.key} className="module-card">
            <span className={ready ? "pill ok-pill" : "pill muted-pill"}>
              {ready ? "Hazır" : "Bekliyor"}
            </span>
            <h3>{slot.title}</h3>
            <p>{slot.note}</p>
            <strong className="metric">{cardMetrics[slot.key] || "—"}</strong>
          </article>
        ))}
      </div>

      <div className="table-card">
        <h3>Sonuç tablosu</h3>
        <table>
          <thead>
            <tr>
              <th>Koşu</th>
              <th>Örnek</th>
              <th>Tespit</th>
              <th>Ort. skor</th>
              <th>Süre</th>
            </tr>
          </thead>
          <tbody>
            {rows.length === 0 ? (
              <tr>
                <td colSpan="5">
                  Henüz kayıt yok. `benchmarks/results` çıktısı buraya bağlanacak.
                </td>
              </tr>
            ) : (
              rows.map((row) => (
                <tr key={row.key}>
                  <td>{row.label}</td>
                  <td>{row.images_tested}</td>
                  <td>
                    {row.total_faces_detected} (%
                    {(row.retention_vs_baseline * 100).toFixed(1)})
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