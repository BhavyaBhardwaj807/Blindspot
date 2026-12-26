const id = "[a-zA-Z0-9_-]{1,100}";
const getRoutes = [
  "auth/me", "workspace/(?:summary|datasets|experiments|policy-index|evaluation-options)", "workspace/datasets/"+id,
  "policies(?:/"+id+"(?:/versions)?)?", "policy-versions/"+id+"(?:/(?:rules|evidence))?",
  "audit/experiments/"+id+"(?:/units)?", "audit/datasets/"+id+"/export",
  "models(?:/providers)?",
  "experiments/"+id+"/(?:runs|events|progress|responses|findings|comparison/"+id+")",
  "evaluations(?:/"+id+"(?:/progress)?)?", "findings(?:/"+id+"(?:/(?:evidence|reviews))?)?",
  "model-responses/"+id+"(?:/evaluation)?", "counterfactuals/"+id+"/evaluation",
];
const postRoutes = [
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
