"use client";
import {useState} from "react";
import Link from "next/link";
import {useEndpoint} from "@/lib/client";
import {ScopeFilters,useResearchScope} from "@/lib/research-scope";
import {Empty, Field, Notice, PageTitle, Panel, QueryState} from "@/components/ui";

type Metric = {id:string; label:string; numerator:number; denominator:number; value:number|null};
type Cell = {row:string|null; column:string; sample:number; metrics:Metric[]; findings:Record<string,number>};
type Observation = {unit_id:string;run_id:string;experiment_id:string;scenario_id:string;language:string;state:string;expected:string|null;observed:string|null;affected:boolean};
const axes = {
 "model-language": ["Model × language", "model", "language"],
 "model-failure": ["Model × failure category", "model", "failure_category"],
 "scholarship-failure": ["Scholarship × failure category", "scholarship", "failure_category"],
 "scholarship-model": ["Scholarship × model", "scholarship", "model"],
 "language-failure": ["Language × failure category", "language", "failure_category"],
 "scenario-model": ["Scenario category × model", "scenario_category", "model"],
} as const;

export default function Heatmap(){
 const [axis,setAxis]=useState<keyof typeof axes>("model-language");
 const research=useResearchScope();
 const [metric,setMetric]=useState("failure_rate");
 const [cell,setCell]=useState<Cell|null>(null);
 const [offset,setOffset]=useState(0);
 const [title,left,right]=axes[axis];
 const scope=research.params;
 const query=useEndpoint<Cell[]>("analytics/heatmap?"+new URLSearchParams({...Object.fromEntries(scope),axis}),research.ready);
 const filters=new URLSearchParams(scope);
 filters.set("offset",String(offset));
 if(cell?.row) filters.set(left,cell.row);
 if(cell) filters.set(right==="failure_category"?"failure_category":right,cell.column);
 if(cell&&right==="failure_category")filters.set("affected_only","true");
 const findingScope=new URLSearchParams(filters);
 findingScope.delete("offset");findingScope.delete("affected_only");
 if(right==="failure_category"&&cell){findingScope.delete("failure_category");findingScope.set("finding_category",cell.column);}
 const observations=useEndpoint<Observation[]>("analytics/responses?"+filters,!!cell&&research.ready);
 const rows=[...new Set(query.data?.map(item=>item.row))];
 const columns=[...new Set(query.data?.map(item=>item.column))];
 return <><PageTitle kicker="Analysis" title="Failure Heatmap" description="Inspect evaluated development runs and their underlying response populations."/>
 <div className="toolbar">
 <Field name="Comparison dimensions"><select value={axis} onChange={e=>{setAxis(e.target.value as keyof typeof axes);setCell(null);}}>{Object.entries(axes).map(([key,value])=><option value={key} key={key}>{value[0]}</option>)}</select></Field>
 <Field name="Metric"><select value={metric} onChange={e=>setMetric(e.target.value)}><option value="failure_rate">Affected response rate</option><option value="candidates">Finding count</option><option value="affected">Distinct affected responses</option><option value="confirmed">Confirmed findings</option><option value="critical">Critical findings</option><option value="accuracy">Eligibility accuracy</option><option value="false_exclusion">False exclusion rate</option><option value="false_inclusion">False inclusion rate</option><option value="evaluation_coverage">Evaluation coverage</option></select></Field>
 </div>
 <ScopeFilters scope={research.scope} update={patch=>{research.update(patch);setCell(null);}}/>
 <Notice>Draft research. Finding filters apply to findings within the response cohort. Rates expose their applicable denominator.</Notice>
 {query.data?.length===201&&<Notice>The matrix is limited to its first 201 populated groups.</Notice>}
 <Panel title={title}><QueryState q={query}>{rows.length?<div className="table-wrap"><table><thead><tr><th scope="col">{left.replaceAll("_"," ")}</th>{columns.map(column=><th scope="col" key={column}>{column}</th>)}</tr></thead>
 <tbody>{rows.map(row=><tr key={row??"unknown"}><th scope="row">{row??"Unknown"}</th>{columns.map(column=>{
 const item=query.data?.find(c=>c.row===row&&c.column===column);
 const rate=item?.metrics.find(m=>m.id===metric);
 const count=item?.findings[metric];
 const signal=rate?.value==null?0:metric==="accuracy"||metric==="evaluation_coverage"?1-rate.value:rate.value;
 return <td key={column}>{item&&row?<button className="button" style={rate?.value!=null?{backgroundColor:"rgba(249,115,22,"+(0.08+signal*0.24)+")"}:undefined} onClick={()=>{setCell(item);setOffset(0);}}>{count??(rate?.value==null?"Unavailable":(rate.value*100).toFixed(1)+"%")} {rate&&<>· {rate.numerator}/{rate.denominator}</>} · n={item.sample}</button>:"Unavailable"}</td>;
 })}</tr>)}</tbody></table></div>:<Empty title="No matching execution data"/>}</QueryState></Panel>
 {cell&&<Panel title={cell.row+" / "+cell.column} action={<Link className="text-button" href={"/findings?"+findingScope}>Explore scoped findings</Link>}><QueryState q={observations}><div className="table-wrap"><table><thead><tr><th>Run</th><th>Execution</th><th>Expected</th><th>Observed</th><th>Affected</th></tr></thead><tbody>{observations.data?.map(item=><tr key={item.unit_id+item.run_id}><td><Link href={"/arena/"+item.experiment_id+"?"+new URLSearchParams({run:item.run_id,scenario:item.scenario_id,language:item.language})}>{item.run_id}</Link></td><td>{item.state}</td><td>{item.expected??"Unavailable"}</td><td>{item.observed??"Unavailable"}</td><td>{item.affected?"Yes":"—"}</td></tr>)}</tbody></table></div><div className="actions"><button className="button" disabled={offset===0} onClick={()=>setOffset(offset-50)}>Previous</button><button className="button" disabled={(observations.data?.length??0)<50} onClick={()=>setOffset(offset+50)}>Next</button></div></QueryState></Panel>}</>;
}
