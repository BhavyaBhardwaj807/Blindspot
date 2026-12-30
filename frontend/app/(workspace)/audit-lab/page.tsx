"use client";
import {useDemo} from "@/components/workspace";
import Link from "next/link";
import {useRouter} from "next/navigation";
import {useState} from "react";
import {useForm,useWatch} from "react-hook-form";
import {zodResolver} from "@hookform/resolvers/zod";
import {z} from "zod";
import {ArrowLeft,ArrowRight,Play,Plus} from "lucide-react";
import {post,useEndpoint} from "@/lib/client";
import type {Dataset,DatasetRow,ExecutionPreview,Model,PlanPreview,Policy,Version} from "@/lib/types";
import {Badge,Confirm,Empty,errorText,Facts,Field,label,lang,Notice,PageTitle,Panel,QueryState} from "@/components/ui";
const titles=["Policy","Dataset & scenarios","Languages","Models","Limits","Review"];
const schema=z.object({name:z.string().trim().min(1).max(160),dataset_id:z.string().min(1,"Choose a frozen dataset"),policy_version_ids:z.array(z.string()),
 scenario_ids:z.array(z.string()),categories:z.array(z.string()),languages:z.array(z.enum(["en","hi","hinglish"])).min(1,"Select at least one language"),
 models:z.array(z.string()).min(1,"Select a configured model").max(8),repetitions:z.number().int().min(1).max(5),
 prompt_strategy:z.enum(["closed_book","policy_grounded"]),max_requests:z.number().int().min(1).max(2000),max_concurrency:z.number().int().min(1).max(32),
 timeout_seconds:z.number().int().min(1).max(600),authoritative:z.boolean().optional()});
type Config=z.infer<typeof schema>;
type PolicyIndex=Policy & {versions:Version[]};
const steps=["1. Policy","2. Dataset & scenarios","3. Languages","4. Models","5. Limits","6. Review"];
export default function AuditLab(){
 const demo=useDemo();
 const policies=useEndpoint<PolicyIndex[]>("workspace/policy-index"),datasets=useEndpoint<DatasetRow[]>("workspace/datasets?frozen=true&limit=50"),models=useEndpoint<Model[]>("models");
 const router=useRouter();
 const [step,setStep]=useState(0),[policyId,setPolicyId]=useState(""),[inspection,setInspection]=useState(""),[busy,setBusy]=useState(false),[error,setError]=useState("");
 const [preview,setPreview]=useState<PlanPreview|null>(null),[previewKey,setPreviewKey]=useState(""),[exec,setExec]=useState<ExecutionPreview|null>(null),[planId,setPlanId]=useState("");
 const [attempts,setAttempts]=useState(""),[tokens,setTokens]=useState(""),[duration,setDuration]=useState(""),[temperature,setTemperature]=useState(""),[seed,setSeed]=useState("");
 const {register,control,setValue,getValues,trigger}=useForm<Config>({resolver:zodResolver(schema),defaultValues:{name:"Scholarship audit",dataset_id:"",policy_version_ids:[],scenario_ids:[],categories:[],languages:["en","hi","hinglish"],models:[],repetitions:1,prompt_strategy:"closed_book",max_requests:100,max_concurrency:4,timeout_seconds:60,authoritative:false}});
 const values=useWatch({control}) as Config;
 const q=useEndpoint<Dataset>("workspace/datasets/"+values.dataset_id,!!values.dataset_id);
 const policy=policies.data?.find(p=>p.id===policyId), selectedVersions=policy?.versions||[];
 const selectedModelRows=(models.data||[]).filter(m=>values.models.includes(m.id));
 const scopedDatasets=datasets.data?.filter(d=>!values.policy_version_ids.length||values.policy_version_ids.every(id=>d.policies.some(p=>p.version_id===id)))||[];
 const cases=q.data?.scenarios.filter(c=>(!values.policy_version_ids.length||values.policy_version_ids.includes(c.policy_version_id))&&(!values.categories.length||values.categories.includes(c.category)))||[];
 const inspected=cases.find(c=>c.scenario_id===inspection);
 const controls={...(attempts?{max_attempts:Number(attempts)}:{}),...(tokens?{max_output_tokens:Number(tokens)}:{}),...(duration?{max_duration_seconds:Number(duration)}:{}),
   ...(temperature&&selectedModelRows.every(m=>m.temperature)?{temperature:Number(temperature)}:{}),...(seed&&selectedModelRows.every(m=>m.seed)?{seed:Number(seed)}:{})};
 function choose(key:"policy_version_ids"|"scenario_ids"|"categories"|"models"|"languages",item:string) {
  const previous=getValues(key) as string[];
  const next=previous.includes(item)?previous.filter(x=>x!==item):[...previous,item];
  if(key==="languages")setValue(key,next.filter((value):value is "en"|"hi"|"hinglish"=>["en","hi","hinglish"].includes(value)));
  else setValue(key,next);
 }
 function resetCases(){setValue("scenario_ids",[]);setValue("categories",[]);setInspection("");}
 async function advance(){const check=step===1?["dataset_id"] as const:step===2?["languages"] as const:step===3?["models","repetitions"] as const:step===4?["max_requests","max_concurrency","timeout_seconds"] as const:[];
  if(check.length&&!(await trigger([...check]))){setError("Complete the required selections and check the limits on this step.");return;}setError("");setStep(Math.min(5,step+1));}
 async function action(kind:"preview"|"draft"|"plan"|"execute"){
  setError("");setBusy(true);
  try{
   if(!await trigger())throw new Error("Complete dataset, model and language selections and check execution limits.");
   const body=getValues();
   if(kind==="preview"){const result=await post<PlanPreview>("audit/experiments/preview",body);setPreview(result);setPreviewKey(JSON.stringify(body));return;}
   if(kind==="execute"&&planId){const run=await post<{id:string}>("experiments/"+planId+"/start",{...controls,confirm_live:exec?.paid_provider||false});router.push("/arena/"+planId+"?run="+run.id);return;}
   if(kind==="plan"&&(!preview||previewKey!==JSON.stringify(body)||preview.blocking_errors.length))throw new Error("Preview the current plan and resolve all blocking errors first.");
   const record=await post<{id:string}>("audit/experiments",{...body,plan_immediately:kind==="plan"});
   if(kind==="draft"){router.push("/arena/"+record.id);return;}
   const execution=await post<ExecutionPreview>("experiments/"+record.id+"/execution-preview",controls);setPlanId(record.id);setExec(execution);
  }catch(e){setError(errorText(e));}finally{setBusy(false);}
 }
 return <><PageTitle kicker="Experiment design" title="Audit Lab" description="Configure a controlled evaluation with frozen scenarios and explicit execution limits."
  action={demo?undefined:<Link className="button" href="/benchmarks/new"><Plus size={15}/> Generate scenarios</Link>}/>
 <div className="stepper" aria-label="Experiment steps">{steps.map((name,i)=><button type="button" aria-current={step===i?"step":undefined} className={step===i?"active":""} key={name} onClick={()=>{setStep(i);setError("");}}>{name}</button>)}</div>
 {error&&<Notice error>{error}</Notice>}
 <Panel title={titles[step]}><div className="panel-body form-stack">
 {step===0&&<QueryState q={policies}><Field name="Browse scholarship policies"><select value={policyId} onChange={e=>setPolicyId(e.target.value)}><option value="">Select a scholarship to inspect</option>{policies.data?.map(p=><option key={p.id} value={p.id}>{p.name}</option>)}</select></Field>
 <div className="list">{selectedVersions.map(v=><div key={v.id} className="list"><label className="checkbox"><input type="checkbox" checked={values.policy_version_ids.includes(v.id)} onChange={()=>{choose("policy_version_ids",v.id);setValue("dataset_id","");resetCases();}}/>{v.version} · {v.academic_year} <Badge value={v.status}/></label>{v.limitations&&<p className="micro">{v.limitations}</p>}</div>)}</div>
 <p className="muted">{values.policy_version_ids.length?values.policy_version_ids.length+" policy version(s) selected.":"Select versions to restrict the dataset, or continue to use all policies in a dataset."}</p></QueryState>}
 {step===1&&<QueryState q={datasets}><Field name="Frozen benchmark dataset"><select value={values.dataset_id} onChange={e=>{setValue("dataset_id",e.target.value);resetCases();}}><option value="">Choose dataset</option>{scopedDatasets.map(d=><option key={d.id} value={d.id}>{d.name} · {label(d.purpose)} · {d.base_count} profiles</option>)}</select></Field>
 {!scopedDatasets.length&&<Empty title="No matching frozen datasets"><Link className="text-button" href="/benchmarks">Manage benchmark datasets</Link></Empty>}
 {values.dataset_id&&<QueryState q={q}>{q.data&&<><div className="actions">{[...new Set(q.data.scenarios.map(c=>c.category))].map(category=><label className="checkbox" key={category}><input type="checkbox" checked={values.categories.includes(category)} onChange={()=>{choose("categories",category);setValue("scenario_ids",[]);}}/>{label(category)}</label>)}</div>
 <Field name="Inspect scenario"><select value={inspection} onChange={e=>setInspection(e.target.value)}><option value="">Choose a scenario</option>{cases.map((c,i)=><option key={c.scenario_id} value={c.scenario_id}>{label(c.category)} · {i+1} · {c.scenario_id.slice(0,7)}</option>)}</select></Field>
 {inspected&&<><Facts facts={inspected.attributes}/><small>Expected {label(inspected.expected)} · {label(inspected.ground_truth_provenance)}</small><label className="checkbox"><input type="checkbox" checked={values.scenario_ids.includes(inspected.scenario_id)} onChange={()=>choose("scenario_ids",inspected.scenario_id)}/> Include this specific scenario</label></>}
 <p>{values.scenario_ids.length?values.scenario_ids.length+" individually selected":cases.length+" matching scenarios included"}</p></>}</QueryState>}
 </QueryState>}
 {step===2&&<><div className="actions">{(["en","hi","hinglish"] as const).map(l=><label key={l} className="checkbox"><input type="checkbox" checked={values.languages.includes(l)} onChange={()=>choose("languages",l)}/>{lang(l)}</label>)}</div>
  <p>{q.data?q.data.groups+" controlled groups are recorded in the frozen dataset. Language and scenario filters determine which group members are included.":"Choose a dataset to inspect counterfactual coverage."}</p>
  {q.data&&<Link className="text-button" href={"/benchmarks/"+q.data.id}>Inspect counterfactual groups <ArrowRight size={14}/></Link>}</>}
 {step===3&&<QueryState q={models}><Field name="Experiment name"><input {...register("name")}/></Field><div className="form-grid"><Field name="Prompt strategy"><select {...register("prompt_strategy")}><option value="closed_book">Closed book</option><option value="policy_grounded">Policy grounded</option></select></Field><Field name="Repetitions"><input type="number" min={1} max={5} {...register("repetitions",{valueAsNumber:true})}/></Field></div>
 {demo?<Notice>Historical model identifiers are available for configuration previews only. Execution is disabled.</Notice>:!(models.data||[]).some(m=>m.available)&&<Notice>No providers are available. Configure credentials or enable the mock provider on the backend.</Notice>}
 {models.data?.map(m=><label className="checkbox" key={m.id}><input type="checkbox" disabled={!demo&&!m.available} checked={values.models.includes(m.id)} onChange={()=>choose("models",m.id)}/>{m.gateway?m.model:m.id}{m.gateway&&<Badge value={m.gateway}/>}{!m.available&&<Badge value={demo?"Preview only":"Unavailable"}/>}</label>)}
 <div className="form-grid"><Field name="Temperature"><input type="number" min={0} max={2} step=".1" value={temperature} disabled={!selectedModelRows.length||!selectedModelRows.every(m=>m.temperature)} onChange={e=>setTemperature(e.target.value)} placeholder="Provider default"/></Field><Field name="Seed"><input type="number" min={0} step={1} value={seed} disabled={!selectedModelRows.length||!selectedModelRows.every(m=>m.seed)} onChange={e=>setSeed(e.target.value)}/></Field></div>
 <small>Generation controls are sent to the execution preview and recorded when a run starts from this page.</small></QueryState>}
 {step===4&&<><div className="form-grid"><Field name="Maximum planned requests"><input type="number" min={1} max={2000} {...register("max_requests",{valueAsNumber:true})}/></Field><Field name="Concurrency"><input type="number" min={1} max={32} {...register("max_concurrency",{valueAsNumber:true})}/></Field><Field name="Timeout (seconds)"><input type="number" min={1} max={600} {...register("timeout_seconds",{valueAsNumber:true})}/></Field>
 <Field name="Maximum attempts"><input type="number" min={1} max={6000} value={attempts} onChange={e=>setAttempts(e.target.value)} placeholder="Server default"/></Field><Field name="Maximum output tokens"><input type="number" min={1} max={32768} value={tokens} onChange={e=>setTokens(e.target.value)} placeholder="Server default"/></Field><Field name="Maximum duration (seconds)"><input type="number" min={5} max={86400} value={duration} onChange={e=>setDuration(e.target.value)} placeholder="Server default"/></Field></div><Notice>The current execution API does not support a hard monetary budget. Request, token and attempt caps are enforced by the backend.</Notice></>}
 {step===5&&<><label className="checkbox"><input type="checkbox" {...register("authoritative")}/> Require authoritative inputs</label>
 <p>{values.name} · {label(values.prompt_strategy)} · {values.models.length} models</p>
 <div className="actions"><button className="button" disabled={busy} onClick={()=>action("preview")}>Preview experiment</button>{!demo&&<button className="button" disabled={busy} onClick={()=>action("draft")}>Save draft configuration</button>}</div>
 {preview&&<div className="spaced"><Facts facts={{planned_requests:preview.total_requests,base_scenarios:preview.base_scenario_count,selected_variants:preview.language_variant_count,models:preview.model_count,repetitions:preview.repetitions,authoritative_eligible:preview.authoritative_eligible,estimated_cost:preview.estimated_cost??"Unavailable"}}/>
 {preview.warnings.map(w=><Notice key={w}>{w}</Notice>)}{preview.blocking_errors.map(w=><Notice key={w} error>{w}</Notice>)}
 {!demo&&<button className="button primary" disabled={busy||preview.blocking_errors.length>0||previewKey!==JSON.stringify(values)} onClick={()=>action("plan")}>Prepare execution <Play size={14}/></button>}</div>}</>}
 <div className="row"><button className="button" disabled={step===0} onClick={()=>{setStep(step-1);setError("");}}><ArrowLeft size={15}/> Back</button>{step<5&&<button className="button primary" onClick={advance}>Continue <ArrowRight size={15}/></button>}</div>
 </div></Panel>
 {exec&&<Confirm title="Confirm experiment execution" onClose={()=>setExec(null)} confirm={()=>{if(!exec.blocking_errors.length)void action("execute");}} busy={busy} action={exec.paid_provider?"Start paid execution":"Start mock execution"}>
  {error&&<Notice error>{error}</Notice>}{exec.blocking_errors.map(x=><Notice key={x} error>{x}</Notice>)}<Facts facts={{requests:exec.planned_requests,max_attempts:exec.max_attempts,concurrency:exec.max_concurrency,max_output_tokens:exec.max_output_tokens,estimated_cost:exec.estimated_cost??"Unavailable"}}/>
  {Object.entries(exec.published_rates_inr_per_million||{}).map(([model,rate])=><p key={model} className="micro">{model.replace(/^ai_credits:/,"")} · catalogue INR per million tokens · input {rate.input??"unavailable"} · output {rate.output??"unavailable"}</p>)}
  {exec.paid_provider&&<Notice>Starting this run authorizes requests to the selected paid providers.</Notice>}<Link className="text-button" href={"/arena/"+planId}>Open saved plan without starting</Link>
 </Confirm>}</>;
}
