import assert from "node:assert/strict";
import { test } from "node:test";
import { assetRenderData, categories, categoryForTemplate } from "../src/studio/catalog.ts";

test("all six asset styles belong to one category", () => {
  const assets = categories.find((category) => category.id === "assets")!;
  assert.equal(assets.choices.length, 6);
  for (const choice of assets.choices) assert.equal(categoryForTemplate(choice.id)?.id, "assets");
});

test("every asset layout alias follows edited machine details", () => {
  const render = assetRenderData({
    hostname: "dev-42", manufacturer: "Example", model: "New model", cpu: "New CPU",
    ram: "64 GB", os_role: "Desktop", maker_model: "stale", cpu_short: "stale", spec_line: "stale",
  });
  assert.equal(render.maker_model, "Example New model");
  assert.equal(render.cpu_short, "New CPU");
  assert.equal(render.ram_role, "64 GB · Desktop");
  assert.equal(render.spec_line, "New CPU | 64 GB | Desktop");
  assert.equal(render.poster_kicker, "DEV");
  assert.equal(render.poster_mark, "42");
  assert.equal(render.qr, "dev-42");
  assert.equal(assetRenderData({ hostname: "lyre", qr: "" }).qr, "");
});

test("a style's sample QR cannot override the common hostname", async () => {
  const { initialAssetData } = await import("../src/studio/catalog.ts");
  const common = initialAssetData({ sample_data: { hostname: "host-01" } } as never);
  const render = assetRenderData({ qr: "old-style-sample", ...common, hostname: "new-42" });
  assert.equal(render.qr, "new-42");
});
