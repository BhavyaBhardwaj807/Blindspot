"use client";
import Link from "next/link";
import {useState} from "react";
import {ArrowRight,Search} from "lucide-react";
import {useEndpoint} from "@/lib/client";
import type {Policy,Version} from "@/lib/types";
import {Badge,Empty,Field,PageTitle,Panel,QueryState} from "@/components/ui";
type PolicyIndex = Policy & {versions:(Version & {rule_count:number;evidence_count:number})[]};
export default function PolicyLibrary(){
 const q=useEndpoint<PolicyIndex[]>("workspace/policy-index");
 const [search,setSearch]=useState("");
 const records=(q.data||[]).filter(row=>[row.name,row.authority,row.stable_id].join(" ").toLowerCase().includes(search.toLowerCase().trim()));
 return <><PageTitle kicker="Policy sources" title="Policy Library" description="Inspect versioned eligibility rules, official sources and verification status."/>
 <div className="toolbar"><Field name="Search scholarships"><input type="search" value={search} onChange={e=>setSearch(e.target.value)} placeholder="Scholarship or issuing authority"/></Field></div>
 <Panel title="Scholarship policies" action={<Search size={15}/>}><QueryState q={q}>{records.length?<div className="table-wrap"><table className="policy-table">
 <thead><tr><th>Scholarship</th><th>Academic year</th><th>Versions</th><th>Rules / Evidence</th><th>Status</th><th>Details</th></tr></thead>
 <tbody>{records.map(p=>{const v=p.versions[0];return <tr key={p.id}><td><Link href={"/policies/"+p.id}><strong>{p.name}</strong></Link><div className="muted">{p.authority}</div><span className="policy-mobile-status"><Badge value={v?.status}/></span></td><td>{v?.academic_year||"—"}</td><td>{p.versions.length}</td><td>{v? v.rule_count+" / "+v.evidence_count:"—"}</td><td><Badge value={v?.status}/></td><td><Link href={"/policies/"+p.id} className="text-button" aria-label={"Open "+p.name}><ArrowRight size={16}/></Link></td></tr>;})}</tbody></table></div>:<Empty title={search?"No matching policies":"No policies imported"}/>}</QueryState></Panel></>;
}
