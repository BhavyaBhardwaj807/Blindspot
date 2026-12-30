import type { NextConfig } from "next";
const config: NextConfig = {
  distDir: process.env.BLINDSPOT_NEXT_DIST_DIR || ".next",
  typescript: { tsconfigPath: process.env.BLINDSPOT_NEXT_DIST_DIR ? "tsconfig.blindspot-local.json" : "tsconfig.json" },
  poweredByHeader: false,
  async headers() {
    return [{ source: "/:path*", headers: [
      {key:"X-Content-Type-Options",value:"nosniff"},
      {key:"X-Frame-Options",value:"DENY"},
      {key:"Referrer-Policy",value:"same-origin"},
    ] }];
  },
};
export default config;
