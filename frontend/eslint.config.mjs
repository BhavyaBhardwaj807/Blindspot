import { defineConfig, globalIgnores } from "eslint/config";
import core from "eslint-config-next/core-web-vitals";
import types from "eslint-config-next/typescript";
export default defineConfig([...core, ...types, globalIgnores([".next/**", ".next-*/**", ".e2e-logs/**", "next-env.d.ts", "playwright-report/**", "test-results/**", "lib/openapi.ts"])]);
