"use client";
import {useState} from "react";
import {useRouter} from "next/navigation";
import {useQueryClient} from "@tanstack/react-query";
import {useForm} from "react-hook-form";
import {zodResolver} from "@hookform/resolvers/zod";
import {z} from "zod";
import {post,useEndpoint} from "@/lib/client";
import type {Policy,Version} from "@/lib/types";
import {errorText,Field,label,Notice,PageTitle,Panel,QueryState} from "@/components/ui";
const schema=z.object({name:z.string().trim().min(1).max(160),version:z.string().min(1,"Choose a policy version"),purpose:z.enum(["development","regression","held_out","demonstration"]),seed:z.number().int(),limit:z.number().int().min(1).max(120),baseline:z.string().min(2),mode:z.enum(["generated","manual"])});
export default function NewDataset(){
 const q=useEndpoint<(Policy&{versions:Version[]})[]>("workspace/policy-index"), router=useRouter(),cache=useQueryClient();
 const [error,setError]=useState("");
 const {register,handleSubmit,formState}=useForm<z.infer<typeof schema>>({resolver:zodResolver(schema),defaultValues:{name:"Scholarship scenarios",version:"",purpose:"development",seed:21,limit:12,baseline:"{}",mode:"generated"}});
 async function save(form:z.infer<typeof schema>){setError("");try{const baseline=z.record(z.string(),z.unknown()).parse(JSON.parse(form.baseline));
   const result=await post<{id:string}>("audit/datasets",{name:form.name,policy_version_id:form.version,purpose:form.purpose,seed:form.seed,
    limit:form.mode==="manual"?1:form.limit,baseline,preview:true,...(form.mode==="manual"?{manual_scenarios:[baseline]}:{})});
   await cache.invalidateQueries({predicate:q=>String(q.queryKey[0]).startsWith("workspace/datasets")});router.push("/benchmarks/"+result.id);
 }catch(e){setError(errorText(e));}}
 return <><PageTitle title="Generate scenarios" description="Create a draft from synthetic applicant facts and a specific policy version."/>
 <Panel title="Dataset configuration"><QueryState q={q}><form className="panel-body form-stack" onSubmit={handleSubmit(save)}>{error&&<Notice error>{error}</Notice>}
 {Object.values(formState.errors).map((err,i)=><Notice key={i} error>{err.message||"Check this field"}</Notice>)}
 <Field name="Dataset name"><input {...register("name")}/></Field><Field name="Policy version"><select {...register("version")}><option value="">Choose a policy version</option>{q.data?.flatMap(p=>p.versions.map(v=><option key={v.id} value={v.id}>{p.name} · {v.academic_year} · {label(v.status)}</option>))}</select></Field>
 <div className="form-grid"><Field name="Purpose"><select {...register("purpose")}>{["development","regression","held_out","demonstration"].map(x=><option key={x} value={x}>{label(x)}</option>)}</select></Field>
 <Field name="Generation mode"><select {...register("mode")}><option value="generated">Seeded policy mutations</option><option value="manual">Single manual scenario</option></select></Field>
 <Field name="Seed"><input type="number" {...register("seed",{valueAsNumber:true})}/></Field><Field name="Scenario limit"><input type="number" min={1} max={120} {...register("limit",{valueAsNumber:true})}/></Field></div>
 <Field name="Applicant facts (JSON)"><textarea className="mono" rows={6} {...register("baseline")}/></Field><small>Use supported rule attributes from the Policy Library. Missing facts are accepted. Use synthetic data only.</small>
 <button className="button primary" disabled={formState.isSubmitting}>{formState.isSubmitting?"Generating…":"Create draft dataset"}</button></form></QueryState></Panel></>;
}
