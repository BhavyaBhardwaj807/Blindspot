const id = "[a-zA-Z0-9_-]{1,100}";

// Permit the two local names used by the Windows launcher, on the configured
// port only. Remote deployments retain their single configured origin.
export function trustedWebOrigin(origin: string | null, configured: string) {
  if (!origin) return false;
  try {
    const base = new URL(configured);
    const candidate = new URL(origin);
    if (!["http:", "https:"].includes(base.protocol) || origin !== candidate.origin) return false;
    if (candidate.origin === base.origin) return true;
    const local = ["localhost", "127.0.0.1"];
    return base.protocol === "http:" && local.includes(base.hostname) &&
      local.includes(candidate.hostname) && candidate.protocol === base.protocol &&
      candidate.port === base.port;
  } catch { return false; }
}
const getRoutes = [
  "interpretation-reviews/(?:queue|"+id+"/(?:blind|compare))",
  "analytics/(?:overview|metrics|heatmap|responses|models|matched-models|counterfactuals|comparison-members|findings|coverage|operations)", "reports(?:/"+id+"(?:/(?:status|download))?)?",
  "auth/me", "workspace/(?:summary|datasets|experiments|policy-index|evaluation-options|pilot-preview)", "workspace/datasets/"+id,
  "policies(?:/"+id+"(?:/versions)?)?", "policy-versions/"+id+"(?:/(?:rules|evidence))?",
  "audit/experiments/"+id+"(?:/units)?", "audit/datasets/"+id+"/export",
  "models(?:/providers)?",
  "experiments/"+id+"/(?:runs|events|progress|responses|findings|comparison/"+id+")",
  "evaluations(?:/"+id+"(?:/progress)?)?", "findings(?:/"+id+"(?:/(?:evidence|reviews))?)?",
  "model-responses/"+id+"(?:/evaluation)?", "counterfactuals/"+id+"/evaluation",
];
const postRoutes = [
  "interpretation-reviews/(?:assign|"+id+"/(?:independent|adjudicate|verify-policy))",
  "reports(?:/preview)?",
  "auth/(?:login|register|logout)",
  "audit/datasets(?:/combine|/"+id+"/(?:validate|freeze|versions|scenarios|counterfactuals))?",
  "audit/experiments(?:/preview|/"+id+"/(?:validate|plan|clone|archive))?",
  "experiments/"+id+"/(?:execution-preview|start|cancel)",
  "evaluations", "findings/"+id+"/review", "admin/policy-versions/"+id+"/(?:submit-review|verify)",
];
export function allowed(method: string, path: string) {
  const routes = method === "GET" ? getRoutes : method === "POST" ? postRoutes : [];
  return routes.some((route) => new RegExp("^(?:" + route + ")$").test(path));
}
export function safeHref(value: string | null | undefined) {
  if (!value) return null;
  try {
    const url = new URL(value);
    return ["https:", "http:"].includes(url.protocol) && !url.username && !url.password ? url.href : null;
  } catch { return null; }
}
export function highlight(text: string, span?: { start: number; end: number; text: string } | null) {
  if (!span || !Number.isInteger(span.start) || !Number.isInteger(span.end) || span.start < 0 || span.end <= span.start) return null;
  const points = Array.from(text);
  if (span.end > points.length || points.slice(span.start, span.end).join("") !== span.text) return null;
  return { before: points.slice(0, span.start).join(""), match: span.text, after: points.slice(span.end).join("") };
}
