const {chromium} = require(process.env.PLAYWRIGHT_MODULE);
const assert = require('node:assert/strict');
const fs = require('node:fs');
const http = require('node:http');
const path = require('node:path');

const root = __dirname;
const audit = JSON.parse(fs.readFileSync(path.join(root, 'navigation.json')));
const baseTree = path.join(root, 'enabled');
const server = http.createServer((req, res) => {
  const file = path.join(baseTree, new URL(req.url, 'http://localhost').pathname);
  if (!file.startsWith(baseTree + '/') || !fs.existsSync(file) || !fs.statSync(file).isFile()) {
    res.writeHead(404).end(); return;
  }
  res.setHeader('content-type', file.endsWith('.css') ? 'text/css' : 'text/html; charset=utf-8');
  fs.createReadStream(file).pipe(res);
});

(async () => {
  const report = {profiles: []};
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  const base = `http://127.0.0.1:${server.address().port}/`;
  const browser = await chromium.launch({executablePath: '/usr/bin/google-chrome'});
  report.chromium = browser.version();
  try {
    for (const width of [1280, 390]) for (const colorScheme of ['light', 'dark'])
      for (const javaScriptEnabled of [true, false]) {
        const context = await browser.newContext({viewport: {width, height: 850}, colorScheme,
          javaScriptEnabled, permissions: ['clipboard-read', 'clipboard-write']});
        const page = await context.newPage();
        const requests = [], errors = [];
        page.on('request', req => requests.push(req.url()));
        page.on('pageerror', error => errors.push(error.message));
        const result = {width, colorScheme, javaScriptEnabled, packages: 0,
          operations: 0, source_files: 0, clipboard: 0};
        for (const [owner, data] of Object.entries(audit)) {
          const overload = owner.endsWith('Subdiv2D') ? 'Voronoi_Facets' : 'Transform_Points';
          const rows = data.verified.filter(row => row.name === overload);
          assert.equal(rows.length, 2);
          assert.notEqual(rows[0].compiler_body_line, rows[1].compiler_body_line);
          await page.goto(base + data.api_path);
          await page.locator('h1 + a.view-source').press('Enter');
          await page.waitForURL(base + data.specification + '#L*');
          assert.match(await page.locator('.source-line:target').textContent(), /package /);
          await page.getByRole('link', {name: 'View body', exact: true}).click();
          await page.waitForURL(base + data.body + '#L*');
          assert.match(await page.locator('.source-line:target').textContent(), /package body /);
          result.packages++;
          for (const row of rows) {
            const api = base + data.api_path + '#' + row.native_anchor;
            const spec = base + data.specification + '#L' + row.specification_line;
            const body = base + data.body + '#L' + row.compiler_body_line;
            await page.goto(api);
            await page.locator('h4:target + a.view-source').press('Enter');
            await page.waitForURL(spec);
            assert.match(await page.locator('.source-line:target').textContent(), new RegExp(overload));
            await page.locator('summary').click();
            await page.getByRole('link', {name: `View body at line ${row.compiler_body_line}`, exact: true}).click();
            await page.waitForURL(body);
            assert.match(await page.locator('.source-line:target').textContent(), new RegExp(overload));
            await page.reload();
            await page.locator('summary').click();
            await page.getByRole('link', {name: `View specification at line ${row.specification_line}`, exact: true}).click();
            await page.waitForURL(spec);
            await page.goBack(); await page.waitForURL(body);
            await page.goForward(); await page.waitForURL(spec);
            await page.goto(api);
            await page.locator('h4:target + a.view-source + a.view-source').click();
            await page.waitForURL(body);
            result.operations++;
          }
          for (const file of [data.specification, data.body]) {
            await page.goto(base + file + '#L7');
            const code = page.locator('.source-code > code');
            const source = path.basename(file, '.html');
            assert.equal(await code.textContent(), fs.readFileSync(path.join(root, 'prototype/src', source), 'utf8'));
            assert.ok(await code.locator('.ada-keyword').count() > 0);
            await page.locator('.source-line:target > a').press('Enter');
            assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), width);
            if (javaScriptEnabled) {
              await code.evaluate(element => {
                const range = document.createRange(); range.selectNodeContents(element);
                getSelection().removeAllRanges(); getSelection().addRange(range);
              });
              await page.keyboard.press('Control+c');
              const clipboard = await page.evaluate(() => navigator.clipboard.readText());
              // Chromium omits the final visual newline when copying a block.
              const sourceText = await code.textContent();
              assert.ok(clipboard === sourceText || clipboard === sourceText.replace(/\n$/, ''));
              result.clipboard++;
            }
            if (width === 390 && colorScheme === 'dark' && !javaScriptEnabled && source.endsWith('.adb'))
              await page.screenshot({path: path.join(root, source + '-mobile-dark.png')});
            result.source_files++;
          }
        }
        assert.deepEqual(errors, []);
        assert.ok(requests.every(url => url.startsWith(base)));
        report.profiles.push(result);
        await context.close();
      }
    report.status = 'pass';
  } catch (error) {
    report.status = 'fail'; report.failure = error.stack; process.exitCode = 1;
  } finally {
    fs.writeFileSync(path.join(root, 'browser.json'), JSON.stringify(report, null, 2) + '\n');
    await browser.close(); server.close();
  }
})();