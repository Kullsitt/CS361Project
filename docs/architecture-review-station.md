# FRWS Architecture Review Station

## Repository

[Kullsitt/CS361Project](https://github.com/Kullsitt/CS361Project)

## Architecture snapshot

![FRWS current AWS architecture](./system-architecture.svg)

The [original project image](../architecture-current.png) is preserved. The
diagram above keeps its AWS-style icons and visual grouping while adding the
verified HTTP flows and RDS access controls. The VPC label explicitly marks
placement details that still need confirmation.

### Verified current paths

- Browser to S3 static website endpoint: HTTP; no CloudFront in the current path.
- Browser to FastAPI on EC2: direct URL over HTTP; no load balancer in the
  current path.
- EC2 to RDS PostgreSQL: TCP 5432.
- RDS `Publicly accessible` is `No`. Its DB subnet group uses public subnets.
- The RDS security group allows TCP 5432 from the EC2 security group only.
- Do not describe the RDS DB subnet group as private.
- EC2 subnet placement and EC2 inbound rules still need confirmation.

## Architecture decision record

[ADR-001: Current AWS application topology](./adr/001-current-aws-architecture.md)

The exact historical rationale for some choices, including the public DB
subnet group and HTTP, is not recorded. Present these as the current state and
trade-offs, not as intentional security optimizations.

## Strongest Well-Architected Pillar — candidate

**Operational Excellence**, based on repository evidence for automated CI and
repeatable checks. Show the latest passing GitHub Actions run if available.
The deployment handoff says the deployment timer has not been installed on the
new EC2 instance, so do not claim that production auto-deploy is active.

### Evidence links

- [CI workflow](../.github/workflows/ci.yml)
- [API tests](../tests/test_dashboard_api.py)
- [Database smoke tests](../tests/test_dashboard_database.py)
- [Workload scoring tests](../tests/workload-scoring.cjs)
- [Deployment handoff](./aws-migration-handoff-2026-12-03.md)

**V6 status:** No verified before/after benchmark or cloud-cost result is linked
here yet. The Locust script is a test harness, not a result. Do not claim a
performance improvement without measured evidence.

## Current database/demo scope

The deployment handoff records that the schema and 23 faculty profiles were
loaded. It also says no login accounts, publications, or workload submissions
were provisioned, and visual end-to-end browser validation remains incomplete.
Recheck the live system before the demo; do not present incomplete flows as
passing.

## Five-minute host walkthrough

1. **Problem and system (30 sec):** FRWS manages faculty profiles, research
   outputs, and workload information.
2. **Data flow (90 sec):** Browser loads the static S3 frontend, calls the
   FastAPI API on EC2, and the backend accesses PostgreSQL on RDS.
3. **Security boundary (90 sec):** Browser-facing paths use HTTP. RDS is not
   publicly accessible, and its security group accepts PostgreSQL from the EC2
   security group only; the DB subnet group itself uses public subnets.
4. **Strongest pillar and evidence (60 sec):** Show CI checks and their latest
   result. Be clear about the unverified deployment timer.
5. **Trade-offs and blind spots (30 sec):** No CloudFront/ALB, HTTP is
   unencrypted in transit, EC2 subnet placement is unverified, and V6 evidence
   is not yet attached.

## Handling and privacy

Use synthetic/demo-safe records where possible. Do not put account IDs, public
IP addresses, database endpoints, security-group IDs, passwords, tokens, or
personal records on the Miro board.
