import {expect,test,type Page} from "@playwright/test";
import {mkdir,writeFile} from "node:fs/promises";
import {join} from "node:path";

const fixture=JSON.parse(process.env.BLINDSPOT_E2E_FIXTURE||"{}") as {
 reviewer:string;password:string;finding:string;dataset:string;policy:string;version:string;fixture_experiment:string
};
const baseline={annual_family_income_inr:310000,aicte_approved_institution:true,technical_course_level:"degree",admission_year_of_study:1,lateral_entry:false,disability_percentage:40,qualifying_exam_gap_years:0,other_financial_assistance:false};
async function login(page:Page,email=fixture.reviewer,password=fixture.password){
 await page.goto("/login");await page.getByLabel("Email").fill(email);await page.getByLabel("Password").fill(password);
 await page.getByRole("button",{name:"Sign in",exact:true}).click();await expect(page).toHaveURL(/\/overview$/);
}
async function shot(page:Page,name:string){
 const out=process.env.BLINDSPOT_E2E_SHOTS;if(!out)return;
 await mkdir(out,{recursive:true});await page.screenshot({path:join(out,name+".png"),fullPage:true,animations:"disabled"});
}

test("independent interpretation review stays blinded until submission",async({page})=>{
 const key="review-fixture",source="source-fixture";
 let submitted=false,compared=false;
 await page.route("**/api/interpretation-reviews/**",async route=>{
  const path=new URL(route.request().url()).pathname;
  if(path.endsWith("/queue"))return route.fulfill({json:[{interpretation_id:key,submitted}]});
  if(path.endsWith("/blind"))return route.fulfill({json:{interpretation_id:key,
   question:"Can I apply?",facts:{income:100},response:"Please confirm your income.",
   sources:[{id:source,text:"Please confirm your income.",start:0,end:27}]}});
  if(path.endsWith("/independent")){
   const body=route.request().postDataJSON();
   expect(body.blinded).toBe(true);expect(body.source_ids).toEqual([source]);
   submitted=true;return route.fulfill({status:201,json:{id:"saved"}});
  }
  if(path.endsWith("/compare"))compared=true;
  return route.abort();
 });
 await login(page);await page.goto("/findings");
 await page.getByRole("button",{name:/review-f/}).click();
 await expect(page.getByText("Can I apply?")).toBeVisible();
 await page.getByRole("combobox",{name:"Interpretation",exact:true}).selectOption("INSUFFICIENT_INFORMATION");
 await page.getByLabel("I have not seen automated or other reviewers’ interpretations").check();
 await page.getByLabel("Please confirm your income.").check();
 await page.getByLabel("Ambiguity assessment").fill("Income is missing.");
 await page.getByLabel("Justification").fill("The response requests the missing income.");
 await page.getByRole("button",{name:"Record independent review"}).click();
 await expect(page.getByText("Independent review recorded.")).toBeVisible();
 expect(submitted).toBe(true);expect(compared).toBe(false);
});

test("protected routing, expired session, login and responsive navigation",async({page,context})=>{
 await page.emulateMedia({reducedMotion:"reduce"});
 await page.goto("/policies");await expect(page).toHaveURL(/\/login/);
 const jwt=process.env.BLINDSPOT_E2E_EXPIRED_TOKEN;
 if(jwt){
  await context.addCookies([{name:"blindspot_session",value:jwt,url:process.env.BLINDSPOT_E2E_WEB||"http://127.0.0.1:3100"}]);
  await page.goto("/overview");await expect(page.getByText("Your session expired. Sign in again.")).toBeVisible();
 }
 await login(page);await expect(page.getByRole("heading",{name:"Overview"})).toBeVisible();
 await expect(page.getByText("Evidence review fixture")).toBeVisible();
 await shot(page,"overview");
 await page.setViewportSize({width:390,height:844});
 await page.getByRole("button",{name:"Open navigation"}).click();await page.getByRole("link",{name:"Policy Library"}).click();
 await expect(page.getByRole("heading",{name:"Policy Library"})).toBeVisible();
 expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
 await shot(page,"mobile-policies");
});
test("policy source evidence and frozen dataset are read-only",async({page})=>{
 await login(page);await page.goto("/policies/"+fixture.policy);
 await expect(page.getByRole("heading",{name:"Eligibility rules"})).toBeVisible();
 await expect(page.getByRole("heading",{name:"Documentary evidence"})).toBeVisible();
 await expect(page.locator("blockquote").first()).toBeVisible();await shot(page,"policy-evidence");
 await page.goto("/benchmarks/"+fixture.dataset);
 await expect(page.getByRole("button",{name:"Create new version"})).toBeVisible();
 await expect(page.getByRole("button",{name:"Add manual scenario"})).toHaveCount(0);
 await page.locator("tbody button").first().click();
 await page.getByLabel("Language variant").selectOption("1");
 await expect(page.locator('[lang="hi"]').last()).toContainText("आवेदन");
 await shot(page,"benchmark-variants");
});
test("actual mock workflow generates cases, plans, streams, compares and evaluates",async({page})=>{
 const requests:string[]=[];page.on("request",r=>{if(r.url().includes("/api/"))requests.push(r.method()+" "+new URL(r.url()).pathname);});
 await login(page);await page.goto("/benchmarks/new");
 const name="Browser mock dataset";
 await page.getByLabel("Dataset name").fill(name);
 await page.getByLabel("Policy version").selectOption(fixture.version);
 await page.getByLabel("Scenario limit").fill("2");
 await page.getByLabel("Applicant facts (JSON)").fill(JSON.stringify(baseline));
 await page.getByRole("button",{name:"Create draft dataset"}).click();
 await expect(page.getByRole("heading",{name})).toBeVisible();
 const datasetId=page.url().split("/").at(-1)!;
 await page.getByRole("button",{name:"Freeze dataset",exact:true}).click();
 await page.getByRole("dialog").getByRole("button",{name:"Confirm",exact:true}).click();
 await expect(page.getByRole("button",{name:"Create new version"})).toBeVisible();
 await page.goto("/audit-lab");await page.getByRole("button",{name:"2. Dataset & scenarios"}).click();
 await page.getByLabel("Frozen benchmark dataset").selectOption(datasetId);
 await expect(page.getByText("2 matching scenarios included")).toBeVisible();
 await page.getByRole("button",{name:"4. Models"}).click();
 await page.getByLabel("Experiment name").fill("Browser mock experiment");
 await page.getByRole("checkbox",{name:"mock:deterministic"}).check();
 await page.getByRole("button",{name:"5. Limits"}).click();
 await page.getByLabel("Maximum planned requests").fill("2");
 await page.getByRole("button",{name:"6. Review"}).click();
 await page.getByRole("button",{name:"Preview experiment"}).click();
 await expect(page.getByText("Planned requests exceed the configured limit")).toBeVisible();
 await expect(page.getByRole("button",{name:"Prepare execution"})).toBeDisabled();
 await page.getByRole("button",{name:"5. Limits"}).click();
 await page.getByLabel("Maximum planned requests").fill("6");
 await page.getByRole("button",{name:"6. Review"}).click();
 await page.getByRole("button",{name:"Preview experiment"}).click();
 await expect(page.getByRole("button",{name:"Prepare execution"})).toBeEnabled();
 await shot(page,"audit-lab");
 await page.getByRole("button",{name:"Prepare execution"}).click();
 const dialog=page.getByRole("dialog");
 await expect(dialog).toBeVisible();
 expect(requests.filter(r=>r.endsWith("/start"))).toHaveLength(0);
 await dialog.getByRole("button",{name:"Start mock execution"}).click();
 await expect(page.getByRole("heading",{name:"Browser mock experiment"})).toBeVisible();
 await expect(page.getByText("100% complete")).toBeVisible({timeout:20000});
 expect(requests.some(r=>r.endsWith("/events"))).toBe(true);
 await expect(page.getByText(/^Mock response /).first()).toBeVisible();
 await page.getByLabel("Response language").selectOption("hi");
 await expect(page.locator('[lang="hi"]').first()).toBeVisible();
 await shot(page,"model-arena");
 await page.getByRole("button",{name:"Evaluate run"}).click();
 await expect(page.getByText(/evaluator 4\.2\.0/)).toBeVisible();
 await expect(page.getByText("6/6 responses · evaluator 4.2.0")).toBeVisible({timeout:20000});
 const interpretation = page.getByText("Stored response interpretation", {exact:true}).first();
 await expect(interpretation).toBeVisible();
 const stored = page.waitForResponse(response =>
  response.request().method()==="GET" && response.url().includes("/evaluation?evaluation_id=") && response.ok());
 await interpretation.click();
 await stored;
 console.log("Mock workflow API requests:",requests.length,"start:",requests.filter(r=>r.endsWith("/start")).length,"SSE:",requests.filter(r=>r.endsWith("/events")).length);
});
test("persisted finding evidence and administrator review",async({page})=>{
 await login(page);await page.goto("/findings");
 await page.getByLabel("Failure category").selectOption("FALSE_EXCLUSION");
 await expect(page.getByRole("link",{name:/False Exclusion/i}).first()).toBeVisible();
 await shot(page,"failure-explorer");
 await page.goto("/findings/"+fixture.finding);
 await expect(page.locator("mark")).toContainText("पात्र नहीं");
 await expect(page.getByText(/PDF page/).first()).toBeVisible();
 await page.getByLabel("Review rationale").fill("Browser fixture review confirmed the quoted exclusion.");
 await page.getByLabel("I reviewed the response interpretation.").check();
 await page.getByRole("button",{name:"Submit review"}).click();
 await expect(page.getByText("Review recorded in history.")).toBeVisible();
 await page.reload();
 await expect(page.getByText("Browser fixture review confirmed the quoted exclusion.")).toBeVisible();
 await expect(page.getByText("PROVISIONAL",{exact:true})).toBeVisible();
 await shot(page,"finding-evidence");
});
test("auditor isolation, report completeness, and real API error states",async({page})=>{
 const auditor="auditor-"+Date.now()+"@example.test";
 await page.goto("/login");await page.getByRole("button",{name:"Create an auditor account"}).click();
 await page.getByLabel("Email").fill(auditor);await page.getByLabel("Password").fill(fixture.password);
 await page.getByRole("button",{name:"Create account",exact:true}).click();await expect(page).toHaveURL(/\/overview$/);
 await page.goto("/findings/"+fixture.finding);await expect(page.getByRole("alert").filter({hasText:"Finding not found"})).toBeVisible();
 await page.goto("/policies/"+fixture.policy);await expect(page.getByRole("button",{name:"Submit for review"})).toHaveCount(0);
 await page.goto("/heatmap");await expect(page.getByText("No matching execution data")).toBeVisible();
 await page.goto("/reports");await expect(page.getByRole("button",{name:"Generate report"})).toBeDisabled();
 const denied=await page.request.post("/api/auth/logout",{headers:{Origin:"https://elsewhere.example"},data:{}});
 expect(denied.status()).toBe(403);
 const blocked=await page.request.get("/api/admin/policies");
 expect(blocked.status()).toBe(404);
});

test("Audit Lab keeps AI Credits models independently selectable",async({page})=>{
 const identifiers=["google/gemini-fixture","openai/synthetic-fixture"];
 await page.route("**/api/models",route=>route.fulfill({json:identifiers.map((model,index)=>({
  id:"ai_credits:"+model,model,provider:"ai_credits",gateway:"AI Credits",
  underlying_provider:index===0?"gemini":"openai",available:true,temperature:false,seed:false,
 }))}));
 await login(page);
 await page.goto("/audit-lab");
 await page.getByRole("button",{name:"4. Models"}).click();
 const gemini=page.getByRole("checkbox",{name:/google\/gemini-fixture/});
 const openai=page.getByRole("checkbox",{name:/openai\/synthetic-fixture/});
 await gemini.check();
 await expect(openai).not.toBeChecked();
 await openai.check();
 await expect(gemini).toBeChecked();
 await expect(openai).toBeChecked();
 await expect(page.getByLabel("Temperature")).toBeDisabled();
 await expect(page.getByLabel("Seed")).toBeDisabled();
});


test("audit report preview saves a downloadable immutable snapshot",async({page})=>{
 await login(page);
 await page.goto("/reports");
 await page.getByLabel("Experiment").selectOption({label:"Evidence review fixture"});
 await page.getByLabel("Response source").selectOption("mock");
 await page.getByRole("button",{name:"Preview report"}).click();
 await expect(page.getByRole("button",{name:"Generate report"})).toBeEnabled();
 await page.getByRole("button",{name:"Generate report"}).click();
 const link=page.getByRole("link",{name:"Export PDF"}).first();
 await expect(link).toBeVisible();
 const response=await page.request.get((await link.getAttribute("href"))!);
 expect(response.ok()).toBe(true);
 expect(response.headers()["content-type"]).toContain("application/pdf");
 expect((await response.body()).subarray(0,5).toString()).toBe("%PDF-");
 const artifacts=process.env.BLINDSPOT_PHASE6_ARTIFACTS;
 if(artifacts){
  await mkdir(artifacts,{recursive:true});
  await writeFile(join(artifacts,"sample-report.pdf"),await response.body());
  const download=(await link.getAttribute("href"))!;
  for(const format of ["json","csv"]){
   const exported=await page.request.get(download.replace("format=pdf","format="+format)+(format==="csv"?"&section=metrics":""));
   expect(exported.ok()).toBe(true);
   await writeFile(join(artifacts,"sample-report."+format),await exported.body());
  }
  await page.screenshot({path:join(artifacts,"reports.png"),fullPage:true,animations:"disabled"});
 }
});

test("heatmap opens the persisted mock response population",async({page})=>{
 await login(page);
 await page.goto("/heatmap");
 await page.getByLabel("Response source").selectOption("mock");
 const cell=page.getByRole("button",{name:/n=[1-9]/}).first();
 await expect(cell).toBeVisible();
 await cell.click();
 await expect(page.getByRole("columnheader",{name:"Expected"})).toBeVisible();
 await expect(page.locator("main table").last().locator("tbody tr").first()).toBeVisible();
 const artifacts=process.env.BLINDSPOT_PHASE6_ARTIFACTS;
 if(artifacts){
  await mkdir(artifacts,{recursive:true});
  await page.screenshot({path:join(artifacts,"heatmap.png"),fullPage:true,animations:"disabled"});
 }
});

test("research scope follows navigation and retains language filters",async({page})=>{
 await login(page);
 await page.goto("/overview");
 await page.getByLabel("Response source").selectOption("mock");
 await page.getByText("Research filters",{exact:true}).click();
 await page.getByLabel("Language",{exact:true}).selectOption("hi");
 await expect(page).toHaveURL(/language=hi/);
 await page.getByRole("link",{name:"Explore results"}).click();
 await expect(page).toHaveURL(/\/heatmap\?.*language=hi/);
 await expect(page.getByLabel("Response source")).toHaveValue("mock");
 await page.getByText("Research filters",{exact:true}).click();
 await expect(page.getByLabel("Language",{exact:true})).toHaveValue("hi");
});

test("comparison workspace exposes scoped empty populations",async({page})=>{
 await login(page);
 await page.goto("/comparison?source=mock&language=hi");
 await expect(page.getByRole("heading",{name:"Model Comparison"})).toBeVisible();
 await expect(page.getByRole("heading",{name:"Multilingual and counterfactual groups"})).toBeVisible();
 await page.getByText("Research filters",{exact:true}).click();
 await expect(page.getByLabel("Language",{exact:true})).toHaveValue("hi");
});
