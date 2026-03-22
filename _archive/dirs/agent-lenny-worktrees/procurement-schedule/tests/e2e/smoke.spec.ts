import { expect, test } from '@playwright/test'

test('landing page renders and core CTA links are present', async ({ page }) => {
  await page.goto('/')
  // Match the actual 7xl text used in Hero
  await expect(page.locator('h1')).toContainText('BuildBid')
  await expect(page.getByRole('link', { name: /start estimate/i }).first()).toBeVisible()
})

test('protected routes send unauthenticated users to login flow', async ({ page }) => {
  await page.goto('/upload')
  await expect(page).toHaveURL(/\/login/)
  // Use the text present in LoginPage
  await expect(page.getByText(/welcome back/i)).toBeVisible()
})
