# ส่งต่องานย้าย AWS — 3 ธันวาคม 2026

## คำขอและบริบทผู้ใช้

- โปรเจกต์ FRWS (Faculty Research & Workload Management System), repo `https://github.com/Kullsitt/CS361Project.git`
- Workspace Windows: `D:\CS361Project`, shell PowerShell
- บัญชี AWS Learner Lab เดิมหมดเครดิต ผู้ใช้ระบุว่าบัญชีปัจจุบันเป็นบัญชีที่ 3 และต้องพรีเซนต์วันถัดไป
- Frontend ต้องอยู่ S3 เหมือนเดิม; backend เป็น FastAPI บน Ubuntu EC2; DB เป็น PostgreSQL RDS
- ผู้ใช้อนุญาตและสั่งให้เพิ่ม Elastic IP, สร้าง schema จาก `schema database.png` ใน Git และนำเข้าข้อมูลจริงจาก `https://cs.sci.tu.ac.th/faculty-member-th/`
- ผู้ใช้ไม่ต้องการข้อมูล mock; ห้ามแต่งผลงานวิจัย ภาระงาน หรือประวัติที่ไม่มีในแหล่งข้อมูล
- งานนี้ได้เปลี่ยน AWS จริงแล้ว ไม่ใช่แค่เตรียมโค้ดในเครื่อง

## สถานะ AWS ที่ตรวจและดำเนินการแล้ว

| รายการ | ค่าปัจจุบัน |
|---|---|
| AWS account | `236760577118` |
| Region | `us-east-1` (N. Virginia) |
| EC2 name | `frws-backend` |
| EC2 instance ID | `i-0abe6c86d19c9ceb6` |
| Instance type | `t3.micro`, Ubuntu 26.04.1 LTS |
| Elastic IP ใหม่ | **`44.219.11.153`** |
| EIP allocation | `eipalloc-02418b82f8a0af6a3` |
| EIP association | `eipassoc-030266d4598d31f00` |
| EC2 private IP | `172.31.30.31` |
| EC2 security group | `sg-0e24e8bd529efdd4a` (`launch-wizard-1`) |
| VPC | `vpc-009be21c100f263c4` |
| Subnet | `subnet-00d6e1ab4a3c9682c` |
| RDS identifier | `frws-db` |
| RDS endpoint | `frws-db.ci2era1ikuk0.us-east-1.rds.amazonaws.com` |
| DB name / port | `cs361_db` / `5432` |
| DB user | `postgres` |
| RDS type/status | PostgreSQL, `db.t4g.micro`, Available |
| RDS security group | `sg-017c712aa8b7e52ad` |
| S3 bucket | `frws-frontend-g650-11` |
| Frontend URL | `http://frws-frontend-g650-11.s3-website-us-east-1.amazonaws.com/` |
| API base | `http://44.219.11.153/api` |

Elastic IP จัดสรรและ associate สำเร็จ ยืนยันจาก Console แล้ว ค่าใช้จ่าย public IPv4 ที่แจ้งผู้ใช้ก่อนอนุญาตคือ $0.005/ชั่วโมง (ประมาณ $3.60/30 วัน) อย่าสร้าง EIP เพิ่มซ้ำ และอย่า release ตัวนี้

ทรัพยากร `CafeServer`, `cafedatabase` และ bucket `cf-templates-...` เป็นงานอื่นในบัญชี ไม่ใช่เป้าหมายงานนี้ อย่าแก้ไข

## สาเหตุเดิมและสิ่งที่แก้

1. Frontend HTML บน S3 โหลด `js/main.js` แต่เพื่อนแก้และอัปโหลด `main.js` ที่ราก bucket ทำให้ไฟล์ที่เว็บใช้จริงยังเรียก IP เก่า
2. ก่อนแก้ `/js/main.js` ชี้ `34.236.42.23`; `/main.js` ที่รากชี้ `54.83.121.231`; EC2 หลัง start รอบล่าสุดได้ `32.201.42.120` ทั้งหมดเป็นค่าเก่า ห้ามนำกลับมาใช้
3. ตอนนี้เปลี่ยน URL ใน JavaScript 8 ไฟล์และอัปโหลดไป **`s3://frws-frontend-g650-11/js/`** แล้ว ทุกไฟล์ชี้ `44.219.11.153`
4. `/api/health` เดิมตอบ 200 แต่ `/api/professors` ตอบ 500 เพราะฐานข้อมูลใหม่ไม่มี public tables เลย
5. ตรวจ DB ผ่าน EC2 โดยโหลด environment เดียวกับ systemd แล้วยืนยันว่าเชื่อม RDS ใหม่ได้และ `TABLES []`
6. สร้าง schema และนำเข้าอาจารย์จริงใน transaction เดียวสำเร็จ

ข้อแก้ไขความเข้าใจระหว่างตรวจ: การรัน Python ตรงจาก backend โดยไม่โหลด `/home/ubuntu/backend/.env` เคยแสดง localhost และ connection refused แต่นั่นไม่ใช่ค่าที่ service ใช้จริง Service มี EnvironmentFile ถูกต้องอยู่แล้ว ไม่ได้เปลี่ยนรหัสผ่านหรือ `.env` บนเซิร์ฟเวอร์

## Backend และช่องทางเข้าเครื่อง

- Checkout บน EC2: `/home/ubuntu/backend`
- systemd unit: `fastapi.service`
- WorkingDirectory: `/home/ubuntu/backend/backend`
- ExecStart: `/home/ubuntu/backend/venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000`
- EnvironmentFile ที่ service ใช้จริง: **`/home/ubuntu/backend/.env`**
- Python venv: `/home/ubuntu/backend/venv/bin/python` (Python 3.14)
- EC2 ไม่มี IAM instance role ตอนตรวจ; อย่าสมมติว่า SSM หรือ AWS CLI บนเครื่องมีสิทธิ์
- เชื่อมสำเร็จผ่าน browser EC2 Instance Connect ผู้ใช้ `ubuntu` ไม่ต้องส่งรหัสผ่านให้ AI
- URL เข้า SSH: `https://us-east-1.console.aws.amazon.com/ec2-instance-connect/ssh?region=us-east-1&connType=standard&instanceId=i-0abe6c86d19c9ceb6&osUser=ubuntu&sshPort=22&addressFamily=ipv4`
- Key pair ที่เครื่องใช้ชื่อ `vockey`; ไม่ได้ดาวน์โหลด private key และไม่ได้เปิดเผย DB_PASSWORD/SECRET_KEY
- Console ระบุ SSH 22 เปิดจาก `0.0.0.0/0` อยู่ก่อนงานนี้ ยังไม่ได้แก้ security group

หากทดสอบ DB ด้วย Python ต้องโหลด root `.env` ก่อน import app settings เช่น:

```python
from dotenv import load_dotenv
load_dotenv('/home/ubuntu/backend/.env')
from app.core.config import settings
from app.core.database import get_pool
```

## Schema และข้อมูลที่นำเข้า

สร้างทั้งหมด 11 ตาราง:

1. `professors`
2. `publications`
3. `professor_publications`
4. `workload_submissions`
5. `teaching_workloads`
6. `student_project_supervisions`
7. `thesis_supervisions`
8. `academic_work_items`
9. `administrative_work_items`
10. `service_work_items`
11. `extra_score_items`

- ใช้ UUID primary keys, FK ตามภาพ, unique email และ unique professor/year/semester สำหรับ submissions
- สร้าง baseline แล้วรัน SQL `001_dashboard_fields.sql` และ `002_remove_course_name.sql` ภายใน transaction เดียวกัน
- โค้ดล่าสุดใช้ `course_code` จึงไม่มี `course_name_th` หลัง migration แม้ภาพเดิมมีคอลัมน์นี้
- ใช้ `degree_level` ให้ตรง API (ภาพดูเหมือนเขียน degree_leve)
- มี indexes สำหรับ submission FK และ publication FK
- นำเข้า **23 profiles**: คำนำหน้าชื่อ ชื่อ/นามสกุลไทย ตำแหน่งวิชาการ email โทรศัพท์ ความเชี่ยวชาญ คณะ สาขา และ URL รูปจากเว็บคณะ
- รูปเป็น URL ต้นทางใน `profile_url`; ไม่ได้ดาวน์โหลดหรืออัปโหลดรูปเข้า S3
- ยังไม่ได้ดึงรายละเอียดจากหน้า profile แต่ละคน เช่นชื่อภาษาอังกฤษ ประวัติการศึกษา Scholar และงานวิจัย
- `password_hash` เป็น NULL; ยังไม่มีบัญชีที่ล็อกอินได้ ไม่ได้สร้างหรือแจก password ให้บุคคลจริง
- Role default `teacher`; ไม่มี admin/officer ใหม่
- ไม่มี research publications, workload submissions หรือ mock workloads; `/api/publications` count = 0 เป็นผลที่คาดหมาย ไม่ใช่ error

การนำเข้าจริงใช้ Python ผ่าน EC2 Instance Connect พร้อมตรวจ exact DB host/name และตรวจว่า public schema ว่างก่อนเขียน หากผิดพลาด rollback ทั้งชุด

เว็บคณะส่งเนื้อหาต่างกันเมื่อเรียกจาก EC2 ทำให้ parser พบ 0 คนในความพยายามแรก assertion หยุดก่อนทำ DB mutation จากนั้นใช้ข้อมูล 23 คนที่ดาวน์โหลดและตรวจจากเครื่อง Windows แทน นำเข้าสำเร็จและเทียบข้อมูล API กับชุด local แล้ว

## Git และไฟล์ใน workspace

Branch `main`, ล่าสุดที่ pull คือ **`5771b50`** จาก origin/main
ยัง **ไม่ได้ commit หรือ push** การแก้งานนี้; อย่า reset/clean ทับงาน

ไฟล์ที่แก้:

- `.gitignore`: เพิ่ม `.tmp-migration/`
- `public/js/dashboard-api.js`
- `public/js/dashboard.js`
- `public/js/index.js`
- `public/js/login.js`
- `public/js/main.js`
- `public/js/teacher-dashboard.js`
- `public/js/teacher-workload.js`
- `public/js/teacherScript.js`

JavaScript ทั้ง 8 ไฟล์เปลี่ยน API base เป็น `http://44.219.11.153/api` และ deploy จริงไป S3 แล้ว

ไฟล์ใหม่:

- `backend/migrations/000_initial_schema.sql`: baseline schema สำหรับ DB ว่างเท่านั้น ตามด้วย 001 และ 002
- `scripts/prepare_faculty_import.py`: แปลง HTML หน้า directory ที่บันทึกไว้เป็น JSON ตรวจรายชื่อและ duplicate email
- `scripts/bootstrap_database.py`: เครื่องมือทำซ้ำสำหรับ DB ว่าง ต้องระบุ env, JSON, exact host และชื่อ DB ใช้ transaction และปฏิเสธ DB ที่มีตารางอยู่แล้ว
- เอกสาร handoff นี้

สคริปต์ใหม่เป็นเครื่องมือสำหรับทำซ้ำที่จัดทำหลังการรันจริง ตรวจ syntax แล้ว แต่ยังไม่ได้ execute bootstrap script นี้ end-to-end บน DB ใหม่อีกตัว (การรันจริงใช้ inline Python ที่เทียบเท่า; อย่ารันซ้ำบน DB ปัจจุบันที่มีข้อมูลแล้ว)

ไฟล์ local ที่ ignore ไว้และไม่ใช่ credentials:

- `.tmp-migration/faculty.html`: HTML ต้นทางที่ดาวน์โหลด
- `.tmp-migration/faculty.json`: ชุดข้อมูลอาจารย์ 23 คน พร้อม source URLs
- `.tmp-migration/bundle.b64`: compressed schema/data bundle ที่เตรียมไว้ระหว่างงาน ไม่ได้ใช้เป็นช่องทางนำเข้าสุดท้าย

`backend/.env` ใน Windows **ยังเป็นค่า RDS เดิม** (`cs361-650g11.cojcbcixecbb.us-east-1.rds.amazonaws.com`) และไม่ได้แก้ password อย่ารันทดสอบ DB จาก local โดยไม่ตรวจ target ก่อน ห้าม commit `.env` หรือ secrets

## ผลทดสอบที่ทำจริง

- API ผ่าน Elastic IP:
  - `/api/health`: HTTP 200
  - `/api/professors`: HTTP 200, count 23
  - `/api/professors/{id}`: HTTP 200 สำหรับตัวอย่างที่ตรวจ
  - `/api/publications`: HTTP 200, count 0
- เทียบรายชื่อทั้ง 23 คนจาก API กับ JSON local: title, first/last name, rank, email, phone, photo URL, faculty และ department ตรงกัน
- รันบน EC2:

```bash
cd /home/ubuntu/backend
venv/bin/python -c 'from dotenv import load_dotenv; load_dotenv("/home/ubuntu/backend/.env"); import runpy; runpy.run_path("tests/test_dashboard_database.py", run_name="__main__")' --smoke
```

ผล: `PASS: 6 role CRUD round trips, ownership, category/semester move, profile arrays and totals. TEMP tables only.` ตามด้วย rollback ไม่เหลือข้อมูลทดสอบใน public tables

- S3 Upload สำเร็จ 8 ไฟล์ 139.1 KB, Failed 0
- ดาวน์โหลด JS ทั้ง 8 จาก public website endpoint แล้วเทียบ bytes กับ local: ตรงทุกไฟล์; API target ทุกไฟล์เป็น `44.219.11.153`
- การเทียบข้อความครั้งแรกเคย fail เพราะ Python read_text normalize CRLF; แก้การตรวจเป็น bytes และผ่านทั้งหมด ไม่ใช่ deploy ผิดไฟล์
- `py_compile` ผ่านสำหรับสอง Python scripts ใหม่; `node --check public/js/main.js` ผ่าน
- **ยังไม่ได้ตรวจหน้าจอเว็บ end-to-end**: in-app browser บล็อก HTTP S3 website ด้วย `ERR_BLOCKED_BY_CLIENT` แม้ HTTP requests ผ่าน shell สำเร็จ อย่าอ้างว่า visual UI validation ผ่านแล้ว

## งานที่ยังเหลือ / สิ่งที่ควรถามให้ชัด

1. เปิดเว็บใน browser ของผู้ใช้และกด Ctrl+F5 ตรวจรายชื่อ รูป ค้นหาและหน้า profile จริง
2. หากผู้ใช้ต้องการเดโม login/teacher/officer ต้องตกลงบัญชีและสิทธิ์ก่อน ยังไม่ได้ตั้ง password ให้ 23 บุคคลจริง และไม่มี admin/officer
3. หากต้องการผลงานวิจัย ต้องนำเข้าข้อมูลจริงจากแหล่งที่ระบุตัวอาจารย์ได้อย่างถูกต้อง; หน้า directory ปัจจุบันไม่เพียงพอจะสร้าง publication หรือ workload
4. Commit/push ไฟล์ที่แก้เมื่อผู้ใช้ต้องการ; remote ยังไม่ได้รับ Elastic IP ใหม่หรือ bootstrap tools
5. ยังไม่ได้ตรวจ/ติดตั้ง CI deploy timer บน EC2 ใหม่นี้ อย่าสมมติว่าการ push จะ deploy backend หรือ S3 อัตโนมัติ เอกสาร repo ระบุ poller deploy backend เท่านั้น
6. ไฟล์ JS ที่ราก S3 bucket ยังเป็นไฟล์เก่าของเพื่อน ไม่ได้ลบ เพราะหน้า HTML ใช้ `js/` และเราแก้ชุดที่ใช้จริงแล้ว หากหน้าอื่นอ้าง root ต้องตรวจเพิ่มก่อนแก้
7. ยังไม่มี HTTPS ของ API; ไม่ได้เพิ่มโดเมน reverse proxy TLS หรือ CloudFront งานเร่งนี้รักษา hosting เดิมไว้
8. ค่ารหัสผ่าน/SECRET_KEY ไม่อยู่ในเอกสารนี้ ให้ใช้ environment เดิมบน EC2 โดยไม่พิมพ์ออกหน้าจอหรือเก็บใน Git

## หมายเหตุสำหรับ AI ที่ใช้ browser automation ต่อ

- ผู้ใช้ล็อกอิน AWS Academy/Console ให้แล้ว แท็บ/session อาจยังอยู่ แต่ต้อง inventory ใหม่ก่อนใช้ ห้ามเดาว่ายังล็อกอินอยู่
- ระหว่างงาน browser ID `2`; AWS Console tab `2`, SSH tab `5` เป็นค่าชั่วคราว อย่ายึดเป็นค่าถาวร
- EC2 UI ใช้ iframe `#compute-react-frame`, Elastic IP UI ใช้ `#elasticips-react-frame`
- บางปุ่มเปิดแท็บใหม่ไม่เกิด navigation ผ่าน automation ใช้ href ที่อ่านจาก UI หรือหน้า Connect overview โดยตรงแล้วตรวจผล
- ใน SSH terminal การ typeText หลายบรรทัดทำ newline/backslash เสีย เคยค้าง heredoc และต้อง reload session ไม่มี DB mutation จากคำสั่งที่ล้มเหลวนั้น
- วิธีที่สำเร็จ: encode Python ที่ตรวจแล้วเป็น base64 ในหน่วยความจำ แล้ว paste **คำสั่งบรรทัดเดียว** `python -c 'import base64; exec(base64.b64decode("..."))'` ตามด้วย Return; ใช้เพื่อรักษารูปแบบข้อความ ไม่ใช่ซ่อนคำสั่ง
- โหลด `.env` บน EC2 เอง ไม่ต้องส่ง secrets ผ่าน browser หรือแชท
- S3 อัปโหลดผ่าน file chooser โดยเลือก absolute paths ใน `D:/CS361Project/public/js/` และยืนยัน destination เป็น `.../js/`

## เริ่มรับช่วงต่อแบบสั้น

> อ่านเอกสารนี้และ git status ก่อน อย่า bootstrap ซ้ำ เพราะ RDS มี 11 ตารางและ 23 อาจารย์จริงแล้ว Elastic IP คือ 44.219.11.153 และ JS บน S3 deploy แล้ว ตรวจเว็บจริงให้จบ จากนั้นจัดการ login/ข้อมูลวิจัยตามคำขอเพิ่มเติมของผู้ใช้ และรักษางาน local ที่ยังไม่ commit ไว้
