"use client";
import Link from "next/link";
import {useParams,useRouter} from "next/navigation";
import {useState} from "react";
import {useQueryClient} from "@tanstack/react-query";
import {api,post,useEndpoint} from "@/lib/client";
import type {Dataset,Scenario} from "@/lib/types";
import {Badge,Confirm,Empty,errorText,Facts,Field,label,lang,Notice,PageTitle,Pager,Panel,QueryState} from "@/components/ui";
export default function BenchmarkDetail(){
 const {id}=useParams<{id:string}>();
 const path="workspace/datasets/"+id;
 const q=useEndpoint<Dataset>(path),cache=useQueryClient(),router=useRouter();
 const [offset,setOffset]=useState(0),[category,setCategory]=useState(""),[scenario,setScenario]=useState<Scenario|null>(null),[variant,setVariant]=useState(0);
 const [action,setAction]=useState<"freeze"|"version"|"export"|null>(null),[busy,setBusy]=useState(false),[error,setError]=useState(""),[manual,setManual]=useState(false),[facts,setFacts]=useState("{}"),[policy,setPolicy]=useState("");
 const d=q.data,frozen=d?.lifecycle==="FROZEN";
 const filtered=d?.scenarios.filter(c=>!category||c.category===category)||[];
 const selected=scenario&&d?.scenarios.find(c=>c.scenario_id===scenario.scenario_id);
 const v=selected?.variants[variant];
 async function perform(which:typeof action|"manual"){setBusy(true);setError("");try{
   if(which==="export"){const payload=await api<unknown>("audit/datasets/"+id+"/export");const url=URL.createObjectURL(new Blob([JSON.stringify(payload,null,2)],{type:"application/json"}));const anchor=document.createElement("a");anchor.href=url;anchor.download="blindspot-dataset-"+id+".json";anchor.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}
   else if(which==="version"){const result=await post<{id:string}>("audit/datasets/"+id+"/versions");router.push("/benchmarks/"+result.id);}
   else if(which==="freeze"){await post("audit/datasets/"+id+"/freeze");}
   else if(which==="manual"){const attributes:unknown=JSON.parse(facts);if(!attributes||typeof attributes!=="object"||Array.isArray(attributes))throw new Error("Enter a JSON object of applicant facts.");
     await post("audit/datasets/"+id+"/scenarios",{attributes,...(policy?{policy_version_id:policy}:{})});setManual(false);}
   await cache.invalidateQueries({queryKey:[path]});await cache.invalidateQueries({predicate:q=>String(q.queryKey[0]).startsWith("workspace/datasets?")});setAction(null);
 }catch(e){setError(errorText(e));}finally{setBusy(false);}}
 return <QueryState q={q}>{d&&<><PageTitle kicker="Benchmarks" title={d.name} description={label(d.purpose)+" · Version "+d.id.slice(0,8)}
  action={<div className="actions">{frozen?<><button className="button" onClick={()=>setAction("version")}>Create new version</button><button className="button" onClick={()=>setAction("export")}>Export JSON</button></>:<><button className="button" onClick={()=>setManual(!manual)}>Add manual scenario</button><button className="button primary" onClick={()=>setAction("freeze")}>Freeze dataset</button></>}</div>}/>
 <div className="actions mb-4"><Badge value={d.lifecycle}/>{d.preview&&<Badge value="Draft research"/>}<Link className="text-button" href="/audit-lab">Configure experiment</Link></div>
 {d.purpose==="held_out"&&<Notice>Held-out expected labels are hidden in the browser view. A deliberate export contains the full frozen snapshot.</Notice>}
 {error&&!action&&<Notice error>{error}</Notice>}
 {manual&&!frozen&&<Panel title="Manual scenario"><form className="panel-body form-stack" onSubmit={e=>{e.preventDefault();void perform("manual");}}>{d.policies.length>1&&<Field name="Policy version"><select value={policy} onChange={e=>setPolicy(e.target.value)}><option value="">Use primary version</option>{d.policies.map(p=><option key={p.version_id} value={p.version_id}>{p.name}</option>)}</select></Field>}<Field name="Applicant facts (JSON)"><textarea value={facts} onChange={e=>setFacts(e.target.value)}/></Field><button className="button primary" disabled={busy}>Add scenario</button></form></Panel>}
 <Panel title="Dataset snapshot"><div className="panel-body"><Facts facts={{profiles:d.base_count,variants:d.variants,counterfactual_groups:d.groups,
   policy_versions:d.policies.map(p=>p.name+" · "+p.version).join(", "),fingerprint:d.fingerprint??"Available after freezing"}}/></div></Panel>
 <Panel title="Scenarios" action={<select className="button" aria-label="Scenario category" value={category} onChange={e=>{setCategory(e.target.value);setOffset(0);}}><option value="">All categories</option>{[...new Set(d.scenarios.map(c=>c.category))].map(x=><option key={x} value={x}>{label(x)}</option>)}</select>}>
 {filtered.length?<div className="table-wrap"><table><thead><tr><th>Scenario</th><th>Category</th><th>Variants</th><th>Expected result</th><th>Provenance</th></tr></thead><tbody>{filtered.slice(offset,offset+15).map(c=><tr key={c.scenario_id}><td><button className="text-button mono" onClick={()=>{setScenario(c);setVariant(0);}}>{c.scenario_id.slice(0,10)}</button></td><td>{label(c.category)}</td><td>{c.variants.length}</td><td>{d.purpose==="held_out"?"Held out":label(c.expected)}</td><td>{label(c.ground_truth_provenance)}</td></tr>)}</tbody></table></div>:<Empty title="No matching scenarios"/>}<Pager offset={offset} count={filtered.slice(offset,offset+15).length} limit={15} onPage={setOffset}/></Panel>
 {selected&&<div className="grid-two"><Panel title="Applicant facts"><div className="panel-body"><Facts facts={selected.attributes}/></div></Panel><Panel title="Language variants"><div className="panel-body spaced"><Field name="Language variant"><select value={variant} onChange={e=>setVariant(Number(e.target.value))}>{selected.variants.map((r,i)=><option key={r.variant_id||i} value={i}>{lang(r.language)} · {label(r.style)}</option>)}</select></Field>
 {v&&<><Badge value={v.validation_status}/><p lang={v.language==="hi"?"hi":"en"} className="text-block">{v.query}</p></>}</div></Panel></div>}
 <Panel title="Controlled relationships"><div className="panel-body spaced">{(selected?d.counterfactual_groups.filter(g=>g.scenario_ids.includes(selected.scenario_id)):d.counterfactual_groups).slice(0,20).map(g=><div key={g.group_id} className="row micro"><span>{label(g.type)} · {label(g.changed_dimension)}</span><span>{g.scenario_ids.length} scenarios{g.expected_behavior?" · "+label(g.expected_behavior):""}</span></div>)}{!d.counterfactual_groups.length&&<Empty title="No groups recorded"/>}<small>Select a scenario to inspect its relationships. Up to 20 are shown at once.</small></div></Panel>
 {action&&<Confirm title={action==="freeze"?"Freeze this dataset?":action==="version"?"Create a draft version?":"Export the frozen dataset?"} busy={busy} onClose={()=>setAction(null)} confirm={()=>perform(action)}>{error&&<Notice error>{error}</Notice>}<p>{action==="freeze"?"The current scenarios and versions become immutable. Create a new version for further changes.":action==="version"?"The current frozen version stays available.":"The JSON includes the frozen policy, scenario and expected outcome snapshots. Treat held-out labels as restricted research material."}</p></Confirm>}
 </>}</QueryState>;
}
