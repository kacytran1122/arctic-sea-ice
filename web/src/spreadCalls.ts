export type Call = {
  base: string;
  target: string;
  higher: boolean;
  p: number;
  normal: number;
  end?: string | null;
  correct?: boolean;
  up?: boolean;
  down?: boolean;
};

const SEASON = ["07", "08", "09", "10", "11"];
const SCOPE = "The main test covers July to November.";

/** The frozen rules score July to November separately from winter. */
export const inSeason = (issued: string): boolean => SEASON.includes(issued.slice(5, 7));

const count = (calls: Call[], key: "correct" | "up" | "down"): number => calls.filter((c) => c[key]).length;

/** The headline for the daily ledger. Winter scores never stand in for the main test. */
export function dailyAnswer(calls: Record<string, Call>): { verdict: string; note: string } {
  const all = Object.entries(calls);
  const scored = all.filter(([, c]) => c.end);
  const summer = scored.filter(([issued]) => inSeason(issued)).map(([, c]) => c);
  if (summer.length)
    return {
      verdict: `${count(summer, "correct")} of ${summer.length} calls were right.`,
      note: `July to November. Always guessing up: ${count(summer, "up")}. Always guessing down: ${count(summer, "down")}.`,
    };
  if (scored.length) {
    const right = count(
      scored.map(([, c]) => c),
      "correct",
    );
    return {
      verdict: "No summer result yet.",
      note: `Off season, ${right} of ${scored.length} calls were right. ${SCOPE}`,
    };
  }
  const saved = all.length
    ? `${all.length} call${all.length === 1 ? "" : "s"} saved, none scored.`
    : "No calls saved yet.";
  return { verdict: "No result yet.", note: `${saved} ${SCOPE}` };
}
