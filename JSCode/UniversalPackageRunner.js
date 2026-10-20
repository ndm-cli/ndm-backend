const packageName = require.main === module ? process.argv[2] : null;

if (require.main === module && !packageName) {
  console.error("Please provide a package name: node UniversalPackageRunner.js <package-name>");
  process.exit(1);
}

// 1. Prevent packages from killing the runner via process.exit()
const originalExit = process.exit;
if (require.main === module) {
  process.exit = (code) => {
    // Suppress exit calls triggered internally by tested packages
  };

  // 2. Global safety handlers for unhandled background errors
  process.on("unhandledRejection", () => {});
  process.on("uncaughtException", () => {});
}

let pkg = null;
if (packageName) {
  try {
    pkg = require(packageName);
  } catch (err) {
    console.error(`Failed to load package "${packageName}":`, err.message);
    originalExit(1);
  }
}

// DUMMY ARGUMENT GENERATOR FOR DYNAMIC CALLS

function generateFakeArg(paramName = "", index = 0) {
  const name = paramName.toLowerCase();

  // Callbacks & Event Handlers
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
  // Buffers
  if (name.includes("buffer") || name.includes("buf")) {
    return Buffer.from("test_buffer");
  }
  // Dates & Time
  if (name.includes("date") || name.includes("time")) {
    return new Date();
  }
  // RegEx / Patterns
  if (name.includes("regex") || name.includes("pattern")) {
    return /test.*/;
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
  // Config & Options Objects (including destructuring '{')
  if (
    paramName.startsWith("{") ||
    name.includes("opt") ||
    name.includes("config") ||
    name.includes("props") ||
    name.includes("ctx") ||
    name.includes("options")
  ) {
    return { testKey: "testValue", name: "test_string", id: 1, debug: true, enabled: true };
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

  const defaults = ["test_string", (err, res) => {}, { key: "value" }, 42, true];
  return defaults[index % defaults.length];
}

// PARSER: Extracts parameter names from functions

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

// RECURSIVE SCANNER (Breadth-First Search with proxy loop protection)

function isClass(fn) {
  return typeof fn === "function" && /^class\s/.test(fn.toString());
}

const functionRegistry = [];
const visited = new WeakSet();
const MAX_REGISTRY_SIZE = 300;

function scan(rootValue) {
  if (!rootValue) return;
  const queue = [{ value: rootValue, path: "", depth: 0 }];
  const MAX_DEPTH = 5;

  while (queue.length > 0 && functionRegistry.length < MAX_REGISTRY_SIZE) {
    const { value, path: currentPath, depth } = queue.shift();

    if (value === null || value === undefined || depth > MAX_DEPTH) continue;

    // Loop detection for repeating proxy chains (e.g. red.bold.red)
    if (currentPath) {
      const parts = currentPath.split(".");
      const uniquePartsCount = new Set(parts).size;
      if (parts.length > 3 && uniquePartsCount < parts.length / 1.5) continue;
    }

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

    if (type !== "object" && type !== "function") continue;

    if (visited.has(value)) continue;
    visited.add(value);

    // Scan prototype chain & symbols
    const symbols = Object.getOwnPropertySymbols(value);
    const proto = Object.getPrototypeOf(value);
    const protoKeys = proto && proto !== Object.prototype ? Object.getOwnPropertyNames(proto) : [];

    const keys = [
      ...Object.keys(value),
      ...Object.getOwnPropertyNames(value),
      ...symbols,
      ...protoKeys,
    ];
    const uniqueKeys = Array.from(new Set(keys));

    for (const key of uniqueKeys) {
      if (functionRegistry.length >= MAX_REGISTRY_SIZE) break;
      if (key === "prototype" || key === "__proto__" || key === "constructor") continue;

      try {
        const descriptor = Object.getOwnPropertyDescriptor(value, key);
        let child;

        if (descriptor && descriptor.get) {
          child = descriptor.get.call(value);
        } else {
          child = value[key];
        }

        const childPath = currentPath ? `${currentPath}.${String(key)}` : String(key);
        queue.push({ value: child, path: childPath, depth: depth + 1 });
      } catch {
        // Ignore getters throwing errors
      }
    }
  }
}

// HELPER FOR TIMEOUT PROTECTION
function invokeWithTimeout(fn, args, invocationType, parentContext, timeoutMs = 2000) {
  return new Promise(async (resolve, reject) => {
    const timer = setTimeout(() => {
      reject(new Error(`Timeout: Function call exceeded ${timeoutMs}ms limit`));
    }, timeoutMs);

    try {
      let result;
      if (invocationType === "CONSTRUCTOR") {
        result = new fn(...args);
      } else if (invocationType === "METHOD" && parentContext) {
        result = fn.apply(parentContext, args);
      } else {
        result = fn(...args);
      }

      if (result && typeof result.then === "function") {
        result = await result;
      }

      clearTimeout(timer);
      resolve(result);
    } catch (err) {
      clearTimeout(timer);
      reject(err);
    }
  });
}

// ASYNC AUTOMATED TEST RUNNER

async function runAll() {
  if (!pkg) return;
  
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

      await invokeWithTimeout(
        targetFn,
        fnMeta.fakeArgs,
        fnMeta.invocationType,
        parentContext,
        2000
      );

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

// Start scanning and running if executed directly in the sandbox/CLI
if (require.main === module && pkg) {
  scan(pkg);
  runAll();
}

// CONDITIONAL EXPORT FOR UNIT TESTS
if (typeof module !== "undefined" && module.exports) {
  module.exports = {
    generateFakeArg,
    getParamNames,
    scan,
    runAll,
  };
}