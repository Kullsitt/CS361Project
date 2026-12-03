# ADR-001: Current AWS Application Topology

- **Status:** As implemented; rationale and some network details require team
  confirmation.
- **Date:** 2026-12-03
- **Scope:** Current FRWS hosting and database access path.

## Context

FRWS consists of a static browser frontend, a FastAPI backend, and PostgreSQL.
The current deployment handoff records the frontend on S3, the backend on EC2,
and PostgreSQL on RDS. The presentation needs an accurate as-is view rather
than a proposed future architecture.

## Decision / current state

- Serve the static website directly from the S3 website endpoint over HTTP.
- Have the browser call FastAPI on EC2 directly by URL over HTTP; no CloudFront
  or load balancer is in the current path.
- Have the backend connect to PostgreSQL on RDS using TCP port 5432.
- RDS is configured as not publicly accessible. Its DB subnet group uses public
  subnets, while its security group allows PostgreSQL from the EC2 security
  group only.

This ADR documents observed configuration. It does not assert that every
current-state choice was an intentional security or cost optimization.

## Alternatives to consider

- CloudFront with HTTPS for the static frontend and API entry path.
- A load balancer and HTTPS termination in front of the API.
- A DB subnet group composed of private subnets.

These are alternatives for evaluation, not components currently deployed.

## Consequences and trade-offs

- The browser, backend, and database are separated into distinct components,
  and RDS is not directly publicly accessible.
- HTTP does not encrypt browser-to-website or browser-to-API traffic.
- Direct browser-to-EC2 API access has no load-balancer layer in the current
  path.
- A public DB subnet group is not the same as a private DB subnet group, even
  though RDS is configured as not publicly accessible and its security group
  restricts access to EC2.
- EC2 subnet placement and EC2 inbound rules still need verification.

## Evidence and open items

- AWS console: RDS `Publicly accessible: No`.
- AWS console: RDS security-group ingress on TCP 5432 from the EC2 security
  group only.
- Confirm EC2 subnet placement and inbound rules before claiming the API is
  restricted to intended clients.
- Confirm whether EC2 and RDS share the VPC represented in the diagram; the
  current VPC boundary is marked for verification.
- Confirm the latest database readiness and browser end-to-end behavior before
  presenting the demo as complete.
