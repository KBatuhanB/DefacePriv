export const API = "http://127.0.0.1:8000";

export async function getHealth() {
  const res = await fetch(`${API}/health`);
  if (!res.ok) throw new Error("API is not responding.");
  return res.json();
}

export async function getModules() {
  const res = await fetch(`${API}/modules`);
  if (!res.ok) throw new Error("Could not read module status.");
  return res.json();
}

export async function createJob(file, method, strength) {
  const body = new FormData();
  body.append("file", file);
  body.append("method", method);
  body.append("strength", String(strength));
  const res = await fetch(`${API}/jobs`, { method: "POST", body });
  const data = await res.json();
  if (!res.ok) throw new Error(data.detail || "Upload failed.");
  return data;
}

export async function getJob(jobId) {
  const res = await fetch(`${API}/jobs/${jobId}`);
  const data = await res.json();
  if (!res.ok) throw new Error(data.detail || "Job not found.");
  return data;
}
