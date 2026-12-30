"use client";
import {useDemo} from "@/components/workspace";
import Link from "next/link";
import {Plus} from "lucide-react";
import {useState} from "react";
import {useEndpoint} from "@/lib/client";
import type {DatasetRow} from "@/lib/types";
import {Badge,date,Empty,label,PageTitle,Pager,Panel,QueryState} from "@/components/ui";
export default function Benchmarks(){
 const demo=useDemo();const [offset,setOffset]=useState(0);const q=useEndpoint<DatasetRow[]>("workspace/datasets?limit=20&offset="+offset);
 return <><PageTitle kicker="Scenario library" title="Benchmarks" description="Manage owned datasets, splits and immutable benchmark versions." action={demo?undefined:<Link className="button primary" href="/benchmarks/new"><Plus size={16}/> Generate dataset</Link>}/>
 <Panel title="Benchmark datasets"><QueryState q={q}>{q.data?.length?<div className="table-wrap"><table><thead><tr><th>Name / version</th><th>Purpose</th><th>Profiles</th><th>Variants</th><th>Groups</th><th>Policy versions</th><th>Status</th></tr></thead><tbody>
 {q.data.map(d=><tr key={d.id}><td><Link className="text-button" href={"/benchmarks/"+d.id}>{d.name}</Link><div className="micro muted">{date(d.created_at)} · {d.id.slice(0,8)}</div></td><td>{label(d.purpose)}</td><td>{d.base_count}</td><td>{d.variants}</td><td>{d.groups}</td><td>{d.policies.map(p=>p.version).join(", ")}</td><td><Badge value={d.lifecycle}/> {d.preview&&<Badge value="Draft research"/>}</td></tr>)}
 </tbody></table></div>:<Empty title="No datasets on this page"/>}<Pager offset={offset} limit={20} count={q.data?.length||0} onPage={setOffset}/></QueryState></Panel></>;
}
