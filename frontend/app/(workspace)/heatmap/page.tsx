"use client";
import {useState} from "react";
import {Empty,Field,Notice,PageTitle,Panel} from "@/components/ui";
export default function Heatmap(){const [axis,setAxis]=useState("Model × language");
 return <><PageTitle kicker="Analysis" title="Failure Heatmap" description="Explore how candidate findings vary across controlled evaluation dimensions."/>
 <div className="toolbar"><Field name="Comparison dimensions"><select value={axis} onChange={e=>setAxis(e.target.value)}>{["Model × language","Model × failure category","Scholarship × failure category","Language × failure category"].map(x=><option key={x}>{x}</option>)}</select></Field></div>
 <Panel title={axis}><Empty title="Aggregate analytics are unavailable">Phase 6 will add evaluated sample counts and rates. No cells are shown without a reliable denominator.</Empty></Panel>
 <Notice>Zero findings means evaluated responses had no observed candidate findings. No evaluations or insufficient sample counts are different states. Draft and mock results are not evidence of live model performance.</Notice></>;
}
