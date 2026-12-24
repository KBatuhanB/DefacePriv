import Link from "next/link";

const STEPS = [
  { n: "01", t: "Upload", d: "Drop an image or video into the studio." },
  { n: "02", t: "Detect", d: "Faces are found with YuNet, plates with YOLOv8-ALPR." },
  { n: "03", t: "Track", d: "In videos, faces are followed from frame to frame." },
  { n: "04", t: "Hide", d: "Filters are applied only inside the detected boxes." },
];

export default function HomePage() {
  return (
    <main>
      <section className="hero wrap">
        <p className="eyebrow">Privacy protection platform</p>
        <h1>Hide faces and license plates. Keep the background the same.</h1>
        <p className="lead">
          DefacePriv automatically hides identity clues in media for KVKK and GDPR.
          Detection, tracking and region filters work in one flow.
        </p>
        <div className="hero-actions">
          <Link href="/studio" className="btn btn-primary">
            Open studio
          </Link>
          <Link href="/pipeline" className="btn btn-ghost">
            See the pipeline
          </Link>
        </div>
        <div className="hero-stats">
          <div>
            <strong>2</strong>
            <span>target classes: faces and plates</span>
          </div>
          <div>
            <strong>3</strong>
            <span>hiding filters</span>
          </div>
          <div>
            <strong>ROI</strong>
            <span>only the detected region</span>
          </div>
        </div>
      </section>

      <section className="wrap section">
        <div className="section-head">
          <p className="eyebrow">Flow</p>
          <h2>Anonymous output in four steps</h2>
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
          <p className="eyebrow">Standard</p>
          <h2>Hide identity, leave the scene intact</h2>
          <p className="lead">
            Gaussian blur, adaptive mosaic and anisotropic diffusion are applied only
            to the boxes that were found. Strength is set in the studio, and the
            result can be previewed and downloaded.
          </p>
        </div>
        <ul className="check-list">
          <li>Image and video support</li>
          <li>Live preview and job progress</li>
          <li>Face tracking status in the studio</li>
          <li>Benchmark page for face detection tests</li>
        </ul>
      </section>
    </main>
  );
}
