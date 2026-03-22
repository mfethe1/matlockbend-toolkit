import { expect, test } from '@playwright/test'

test('project detail path is reachable through protected-route login flow', async ({ page }) => {
  await page.goto('/dashboard/projects/project-001')

  await expect(page).toHaveURL(/\/login\?redirectTo=%2Fdashboard%2Fprojects%2Fproject-001/)
  await expect(page.getByText(/welcome back/i)).toBeVisible()
})
