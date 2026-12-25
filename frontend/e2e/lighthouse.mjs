import { chromium } from "@playwright/test";
import { spawnSync } from "node:child_process";

const url = process.env.NOVUS_E2E_URL || "http://localhost";
const result = spawnSync(process.execPath, [
  "node_modules/lighthouse/cli/index.js", url, "--quiet", "--output=json",
  "--output-path=./lighthouse-report.json", "--chrome-flags=--headless --no-sandbox",
  "--only-categories=performance,accessibility",
], { stdio: "inherit", env: { ...process.env, CHROME_PATH: process.env.NOVUS_CHROME_PATH || chromium.executablePath() } });
if (result.error) throw result.error;
process.exit(result.status ?? 1);
