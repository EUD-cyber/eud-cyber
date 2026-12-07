# WAF comparison and DVWA

[Juice Shop + WAF](../../INSTALLFILES/DOCKERFILES/JUICESHOP-WAF/docker-compose.yml)
publishes proxy port 3010, WAF port 3020 and direct application port 80. The
[DVWA stack](../../INSTALLFILES/DOCKERFILES/DVWA/docker-compose.yml) also uses port
80. These stacks have overlapping ports/container names: stop the previous stack
with `docker compose down` before starting another. Use the corresponding
`/opt/juiceshop-waf` or `/opt/dvwa` directory.

Compare allowed/blocked requests and WAF logs rather than assuming every attack
is blocked. These legacy recipes use mutable upstream images; application/database
compatibility and WAF behavior need checking on the chosen versions. Their
presence is not a claim of a fully tested current application deployment.

For manual setup, download `docker-compose.yml` and, for the WAF stack,
`default.conf` from the linked folder using the [Juice Shop download pattern](../JUICESHOP/README.md),
substituting `JUICESHOP-WAF` or `DVWA` in BASE.
