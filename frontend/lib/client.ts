import { useQuery } from "@tanstack/react-query";
export class ApiError extends Error { constructor(message: string, readonly status: number) { super(message); } }
export async function api<T>(path: string, options: RequestInit = {}): Promise<T> {
  const response = await fetch("/api/" + path, {
    ...options, headers: { ...(options.body ? {"Content-Type":"application/json"} : {}), ...options.headers },
    cache: "no-store",
  });
  if (!response.ok) {
    if (response.status === 401 && !path.startsWith("auth/") && typeof window !== "undefined") window.location.replace("/login?expired=1");
    const payload = await response.json().catch(() => null);
    throw new ApiError(payload?.error?.message || "Request could not be completed", response.status);
  }
  return response.status === 204 ? undefined as T : response.json();
}
export function post<T>(path: string, data: object = {}) { return api<T>(path, { method:"POST", body:JSON.stringify(data) }); }
export function useEndpoint<T>(path: string, enabled = true, interval?: number | false) {
  return useQuery({queryKey:[path], queryFn: ({signal}) => api<T>(path,{signal}), enabled, refetchInterval:interval});
}
export function query(params: Record<string,string|number|undefined>) {
  const result = new URLSearchParams();
  Object.entries(params).forEach(([key,value]) => { if (value !== undefined && value !== "") result.set(key,String(value)); });
  return result.toString();
}
