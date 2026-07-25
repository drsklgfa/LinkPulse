# Security Policy

## Supported version

Security fixes are applied to the latest `1.x` release.

## Reporting

Do not open a public issue for a vulnerability. Use GitHub's private vulnerability reporting feature for the repository and include:

- affected endpoint or component;
- reproduction steps;
- impact;
- suggested mitigation, when available.

## Safe demonstration defaults

The checked-in credentials are local demo values. Production deployments must replace `SECRET_KEY`, `DEMO_PASSWORD` and `ADMIN_PASSWORD` and should use HTTPS, restricted CORS and managed backups.
