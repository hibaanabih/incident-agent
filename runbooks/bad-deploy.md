# Errors after a deploy

Cause ID: bad_deploy

## Signs

- The error rate jumps within a few minutes of a deploy
- The same exception repeats in the logs
- Memory and database connections look normal

An older deploy, long before the problem started, is not enough evidence.

## Next step

Roll back to the previous version. Confirm that the error rate drops before looking for the bug.
