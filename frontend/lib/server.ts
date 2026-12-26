import "server-only";
export const sessionCookie = "blindspot_session";
export function apiOrigin() {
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
