const TOKEN_KEY = "hr_analytics_token";
const COMPANY_KEY = "hr_analytics_company_id";

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token: string | null): void {
  if (token) localStorage.setItem(TOKEN_KEY, token);
  else localStorage.removeItem(TOKEN_KEY);
}

export function getActiveCompanyId(): string | null {
  return localStorage.getItem(COMPANY_KEY);
}

export function setActiveCompanyId(id: string | number | null): void {
  if (id !== null && id !== "") localStorage.setItem(COMPANY_KEY, String(id));
  else localStorage.removeItem(COMPANY_KEY);
}

function withCompanyParam(path: string): string {
  const cid = getActiveCompanyId();
  if (!cid || path.includes("company_id=")) return path;
  const sep = path.includes("?") ? "&" : "?";
  return `${path}${sep}company_id=${encodeURIComponent(cid)}`;
}

export async function apiRequest<T = any>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getToken();
  const headers = new Headers(options.headers || {});
  if (token) headers.set("Authorization", `Bearer ${token}`);
  if (!(options.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  const res = await fetch(withCompanyParam(path), { ...options, headers });
  if (!res.ok) {
    let msg = `Request failed (${res.status})`;
    try {
      const err = await res.json();
      msg = err.detail || msg;
    } catch {}
    throw new Error(msg);
  }
  const ct = res.headers.get("content-type") || "";
  if (ct.includes("application/json")) return res.json();
  return (await res.blob()) as unknown as T;
}

export async function downloadFile(path: string, filename: string): Promise<void> {
  const blob = await apiRequest<Blob>(path);
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}
