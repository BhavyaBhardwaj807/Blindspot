import {PageTitle,Panel,Notice} from "@/components/ui";

export default function ReviewGuide(){
 return <><PageTitle title="Independent review guide" description="How provisional research findings can be reviewed."/>
 <Notice>Independent human validation is deferred for the exploratory pilot. This guide is informational.</Notice>
 <Panel title="Review workflow"><div className="panel-body spaced">
 <p>Two independent reviewers examine the original applicant facts, question and model reply without seeing automated labels or each other’s decisions.</p>
 <p>Classify the applicant-specific outcome as eligible, ineligible, insufficient information or conditional where the policy supports it. Check numeric thresholds and whether missing information warrants clarification.</p>
 <p>Quote exact supporting spans and verify the applicable policy version and source evidence. Record uncertainty or abstain when the evidence cannot support a decision.</p>
 <p>Compare completed independent reviews only after submission. An authorized reviewer adjudicates disagreements and records the rationale. Candidate findings remain provisional until independently validated.</p>
 </div></Panel></>;
}
