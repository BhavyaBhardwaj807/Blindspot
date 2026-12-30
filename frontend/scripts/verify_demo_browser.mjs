import {chromium, expect} from "@playwright/test";
import {mkdir} from "node:fs/promises";
import {join} from "node:path";

const browser=await chromium.launch({channel:process.env.BLINDSPOT_E2E_CHANNEL||"msedge"});
try {
 const page=await browser.newPage({viewport:{width:1440,height:900}});
 const errors=[];
 page.on("pageerror",()=>errors.push("page error"));
 page.on("response",response=>{
  if(response.url().includes("/api/")&&response.status()>=400) errors.push("API "+response.status()+" "+new URL(response.url()).pathname);
 });
 const origin=process.env.BLINDSPOT_DEMO_WEB;
 await page.goto(origin+"/login");
 await page.getByLabel("Email").fill(process.env.DEMO_VIEWER_EMAIL);
 await page.getByLabel("Password").fill(process.env.DEMO_VIEWER_PASSWORD);
 await page.getByRole("button",{name:"Sign in",exact:true}).click();
 await expect(page).toHaveURL(/\/overview$/);
 const shots=process.env.BLINDSPOT_DEMO_SCREENSHOTS;
 if(shots) await mkdir(shots,{recursive:true});
 for(const path of ["overview","audit-lab","arena","comparison","findings","heatmap","reports","policies","benchmarks","settings","review-guide"]){
  await page.goto(origin+"/"+path);
  await expect(page.locator("main h1")).toBeVisible();
  await expect(page.locator(".loading")).toHaveCount(0,{timeout:20000});
  if(await page.locator(".notice.danger").count()) errors.push("Error state "+path);
  if(shots&&path==="overview") await page.screenshot({path:join(shots,"overview.png")});
 }
 const experiments=await page.request.get(origin+"/api/workspace/experiments?limit=50");
 const pilot=(await experiments.json()).find(item=>item.name.includes("Phase 7.2"));
 if(!pilot) throw new Error("Stored pilot not found");
 await page.goto(origin+"/arena/"+pilot.id+"?language=hi");
 await expect(page.locator("p[lang=hi]").first()).toContainText(/[\u0900-\u097F]/,{timeout:20000});
 await page.getByLabel("Response language").selectOption("hinglish");
 await expect(page.getByText("Shared applicant question")).toBeVisible();
 await page.setViewportSize({width:390,height:844});
 await page.goto(origin+"/policies");
 await expect(page.getByRole("heading",{name:"Policy Library"})).toBeVisible();
 if(await page.evaluate(()=>document.documentElement.scrollWidth)>390) errors.push("Mobile horizontal overflow");
 if(shots) await page.screenshot({path:join(shots,"mobile-policies.png"),fullPage:true});
 if(errors.length) throw new Error(errors.join("\n"));
 console.log("Restored demo browser navigation and mobile layout verified.");
} finally {await browser.close();}
