import { expect, test } from '@playwright/test';

test('resumes, handles a stale review, confirms and retrieves a simulated booking', async ({ page, context }) => {
  await page.addInitScript(() => localStorage.setItem('wayfare.session', 'browser-review'));
  await page.goto('/');

  const options = page.getByRole('region', { name: 'Available travel options' });
  await options.getByRole('button', { name: /^Select / }).first().click();
  await expect(page.getByRole('region', { name: 'Selected trip' })).toBeVisible();

  const composer = page.getByRole('textbox', { name: 'Message your travel assistant' });
  await composer.fill('Alex Demo, 30');
  await composer.press('Enter');
  const review = page.getByRole('region', { name: 'Booking review' });
  await expect(review.getByText('Alex Demo, 30')).toBeVisible();
  const olderTab = await context.newPage();
  await olderTab.goto('/');
  const olderReview = olderTab.getByRole('region', { name: 'Booking review' });
  await expect(olderReview.getByText('Alex Demo, 30')).toBeVisible();
  await review.getByRole('button', { name: 'Edit passengers' }).click();
  await composer.fill('Casey Demo, 27');
  await page.getByRole('button', { name: 'Send message' }).click();
  await expect(review.getByText('Casey Demo, 27')).toBeVisible();
  await expect(review.getByText('Alex Demo, 30')).toHaveCount(0);
  await olderReview.getByRole('button', { name: 'Confirm booking' }).click();
  await expect(olderTab.getByRole('alert')).toContainText('Refresh');
  await olderTab.getByRole('button', { name: 'Refresh trip' }).click();
  await expect(olderReview.getByText('Casey Demo, 27')).toBeVisible();
  await olderTab.close();
  await review.getByRole('button', { name: 'Confirm booking' }).click();

  const confirmation = page.getByRole('article', { name: 'Confirmed booking' });
  const bookingId = await confirmation.getByText(/^BK[0-9A-F]{12}$/).textContent();
  await expect(composer).toBeDisabled();

  await page.reload();
  await expect(confirmation.getByText(bookingId, { exact: true })).toBeVisible();
  await expect(composer).toBeDisabled();
  await page.getByRole('button', { name: 'New trip' }).click();
  await expect(composer).toBeEnabled();
  await expect(confirmation).toHaveCount(0);
  await page.getByRole('button', { name: 'My bookings' }).click();
  const dialog = page.getByRole('dialog', { name: 'My bookings' });
  await dialog.getByRole('button', { name: bookingId }).click();
  await expect(dialog.getByText('Booking confirmed')).toBeVisible();
  await expect(dialog.getByText('Casey Demo, 27')).toBeVisible();
});

test('mobile layout lets the user recover their prompt when extraction is unavailable', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto('/');
  await expect(page.getByRole('heading', { name: /The journey starts here/ })).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(390);

  await page.getByRole('button', { name: /Find a train from Jaipur to Delhi/ }).click();
  const composer = page.getByRole('textbox', { name: 'Message your travel assistant' });
  const prompt = await composer.inputValue();
  await page.getByRole('button', { name: 'Send message' }).click();
  await expect(page.getByRole('alert')).toContainText('LLM_API_KEY is not set');
  await expect(composer).toHaveValue(prompt);
  await expect(page.getByRole('button', { name: 'Send message' })).toBeEnabled();
});
