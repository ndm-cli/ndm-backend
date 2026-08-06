# Analyze Endpoint

The analyze endpoint is the core of the backend.

Its responsibility is to receive a package request, resolve the requested
version, reuse previous analysis results if possible, otherwise execute a new
analysis inside a sandbox and return the result.

## Request Flow

1. Validate the request.
2. Resolve the package and determine the exact version.
3. Check whether the analysis already exists in the cache.
4. If cached:
   - update `last_accessed`
   - return the cached result.
5. Otherwise:
   - execute the sandbox analysis
   - store the result
   - return the new analysis.

## Components

### Serializer

Validates the incoming request.

### Package Resolver

- verifies that the package exists
- resolves the latest version if none was specified
- validates explicit versions

### Cache Service

- checks for cached analyses
- updates `last_accessed`
- stores new analyses

### Sandbox Service

Runs the actual package analysis.

(Currently implemented as a placeholder.)

### Response Builder

Ensures that every response follows the same structure.