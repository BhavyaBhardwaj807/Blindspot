"use client";
import {Suspense,useState} from "react";
import {useSearchParams} from "next/navigation";
import {useForm} from "react-hook-form";
import {zodResolver} from "@hookform/resolvers/zod";
import {z} from "zod";
import {ArrowRight,Radar} from "lucide-react";
import {post} from "@/lib/client";
import {Field,Notice,errorText} from "@/components/ui";
const schema=z.object({email:z.email("Enter a valid email"),password:z.string().min(12,"Use at least 12 characters").max(128)});
type Credentials=z.infer<typeof schema>;
function Login({demo}:{demo:boolean}){
 const [registration,setRegistration]=useState(false);
 const [error,setError]=useState("");
 const search=useSearchParams();
 const {register,handleSubmit,formState}=useForm<Credentials>({resolver:zodResolver(schema)});
 async function submit(data:Credentials){setError("");try{
  if(registration)await post("auth/register",data);
  await post("auth/login",data);location.replace("/overview");
 }catch(e){setError(errorText(e));}}
 return <main className="login-wrap"><section className="login-art"><span className="brand-icon"><Radar size={25}/></span><div><div className="eyebrow">BLINDSPOT</div><h1>See what<br/>AI misses.</h1><p>Audit AI guidance for scholarship applicants across languages and policies.</p></div><span className="login-caption">Research workspace · Scholarship eligibility</span></section>
 <section className="login-panel"><form onSubmit={handleSubmit(submit)} className="login-form"><div className="eyebrow">Workspace access</div><h2>{registration?"Create your account":"Sign in to Blindspot"}</h2><p>{registration?"Register as an auditor.":"Use your assigned account."}</p>
 {search.has("expired")&&<Notice>Your session expired. Sign in again.</Notice>}{error&&<Notice error>{error}</Notice>}
 <Field name="Email"><input type="email" placeholder="auditor@example.com" autoComplete="email" {...register("email")}/></Field>{formState.errors.email&&<p role="alert">{formState.errors.email.message}</p>}
 <Field name="Password"><input type="password" autoComplete={registration?"new-password":"current-password"} {...register("password")}/></Field>{formState.errors.password&&<p role="alert">{formState.errors.password.message}</p>}
 <button className="button primary" disabled={formState.isSubmitting}>{formState.isSubmitting?"Please wait…":registration?"Create account":"Sign in"}<ArrowRight size={16}/></button>
 {!demo&&<button className="text-button" type="button" onClick={()=>{setRegistration(!registration);setError("");}}>{registration?"Return to sign in":"Create an auditor account"}</button>}
 </form></section></main>;
}
export default function LoginPage({demo}:{demo:boolean}){return <Suspense><Login demo={demo}/></Suspense>;}
