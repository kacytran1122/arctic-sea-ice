/** A menu that does the same job as a chart's thin bars, for touch, keyboards and screen readers. */
export const barSelect = (name: string, labels: readonly string[]): string =>
  `<label class="bar-select">${name} <select>${labels.map((text, i) => `<option value="${i}">${text}</option>`).join("")}</select></label>`;
