## Performance baseline (20 October 2026)

An initial load test sent eight uncached npm package-analysis requests
at concurrency levels 1, 2, 4, and 8. All 32 requests returned HTTP 200
with `cached=False`. Total round time decreased from 84.71 s at
concurrency 1 to 25.19 s at concurrency 8, but median response time rose
from 11.10 s at concurrency 4 to 19.49 s at concurrency 8. This suggests
diminishing returns from higher concurrency; CPU contention is a
hypothesis, not yet confirmed. Next: repeat each level three times while
monitoring host load with `htop` and sandbox containers with Dockhand.