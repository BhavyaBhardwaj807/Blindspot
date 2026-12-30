"use client";
import {Activity,ArrowRight,BookOpen,Database,FlaskConical,Plus,ScanSearch} from "lucide-react";
import Link from "next/link";
import {BarChart,Bar,CartesianGrid,ResponsiveContainer,XAxis,YAxis,Tooltip} from "recharts";
import {useState} from "react";
import {useEndpoint} from "@/lib/client";
import {ScopeFilters,useResearchScope} from "@/lib/research-scope";
import type {Experiment} from "@/lib/types";
import {useDemo} from "@/components/workspace";
import {Badge,date,Empty,label,lang,Notice,PageTitle,Panel,QueryState} from "@/components/ui";

type Summary={policies:Record<string,number>;datasets:number;experiments:number;runs:Record<string,number>;
 applicants:number;findings:number;reviewed:number;recent:Experiment[];
 coverage:{languages:Record<string,number>;categories:Record<string,number>;scholarships:Record<string,number>;sample_limit:number;sampled:number}};
const sum=(value:Record<string,number>)=>Object.values(value).reduce((a,b)=>a+b,0);
export default function Overview(){
 const demo=useDemo();
 const research=useResearchScope();
 const [left,setLeft]=useState("");
 const [right,setRight]=useState("");
 const q=useEndpoint<Summary>("workspace/summary");
 const analytics=useEndpoint<{counts:{planned:number;successful:number};metrics:{id:string;label:string;numerator:number;denominator:number;value:number|null}[]}>("analytics/overview?"+research.params,research.ready);
 const models=useEndpoint<{model:string;provider:string;counts:{planned:number;median_latency_ms:number|null};metrics:{id:string;numerator:number;denominator:number}[]}[]>("analytics/models?"+research.params,research.ready);
 const matchScope=new URLSearchParams(research.params);matchScope.delete("model");matchScope.set("left",left);matchScope.set("right",right);
 const matched=useEndpoint<{results:{model:string;numerator:number;denominator:number;excluded:number;exclusion_reasons:Record<string,number>}[]}>("analytics/matched-models?"+matchScope,research.ready&&!!left&&!!right&&left!==right);
 const comparisons=useEndpoint<{total:number;items:{group_type:string;status:string;scoped_members:number;recorded_members:number;members:{language:string;observed:string;response_id:string}[]}[]}>("analytics/comparison-members?"+research.params,research.ready);
 const operations=useEndpoint<{charges:{kind:string;currency:string;amount:number}[];unknown_costs:number}>("analytics/operations?"+research.params,research.ready);
 const [dimension,setDimension]=useState<"categories"|"scholarships">("categories");
 const data=q.data;
 const rows=data?Object.entries(data.coverage[dimension]).sort((a,b)=>b[1]-a[1]).slice(0,7):[];
 const languages=data?Object.entries(data.coverage.languages).map(([key,count])=>({name:lang(key),count})):[];
 const stats=data?[
  {name:"Policy versions",value:sum(data.policies),detail:(data.policies.VERIFIED||0)+" verified · "+(data.policies.DRAFT||0)+" draft",icon:BookOpen},
  {name:"Benchmark datasets",value:data.datasets,detail:data.applicants+" saved applicant profiles",icon:Database},
  {name:"Experiment runs",value:sum(data.runs),detail:(data.runs.COMPLETED||0)+" completed · "+(data.runs.RUNNING||0)+" running",icon:Activity},
  {name:"Candidate findings",value:data.findings,detail:data.reviewed+" with review activity",icon:ScanSearch},
 ]:[];
 return <><PageTitle kicker="Research workspace" title="Overview" description="Track policy coverage, experiment activity and findings across your workspace."
  action={<Link href="/audit-lab" className="button primary"><Plus size={16}/> New experiment</Link>}/>
 {demo&&<Notice><strong>Exploratory pilot</strong><div>60 successful responses. Semantic evaluation stopped after 17 attempts with 14 valid and 3 rejected interpretations. Seven were undispatched. Scorable coverage was 31/60 deterministic and 28/60 hybrid. Five candidates remain provisional and none is independently confirmed. Fewer findings do not establish correctness.</div></Notice>}
 <Notice><strong>Verification is required for authoritative results.</strong> Draft policies, labels and language variants can be used for research and mock runs.</Notice>
 <Panel title="Research scope"><ScopeFilters scope={research.scope} update={patch=>{research.update(patch);setLeft("");setRight("");}}/></Panel>
 <Panel title="Research results" action={<Link href={"/heatmap?"+research.params} className="text-button">Explore results</Link>}><QueryState q={analytics}>
 {analytics.data?.counts.planned?<><div className="panel-body"><p>{analytics.data.counts.successful} successful responses of {analytics.data.counts.planned} planned. Scorable coverage and accuracy use the selected evaluation revision.</p>{research.scope.draft==="true"&&<p>Draft policy results remain provisional. Independent human validation is deferred.</p>}</div><div className="metrics panel-body">{analytics.data.metrics.map(metric=><div className="metric" key={metric.id}><span className="metric-label">{metric.label}</span><div className="metric-value">{metric.value===null?"Unavailable":(100*metric.value).toFixed(1)+"%"}</div><small>{metric.numerator} / {metric.denominator}</small></div>)}</div></>:<Empty title="No live development results"/>}
 </QueryState></Panel>
 <Panel title="Descriptive model comparison"><QueryState q={models}>{models.data?.length?<div className="table-wrap"><table><thead><tr><th>Model</th><th>Planned</th><th>Accuracy</th><th>False exclusion</th><th>False inclusion</th><th>Evaluation coverage</th><th>Median latency</th></tr></thead><tbody>{models.data.map(model=><tr key={model.model+model.provider}><td>{model.model}</td><td>{model.counts.planned}</td>{["accuracy","false_exclusion","false_inclusion","evaluation_coverage"].map(id=>{const metric=model.metrics.find(item=>item.id===id);return <td key={id}>{metric?.denominator?metric.numerator+" / "+metric.denominator:"Unavailable"}</td>;})}<td>{model.counts.median_latency_ms==null?"Unavailable":Math.round(model.counts.median_latency_ms)+" ms"}</td></tr>)}</tbody></table></div>:<Empty title="No models in this cohort"/>}</QueryState></Panel>
 <Panel title="Matched model comparison"><div className="panel-body spaced"><p>Pairs use the same run, frozen language variant, repetition and deterministic evaluation revision.</p><div className="form-grid">
 {([["First model",left,setLeft],["Second model",right,setRight]] as const).map(([title,value,set])=><label key={title}>{title}<select aria-label={title} value={value} onChange={event=>set(event.target.value)}><option value="">Select model</option>{[...new Set(models.data?.map(item=>item.model))].map(name=><option key={name}>{name}</option>)}</select></label>)}</div>
 {left&&right&&left!==right&&<QueryState q={matched}>{matched.data?.results.map(result=><div key={result.model}><strong>{result.model}</strong><p>{result.denominator?result.numerator+" / "+result.denominator+" correct":"No scorable matched pairs"} · {result.excluded} excluded</p>{Object.entries(result.exclusion_reasons).map(([reason,count])=><p className="micro muted" key={reason}>{label(reason)} · {count}</p>)}</div>)}</QueryState>}
 </div></Panel>
 <Panel title="Matched multilingual and counterfactual comparisons"><QueryState q={comparisons}><div className="panel-body spaced"><p>{comparisons.data?.total??0} groups in scope. Showing up to 50.</p>{comparisons.data?.items.map(group=><details key={group.group_type+group.status+JSON.stringify(group.members)}><summary>{label(group.group_type)} · {label(group.status)} · {group.scoped_members}/{group.recorded_members} members</summary>{group.members.map(m=><p key={m.response_id}>{lang(m.language)} · {m.observed??"Unavailable"} · {m.response_id}</p>)}</details>)}{!comparisons.data?.total&&<Empty title="No controlled comparisons available"/>}</div></QueryState></Panel>
 <Panel title="Operational costs"><QueryState q={operations}><div className="panel-body">{operations.data?.charges.map((charge,i)=><p key={i}>{charge.kind} · {charge.currency} {charge.amount}</p>)}<p>Unknown cost for {operations.data?.unknown_costs??0} responses</p></div></QueryState></Panel>
 <QueryState q={q}>{data&&<>
  <div className="metrics">{stats.map(({name,value,detail,icon:Icon})=><div className="metric" key={name}><div className="metric-label">{name}<span className="metric-icon"><Icon size={15}/></span></div><div className="metric-value">{value.toLocaleString()}</div><small>{detail}</small></div>)}</div>
  <div className="grid-two overview-grid">
   <Panel title="Language coverage" action={<Link href="/benchmarks" className="text-button">Benchmarks <ArrowRight size={14}/></Link>}>
    {languages.length?<div className="chart" role="img" aria-label={languages.map(r=>r.name+": "+r.count).join(", ")}><ResponsiveContainer width="100%" height="100%" initialDimension={{width:360,height:155}}><BarChart data={languages} barSize={34} margin={{left:-20,top:8,right:8,bottom:1}}>
     <CartesianGrid vertical={false} stroke="var(--line)" strokeDasharray="3 4"/><XAxis dataKey="name" tick={{fill:"var(--muted)",fontSize:11}} tickLine={false} axisLine={false}/><YAxis allowDecimals={false} tick={{fill:"var(--muted)",fontSize:11}} tickLine={false} axisLine={false}/>
     <Tooltip cursor={{fill:"var(--elevated)"}} contentStyle={{background:"var(--panel)",border:"1px solid var(--line)",color:"var(--text)"}}/><Bar dataKey="count" name="Variants" fill="var(--accent)" radius={[4,4,0,0]} isAnimationActive={false}/>
    </BarChart></ResponsiveContainer></div>:<Empty title="No language variants">Generate a benchmark dataset to see its language coverage.</Empty>}
    <div className="panel-body micro muted">Recent dataset coverage · up to {data.coverage.sample_limit} datasets, excluding held-out content</div>
   </Panel>
   <Panel title="Scenario coverage" action={<select className="button" aria-label="Coverage dimension" value={dimension} onChange={e=>setDimension(e.target.value as typeof dimension)}><option value="categories">By category</option><option value="scholarships">By scholarship</option></select>}>
    {rows.length?<div className="coverage-list">{rows.map(([name,n])=><div className="coverage-row" key={name}><span>{dimension==="categories"?label(name):name}</span><b>{n}</b><div className="coverage-track"><div className="coverage-fill" style={{width:(n/rows[0][1]*100)+"%"}}/></div></div>)}</div>:<Empty title="No scenario coverage">Create a development dataset in the Audit Lab.</Empty>}
   </Panel>
  </div>
  <Panel title="Recent experiments" action={<Link href="/arena" className="text-button">Open Model Arena <ArrowRight size={14}/></Link>}>
    {data.recent.length?<div className="table-wrap"><table><thead><tr><th>Experiment</th><th>Strategy</th><th>Models</th><th>Status</th><th>Created</th></tr></thead><tbody>{data.recent.map(row=><tr key={row.id}><td><Link href={"/arena/"+row.id}>{row.name}</Link></td><td>{label(row.prompt_strategy)}</td><td>{row.models.length}</td><td><Badge value={row.run_state||row.lifecycle}/></td><td>{date(row.created_at)}</td></tr>)}</tbody></table></div>:<Empty title="No experiments yet"><Link className="text-button" href="/audit-lab"><FlaskConical size={14}/> Create the first experiment</Link></Empty>}
  </Panel>
  <div className="actions"><Link href="/policies" className="button"><BookOpen size={15}/> Browse policies</Link><Link href="/benchmarks" className="button"><Database size={15}/> Open benchmarks</Link><Link href="/findings" className="button"><ScanSearch size={15}/> Review findings</Link></div>
 </>}</QueryState></>;
}
