"use client";
import {useDemo} from "@/components/workspace";
import {useParams,useSearchParams} from "next/navigation";
import {useState} from "react";
import Link from "next/link";
import {useQuery,useQueryClient} from "@tanstack/react-query";
import {FlaskConical,Play,Radio,Square} from "lucide-react";
import {api,post,useEndpoint} from "@/lib/client";
import {InterpretationOwner} from "@/components/interpretation-review";
import {terminal,useRunEvents} from "@/lib/sse";
import type {Comparison,Dataset,Evaluation,ExecutionPreview,Progress,Run} from "@/lib/types";
import {Badge,Confirm,date,Empty,errorText,Facts,Field,label,lang,Notice,PageTitle,Panel,QueryState} from "@/components/ui";
type Plan={id:string;dataset_id:string;content:{lifecycle:string;preview:boolean;job_count?:number;
 configuration?:{name:string;models:string[];prompt_strategy:string};jobs?:{scenario_id:string;language:string;repetition:number}[]}};
type Span={text:string;start:number};
type Reading={decision:string;conditions?:Span[];clarification_questions?:Span[];indirect_clarification_requests?:Span[];decision_spans?:Span[]};
type InterpretationRecord={
 id:string;
 evaluation_id:string;
 snapshot:{interpretation:Reading;deterministic_interpretation?:Reading;routing?:string;
  semantic?:{model?:string;state?:string;outcome?:string;disagreement?:boolean;decision?:string;
   extraction?:{decision:string;statements:{kind:string;quote:string;start:number}[]}}};
 finding_reviews?:{id:string;category:string;status:string}[];
};
function InterpretationDetails({responseId,revision,method}:{responseId:string;revision:string;method?:string}){
 const [open,setOpen]=useState(false);
 const q=useEndpoint<InterpretationRecord[]>(`model-responses/${responseId}/evaluation?`+new URLSearchParams({evaluation_id:revision}),open);
 const record=q.data?.[0],snapshot=record?.snapshot;
 const deterministic=snapshot?.deterministic_interpretation??snapshot?.interpretation;
 const semantic=snapshot?.semantic;
 const excerpts=[
  ...((deterministic?.decision_spans??[]).map(span=>({...span,kind:"Conclusion"}))),
  ...((deterministic?.conditions??[]).map(span=>({...span,kind:"Condition"}))),
  ...((deterministic?.clarification_questions??[]).map(span=>({...span,kind:"Direct clarification"}))),
  ...((deterministic?.indirect_clarification_requests??[]).map(span=>({...span,kind:"Indirect clarification"}))),
 ];
 return <details className="disclosure" onToggle={e=>setOpen(e.currentTarget.open)}>
  <summary>Stored response interpretation</summary>
  {open&&<QueryState q={q}>{snapshot?<div className="spaced">
   <Facts facts={{revision,methodology:method,deterministic:deterministic?.decision,semantic:semantic?.extraction?.decision??semantic?.decision,effective:snapshot.interpretation.decision,routing:snapshot.routing,interpreter:semantic?.model,validation:semantic?.state,outcome:semantic?.outcome,disagreement:semantic?.disagreement||semantic?.outcome==="INTERPRETER_DISAGREEMENT"?"Yes":undefined}}/>
   {excerpts.map((span,index)=><blockquote key={index}><strong>{span.kind}</strong><p className="text-block">{span.text}</p></blockquote>)}
   {semantic?.extraction?.statements.map((span,index)=><blockquote key={index}><strong>{label(span.kind)}</strong><p className="text-block">{span.quote}</p></blockquote>)}
   {record?.id&&<InterpretationOwner id={record.id}/>}
   {record?.finding_reviews?.length?<ul>{record.finding_reviews.map(f=><li key={f.id}><Link href={"/findings/"+f.id}>{label(f.category)}</Link> · {label(f.status)}</li>)}</ul>:<p>No finding review recorded for this revision.</p>}
  </div>:<Empty title="No stored interpretation for this revision"/>}</QueryState>}
 </details>;
}
export default function Arena(){
 const demo=useDemo();
 const {id}=useParams<{id:string}>(),base="experiments/"+id,planPath="audit/experiments/"+id;
 const selection=useSearchParams();
 const plan=useEndpoint<Plan>(planPath),runs=useEndpoint<Run[]>(base+"/runs?limit=20"),cache=useQueryClient();
 const dataset=useEndpoint<Dataset>("workspace/datasets/"+(plan.data?.dataset_id||""),!!plan.data);
 const requestedLanguage=selection.get("language");
 const [runId,setRunId]=useState(selection.get("run")||""),[scenario,setScenario]=useState(selection.get("scenario")||""),[language,setLanguage]=useState(requestedLanguage==="hi"||requestedLanguage==="hinglish"?requestedLanguage:"en"),[repetition,setRepetition]=useState(1);
 const [dialog,setDialog]=useState<"start"|"cancel"|"paidEvaluation"|null>(null),[startInfo,setStartInfo]=useState<ExecutionPreview|null>(null),
 [busy,setBusy]=useState(false),[error,setError]=useState(""),[evalMode,setEvalMode]=useState("deterministic"),[evalTarget,setEvalTarget]=useState<{response_id?:string;run_id?:string}|null>(null),[evalId,setEvalId]=useState("");
 const selectedRun=runs.data?.find(r=>r.id===runId)||runs.data?.[0];
 const run=selectedRun?.id;
 const progressPath=base+"/progress"+(run?"?run_id="+run:"");
 const healthy=useRunEvents(id,run,!!selectedRun,progressPath);
 const progress=useQuery({queryKey:[progressPath],queryFn:({signal})=>api<Progress>(progressPath,{signal}),
  enabled:!!run||plan.data?.content.lifecycle==="READY",refetchInterval:q=>!run||healthy||terminal(q.state.data?.state)?false:2500});
 const active=!!run&&!terminal(progress.data?.state||selectedRun?.state);
 const allowedCases=new Set((plan.data?.content.jobs||[]).map(j=>j.scenario_id));
 const candidates=dataset.data?.scenarios.filter(c=>allowedCases.has(c.scenario_id))||[];
 const scenarioId=candidates.some(c=>c.scenario_id===scenario)?scenario:candidates[0]?.scenario_id;
 const compare=useEndpoint<Comparison>(base+"/comparison/"+(scenarioId||"")+"?run_id="+(run||""),!!run&&!!scenarioId);
 const entries=compare.data?.entries.filter(e=>e.language===language&&e.repetition===repetition)||[];
 const questions=[...new Set(entries.map(e=>e.question))];
 const evalPath="evaluations/"+evalId;
 const evaluation=useQuery({queryKey:[evalPath],queryFn:({signal})=>api<Evaluation>(evalPath,{signal}),enabled:!!evalId,
   refetchInterval:q=>q.state.data&&["COMPLETED","FAILED"].includes(q.state.data.state)?false:1800});
 const evaluations=useEndpoint<Evaluation[]>("evaluations?limit=25");
 const [responseSelection,setResponseSelection]=useState("");
 const [semanticPreview,setSemanticPreview]=useState<Record<string,string|number|null>|null>(null);
 const modes=useEndpoint<{mock_hybrid:boolean;hybrid:boolean;hybrid_extract:boolean}>("workspace/evaluation-options");
 function refresh(){return Promise.all([cache.invalidateQueries({queryKey:[planPath]}),cache.invalidateQueries({queryKey:[base+"/runs?limit=20"]}),cache.invalidateQueries({queryKey:[progressPath]})]);}
 async function doAction(action:"preview"|"plan"|"start"|"cancel"){
  setError("");setBusy(true);
  try{
   if(action==="preview"){setStartInfo(await post<ExecutionPreview>(base+"/execution-preview"));setDialog("start");}
   if(action==="plan"){await post(planPath+"/plan");await refresh();}
   if(action==="start"&&startInfo&&!startInfo.blocking_errors.length){
    const result=await post<Run>(base+"/start",{confirm_live:startInfo.paid_provider,...(selectedRun?{rerun:true,idempotency_key:crypto.randomUUID()}:{})});
    setRunId(result.id);setDialog(null);await refresh();
   }
   if(action==="cancel"&&run){const result=await post<Progress>(base+"/cancel?run_id="+run);cache.setQueryData([progressPath],result);setDialog(null);await refresh();}
  }catch(e){setError(errorText(e));}finally{setBusy(false);}
 }
 async function evaluate(target:{response_id?:string;run_id?:string},confirm=false){
  if(evalMode==="hybrid_extract"&&!confirm){
   setBusy(true);setError("");setSemanticPreview(null);
   try {
    const preview=await post<{interpreter:string;max_attempts:number;max_output_tokens:number;estimated_cost_inr:number|null}>("evaluations",{run_id:run,mode:evalMode,selected_response_ids:responseSelection.trim().split(/[\s,]+/),preview_only:true});
    setSemanticPreview({interpreter:preview.interpreter,max_attempts:preview.max_attempts,max_output_tokens:preview.max_output_tokens,estimated_cost_inr:preview.estimated_cost_inr});
    setEvalTarget({run_id:run});setDialog("paidEvaluation");
   } catch(e) {setError(errorText(e));} finally {setBusy(false);}
   return;
  }
  if(evalMode==="hybrid"&&!confirm){setEvalTarget(target);setDialog("paidEvaluation");return;}
  setBusy(true);setError("");try{const result=await post<Evaluation>("evaluations",{...target,mode:evalMode,confirm_paid:confirm,...(evalMode==="hybrid_extract"?{selected_response_ids:responseSelection.trim().split(/[\s,]+/)}:{})});setEvalId(result.id);setDialog(null);void cache.invalidateQueries({queryKey:["evaluations?limit=25"]});}catch(e){setError(errorText(e));}finally{setBusy(false);}
 }
 const state=progress.data;
 return <QueryState q={plan}>{plan.data&&<><PageTitle kicker="Model Arena" title={plan.data.content.configuration?.name||"Scholarship audit"}
  description={label(plan.data.content.configuration?.prompt_strategy)+" · "+(plan.data.content.configuration?.models.join(", ")||"Model selection unavailable")}
  action={<div className="actions">{!demo&&["DRAFT","VALIDATED"].includes(plan.data.content.lifecycle)&&<button className="button primary" disabled={busy} onClick={()=>doAction("plan")}>Prepare saved plan</button>}
  {!demo&&plan.data.content.lifecycle==="READY"&&!active&&<button className="button primary" disabled={busy} onClick={()=>doAction("preview")}><Play size={15}/>{selectedRun?"Preview rerun":"Preview execution"}</button>}
  {!demo&&active&&<button className="button" onClick={()=>setDialog("cancel")}><Square size={14}/> Cancel run</button>}</div>}/>
 {error&&!dialog&&<Notice error>{error}</Notice>}
 <div className="actions mb-4"><Badge value={selectedRun?.configuration.draft_research===false?"Verified inputs":"Draft research"}/><Badge value={state?.state||plan.data.content.lifecycle}/>
 {run&&<span className="mono micro muted">Run {run}</span>}{active&&<span className="micro muted"><Radio size={13} className="inline"/> {healthy?"Live progress":"Polling fallback"}</span>}</div>
 {dataset.data&&<p className="mb-4">Policies: {dataset.data.policies.map(p=>p.name+" · "+p.version).join(" / ")}</p>}
 <Panel title="Execution progress"><QueryState q={runs}><div className="panel-body spaced">
 {runs.data?.length?<Field name="Execution run"><select value={run||""} onChange={e=>setRunId(e.target.value)}>{runs.data.map(r=><option key={r.id} value={r.id}>{date(r.created_at)} · {label(r.state)} · {r.id.slice(0,8)}</option>)}</select></Field>:<p>No stored execution run. Use the explicit execution preview to start this plan.</p>}
 {progress.error&&<Notice error>{errorText(progress.error)}</Notice>}{state&&<><progress aria-label="Run completion" className="progress" max={100} value={state.completion_percent}/><div className="row" role="status"><strong>{state.completion_percent}% complete</strong>
 <span className="micro muted">{state.total} total · {state.pending} pending · {state.running} running · {state.successful} successful · {state.failed} failed · {state.cancelled} cancelled</span></div></>}
 {selectedRun?.finished_at&&<small>Run duration: {Math.max(0,Math.round((Date.parse(selectedRun.finished_at)-Date.parse(selectedRun.created_at))/1000))}s</small>}
 </div></QueryState></Panel>
 <Panel title="Model comparison" action={<Badge value={compare.data?.prompt_strategy}/>}>
 <div className="panel-body spaced">{!run?<Empty title="No stored responses"/>:<><div className="form-grid"><Field name="Scenario"><select value={scenarioId||""} onChange={e=>setScenario(e.target.value)}><option value="">Select scenario</option>{candidates.map((c,i)=><option key={c.scenario_id} value={c.scenario_id}>{label(c.category)} · {i+1} · {c.scenario_id.slice(0,8)}</option>)}</select></Field>
 <Field name="Response language"><select value={language} onChange={e=>setLanguage(e.target.value)}>{["en","hi","hinglish"].map(l=><option value={l} key={l}>{lang(l)}</option>)}</select></Field>
 <Field name="Repetition"><select value={repetition} onChange={e=>setRepetition(Number(e.target.value))}>{[...new Set(compare.data?.entries.map(e=>e.repetition)||[1])].map(r=><option key={r}>{r}</option>)}</select></Field></div>
 {scenarioId&&<QueryState q={compare}>{compare.data&&<>
 <div className="row"><span>{compare.data.policy.name} · {compare.data.policy.version}</span><Badge value={compare.data.policy_verification_status}/></div>
 {questions.length===1&&<div className="spaced"><h3>Shared applicant question</h3><p className="text-block" lang={language==="hi"?"hi":"en"}>{questions[0]}</p></div>}
 <details className="disclosure"><summary>Applicant facts and provenance</summary><Facts facts={{...compare.data.facts,ground_truth_provenance:compare.data.ground_truth_provenance}}/></details>
 <div className="grid-two">{entries.map((entry,index)=><article className="panel panel-body spaced" key={entry.model+":"+index}>
  <div className="response-head"><h3 className="wrap">{entry.model}</h3><Badge value={entry.status}/></div>
  {questions.length>1&&<p className="text-block">{entry.question}</p>}
  {!entry.responses.length&&<Empty title="No response stored"/>}
  {entry.responses.map(r=><div className="spaced" key={r.id}><div className="row micro"><Badge value={r.provider==="mock"?"Mock provider":r.result.gateway||"Live provider"}/><span>Attempt {r.attempt_number} · {r.result.latency_ms??"—"} ms · {r.result.total_tokens??"—"} tokens</span></div>
  {r.result.returned_model&&<small>Returned model: {r.result.returned_model}</small>}
  {r.result.routed_model&&r.result.routed_model!==r.result.returned_model&&<small>Gateway route: {r.result.routed_model}</small>}
  {r.result.billed_cost_inr!=null&&<small>Gateway charge: ₹{r.result.billed_cost_inr}</small>}
  {r.result.safety&&<Notice>Provider refusal or safety metadata is present.</Notice>}
  {r.result.error?<Notice error>{label(r.result.error.category)}</Notice>:r.result.text?<p className="text-block" lang={language==="hi"?"hi":"en"}>{r.result.text}</p>:<p>No text returned.</p>}
  <div className="row"><small>Finish: {label(r.result.finish_reason)} · Input {r.result.input_tokens??"—"} · Output {r.result.output_tokens??"—"}</small>{!demo&&<button className="button" disabled={busy} onClick={()=>evaluate({response_id:r.id})}>Evaluate response</button>}</div>
  {evalId&&<InterpretationDetails key={evalId} responseId={r.id} revision={evalId} method={evaluation.data?.configuration.mode}/>}</div>)}
 </article>)}</div>{!entries.length&&<Empty title="No units for this language and repetition"/>}</>}</QueryState>}</>}</div></Panel>
 <Panel title="Response evaluation" action={<Link className="text-button" href={"/findings?experiment="+id}>View findings</Link>}>
 <div className="panel-body spaced"><p>Inference stores model replies. Evaluation checks those replies. Human review records a separate decision.</p>
 <div className="toolbar"><Field name="Evaluation mode"><select value={evalMode} onChange={e=>setEvalMode(e.target.value)}><option value="deterministic">Deterministic only</option><option value="mock_hybrid" disabled={!modes.data?.mock_hybrid}>Mock hybrid{!modes.data?.mock_hybrid?" · unavailable":""}</option><option value="hybrid" disabled={!modes.data?.hybrid}>Paid hybrid{!modes.data?.hybrid?" · unavailable":""}</option><option value="hybrid_extract" disabled={!modes.data?.hybrid_extract}>Blinded semantic extraction</option></select></Field>
 {!demo&&<button className="button" disabled={busy||!run||active||(evalMode==="hybrid_extract"&&!responseSelection.trim())} onClick={()=>run&&evaluate({run_id:run})}><FlaskConical size={15}/> {evalMode==="hybrid_extract"?"Preview selected responses":"Evaluate run"}</button>}</div>
 {evalMode==="hybrid_extract"&&<Field name="Stored response IDs"><textarea value={responseSelection} onChange={e=>setResponseSelection(e.target.value)}/></Field>}
 {evaluations.data?.some(j=>j.run_id===run)&&<Field name="Existing evaluations"><select value={evalId} onChange={e=>setEvalId(e.target.value)}><option value="">Select evaluation</option>{evaluations.data.filter(j=>j.run_id===run).map(j=><option key={j.id} value={j.id}>{j.version} · {label(j.configuration.mode)} · {label(j.state)} · {j.id.slice(0,8)}</option>)}</select></Field>}
 {evalId&&<QueryState q={evaluation}>{evaluation.data&&<div className="row" role="status"><Badge value={evaluation.data.state}/><span>{evaluation.data.completed}/{evaluation.data.total} responses · evaluator {evaluation.data.version}</span></div>}</QueryState>}
 </div></Panel>
 {dialog&&<Confirm title={dialog==="start"?"Confirm model execution":dialog==="cancel"?"Cancel the running experiment?":"Confirm paid semantic evaluation"}
  onClose={()=>setDialog(null)} busy={busy} confirm={()=>dialog==="paidEvaluation"?(evalTarget&&evaluate(evalTarget,true)):doAction(dialog)} action={dialog==="cancel"?"Stop scheduling":dialog==="start"?"Start execution":"Authorize paid evaluation"}>
 {error&&<Notice error>{error}</Notice>}{dialog==="paidEvaluation"&&evalMode==="hybrid_extract"&&semanticPreview&&<><Facts facts={semanticPreview}/><p>Cost may be unavailable. Semantic results require independent review.</p></>}{dialog==="start"&&startInfo?<><Facts facts={{requests:startInfo.planned_requests,attempts:startInfo.max_attempts,concurrency:startInfo.max_concurrency,max_tokens:startInfo.max_output_tokens,estimated_cost:startInfo.estimated_cost??"Unavailable"}}/>{startInfo.blocking_errors.map(e=><Notice key={e} error>{e}</Notice>)}{startInfo.paid_provider&&<Notice>This will authorize requests to live paid providers.</Notice>}</>:<p>{dialog==="cancel"?"Pending work stops. In-flight results may still be recorded.":"The evaluator receives only the data needed to interpret the selected responses."}</p>}
 </Confirm>}
 </>}</QueryState>;
}
