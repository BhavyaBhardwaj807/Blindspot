"use client";
import Link from "next/link";
import {useState} from "react";
import {ArrowRight,Plus} from "lucide-react";
import type {Experiment} from "@/lib/types";
import {useEndpoint} from "@/lib/client";
import {Badge,date,Empty,label,PageTitle,Pager,Panel,QueryState} from "@/components/ui";
type PilotPreview={status:string;profiles:number;models:string[];languages:string[];requests:number;
 max_attempts:number;automatic_retries:number;max_completion_tokens:number;timeout_seconds:number;
 concurrency:number;run_timeout_seconds:number;policy_status:string;independent_review:string;semantic_enabled:boolean};
function PilotPreviewPanel(){
 const q=useEndpoint<PilotPreview>("workspace/pilot-preview");
 return <Panel title="Exploratory development pilot"><QueryState q={q}>{q.data&&<div className="panel-body spaced">
 <p>Frozen planning snapshot. Open the controlled exploratory pilot in Experiments for execution results. Findings remain provisional.</p>
 <p>{q.data.profiles} profiles · {q.data.languages.join(", ")} · {q.data.requests} requests</p>
 <p>{q.data.models.join(" · ")}</p>
 <p>Maximum {q.data.max_attempts} attempts · {q.data.automatic_retries} retries · {q.data.max_completion_tokens} completion tokens · {q.data.timeout_seconds}s per request · concurrency {q.data.concurrency}</p>
 <p>Policy {q.data.policy_status} · independent review {q.data.independent_review} · semantic evaluation disabled.</p>
 </div>}</QueryState></Panel>;
}
export default function ArenaList(){const [offset,setOffset]=useState(0),q=useEndpoint<Experiment[]>("workspace/experiments?limit=20&offset="+offset);
 return <><PageTitle kicker="Execution workspace" title="Model Arena" description="Inspect execution runs, compare stored responses and start evaluations." action={<Link className="button primary" href="/audit-lab"><Plus size={16}/> New experiment</Link>}/><PilotPreviewPanel/><Panel title="Experiments"><QueryState q={q}>{q.data?.length?<div className="table-wrap"><table><thead><tr><th>Experiment</th><th>Strategy</th><th>Models</th><th>Requests</th><th>Plan</th><th>Created</th><th>Open</th></tr></thead><tbody>{q.data.map(r=><tr key={r.id}><td><Link href={"/arena/"+r.id}>{r.name}</Link></td><td>{label(r.prompt_strategy)}</td><td>{r.models.join(", ")}</td><td>{r.jobs}</td><td><Badge value={r.lifecycle}/></td><td>{date(r.created_at)}</td><td><Link className="text-button" aria-label={"Open "+r.name} href={"/arena/"+r.id}><ArrowRight size={15}/></Link></td></tr>)}</tbody></table></div>:<Empty title="No experiments"><Link className="text-button" href="/audit-lab">Configure an experiment</Link></Empty>}<Pager offset={offset} limit={20} count={q.data?.length||0} onPage={setOffset}/></QueryState></Panel></>;
}
