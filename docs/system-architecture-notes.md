# FRWS System Architecture — presenter notes

## One-minute explanation

FRWS is a browser-based faculty research and workload system. The frontend is
static HTML, CSS, and JavaScript. It calls a Python FastAPI application served
by Uvicorn on an Ubuntu EC2 instance. The backend reads its PostgreSQL
connection settings from the server's `.env` and connects to PostgreSQL on AWS
RDS. The browser does not connect directly to the database.

GitHub Actions runs the repository's CI checks. The documented EC2 deployment
poller checks the public `main` branch and deploys a fast-forward commit only
after the named CI check succeeds. It installs backend requirements, restarts
`fastapi.service`, checks the local health endpoint, and attempts rollback if
deployment fails.

## Confirmed by repository files

- Frontend assets are in `public/`; API URLs are configured in JavaScript.
- The frontend currently contains an HTTP API URL. Confirm whether a TLS
  terminator or HTTPS reverse proxy exists before presenting the network path
  as HTTPS.
- Backend: FastAPI and Uvicorn; the deployment docs describe an Ubuntu EC2
  checkout at `/home/ubuntu/backend` and a `fastapi.service` systemd unit.
- The backend reads DB configuration from `backend/.env` locally and from the
  existing server `.env` on EC2. Do not copy secret values into presentation
  materials.
- Database: PostgreSQL on AWS RDS. The configured RDS endpoint indicates
  `us-east-1`; the configured database name is `cs361_db`.
- The connection pool is configured for at most 20 connections.
- CI is defined in `.github/workflows/ci.yml`; deployment mechanics are
  described in `docs/deployment-setup.md` and implemented by
  `scripts/deploy_from_github.py`.
- The documented deployment process deploys the backend only. It does not
  publish the frontend or apply database migrations.
- `backend/app/main.py` does not currently mount `public/` as static files.
  Therefore the actual frontend hosting location must be confirmed separately.
- The checked-in deployment model uses systemd on EC2; the repository contains
  no Docker/ECS/EKS or Lambda deployment configuration.

## Confirm in AWS / on the live service

1. Where are `public/` files actually hosted (for example S3/CloudFront,
   another web server, or opened from a local/static host)?
2. Is the API exposed directly on the EC2 public address, or through a load
   balancer/reverse proxy and HTTPS domain?
3. Is the EC2 instance running, and are `fastapi.service` and
   `frws-deploy.timer` enabled and healthy?
4. Is the RDS instance private, and does its security group allow PostgreSQL
   only from the EC2 security group?
5. Are the configured EC2/RDS resources production, staging, or a development
   environment?

## Diagram

See [system-architecture.svg](./system-architecture.svg). It is designed as a
16:10 slide graphic and marks deployment details that need live verification.
