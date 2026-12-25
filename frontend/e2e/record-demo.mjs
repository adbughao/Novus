import { chromium } from "@playwright/test";
import { fileURLToPath } from "node:url";
import { tmpdir } from "node:os";

const browser = await chromium.launch({
  executablePath: process.env.NOVUS_CHROME_PATH || "C:/Program Files/Google/Chrome/Application/chrome.exe",
  headless: true,
});
const context = await browser.newContext({
  viewport: { width: 1280, height: 800 },
  recordVideo: { dir: tmpdir(), size: { width: 1280, height: 800 } },
});
const page = await context.newPage();
const video = page.video();
async function caption(message) {
  await page.evaluate((text) => {
    document.getElementById("demo-caption")?.remove();
    const el = document.createElement("div");
    el.id = "demo-caption";
    el.textContent = text;
    Object.assign(el.style, { position: "fixed", bottom: "16px", left: "5%", width: "90%",
      padding: "14px", background: "#121923", color: "#e6edf3", border: "2px solid #00e5ff",
      font: "20px system-ui", zIndex: "99999", pointerEvents: "none" });
    document.body.appendChild(el);
  }, message);
  await page.waitForTimeout(3500);
}
try {
  await page.goto(process.env.NOVUS_E2E_URL || "http://localhost/");
  await caption("Novus helps students find real problems and develop feasible project proposals.");
  await page.getByRole("button", { name: "issues", exact: true }).click();
  await page.getByRole("button", { name: "Compare solutions" }).first().waitFor();
  await page.getByRole("button", { name: "Compare solutions" }).first().click();
  await caption("Issues link to sources. Compare Stable and Experimental solutions where matches exist.");
  await page.getByRole("button", { name: "Generate proposal" }).first().click();
  await caption("Choose skills, weeks, team size and budget for a template or optional AI proposal.");
  await page.getByRole("button", { name: "Generate proposal" }).click();
  await page.getByRole("button", { name: "Save proposal" }).waitFor();
  await caption("The proposal includes scope, tools, a plan, risks and a feasibility estimate.");
  await page.getByRole("button", { name: "releases", exact: true }).click();
  await caption("Browse technology releases and open their original sources.");
  await page.getByRole("button", { name: "papers", exact: true }).click();
  await caption("Research is separated into outside and campus collections.");
  await page.getByRole("button", { name: "channels", exact: true }).click();
  await caption("Signed-in students can use Channels, Labs and privacy controls.");
} finally {
  await context.close();
}
try {
  await video.saveAs(fileURLToPath(new URL("../../docs/novus-demo.webm", import.meta.url)));
} finally {
  await browser.close();
}
