const MODULES = [
  {
    owner: "Person 1",
    title: "Face detection",
    file: "backend/face.py",
    text: "YuNet returns face box coordinates. The face counter in the studio uses this module.",
  },
  {
    owner: "Person 1",
    title: "Video tracking",
    file: "backend/tracking.py",
    text: "Lucas-Kanade tracking keeps the face hidden when the detector misses a frame.",
  },
  {
    owner: "Person 2",
    title: "Plate detection",
    file: "backend/plate.py",
    text: "YOLOv8-ALPR finds license plate boxes on every frame.",
  },
  {
    owner: "Person 2",
    title: "Region filter",
    file: "backend/filters.py",
    text: "Gaussian, mosaic and anisotropic diffusion are written only inside the boxes.",
  },
];

export default function PipelinePage() {
  return (
    <main className="wrap page">
      <p className="eyebrow">Architecture</p>
      <h1>Pipeline</h1>
      <p className="lead">
        The studio talks to FastAPI. The API calls detection and filters in order through the pipeline.
      </p>

      <div className="flow">
        <div>Studio</div>
        <span>→</span>
        <div>FastAPI</div>
        <span>→</span>
        <div>Pipeline</div>
        <span>→</span>
        <div>Output</div>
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
