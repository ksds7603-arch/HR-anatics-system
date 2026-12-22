import React, { useEffect, useRef, useState } from "react";
import { apiRequest } from "../api/client";

export function CameraAnalysisPage() {
  const [cameras, setCameras] = useState<any[]>([]);
  const [summaries, setSummaries] = useState<any[]>([]);
  const [employees, setEmployees] = useState<any[]>([]);
  const [form, setForm] = useState({ name: "", work_zone: "", zone_type: "factory", protocol: "RTSP", stream_url: "local://0" });
  const [frameCamId, setFrameCamId] = useState("");
  const [frameEmpId, setFrameEmpId] = useState("");
  const [frameFile, setFrameFile] = useState<File | null>(null);
  const [webcamActive, setWebcamActive] = useState(false);
  const [autoCapture, setAutoCapture] = useState(false);
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const streamRef = useRef<MediaStream | null>(null);

  const load = async () => {
    const [c, s, e] = await Promise.all([apiRequest("/api/cameras"), apiRequest("/api/cameras/summaries"), apiRequest("/api/employees")]);
    setCameras(c);
    setSummaries(s);
    setEmployees(e.items);
    if (!frameCamId && c.length) setFrameCamId(String(c[0].id));
  };

  useEffect(() => {
    load();
    return () => {
      streamRef.current?.getTracks().forEach((t) => t.stop());
    };
  }, []);

  useEffect(() => {
    if (!webcamActive || !autoCapture || !frameCamId) return;
    const timer = window.setInterval(() => { captureLiveFrame(); }, 5000);
    return () => window.clearInterval(timer);
  }, [webcamActive, autoCapture, frameCamId, frameEmpId]);

  const addCam = async (e: React.FormEvent) => {
    e.preventDefault();
    setErr("");
    await apiRequest("/api/cameras", { method: "POST", body: JSON.stringify(form) });
    setForm({ name: "", work_zone: "", zone_type: "factory", protocol: "RTSP", stream_url: "local://0" });
    load();
  };

  const quickRegisterLocalCam = async () => {
    const created = await apiRequest("/api/cameras", {
      method: "POST",
      body: JSON.stringify({
        name: "Local PC Webcam",
        work_zone: "Workstation Zone",
        zone_type: "office",
        protocol: "LOCAL",
        stream_url: "local://0",
      }),
    });
    setFrameCamId(String(created.id));
    setMsg("Local webcam camera registered.");
    load();
  };

  const testCam = async (id: number) => {
    const res = await apiRequest(`/api/cameras/${id}/test`, { method: "POST" });
    setMsg(`Camera #${id} connection test: ${res.status} (${res.reason || "reachable"})`);
    load();
  };

  const captureDevice = async (id: number) => {
    setErr("");
    try {
      const qs = frameEmpId ? `?employee_id=${frameEmpId}` : "";
      const res = await apiRequest(`/api/cameras/${id}/capture-local${qs}`, { method: "POST" });
      setMsg(`OpenCV device capture analyzed: ${res.cv_result.activity_type} (confidence ${res.cv_result.confidence})`);
      load();
    } catch (e: any) {
      setErr(e.message);
    }
  };

  const startWebcam = async () => {
    setErr("");
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ video: true, audio: false });
      streamRef.current = stream;
      if (videoRef.current) videoRef.current.srcObject = stream;
      setWebcamActive(true);
      setMsg("Live local camera started (video stays local; only captured frames are analyzed).");
    } catch (e: any) {
      setErr(`Unable to start browser webcam: ${e.message}`);
    }
  };

  const stopWebcam = () => {
    setAutoCapture(false);
    streamRef.current?.getTracks().forEach((t) => t.stop());
    streamRef.current = null;
    if (videoRef.current) videoRef.current.srcObject = null;
    setWebcamActive(false);
  };

  const captureLiveFrame = async () => {
    if (!videoRef.current || !canvasRef.current || !frameCamId) return;
    const v = videoRef.current;
    const c = canvasRef.current;
    c.width = v.videoWidth || 640;
    c.height = v.videoHeight || 480;
    const ctx = c.getContext("2d");
    if (!ctx) return;
    ctx.drawImage(v, 0, 0, c.width, c.height);
    const blob = await new Promise<Blob | null>((resolve) => c.toBlob(resolve, "image/png"));
    if (!blob) return;
    const fd = new FormData();
    fd.append("file", new File([blob], "live_webcam.png", { type: "image/png" }));
    const qs = frameEmpId ? `?employee_id=${frameEmpId}` : "";
    const res = await apiRequest(`/api/cameras/${frameCamId}/analyze-frame${qs}`, { method: "POST", body: fd });
    setMsg(`Live Frame CV Result: ${res.cv_result.activity_type} (confidence ${res.cv_result.confidence}, facial recognition: ${String(res.cv_result.facial_recognition_executed)})`);
    load();
  };

  const analyzeFrame = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!frameFile || !frameCamId) return;
    const fd = new FormData();
    fd.append("file", frameFile);
    const qs = frameEmpId ? `?employee_id=${frameEmpId}` : "";
    const res = await apiRequest(`/api/cameras/${frameCamId}/analyze-frame${qs}`, { method: "POST", body: fd });
    setMsg(`Privacy-Safe CV Result: ${res.cv_result.activity_type} (confidence ${res.cv_result.confidence}, facial recognition: ${String(res.cv_result.facial_recognition_executed)})`);
    load();
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
      <h2 style={{ margin: 0 }}>Local & IP Camera Analysis (Modular)</h2>
      <div className="alert alert-info">
        <strong>Privacy Safeguard:</strong> Facial recognition and emotion detection are disabled by default. All camera summaries are stored locally and treated strictly as supporting evidence alongside task records.
      </div>
      {err && <div className="alert alert-error">{err}</div>}
      {msg && <div className="alert">{msg}</div>}

      <div className="card">
        <div className="card-title">
          <span>Live Local Webcam Capture & OpenCV Activity Analysis</span>
          {!cameras.length && <button className="btn btn-sm" onClick={quickRegisterLocalCam}>Quick Register Local Camera</button>}
        </div>
        <div className="flex-row" style={{ marginBottom: 12 }}>
          <select className="select" style={{ maxWidth: 240 }} value={frameCamId} onChange={(e) => setFrameCamId(e.target.value)}>
            <option value="">Select Camera</option>
            {cameras.map((c) => <option key={c.id} value={c.id}>{c.name} ({c.work_zone})</option>)}
          </select>
          <select className="select" style={{ maxWidth: 240 }} value={frameEmpId} onChange={(e) => setFrameEmpId(e.target.value)}>
            <option value="">Zone Only</option>
            {employees.map((e) => <option key={e.id} value={e.id}>{e.employee_code} — {e.full_name}</option>)}
          </select>
          {!webcamActive ? (
            <button className="btn" onClick={startWebcam}>Start Live Webcam</button>
          ) : (
            <>
              <button className="btn" disabled={!frameCamId} onClick={captureLiveFrame}>Capture & Analyze Live Frame</button>
              <button className="btn btn-secondary" onClick={stopWebcam}>Stop Webcam</button>
              <label className="flex-row" style={{ fontSize: 13 }}>
                <input type="checkbox" checked={autoCapture} onChange={(e) => setAutoCapture(e.target.checked)} />
                Auto-analyze every 5s
              </label>
            </>
          )}
        </div>
        <video ref={videoRef} autoPlay playsInline muted style={{ width: "100%", maxWidth: 480, borderRadius: 8, background: "#0f172a", display: webcamActive ? "block" : "none" }} />
        <canvas ref={canvasRef} style={{ display: "none" }} />
      </div>

      <div className="grid grid-2">
        <div className="card">
          <div className="card-title">Register Local / Wireless IP Camera</div>
          <form onSubmit={addCam} className="form-grid">
            <div className="field"><label>Camera Name</label><input className="input" required value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} placeholder="Line 1 Cam" /></div>
            <div className="field"><label>Work Zone</label><input className="input" required value={form.work_zone} onChange={(e) => setForm({ ...form, work_zone: e.target.value })} placeholder="Assembly Line A" /></div>
            <div className="field">
              <label>Zone Type</label>
              <select className="select" value={form.zone_type} onChange={(e) => setForm({ ...form, zone_type: e.target.value })}>
                <option value="factory">Factory</option><option value="warehouse">Warehouse</option><option value="office">Office (Authorized Only)</option>
              </select>
            </div>
            <div className="field"><label>Stream URL or local://0</label><input className="input" value={form.stream_url} onChange={(e) => setForm({ ...form, stream_url: e.target.value })} placeholder="local://0 or rtsp://..." /></div>
            <div style={{ display: "flex", alignItems: "flex-end" }}><button className="btn" type="submit">Register Camera</button></div>
          </form>
        </div>

        <div className="card">
          <div className="card-title">Upload Snapshot Frame (.png / .jpg)</div>
          <form onSubmit={analyzeFrame} className="form-grid">
            <div className="field"><label>Image Frame</label><input className="input" type="file" accept="image/*" onChange={(e) => setFrameFile(e.target.files?.[0] || null)} /></div>
            <div style={{ display: "flex", alignItems: "flex-end" }}><button className="btn" type="submit" disabled={!frameFile || !frameCamId}>Analyze Snapshot</button></div>
          </form>
        </div>
      </div>

      <div className="card">
        <div className="card-title">Registered Cameras ({cameras.length})</div>
        <div className="table-wrap">
          <table>
            <thead><tr><th>Name</th><th>Zone</th><th>Type</th><th>Protocol</th><th>Status</th><th>Actions</th></tr></thead>
            <tbody>
              {cameras.map((c) => (
                <tr key={c.id}>
                  <td>{c.name}</td><td>{c.work_zone}</td><td>{c.zone_type}</td><td>{c.protocol}</td>
                  <td><span className={`badge ${c.status === "online" ? "badge-success" : "badge-warning"}`}>{c.status}</span></td>
                  <td className="flex-row">
                    <button className="btn btn-secondary btn-sm" onClick={() => testCam(c.id)}>Test Stream</button>
                    <button className="btn btn-sm" onClick={() => captureDevice(c.id)}>Capture OpenCV Frame</button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <div className="card">
        <div className="card-title">Daily Supporting Activity Summaries ({summaries.length})</div>
        <div className="table-wrap">
          <table>
            <thead><tr><th>Date</th><th>Zone</th><th>Employee ID</th><th>Active Min</th><th>Work Cycles</th><th>Task-Relevant Ratio</th></tr></thead>
            <tbody>
              {summaries.map((s) => (
                <tr key={s.id}><td>{s.summary_date}</td><td>{s.work_zone}</td><td>{s.employee_id || "-"}</td><td>{s.active_minutes}</td><td>{s.work_cycle_count}</td><td>{s.task_relevant_ratio}</td></tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
