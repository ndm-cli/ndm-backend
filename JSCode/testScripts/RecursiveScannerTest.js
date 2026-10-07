const packageName = process.argv[2];
const pkg = require(packageName);

const discoveredFunctions = [];
const visited = new WeakSet();

//this is a small recursive scanner
function scan(value, path = "") {
    if (value === null || value === undefined) {
        return;
    }

    const type = typeof value;

    if (type === "function") {
        discoveredFunctions.push(path || "default");
    }

    if (type !== "object" && type !== "function") {
        return;
    }

    if (visited.has(value)) {
        return;
    }

    visited.add(value);

    for (const key of Object.keys(value)) {
        try {
            const child = value[key];

            const childPath = path
                ? `${path}.${key}`
                : key;

            scan(child, childPath);
        } catch {
            // Ignore
        }
    }
}

scan(pkg);

console.log(JSON.stringify(discoveredFunctions, null, 2));