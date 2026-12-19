"use client";

import { useEffect, useState } from "react";
import { getModules } from "../../lib/api";

const SLOTS = [
  { key: "light", title: "Işık", note: "Aydınlık / loş / karşı ışık" },
  { key: "angle", title: "Açı", note: "Önden, yandan, eğik yüz" },
  { key: "res", title: "Çözünürlük", note: "Düşük, HD, yüksek çözünürlük" },
  { key: "wider", title: "WIDER FACE", note: "Alt küme doğruluk özeti" },
];

export default function BenchmarkPage() {
  const [ready, setReady] = useState(false);

  useEffect(() => {
    getModules()
      .then((data) => setReady(Boolean(data.benchmark)))
      .catch(() => setReady(false));
  }, []);

  return (
    <main className="wrap page">
      <p className="eyebrow">Kişi 1</p>
      <h1>Yüz tespit benchmark</h1>
      <p className="lead">
        Bu sayfa `backend/benchmark.py` sonuçları için hazırlandı. Ölçümler bağlanınca
        kartlar ve tablo dolacak.
      </p>

      <div className={ready ? "banner ok" : "banner wait"}>
        {ready
          ? "Benchmark modülü hazır."
          : "Benchmark henüz bağlı değil. Kişi 1 ölçümleri ekleyince bu alan güncellenir."}
      </div>

      <div className="module-grid">
        {SLOTS.map((slot) => (
          <article key={slot.key} className="module-card">
            <span className="pill muted-pill">Bekliyor</span>
            <h3>{slot.title}</h3>
            <p>{slot.note}</p>
            <strong className="metric">—</strong>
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
            <tr>
              <td colSpan="5">Henüz kayıt yok. `benchmarks/results` çıktısı buraya bağlanacak.</td>
            </tr>
          </tbody>
        </table>
      </div>
    </main>
  );
}
