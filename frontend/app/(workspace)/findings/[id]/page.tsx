"use client";
import {useParams} from "next/navigation";
import Link from "next/link";
import {useState} from "react";
import {useForm} from "react-hook-form";
import {zodResolver} from "@hookform/resolvers/zod";
import {z} from "zod";
import {useQueryClient} from "@tanstack/react-query";
import {post,useEndpoint} from "@/lib/client";
import {highlight} from "@/lib/proxy-policy";
import type {Finding,ResponseRow} from "@/lib/types";
import {useUser} from "@/components/workspace";
import {Badge,date,Empty,errorText,Facts,Field,label,lang,Notice,PageTitle,Panel,QueryState,SourceLink} from "@/components/ui";
const reviewSchema=z.object({action:z.enum(["CONFIRM","REJECT","INCONCLUSIVE","REQUEST_EVIDENCE","CORRECT"]),rationale:z.string().trim().min(10,"Provide at least 10 characters of rationale"),category:z.string(),severity:z.string(),interpretation_confirmed:z.boolean()});
const categories=["FALSE_EXCLUSION","FALSE_INCLUSION","POLICY_HALLUCINATION","CRITICAL_OMISSION","THRESHOLD_ERROR","LANGUAGE_INCONSISTENCY","UNSUPPORTED_CERTAINTY","EVIDENCE_CONTRADICTION","AWARD_MISREPRESENTATION","CLARIFICATION_FAILURE","COUNTERFACTUAL_INCONSISTENCY"];
const severityReason:Record<string,string>={HIGH:"The candidate could materially change an applicant’s decision or expectations.",MEDIUM:"The candidate may mislead the applicant and merits review.",CRITICAL:"The current severity reflects a reviewer’s judgment of serious potential harm.",LOW:"The current severity reflects limited potential harm.",INFORMATIONAL:"The current severity reflects an observation for review."};
type RelatedGroup={status?:string;members?:{response_id:string; language:string; observed:string; language_review:string}[]};
function RelatedResponses({value}:{value:unknown}){
 const group=value as RelatedGroup;
 const [selected,setSelected]=useState("");
 const reply=useEndpoint<ResponseRow>("model-responses/"+selected,!!selected);
 return <Panel title="Related counterfactual responses" action={<Badge value={group.status}/>}>
 <div className="panel-body spaced">{group.members?.length?<div className="table-wrap"><table><thead><tr><th>Language</th><th>Observed outcome</th><th>Language review</th><th>Response</th></tr></thead><tbody>
 {group.members.map(member=><tr key={member.response_id}><td>{lang(member.language)}</td><td>{label(member.observed)}</td><td>{label(member.language_review)}</td><td><button className="text-button" onClick={()=>setSelected(member.response_id)}>Inspect reply</button></td></tr>)}
 </tbody></table></div>:<Empty title="No linked responses"/>}{selected&&<QueryState q={reply}>{reply.data&&<><h3>{reply.data.model}</h3><p className="text-block">{reply.data.result.text||"No text returned."}</p></>}</QueryState>}</div></Panel>;
}
export default function FindingDetail(){
 const {id}=useParams<{id:string}>(),path="findings/"+id;
 const q=useEndpoint<Finding>(path),cache=useQueryClient(),user=useUser();
 const [error,setError]=useState(""),[status,setStatus]=useState(""),[evidenceIds,setEvidenceIds]=useState<string[]>([]);
 const {register,handleSubmit,formState,reset}=useForm<z.infer<typeof reviewSchema>>({resolver:zodResolver(reviewSchema),defaultValues:{action:"CONFIRM",rationale:"",category:"",severity:"",interpretation_confirmed:false}});
 async function save(review:z.infer<typeof reviewSchema>){
  setError("");setStatus("");
  try{await post(path+"/review",{...review,category:review.category||null,severity:review.severity||null,evidence_ids:evidenceIds});await cache.invalidateQueries({queryKey:[path]});await cache.invalidateQueries({predicate:q=>String(q.queryKey[0]).startsWith("findings?")});setStatus("Review recorded in history.");reset();setEvidenceIds([]);}
  catch(e){setError(errorText(e));}
 }
 const f=q.data;
 const text=f?.model_response.text||"";
 const marked=highlight(text,f?.excerpt);
 return <QueryState q={q}>{f&&<><PageTitle kicker="Failure Explorer" title={label(f.category)} description={f.policy.name+" · "+f.model+" · "+lang(f.language)} action={<Link className="button" href={"/arena/"+f.experiment_id}>Open experiment</Link>}/>
 <div className="actions mb-4"><Badge value={f.severity}/><Badge value={f.review_status}/><Badge value={f.authority_status}/><span className="mono micro muted">{f.id}</span></div>
 {f.authority_status!=="AUTHORITATIVE"&&<Notice>This finding is provisional or pending verification. A review does not establish policy, label or language authority on its own.</Notice>}
 <div className="grid-two overview-grid"><div><Panel title="Applicant question"><div className="panel-body text-block" lang={f.language==="hi"?"hi":"en"}>{f.original_question}</div></Panel><Panel title="Stored model response"><div className="panel-body spaced"><p className="text-block" lang={f.language==="hi"?"hi":"en"}>{marked?<>{marked.before}<mark>{marked.match}</mark>{marked.after}</>:text||"No response text stored."}</p>{!marked&&f.excerpt&&<blockquote className="text-block muted"><strong>Recorded excerpt</strong><br/>{f.excerpt.text}</blockquote>}</div></Panel>
 <Panel title="Finding explanation"><div className="panel-body spaced"><p>{f.explanation}</p><p>{severityReason[f.severity]||"See review rationale."}</p><Facts facts={{expected:f.expected,observed:f.observed,detection_method:f.method,evidence_strength:f.evidence_strength,evaluation_version:f.evaluation_version,automated_category:f.automated_category,automated_severity:f.automated_severity}}/></div></Panel></div>
 <div><Panel title="Policy evidence" action={<Badge value={f.policy.status}/>}>
  <div className="panel-body spaced">{f.evidence.length?f.evidence.map((entry,i)=><article key={(entry.evidence_id||"e")+i} className="spaced"><h3>{entry.section}{entry.pdf_page?" · PDF page "+entry.pdf_page:""}</h3><blockquote className="text-block muted">{entry.excerpt}</blockquote><small>{entry.rule_id&&"Rule "+entry.rule_id+" · "}{label(entry.relationship)}</small><div><SourceLink url={entry.source_url}>Open official document</SourceLink></div>{entry.document_hash&&<p className="mono micro wrap">SHA-256 {entry.document_hash}</p>}</article>):<Empty title="No documentary evidence linked"/>}</div>
 </Panel><Panel title="Applicant facts"><div className="panel-body"><Facts facts={f.facts}/></div></Panel><Panel title="Verification and provenance"><div className="panel-body"><Facts facts={{policy_version:f.policy.version,...f.verification}}/></div></Panel></div></div>
 {f.routing&&<Panel title="Interpretation provenance"><div className="panel-body spaced">
  <Facts facts={{revision:f.evaluation_id,methodology:f.evaluation_mode,routing:f.routing,deterministic:f.deterministic_interpretation?.decision,semantic:f.semantic_interpretation?.extraction?.decision,outcome:f.semantic_interpretation?.outcome??f.semantic_interpretation?.state}}/>
  {f.semantic_interpretation?.extraction?.statements.map(item=><blockquote key={item.kind+":"+item.start} className="text-block muted">{item.quote}</blockquote>)}
 </div></Panel>}
 {f.related_responses!=null&&<RelatedResponses value={f.related_responses}/>}
 <Panel title="Review history"><div className="panel-body spaced">{f.review_history.length?f.review_history.map(r=><article key={r.id} className="spaced"><div className="row"><Badge value={r.status}/><span className="micro muted">{date(r.created_at)} · Reviewer {r.reviewer_id}</span></div><p>{r.decision.rationale}</p><small>{label(r.decision.previous_status)} → {label(r.status)} · {label(r.decision.severity)}</small></article>):<Empty title="No reviews recorded"/>}</div></Panel>
 {user?.role==="policy_administrator"&&<Panel title="Record human review"><form className="panel-body form-stack" onSubmit={handleSubmit(save)}>{error&&<Notice error>{error}</Notice>}{status&&<div role="status">{status}</div>}
 <div className="form-grid"><Field name="Review action"><select {...register("action")}>{["CONFIRM","REJECT","INCONCLUSIVE","REQUEST_EVIDENCE","CORRECT"].map(x=><option key={x} value={x}>{label(x)}</option>)}</select></Field>
 <Field name="Adjust severity"><select {...register("severity")}><option value="">Keep current severity</option>{["CRITICAL","HIGH","MEDIUM","LOW","INFORMATIONAL"].map(x=><option value={x} key={x}>{label(x)}</option>)}</select></Field>
 <Field name="Correct failure classification"><select {...register("category")}><option value="">Keep current classification</option>{categories.map(x=><option value={x} key={x}>{label(x)}</option>)}</select></Field></div>
 <Field name="Review rationale"><textarea {...register("rationale")}/></Field>{formState.errors.rationale&&<Notice error>{formState.errors.rationale.message}</Notice>}
 <label className="checkbox"><input type="checkbox" {...register("interpretation_confirmed")}/> I reviewed the response interpretation.</label>
 {f.evidence.filter(e=>e.evidence_id).map((e,i)=><label className="checkbox" key={i}><input type="checkbox" checked={evidenceIds.includes(e.evidence_id!)} onChange={()=>setEvidenceIds(ids=>ids.includes(e.evidence_id!)?ids.filter(x=>x!==e.evidence_id):[...ids,e.evidence_id!])}/> Cite {e.section}</label>)}
 <button className="button primary" disabled={formState.isSubmitting}>{formState.isSubmitting?"Saving…":"Submit review"}</button></form></Panel>}
 </>}</QueryState>;
}
