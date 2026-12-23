import { expect, test } from "@playwright/test";

test("homepage makes the primary action obvious", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Search or paste a link" })).toBeVisible();
  await expect(page.getByLabel("Question, claim or link")).toBeVisible();
  await expect(page.getByRole("button", { name: "Investigate" })).toBeVisible();
});

test("question flow displays an answer and its cited source", async ({ page }) => {
  await page.goto("/");
  await page.getByLabel("Question, claim or link").fill("What does the evidence say about this test?");
  await page.getByRole("button", { name: "Investigate" }).click();

  await expect(page.getByRole("heading", { name: "Answer" })).toBeVisible();
  await expect(page.getByText("A test answer based on retrieved evidence.")).toBeVisible();
  await expect(page.getByRole("link", { name: "Test primary source" })).toBeVisible();
});

test("public link flow displays the submitted post and claim verdict", async ({ page }) => {
  await page.goto("/");
  await page.getByLabel("Question, claim or link").fill("https://x.com/example/status/123");
  await page.getByRole("button", { name: "Investigate" }).click();

  await expect(page.getByRole("heading", { name: "Submitted link" })).toBeVisible();
  await expect(page.getByRole("link", { name: "Test social post" })).toBeVisible();
  await expect(page.getByText("Mostly supported")).toBeVisible();
  await expect(page.getByText("A directly relevant finding from the source.")).toBeVisible();
});

test("pasted-text fallback submits a block of text", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Paste text instead" }).click();
  await page.getByLabel("Question, claim or link").fill("A copied post with several factual statements.");
  await page.getByRole("button", { name: "Investigate" }).click();

  await expect(page.getByText("Claim 1")).toBeVisible();
  await expect(page.getByText("Mostly supported")).toBeVisible();
});


test("inaccessible social link is labelled honestly and text fallback remains available", async ({ page }) => {
  await page.goto("/");
  await page.getByLabel("Question, claim or link").fill("https://facebook.com/private/post");
  await page.getByRole("button", { name: "Investigate" }).click();

  await expect(page.getByText("Content inaccessible")).toBeVisible();
  await expect(page.getByText("No checkable claims could be assessed from this submission.")).toBeVisible();
  await expect(page.getByRole("button", { name: "Paste text instead" })).toBeVisible();
});


test("mobile layout fits a narrow viewport without horizontal overflow", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await expect(page.getByLabel("Question, claim or link")).toBeVisible();

  const bodyWidth = await page.locator("body").evaluate((element) => element.scrollWidth);
  expect(bodyWidth).toBeLessThanOrEqual(390);
});
