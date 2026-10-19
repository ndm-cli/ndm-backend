const test = require("node:test");
const assert = require("node:assert/strict");
const { getParamNames } = require("../UniversalPackageRunner.js");

test("getParamNames: extracts parameters from standard function", () => {
  function example(a, b, callback) {}
  const params = getParamNames(example);
  assert.deepStrictEqual(params, ["a", "b", "callback"]);
});

test("getParamNames: extracts parameters from arrow function", () => {
  const example = (config, options) => {};
  const params = getParamNames(example);
  assert.deepStrictEqual(params, ["config", "options"]);
});