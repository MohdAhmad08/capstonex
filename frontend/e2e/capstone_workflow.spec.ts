import { expect, test } from '@playwright/test';

test('Full Capstone User Journey: Register -> Profile -> Discovery -> Select -> Architecture -> Kanban -> Security', async ({ page }) => {
  const uniqueEmail = `e2e.${Date.now()}@capstonex.ai`;

  await page.goto('/register');
  const signupPane = page.locator('.capx-pane-up');
  await signupPane.getByLabel('Full Name').fill('E2E Capstone Student');
  await signupPane.getByLabel('Email').fill(uniqueEmail);
  await signupPane.getByLabel('Password', { exact: true }).fill('E2ePass123');
  await signupPane.getByRole('button', { name: /Create Account/i }).click();

  await expect(page).toHaveURL(/\/dashboard/);
  await expect(page.getByText(/Welcome back, E2E Capstone Student/i)).toBeVisible();

  // Navigate to Profile & save
  await page.getByRole('link', { name: 'Student Profile' }).click();
  await expect(page).toHaveURL(/\/profile/);
  await page.getByPlaceholder('MIT / IIT / State Univ').fill('Capstonex E2E Institute');
  await page.getByRole('button', { name: /Save Profile/i }).click();
  await expect(page.getByText(/Profile saved/i)).toBeVisible();

  // Project Discovery -> Generate & Select
  await page.getByRole('link', { name: 'Project Discovery' }).click();
  await page.getByRole('button', { name: /Generate Personalized Proposals/i }).click();
  await expect(page.getByText(/Generated 3 capstone proposals/i)).toBeVisible();
  await page.getByRole('button', { name: /Select Project/i }).first().click();

  // Architecture Generator
  await page.getByRole('link', { name: 'Architecture' }).click();
  await page.getByRole('button', { name: /Generate Architecture/i }).click();
  await expect(page.getByText(/System Architecture/i).first()).toBeVisible();

  // Kanban Task Creation
  await page.getByRole('link', { name: 'Kanban Board' }).click();
  await page.getByPlaceholder('Implement JWT Refresh Endpoint').fill('E2E Verify Security Headers');
  await page.getByRole('button', { name: /Add Task/i }).click();
  await expect(page.getByText('E2E Verify Security Headers')).toBeVisible();

  // Cybersecurity Assessment
  await page.getByRole('link', { name: 'Cybersecurity' }).click();
  await page.getByRole('button', { name: /Run Security Scan/i }).click();
  await expect(page.getByText(/Security Posture Score/i)).toBeVisible();
});
