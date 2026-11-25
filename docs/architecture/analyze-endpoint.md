# Analyze Endpoint (outdated / was first idea)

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
   - execute the sandbox
   - collect the events
   - translate the events into a standardized format
   - score the analysis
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

(Currently implemented as a placeholder.  
Added an event generator to simulate the analysis process.)

### Translator

Converts the analysis results into a standardized format that can be stored in the event collector and later used by the scoring service.

### Event Collector

Collects events from the analysis and stores them for the scoring service.

But what is an event?
An event is a single piece of information that is generated during the analysis process.
It can be anything, from opening a file, to connecting to a website.

### Score Service

The real analysis is performed by the scoring service, which is called by the sandbox service and
fed with the events collected by the event collector.

### Response Builder

Ensures that every response follows the same structure.