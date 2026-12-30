"use client";

import {QueryClient,QueryClientProvider} from "@tanstack/react-query";
import {Activity, BookOpen, ChevronDown, ChevronRight, FileBarChart2, FlaskConical, Grid3X3, LayoutDashboard, LogOut, Menu, PanelLeftClose, PanelLeftOpen, Database, ScanSearch, Settings, Sun, Moon, X} from "lucide-react";
import Link from "next/link";
import {usePathname} from "next/navigation";
import {createContext,useContext,useEffect,useState,type ReactNode} from "react";
import {ApiError,post} from "@/lib/client";
import type {User} from "@/lib/types";
import {Brand} from "./ui";
const nav=[
 {name:"Overview",href:"/overview",icon:LayoutDashboard},
 {name:"Audit Lab",href:"/audit-lab",icon:FlaskConical},
 {name:"Model Arena",href:"/arena",icon:Activity},
 {name:"Model Comparison",href:"/comparison",icon:Activity},
 {name:"Failure Explorer",href:"/findings",icon:ScanSearch},
 {name:"Failure Heatmap",href:"/heatmap",icon:Grid3X3},
 {name:"Audit Reports",href:"/reports",icon:FileBarChart2},
 {name:"Policy Library",href:"/policies",icon:BookOpen},
 {name:"Benchmarks",href:"/benchmarks",icon:Database},
 {name:"Settings",href:"/settings",icon:Settings},
];
const Demo=createContext(false);
export const useDemo=()=>useContext(Demo);
const Session=createContext<User|null>(null);
export const useUser=()=>useContext(Session);
export function ThemeButton(){
 useEffect(()=>{document.documentElement.dataset.theme=localStorage.getItem("blindspot-theme")==="light"?"light":"dark";},[]);
 function toggle(){
  const next=document.documentElement.dataset.theme!=="light";
  document.documentElement.dataset.theme=next?"light":"dark";
  localStorage.setItem("blindspot-theme",next?"light":"dark");
 }
 return <button className="icon-button" aria-label="Toggle color theme" onClick={toggle}><Moon className="light-icon" size={17}/><Sun className="dark-icon" size={17}/></button>;
}
export function Workspace({user,children,demo=false}:{user:User;children:ReactNode;demo?:boolean}){
 const [client]=useState(()=>new QueryClient({defaultOptions:{queries:{staleTime:20000,retry:(n,e)=>n<1&&(!(e instanceof ApiError)||e.status>=500),refetchOnWindowFocus:false}}}));
 const [collapse,setCollapse]=useState(false);
 const [mobile,setMobile]=useState(false);
 const [logoutError,setLogoutError]=useState("");
 const path=usePathname();
 const active=nav.find(item=>path===item.href||path.startsWith(item.href+"/"));
 useEffect(()=>{if(!mobile)return;const close=(event:KeyboardEvent)=>{if(event.key==="Escape")setMobile(false);};document.addEventListener("keydown",close);return()=>document.removeEventListener("keydown",close);},[mobile]);
 async function logout(){try {await post("auth/logout");client.clear();location.replace("/login");}catch{setLogoutError("Could not sign out. Try again.");}}
 function links(from:number,to:number){return nav.slice(from,to).map(({name,href,icon:Icon})=><Link key={href} href={href} className={active?.href===href?"active":""} aria-current={active?.href===href?"page":undefined} onClick={()=>setMobile(false)} title={collapse?name:undefined}><Icon size={18}/><span>{name}</span></Link>);}
 return <QueryClientProvider client={client}><Demo.Provider value={demo}><Session.Provider value={user}>
 <div className={"workspace "+(collapse?"collapsed":"")}><a className="skip" href="#workspace-main">Skip to content</a>
 {mobile&&<button className="mobile-overlay" aria-label="Close navigation" onClick={()=>setMobile(false)}/>}
 <aside className={"sidebar "+(mobile?"mobile-open":"")} id="workspace-navigation">
   <div className="sidebar-top"><Brand compact={collapse&&!mobile}/><button className="icon-button mobile-only" aria-label="Close navigation" onClick={()=>setMobile(false)}><X size={18}/></button></div>
   <nav aria-label="Primary navigation"><div className="nav-label">Workspace</div>{links(0,6)}<div className="nav-label secondary">Resources</div>{links(6,9)}<Link href="/review-guide" onClick={()=>setMobile(false)}><BookOpen size={18}/><span>Review guide</span></Link></nav>
   <div className="sidebar-footer"><span className="environment-dot"/><span>Research workspace</span><button className="icon-button collapse-button" title={collapse?"Expand sidebar":"Collapse sidebar"} aria-label={collapse?"Expand sidebar":"Collapse sidebar"} onClick={()=>setCollapse(!collapse)}>{collapse?<PanelLeftOpen size={16}/>:<PanelLeftClose size={16}/>}</button></div>
 </aside>
 <div className="work-area"><div className="topbar">
   <div className="breadcrumbs"><button className="icon-button mobile-only" aria-label="Open navigation" aria-expanded={mobile} aria-controls="workspace-navigation" onClick={()=>setMobile(!mobile)}><Menu size={20}/></button><span>Workspace</span><ChevronRight size={14}/><Link href={active?.href||"/overview"}>{active?.name||"Overview"}</Link>{path.split("/").filter(Boolean).length>1&&<><ChevronRight size={14}/><span>Detail</span></>}</div>
   <div className="top-actions"><ThemeButton/><details className="account"><summary aria-label="Account menu"><span className="avatar">{user.email.slice(0,2).toUpperCase()}</span><ChevronDown size={13}/></summary><div className="account-menu"><strong>{user.email}</strong><small>{user.role==="policy_administrator"?"Policy administrator":"Auditor"}</small><Link href="/settings">Account settings</Link><button className="text-button" onClick={logout}><LogOut size={15}/> Sign out</button>{logoutError&&<span role="alert">{logoutError}</span>}</div></details></div>
 </div><main id="workspace-main" className="main">{demo&&<div className="notice" role="note"><div><strong>Read-only research demo.</strong> Results are provisional. Independent human validation is deferred. <Link href="/review-guide">Review guide</Link></div></div>}{children}</main></div></div>
 </Session.Provider></Demo.Provider></QueryClientProvider>;
}
