import Link from "next/link";

const STEPS = [
  { n: "01", t: "Yükle", d: "Görüntü veya video stüdyoya bırakılır." },
  { n: "02", t: "Tespit et", d: "Yüzler YuNet, plakalar YOLOv8-ALPR ile bulunur." },
  { n: "03", t: "Takip et", d: "Videoda yüzler kareler arasında izlenir." },
  { n: "04", t: "Sansürle", d: "Yalnızca ROI bölgelerine filtre uygulanır." },
];

export default function HomePage() {
  return (
    <main>
      <section className="hero wrap">
        <p className="eyebrow">Gizlilik koruma platformu</p>
        <h1>Yüzleri ve plakaları görünmez kılın. Arka plan aynı kalsın.</h1>
        <p className="lead">
          DefacePriv, KVKK ve GDPR için medyadaki kimlik izlerini otomatik kapatır.
          Tespit, takip ve bölgesel filtre tek akışta çalışır.
        </p>
        <div className="hero-actions">
          <Link href="/studio" className="btn btn-primary">
            Stüdyoyu aç
          </Link>
          <Link href="/pipeline" className="btn btn-ghost">
            İşlem hattını gör
          </Link>
        </div>
        <div className="hero-stats">
          <div>
            <strong>2</strong>
            <span>hedef sınıf: yüz ve plaka</span>
          </div>
          <div>
            <strong>3</strong>
            <span>sansür filtresi</span>
          </div>
          <div>
            <strong>ROI</strong>
            <span>yalnızca tespit edilen bölge</span>
          </div>
        </div>
      </section>

      <section className="wrap section">
        <div className="section-head">
          <p className="eyebrow">Akış</p>
          <h2>Dört adımda anonim çıktı</h2>
        </div>
        <div className="step-grid">
          {STEPS.map((step) => (
            <article key={step.n} className="step-card">
              <span>{step.n}</span>
              <h3>{step.t}</h3>
              <p>{step.d}</p>
            </article>
          ))}
        </div>
      </section>

      <section className="wrap section split">
        <div>
          <p className="eyebrow">Standart</p>
          <h2>Kimlik izi kalmasın, sahne bozulmasın</h2>
          <p className="lead">
            Gaussian blur, adaptif mozaik ve anizotropik difüzyon yalnızca bulunan
            kutulara uygulanır. Şiddet stüdyodan ayarlanır, sonuç önizlenir ve indirilir.
          </p>
        </div>
        <ul className="check-list">
          <li>Statik görüntü ve video desteği</li>
          <li>Canlı önizleme ve iş ilerlemesi</li>
          <li>Yüz takibi için hazır panel alanı</li>
          <li>Benchmark sayfası Kişi 1 sonuçlarına açık</li>
        </ul>
      </section>
    </main>
  );
}
