const packageName = process.argv[2];
const pkg = require(packageName);

console.log(`Package: ${packageName}`);
console.log(`Package type: ${typeof pkg}`);

if (typeof pkg === 'function') {
    console.log('\nPackage itself is a function');
    console.log('Function: default');

    Object.keys(pkg).forEach((key) => {
        const item = pkg[key];

        if (typeof item === 'function') {
            console.log(`Function: ${key}`);
        }
    });
}

if (typeof pkg === 'object' && pkg !== null) {
    console.log('\nPackage exports an object');

    Object.keys(pkg).forEach((key) => {
        const item = pkg[key];

        if (typeof item === 'function') {
            console.log(`Function: ${key}`);
        }
    });
}