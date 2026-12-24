"use client";

import { useEffect, useMemo, useState } from "react";
import { API, createJob, getHealth, getJob, getModules } from "../../lib/api";

const FILTERS = [
  {
    id: "gaussian",
    title: "Gaussian blur",
    text: "Weighted average of nearby pixels. Soft, natural hiding.",
  },
  {
    id: "mosaic",
    title: "Adaptive mosaic",
    text: "Pixelation by block average. Higher strength means bigger blocks.",
  },
  {
    id: "anisotropic",
    title: "Anisotropic diffusion",
    text: "Spreads on flat areas, slows at edges. Needs more rounds to hide text.",
  },
];

export default function StudioPage() {
  const [file, setFile] = useState(null);
  const [localUrl, setLocalUrl] = useState("");
  const [method, setMethod] = useState("gaussian");
  const [strength, setStrength] = useState(15);
  const [drag, setDrag] = useState(false);
  const [jobId, setJobId] = useState("");
  const [job, setJob] = useState(null);
  const [error, setError] = useState("");
  const [apiOk, setApiOk] = useState(null);
  const [modules, setModules] = useState(null);
  const [compare, setCompare] = useState(50);
  const [busy, setBusy] = useState(false);

  const isVideo = file?.type?.startsWith("video/") || job?.kind === "video";
  const previewUrl =
    jobId && job?.has_preview ? `${API}/jobs/${jobId}/preview?t=${job.progress}` : "";
  const originalUrl =
    jobId && job?.has_original ? `${API}/jobs/${jobId}/original` : localUrl;
  const videoUrl =
    jobId && job?.status === "done" && isVideo ? `${API}/jobs/${jobId}/video` : "";

  useEffect(() => {
    getHealth()
      .then(() => setApiOk(true))
      .catch(() => setApiOk(false));
    getModules()
      .then(setModules)
      .catch(() => setModules(null));
  }, []);

  useEffect(() => {
    if (!file) {
      setLocalUrl("");
      return;
    }
    const url = URL.createObjectURL(file);
    setLocalUrl(url);
    return () => URL.revokeObjectURL(url);
  }, [file]);

  useEffect(() => {
    if (!jobId) return;
    const timer = setInterval(async () => {
      try {
        const data = await getJob(jobId);
        setJob(data);
        if (data.status === "done" || data.status === "error") {
          setBusy(false);
          clearInterval(timer);
        }
        if (data.status === "error") setError(data.error || "Processing failed.");
      } catch (err) {
        setError(err.message);
        setBusy(false);
        clearInterval(timer);
      }
    }, 600);
    return () => clearInterval(timer);
  }, [jobId]);

  const statusLabel = useMemo(() => {
    if (!job) return "Ready";
    if (job.status === "queued") return "Queued";
    if (job.status === "running") return `Processing · ${job.progress}%`;
    if (job.status === "done") return "Done";
    if (job.status === "error") return "Error";
    return job.status;
  }, [job]);

  function pickFile(next) {
    if (!next) return;
    setFile(next);
    setJob(null);
    setJobId("");
    setError("");
  }

  async function onSubmit(e) {
    e.preventDefault();
    if (!file || busy) return;
    setBusy(true);
    setError("");
    setJob(null);
    try {
      const data = await createJob(file, method, strength);
      setJobId(data.job_id);
    } catch (err) {
      setBusy(false);
      setError(err.message);
    }
  }

  return (
    <main className="wrap page studio">
      <div className="studio-head">
        <div>
          <p className="eyebrow">Workspace</p>
          <h1>Anonymization studio</h1>
        </div>
        <div className={`status-chip ${apiOk ? "ok" : "bad"}`}>
          API {apiOk === null ? "checking" : apiOk ? "connected" : "offline"}
        </div>
      </div>

      <div className="studio-grid">
        <form className="panel" onSubmit={onSubmit}>
          <div
            className={drag ? "drop drag" : "drop"}
            onDragOver={(e) => {
              e.preventDefault();
              setDrag(true);
            }}
            onDragLeave={() => setDrag(false)}
            onDrop={(e) => {
              e.preventDefault();
              setDrag(false);
              pickFile(e.dataTransfer.files?.[0]);
            }}
          >
            <strong>Drag and drop media, or choose a file</strong>
            <p>JPG, PNG, WEBP, MP4, AVI, MOV</p>
            <input
              type="file"
              accept="image/*,video/*"
              onChange={(e) => pickFile(e.target.files?.[0] || null)}
            />
            {file && (
              <div className="file-meta">
                <span>{file.name}</span>
                <span>{(file.size / 1024 / 1024).toFixed(2)} MB</span>
              </div>
            )}
          </div>

          <p className="label">Hiding method</p>
          <div className="filter-list">
            {FILTERS.map((item) => (
              <button
                type="button"
                key={item.id}
                className={method === item.id ? "filter-card active" : "filter-card"}
                onClick={() => setMethod(item.id)}
              >
                <strong>{item.title}</strong>
                <span>{item.text}</span>
              </button>
            ))}
          </div>

          <label className="label" htmlFor="strength">
            Strength · {strength}
          </label>
          <input
            id="strength"
            type="range"
            min="1"
            max="40"
            value={strength}
            onChange={(e) => setStrength(Number(e.target.value))}
          />

          <button className="btn btn-primary wide" type="submit" disabled={!file || busy}>
            {busy ? "Processing..." : "Anonymize"}
          </button>
          {error && <p className="error">{error}</p>}
        </form>

        <section className="panel preview-panel">
          <div className="preview-top">
            <h2>Preview</h2>
            <span>{statusLabel}</span>
          </div>

          {job?.status === "running" && (
            <div className="progress">
              <i style={{ width: `${job.progress || 8}%` }} />
            </div>
          )}

          <div className="stage">
            {!file && <p className="empty">Choose an image or video first.</p>}

            {file && !previewUrl && localUrl && !isVideo && (
              <img src={localUrl} alt="Uploaded image" />
            )}
            {file && !previewUrl && localUrl && isVideo && (
              <video src={localUrl} controls />
            )}

            {previewUrl && originalUrl && !isVideo && (
              <div className="compare">
                <img src={previewUrl} alt="Anonymized result" />
                <img
                  className="compare-before"
                  src={originalUrl}
                  alt="Original"
                  style={{ clipPath: `inset(0 ${100 - compare}% 0 0)` }}
                />
                <input
                  type="range"
                  min="0"
                  max="100"
                  value={compare}
                  onChange={(e) => setCompare(Number(e.target.value))}
                />
              </div>
            )}

            {isVideo && videoUrl && <video src={videoUrl} controls />}
            {isVideo && !videoUrl && previewUrl && (
              <img src={previewUrl} alt="Video preview" />
            )}
          </div>

          <div className="stat-row">
            <Stat
              label="Faces"
              value={job ? job.face_count : "—"}
              hint={modules?.face ? "YuNet ready" : "Face module not ready"}
            />
            <Stat
              label="Plates"
              value={job ? job.plate_count : "—"}
              hint="YOLOv8-ALPR"
            />
            <Stat
              label="Tracking"
              value={
                job?.kind === "video"
                  ? job.track_ready
                    ? "On"
                    : "Waiting"
                  : "Video"
              }
              hint={modules?.tracking ? "Tracker ready" : "Tracker not ready"}
            />
            <Stat
              label="Frames"
              value={job?.frames || (isVideo ? "…" : "1")}
              hint={job?.kind || "media"}
            />
          </div>

          {job?.detections?.length > 0 && (
            <ul className="detect-list">
              {job.detections.map((box, i) => (
                <li key={`${box.label}-${i}`}>
                  <b>{box.label === "face" ? "Face" : "Plate"}</b>
                  <span>
                    {box.w}×{box.h}px · score {box.score}
                  </span>
                </li>
              ))}
            </ul>
          )}

          {job?.status === "done" && (
            <a className="btn btn-primary wide" href={`${API}/jobs/${jobId}/download`}>
              Download result
            </a>
          )}
        </section>
      </div>
    </main>
  );
}

function Stat({ label, value, hint }) {
  return (
    <div className="stat">
      <span>{label}</span>
      <strong>{value}</strong>
      <small>{hint}</small>
    </div>
  );
}
