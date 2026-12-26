"use client";
import {useEffect,useState} from "react";
import {useQueryClient} from "@tanstack/react-query";
import type {Progress} from "./types";
export const terminal=(state?:string)=>["COMPLETED","PARTIALLY_COMPLETED","FAILED","CANCELLED"].includes(state||"");
export function readEvent(frame:string){
 const id=frame.split("\n").find(line=>line.startsWith("id: "))?.slice(4);
 const type=frame.split("\n").find(line=>line.startsWith("event: "))?.slice(7);
 const data=frame.split("\n").filter(line=>line.startsWith("data: ")).map(line=>line.slice(6)).join("\n");
 if(!id||!/^\d+$/.test(id)||!type||!data)return null;
 try{return {id,type,data:JSON.parse(data) as Progress};}catch{return null;}
}
export function useRunEvents(experiment:string,run:string|undefined,active:boolean,progressPath:string){
 const cache=useQueryClient();
 const [connection,setConnection]=useState<{run?:string;healthy:boolean}>({healthy:false});
 useEffect(()=>{
  if(!run||!active)return;
  const controller=new AbortController();
  let cursor="",closed=false,timer:ReturnType<typeof setTimeout>|undefined;
  async function connect(){
   try{
    const response=await fetch("/api/experiments/"+experiment+"/events?run_id="+encodeURIComponent(run!),{
     signal:controller.signal,cache:"no-store",headers:cursor?{"Last-Event-ID":cursor}:{}});
    if(response.status===401){window.location.replace("/login?expired=1");return;}
    if(!response.ok||!response.body)throw new Error("Stream unavailable");
    setConnection({run,healthy:true});
    const reader=response.body.getReader();
    const decoder=new TextDecoder();
    let buffer="";
    try{
     while(!closed){
      const chunk=await reader.read();
      if(chunk.done)break;
      buffer+=decoder.decode(chunk.value,{stream:true});
      let split:number;
      while((split=buffer.indexOf("\n\n"))>=0){
       const event=readEvent(buffer.slice(0,split));
       buffer=buffer.slice(split+2);
       if(!event||(cursor&&BigInt(event.id)<=BigInt(cursor))||event.data.run_id!==run)continue;
       cursor=event.id;
       cache.setQueryData([progressPath],event.data);
       if(terminal(event.data.state)){
        closed=true;
        await cache.invalidateQueries({predicate:q=>String(q.queryKey[0]).startsWith("experiments/"+experiment+"/comparison/")||String(q.queryKey[0]).startsWith("experiments/"+experiment+"/runs")});
        break;
       }
      }
     }
    }finally{await reader.cancel().catch(()=>undefined);}
   }catch{
    if(!closed)setConnection({run,healthy:false});
   }finally{
    if(!closed){setConnection({run,healthy:false});timer=setTimeout(()=>void connect(),1500);}
   }
  }
  void connect();
  return()=>{closed=true;controller.abort();if(timer)clearTimeout(timer);};
 },[experiment,run,active,progressPath,cache]);
 return active&&connection.run===run&&connection.healthy;
}
