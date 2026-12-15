const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("fs");
const vm = require("vm");

const source = fs.readFileSync("static/quote.js", "utf8");
const context = {};
vm.runInNewContext(source, context);

test("Formats morning slot correctly", () => {
    assert.equal(context.slotLabel(6), "06:00");
});

test("Formats evening slot correctly", () => {
    assert.equal(context.slotLabel(18), "18:00");
});

test("Formats midnight slot correctly", () => {
    assert.equal(context.slotLabel(0), "00:00");
});

test("Returns date in YYYY-MM-DD format", () => {
    assert.match(context.todayISO(), /^\d{4}-\d{2}-\d{2}$/);
});