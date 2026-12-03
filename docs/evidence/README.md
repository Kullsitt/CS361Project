# Evidence Index (`docs/evidence/`)

โฟลเดอร์นี้เก็บหลักฐานประกอบรายงาน **Final Report V7** (`CS361Project`)

## หลักฐานที่บันทึกแล้ว
- `e10-ci-run.txt` — ลิงก์และผลสถานะ GitHub Actions CI Run (`#47068259869`)
- `e14-rbac-offline-tests.txt` — ผลรันจริงของ `tests/test_dashboard_api.py` (15 เคส รวมถึง `401`/`403` RBAC และเพดานคะแนน) และ `tests/workload-scoring.cjs`

## หลักฐานที่รอทีมแคปหน้าจอ/ดึงไฟล์มาวางเพิ่ม
- `e11-ec2-deploy-log.png` — log `journalctl -u frws-deploy.service` และ `/api/health` จาก EC2 จริง
- `e13-tc1-teacher.png`, `e13-tc2-dashboard.png`, `e13-tc2-csv.png` — หน้าจอ TC1/TC2 และไฟล์ CSV ที่เปิดใน Excel
- `e15-failure-test.png` — ผลทดสอบ failure/rollback บน EC2 จริง
- `e16-github-issues.png` — หน้าจอ GitHub Issues & Milestones (V1–V7)
- `e18-v6-benchmark.png`, `e18-aws-billing.png` — ผลวัด Latency (Before–After) และหน้า AWS Billing
