// playwright-cli run-code --filename=frontend/tests/shelf-browser.js
// Run on the local development server with the checked-out public library.
async (page) => {
  const base = /^http:\/\/(localhost|127\.0\.0\.1):/.test(page.url())
    ? new URL(page.url()).origin : "http://127.0.0.1:5188";
  const verify = (condition, issue) => { if (!condition) throw new Error(issue); };
  const errors = [];
  page.on("pageerror", error => errors.push(error.message));
  await page.route("**/api/**", route => route.fulfill({
    json: route.request().url().endsWith("/auth/me")
      ? { id: -27, name: "测试教师", role_label: "师范生" } : { items: [] },
  }));
  await page.addInitScript(() => {
    localStorage.setItem("link_token", "isolated-shelf-fixture");
    localStorage.setItem("link_tour:-27:2026-10-1", "skipped");
  });
  await page.goto(base + "/resources");
  const folders = page.locator(".shelf-folder");
  const modes = page.locator(".view-toggle");
  const search = page.getByRole("searchbox", { name: "搜索资料" });
  const entries = page.locator(".resource-list__title");
  await folders.first().waitFor();
  const counts = (await folders.locator("small").allTextContents()).map(text => parseInt(text, 10));
  const total = parseInt(await page.locator(".resource-count").textContent(), 10);
  verify(counts.length === 4 && counts.reduce((a, b) => a + b, 0) === total, "分组计数与资料数不符");
  for (let i = 0; i < counts.length; i++) {
    const trigger = folders.nth(i);
    await trigger.press("Enter");
    const back = page.locator(".shelf-ledger-return");
    await back.waitFor();
    verify(parseInt(await page.locator(".shelf-ledger-head span").textContent(), 10) === counts[i], "目录数目错误");
    if (counts[i] > 20) {
      await page.locator(".resource-list .resource-pager__btn").last().click();
      verify(await page.locator(".resource-list__num").first().textContent() === "21", "分组翻页失败");
    }
    await back.press("Escape");
    await page.waitForFunction(index => document.querySelectorAll(".shelf-folder")[index] === document.activeElement, i);
  }
  await search.fill("不存在的检索条件_xxxx");
  await page.locator(".resource-deck-empty").waitFor();
  await search.fill("数据 教案");
  await page.locator(".shelf-folder[data-tone=topic]").click();
  await entries.first().click();
  await page.locator(".reader-text").waitFor();
  verify((await page.locator(".reader-text").textContent()).trim().length > 0, "DOCX 阅读器空白");
  await page.keyboard.press("Escape");
  await page.waitForFunction(() => document.activeElement.matches(".resource-list__title"));
  await page.keyboard.press("Escape");
  await search.clear();
  const sizes = [[1366,768], [1920,900], [820,1080], [390,844], [320,640]];
  for (const [width, height] of sizes) {
    await page.setViewportSize({ width, height });
    await page.emulateMedia({ reducedMotion: width <= 820 ? "reduce" : "no-preference" });
    await page.evaluate(academy => document.documentElement.dataset.uiTheme = academy ? "academy" : "classic", width % 3 === 0);
    const start = await modes.boundingBox();
    for (const name of ["卡片","清单","分组"]) {
      await modes.getByText(name).click();
      const after = await modes.boundingBox();
      verify(Math.abs(start.x-after.x)<1 && Math.abs(start.y-after.y)<1, width + " " + name + "切换位置不稳");
      const overflow = await page.locator(".resource-page > .page-scroll").evaluate(el => el.scrollWidth > el.clientWidth + 1);
      verify(!overflow, width + " " + name + "横向溢出");
      if (name === "卡片") {
        const cards = page.locator(".draggable-resource-card");
        await cards.first().waitFor();
        const overlap = await cards.evaluateAll(elements => {
          const rects = elements.map(el => el.getBoundingClientRect());
          return rects.some((a, i) => rects.slice(i + 1).some(b =>
            Math.min(a.right,b.right)-Math.max(a.left,b.left)>15 && Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top)>15));
        });
        verify(!overlap, width + " 卡片大面积重叠");
      }
    }
  }
  await page.locator(".shelf-preview-hint").click();
  const more = page.locator(".shelf-more");
  const previous = await page.locator(".resource-board-card").count();
  await more.click();
  verify(await page.locator(".resource-board-card").count() > previous, "未追加分类资料");
  verify(!errors.length, errors.join("\n"));
  return { counts, total, sizes };
}
