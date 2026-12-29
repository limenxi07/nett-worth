// Reads questions from standard input and prints the app's answers, both as JSON. Run it in app/.
// Vite loads the app's code, because Node alone cannot follow its imports.
import { readFileSync } from "node:fs";
import { text } from "node:stream/consumers";
import { runnerImport } from "vite";

const { module } = await runnerImport<typeof import("./journeys")>("./eval/journeys.ts");
const table = JSON.parse(readFileSync("public/data/stations.json", "utf8"));
const { ONEMAP_EMAIL = "", ONEMAP_PASSWORD = "" } = process.env;
const onemap = module.connect({ ONEMAP_EMAIL, ONEMAP_PASSWORD }, table.stations);
const questions = JSON.parse(await text(process.stdin));
console.log(JSON.stringify(await module.appJourneys(questions, onemap, table)));
