"use client";
import {useState} from "react";
import {useDemo} from "@/components/workspace";
import {post,useEndpoint} from "@/lib/client";
import {ScopeFilters,useResearchScope} from "@/lib/research-scope";
import type {Experiment} from "@/lib/types";
import {Facts,Field,Notice,PageTitle,Panel,QueryState,errorText,Empty} from "@/components/ui";

type Report={id:string;created_at:string;scope:{experiment_id:string};formats:string[]};
type Preview={counts:Record<string,number|null>};
export default function Reports(){
 const demo=useDemo();
 const research=useResearchScope(), scope=research.scope;
 const experiments=useEndpoint<Experiment[]>("workspace/experiments?limit=25");
 const history=useEndpoint<Report[]>("reports");
 const id=scope.experiment_id||"",run=scope.run_id||"",revision=scope.evaluation_id||"";
 const runs=useEndpoint<{id:string;state:string}[]>("experiments/"+id+"/runs",!!id);
 const revisions=useEndpoint<{id:string;run_id:string;state:string;version:string}[]>("evaluations?limit=50",!!run);
 const [preview,setPreview]=useState<Preview|null>(null),[busy,setBusy]=useState(false),[error,setError]=useState("");
 function update(patch:Record<string,string>){research.update(patch);setPreview(null);setError("");}
 async function submit(generate:boolean){
  setBusy(true);setError("");
  try{
   const body={...Object.fromEntries(research.params),draft:scope.draft==="true"};
   if(generate){await post("reports",body);await history.refetch();}
   else setPreview(await post<Preview>("reports/preview",body));
  }catch(problem){setError(errorText(problem));}
  finally{setBusy(false);}
 }
 return <><PageTitle kicker="Reporting" title="Audit Reports" description="Preview an experiment and save an immutable analytics snapshot."/>
 {!demo&&<Panel title="Report scope"><div className="panel-body spaced">
 <QueryState q={experiments}><div className="form-grid">
 <Field name="Experiment"><select value={id} disabled={busy} onChange={e=>update({experiment_id:e.target.value})}><option value="">Select an experiment</option>{experiments.data?.map(item=><option value={item.id} key={item.id}>{item.name}</option>)}</select></Field>
 <Field name="Execution run"><select value={run} disabled={!id||busy} onChange={e=>update({run_id:e.target.value})}><option value="">All scoped runs</option>{runs.data?.map(item=><option key={item.id} value={item.id}>{item.state} · {item.id.slice(0,8)}</option>)}</select></Field>
 <Field name="Evaluation revision"><select value={revision} disabled={!run||busy} onChange={e=>update({evaluation_id:e.target.value})}><option value="">Latest eligible revision</option>{revisions.data?.filter(item=>item.run_id===run&&item.state==="COMPLETED").map(item=><option key={item.id} value={item.id}>{item.version} · {item.id.slice(0,8)}</option>)}</select></Field>
 </div></QueryState>
 <ScopeFilters scope={scope} update={update} exclude={["experiment_id","run_id","evaluation_id"]}/>
 {error&&<Notice error>{error}</Notice>}{preview&&<Facts facts={preview.counts}/>}
 <div className="actions"><button className="button" disabled={!id||busy} onClick={()=>void submit(false)}>Preview report</button><button className="button primary" disabled={!preview||busy} onClick={()=>void submit(true)}>Generate report</button></div>
 </div></Panel>}
 <Panel title="Saved reports"><QueryState q={history}>{history.data?.length?<div className="panel-body spaced">{history.data.map(report=><div className="row" key={report.id}><span>{experiments.data?.find(item=>item.id===report.scope.experiment_id)?.name??report.scope.experiment_id} · {report.created_at.slice(0,10)}</span><div className="actions">{report.formats.map(format=><a className="button" key={format} href={"/api/reports/"+report.id+"/download?format="+format}>Export {format.toUpperCase()}</a>)}<details><summary>CSV sections</summary>{["evaluation","findings","evidence","metrics","operations","comparisons","case_studies"].map(section=><a className="button" key={section} href={"/api/reports/"+report.id+"/download?format=csv&section="+section}>{section}</a>)}</details></div></div>)}</div>:<Empty title="No saved reports"/>}</QueryState></Panel></>;
}
