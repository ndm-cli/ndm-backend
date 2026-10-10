// DUMMY ARGUMENT GENERATOR FOR DYNAMIC CALLS

function generateFakeArg(paramName = "", index = 0) {
  const name = paramName.toLowerCase();

  // Callbacks & Event Handlers (crucial for async libraries like figlet)
  if (
    name.includes("callback") ||
    name.includes("cb") ||
    name.includes("fn") ||
    name.includes("listener") ||
    name.includes("handler") ||
    name.includes("done") ||
    name.includes("next")
  ) {
    return (err, result) => {};
  }
  // Actions & Promises
  if (name.includes("action") || name.includes("promise") || name.includes("task")) {
    return () => Promise.resolve("success");
  }
  // Fonts & Text Formatting
  if (name.includes("font")) {
    return "Standard";
  }
  if (
    name.includes("data") ||
    name.includes("str") ||
    name.includes("text") ||
    name.includes("content") ||
    name.includes("input")
  ) {
    return "test_string";
  }
  // Paths & URLs
  if (name.includes("path") || name.includes("file") || name.includes("url")) {
    return "test_value";
  }
  // Config & Options Objects
  if (
    name.includes("opt") ||
    name.includes("config") ||
    name.includes("props") ||
    name.includes("ctx") ||
    name.includes("options")
  ) {
    return { testKey: "testValue", debug: true };
  }
  // Numbers & Counters
  if (
    name.includes("num") ||
    name.includes("count") ||
    name.includes("id") ||
    name.includes("index")
  ) {
    return 1;
  }
  // Booleans
  if (name.includes("bool") || name.includes("flag") || name.includes("is")) {
    return true;
  }
  // Arrays
  if (name.includes("arr") || name.includes("list") || name.includes("deps")) {
    return [];
  }

  // Positional defaults: index 1 includes a dummy function to safely handle
  // secondary callback arguments when parameter parsing fails
  const defaults = ["test_string", (err, res) => {}, { key: "value" }, 42, true];
  return defaults[index % defaults.length];
}

module.exports = { generateFakeArg };
