// Optional local smoke test. Only the fixture server may receive a request.
const { chromium } = require("playwright-core");
const assert = require("node:assert/strict");
const fs = require("node:fs/promises");
const path = require("node:path");

async function main() {
  const [channel, origin, destination] = process.argv.slice(2);
  const cases = JSON.parse(await fs.readFile("scenarios.json", "utf8")).scenarios;
  const browser = await chromium.launch({channel, headless: true});
  try {
    const page = await browser.newPage({viewport: {width: 880, height: 300}, deviceScaleFactor: 2});
    await page.route("**/*", route => new URL(route.request().url()).origin === origin ?
      route.continue() : route.abort());
    for (const id of ["CASE-04", "CASE-15"]) {
      const example = cases.find(c => c.id === id);
      await page.goto(origin + "/" + id);
      const field = page.getByRole("textbox");
      await field.fill(example.args[1]);
      assert.equal(await field.inputValue(), example.args[1]);
      await page.locator("form").screenshot({path: path.join(destination, id + "-form.png")});
      const [response] = await Promise.all([
        page.waitForResponse(r => r.request().method() === "POST" && r.url() === origin + "/me/profile"),
        page.getByRole("button", {name: "儲存"}).click()
      ]);
      assert.equal(response.status(), example.expect[0]);
      await page.waitForLoadState();
      const expected = response.status() === 200 ? example.args[1] : "INVALID_NAME";
      assert.equal(await page.locator("body").innerText(), expected);
      await page.locator("body").screenshot({path: path.join(destination, id + "-response.png")});
    }
    console.log(browser.version());
  } finally {
    await browser.close();
  }
}

main().catch(err => { console.error(err); process.exitCode = 1; });
