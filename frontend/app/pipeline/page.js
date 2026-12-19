const MODULES = [
  {
    owner: "Kişi 1",
    title: "Yüz tespiti",
    file: "backend/face.py",
    text: "YuNet ile yüz ROI koordinatları çıkarılır. Paneldeki yüz sayacı bu modüle bağlıdır.",
  },
  {
    owner: "Kişi 1",
    title: "Video takibi",
    file: "backend/tracking.py",
    text: "Lucas-Kanade veya SORT, kare atlamasında sansürün kopmasını engeller.",
  },
  {
    owner: "Kişi 2",
    title: "Plaka tespiti",
    file: "backend/plate.py",
    text: "YOLOv8-ALPR her karede plaka kutularını üretir.",
  },
  {
    owner: "Kişi 2",
    title: "Bölgesel filtre",
    file: "backend/filters.py",
    text: "Gaussian, mozaik ve anizotropik difüzyon yalnızca ROI içine yazılır.",
  },
];

export default function PipelinePage() {
  return (
    <main className="wrap page">
      <p className="eyebrow">Mimari</p>
      <h1>İşlem hattı</h1>
      <p className="lead">
        Panel FastAPI’ye bağlanır. API, pipeline üzerinden tespit ve filtreleri sırayla çağırır.
      </p>

      <div className="flow">
        <div>Stüdyo</div>
        <span>→</span>
        <div>FastAPI</div>
        <span>→</span>
        <div>Pipeline</div>
        <span>→</span>
        <div>Çıktı</div>
      </div>

      <div className="module-grid">
        {MODULES.map((mod) => (
          <article key={mod.title} className="module-card">
            <span className="pill">{mod.owner}</span>
            <h3>{mod.title}</h3>
            <code>{mod.file}</code>
            <p>{mod.text}</p>
          </article>
        ))}
      </div>
    </main>
  );
}
