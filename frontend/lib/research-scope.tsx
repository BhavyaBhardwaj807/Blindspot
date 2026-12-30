"use client";
import {useEffect,useState} from "react";
import Link from "next/link";
import {usePathname} from "next/navigation";
import {Field} from "@/components/ui";

const defaults = {source:"live",purpose:"development",draft:"true"};
const keys = ["source","purpose","draft","experiment_id","run_id","evaluation_id","model","provider","language","dataset_id","scholarship","policy_version_id","strategy","scenario_category","finding_category","severity","review_status","authority_status","from_date","to_date"] as const;
export type ResearchScope = Record<string,string>;
export function useResearchScope(){
 const [scope,setScope]=useState<ResearchScope>(defaults);
 const [ready,setReady]=useState(false);
 useEffect(()=>{
  function read(){const p=new URLSearchParams(window.location.search);setScope({...defaults,...Object.fromEntries(keys.filter(k=>p.has(k)).map(k=>[k,p.get(k)!]))});setReady(true);}
  read();window.addEventListener("popstate",read);return()=>window.removeEventListener("popstate",read);
 },[]);
 function update(patch:ResearchScope){
  setScope(old=>{
   const next={...old,...patch};
   if("experiment_id" in patch && patch.experiment_id!==old.experiment_id){delete next.run_id;delete next.evaluation_id;}
   if("run_id" in patch && patch.run_id!==old.run_id)delete next.evaluation_id;
   const url=new URL(window.location.href);
   keys.forEach(k=>url.searchParams.delete(k));
   Object.entries(next).forEach(([k,v])=>{if(v && v!==defaults[k as keyof typeof defaults])url.searchParams.set(k,v);});
   window.history.replaceState(null,"",url);
   return next;
  });
 }
 const params=new URLSearchParams(Object.entries(scope).filter(([,v])=>!!v));
 return {scope,update,params,ready};
}
const fields: [string,string,string[]?][]=[
 ["Response source","source",["live","mock"]],["Dataset purpose","purpose",["development","held_out","demonstration","regression"]],
 ["Research classification","draft",["true","false"]],["Experiment ID","experiment_id"],["Run ID","run_id"],["Evaluation revision ID","evaluation_id"],
 ["Model identifier","model"],["Provider","provider"],["Language","language",["en","hi","hinglish"]],
 ["Dataset ID","dataset_id"],["Scholarship","scholarship"],["Policy version ID","policy_version_id"],
 ["Prompt strategy","strategy",["closed_book","policy_grounded"]],["Scenario category","scenario_category"],
 ["Failure category","finding_category"],["Severity","severity",["LOW","MEDIUM","HIGH","CRITICAL"]],
 ["Review status","review_status",["PENDING","CONFIRMED","REJECTED","INCONCLUSIVE","CORRECTED","EVIDENCE_REQUESTED"]],
 ["Authority status","authority_status",["PROVISIONAL","REVIEW_REQUIRED","AUTHORITATIVE"]],
 ["From date (ISO)","from_date"],["To date (ISO)","to_date"]
];
export function ScopeFilters({scope,update,exclude=[]}:{scope:ResearchScope;update:(patch:ResearchScope)=>void;exclude?:string[]}){
 const path=usePathname();
 const params=new URLSearchParams(Object.entries(scope).filter(([,value])=>!!value));
 const render=([title,key,options]:typeof fields[number])=><Field name={title} key={key}>{options?
 <select aria-label={title} value={scope[key]||""} onChange={e=>update({[key]:e.target.value})}>{!defaults[key as keyof typeof defaults]&&<option value="">All</option>}{options.map(x=><option key={x} value={x}>{key==="draft"?(x==="true"?"Draft":"Non-draft"):x.replaceAll("_"," ")}</option>)}</select>:
 <input value={scope[key]||""} onChange={e=>update({[key]:e.target.value})} placeholder="Any"/>}</Field>;
 const visible=fields.filter(([,key])=>!exclude.includes(key));
 return <div className="panel-body">{scope.draft==="true"&&<p role="note">Draft research. Automated findings remain provisional pending independent human validation.</p>}<div className="toolbar">{visible.slice(0,3).map(render)}</div>
 <details><summary>Research filters</summary><div className="toolbar">{visible.slice(3).map(render)}</div></details>
 <div className="actions">{[["/overview","Overview"],["/heatmap","Heatmap"],["/comparison","Model Comparison"],["/findings","Failure Explorer"],["/reports","Reports"]].filter(([href])=>href!==path).map(([href,title])=><Link className="text-button" key={href} href={href+"?"+params}>{title}</Link>)}</div></div>;
}
