"use client";
import {useEndpoint} from "@/lib/client";
import type {Model} from "@/lib/types";
import {ThemeButton,useUser} from "@/components/workspace";
import {Badge,Empty,Facts,PageTitle,Panel,QueryState} from "@/components/ui";
export default function Settings(){
 const user=useUser();
 const models=useEndpoint<Model[]>("models");
 const providers=useEndpoint<{provider:string;configured:boolean;available:boolean}[]>("models/providers");
 return <><PageTitle title="Settings" description="Account preferences and server-managed model availability."/>
 <div className="grid-two"><Panel title="Account"><div className="panel-body"><Facts facts={{email:user?.email,role:user?.role,application_version:"5.0.0"}}/></div></Panel><Panel title="Appearance" action={<ThemeButton/>}><div className="panel-body muted">Switch between dark and light themes. This preference is saved on this device.</div></Panel></div>
 <Panel title="Provider status"><QueryState q={providers}><div className="table-wrap"><table><thead><tr><th>Provider</th><th>Status</th></tr></thead><tbody>{providers.data?.map(row=><tr key={row.provider}><td>{row.provider==="ai_credits"?"AI Credits":row.provider}</td><td><Badge value={row.available?"available":row.configured?"disabled":"not configured"}/></td></tr>)}</tbody></table></div></QueryState></Panel>
 <Panel title="Configured models"><QueryState q={models}>{models.data?.length?<div className="panel-body spaced">{models.data.map(m=><div className="row" key={m.id}><span className="mono">{m.id}</span><Badge value={m.available?"available":"unavailable"}/></div>)}</div>:<Empty title="No model IDs configured"/>}</QueryState></Panel><p>Execution caps are shown in the Arena execution preview. Provider credentials and endpoint configuration are managed by the server operator.</p></>;
}
