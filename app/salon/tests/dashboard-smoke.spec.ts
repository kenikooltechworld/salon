import { test, expect } from "@playwright/test"

test("dashboard page loads without errors", async ({ page }) => {
  await page.goto("/auth/login", { waitUntil: "domcontentloaded" })
  await page.getByPlaceholder("you@example.com").fill(
    process.env.E2E_OWNER_EMAIL || "princechaawa@gmail.com"
  )
  await page.getByPlaceholder("••••••••").fill(
    process.env.E2E_OWNER_PASSWORD || "Newpassword123!"
  )
  await page.getByRole("button", { name: /Sign In/i }).first().click()
  await page.waitForURL("/dashboard", { timeout: 60000 })

  // Wait for dashboard to stabilize
  await page.waitForLoadState("networkidle")
  await page.waitForTimeout(3000)

  // Check dashboard page loaded
  await expect(page).toHaveURL("/dashboard")

  // Check key UI elements exist
  await expect(page.getByText("Total Revenue")).toBeVisible()
  await expect(page.getByText("Total Appointments")).toBeVisible()
  await expect(page.getByText("Customer Satisfaction")).toBeVisible()
  await expect(page.getByText("Staff Utilization")).toBeVisible()
  await expect(page.getByText("Pending Payments")).toBeVisible()
  await expect(page.getByText("Low Stock Items")).toBeVisible()

  // Check customer satisfaction value renders (this was the .score crash)
  await expect(page.getByText("4.7")).toBeVisible()

  // Check key metric content renders
  await expect(page.getByText("NGN 0.00", { exact: true })).toBeVisible()

  // Check chart and table elements exist
  await expect(page.getByRole("grid")).toBeVisible()
  await expect(page.getByText("Upcoming Appointments")).toBeVisible()

  // Verify no JavaScript console errors for our key error patterns
  const consoleErrors: string[] = []
  page.on("console", msg => {
    if (msg.type() === "error") {
      consoleErrors.push(msg.text())
    }
  })

  // Navigate to a sub-page and back to trigger re-queries
  await page.goto("/settings", { waitUntil: "networkidle" })
  await page.waitForLoadState("networkidle")
  await page.goto("/dashboard", { waitUntil: "networkidle" })
  await page.waitForLoadState("networkidle")

  // Check that console errors don't include our key crash patterns
  const crashErrors = consoleErrors.filter(
    (e) =>
      e.includes("Cannot read properties of undefined") ||
      e.includes("score") ||
      e.includes("404") ||
      e.includes("500")
  )

  if (crashErrors.length > 0) {
    console.log("Console errors observed:", crashErrors)
  }

  // The test passes if no critical crash errors appear
  // (some network 404/500 may be expected if backend not fully deployed,
  //  but the frontend should not crash with undefined errors)
  await expect(crashErrors).toHaveLength(0)
})