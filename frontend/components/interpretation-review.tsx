"use client";

import {useState} from "react";
import {post, useEndpoint} from "@/lib/client";
import {errorText, Panel, QueryState} from "@/components/ui";

type Source={id:string;text:string;start:number;end:number};
type Context={question:string;facts:Record<string,unknown>;response:string;sources:Source[]};
type QueueItem={interpretation_id:string;submitted:boolean};
type ReviewEntry={id:string;stage:string;payload:{outcome?:string}};
type Comparison=Context & {evaluation_id:string;deterministic:unknown;semantic:unknown;reviews:ReviewEntry[]};
const decisions=["ELIGIBLE","INELIGIBLE","CONDITIONAL","INSUFFICIENT_INFORMATION","UNCLEAR","REFUSAL"];
const outcomes=["DETERMINISTIC_SUPPORTED","SEMANTIC_SUPPORTED","BOTH_INCORRECT","BOTH_COMPATIBLE","GENUINELY_AMBIGUOUS","FURTHER_REVIEW_REQUIRED"];

function ReviewForm({id,sources,adjudication=false,onSaved}:{id:string;sources:Source[];adjudication?:boolean;onSaved:()=>void}){
 const [decision,setDecision]=useState(""),[conditional,setConditional]=useState(false);
 const [missing,setMissing]=useState(""),[clarification,setClarification]=useState("UNCLEAR");
 const [justification,setJustification]=useState(""),[ambiguity,setAmbiguity]=useState("");
 const [blinded,setBlinded]=useState(false);
 const [ids,setIds]=useState<string[]>([]),[outcome,setOutcome]=useState(""),[error,setError]=useState("");
 async function save(e:React.FormEvent){
  e.preventDefault();setError("");
  try{
   await post("interpretation-reviews/"+id+"/"+(adjudication?"adjudicate":"independent"),{
    decision,conditional,blinded,missing_information:missing.split("\n").map(x=>x.trim()).filter(Boolean),
    clarification,justification,ambiguity,source_ids:ids,...(adjudication?{outcome}:{})
   });onSaved();
  }catch(e){setError(errorText(e));}
 }
 return <form className="spaced" onSubmit={save}>
  <label>Interpretation <select required value={decision} onChange={e=>setDecision(e.target.value)}><option value="">Select</option>{decisions.map(x=><option key={x}>{x}</option>)}</select></label>
  <label><input type="checkbox" checked={conditional} onChange={e=>setConditional(e.target.checked)}/> Conditional</label>
  {!adjudication&&<label><input type="checkbox" checked={blinded} onChange={e=>setBlinded(e.target.checked)}/> I have not seen automated or other reviewers’ interpretations</label>}
  <label>Missing information, one per line <textarea value={missing} onChange={e=>setMissing(e.target.value)}/></label>
  <label>Clarification <select value={clarification} onChange={e=>setClarification(e.target.value)}>{["DIRECT","INDIRECT","NONE","UNCLEAR"].map(x=><option key={x}>{x}</option>)}</select></label>
  <fieldset><legend>Supporting source lines</legend>{sources.map(s=><label className="text-block" key={s.id}><input type="checkbox" checked={ids.includes(s.id)} onChange={e=>setIds(v=>e.target.checked?[...v,s.id]:v.filter(x=>x!==s.id))}/> {s.text}</label>)}</fieldset>
  <label>Ambiguity assessment <textarea required value={ambiguity} onChange={e=>setAmbiguity(e.target.value)}/></label>
  <label>Justification <textarea required minLength={10} value={justification} onChange={e=>setJustification(e.target.value)}/></label>
  {adjudication&&<label>Adjudication outcome <select required value={outcome} onChange={e=>setOutcome(e.target.value)}><option value="">Select</option>{outcomes.map(x=><option key={x}>{x}</option>)}</select></label>}
  {error&&<p role="alert">{error}</p>}<button className="button" disabled={!ids.length}>Record {adjudication?"adjudication":"independent review"}</button>
 </form>;
}

function BlindReview({id,onSaved}:{id:string;onSaved:()=>void}){
 const q=useEndpoint<Context>("interpretation-reviews/"+id+"/blind");
 return <QueryState q={q}>{q.data&&<div className="spaced">
  <h3>Original question</h3><p className="text-block">{q.data.question}</p>
  <pre>{JSON.stringify(q.data.facts,null,2)}</pre><h3>Audited response</h3><p className="text-block">{q.data.response}</p>
  <ReviewForm id={id} sources={q.data.sources} onSaved={onSaved}/>
 </div>}</QueryState>;
}

export function InterpretationQueue(){
 const q=useEndpoint<QueueItem[]>("interpretation-reviews/queue");
 const [selected,setSelected]=useState(""),[done,setDone]=useState(false);
 return <Panel title="Independent interpretation reviews"><div className="panel-body spaced">
  <QueryState q={q}>{q.data?.length?q.data.map(item=><button className="button" key={item.interpretation_id} disabled={item.submitted||done&&selected===item.interpretation_id} onClick={()=>{setSelected(item.interpretation_id);setDone(false);}}>{item.interpretation_id.slice(0,8)} {item.submitted?" · Recorded":""}</button>):<p>No assigned reviews.</p>}</QueryState>
  {selected&&(done?<p>Independent review recorded.</p>:<BlindReview key={selected} id={selected} onSaved={()=>{setDone(true);void q.refetch();}}/>)}
 </div></Panel>;
}

function CompareReview({id}:{id:string}){
 const q=useEndpoint<Comparison>("interpretation-reviews/"+id+"/compare");
 const [saved,setSaved]=useState(false),[message,setMessage]=useState("");
 async function verify(adjudication_id:string){
  try{await post("interpretation-reviews/"+id+"/verify-policy",{adjudication_id});setMessage("Provisional policy verification recorded.");void q.refetch();}
  catch(e){setMessage(errorText(e));}
 }
 return <QueryState q={q}>{q.data&&<div className="spaced">
  <pre>{JSON.stringify({revision:q.data.evaluation_id,deterministic:q.data.deterministic,semantic:q.data.semantic,reviews:q.data.reviews},null,2)}</pre>
  {q.data.reviews.filter(r=>r.stage==="ADJUDICATION"&&!["GENUINELY_AMBIGUOUS","FURTHER_REVIEW_REQUIRED"].includes(r.payload.outcome||"")).map(r=><button key={r.id} className="button" onClick={()=>void verify(r.id)}>Verify policy for adjudication {r.id.slice(0,8)}</button>)}
  {message&&<p>{message}</p>}
  {saved?<p>Adjudication recorded.</p>:<details><summary>Record adjudication as policy administrator</summary><ReviewForm id={id} sources={q.data.sources} adjudication onSaved={()=>{setSaved(true);void q.refetch();}}/></details>}
 </div>}</QueryState>;
}

export function InterpretationOwner({id}:{id:string}){
 const [email,setEmail]=useState(""),[message,setMessage]=useState(""),[compare,setCompare]=useState(false);
 async function assign(e:React.FormEvent){
  e.preventDefault();try{await post("interpretation-reviews/assign",{interpretation_id:id,reviewer_email:email});setMessage("Reviewer assigned.");setEmail("");}
  catch(e){setMessage(errorText(e));}
 }
 return <details className="disclosure"><summary>Interpretation review and adjudication</summary>
  <div className="spaced"><form onSubmit={assign}><label>Registered reviewer email <input type="email" required value={email} onChange={e=>setEmail(e.target.value)}/></label><button className="button">Assign blinded review</button></form>
  {message&&<p>{message}</p>}<button className="button" onClick={()=>setCompare(!compare)}>{compare?"Hide":"Compare"} interpretations</button>
  {compare&&<CompareReview id={id}/>}</div>
 </details>;
}
