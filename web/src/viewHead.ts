type Answer = { verdict: string; note?: string };
type Head = Partial<Answer> & {
  /** Id of the heading that names the view. */
  id: string;
  /** What was measured, and when. */
  kicker: string;
  question: string;
};

/** The answer in large type, then one line of evidence. */
export const answer = ({ verdict, note }: Answer): string =>
  `<p class="verdict">${verdict}</p>${note ? `<p class="verdict-note">${note}</p>` : ""}`;

/** Every view opens the same way: what was measured, the question, then the answer if there is one. */
export const viewHead = ({ id, kicker, question, verdict, note }: Head): string =>
  `<div class="view-head"><p class="kicker">${kicker}</p>
 <h2 class="question" id="${id}">${question}</h2>${verdict ? answer({ verdict, note }) : note ? `<p class="verdict-note">${note}</p>` : ""}</div>`;
