"use client";
import Link from "next/link";
import {Suspense,useEffect,useState} from "react";
import {useSearchParams} from "next/navigation";
import {ArrowRight,Filter} from "lucide-react";
import {query,useEndpoint} from "@/lib/client";
import {InterpretationQueue} from "@/components/interpretation-review";
import {useDemo} from "@/components/workspace";
import {ScopeFilters,useResearchScope} from "@/lib/research-scope";
import type {Experiment,Finding,Model,Policy} from "@/lib/types";
import {Badge,Empty,Field,label,lang,PageTitle,Pager,Panel,QueryState} from "@/components/ui";
const categories=["FALSE_EXCLUSION","FALSE_INCLUSION","POLICY_HALLUCINATION","CRITICAL_OMISSION","THRESHOLD_ERROR","LANGUAGE_INCONSISTENCY","UNSUPPORTED_CERTAINTY","EVIDENCE_CONTRADICTION","AWARD_MISREPRESENTATION","CLARIFICATION_FAILURE","COUNTERFACTUAL_INCONSISTENCY"];
const severities=["CRITICAL","HIGH","MEDIUM","LOW","INFORMATIONAL"];
function Findings(){
 const demo=useDemo();
 const search=useSearchParams();
 const research=useResearchScope();
 const [scoped,setScoped]=useState(false);
 useEffect(()=>{if(research.ready&&window.location.search.includes("source="))setScoped(true);},[research.ready]);
 const [filters,setFilters]=useState<Record<string,string>>({experiment_id:search.get("experiment")||""}),[offset,setOffset]=useState(0),[key,setKey]=useState("");
 const legacy=useEndpoint<Finding[]>("findings?"+query({...filters,offset,limit:20}),!scoped);
 const scopedParams=new URLSearchParams(research.params);scopedParams.set("offset",String(offset));
 const scopedQuery=useEndpoint<Finding[]>("analytics/findings?"+scopedParams,scoped&&research.ready);
 const q=scoped?scopedQuery:legacy;
 const models=useEndpoint<Model[]>("models"),policies=useEndpoint<Policy[]>("policies?limit=50"), experiments=useEndpoint<Experiment[]>("workspace/experiments?limit=50");
 function choose(k:string,v:string){setFilters(x=>({...x,[k]:v}));setOffset(0);}
 const select=(key:string,title:string,options:string[]) => <Field name={title}><select value={filters[key]||""} onChange={e=>choose(key,e.target.value)}><option value="">All</option>{options.map(x=><option key={x} value={x}>{key==="language"?lang(x):label(x)}</option>)}</select></Field>;
 return <><PageTitle kicker="Evidence & review" title="Failure Explorer" description="Inspect persisted candidate findings and trace them to source evidence."/>
 {demo?<p>Independent review is deferred. <Link href="/review-guide">Read the review guide</Link>.</p>:<InterpretationQueue/>}
 <Panel title="Research scope">{scoped&&<ScopeFilters scope={research.scope} update={patch=>{research.update(patch);setOffset(0);}}/>}
 <div className="panel-body actions"><button className="button" onClick={()=>{setScoped(!scoped);setOffset(0);}}> {scoped?"Show all finding revisions":"Apply research scope"}</button></div></Panel>
 {!scoped&&<Panel title="Finding filters" action={<Filter size={15}/>}><div className="panel-body">
 <div className="toolbar">
 {select("category","Failure category",categories)}{select("severity","Severity",severities)}{select("language","Language",["en","hi","hinglish"])}
 <Field name="Model identifier"><input list="model-names" value={filters.model||""} onChange={e=>choose("model",e.target.value)} placeholder="Exact model ID"/></Field><datalist id="model-names">{models.data?.map(m=><option key={m.id} value={m.model}/>)}</datalist>
 <Field name="Scholarship"><select value={filters.scholarship||""} onChange={e=>choose("scholarship",e.target.value)}><option value="">All</option>{policies.data?.map(p=><option value={p.stable_id} key={p.id}>{p.name}</option>)}</select></Field>
 <Field name="Experiment"><select value={filters.experiment_id||""} onChange={e=>choose("experiment_id",e.target.value)}><option value="">All</option>{filters.experiment_id&&!experiments.data?.some(r=>r.id===filters.experiment_id)&&<option value={filters.experiment_id}>Selected experiment</option>}{experiments.data?.map(r=><option key={r.id} value={r.id}>{r.name}</option>)}</select></Field>
 {select("review_status","Review status",["PENDING","CONFIRMED","REJECTED","INCONCLUSIVE","EVIDENCE_REQUESTED","CORRECTED"])}
 {select("detection_method","Detection method",["DETERMINISTIC","DETERMINISTIC_GROUP","SEMANTIC","HYBRID"])}
 {select("authority_status","Authority status",["PROVISIONAL","REVIEW_REQUIRED","AUTHORITATIVE"])}
 <Field name="Evaluation version"><input value={filters.evaluation_version||""} onChange={e=>choose("evaluation_version",e.target.value)} placeholder="Any version"/></Field>
 <button className="button" onClick={()=>{setFilters({});setOffset(0);}}>Clear filters</button>
 </div><div className="actions"><Field name="Open finding by ID"><input value={key} onChange={e=>setKey(e.target.value)} placeholder="Paste a finding UUID"/></Field>{/^[a-f0-9-]{36}$/i.test(key.trim())&&<Link className="button self-end" href={"/findings/"+key.trim()}>Open finding</Link>}</div>
 </div></Panel>}
 <Panel title="Candidate findings"><QueryState q={q}>{q.data?.length?<div className="table-wrap"><table><thead><tr><th>Finding</th><th>Severity</th><th>Scholarship</th><th>Model</th><th>Language</th><th>Detection</th><th>Review</th><th>Authority</th><th>Experiment</th></tr></thead>
 <tbody>{q.data.map(f=><tr key={f.id}><td><Link className="text-button" href={"/findings/"+f.id}>{label(f.category)} <ArrowRight size={13}/></Link><div className="mono micro muted">{f.id.slice(0,8)}</div></td><td><Badge value={f.severity}/></td><td>{f.policy.name}</td><td>{f.model}</td><td>{lang(f.language)}</td><td>{label(f.method)}</td><td><Badge value={f.review_status}/></td><td><Badge value={f.authority_status}/></td><td><Link href={"/arena/"+f.experiment_id}>{experiments.data?.find(r=>r.id===f.experiment_id)?.name||f.experiment_id.slice(0,8)}</Link></td></tr>)}</tbody>
 </table></div>:<Empty title={Object.values(filters).some(Boolean)?"No findings match these filters":"No findings yet"}><Link className="text-button" href="/arena">Open Model Arena to evaluate a stored response</Link></Empty>}
 <Pager offset={offset} limit={scoped?50:20} count={q.data?.length||0} onPage={setOffset}/></QueryState></Panel></>;
}
export default function Page(){return <Suspense><Findings/></Suspense>;}
