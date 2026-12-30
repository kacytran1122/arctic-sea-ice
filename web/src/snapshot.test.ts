import { afterEach, expect, it, vi } from "vitest";
import { loadAll } from "./data";

afterEach(() => vi.unstubAllGlobals());

function response(day: string) {
  const payload = {
    site: { dataThrough: "2026-12-28" },
    maps: { latest: { day } },
    observatory: { ice: [{ day: "2026-12-28" }] },
  };
  const fetch = vi.fn().mockResolvedValue({ ok: true, json: async () => payload });
  vi.stubGlobal("fetch", fetch);
  return fetch;
}

it("loads a single complete Arctic release", async () => {
  const fetch = response("2026-12-28");
  expect((await loadAll()).maps.latest?.day).toBe("2026-12-28");
  expect(fetch).toHaveBeenCalledTimes(1);
  expect(fetch).toHaveBeenCalledWith("/data/arctic.json", { cache: "no-store" });
});

it("rejects a mismatched release", async () => {
  response("2026-12-27");
  await expect(loadAll()).rejects.toThrow("dates disagree");
});
