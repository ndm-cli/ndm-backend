// UniversalPackageRunner.js

const packageName = process.argv[2];

if (!packageName) {
  console.error("Please provide a package name: node UniversalPackageRunner.js <package-name>");
  process.exit(1);
}

// 1. Prevent packages from killing the runner via process.exit()
const originalExit = process.exit;
process.exit = (code) => {
  // Suppress exit calls triggered internally by tested packages
};

// 2. Global safety handlers for unhandled background errors
process.on("unhandledRejection", () => {});
process.on("uncaughtException", () => {});

let pkg;
try {
  pkg = require(packageName);
} catch (err) {
  console.error(`Failed to load package "${packageName}":`, err.message);
  originalExit(1);
}

// ---------------------------------------------------------
// 1. DUMMY ARGUMENT GENERATOR FOR DYNAMIC CALLS
// ---------------------------------------------------------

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

// ---------------------------------------------------------
// 2. PARSER & RECURSIVE SCANNER
// ---------------------------------------------------------

function getParamNames(fn) {
  try {
    const code = fn.toString();
    const cleanCode = code.replace(/\/\*[\s\S]*?\*\/|\/\/.*/g, "");
    const paramMatch =
      cleanCode.match(/(?:function\s*\w*|[\w\s]*)\(([^)]*)\)/) ||
      cleanCode.match(/^\(?([^=)]*)\)?\s*=>/);

    if (!paramMatch || !paramMatch[1].trim()) return [];

    return paramMatch[1]
      .split(",")
      .map((p) => p.trim())
      .filter(Boolean);
  } catch {
    return Array.from({ length: fn.length }, (_, i) => `arg${i + 1}`);
  }
}

function isClass(fn) {
  return typeof fn === "function" && /^class\s/.test(fn.toString());
}

const functionRegistry = [];
const visited = new WeakSet();

function scan(value, currentPath = "", depth = 0, MAX_DEPTH = 2) {
  //IMPORTANT max_Deth 2 only for testing
  if (value === null || value === undefined || depth > MAX_DEPTH) return;

  const type = typeof value;

  if (type === "function") {
    const isCtor = isClass(value);
    const params = getParamNames(value);
    const arity = value.length;

    let invocationType = "DIRECT";
    if (isCtor) {
      invocationType = "CONSTRUCTOR";
    } else if (currentPath.includes(".")) {
      invocationType = "METHOD";
    }

    const fakeArgs = params.map((p, i) => generateFakeArg(p, i));
    while (fakeArgs.length < arity) {
      fakeArgs.push(generateFakeArg("", fakeArgs.length));
    }

    const fnDescriptor = {
      path: currentPath,
      name: value.name || currentPath.split(".").pop() || "anonymous",
      arity: arity,
      params: params,
      fakeArgs: fakeArgs,
      invocationType: invocationType,
      isAsync: value.constructor.name === "AsyncFunction",

      getCallSnippet: () => {
        const argsStr = fakeArgs
          .map((a) => (typeof a === "function" ? "()=>{}" : JSON.stringify(a)))
          .join(", ");
        const targetLabel = currentPath ? `pkg.${currentPath}` : "pkg";
        if (invocationType === "CONSTRUCTOR") {
          return `new ${targetLabel}(${argsStr})`;
        }
        return `${targetLabel}(${argsStr})`;
      },
    };

    functionRegistry.push(fnDescriptor);
  }

  if (type !== "object" && type !== "function") return;

  if (visited.has(value)) return;
  visited.add(value);

  const keys = [...Object.keys(value), ...Object.getOwnPropertyNames(value)];
  const uniqueKeys = Array.from(new Set(keys));

  for (const key of uniqueKeys) {
    if (key === "prototype" || key === "__proto__" || key === "constructor") continue;

    try {
      const descriptor = Object.getOwnPropertyDescriptor(value, key);
      let child;

      if (descriptor && descriptor.get) {
        child = descriptor.get.call(value);
      } else {
        child = value[key];
      }

      const childPath = currentPath ? `${currentPath}.${key}` : key;
      scan(child, childPath, depth + 1, MAX_DEPTH);
    } catch {
      // Ignore getters throwing errors
    }
  }
}

// Start scanning
scan(pkg);

// ---------------------------------------------------------
// 3. ASYNC AUTOMATED TEST RUNNER
// ---------------------------------------------------------

async function runAll() {
  console.log(`\n🔍 Discovered ${functionRegistry.length} function(s) in "${packageName}".`);
  console.log(`🚀 Executing functions...\n`);

  let successCount = 0;
  let failCount = 0;

  for (const fnMeta of functionRegistry) {
    try {
      let targetFn = pkg;
      let parentContext = null;

      if (fnMeta.path !== "") {
        const pathParts = fnMeta.path.split(".");
        parentContext = pkg;
        for (const part of pathParts) {
          parentContext = targetFn;
          targetFn = targetFn ? targetFn[part] : undefined;
        }
      }

      if (typeof targetFn !== "function") {
        if (fnMeta.path === "default" && typeof pkg === "function") {
          targetFn = pkg;
        } else {
          throw new Error(`Resolved path "${fnMeta.path || "root"}" is not a function`);
        }
      }

      let result;

      if (fnMeta.invocationType === "CONSTRUCTOR") {
        result = new targetFn(...fnMeta.fakeArgs);
      } else if (fnMeta.invocationType === "METHOD" && parentContext) {
        result = targetFn.apply(parentContext, fnMeta.fakeArgs);
      } else {
        result = targetFn(...fnMeta.fakeArgs);
      }

      if (result && typeof result.then === "function") {
        await result;
      }

      console.log(`✅ SUCCESS [${fnMeta.invocationType}]: ${fnMeta.getCallSnippet()}`);
      successCount++;
    } catch (err) {
      console.log(`❌ FAIL    [${fnMeta.invocationType}]: ${fnMeta.getCallSnippet()}`);
      console.log(`   ↳ Reason: ${err && err.message ? err.message.split("\n")[0] : String(err)}`);
      failCount++;
    }
  }

  // Allow pending background async operations to settle safely
  await new Promise((resolve) => setTimeout(resolve, 200));

  console.log(`\n===================================`);
  console.log(`📊 SUMMARY FOR ${packageName.toUpperCase()}`);
  console.log(`Successful: ${successCount}`);
  console.log(`Failed:     ${failCount}`);
  console.log(`===================================\n`);

  originalExit(0);
}

runAll();
