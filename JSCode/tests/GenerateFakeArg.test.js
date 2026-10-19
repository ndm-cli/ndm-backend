const test = require("node:test");
const assert = require("node:assert/strict");
const { generateFakeArg } = require("../UniversalPackageRunner.js");

test("generateFakeArg: callback heuristic returns a function", () => {
  const arg = generateFakeArg("onSuccessCallback");
  assert.equal(typeof arg, "function");
});

test("generateFakeArg: string heuristic returns test_string", () => {
  const arg = generateFakeArg("inputText");
  assert.equal(arg, "test_string");
});

test("generateFakeArg: fallback positional index returns correct object", () => {
  // Index 2 in defaults = { key: "value" }
  const arg = generateFakeArg("unknownParam", 2);
  assert.deepStrictEqual(arg, { key: "value" });
});