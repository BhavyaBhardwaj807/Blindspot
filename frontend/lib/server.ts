import "server-only";
export const sessionCookie = "blindspot_session";
export function webOrigin(fallback: string) {
  const configured = process.env.BLINDSPOT_WEB_ORIGIN;
  if (process.env.BLINDSPOT_PRODUCTION === "true" && !configured) {
    throw new Error("Production requires a configured web origin");
  }
  const origin = new URL(configured || fallback);
  if (origin.username || origin.password || origin.pathname !== "/" || origin.search || origin.hash ||
      (process.env.BLINDSPOT_PRODUCTION === "true" && origin.protocol !== "https:")) {
    throw new Error("Invalid web origin");
  }
  return origin.origin;
}
export function apiOrigin() {
  if (process.env.BLINDSPOT_PRODUCTION === "true" && !process.env.BLINDSPOT_API_ORIGIN) {
    throw new Error("Production requires a configured API origin");
  }
  const configured = new URL(process.env.BLINDSPOT_API_ORIGIN || "http://127.0.0.1:8000");
  if (!["http:", "https:"].includes(configured.protocol) || configured.username || configured.password ||
      configured.pathname !== "/" || configured.search || configured.hash) throw new Error("Invalid API origin");
  return configured.origin;
}
export function secureCookies(webOrigin: string) {
  const url = new URL(webOrigin);
  return url.protocol === "https:" || process.env.BLINDSPOT_SECURE_COOKIES === "true" ||
    !["127.0.0.1", "localhost", "[::1]"].includes(url.hostname);
}
