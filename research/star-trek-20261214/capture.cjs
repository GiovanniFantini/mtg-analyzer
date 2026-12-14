const { chromium } = require(process.env.MTG_PLAYWRIGHT_MODULE || "playwright"),
  fs = require("fs");
(async () => {
  const b = await chromium.launch({
    channel: process.env.MTG_BROWSER_CHANNEL || "msedge",
  });
  try {
    await Promise.all(
      ["card-data", "pick-order", "sealed"].map(async (kind, i) => {
        const url =
            i === 2
              ? "https://mtga.untapped.gg/limited/sealed/star-trek/card-data?eventType=SEALED"
              : "https://mtga.untapped.gg/limited/draft/star-trek/" + kind,
          page = await b.newPage();
        await page.goto(url, { waitUntil: "domcontentloaded", timeout: 45000 });
        await page.waitForSelector(
          i === 1 ? 'a[href*="includingCards"] img' : "a .rc_row_content",
        );
        await page.waitForFunction(
          (pick) =>
            pick
              ? document.querySelectorAll("a[href*=includingCards] img[alt]")
                  .length >= 330
              : document
                  .querySelector("a .rc_row_content .card-tile")
                  ?.getAttribute("aria-label"),
          i === 1,
          { timeout: 60000 },
        );
        await page.waitForTimeout(2000);
        const bodyText = await page.locator("body").innerText(),
          data = {
            source: "Untapped.gg",
            url,
            retrieved: "2026-12-14",
            filters: {
              expansion: "Star Trek",
              event: "Premier Draft",
              period: "Latest Event",
              rankMin: "Bronze",
              rankMax: "Platinum",
              archetype: "All Archetypes",
            },
            updatedLabel: bodyText.match(/Last updated: (.+)/)[1],
            totalMatchesDisplay: bodyText.match(/Total matches: (.+)/)[1],
          };
        console.log(kind);
        data.filterEvidence = bodyText.slice(0, 1400);
        if (i === 2) {
          data.filters.event = "Sealed";
          data.filters.rank = "Unranked Game Mode";
          delete data.filters.rankMin;
          delete data.filters.rankMax;
        }
        if (i === 1) {
          data.bodyText = bodyText;
          data.filters.tiering = "In Hand WR";
          data.groups = await page.evaluate(() =>
            [...document.querySelectorAll("span")]
              .filter((s) => s.innerText === "Tier")
              .map((s) => ({
                tier: s.parentElement.innerText.replace(/Tier|\s/g, ""),
                cards: [
                  ...s.parentElement.parentElement.parentElement.querySelectorAll(
                    'a[href*="includingCards"]',
                  ),
                ].map((a) => ({
                  url: a.getAttribute("href"),
                  name: a.querySelector("img").alt,
                })),
              })),
          );
          console.log(data.groups.map((g) => [g.tier, g.cards.length]));
        } else {
          data.headers = bodyText
            .slice(bodyText.indexOf("Showing 8 Stats") + 16)
            .split("\n")
            .slice(0, i === 2 ? 7 : 8);
          const map = new Map();
          for (let y = 0; y < 26000; y += 460) {
            await page.evaluate((y) => window.scrollTo(0, y), y);
            await page.waitForTimeout(420);
            for (const row of await page.evaluate(() =>
              [...document.querySelectorAll("a .rc_row_content")].map((n) => ({
                name: n.children[0].innerText.trim(),
                url: n.closest("a").getAttribute("href"),
                cells: [...n.children].map((c) => ({
                  text: c.innerText.split("±")[0].trim(),
                  locked: !!c.querySelector(".fa-lock"),
                  margin: c.querySelector('[title="95% confidence margin"]')
                    ?.innerText,
                })),
              })),
            ))
              if (row.name) map.set(row.name, row);
          }
          data.rows = [...map.values()];
          console.log(
            data.headers,
            data.rows.length,
            data.rows[0],
            data.rows.at(-1),
          );
        }
        fs.writeFileSync(
          __dirname + "/untapped-" + kind + "-dom.json",
          JSON.stringify(data, null, 2) + "\n",
          { flag: "wx" },
        );
      }),
    );
  } finally {
    await b.close();
  }
})();
