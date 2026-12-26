"use client";
import {Activity,ArrowRight,BookOpen,Database,FlaskConical,Plus,ScanSearch} from "lucide-react";
import Link from "next/link";
import {BarChart,Bar,CartesianGrid,ResponsiveContainer,XAxis,YAxis,Tooltip} from "recharts";
import {useState} from "react";
import {useEndpoint} from "@/lib/client";
import type {Experiment} from "@/lib/types";
import {Badge,date,Empty,label,lang,Notice,PageTitle,Panel,QueryState} from "@/components/ui";

type Summary={policies:Record<string,number>;datasets:number;experiments:number;runs:Record<string,number>;
 applicants:number;findings:number;reviewed:number;recent:Experiment[];
 coverage:{languages:Record<string,number>;categories:Record<string,number>;scholarships:Record<string,number>;sample_limit:number;sampled:number}};
const sum=(value:Record<string,number>)=>Object.values(value).reduce((a,b)=>a+b,0);
export default function Overview(){
 const q=useEndpoint<Summary>("workspace/summary");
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
 <Notice><strong>Verification is required for authoritative results.</strong> Draft policies, labels and language variants can be used for research and mock runs.</Notice>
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
