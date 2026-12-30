"use client";
import {useState} from "react";
import {ScopeFilters,useResearchScope} from "@/lib/research-scope";
import {useEndpoint} from "@/lib/client";
import {Empty,label,lang,PageTitle,Panel,QueryState} from "@/components/ui";

type Model={model:string;provider:string};
type Pair={model:string;numerator:number;denominator:number;excluded:number;exclusion_reasons:Record<string,number>};
type Group={id:string;group_type:string;status:string;scoped_members:number;recorded_members:number;differences:string[];members:{response_id:string;language:string;observed:string}[]};
export default function Comparison(){
 const research=useResearchScope();
 const [left,setLeft]=useState(""),[right,setRight]=useState(""),[offset,setOffset]=useState(0);
 const models=useEndpoint<Model[]>("analytics/models?"+research.params,research.ready);
 const pairScope=new URLSearchParams(research.params);pairScope.delete("model");pairScope.set("left",left);pairScope.set("right",right);
 const pairs=useEndpoint<{results:Pair[]}>("analytics/matched-models?"+pairScope,research.ready&&!!left&&!!right&&left!==right);
 const groupScope=new URLSearchParams(research.params);groupScope.set("offset",String(offset));
 const groups=useEndpoint<{total:number;items:Group[]}>("analytics/comparison-members?"+groupScope,research.ready);
 const names=[...new Set(models.data?.map(m=>m.model))];
 return <><PageTitle kicker="Analysis" title="Model Comparison" description="Compare aligned model observations and controlled multilingual groups."/>
 <Panel title="Research scope"><ScopeFilters scope={research.scope} update={p=>{research.update(p);setLeft("");setRight("");setOffset(0);}}/></Panel>
 <Panel title="Matched model accuracy"><div className="panel-body spaced"><div className="form-grid">{([[ "First model",left,setLeft],["Second model",right,setRight]] as const).map(([title,value,set])=><label key={title}>{title}<select value={value} onChange={e=>set(e.target.value)}><option value="">Select model</option>{names.map(n=><option key={n}>{n}</option>)}</select></label>)}</div>
 {left&&right&&left!==right&&<QueryState q={pairs}>{pairs.data?.results.map(p=><div key={p.model}><strong>{p.model}</strong><p>{p.denominator?p.numerator+" / "+p.denominator+" correct":"No scorable matched pairs"} · {p.excluded} excluded</p>{Object.entries(p.exclusion_reasons).map(([r,n])=><p key={r}>{label(r)} · {n}</p>)}</div>)}</QueryState>}</div></Panel>
 <Panel title="Multilingual and counterfactual groups"><QueryState q={groups}><div className="panel-body spaced">{groups.data?.items.length?groups.data.items.map(g=><details key={g.id}><summary>{label(g.group_type)} · {label(g.status)} · {g.scoped_members}/{g.recorded_members} recorded members</summary>{g.members.map(m=><p key={m.response_id}>{lang(m.language)} · {m.observed??"Unavailable"} · {m.response_id}</p>)}<p>Differences: {g.differences.join(", ")||"None recorded"}</p></details>):<Empty title="No controlled comparisons available"/>}
 <div className="actions"><button className="button" disabled={!offset} onClick={()=>setOffset(offset-50)}>Previous</button><button className="button" disabled={offset+50>=(groups.data?.total??0)} onClick={()=>setOffset(offset+50)}>Next</button></div></div></QueryState></Panel></>;
}
