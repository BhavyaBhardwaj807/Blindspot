import {defineConfig,devices} from "@playwright/test";
export default defineConfig({
 testDir:"./tests/e2e",outputDir:"test-results/browser",timeout:45000,fullyParallel:false,workers:1,retries:0,
 use:{...devices["Desktop Chrome"],baseURL:process.env.BLINDSPOT_E2E_WEB||"http://127.0.0.1:3100",
  channel:process.env.BLINDSPOT_E2E_CHANNEL||"msedge",screenshot:"only-on-failure",trace:"retain-on-failure"},
 reporter:"list",
});
