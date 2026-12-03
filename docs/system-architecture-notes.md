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

## Confirmed by repository files and AWS console

- Frontend assets are in `public/`; API URLs are configured in JavaScript.
- The frontend is served directly from the S3 static website endpoint over
  HTTP; there is no CloudFront in the current path.
- The browser calls the FastAPI service directly on EC2 by URL over HTTP; there
  is no load balancer in the current path.
- Backend: FastAPI and Uvicorn; the deployment docs describe an Ubuntu EC2
  checkout at `/home/ubuntu/backend` and a `fastapi.service` systemd unit.
- The backend reads DB configuration from `backend/.env` locally and from the
  existing server `.env` on EC2. Do not copy secret values into presentation
  materials.
- Database: PostgreSQL on AWS RDS. The configured RDS endpoint indicates
  `us-east-1`; the configured database name is `cs361_db`.
- AWS console confirms RDS `Publicly accessible: No`. Its DB subnet group uses
  public subnets, and the RDS security group allows TCP 5432 from the EC2
  security group only. Do not describe this as a private DB subnet group.
- The migration handoff records that the schema and 23 faculty profiles were
  loaded. It also records no login accounts, publications, or workload
  submissions, and no completed visual end-to-end browser validation. Recheck
  live status before presenting.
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

## Still to confirm in AWS / on the live service

1. What subnet and inbound rules are used by EC2, and is the direct API URL
   restricted to intended clients?
2. Is the EC2 instance running, and are `fastapi.service` and
   `frws-deploy.timer` enabled and healthy?
3. Are the configured EC2/RDS resources production, staging, or a development
   environment?

## Diagram

![Original project architecture diagram](../architecture-current.png)

The image above is embedded unchanged. It shows the high-level components and
flows, but does not show the VPC boundary, HTTP protocol, RDS public-access
setting, public DB subnet group, or the RDS security-group source restriction.
State those verified details separately during the presentation.

Miro-ready station content and the current-state ADR are in
[architecture-review-station.md](./architecture-review-station.md) and
[ADR-001](./adr/001-current-aws-architecture.md).
