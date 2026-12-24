# Database connection pool is full

Cause ID: db_pool_exhausted

## Signs

- `db_connections` climbs and stays at the limit of 20
- Latency rises sharply because requests wait for a free connection
- Requests fail with timeouts or status 503

A single connection reset that succeeds on retry is normal.

## Next step

Find and stop the requests that hold connections. Increase the pool size only as a temporary fix.
