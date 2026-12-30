import { NextRequest, NextResponse } from "next/server";
import { allowed, trustedWebOrigin } from "@/lib/proxy-policy";
import { apiOrigin, secureCookies, sessionCookie, webOrigin as configuredWebOrigin } from "@/lib/server";

export const dynamic = "force-dynamic";
const headers = { "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff" };
const failure = (status: number, message: string) => NextResponse.json({error:{message}}, {status, headers});

async function handle(request: NextRequest, context: {params: Promise<{path:string[]}>}) {
  const {path: parts} = await context.params;
  const path = parts.join("/");
  if (!allowed(request.method, path)) return failure(404, "Endpoint unavailable");
  let webOrigin: string;
  try { webOrigin = configuredWebOrigin(request.nextUrl.origin); }
  catch { return failure(503, "Web origin is not configured"); }
  if (request.method === "POST" && !trustedWebOrigin(request.headers.get("origin"), webOrigin)) {
    return failure(403, "This action must originate from the Blindspot workspace");
  }
  const cookieOptions = {httpOnly:true, sameSite:"lax" as const, secure:secureCookies(webOrigin), path:"/"};
  if (path === "auth/logout") {
    const response = NextResponse.json({signed_out:true}, {headers});
    response.cookies.set(sessionCookie,"",{...cookieOptions,maxAge:0});
    return response;
  }
  const publicAuth = path === "auth/login" || path === "auth/register";
  const session = request.cookies.get(sessionCookie)?.value;
  if (!publicAuth && !session) return failure(401, "Sign in to continue");
  const outgoing = new Headers();
  if (!publicAuth && session) outgoing.set("Authorization", "Bearer "+session);
  const cursor = request.headers.get("last-event-id");
  if (cursor && /^\d{1,19}$/.test(cursor) && path.endsWith("/events")) outgoing.set("Last-Event-ID", cursor);
  let body: string | undefined;
  if (request.method === "POST") {
    if (!request.headers.get("content-type")?.startsWith("application/json")) return failure(415, "Expected JSON");
    const reader = request.body?.getReader();
    if (!reader) return failure(400, "Expected a JSON body");
    const chunks: Uint8Array[] = [];
    let length = 0;
    try {
      while (true) {
        const chunk = await reader.read();
        if (chunk.done) break;
        length += chunk.value.length;
        if (length > 1048576) { await reader.cancel(); return failure(413, "Request is too large"); }
        chunks.push(chunk.value);
      }
      body = Buffer.concat(chunks).toString("utf8");
      JSON.parse(body);
    } catch { return failure(400, "Invalid JSON body"); }
    outgoing.set("Content-Type", "application/json");
  }
  try {
    const stream = path.endsWith("/events");
    const upstream = await fetch(apiOrigin() + "/api/" + path + request.nextUrl.search, {
      method:request.method, headers:outgoing, body, cache:"no-store", redirect:"error",
      signal: stream ? request.signal : AbortSignal.any([request.signal, AbortSignal.timeout(20000)]),
    });
    if (path === "auth/login" && upstream.ok) {
      const data: {access_token?: string} = await upstream.json();
      if (!data.access_token) return failure(502, "Sign-in response is incomplete");
      const response = NextResponse.json({signed_in:true}, {headers});
      response.cookies.set(sessionCookie, data.access_token, cookieOptions);
      return response;
    }
    const contentType = upstream.headers.get("content-type") || "";
    const download = /^reports\/[a-zA-Z0-9_-]+\/download$/.test(path);
    const attachment = download && upstream.ok ? upstream.headers.get("content-disposition") : null;
    const exportType = attachment && /^(application\/pdf|text\/csv)(;|$)/.test(contentType);
    if (upstream.status !== 204 && !contentType.includes("application/json") && !contentType.includes("text/event-stream") && !exportType)
      return failure(502, "Unexpected backend response");
    const response = new NextResponse(upstream.body, {status:upstream.status,headers:{
      ...headers, ...(contentType ? {"Content-Type":contentType} : {}),
      ...(attachment ? {"Content-Disposition":attachment} : {}),
      ...(stream ? {"X-Accel-Buffering":"no"} : {}),
    }});
    if (upstream.status === 401 && !publicAuth) response.cookies.set(sessionCookie,"",{...cookieOptions,maxAge:0});
    return response;
  } catch { return failure(503, "The Blindspot API is unavailable. Check the backend and try again."); }
}
export const GET = handle;
export const POST = handle;
