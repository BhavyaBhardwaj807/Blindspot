// Local Next.js server with a cooperative shutdown signal.
/* eslint-disable @typescript-eslint/no-require-imports -- CommonJS entry point */
const fs = require("node:fs");
const http = require("node:http");
const next = require("next");

async function main() {
  fs.writeFileSync("tsconfig.blindspot-local.json", JSON.stringify({
    extends: "./tsconfig.json",
    include: ["next-env.d.ts", "**/*.ts", "**/*.tsx", `${process.env.BLINDSPOT_NEXT_DIST_DIR}/types/**/*.ts`,
      `${process.env.BLINDSPOT_NEXT_DIST_DIR}/dev/types/**/*.ts`],
    exclude: ["node_modules"],
  }, null, 2));
  const port = Number(process.env.BLINDSPOT_WEB_PORT);
  const app = next({ dev: true, hostname: "127.0.0.1", port, dir: process.cwd() });
  await app.prepare();
  const server = http.createServer(app.getRequestHandler());
  server.listen(port, "127.0.0.1", () => console.log(`Blindspot frontend listening on 127.0.0.1:${port}`));
  const timer = setInterval(async () => {
    if (!fs.existsSync(process.env.BLINDSPOT_STOP_FILE)) return;
    clearInterval(timer);
    server.close();
    await app.close();
    process.exit(0);
  }, 500);
  server.on("error", (error) => { console.error(error.message); process.exit(1); });
}
main().catch((error) => { console.error(error.message); process.exit(1); });
