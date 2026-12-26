"use client";

import {AlertCircle, ArrowUpRight, ChevronLeft, ChevronRight, CircleHelp, Loader2, Radar, X} from "lucide-react";
import {type ReactNode, useEffect, useRef} from "react";
import Link from "next/link";
import {safeHref} from "@/lib/proxy-policy";

export const label = (value?: string | null) => value ? value.replace(/[_-]/g," ").replace(/\b\w/g,c=>c.toUpperCase()) : "Unavailable";
export const lang = (value:string) => ({en:"English",hi:"Hindi",hinglish:"Hinglish"}[value] || value);
export const date = (value?:string|null) => value ? new Date(value).toLocaleDateString("en-IN",{day:"2-digit",month:"short",year:"numeric"}) : "—";
export const errorText=(error:unknown)=>error instanceof Error ? error.message : "Request failed";
export function Badge({value}:{value?:string|null}) {
 const style = /^(VERIFIED|AUTHORITATIVE|FROZEN|COMPLETED|SUCCEEDED|CONFIRMED|ELIGIBLE|READY)$/i.test(value||"")?"good":
 /FAIL|REJECT|CRITICAL|HIGH|^INELIGIBLE/i.test(value||"")?"bad": /DRAFT|PROVISIONAL|PENDING|REVIEW|INCONCLUSIVE|RUNNING|MOCK/i.test(value||"")?"warn":"neutral";
 return <span className={"badge "+style}>{label(value)}</span>;
}
export function PageTitle({kicker,title,description,action}:{kicker?:string;title:string;description:string;action?:ReactNode}) {
 return <header className="page-title"><div>{kicker&&<div className="eyebrow">{kicker}</div>}<h1>{title}</h1><p>{description}</p></div>{action}</header>;
}
export function Panel({title,action,children,className=""}:{title:string;action?:ReactNode;children:ReactNode;className?:string}) {
 return <section className={"panel "+className}><header className="panel-head"><h2>{title}</h2>{action}</header>{children}</section>;
}
export function Notice({children,error=false}:{children:ReactNode;error?:boolean}) {
 return <div className={"notice "+(error?"danger":"")} role={error?"alert":undefined}><AlertCircle size={17}/><div>{children}</div></div>;
}
export function Empty({title,children}:{title:string;children?:ReactNode}) {return <div className="empty"><CircleHelp size={24}/><strong>{title}</strong>{children&&<div>{children}</div>}</div>;}
export function Loading(){return <div className="loading" role="status"><Loader2 className="spin" size={18}/> Loading records…</div>;}
export function QueryState({q,children}:{q:{isPending:boolean;error:unknown;refetch:()=>unknown};children:ReactNode}) {
 return q.isPending?<Loading/>:q.error?<Notice error>{errorText(q.error)} <button className="text-button" onClick={()=>q.refetch()}>Retry</button></Notice>:children;
}
export function Facts({facts}:{facts:Record<string,unknown>}) {
 return <dl className="facts">{Object.entries(facts).map(([key,value])=><div key={key}><dt>{label(key)}</dt><dd>{value===null?"Unknown":typeof value==="boolean"?(value?"Yes":"No"):typeof value==="object"?JSON.stringify(value):String(value)}</dd></div>)}</dl>;
}
export function Field({name,children}:{name:string;children:ReactNode}) {return <label className="field"><span>{name}</span>{children}</label>;}
export function Pager({offset,limit,count,onPage}:{offset:number;limit:number;count:number;onPage:(n:number)=>void}){
 return <div className="pager"><span>{count ? offset+1+"–"+(offset+count) : "0"} shown</span><button className="icon-button" aria-label="Previous page" disabled={!offset} onClick={()=>onPage(Math.max(0,offset-limit))}><ChevronLeft size={16}/></button><button className="icon-button" aria-label="Next page" disabled={count<limit} onClick={()=>onPage(offset+limit)}><ChevronRight size={16}/></button></div>;
}
export function SourceLink({url,children}:{url?:string|null;children:ReactNode}) {
 const href=safeHref(url);
 return href?<a className="text-button" href={href} target="_blank" rel="noopener noreferrer">{children} <ArrowUpRight size={13}/></a>:null;
}
export function Confirm({title,children,confirm,onClose,busy=false,action="Confirm"}:{title:string;children:ReactNode;confirm:()=>void;onClose:()=>void;busy?:boolean;action?:string}){
 const ref=useRef<HTMLDialogElement>(null);
 useEffect(()=>{const dialog=ref.current;dialog?.showModal();return()=>dialog?.close();},[]);
 return <dialog className="dialog" ref={ref} onCancel={(e)=>{e.preventDefault();if(!busy)onClose();}} aria-labelledby="dialog-title">
   <header><h2 id="dialog-title">{title}</h2><button className="icon-button" aria-label="Close dialog" disabled={busy} onClick={onClose}><X size={18}/></button></header>
   <div className="dialog-body">{children}</div>
   <footer><button className="button" onClick={onClose} disabled={busy}>Cancel</button><button className="button primary" onClick={confirm} disabled={busy}>{busy?"Working…":action}</button></footer>
 </dialog>;
}
export function Brand({compact=false}:{compact?:boolean}){
 return <Link href="/overview" className="brand" aria-label="Blindspot overview"><span className="brand-icon"><Radar size={21}/></span>{!compact&&<span><b>Blindspot</b><small>See what AI misses.</small></span>}</Link>;
}
