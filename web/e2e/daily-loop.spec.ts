import { expect, test, type Page } from "@playwright/test";

const SHOTS = process.env.SHOTS_DIR;

async function shot(page: Page, name: string) {
  if (SHOTS) await page.screenshot({ path: `${SHOTS}/${name}.png`, fullPage: true });
}

async function signIn(page: Page) {
  await page.goto("/today");
  await page.getByLabel("password").fill(process.env.E2E_PASSWORD!);
  await page.getByRole("button", { name: "sign in" }).click();
  await expect(page.getByRole("heading", { name: "Daily Command Center" })).toBeVisible();
}

const queueRow = (page: Page, company: string) =>
  page.getByRole("button", { name: `Skip ${company}` });

test.describe.configure({ mode: "serial" });

test("a visitor sees only the login page", async ({ page }) => {
  await page.goto("/inbox");
  await expect(page.getByLabel("password")).toBeVisible();
  expect((await page.request.get("/backend/api/jobs")).status()).toBe(401);
  await page.getByLabel("password").fill("wrong");
  await page.getByRole("button", { name: "sign in" }).click();
  await expect(page.getByRole("alert").filter({ hasText: "Wrong password." })).toBeVisible();
  await shot(page, "1-login");
});

test("apply, save, skip and snooze from Today survive a reload", async ({ page }) => {
  await signIn(page);
  await expect(queueRow(page, "Northwind")).toBeAttached();
  await shot(page, "2-today");

  await page.getByRole("button", { name: "Apply Northwind" }).click();
  await page.getByRole("button", { name: "mark applied" }).click();
  await expect(page.getByText("Applied → Northwind")).toBeVisible();

  await page.getByRole("button", { name: "Save Contoso" }).click();
  await expect(page.getByText("Saved → Contoso")).toBeVisible();

  await page.getByRole("button", { name: "Skip Fabrikam" }).click();
  await expect(page.getByText("Skipped → Fabrikam")).toBeVisible();

  await page.getByRole("button", { name: "Snooze Tailspin" }).click();
  await page.getByRole("button", { name: "In 3 days" }).click();
  await expect(page.getByText(/Snoozed → Tailspin/)).toBeVisible();

  await page.reload();
  await expect(page.getByText("ML resume (1)")).toBeVisible(); // weekly review counts it
  for (const company of ["Northwind", "Fabrikam", "Tailspin"]) {
    await expect(queueRow(page, company)).toHaveCount(0);
  }

  await page.goto("/tracker");
  await expect(page.getByText("Northwind")).toBeVisible();
  await expect(page.getByText("v3")).toBeVisible(); // the chosen resume, not an invented one
  await expect(page.getByText("Contoso")).toBeVisible();
  await expect(page.getByText("Fabrikam")).toHaveCount(0); // skipped is not "Interested"
  await shot(page, "3-tracker");
});

test("a skipped job can be brought back", async ({ page }) => {
  await signIn(page);
  await page.goto("/inbox");
  await page.getByRole("button", { name: "skipped", exact: true }).click();
  await page.getByRole("button", { name: "bring back" }).click();
  await expect(page.getByText("Back in inbox → Fabrikam")).toBeVisible();
  await page.getByRole("button", { name: "skipped", exact: true }).click();
  await expect(page.getByRole("heading", { name: /Northwind|Fabrikam/ })).toBeVisible();
  await expect(page.getByTitle("Not scored yet").first()).toBeVisible();
  await shot(page, "4-inbox");
});

test("follow-up: edit the draft, record it as sent, reminder is done", async ({ page }) => {
  await signIn(page);
  await expect(page.getByText("A week since you applied. Send a follow-up.")).toBeVisible();
  await page.getByRole("button", { name: "write email" }).click();

  const send = page.getByRole("button", { name: "send", exact: true });
  await page.getByLabel("to", { exact: true }).fill("recruiter@example.com");
  await page.getByLabel("message").fill("Hello, my own words.");
  await expect(page.getByText(/Sending from JobOS is off/)).toBeVisible();
  await expect(send).toBeDisabled(); // Gmail is not connected in this test
  await shot(page, "5-draft");

  await page.keyboard.press("Escape");
  await page.reload();
  await page.getByRole("button", { name: /Initech · / }).click();
  await expect(page.getByLabel("message")).toHaveValue("Hello, my own words.");

  await page.getByRole("button", { name: "i sent it myself" }).click();
  await expect(page.getByText("Marked as sent")).toBeVisible();
  await expect(page.getByText("Nothing due right now.")).toBeVisible();
  await expect(page.getByText(/Emails sent 1/)).toBeVisible();
  await shot(page, "6-today-after");
});

test("an interview time creates a reminder", async ({ page }) => {
  await signIn(page);
  await page.goto("/tracker");
  await page.getByText("Northwind").click();
  await page.getByRole("button", { name: /Interview$/ }).last().click();
  await expect(page.getByText("Northwind → Interview").or(page.getByText("Northwind"))).toBeVisible();
  await page.getByText("Northwind").click();
  await page.locator("select").selectOption("Technical");
  const soon = new Date(Date.now() + 5 * 3_600_000);
  const local = new Date(soon.getTime() - soon.getTimezoneOffset() * 60_000);
  await page.getByLabel(/When \(we remind/).fill(local.toISOString().slice(0, 16));
  await page.getByRole("button", { name: "+ add round" }).click();
  await expect(page.getByText("Saved", { exact: true })).toBeVisible();
  await shot(page, "7-drawer");
  await page.goto("/today");
  await expect(page.getByText("Interview coming up. Prepare for it.")).toBeVisible();
});

test("a failed save is undone and reported", async ({ page }) => {
  await signIn(page);
  await expect(queueRow(page, "Contoso")).toBeAttached();
  await page.route("**/backend/api/applications", (route) =>
    route.request().method() === "POST" ? route.abort() : route.continue(),
  );
  await page.getByRole("button", { name: "Skip Contoso" }).click();
  await expect(page.getByText("Not saved. Cannot reach the server.")).toBeVisible();
  await expect(queueRow(page, "Contoso")).toBeAttached();
});

test("when the API is down the app says so and shows no made-up jobs", async ({ page }) => {
  await signIn(page);
  await page.route("**/backend/api/jobs*", (route) => route.fulfill({ status: 500, body: "x" }));
  await page.goto("/");
  await expect(page.getByText("Could not load your jobs from the server.")).toBeVisible();
  await expect(page.getByText(/anthropic|openai|stripe/i)).toHaveCount(0);
});

test("a resume over 10 MB is refused with a clear message", async ({ page }) => {
  await signIn(page);
  const big = {
    name: "big.pdf",
    mimeType: "application/pdf",
    buffer: Buffer.concat([Buffer.from("%PDF-1.4\n"), Buffer.alloc(11 * 1024 * 1024, "x")]),
  };
  const direct = await page.request.post("/backend/api/resumes", { multipart: { file: big } });
  expect(direct.status()).toBe(422);
  expect(await direct.text()).toMatch(/10 ?MB/);

  await page.goto("/resumes");
  await page.getByRole("button", { name: /upload/i }).first().click();
  await page.locator('input[type="file"]').setInputFiles(big);
  await expect(page.getByText("This file is larger than 10 MB.")).toBeVisible();
});

test("signing out closes the session", async ({ page }) => {
  await signIn(page);
  await page.getByRole("button", { name: "Sign out" }).click();
  await expect(page.getByLabel("password")).toBeVisible();
  expect((await page.request.get("/backend/api/jobs")).status()).toBe(401);
});

test("no page logs an error", async ({ page }) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  page.on("console", (m) => m.type() === "error" && errors.push(m.text()));
  await signIn(page);
  for (const path of ["/", "/inbox", "/tracker", "/today", "/resumes", "/skills"]) {
    await page.goto(path);
    await page.waitForLoadState("networkidle");
    await shot(page, `page${path.replace("/", "-")}`);
  }
  expect(errors).toEqual([]);
});
