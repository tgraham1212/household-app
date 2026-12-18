// Dates and times as the screens write them: "12 Dec 2026", "12 Dec",
// "13 Dec, 7:42 am". A day the engine sends as YYYY-MM-DD is a calendar day,
// not a moment, so it is read as that day wherever the PC is. A moment
// (an ISO time with its zone) is shown in this PC's time.

// Three-letter month names, fixed: the browser's own short names write "Sept".
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const DAY = { format: (date: Date) => `${date.getDate()} ${MONTHS[date.getMonth()]} ${date.getFullYear()}` };
const SHORT_DAY = { format: (date: Date) => `${date.getDate()} ${MONTHS[date.getMonth()]}` };
const TIME = new Intl.DateTimeFormat("en-GB", { hour: "numeric", minute: "2-digit", hour12: true });

function calendarDay(iso: string): Date {
  const [year, month, day] = iso.split("-").map(Number);
  return new Date(year, month - 1, day);
}

/** A calendar day in full: "12 Dec 2026". */
export function formatDay(iso: string): string {
  return DAY.format(calendarDay(iso));
}

/** A month as "Dec 2026", from "2026-12". */
export function formatMonth(month: string): string {
  const [year, number] = month.split("-").map(Number);
  return `${MONTHS[number - 1]} ${year}`;
}

/** A calendar day without its year: "12 Dec". */
export function formatShortDay(iso: string): string {
  return SHORT_DAY.format(calendarDay(iso));
}

/** A moment, in this PC's time: "13 Dec 2026, 7:42 am", or without the year. */
export function formatMoment(iso: string, withYear = true): string {
  const moment = new Date(iso);
  const day = (withYear ? DAY : SHORT_DAY).format(moment);
  return `${day}, ${TIME.format(moment).replace(/\s/g, " ")}`;
}
