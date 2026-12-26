/* Live headless browser click-through for PRAMAAN (http://localhost:3000).
 * Captures console.error, uncaught pageerror, failed network responses (>=400),
 * logs in with a real Mailpit OTP, and clicks primary actions on every route.
 *
 * Run:
 *   NODE_PATH=/tmp/rbia-pw/node_modules node scripts/live_clickthrough.cjs
 */
const fs = require("fs");
const { chromium } = require("playwright");

const APP_URL = process.env.APP_URL || "http://localhost:3000";
const MAILPIT_URL = process.env.MAILPIT_URL || "http://localhost:8025";
const EMAIL = process.env.HIA_EMAIL || "hia@yourbank.com";
const PDF_PATH = "/tmp/rbia-ui-test.pdf";

const issues = [];
const passes = [];

function pass(msg) {
  passes.push(msg);
  console.log(`[PASS] ${msg}`);
}
function fail(msg) {
  issues.push(msg);
  console.log(`[FAIL] ${msg}`);
}

function makePdf() {
  fs.writeFileSync(
    PDF_PATH,
    "%PDF-1.4\n1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n" +
      "2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n" +
      "3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 200 200] >>\nendobj\n" +
      "trailer\n<< /Root 1 0 R >>\n%%EOF\n"
  );
}

async function mailpitMessages() {
  const res = await fetch(`${MAILPIT_URL}/api/v1/messages?limit=50`);
  if (!res.ok) throw new Error(`Mailpit list failed: ${res.status}`);
  return res.json();
}
async function mailpitOtp(priorIds) {
  const deadline = Date.now() + 15000;
  while (Date.now() < deadline) {
    const data = await mailpitMessages();
    const hit = (data.messages || []).find(
      (m) =>
        !priorIds.has(m.ID) &&
        (m.To || []).some((t) => (t.Address || "").toLowerCase() === EMAIL.toLowerCase())
    );
    if (hit) {
      const detail = await fetch(`${MAILPIT_URL}/api/v1/message/${hit.ID}`).then((r) => r.json());
      const text = `${detail.Text || ""} ${detail.HTML || ""} ${detail.Snippet || ""}`;
      const m = text.match(/\b(\d{6})\b/);
      if (!m) throw new Error("Could not parse OTP from Mailpit message");
      return m[1];
    }
    await new Promise((r) => setTimeout(r, 400));
  }
  throw new Error("No OTP message arrived in Mailpit");
}

(async () => {
  makePdf();
  const suffix = Date.now();
  const browser = await chromium.launch({ channel: "chrome", headless: true });
  const context = await browser.newContext({ viewport: { width: 1440, height: 1000 }, acceptDownloads: true });
  const page = await context.newPage();

  // Global browser error listeners
  page.on("console", (msg) => {
    if (msg.type() === "error") fail(`console.error @ ${page.url()}: ${msg.text()}`);
  });
  page.on("pageerror", (err) => {
    fail(`pageerror @ ${page.url()}: ${err.message}`);
  });
  page.on("response", async (res) => {
    if (res.status() >= 400) {
      let body = "";
      try {
        body = (await res.text()).slice(0, 300);
      } catch {}
      fail(`HTTP ${res.status()} ${res.request().method()} ${res.url()} :: ${body}`);
    }
  });
  page.on("requestfailed", (req) => {
    const f = req.failure();
    fail(`requestfailed ${req.method()} ${req.url()} :: ${f ? f.errorText : "unknown"}`);
  });

  async function step(name, fn) {
    try {
      await fn();
      pass(name);
    } catch (e) {
      fail(`${name} :: ${e.message.split("\n")[0]}`);
    }
  }

  async function waitResp(method, pathname, expected, action, timeout = 20000) {
    const [resp] = await Promise.all([
      page.waitForResponse(
        (r) => {
          const u = new URL(r.url());
          return u.pathname === pathname && r.request().method() === method;
        },
        { timeout }
      ),
      action(),
    ]);
    if (!expected.includes(resp.status())) {
      let body = "";
      try {
        body = (await resp.text()).slice(0, 300);
      } catch {}
      throw new Error(`${method} ${pathname} returned ${resp.status()} :: ${body}`);
    }
    return resp;
  }

  // --------------------------------------------------------------- LOGIN
  await step("Login via /login with real Mailpit OTP", async () => {
    const prior = await mailpitMessages();
    const priorIds = new Set((prior.messages || []).map((m) => m.ID));
    await page.goto(`${APP_URL}/login`, { waitUntil: "networkidle" });
    await page.fill('input[type="email"]', EMAIL);
    await waitResp("POST", "/api/v1/auth/request-otp", [200], async () => {
      await page.getByRole("button", { name: /Request 6-Digit OTP/i }).click();
    });
    const otp = await mailpitOtp(priorIds);
    await page.fill('input[placeholder="000000"]', otp);
    await waitResp("POST", "/api/v1/auth/verify-otp", [200], async () => {
      await page.getByRole("button", { name: /Verify & Enter Portal/i }).click();
    });
    await page.waitForURL(`${APP_URL}/`, { timeout: 15000 });
    await page.waitForLoadState("networkidle");
    const bodyText = await page.locator("body").innerText();
    if (!/Dashboard/.test(bodyText)) throw new Error("Dashboard did not render after login");
  });

  // ----------------------------------------------------------- DASHBOARD
  await step("Route / (dashboard) renders and quick modal closes", async () => {
    await page.goto(`${APP_URL}/`, { waitUntil: "networkidle" });
    await page.getByRole("button", { name: /Add Entity \(Quick Modal\)/i }).click();
    await page.getByRole("button", { name: /^Close$/i }).click();
  });

  // ---------------------------------------------------------- GOVERNANCE
  await step("Route /governance loads all 5 tabs D1-D5", async () => {
    await page.goto(`${APP_URL}/governance`, { waitUntil: "networkidle" });
    for (const [tab, label] of [
      ["D2", "2. Audit Plan & Coverage"],
      ["D3", "3. Risk Posture"],
      ["D4", "4. Systemic RCA"],
      ["D5", "5. RBI Compliance"],
      ["D1", "1. Observations & Aging"],
    ]) {
      await waitResp("GET", `/api/v1/governance/metrics/${tab}`, [200], async () => {
        await page.getByRole("button", { name: new RegExp(label.replace(/[()]/g, "\\$&")) }).click();
      });
      await page.waitForLoadState("networkidle");
    }
  });

  // ------------------------------------------------------------ ENTITIES
  await step("Route /entities + Add Entity form submit and Cancel", async () => {
    await page.goto(`${APP_URL}/entities`, { waitUntil: "networkidle" });
    await page.getByRole("button", { name: /\+ Add Entity/i }).click();
    await page.fill('input[placeholder="Entity Name"]', `UI Entity ${suffix}`);
    await page.selectOption("form select", "BRANCH");
    await page.fill('input[placeholder="Business Activity"]', "Branch retail operations");
    await page.fill('input[placeholder="Dept Head Email"]', "branch.head@yourbank.com");
    await waitResp("POST", "/api/v1/entities", [201], async () => {
      await page.getByRole("button", { name: /Save ENT/i }).click();
    });
    await page.getByText(`UI Entity ${suffix}`).waitFor({ timeout: 10000 });
    // Cancel handler check
    await page.getByRole("button", { name: /\+ Add Entity/i }).click();
    const cancelBtn = page.getByRole("button", { name: /^Cancel$/i });
    if ((await cancelBtn.count()) === 0) throw new Error("Missing Cancel button on Add Entity form");
    await cancelBtn.click();
    if ((await page.locator('input[placeholder="Entity Name"]').count()) !== 0)
      throw new Error("Cancel did not close Add Entity form");
  });

  // --------------------------------------------------------- METHODOLOGY
  await step("Route /methodology + spawn draft + load benchmark + upload PDF + lock", async () => {
    await page.goto(`${APP_URL}/methodology`, { waitUntil: "networkidle" });
    await page.fill('input[placeholder^="New Methodology Name"]', `UI Methodology ${suffix}`);
    const createResp = await waitResp("POST", "/api/v1/methodologies", [201], async () => {
      await page.getByRole("button", { name: /\+ Spawn Draft Version/i }).click();
    });
    const created = await createResp.json();
    // Select the newly created draft in the version dropdown
    const versionSelect = page.locator("select").first();
    await versionSelect.selectOption(String(created.id));
    await waitResp("POST", `/api/v1/methodologies/${created.id}/load-sfb-benchmark`, [200], async () => {
      await page.getByRole("button", { name: /Load SFB Industry Benchmark/i }).click();
    });
    await page.getByText(/Loaded SFB Industry Benchmark/i).waitFor({ timeout: 10000 });
    // Upload signed PDF + lock
    await page.locator('input[type="file"]').setInputFiles(PDF_PATH);
    await page.getByText(/Minutes PDF Uploaded/i).waitFor({ timeout: 10000 });
    await page.locator('input[type="date"]').fill("2026-12-26");
    await page.locator('input[placeholder="ACB Resolution Ref #"]').fill(`ACB/UI/${suffix}`);
    await waitResp("POST", `/api/v1/methodologies/${created.id}/lock`, [200], async () => {
      await page.getByRole("button", { name: /Lock Methodology \(ACB\)/i }).click();
    });
  });

  // ---------------------------------------------------- RISK ASSESSMENT
  await step("Route /risk-assessment + Calculate & Save ERA", async () => {
    await page.goto(`${APP_URL}/risk-assessment`, { waitUntil: "networkidle" });
    await waitResp("POST", "/api/v1/eras", [201], async () => {
      await page.getByRole("button", { name: /Calculate & Save ERA/i }).click();
    });
    await page.getByText(/Saved ERA-/i).waitFor({ timeout: 10000 });
  });

  // ------------------------------------------------------ MATRIX & PLAN
  await step("Route /planning + Auto-Generate Annual Plan + Launch Audit", async () => {
    await page.goto(`${APP_URL}/planning`, { waitUntil: "networkidle" });
    await waitResp("POST", "/api/v1/planning/auto-generate-plan", [200, 201], async () => {
      await page.getByRole("button", { name: /Auto-Generate Annual Plan/i }).click();
    });
    await page.getByText(/Generated \d+ Annual Audit Plan/i).waitFor({ timeout: 10000 });
    await page.waitForLoadState("networkidle");
    const launchBtn = page.getByRole("button", { name: /Launch Audit \(AUD\)/i }).first();
    await waitResp("POST", "/api/v1/audits", [201], async () => {
      await launchBtn.click();
    });
    await page.waitForURL(/\/audits\?auditId=/, { timeout: 10000 });
    await page.waitForLoadState("networkidle");
  });

  // ------------------------------------------------------------- AUDITS
  await step("Route /audits + launch audit + cancel + risk + indent + checklist + notes + timesheet", async () => {
    await page.goto(`${APP_URL}/audits`, { waitUntil: "networkidle" });
    await page.getByRole("button", { name: /\+ Launch New Audit/i }).click();
    await page.fill('input[placeholder="Audit Title"]', `UI Audit ${suffix}`);
    await page.fill('input[placeholder="Audit SPOC Email"]', "it.head@yourbank.com");
    await waitResp("POST", "/api/v1/audits", [201], async () => {
      await page.getByRole("button", { name: /Create AUD/i }).click();
    });
    await page.getByText(/Launched AUD-/i).waitFor({ timeout: 10000 });

    // Cancel handler on launch form
    await page.getByRole("button", { name: /\+ Launch New Audit/i }).click();
    const cancelBtn = page.getByRole("button", { name: /^Cancel$/i });
    if ((await cancelBtn.count()) === 0) throw new Error("Missing Cancel button on Launch Audit form");
    await cancelBtn.click();
    if ((await page.locator('input[placeholder="Audit Title"]').count()) !== 0)
      throw new Error("Cancel did not close Launch Audit form");

    // Inline scoped risk
    await page.fill('input[placeholder^="+ Inline RSK Title"]', `UI Scoped Risk ${suffix}`);
    await waitResp("POST", /\/api\/v1\/audits\/\d+\/scope-risks/, [201], async () => {
      await page.getByRole("button", { name: /Add Scoped Risk \(MAX Rule\)/i }).click();
    });
    await page.waitForLoadState("networkidle");

    // Indent
    await page.fill('input[placeholder^="Indent title"]', `UI Indent ${suffix}`);
    await page.fill('input[placeholder^="Evidence requested"]', "Share access logs");
    await page.fill('input[placeholder="spoc@yourbank.com"]', "spoc@yourbank.com");
    const auditId = await page.locator("select").first().inputValue();
    await waitResp("POST", `/api/v1/audits/${auditId}/indents`, [201], async () => {
      await page.getByRole("button", { name: /^Create IND$/i }).click();
    });
    await page.getByText(/Created Indent IND-/i).waitFor({ timeout: 10000 });

    // Checklist
    await page.fill('input[placeholder="Test step description"]', `UI Checklist Step ${suffix}`);
    await waitResp("POST", `/api/v1/audits/${auditId}/checklists`, [201], async () => {
      await page.getByRole("button", { name: /^Add CHK$/i }).click();
    });
    await page.getByText(/Created Checklist Step CHK-/i).waitFor({ timeout: 10000 });

    // Manager sign-off on first listed risk
    const signBtn = page.getByRole("button", { name: /Manager Sign-Off/i }).first();
    if ((await signBtn.count()) > 0) {
      await waitResp("POST", /\/api\/v1\/audits\/\d+\/scope-risks\/\d+\/sign-off/, [200], async () => {
        await signBtn.click();
      });
    }

    // Review note post + resolve
    await page.fill('input[placeholder^="Add manager coaching"]', `UI Review Note ${suffix}`);
    await waitResp("POST", `/api/v1/audits/${auditId}/review-notes`, [201], async () => {
      await page.getByRole("button", { name: /^Post$/i }).click();
    });
    const resolveBtn = page.getByRole("button", { name: /^Resolve$/i }).first();
    if ((await resolveBtn.count()) > 0) {
      await waitResp("PATCH", /\/api\/v1\/review-notes\/\d+\/resolve/, [200], async () => {
        await resolveBtn.click();
      });
    }

    // Timesheet
    await page.locator('input[aria-label="Work date"]').fill("2026-12-26");
    await page.locator('input[aria-label="Man days"]').fill("1");
    await waitResp("POST", `/api/v1/audits/${auditId}/timesheets`, [201], async () => {
      await page.getByRole("button", { name: /Log Days/i }).click();
    });
    await page.getByText(/Timesheet entry logged/i).waitFor({ timeout: 10000 });
  });

  // ------------------------------------------------------------ FINDINGS
  await step("Route /findings + Raise OBS + Cancel + Add ACT", async () => {
    await page.goto(`${APP_URL}/findings`, { waitUntil: "networkidle" });
    await page.getByRole("button", { name: /\+ Raise OBS/i }).click();
    await page.fill('input[placeholder="Observation Title"]', `UI Observation ${suffix}`);
    await page.fill('input[placeholder="Criteria & Condition"]', "Policy requires dual approval.");
    await page.fill('input[placeholder="Recommendation"]', "Add automated approval gate.");
    await page.fill('input[placeholder^="Observation Owner Email"]', "owner@yourbank.com");
    await page.fill('input[placeholder^="Raising Workpaper URL"]', "upload://raising_workpaper.pdf");
    await waitResp("POST", "/api/v1/observations", [201], async () => {
      await page.getByRole("button", { name: /Submit Observation/i }).click();
    });
    await page.getByText(`UI Observation ${suffix}`).waitFor({ timeout: 10000 });

    // Cancel check
    await page.getByRole("button", { name: /\+ Raise OBS/i }).click();
    const cancelBtn = page.getByRole("button", { name: /^Cancel$/i });
    if ((await cancelBtn.count()) === 0) throw new Error("Missing Cancel button on Raise OBS form");
    await cancelBtn.click();
    if ((await page.locator('input[placeholder="Observation Title"]').count()) !== 0)
      throw new Error("Cancel did not close Raise OBS form");

    // Add ACT on first observation card (newest)
    await page.getByRole("button", { name: /\+ Add ACT/i }).first().click();
    await page.fill('input[placeholder="Action plan description"]', `UI Action ${suffix}`);
    await page.fill('input[placeholder="Action owner email"]', "owner@yourbank.com");
    await page.fill('input[placeholder="Department"]', "IT Operations");
    await page.locator('form input[type="date"]').last().fill("2027-01-31");
    await waitResp("POST", /\/api\/v1\/observations\/\d+\/actions/, [201], async () => {
      await page.getByRole("button", { name: /Save ACT/i }).click();
    });
    await page.getByText(/Added Action Plan ACT-/i).waitFor({ timeout: 10000 });
  });

  // ----------------------------------------------------------- UNIVERSES
  await step("Route /universes + Add CAU", async () => {
    await page.goto(`${APP_URL}/universes`, { waitUntil: "networkidle" });
    await page.fill('input[placeholder^="New Master Cause"]', `UI Cause ${suffix}`);
    await waitResp("POST", "/api/v1/universes/causes", [201], async () => {
      await page.getByRole("button", { name: /\+ Add CAU/i }).click();
    });
    await page.getByText(`UI Cause ${suffix}`).waitFor({ timeout: 10000 });
  });

  // ----------------------------------------------------------- CROSSWALK
  await step("Route /crosswalk + Add STD + Lineage", async () => {
    await page.goto(`${APP_URL}/crosswalk`, { waitUntil: "networkidle" });
    await page.fill('input[placeholder^="Framework"]', `UI Framework ${suffix}`);
    await page.fill('input[placeholder="Clause #"]', "51K-UI");
    await page.fill('input[placeholder="Clause Title"]', "UI Clause Title");
    await page.fill('input[placeholder="Requirement Text"]', "UI requirement text.");
    await waitResp("POST", "/api/v1/crosswalk/clauses", [201], async () => {
      await page.getByRole("button", { name: /\+ Add STD/i }).click();
    });
    await page.getByText(`UI Framework ${suffix}`).waitFor({ timeout: 10000 });
    const lineageBtn = page.getByRole("button", { name: /^Lineage$/i }).first();
    await waitResp("GET", /\/api\/v1\/crosswalk\/\d+\/lineage/, [200], async () => {
      await lineageBtn.click();
    });
    await page.getByText(/Current:/i).waitFor({ timeout: 10000 });
  });

  // ----------------------------------------------------------- INGESTION
  await step("Route /ingestion + upload real PDF circular", async () => {
    await page.goto(`${APP_URL}/ingestion`, { waitUntil: "networkidle" });
    await page.fill('input[placeholder^="Framework Name"]', `UI Circular Framework ${suffix}`);
    await page.locator('input[type="file"]').setInputFiles(PDF_PATH);
    await waitResp("POST", "/api/v1/ingestions/upload", [201], async () => {
      await page.getByRole("button", { name: /Upload Circular/i }).click();
    });
    await page.getByText(/Uploaded ING-/i).waitFor({ timeout: 10000 });
  });

  // --------------------------------------------------------- ADMIN USERS
  await step("Route /admin/users + add domain + whitelist user", async () => {
    await page.goto(`${APP_URL}/admin/users`, { waitUntil: "networkidle" });
    await page.fill('input[placeholder="yourbank.com"]', `ui${suffix}.yourbank.com`);
    await waitResp("POST", "/api/v1/admin/domains", [201], async () => {
      await page.getByRole("button", { name: /^Save$/i }).click();
    });
    await page.waitForLoadState("networkidle");
    await page.fill('input[placeholder="email@yourbank.com"]', `ui.user.${suffix}@yourbank.com`);
    await page.fill('input[placeholder="Full Name"]', "UI Auditor");
    await page.selectOption("form select", "Auditor");
    await page.fill('input[placeholder="Department"]', "Internal Audit");
    await waitResp("POST", "/api/v1/admin/users", [201], async () => {
      await page.getByRole("button", { name: /\+ Whitelist User/i }).click();
    });
    await page.getByText(`ui.user.${suffix}@yourbank.com`).waitFor({ timeout: 10000 });
  });

  // --------------------------------------------------- ADMIN CUSTOM FIELDS
  await step("Route /admin/custom-fields + deploy field", async () => {
    await page.goto(`${APP_URL}/admin/custom-fields`, { waitUntil: "networkidle" });
    await page.fill('input[placeholder="field_key"]', `ui_field_${suffix}`);
    await page.fill('input[placeholder="Display Label"]', "UI Field Label");
    await waitResp("POST", "/api/v1/admin/custom-fields", [201], async () => {
      await page.getByRole("button", { name: /\+ Deploy Field/i }).click();
    });
    await page.getByText("UI Field Label").waitFor({ timeout: 10000 });
  });

  // ----------------------------------------------------------- ADMIN LOGS
  await step("Route /admin/logs + filter + row forensics", async () => {
    await page.goto(`${APP_URL}/admin/logs`, { waitUntil: "networkidle" });
    await page.fill('input[placeholder^="Search actor email"]', "hia@yourbank.com");
    await waitResp("GET", "/api/v1/logs", [200], async () => {
      await page.getByRole("button", { name: /Apply Filter/i }).click();
    });
    await page.waitForLoadState("networkidle");
    const row = page.locator("tbody tr").first();
    if ((await row.count()) > 0) {
      await row.click();
      await page.getByText(/Event Forensics/i).waitFor({ timeout: 5000 });
    }
  });

  // ------------------------------------------------------- ADMIN POLICIES
  await step("Route /admin/policies + Next/Back + Save Policy Config", async () => {
    await page.goto(`${APP_URL}/admin/policies`, { waitUntil: "networkidle" });
    await page.getByRole("button", { name: /Next →/i }).click();
    await page.getByRole("button", { name: /← Back/i }).click();
    for (let i = 0; i < 3; i += 1) {
      await page.getByRole("button", { name: /Next →/i }).click();
    }
    await waitResp("PUT", "/api/v1/admin/policy-config", [200], async () => {
      await page.getByRole("button", { name: /Save Policy Config/i }).click();
    });
    await page.getByText(/Saved Bank Policy Config/i).waitFor({ timeout: 10000 });
  });

  await browser.close();

  console.log("\n================ LIVE BROWSER CLICK-THROUGH SUMMARY ================");
  console.log(`PASSED: ${passes.length}  FAILED: ${issues.length}`);
  for (const i of issues) console.log(`  - ${i}`);
  process.exit(issues.length ? 1 : 0);
})().catch((err) => {
  console.error("FATAL:", err);
  process.exit(1);
});
