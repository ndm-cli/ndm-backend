// PARSER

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

module.exports = { getParamNames };
