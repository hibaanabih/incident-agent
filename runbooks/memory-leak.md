# Memory leak and restarts

Cause ID: memory_leak

## Signs

- `memory_percent` climbs steadily to nearly 100, then drops suddenly
- The process exits with code 137, which means it was killed for using too much memory
- The service restarts, and the pattern repeats

## Next step

Restart the service in a controlled way to buy time. Then compare memory use between versions to find the leak.
