import { describe, expect, it } from "vitest";
import { reach } from "./edge";

describe("reach", () => {
  it("is the number of squares of open water before the ice", () => {
    expect(reach([0, 0, 0, 2, 4])).toBe(3);
  });
  it("treats land as leaving no mark", () => {
    expect(reach([0, 5, 5, 0])).toBe(4);
  });
});
