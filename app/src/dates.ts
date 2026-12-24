// Dates in places.json have no time, so they are read and shown in UTC to stay on the same day.
export const LONG_DATE = new Intl.DateTimeFormat("en-SG", { dateStyle: "long", timeZone: "UTC" });
export const SHORT_DATE = new Intl.DateTimeFormat("en-SG", { dateStyle: "medium", timeZone: "UTC" });
export const MONTH = new Intl.DateTimeFormat("en-SG", { month: "long", year: "numeric", timeZone: "UTC" });
