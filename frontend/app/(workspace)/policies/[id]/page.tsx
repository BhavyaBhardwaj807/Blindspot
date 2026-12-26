"use client";
import {useParams} from "next/navigation";
import {useState} from "react";
import {useQueryClient} from "@tanstack/react-query";
import {post,useEndpoint} from "@/lib/client";
import type {Policy,Version,Evidence} from "@/lib/types";
import {useUser} from "@/components/workspace";
import {Badge,Confirm,date,Empty,errorText,Field,label,Notice,PageTitle,Panel,QueryState,SourceLink} from "@/components/ui";
type Rule={id:string;stable_id:string;definition:unknown;evidence_id:string;unresolved_reason?:string};
type Source={id:string;url?:string;sha256?:string;retrieved_at?:string};
export default function PolicyDetail(){
 const {id}=useParams<{id:string}>();
 const q=useEndpoint<Policy>("policies/"+id),all=useEndpoint<Version[]>("policies/"+id+"/versions");
 const [chosen,setChosen]=useState(""),[action,setAction]=useState(""),[notes,setNotes]=useState(""),[error,setError]=useState(""),[busy,setBusy]=useState(false),[attest,setAttest]=useState(false);
 const version=all.data?.find(v=>v.id===chosen)||all.data?.at(-1);
 const base="policy-versions/"+(version?.id||"");
 const rules=useEndpoint<Rule[]>(base+"/rules",!!version),ev=useEndpoint<{evidence:Evidence[];sources:Source[]}>(base+"/evidence",!!version);
 const user=useUser(),cache=useQueryClient();
 async function commit(){if(!version)return; if(action==="verify"&&(!attest||notes.trim().length<10)){setError("Confirm independent review and enter at least 10 characters of notes.");return;}
  setBusy(true);setError("");try{await post("admin/"+base+"/"+action,action==="verify"?{reviewed:true,notes}:{});await cache.invalidateQueries({queryKey:["policies/"+id+"/versions"]});await cache.invalidateQueries({queryKey:["workspace/policy-index"]});setAction("");}catch(e){setError(errorText(e));}finally{setBusy(false);}}
 return <QueryState q={q}>{q.data&&<><PageTitle kicker="Policy Library" title={q.data.name} description={q.data.authority+" · "+q.data.jurisdiction}/>
 <p className="muted mb-4">{q.data.description}</p><QueryState q={all}>{version?<><div className="toolbar"><Field name="Policy version"><select value={version.id} onChange={e=>setChosen(e.target.value)}>{all.data?.map(v=><option key={v.id} value={v.id}>{v.version} · {v.academic_year} · {label(v.status)}</option>)}</select></Field><Badge value={version.status}/>
 {user?.role==="policy_administrator"&&["DRAFT","PENDING_REVIEW"].includes(version.status)&&<button className="button" onClick={()=>{setError("");setAttest(false);setNotes("");setAction(version.status==="DRAFT"?"submit-review":"verify");}}>{version.status==="DRAFT"?"Submit for review":"Record policy verification"}</button>}</div>
 {version.limitations&&<Notice>{version.limitations}</Notice>}
 <div className="grid-two"><Panel title="Eligibility rules"><QueryState q={rules}><div className="panel-body spaced">{rules.data?.length?rules.data.map(r=><article key={r.id}><h3 className="mono">{r.stable_id}</h3><pre className="text-block micro muted">{JSON.stringify(r.definition,null,2)}</pre>{r.unresolved_reason&&<Notice>{r.unresolved_reason}</Notice>}{r.evidence_id&&<a className="text-button" href={"#evidence-"+r.evidence_id}>View rule evidence</a>}</article>):<Empty title="No rules in this version"/>}</div></QueryState></Panel>
 <Panel title="Documentary evidence"><QueryState q={ev}><div className="panel-body spaced">{ev.data?.evidence.map(e=>{const source=ev.data?.sources.find(s=>s.id===e.source_id);return <article key={e.id} id={"evidence-"+e.id}><h3>{e.section}{e.page?" · PDF page "+e.page:""}</h3><blockquote className="text-block muted">{e.excerpt}</blockquote><SourceLink url={source?.url}>Open official source</SourceLink></article>;})}{!ev.data?.evidence.length&&<Empty title="No linked evidence"/>}
 <h3>Source documents</h3>{ev.data?.sources.map(s=><div key={s.id} className="micro wrap"><SourceLink url={s.url}>Official source</SourceLink><p>{s.sha256?"SHA-256 "+s.sha256:"Hash unavailable"} · {date(s.retrieved_at)}</p></div>)}
 <h3>Version history</h3>{all.data?.map(v=><div className="row" key={v.id}><span>{v.version}</span><Badge value={v.status}/></div>)}</div></QueryState></Panel></div>
 {action&&<Confirm title={action==="verify"?"Record independent verification":"Submit the policy for review"} confirm={commit} onClose={()=>setAction("")} busy={busy}>{error&&<Notice error>{error}</Notice>}{action==="verify"?<div className="form-stack"><label className="checkbox"><input type="checkbox" checked={attest} onChange={e=>setAttest(e.target.checked)}/> An independent human reviewed the policy, rules and evidence.</label><Field name="Review notes"><textarea value={notes} onChange={e=>setNotes(e.target.value)}/></Field></div>:<p>Submit this version to the policy review workflow.</p>}</Confirm>}</>:<Empty title="No policy versions"/>}</QueryState></>}</QueryState>;
}
