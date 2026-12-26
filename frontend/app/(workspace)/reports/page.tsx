"use client";
import {useState} from "react";
import {Download} from "lucide-react";
import {useEndpoint} from "@/lib/client";
import type {Experiment} from "@/lib/types";
import {Badge,Empty,Facts,Field,Notice,PageTitle,Panel,QueryState} from "@/components/ui";
export default function Reports(){const q=useEndpoint<Experiment[]>("workspace/experiments?limit=25");const [id,setId]=useState(""),[scope,setScope]=useState("experiment");
 const row=q.data?.find(r=>r.id===id);
 return <><PageTitle kicker="Reporting" title="Audit Reports" description="Choose an experiment and inspect the available report inputs."/>
 <QueryState q={q}><Panel title="Report scope"><div className="panel-body form-grid"><Field name="Experiment"><select value={id} onChange={e=>setId(e.target.value)}><option value="">Select an experiment</option>{q.data?.map(r=><option key={r.id} value={r.id}>{r.name}</option>)}</select></Field><Field name="Scope"><select value={scope} onChange={e=>setScope(e.target.value)}><option value="experiment">Entire experiment</option><option value="reviewed">Reviewed findings</option></select></Field></div></Panel></QueryState>
 <Panel title="Metadata" action={row&&<Badge value={row.preview?"Draft research":"Review status in Arena"}/>}>{row?<div className="panel-body"><Facts facts={{models:row.models.join(", "),plan_state:row.lifecycle,prompt_strategy:row.prompt_strategy,execution_units:row.jobs,scope}}/></div>:<Empty title="Select an experiment"/>}</Panel>
 <Panel title="Report exports"><div className="panel-body"><Notice>Report generation and export history become available in Phase 6.</Notice><div className="actions">{["PDF","CSV","JSON"].map(format=><button key={format} className="button" disabled><Download size={15}/> Export {format}</button>)}</div></div></Panel></>;
}
