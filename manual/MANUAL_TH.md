# คู่มือระบบและการเริ่มต้นใช้งานแบบเข้าใจง่าย (ฉบับภาษาไทย)

> **คู่มือฉบับย่อ (สำหรับคนทั่วไป อ่านจบใน 3 นาที):** [QUICK_GUIDE_TH.md](./QUICK_GUIDE_TH.md) | **คู่มือความสามารถแยกตามสายงาน:** [CAPABILITIES_GUIDE_TH.md](./CAPABILITIES_GUIDE_TH.md) | **ฉบับภาษาอังกฤษ (English Edition):** [MANUAL_EN.md](./MANUAL_EN.md)  
> **คู่มือกฎหลัก:** [AGENTS.md](../AGENTS.md) | **สารบัญกฎแยกตามงาน:** [.agents/rules/rules.md](../.agents/rules/rules.md)

## สารบัญ
1. [ภาพรวมแบบเข้าใจง่าย คำศัพท์พื้นฐาน และโครงสร้างระบบ](#1-ภาพรวมแบบเข้าใจง่าย-คำศัพท์พื้นฐาน-และโครงสร้างระบบ)
2. [ความสามารถทั้งหมด (พร้อมเมนูคลิกช่วยเลือก)](#2-ความสามารถทั้งหมด-พร้อมเมนูคลิกช่วยเลือก)
3. [คู่มือคำสั่ง: ตารางลัดตามเป้าหมาย และรายการคำสั่งทั้งหมด](#3-คู่มือคำสั่ง-ตารางลัดตามเป้าหมาย-และรายการคำสั่งทั้งหมด)
4. [ตัวอย่างการใช้งานจริงตั้งแต่เปิดแชตจนจบงาน](#4-ตัวอย่างการใช้งานจริงตั้งแต่เปิดแชตจนจบงาน)
5. [คู่มือเริ่มต้นสำหรับโปรเจกต์ใหม่: ต้องมีอะไร • ต้องเตรียมอะไร • ต้องทำอะไร](#5-คู่มือเริ่มต้นสำหรับโปรเจกต์ใหม่-ต้องมีอะไร--ต้องเตรียมอะไร--ต้องทำอะไร)
6. [วิธีปรับแต่งเวิร์กโฟลว์: เพิ่ม Agent, กฎ, ข้อห้าม และ Skill (+ แนะนำเปิด Turbo Mode)](#6-วิธีปรับแต่งเวิร์กโฟลว์-เพิ่ม-agent-กฎ-ข้อห้าม-และ-skill--แนะนำเปิด-turbo-mode)
7. [การทำงานและหน้าที่ของ Agents และ Agent Skills](#7-การทำงานและหน้าที่ของ-agents-และ-agent-skills)
8. [ปลั๊กอิน: Context Memory Usage (วิธีติดตั้งและใช้งาน)](#8-ปลั๊กอิน-context-memory-usage-วิธีติดตั้งและใช้งาน)

---

## 1. ภาพรวมแบบเข้าใจง่าย คำศัพท์พื้นฐาน และโครงสร้างระบบ

คุณ **ไม่จำเป็นต้องเขียนโปรแกรมเป็น** ก็ใช้งานเวิร์กโฟลว์นี้ได้ทันที ชุดนี้จะจัดระเบียบ AI ในแอป Antigravity ให้ทำงานเหมือนทีมมืออาชีพที่อธิบายด้วยภาษาธรรมดา มีเมนูคลิกให้เลือกแทนการจำคำสั่ง สำรองไฟล์ก่อนแก้ทุกครั้ง และทดสอบจริงก่อนส่งมอบงาน

### พจนานุกรมคำศัพท์สั้นๆ (ภาษาคนทั่วไป)

| คำศัพท์ | ความหมายแบบเข้าใจง่าย |
|---|---|
| **Agent (`@lead`, `@builder` ฯลฯ)** | บทบาทหน้าที่ของ AI ที่แยกกันชัดเจน เช่น คนวางแผน คนลงมือแก้ และคนตรวจงานที่ไม่แอบแก้ไฟล์เอง |
| **Skill** | คู่มือขั้นตอนการทำงานย่อยที่ AI จะเปิดอ่านเฉพาะตอนต้องใช้จริง เพื่อไม่ให้กินความจำแชต |
| **Hook (ฮุค)** | ยามเฝ้าอัตโนมัติที่ทำงานเบื้องหลังตามจังหวะสำคัญ (ตอนเปิดแชต, ก่อนแก้ไฟล์, หลังแก้ไฟล์) เพื่อคอยเตือนและกันพลาด |
| **Auto Checkpoint** | ระบบเซฟจุดคืบหน้าอัตโนมัติทุกสิ้นสุดเทิร์น (`workflow_ops.py log-turn`) ลง `.agents/ck/context.json` ($t_0$), ตาราง `.agents/ck/CONTEXT.md`, และคลังหมุนเวียน `15` ก้าวล่าสุด (`.agents/ck/history/`) เพื่อให้แชตใหม่ฟื้นความจำแบบ $O(1)$ ผ่านฮุค `SessionStart` ได้ทันที โดยไม่เก็บความลับและไม่ถือเป็นการอนุมัติ `/approve` |
| **Pre-Action Backup (เก็บสูงสุด `30` วัน)** | การก๊อปปี้ไฟล์ต้นฉบับเก็บไว้ในโฟลเดอร์ `backup/` ก่อน AI จะลงมือแก้ (ระบบลบไฟล์สำรองเก่าเกิน `30` วันอัตโนมัติ แต่ **ไม่เคยลบไฟล์ใน `artifacts/` อัตโนมัติ**) |
| **`rollback` / `prune` / `inspect`** | คำสั่งเสริมใน `workflow_ops.py`: `rollback` ย้อนไฟล์กลับพร้อมตรวจ `SHA-256` (แสดงตัวอย่างก่อนเสมอ), `prune` ล้าง `backup/` เกิน 30 วัน, และ `inspect` รันด่านตรวจสุขภาพครบชุดในคำสั่งเดียว |
| **Diff (ไฟล์ `.diff`)** | รายงานเปรียบเทียบก่อนแก้–หลังแก้ ที่แสดงเฉพาะบรรทัดที่เปลี่ยนจริง |
| **Placeholder (`{{แบบนี้}}`)** | ช่องว่างสำหรับกรอกข้อมูลเฉพาะของโปรเจกต์คุณ เช่น ชื่อโปรเจกต์ โฟลเดอร์งาน หรือคำสั่งรัน |
| **`/handoff` เทียบกับ `/compact`** | 2 วิธีจัดการเมื่อคุยกันยาว: **`/handoff`** ห่อสรุปงานไปเริ่มหน้าต่างแชตใหม่สะอาดๆ ส่วน **`/compact`** เป็นคำสั่งระดับแอป (พิมพ์ `/compact` แล้วกดปุ่ม `Enter`) เพื่อย่อข้อความเก่าในหน้าต่างเดิม |

### โครงสร้างการทำงาน 6 ชั้น

| ชั้นระบบ | ไฟล์ / โฟลเดอร์ | หน้าที่แบบเข้าใจง่าย |
|---|---|---|
| **1. กฎหลักประจำบ้าน** | [AGENTS.md](../AGENTS.md) | กติกาหลักแบบกระชับที่แอปโหลดเสมอ ($\le 10,000$ bytes): ตัวช่วยตั้งค่าเริ่มต้น, คำสั่งหลัก, ข้อห้ามเด็ดขาด, ทีม AI 5 ตำแหน่ง, และเกราะความปลอดภัยหลัก |
| **2. กฎแยกตามประเภทงาน (`5` ไฟล์)** | [.agents/rules/rules.md](../.agents/rules/rules.md) | สารบัญนำทางให้ AI อ่านเฉพาะกฎที่ตรงกับงานตรงหน้า (`coding-and-safety.md`, `commands-and-tools.md`, `agents-and-handoff.md`, `ai-safety-guardrails.md`) |
| **3. ทีม AI เฉพาะทาง (`5` บทบาท)** | `.agents/agents/*.md` | แยกหน้าที่ชัด (`@lead`, `@researcher`, `@planner`, `@builder`, `@verifier`) ปรับตามสายงานอัตโนมัติ (`coding`, `visual-video`, `docs-data`, `all-in-one`) |
| **4. คู่มือขั้นตอนตามงาน (`7` สกิล)** | `.agents/skills/*/SKILL.md` | คู่มือสั้นๆ ($\le 300$ บรรทัด: `project-tasks`, `plan-and-build`, `verify-and-debug`, `auto-boost`, `auto-swarm`, `auto-learn`, `workflow-ops`) โหลดเฉพาะตอนเรียกใช้และปรับตามสายงาน |
| **5. ยามอัตโนมัติและคำสั่งช่วยงาน** | [.agents/hooks.json](../.agents/hooks.json), `.agents/scripts/*.py` | สคริปต์ Python `3.10+` มาตรฐาน (ไม่ต้องลงไลบรารีเพิ่ม) คอยเปิดเมนูตั้งค่าครั้งแรก, บล็อกการแก้ไฟล์หากยังไม่ Backup, คุมตัวเลือก `save_diff`, ตรวจสุขภาพระบบ และทดสอบตัวเอง |
| **6. คลังบันทึก โปรไฟล์ และคลังอ้างอิงภายนอก** | `.agents/ck/`, `artifacts/`, `backup/`, `Ref/`, `.agents/workflows/`, `.agents/templates/` | จุดเซฟ 15 ก้าว, ประวัติ/พิมพ์เขียว/Diff, แบ็กอัป 30 วัน, โฟลเดอร์อ้างอิงภายนอกระดับความสำคัญต่ำ (`Ref/`), เทมเพลต 4 สายงาน, สคริปต์งานขนาน และเทมเพลต MCP |

### คู่มือโครงสร้างโฟลเดอร์และชนิดข้อมูล (หน้าที่ของแต่ละโฟลเดอร์)

| โฟลเดอร์ / ไฟล์ | ระดับความสำคัญ | หน้าที่และประเภทข้อมูลที่ตั้งใจให้จัดเก็บ | นโยบายการแก้ไข / เก็บรักษา |
|---|---|---|---|
| **`AGENTS.md`** | 🔴 สูงมาก *(โหลดทุกเซสชัน)* | กฎแกนหลัก คำสั่งสำคัญ และข้อบังคับห้ามละเมิด ($\le 10,000$ bytes) | Protected (ต้อง `/approve` + Backup; `--upgrade` คงค่าโปรเจกต์ไว้) |
| **`manual/`** | 🟢 ต่ำ *(คู่มือผู้ใช้)* | รวมคู่มือการใช้งานทั้งหมดสองภาษา (`README.md`, `QUICK_GUIDE_{EN,TH}.md`, `CAPABILITIES_GUIDE_{EN,TH}.md`, `MANUAL_{EN,TH}.md`) | อัปเดตอัตโนมัติเมื่อ `--upgrade` |
| **`.agents/rules/`** | 🟠 สูง *(อ่านตามงาน)* | กฎปฏิบัติการแยกหมวด (สารบัญระบบ, โค้ดและความปลอดภัย, คำสั่ง/ฮุค, เอเจนต์/Handoff, เกราะ AI Safety 9 ด้าน) | Protected (ต้อง `/approve` + Backup) |
| **`.agents/agents/`** | 🟠 สูง | นิยามทีม AI ทั้ง `5` บทบาท (`@lead`, `@planner`, `@builder`, `@verifier`, `@researcher`) พร้อมสิทธิ์เครื่องมือและระดับโมเดล | Protected (ปรับอัตโนมัติตามโปรไฟล์ที่เลือก) |
| **`.agents/skills/`** | 🟠 สูง *(โหลดตามงาน)* | คู่มือขั้นตอนเฉพาะทาง (`project-tasks`, `plan-and-build`, `verify-and-debug`, `auto-boost`, `auto-swarm`, `auto-learn`, `workflow-ops`) เปิดอ่านเฉพาะตอนเรียกใช้ | Protected (`project-tasks/SKILL.md` ถูกสงวนไว้เมื่อ `--upgrade`) |
| **`.agents/scripts/` & `hooks.json`** | 🔴 สูงมาก | สคริปต์ Python `3.10+` มาตรฐาน (`workflow_ops.py`, `workflow_hooks.py`, `workflow_learning.py`, `workflow_risk.py`, `verify_workflow.py`, ชุดทดสอบ) และการผูกฮุคอัตโนมัติ | Protected (อัปเดตเมื่อ `--upgrade` โดยคงกฎเฉพาะโปรเจกต์) |
| **`.agents/workflows/` & `templates/`** | 🟡 กลาง | สคริปต์งานขนาน (`project_fanout.py`), เทมเพลตโปรไฟล์ `4` สายงาน, เทมเพลตปลั๊กอิน Context Meter และตัวอย่าง MCP | Protected (อัปเดตเมื่อ `--upgrade`) |
| **`.agents/ck/`** | 🟠 สูง *(ความจำข้ามแชต)* | สถานะระยะสั้น: จุดคืบหน้าล่าสุด (`context.json`), ไทม์ไลน์ 15 ก้าว (`CONTEXT.md`, `history/`), เอกสารส่งต่อ (`HANDOFF.md`), งานค้าง (`tasks.json`), คลังบั๊กเชิงโครงสร้าง (`bugs.json`), คลังเรียนรู้เชิงวิวัฒนาการและโปรไฟล์สไตล์ผู้ใช้ (`learning_memory.json`), ตารางความจุโมเดลเสริม (`context_capacity.json`) และ Alert ค้าง (`last_alert.log`) | ระบบดูแลอัตโนมัติและสงวนไว้เมื่อ `--upgrade` (ห้ามเก็บ Secrets) |
| **`artifacts/`** | 🟡 กลาง *(คลังอ้างอิงถาวร)* | บันทึกผลการทำงานและเอกสารอ้างอิงของโปรเจกต์ แยกตามหมวดย่อยด้านล่าง | **ห้ามลบอัตโนมัติ** (ฮุค `PreToolUse` ป้องกัน; สงวนไว้เมื่อ `--upgrade`/`--force`) |
| ↳ `artifacts/Conversations/` | 🟡 กลาง | สรุปการสนทนาและงานรายวัน พร้อมสารบัญ 3 บรรทัดบนสำหรับฟื้นความจำ $O(1)$ | อัปเดตผ่าน `workflow_ops.py log-turn` |
| ↳ `artifacts/user-requirements/` | 🟡 กลาง | ข้อกำหนด เป้าหมาย และขอบเขตที่ผู้ใช้สั่งไว้ในงานสำคัญ | บันทึกตอนรับโจทย์/วางแผน |
| ↳ `artifacts/blueprints/` | 🟡 กลาง | พิมพ์เขียวสถาปัตยกรรม (`U-IDs`), ทางเลือก, แผน Rollback และเกณฑ์ผ่านงาน | จัดทำโดย `@planner` ก่อนขอ `/approve` |
| ↳ `artifacts/project-memory/` | 🟡 กลาง | บันทึกการตัดสินใจเชิงสถาปัตยกรรมระยะยาว (ADR) และเหตุผลเบื้องหลัง (`verify_workflow.py` เตือน ADR Drift อัตโนมัติ) | **บังคับบันทึก** ผ่าน `workflow_ops.py adr` เมื่อมีการเปลี่ยนแปลงใหญ่หรือการเปลี่ยนแปลงย่อยหลายรายการ (`>= 3` ไฟล์/รายการ) |
| ↳ `artifacts/diffs/` | 🟡 กลาง | ไฟล์ Unified Diff (`-U1`) แสดงจุดเปลี่ยนโค้ด (คุมผ่าน `save_diff`, ลงสารบัญอัตโนมัติ) | สร้างผ่าน `workflow_ops.py diff --output` |
| ↳ `artifacts/reviews/` | 🟡 กลาง | รายงานตรวจ Static Diff, Security Audit และ Sibling Risks | บันทึกช่วง `/audit` |
| ↳ `artifacts/bug-reports/` | 🟡 กลาง | รายงานวิเคราะห์ต้นตอ (RCA) และสถานะบั๊ก (`SessionStart` เตือนเมื่อค้าง `>3` วัน / `>7d OVERDUE`) | บันทึกเมื่อพบและปิดบั๊ก |
| ↳ `artifacts/handoffs/` | 🟡 กลาง | แพ็กเกจส่งมอบงานข้ามหน้าต่างแชต (`/handoff`) พร้อม `Source Conversation ID` และงานค้าง | สร้างผ่าน `workflow_ops.py handoff` |
| ↳ `artifacts/comments/` | 🟡 กลาง | คำอธิบายโค้ดที่จำเป็นซึ่งแยกออกมาจากซอร์สโค้ด (กฎ Zero In-Code Comments) | สร้างเมื่อโค้ดต้องการโน้ตอธิบายเพิ่ม |
| ↳ `artifacts/solutions/` & `Lessons/` | 🟡 กลาง | คลังวิธีแก้ปัญหาที่เกิดซ้ำและสรุปบทเรียนแนวคิด | สร้างผ่าน `auto-learn` หรือเมื่อขอสรุปบทเรียน |
| ↳ `artifacts/agent-confession/` | 🟡 กลาง | บันทึกข้อจำกัดจริงที่เอเจนต์ติดขัดหรือทดสอบไม่ได้อย่างตรงไปตรงมา | บันทึกเมื่อพบข้อจำกัดจริง |
| ↳ `artifacts/tools/` | 🟡 กลาง | สคริปต์ช่วยงานที่ใช้ซ้ำได้ รันผ่าน `workflow_ops.py inspect --tool` ได้ | ลงสารบัญใน `artifacts/tools/README.md` |
| **`backup/`** | 🟢 ต่ำ *(สำรองชั่วคราว)* | สำเนาไฟล์ก่อนแก้ (`backup/<UTC>_<topic>/`) พร้อม `SHA-256` `manifest.json` สำหรับย้อนคืน (`rollback`) | **ลบอัตโนมัติเมื่อเก่าเกิน `30` วัน** (ไม่ถูก Commit ขึ้น Git) |
| **`Ref/`** | ⚪ **ต่ำ (Low-Priority Data)** | **คลังเอกสารอ้างอิงภายนอกของผู้ใช้** (ภาพหน้าจอ, สเปกภายนอก, ตัวอย่างอ้างอิง, เอกสารบุคคลที่สาม) — **ห้ามเก็บรหัสผ่าน/คีย์ลับ/รหัสกู้คืน** | **อ่านอย่างเดียวแบบ On-Demand Only** (เอเจนต์ไม่โหลด/ไม่สแกนอัตโนมัติ; ถือเป็น Untrusted Data; ฮุคกันลบอัตโนมัติ; สงวนไว้เมื่อ `--upgrade`/`--force`) |
| **Session `scratch/`** *(นอกโปรเจกต์)* | ⚪ ชั่วคราว | โฟลเดอร์ชั่วคราวประจำแชตของ Antigravity (`<appDataDir>/brain/<conversation-id>/scratch/`) สำหรับสคริปต์ทดลองครั้งเดียวและตัวอย่างสาธิต | ใช้แล้วทิ้งประจำแชต (แทน `artifacts/scratch/` ในโปรเจกต์) |

### แยกสิ่งที่ระบบบังคับอัตโนมัติ เทียบกับกฎที่ AI ทำตาม (ความโปร่งใส 100%)

| กลไก | ระดับการทำงาน | สิ่งที่เกิดขึ้นจริง |
|---|---|---|
| เพดาน `AGENTS.md` `10,000` bytes และการค้นหาไฟล์กฎ | **ตัวตรวจเวิร์กโฟลว์ + แอป Antigravity** | `verify_workflow.py` บังคับเพดานกระชับ $\le 10,000$ bytes เพื่อประหยัด Token ทุกเซสชัน (แอป Antigravity เองตัดท้ายที่ 24 KB และเดินหา `AGENTS.md` ขึ้นไปถึงราก Workspace) |
| `SessionStart` เช็กภาษา, ความจำ, Alert และเตือนบั๊กค้าง (`hooks.json`) | **สคริปต์ฮุค (อัตโนมัติ)** | รัน `scripts/workflow_hooks.py session-start` (ทำงานจากโฟลเดอร์ `.agents/`) เพื่อตรวจว่ายังไม่ได้เลือกภาษาหรือไม่, โหลดจุดเซฟ/Handoff ล่าสุดและโปรไฟล์สไตล์ผู้ใช้ (`user_profile`), แจ้ง Alert ค้าง (`.agents/ck/last_alert.log`), งานค้าง, และรายการ `AUTO_LEARN_CANDIDATE` สูงสุด `3` รายการ (เฉพาะเมื่อเปิดสวิตช์ `auto_learn`), และเตือนบั๊กที่ค้างเกิน `3` วัน (`3–7d` และ `>7d OVERDUE`) |
| `PreToolUse` บังคับ Backup, กัน Git อันตราย, ปกป้อง `artifacts/`/`Ref/`, เตือน Tier Red/Amber และกัน Shell แก้ไฟล์ระบบ | **สคริปต์ฮุค (อัตโนมัติ)** | บล็อก `edit_file`/`write_file` ถ้ายังไม่มี Pre-Action Backup ของวันนั้นที่ผ่านการตรวจ SHA-256/size/symlink แบบ Fail-Closed (เมื่อสำรองแล้วอนุญาตแก้ซ้ำในวันเดียวกันได้) หรือมีการลักลอบแก้ `protected_prefixes`/`amber_policy` ใน `.agents/ck/context.json`, จำกัดการเขียนนอกโปรเจกต์เฉพาะ Session Artifact และ `browser_sandbox/{uploads,references}/` ที่ปลอดภัย (บล็อก `.system_generated/`, `.user_uploaded/`, symlink/hardlink และไฟล์ executable), เด้งถามยืนยันรันไทม์เสมอ (`decision: "ask"`/`"force_ask"` แม้ `amber_policy=off` โดยตรวจหลังผ่าน Tier Red ทุกชั้น) สำหรับการสร้าง Git Branch (`AMBER-git-branch-create`: `checkout -b`, `switch -c`, `worktree -b`, `branch <name>`), บล็อกคำสั่ง Git ทำลายล้าง/alias-config injection และ **Tier Red** (`reset --hard`, `clean -f`, `checkout -- .`, `curl/wget \| [sudo/env] sh`, `irm \| iex`, `git push --force`/`-f`/`HEAD:+branch`, `rm -rf /`), บังคับขออนุมัติ **Tier Amber** ที่ระดับ Runtime (`decision: "ask"` ค่าเริ่มต้น / `"force_ask"` เข้มงวด / `"off"` ผ่าน `setup --amber-policy`), บล็อกคำสั่งลบ/ย้ายไฟล์ใน `artifacts/` หรือ `Ref/`, บล็อกคำสั่ง Shell ที่เขียนทับ/ลบไฟล์แกนหลักของระบบ (`AGENTS.md`, `backup/`, `.agents/`), ตรวจรูปแบบคำสั่งต้องห้ามเพิ่มเติม, และบันทึกตัวนับ `guardrail_blocks` แบบ Fail-Safe เฉพาะรหัสกฎ (รวม `amber_command_warn` โดยไม่เก็บคำสั่งดิบ) |
| `PostToolUse` ตรวจสุขภาพไฟล์เวิร์กโฟลว์ และดักจับคำสั่งเชลล์ล้มเหลว (`last_alert.log` + One-Shot Recall) | **สคริปต์ฮุค (อัตโนมัติ)** | รัน `verify_workflow.audit_workspace()` หลังแก้ไฟล์เวิร์กโฟลว์ (จดหรือเคลียร์ `.agents/ck/last_alert.log`), และเมื่อคำสั่ง `run_command` ล้มเหลวจะย่อโครงคำสั่งแบบ Zero-Secrets บันทึกลง `learning_memory.json` (ไม่เขียนดิสก์เมื่อคำสั่งผ่าน, ข้ามคำสั่งค้นหา/ความลับ) พร้อมคิวคำแนะนำ `[Auto-Recall on Command Failure]` ผ่าน `PreInvocation` แบบครั้งเดียวเมื่อพบวิธีแก้เดิมหรือ `failed_approaches` ที่ตรงกัน (ไม่ตั้ง `overwriteResult`) |
| `Stop` ด่านเตือนก่อนจบงาน (`alert-stop-gate`, เปิดเลือกได้) | **สคริปต์ฮุค (อัตโนมัติเมื่อเปิดใช้)** | ปิดไว้เป็นค่าเริ่มต้น (`"enabled": false`) และมีตัวกันวนลูป (`continuationActive`) |
| `verify_workflow.py` และ `test_workflow_ops_and_hooks.py` | **คำสั่งตรวจ (อัตโนมัติ)** | คืนค่าชัดเจน `Exit 0` (ผ่าน) หรือ `Exit 1` (มีจุดต้องแก้) |
| การคัดกรองคำสั่งและเตือนลดประสิทธิภาพ, เมนูคลิก `/approve`, ใช้ของเดิมก่อนและแจ้งลบโค้ดซ้ำซ้อน, ห้าม Reward Hacking, หยุดปรึกษาเมื่อพลาดครบ 3 รอบ ($N \ge 3$) | **กติการะดับ Prompt** | กำกับผ่าน `AGENTS.md` และบทบาท AI โดยมีคุณคอยกดอนุมัติร่วมด้วย |
| การเปลี่ยนโมเดล/ระดับ Effort แชตหลัก, เปิดหน้าต่างแชตใหม่ และพิมพ์คำสั่งระบบ (`/compact`, `/plan` ฯลฯ) | **ควบคุมผ่านหน้าจอแอปเท่านั้น** | AI กดปุ่มหน้าจอแอป, ปรับระดับ Effort แชตหลัก (แนะนำตั้งค่าเริ่มต้นที่ **`High`** และสลับเป็น **`Extra High`** ชั่วคราวเฉพาะงานวิเคราะห์หนัก), หรือรันคำสั่งระบบของ Antigravity แทนคุณไม่ได้ — ระบบจะเปิดเมนูคลิกให้ยืนยันก่อน รันคำสั่งเวิร์กโฟลว์ให้ทันที และบอกชัดเมื่อต้องพิมพ์คำสั่งระบบ (เช่น `/compact` แล้วกดปุ่ม `Enter`) หรือกดเปิดแชตใหม่ |

---

## 2. ความสามารถทั้งหมด (พร้อมเมนูคลิกช่วยเลือก)

1. **เมนูตั้งค่าเริ่มต้นครบจบในครั้งเดียว (ภาษา, สายงาน 4 แบบ, ตัวเลือก `.diff` & เปิด/ปิดระบบ Auto):** เปิดแชตครั้งแรกขณะที่ `{{CHAT_AND_ARTIFACTS_LANGUAGE}}` ยังว่าง ระบบจะเด้ง **เมนูคลิก 1 ชุด (`ask_question`)** ให้เลือก: (ก) ภาษาที่อยากใช้คุยและบันทึกเอกสาร, (ข) **สายงานเวิร์กโฟลว์ตามลักษณะงาน** (`1. Coding` | `2. Visual & Video` | `3. Docs & Data Analysis` | `4. All-in-one` — ปรับ `5` เอเจนต์ สิทธิ์เครื่องมือ สกิล และ **ชุด Tech Stack & Foundational Skills มาตรฐาน** จาก `.agents/rules/rules.md` §5 ให้ตรงสายงาน โดยยังคงให้ผู้ใช้กรอกข้อมูลตั้งต้นโปรเจกต์ตามเดิม), (ค) **ตัวเลือกบันทึกเอกสาร `.diff`** (`ใช่` / `ไม่` — บันทึกเป็น `save_diff` ใน `.agents/ck/context.json` และให้ `workflow_ops.py diff` เคารพจริงในโค้ด), และ (ง) **ตัวเลือกเปิด/ปิดระบบ Auto** (`minimal` | `balanced` | `full` | `custom` ครอบคลุม `auto_swarm`, `auto_boost`, `auto_learn`, `auto_fix`, `auto_sibling_recheck` — บันทึกลง `.agents/ck/context.json` และส่งเข้า `SessionStart` อัตโนมัติ เพื่อกันการ Over-engineering ในงานทั่วไป) แล้วสั่ง `workflow_ops.py setup --lang "<Language>" --profile <coding|visual-video|docs-data|all-in-one> --save-diff <on|off> --auto-preset <minimal|balanced|full> [--auto-swarm on|off ...]` ในคำสั่งเดียว *(หมายเหตุ: ตัวเลือกพูล `--swarm-pool` และเงื่อนไขกระตุ้น `--swarm-trigger` จะถูกถามและใช้งาน **เฉพาะเมื่อเปิด `auto_swarm`** เท่านั้น)* และหากตรวจพบว่าเป็นโปรเจกต์เดิมอยู่แล้ว `SessionStart` จะเสนอให้รัน **`python .agents/scripts/workflow_ops.py scan-project [--apply]`** เพื่อสแกนวิเคราะห์ชื่อโปรเจกต์ เป้าหมาย Tech Stack โครงสร้างโฟลเดอร์ และคำสั่งรันจริงมาเติมให้อัตโนมัติ ทั้งนี้เกราะความปลอดภัยแกนหลัก (Pre-Action Backup, บล็อกลบ `artifacts/`/Git อันตราย, Auto Checkpoint และแถบ Context แบบ Zero-Token) ยังคงเปิดตลอด และระบบ Auto ที่ปิดไว้ยังคงสั่งใช้งานด้วยมือได้ทุกเมื่อ (เช่น `/auto-boost`, `/auto-learn`) โดยไม่ว่าคุณจะพิมพ์ภาษาใดระหว่างสนทนา คำตอบและเอกสาร `artifacts/` ทั้งหมดจะคงภาษาที่เลือกไว้ตอนแรกเสมอ หากขอเปลี่ยนภาษา AI จะถามก่อนว่าต้องการเปลี่ยนถาวรหรือไม่และอัปเดต `AGENTS.md` ผ่าน `workflow_ops.py set-language` เมื่อติดตั้งเสร็จให้ใช้ **`/plan`** เพื่อเริ่มวางแผนโปรเจกต์ หรือ **`/grill-me`** เพื่อซักถามเก็บความต้องการทีละขั้น

   | กลุ่มผู้ใช้ / ลักษณะงาน | ชุดค่าแนะนำ (`Preset`) | ระบบ Auto ที่เปิด | เหตุผลที่เหมาะกับกลุ่มนี้ |
   | :--- | :---: | :--- | :--- |
   | **มือใหม่ / ไม่ใช่โปรแกรมเมอร์ / สคริปต์สั้น / งานเอกสารครั้งเดียว / ประหยัดโควตา** | **`minimal`** | ไม่เปิดเลย *(ปิดทั้ง `5` ระบบ)* | ทำงานตรงไปตรงมาตามลำดับ อนุมัติเองทุกก้าว ใช้ Token น้อยที่สุดและไม่ซับซ้อนเกินจำเป็น |
   | **นักพัฒนาเดี่ยว / งานเว็บ แอป ข้อมูล หรือสื่อทั่วไป** | **`balanced`** *(แนะนำ)* | `auto_boost`, `auto_fix` | เก็บเฉพาะตัวช่วยแก้บั๊กที่คุ้มค่า โดยไม่เปลืองโควตากับ `auto_swarm` และไม่กวนเรื่องแก้กฎอัตโนมัติ |
   | **โปรเจกต์ใหญ่หลายโมดูล (`>= 11` ไฟล์) / ทีมพัฒนา / งานระยะยาว** | **`full`** | เปิดครบทั้ง `5` ระบบ (`auto_swarm`, `auto_boost`, `auto_learn`, `auto_fix`, `auto_sibling_recheck`) | เร่งความเร็วแบบขนาน Tier 2, สะสมกฎป้องกันซ้ำ และสแกนจุดฝาแฝดก่อนปิดงาน |
   | **งานคุมเข้มความเสี่ยงสูง (การเงิน / Auth / Compliance)** | **`custom`** | `auto_boost`, `auto_sibling_recheck` *(ปิด `auto_swarm` และ `auto_fix`)* | ได้การวิเคราะห์ลึกและสแกนจุดฝาแฝด แต่บังคับคนกด `/approve` ก่อนแก้ซ้ำทุกครั้งและไม่แตก Swarm เอง |

2. **เมนูคลิกช่วยเลือกครบทุกจังหวะสำคัญ (`ask_question`):** ไม่ต้องท่องจำคำสั่ง เพราะ AI จะแสดงเมนูคลิกให้เลือกใน `4` สถานการณ์หลัก:
   - **ตอนตั้งค่าเริ่มต้นครั้งแรก** (ภาษา + สายงาน 4 แบบ + ตัวเลือก `.diff` + เลือกเปิด/ปิดระบบ Auto)
   - **ตอนขออนุมัติแผน (`/approve`) และตอนเลือกทางเลือก (`Option A` / `Option B`)** — AI จะอธิบายก่อนและรอการอนุมัติก่อนลงมือ (ไม่ทำก่อนค่อยถามทีหลัง), เรียก `ask_question` ต่อท้ายคำอธิบายได้ทันที และแนะนำให้พับหน้าต่างป๊อปอัปหากข้อความยาวอ่านยาก
   - **ตอนความจำแชตเริ่มสูง (`>= 450K / 45%` เหลือง → `60%` ส้ม → `80%` แดง):** เลือกได้ระหว่าง **`/handoff`** (สร้างแพ็กเกจย้ายไปหน้าต่างใหม่ทันที), **`/compact`** (ย่อประวัติเพื่อคุยต่อหน้าต่างเดิม), หรือทำต่อยังไม่บีบอัด
   - **ตอน AI แนะนำคำสั่งอื่นๆ ที่เหมาะกับงาน** (เช่น `/vibe`, `/design`, `/test`, `/debug`, `/auto-boost`, `/auto-learn`, `/more-detail` หรือคำสั่งระบบอย่าง `/plan`, `/grill-me`, และ `/boost` เมื่อแก้ไม่ผ่านครบ `3` รอบ) โดยบอกชัดว่าคำสั่ง/สกิลไหนคลิกแล้วรันต่อให้ทันที และคำสั่งไหนต้องพิมพ์ลงช่องแชตเอง
3. **ตอบสั้นกระชับ ไม่แสดงชื่อไฟล์รกแชต และมีโหมดสาธิตตัวอย่างจริง:** ในการสนทนาปกติ **ห้ามแสดงชื่อไฟล์** แสดงเฉพาะไฟล์ที่จำเป็นและสำคัญจริงๆ (ผลส่งมอบหลัก พิมพ์เขียว/Diff ที่ต้องตรวจ แจ้งเตือนความปลอดภัย หรือเมื่อสั่ง `/more-detail`) คำถามทั่วไปตอบภาษาเข้าใจง่าย `3–5` ข้อ และสำหรับข้อเสนอแนวทางที่ซับซ้อนสามารถเลือกโหมด Opt-in **สาธิตตัวอย่างที่ใช้งานได้จริง** (`generative_ui` หรือ session `scratch/` แบบไม่แตะไฟล์โปรเจกต์ พร้อมคำเตือนว่าอาจใช้ Token สูงกว่าปกติ) พร้อมปิดท้ายงานวิเคราะห์ด้วย **Action Recommendation Verdict**
4. **ดูแลความจำแชตไม่ให้ล้น (`> 450K` `/handoff` พร้อม Conversation ID + Auto Checkpoint + `/compact`):**
   - **การทำงานของ Auto Checkpoint:** ทุกครั้งที่จบงานในแต่ละรอบ `workflow_ops.py log-turn` จะบันทึกจุดเซฟความคืบหน้าขนาดกะทัดรัด (`active_objective`, `status`, `touched_files`, `key_decisions`, `pending_next_steps`, และ `source_conversation_id`) ด้วยเวลา UTC ระดับไมโครวินาทีลงใน **คลังหมุนเวียน `15` ก้าวล่าสุด (Rolling 15 FIFO)** ที่ `.agents/ck/history/`, อัปเดตตัวชี้ล่าสุด `.agents/ck/context.json` ($t_0$), และสร้างตารางอ่านง่าย `.agents/ck/CONTEXT.md` เมื่อเปิดแชตใหม่ ฮุค `SessionStart` จะโหลด `$t_0` มาฟื้นความจำแบบ $O(1)$ ทันที (~250 tokens) โดยไม่เก็บรหัสผ่าน/คีย์ลับ และไม่ถือเป็น `/approve`
   - **แถบ Context Memory Usage 4 ระดับสี & แผงข้างกราฟวงกลม Context/Quota (`450K/45%` → `60%` → `80%`):** โหลดสกิลเฉพาะตอนจำเป็น อ่านไฟล์ใหญ่ทีละช่วง ($\le 300$ บรรทัด) พร้อมฮุค `context-usage-meter` (`PreInvocation`/`PostInvocation`) อ่าน Token จริง (`input_tokens + cache_read_tokens`) จาก `transcript.jsonl` แสดงแถบ 4 สีแบบ Zero-Token ในแชต (`🟢 ปกติ <45% & <450K`, `🟡 เตือน ≥450K/45%`, `🟠 มาก ≥60%`, `🔴 วิกฤต ≥80%`) และติดตั้งปลั๊กอินแผงข้าง **Plugins: Context Memory Usage** (กราฟวงกลม Context + ดึงโควตา Gemini/Claude สดจาก `agy usage --json`) ได้ด้วย `python .agents/scripts/workflow_ops.py install-context-plugin` *(ดูขั้นตอนติดตั้งและวิธีใช้งานละเอียดใน [หัวข้อ 8](#8-ปลั๊กอิน-context-memory-usage-วิธีติดตั้งและใช้งาน))* เมื่อข้ามเข้าเกณฑ์เตือน/มาก/วิกฤต (หรือ `<CONTEXT_SUMMARY>`) ระบบจะเปิดเมนูคลิกชวนเริ่ม **`/handoff`** (สร้าง `.agents/ck/HANDOFF.md` + `artifacts/handoffs/` + ข้อความพร้อมวางที่แนบ **`Source Conversation ID`** ให้ `SessionStart` รับช่วงต่ออัตโนมัติ) หรือเลือกใช้คำสั่งระบบ `/compact` (พิมพ์ `/compact` แล้วกด `Enter`) เพื่อย่อประวัติในหน้าต่างเดิม
5. **ปรับขนาดทีมอัตโนมัติ 3 ระดับ (`auto-boost` + `auto-learn`) + Auto-Swarm 2 พูลที่ปลอดภัย:**
   - **Tier 0 ในแชตเดียว:** งานแก้เล็กๆ 1–2 บรรทัด หรือถามตอบสั้น ($\le 3$ reads) บนโมเดลหน้าต่างแชตหลัก (แนะนำ Effort `High` เป็นค่าเริ่มต้น และสลับ `Extra High` ชั่วคราวเฉพาะงานวิเคราะห์หนัก)
   - **Tier 1 ผู้ช่วยเฉพาะทาง (`invoke_subagent` + `auto-boost`):** งานเฉพาะทาง (`@researcher`, `@planner`, `@builder`, `@verifier`) หรือแก้ **`1–10` ไฟล์** — เมื่อพบ **โจทย์ซับซ้อนหรือบั๊กแก้ไม่ตก** ระบบจะแนะนำ/เปิดใช้สกิล **`auto-boost`** (แยกสายสืบสวน 2 ทาง + ตัวหลักสังเคราะห์ + วนแก้/ตรวจสูงสุด `3` รอบ) แทน `/boost` และ **หากแก้ไม่ผ่านหลังลองครบ `3` รอบ** จะหยุดและแนะนำให้ผู้ใช้พิมพ์ **`/boost`** ตัวจริง (`Enter`)
   - **Tier 2 ทีมช่วยกันทำ (`swarm` / `run_workflow`):** ทำงาน **เฉพาะเมื่อเปิด `auto_swarm`** และเข้าเงื่อนไข **`swarm_criteria`** ที่กำหนด (`--swarm-trigger`: **`standard`** ค่าเริ่มต้น `>= 11` ไฟล์ หรือ `>= 2` สายงาน / โควตา `>= 20%`; **`conservative`** `>= 20` ไฟล์ หรือ `>= 3` สายงาน / โควตา `>= 30%`; **`aggressive`** `>= 6` ไฟล์ หรือ `>= 2` สายงาน / โควตา `>= 20%`; หรือปรับรายตัวผ่าน `--swarm-min-files`/`--swarm-min-streams`/`--swarm-min-quota`) โดยใช้พูล **`swarm_pool`** ที่เลือกไว้ (`gemini-first` ค่าเริ่มต้น / `claude-first` / `gemini-only` **ไม่ใช้ Claude models**) หากในเครื่องมีไฟล์แก้ค้างที่ยังไม่ Commit จะใช้ `workspace:"inherit"` คู่กับการแบ่งไฟล์ไม่ซ้อนทับเพื่อกันงานค้างหาย และห้ามแก้โค้ดก่อน `/approve` เด็ดขาด
6. **โค้ดสะอาด ห้าม Reward Hacking จัดเก็บปลอดภัย และ `auto-learn`:** สำรองไฟล์ (ลบของเก่าเกิน `30` วันอัตโนมัติ) + คำสั่ง `rollback` ตรวจ `SHA-256` + สร้าง `.diff` ได้แม้ไม่มี Git (เปิด/ปิดได้ด้วย `save_diff`) + คำสั่ง `inspect` ตรวจครบชุด; เอกสารใน `artifacts/` เป็นคลังอ้างอิงที่ผู้ใช้จัดการเอง (**ห้ามลบอัตโนมัติ** ป้องกันด้วยฮุค `PreToolUse` — หากพบเอกสารขัดแย้งกับระบบปัจจุบัน AI จะแจ้งเตือนพร้อมคำแนะนำ); สคริปต์ชั่วคราวใช้แล้วทิ้งให้เก็บในโฟลเดอร์ `scratch/` ประจำแชตของ Antigravity (ไม่เขียนลง `artifacts/scratch/` ในโปรเจกต์) ส่วนเครื่องมือใช้ซ้ำเก็บใน `artifacts/tools/`; **คัดกรองคำสั่งตั้งแต่รับเรื่อง** (เสนอวิธีที่ดีกว่าและแจ้งเตือนหากคำสั่งซ้ำซ้อน ขัดแย้ง หรือลดประสิทธิภาพ), **เน้นใช้ของเดิมก่อนสร้างใหม่ (Reuse-First / Consolidate)** พร้อมแจ้งแนะนำให้ลบทิ้งหากพบโค้ดซ้ำซ้อนหรือไม่จำเป็น, **ห้าม Reward Hacking โดยเด็ดขาด** (ห้ามเลี่ยงปัญหาหรือลบเงื่อนไขเทสต์เพื่อบังคับให้ดูเหมือนเสร็จ), แยก `@verifier` อ่านอย่างเดียว, **ทางเลือกตรวจซ้ำหาสาเหตุคล้ายกันแบบ 2 ขั้น (Optional Similar Root-Cause / Sibling Re-check)** (ควบคุมด้วย `auto_features.auto_sibling_recheck` ซึ่งปิดเป็นค่าเริ่มต้นในพรีเซ็ต `balanced`, เปิดได้ใน `full`/`custom` หรือสั่งเรียกเอง) ก่อนปิดงานเมื่อการแก้ไขซับซ้อนหรือแก้ไฟล์จริง `>= 11` ไฟล์ (ไม่นับ `artifacts/`/`.agents/ck/` — `workflow_ops.py diff` แจ้งเตือน `[SiblingRecheck]` ทาง `stderr` และ `@lead` เปิดเมนูคลิก `ask_question` ขั้นที่ 1 ให้เลือกทำ และขั้นที่ 2 ให้เลือก **`Perform standard verification`** แบบอ่านอย่างเดียว หรือ **`Continue fixing until the bug count reaches 0 and the pass rate reaches 100%`** แบบอนุญาตเฉพาะรอบนั้นแม้ปิด `auto_fix` โดยไม่เปลี่ยนค่าถาวร พร้อม Pre-Action Backup, รันเทสต์ใหม่ทุกรอบ, หยุดขอ `/approve` หากพบ Enhancement/Breaking Change/นโยบาย Security-PII/ต้นทุนแบบกลุ่ม/Core ภายนอก, Circuit Breaker $N \ge 3$ ต่อต้นตอเดิม และ Checkpoint Pause รอบที่ `6` หรือ Context `≥60%`), Self-Mistake Governance, กฎ Zero In-Code Comments (`artifacts/comments/`), เตือนบั๊กค้าง `3–7` วัน, ค้านด้วยหลักฐาน 3 ส่วน, ท้าทายสมมติฐานเมื่อพลาด 2 รอบ ($N=2$), หยุดและแนะนำให้ผู้ใช้พิมพ์ **`/boost`** เมื่อแก้ไม่ผ่านหลังลองครบ 3 รอบ ($N \ge 3$), และ **`auto-learn`** (แทน `/learn` และ `/compound`: แนะนำเมื่อแก้บั๊กซ้ำหรือผู้ใช้สั่งแก้กฎเพิ่มเติม เพื่อร่าง Proposal อัปเดตไฟล์เดิมรอ `/approve`)
7. **เทมเพลตเสริมพร้อมใช้:** สคริปต์กระจายงานขนาน ([project_fanout.py](../.agents/workflows/project_fanout.py) + [workflow.json](../.agents/workflows/workflow.json)) และเทมเพลต MCP ([mcp_config.example.json](../.agents/templates/mcp_config.example.json)) *(งานตั้งเวลาใช้คำสั่งระบบ `/schedule` หรือ `/automation` ของ Antigravity โดยตรง)*

---

## 3. คู่มือคำสั่ง: ตารางลัดตามเป้าหมาย และรายการคำสั่งทั้งหมด

### ตารางลัด — เลือกคำสั่งตามสิ่งที่อยากทำ

| เป้าหมายของคุณ | คำสั่ง | วิธีใช้งาน |
|---|---|---|
| สั่งสร้างหรือปรับแก้ฟีเจอร์อย่างปลอดภัย | `/vibe <เป้าหมาย>` | พิมพ์ในแชต หรือคลิกเมื่อระบบเสนอ |
| อยากดูแผนและทางเลือกก่อน (ยังไม่แก้ไฟล์) | `/design <หัวข้อ>` | พิมพ์ในแชต หรือคลิกเมื่อระบบเสนอ |
| อนุมัติแผนให้ AI ลงมือทำ | `/approve` | คลิกปุ่ม **อนุมัติ** ในเมนู (หรือพิมพ์ `/approve`) |
| อยากให้อธิบายแบบสั้นๆ ไม่มีศัพท์ยาก | `/concept <คำถาม>` | พิมพ์ในแชต (เป็นค่าเริ่มต้นของแชตอยู่แล้ว) |
| อยากดูรายละเอียดไฟล์ โค้ด และผลเทสต์ทั้งหมด | `/more-detail` | พิมพ์ในแชต หรือคลิกเมื่อระบบเสนอ |
| เจอข้อผิดพลาด อยากหาต้นตอจริง | `/debug <ปัญหา>` | พิมพ์ในแชต หรือคลิกเมื่อระบบเสนอ |
| สั่งทดสอบจริง หรือตรวจความเรียบร้อยของงาน | `/test` หรือ `/audit` | พิมพ์ในแชต หรือคลิกเมื่อระบบเสนอ |
| แชตยาวแล้ว อยากย้ายไปหน้าต่างใหม่ | `/handoff` | คลิก **`/handoff`** ในเมนู (หรือพิมพ์ `/handoff`) |
| แชตยาวแล้ว แต่อยากย่อประวัติทำต่อหน้าต่างเดิม | `/compact` | พิมพ์ `/compact` ลงในช่องแชตแล้วกดปุ่ม `Enter` |
| ย้อนไฟล์กลับจาก Backup หรือล้าง Backup เก่าเกิน 30 วัน | `workflow_ops.py rollback` / `prune` | แสดงตัวอย่างก่อน (`dry-run`) แล้วค่อยใส่ `--apply` |
| ตรวจสุขภาพเวิร์กโฟลว์และเทสต์ครบชุดในคำสั่งเดียว | `workflow_ops.py inspect --mode quick` | รันตรวจโครงสร้าง + เทสต์ตัวเอง (+ `--tool` ที่ระบุ) |
| ให้ AI ช่วยถามทีละข้อเพื่อเคลียร์ไอเดีย | `/grill-me` | พิมพ์ `/grill-me` ลงในช่องแชตแล้วกดปุ่ม `Enter` |

### A. คำสั่งหลักของแอป Antigravity (Native Slash Commands)
*(พิมพ์ตรงในช่องแชตของ Antigravity — เอเจนต์สั่งรันแทนระดับ UI ไม่ได้)*

| คำสั่ง | หน้าที่แบบเข้าใจง่าย |
|---|---|
| `/plan` | ให้ AI วางแผนละเอียดทีละขั้นตอนก่อนลงมือทำ |
| `/compact` | เพื่อย่อประวัติการคุยในหน้าต่างเดิมและคืนพื้นที่ความจำแชต |
| `/goal` | สั่งงานใหญ่ให้ AI ทำต่อเนื่องจนกว่าจะเสร็จสมบูรณ์ |
| `/schedule` | ตั้งตัวจับเวลาหรือการแจ้งเตือนซ้ำในเซสชันนี้ |
| `/automation` | ตัวช่วยสร้างงานตั้งเวลาอัตโนมัติเบื้องหลัง |
| `/browser` | เปิดเว็บไซต์หรือเว็บแอปในเบราว์เซอร์เพื่อดูและโต้ตอบจริง |
| `/grill-me` | ให้ AI สัมภาษณ์ทีละประเด็นเพื่อช่วยเคลียร์ไอเดียที่ยังไม่ชัด |
| `/teamwork` | ระดมทีม AI ทำงานพร้อมกันสำหรับงานขนาดใหญ่ |
| `/learn` | ให้ AI จดจำวิธีแก้หรือความชอบของคุณไว้ใช้ครั้งต่อไป |
| `/boost` | เปิดโหมดคิดเชิงลึกหลายมุมมองและการตรวจรับเข้มข้น |
| `/plugin` | จัดการ เปิด/ปิด ติดตั้ง หรือสร้าง Plugin |

### B. คำสั่งลัดของเวิร์กโฟลว์ในแชต (Prompt Action Triggers)
*(ควบคุมโดย `AGENTS.md` และ `.agents/skills/` — คลิกเลือกจากเมนูแล้ว AI รันต่อให้ทันที)*

| คำสั่ง | ผู้รับผิดชอบ | สิ่งที่เกิดขึ้น |
|---|---|---|
| `/vibe <เป้าหมาย>` | `@lead` (`plan-and-build`) | ทำงานครบวงจร: ประเมินขนาดงาน → วางแผน → คลิก `/approve` → สำรองไฟล์ → ลงมือแก้ → ทดสอบ → สรุปผล |
| `/design <หัวข้อ>` | `@lead` (`plan-and-build`) | ทำพิมพ์เขียว (`artifacts/blueprints/` พร้อมขั้น `U1, U2...` และแผนย้อนกลับ) โดยยังไม่แก้โค้ด |
| `/approve [Option]` | `@lead` (`plan-and-build`) | อนุมัติให้ `@builder` ลงมือแก้ไฟล์ตามแผนที่ตกลงไว้ |
| `/code` | `@builder` (`plan-and-build`) | สำรองไฟล์และลงมือแก้เฉพาะจุดที่อนุมัติให้น้อยและสะอาดที่สุด |
| `/simplify` | `@builder` (`plan-and-build`) | เก็บกวาดงานที่เพิ่งแก้ (ตัดส่วนเกิน ย้ายโน้ตไป `artifacts/comments/`) โดยไม่ทำให้เทสต์เดิมพัง |
| `/test` | `@verifier` (`verify-and-debug`) | รันการทดสอบจริงและรายงานจำนวนผ่าน/ตก, Exit Code และขอบเขตที่ยังไม่ได้ทดสอบตามความจริง |
| `/debug <ปัญหา>` | `@verifier` (`verify-and-debug`) | สืบสวนหาต้นตอจริงทีละขั้น ท้าทายสมมติฐานเมื่อพลาด 2 รอบ ($N=2$) และหยุดอธิบายเมื่อครบ 3 รอบ ($N \ge 3$) |
| `/audit` | `@verifier` (`verify-and-debug`) | ตรวจ Diff, จุดเรียกใช้ทั้งหมด และเกราะความปลอดภัยแบบอ่านอย่างเดียว |
| `/bug-hunt` | `@lead` / `@verifier` (`verify-and-debug`) | ล่าและปิดบั๊กวิกฤต 6 ขั้นตอนผ่าน `workflow_ops.py bug` จน `Critical=0 / Major=0 / Minor=0` และ `Pass Rate=100%` |
| `/finalize` | `@lead` (`plan-and-build`) | ตรวจรับตามเกณฑ์ทีละข้อ, สร้าง `.diff` (เมื่อเปิด `save_diff`), ตรวจ `auto-learn` และบันทึกประวัติ |
| `/auto-boost` | `@lead` (`auto-boost`) | แทน `/boost` ในงานยาก/บั๊กแก้ไม่ตก: สืบสวนคู่ขนาน 2 ทาง + ตัวหลักสังเคราะห์ + วนแก้/ตรวจสูงสุด `3` รอบ (หากยังไม่ผ่านหลัง 3 รอบจึงแนะนำพิมพ์ `/boost`) |
| `/swarm` | `@lead` (`auto-swarm`) | ปลุกและกำกับ Tier 2 Multi-Agent Swarm (เรียกเครื่องมือ `swarm` อย่างถูกกติกาหลัง `/approve` เมื่อเปิด `auto_swarm=true` และ `workflow_ops.py check-swarm` ผ่าน) |
| `/auto-learn` | `@lead` (`auto-learn`) | แทน `/learn` และ `/compound`: แนะนำเมื่อแก้บั๊กซ้ำหรือผู้ใช้สั่งแก้กฎ ร่าง Proposal อัปเดต Rule/Skill เดิมรอ `/approve` |
| `/ck` | `@lead` (`workflow-ops`) | บันทึกหรือดูสถานะจุดเซฟ 15 ก้าวใน `.agents/ck/` |
| `/handoff` | `@lead` (`workflow-ops`) | เสนอผ่านเมนูคลิกคู่กับคำสั่งระบบ `/compact` *(พิมพ์ `/compact` แล้วกด `Enter`)*: สร้าง `.agents/ck/HANDOFF.md`, เก็บใน `artifacts/handoffs/`, ตั้ง `HANDOFF_READY` ให้หน้าต่างใหม่รับช่วงต่อ และแสดงข้อความพร้อมคัดลอกวาง |
| `/concept`, `/no-code`, `/no-detail` | `@lead` (`AGENTS.md` §0) | บังคับตอบสั้น `3–5` ข้อภาษาธรรมดา งดโค้ดและรายชื่อไฟล์ที่ไม่ได้แก้ |
| `/more-detail` | `@lead` (`AGENTS.md` §0) | ขยายคำตอบเต็มรูปแบบครบทุกไฟล์ บรรทัด โค้ด และผลคำสั่ง |
| `/refactor-agents` | `@lead` (`workflow-ops`) | ตรวจและปรับปรุงไฟล์ `AGENTS.md` กับ `.agents/` ให้กระชับ ตรงนโยบายพูล 3 โหมด (`gemini-first` / `claude-first` / `gemini-only`) และผ่านเกณฑ์ |

### C. การเรียกบทบาททีม AI (`@role`) และตารางโมเดล Swarm (`5` บทบาท, เลือกพูลได้ `3` โหมด)

| บทบาท | ระดับ Effort (ดึงโมเดลจริงผ่าน `swarm action:"models"`) | โมเดล Tier 1 | แก้ไฟล์ได้ไหม? | สิทธิ์คำสั่ง (สาย Coding) | เหมาะกับงานแบบใด |
|---|---|---|---|---|---|
| **Tier 0 (แชตหลัก)** | ใช้โมเดลจากเมนูบนหน้าจอแอป *(ค่าเริ่มต้น `High`; งานวิเคราะห์หนักสลับ `Extra High`)* | — | หัวหน้างาน | — | แก้ `1–2` บรรทัด, อ่าน `<= 3` ไฟล์, ถามตอบ `/concept` |
| **`@lead`** | `highest` / `xhigh` *(ตามพูลที่เปิดใช้)* | `pro` | ได้ (หัวหน้างาน) | `auto` | พาตั้งค่าเริ่มต้น, จัดเส้นทางงาน, แสดงเมนูคลิก `/approve`, และสรุปงาน |
| **`@planner`** | `high` *(งานซับซ้อนขยับเป็น `xhigh`)* | `pro` | พิมพ์เขียวเท่านั้น | `off` | วางกลยุทธ์, ออกแบบเวิร์กโฟลว์, แตกเช็กลิสต์ Input/Output, แนะ `/grill-me` (แตกโจทย์) หรือ `/plan` (มีแผนคร่าวๆ แล้ว) |
| **`@builder`** | `medium` *(ระบบหลัก → `high`)* | `flash` | ได้ (เฉพาะที่อนุมัติ) | `auto` | สำรองไฟล์และสร้างโค้ด, เรนเดอร์สื่อ (`FFmpeg`/`Remotion`/Python) หรือรายงานคำนวณด้วย Python + `/simplify` |
| **`@verifier`** | `medium` *(ออดิทลึก / RCA → `high`)* | `flash` | **ไม่ได้ (อ่านอย่างเดียว)** | `sandbox` | รันเทสต์จริง, ตรวจสื่อ/คีย์เฟรมด้วย `ffprobe`, หรือทวนตัวเลขด้วย Python โดยไม่แอบแก้ไฟล์ |
| **`@researcher`** | `low` *(งานค้นข้ามโมดูล → `medium`)* | `flash_lite` | **ไม่ได้ (อ่านอย่างเดียว)** | `off` | ค้นหาไฟล์, เทรนด์, ข้อมูลดิบ และเอกสารอย่างรวดเร็วประหยัดโควตา |

*(การเลือกโมเดลแบบไดนามิก: **ห้าม** Hardcode ชื่อ Model ID — ให้เรียกดูโมเดลที่มีจริงผ่าน **`swarm action:"models"`** แล้วเลือก Effort Tier สูงสุดที่ตรงกับบทบาทในพูลที่ใช้งานตาม `agents-and-handoff.md` §5; โหมดพูล Tier 2 Swarm ตั้งค่าผ่าน `--swarm-pool`: **`gemini-first`** [ค่าเริ่มต้น: ใช้ `Gemini Models` → `Claude Models`], **`claude-first`** [ใช้ `Claude Models` → `Gemini Models`], หรือ **`gemini-only`** [**ไม่ใช้ Claude models** — ใช้เฉพาะ `Gemini Models` เท่านั้น]; หยุดเพิ่ม Worker เมื่อพูลสำรอง/พูลเดี่ยวเหลือ `< 20%`)*

#### การเลือกโมเดลแชตหลัก (ระดับ `Neon` ขึ้นไป) และสูตร `Neon -> /handoff -> Helium`
- **ทำไมหน้าต่างแชตหลักควรเลือกระดับ `Neon` ขึ้นไป:** เวิร์กโฟลว์นี้ใช้กติกาหลายขั้นตอนที่เข้มงวด (ตรวจ Conflict, อธิบายแผนก่อนรอ `/approve`, และแนบเมนูคลิก `ask_question` อย่างสม่ำเสมอ) โมเดลระดับ **`Neon` ขึ้นไป** *(เช่น **`Gemini Neon (High / Extra High)`**, **`Orchestrator (Neon)`**, หรือ **`Gemini Carbon`**)* ถูกออกแบบมาสำหรับการทำตามคำสั่งหลายชั้น จึงคุมด่าน `/approve` และเรียก `ask_question` ได้เสถียรกว่ามาก ในทางกลับกัน **`Gemini Helium`** ถูกปรับแต่งมาเพื่อความเร็วและลดจำนวน Token (เหมาะกับบทบาทผู้ลงมือทำ) จึงมีแนวโน้มข้ามจังหวะหยุดถามหรือลืมแนบเมนู `ask_question` ได้บ่อยกว่าเมื่อใช้เป็นแชตหลักคุมแผน
- **ขั้นตอนแนะนำ — วางแผนบน `Neon+` แล้ว `/handoff` ให้ `Helium` ลงมือทำจริง:**
  1. **เริ่มแชตบนระดับ `Neon` ขึ้นไป (วางแผนและอนุมัติ):** เลือก `Gemini Neon (High / Extra High)`, `Orchestrator (Neon)` หรือ `Gemini Carbon` ในหน้าต่างแชตหลักเพื่อทำ Setup Wizard, แตกโจทย์ (`/grill-me`), ออกแบบพิมพ์เขียว (`/plan` หรือ `/design`), ตรวจจุดขัดแย้ง และคลิก **`/approve`** ยืนยันรายการไฟล์เป้าหมายพร้อมเกณฑ์ยอมรับผ่านเมนู `ask_question` ให้ครบถ้วน
  2. **รัน `/handoff` หลังแผนชัดเจนและอนุมัติแล้ว:** สั่ง `/handoff` (หรือ `python .agents/scripts/workflow_ops.py handoff --objective "<ชื่องาน/แผนที่อนุมัติ>" --conversation-id "<id>"`) เพื่อบันทึกพิมพ์เขียว รายการไฟล์ที่อนุญาต เกณฑ์ยอมรับ และ Starter Prompt พร้อมวางลงใน `.agents/ck/HANDOFF.md` และ `artifacts/handoffs/`
  3. **เปิดหน้าต่างแชตใหม่แล้วสลับเป็นระดับ `Helium` (ลงมือทำไวและประหยัดโควตา):** สลับโมเดลบนเมนูหน้าจอแอปของแชตใหม่เป็น **`Gemini Helium (High / Medium)`** ด้วยตนเอง *(โปร่งใสตามจริง: AI ไม่สามารถเปลี่ยนโมเดลหน้าต่างแชตหลักแทนผู้ใช้ได้)* แล้ววาง Starter Prompt — ฮุค `SessionStart` จะโหลด `.agents/ck/HANDOFF.md` อัตโนมัติ ทำให้ `Helium` ลงมือแก้ไข รันบิลด์ และรันเทสต์ตามแผนได้รวดเร็ว *(ควรระบุชัดในข้อความส่งต่อว่าแผนผ่าน `/approve` แล้วเพื่อไม่ให้วนวางแผนซ้ำ)*
  4. **เกราะความปลอดภัยระดับโค้ดยังทำงานครบ `100%` บน `Helium`:** แม้รันบน `Helium` ฮุค Python ยังคงบังคับทำ Pre-Action Backup, บล็อกคำสั่ง Git ทำลายล้าง, บล็อกการลบ `artifacts/`/`Ref/`, และให้ `verify_workflow.py` ตรวจทุกครั้ง
  5. **สลับหรือ `/handoff` กลับไประดับ `Neon+` เมื่อจำเป็น:** หากระหว่างทำเจอปัญหาซ้ำ ($N \ge 2$), ต้องปรับสถาปัตยกรรม/สัญญาโค้ด, หรือเข้าสู่ช่วงปิดงานใหญ่ที่ต้องใช้ **`2-Step Sibling Re-check`** (`ask_question`) ให้สลับหรือ `/handoff` กลับไประดับ `Neon` ขึ้นไปเพื่อคุมคุณภาพและออดิทได้แม่นยำที่สุด

### D. คำสั่ง Python ช่วยงานที่ติดมากับชุดนี้
*(รันจากโฟลเดอร์หลักของโปรเจกต์; บน Mac/Linux ที่ไม่มี `python` ให้ใช้ `python3`)*

| คำสั่ง | หน้าที่แบบเข้าใจง่าย |
|---|---|
| `python .agents/scripts/workflow_ops.py scan-project [--apply] [--profile <id>] [--exclude <dir>] [--json]` | สแกนโปรเจกต์เดิมเพื่อวิเคราะห์สายงาน ระดับความมั่นใจและสัญญาณ Tech Stack โครงสร้างโฟลเดอร์ คำสั่งรันจริง และ **Environment Preflight** รองรับ `--profile` และ `--exclude` ซ้ำได้ (ใส่ `--apply` เพื่อเติม Placeholder อัตโนมัติพร้อมสำรองไฟล์ก่อน) |
| `python .agents/scripts/workflow_ops.py preflight [--profile <id>] [--python <path>] [--json]` | รัน **Environment Preflight** แบบอ่านอย่างเดียวแยกต่างหากเพื่อตรวจเครื่องมือและไลบรารีที่พร้อม/แนะนำตามสายงาน (ตรวจ `.venv`/`venv` อัตโนมัติ, แยกตาม Stack สำหรับ Coding, ตรวจ env var แบบ boolean เท่านั้น) |
| `python .agents/scripts/workflow_ops.py setup --lang "<Lang>" --profile <coding\|visual-video\|docs-data\|all-in-one> --save-diff <on\|off> --auto-preset <minimal\|balanced\|full> [--amber-policy ask\|force_ask\|off] [--protect-dir <dir>] [--dry-run]` | ตั้งค่าเริ่มต้นครบจบในคำสั่งเดียว (รักษา `placeholder_values` เดิมเมื่อสลับสายงาน; `context.json` เก่าที่ยังไม่มี `auto_features` จะใช้ค่าเริ่มต้นแบบ `balanced`): ภาษา, สายงาน 4 แบบ, นโยบายเตือน Tier Amber (`--amber-policy`), โฟลเดอร์คุ้มครอง (`--protect-dir` ซ้ำได้), เปิด/ปิด `.diff`, ระบบ Auto และพรีวิวด้วย `--dry-run` (เพิ่ม `--swarm-pool` และ `--swarm-trigger` เฉพาะเมื่อเปิด `auto_swarm`) |
| `python .agents/scripts/workflow_ops.py set-language --lang "<Language>"` | เปลี่ยนภาษาคุยและ `artifacts/` แยกเดี่ยว (สำรองไฟล์ให้อัตโนมัติ) |
| `python .agents/scripts/workflow_ops.py check-placeholders [--guide] [--active-only] [--profile <id>] [--json]` | แสดงรายการช่องว่าง `{{PLACEHOLDER}}` ที่ยังไม่ได้เติมพร้อมไฟล์และเลขบรรทัด (`--guide` เพิ่มคำอธิบายและตัวอย่างที่ตรงตามสายงาน; `--active-only` ตัดรายการเสริม MCP/Hook และช่องเฉพาะสายโค้ดที่ไม่จำเป็นในสาย `visual-video`/`docs-data` ออก) |
| `python .agents/scripts/workflow_ops.py check-placeholders --fail-on-found` | สแกนช่องว่างพร้อมคืน `Exit 1` หากยังเติมไม่ครบ |
| `python .agents/scripts/workflow_ops.py set-placeholders --set KEY=VALUE [...] [--dismiss-upgrade-notice]` | เติมค่า `{{PLACEHOLDER}}` ข้ามไฟล์อย่างปลอดภัยพร้อม Pre-Action Backup และจำค่าไว้สำหรับอัปเกรดรอบถัดไป (หรือใช้ `--dismiss-upgrade-notice` เพื่อปิดแจ้งเตือนหลังอัปเกรด) |
| `python .agents/scripts/workflow_ops.py backup --topic "<slug>" <files...>` | สำรองไฟล์ก่อนแก้ลง `backup/` พร้อมรหัสตรวจสอบ `SHA-256` (ลบไฟล์สำรองเก่าเกิน `30` วันอัตโนมัติ) |
| `python .agents/scripts/workflow_ops.py diff --output "artifacts/diffs/YYYY-MM-DD/<slug>.diff"` | สร้างไฟล์ `.diff` เทียบก่อนแก้–หลังแก้และลงสารบัญ `artifacts/diffs/README.md` อัตโนมัติ (ข้ามอัตโนมัติหากปิด `save_diff=false`; ใส่ `--force` เพื่อบังคับสร้าง) |
| `python .agents/scripts/workflow_ops.py rollback --backup "<dir>" [--apply]` | แสดงตัวอย่าง (`dry-run`) หรือใส่ `--apply` เพื่อย้อนไฟล์กลับพร้อมตรวจ `SHA-256` และลบไฟล์ใหม่ที่บันทึกเป็น `absent` |
| `python .agents/scripts/workflow_ops.py prune --keep-days 30 [--apply]` | แสดงตัวอย่าง (`dry-run`) หรือใส่ `--apply` เพื่อลบ `backup/` ที่เก่าเกิน `30` วัน (**ไม่แตะ `artifacts/` หรือ `Ref/`**) |
| `python .agents/scripts/workflow_ops.py inspect --mode quick [--test-filter "<pat>"] [--domain-check] [--audit-diff]` | รันด่านตรวจสุขภาพรวม (`quick` โหมดเร็ว `< 15s` / `full` เทสต์ครบ 100% / `tools-only`, รองรับ `--test-filter`, `--timeout 240`s, `--domain-check`, `--audit-diff` / `--audit-diff-base <ref\|backup>`, `--tool`, `--fail-fast`, `--json`, `--report`) |
| `python .agents/scripts/workflow_ops.py stats [--conversation-id "<id>"] [--json]` | สรุป Telemetry เชิงปริมาณ (งานค้าง, บั๊กค้าง/เกิน 7 วันแยกความรุนแรง, Confession, ADR, Backup, ตัวชี้วัดการเรียนรู้ `recall_hits`/`useful_rate`/`recurrence_rate`, `guardrail_blocks`, Alert ค้าง และบริบท) |
| `python .agents/scripts/workflow_ops.py learn <record-error\|record-correction\|recall [--record-telemetry]\|mine\|list\|promote\|dismiss\|verify-outcome\|profile\|prune> ...` | ระบบเรียนรู้เชิงวิวัฒนาการและการค้นคืนความรู้ (`v1.2.0` รองรับ `v1.1.0` เดิม 100%): ตัดค่าผันแปรก่อนสร้างลายนิ้วมือ, บันทึกทางตัน `failed_approaches`, ค้นคืนออฟไลน์ 4 แหล่งด้วย `learn recall` (อ่านอย่างเดียวโดยค่าเริ่มต้น; ใส่ `--record-telemetry` เมื่อต้องการบันทึกสถิติ), ขยาย `learn mine` และตัวกรอง Zero-Secrets (ห้ามแก้กฎเองก่อน `/approve`) |
| `python .agents/scripts/workflow_ops.py bug <add\|list\|update\|close\|summary> ...` | คลังบั๊กเชิงโครงสร้าง (`.agents/ck/bugs.json` ซิงค์ `artifacts/bug-reports/README.md` อัตโนมัติ): บังคับ `--root-cause` + `--verify-cmd` ก่อนปิดบั๊ก `Critical`/`Major` และรองรับ `--record-learning` สำหรับ `/bug-hunt` 6 ขั้นตอน |
| `python .agents/scripts/workflow_ops.py check-command "<cmd>" [--fail-on red\|amber] [--json]` | เครื่องยนต์เตือนความเสี่ยงคำสั่ง 3 ระดับ (`Red` = `PreToolUse` `deny`, `Amber` = `PreToolUse` บังคับยืนยัน `ask`/`force_ask` ปรับได้ผ่าน `setup --amber-policy`, `Green` = `allow`) แสดงคำแนะนำเข้าใจง่าย 4 ส่วน *(ทำอะไร / เสี่ยงอะไร / Dry-Run / Rollback)* |
| `python .agents/scripts/workflow_ops.py check-swarm --files <f...> [--streams N] [--quota N] [--json]` | ประเมินเกณฑ์ Tier 2 Auto-Swarm (`auto_swarm`, `swarm_criteria`, `swarm_pool`) และแนะนำให้เปิดอ่าน `.agents/skills/auto-swarm/SKILL.md` ก่อนเรียก `swarm` |
| `python .agents/scripts/workflow_ops.py audit-diff [--base <ref\|backup>] [--diff-file <path>] [--json]` | ด่านตรวจ Anti-Quick-Fix Diff Gate: สแกนบรรทัดที่เพิ่ม/แก้ไขเพื่อดักจับการแก้แบบขอไปที 5 รูปแบบ (กลืน Error, ข้าม/ลด assertion เทสต์, ปิด linter ไร้เหตุผล, ทิ้ง `HACK`/`WORKAROUND`/`FIXME`, แก้ค่าคาดหวังในเทสต์) |
| `python .agents/scripts/workflow_ops.py suggest-tools --task "<งาน>" [--profile <id>] [--check-env] [--json]` | ระบบแนะนำและตรวจความพร้อมเครื่องมือ 4 ชั้น: (1) Workflow CLI + สคริปต์เดิมใน `artifacts/tools/` (Reuse-First), (2) คำสั่ง/ซับเอเจนต์ของ Antigravity, (3) ตรวจความพร้อม Stack จริงในเครื่องพร้อมวิธีติดตั้งปลอดภัยและทางเลือกทดแทน, (4) แนะแนว Marketplace Plugins / MCP |
| `python .agents/scripts/workflow_ops.py adr --title "<t>" --context "<c>" --decision "<d>"` | บันทึกการตัดสินใจเชิงสถาปัตยกรรม (ADR) ลง `artifacts/project-memory/` และอัปเดตสารบัญ `artifacts/project-memory/README.md` อัตโนมัติ |
| `python .agents/scripts/workflow_ops.py log-turn --title "<t>" --summary "<s>" [--criteria ...]` | บันทึกประวัติประจำวัน (รองรับ `--criteria` แบบมีโครงสร้าง พร้อมแจ้ง `[ADR Reminder]` เมื่อมีการเปลี่ยนแปลงใหญ่หรือแก้ไขไฟล์งาน `>= 3` ไฟล์) และอัปเดตจุดเซฟ 15 ก้าว |
| `python .agents/scripts/workflow_ops.py context-usage [--conversation-id "<id>"] [--json]` | ตรวจแถบ Context Memory Usage 4 ระดับสี (`450K/45%` → `60%` → `80%`) จาก `transcript.jsonl` |
| `python .agents/scripts/workflow_ops.py install-context-plugin` | ติดตั้งปลั๊กอินแผงข้างกราฟวงกลม Context & Quota (`~/.gemini/config/plugins/context-meter/`) |
| `python .agents/scripts/workflow_ops.py task <add\|update\|list\|done\|archive> ...` | วางแผนและติดตามงานค้าง (`--priority P0–P3`, `--depends-on`, `--owner`, `--blueprint`, `--sort priority`, `archive`) ลง `.agents/ck/tasks.json` (เชื่อมเข้า `SessionStart`, `HANDOFF.md` และ `CONTEXT.md` อัตโนมัติ) |
| `python .agents/scripts/workflow_ops.py version [--json]` | แสดงชื่อและเวอร์ชันมาตรฐานของเวิร์กโฟลว์จาก `.agents/version.json` |
| `python .agents/scripts/workflow_ops.py handoff --objective "<obj>"` | สร้างชุดส่งมอบงานข้ามหน้าต่างแชต (`.agents/ck/HANDOFF.md` + `artifacts/handoffs/`) |
| `python .agents/scripts/verify_workflow.py` | ตรวจสุขภาพไฟล์กฎ, เอเจนต์, สกิล, ความตรงกันของโปรไฟล์ทั้ง 4 ตัว (Profile Parity Gate), ฮุค, เวอร์ชัน, ลิงก์, รหัสอักษร, คำเตือนความรู้ล้าสมัย และคำเตือน ADR Drift (`Exit 0` = ปกติ) |
| `python .agents/scripts/verify_workflow.py --root "<path>"` | รันตรวจสุขภาพให้โฟลเดอร์โปรเจกต์อื่น |
| `python -m unittest discover -s .agents/scripts -p "test_*.py" -v` | รันชุดทดสอบตัวเองในโฟลเดอร์ชั่วคราว (ไม่แตะไฟล์งานจริง) |
| `python .agents/scripts/workflow_hooks.py <session-start\|pre-tool\|post-tool\|pre-invocation\|post-invocation\|stop>` | ตัวรันฮุคอัตโนมัติที่ `.agents/hooks.json` เรียกใช้ |

### E. คำสั่งเฉพาะโปรเจกต์ที่ต้องเติมใน `AGENTS.md`

| Placeholder | สิ่งที่ต้องเติม |
|---|---|
| `{{INSTALL_COMMAND}}` | คำสั่งติดตั้งแพ็กเกจ (เช่น `pip install -r requirements.txt`, `npm ci`) |
| `{{RUN_COMMAND}}` | คำสั่งเปิดรันแอปในเครื่อง (เช่น `npm run dev`, `python main.py`) |
| `{{BUILD_COMMAND}}` | คำสั่ง Build/Compile (เช่น `npm run build` หรือใส่ `N/A` ถ้าไม่มี) |
| `{{TEST_COMMAND}}` | คำสั่งรันชุดทดสอบหลัก (เช่น `python -m unittest discover -s tests`, `npm test`) |
| `{{LINT_COMMAND}}` | คำสั่งตรวจคุณภาพโค้ด (เช่น `ruff check .`, `npm run lint`) |

---

## 4. ตัวอย่างการใช้งานจริงตั้งแต่เปิดแชตจนจบงาน

1. **เปิดแชต (เลือกโมเดล `Neon+`, ตั้งค่าภาษาครั้งแรก & โหลดความจำอัตโนมัติ):**
   - *เคล็ดลับเลือกโมเดล:* เลือกโมเดลแชตหลักระดับ **`Neon` ขึ้นไป** (`Gemini Neon`, `Orchestrator (Neon)` หรือ `Gemini Carbon`) เพื่อให้ด่าน `/approve` และเมนู `ask_question` ทำงานแม่นยำ *(เมื่อวางแผนและอนุมัติเสร็จแล้ว สามารถ `/handoff` ไปยังแชตใหม่บน `Helium` เพื่อลงมือทำได้ไวและประหยัดโควตา — ดูรายละเอียดหัวข้อ 3.C)*
   - *เปิดใช้ครั้งแรก:* `SessionStart` ตรวจพบว่ายังไม่ได้เลือกภาษา แล้วเปิดเมนูคลิกให้คุณเลือกทันที เมื่อคลิกเลือก AI จะบันทึกให้ครบทุกไฟล์อัตโนมัติ
   - *รอบต่อๆ ไป:* `SessionStart` โหลดจุดเซฟล่าสุด (หรือ `.agents/ck/HANDOFF.md` ถ้าย้ายมาจากแชตก่อนหน้า) และแจ้งเตือนหากมีบั๊กค้างเกิน `3` วัน (`3–7d` และ `>7d OVERDUE`)
2. **เริ่มวางแผนหรือสั่งงาน:** เมื่อติดตั้งและตั้งค่าเริ่มต้นเสร็จ ให้พิมพ์ **`/plan`** เพื่อเริ่มวางแผนโปรเจกต์ หรือ **`/grill-me`** เพื่อซักถามเก็บความต้องการทีละขั้น (หรือถามคำถามทั่วไปเพื่อรับคำตอบ `3–5` ข้อ / พิมพ์ `/vibe <สิ่งที่อยากทำ>`) ไม่ว่าคุณจะพิมพ์ภาษาใด คำตอบและ `artifacts/` จะคงภาษาที่เลือกไว้ตอนแรกเสมอ เว้นแต่จะขอเปลี่ยนภาษาและยืนยันว่าจะให้บันทึกถาวรลง `AGENTS.md` หรือไม่
3. **ดูแผนและคลิกอนุมัติ:** `@lead` เช็กไฟล์จริง หาจุดขัดแย้ง สรุปแผนและเกณฑ์ตรวจรับด้วยภาษาเข้าใจง่าย แล้วเปิดเมนูคลิก **อนุมัติ / ยกเลิก** (หรือ **Option A / Option B**)
4. **สำรองและลงมือทำ:** หลังคุณคลิกอนุมัติ `@builder` สำรองไฟล์ก่อน แล้วลงมือแก้แบบกระชับ ย้ายโน้ตที่ไม่จำเป็นออกจากโค้ดไปเก็บใน `artifacts/comments/` และตรวจไวยากรณ์เบื้องต้น
5. **ทดสอบและตรวจรับจริง:** `@verifier` รันเทสต์จริงและตรวจ Diff แบบอ่านอย่างเดียว หากเจอบั๊กเล็กในขอบเขตเดิม `@lead` สั่งแก้ต่อได้ทันที (และหยุดเมื่อพลาดครบ `3` รอบ)
6. **สรุปงานและดูแลแชตยาว:** `@lead` สรุป `3` ส่วน *(สิ่งที่เกิดขึ้น, สิ่งที่แก้ไข, สิ่งที่ต้องทำต่อ)* พร้อมลิงก์ไฟล์และ `.diff` และเมื่อแถบ Context Meter แบบ 4 ระดับตาม Token แตะ **`>= 450K / 45%` เหลือง** → **`60%` ส้ม** → **`80%` แดง** เมนูคลิกจะเด้งให้เลือกระหว่าง **`/handoff`** (ย้ายหน้าต่างใหม่) หรือคำสั่งระบบ **`/compact`** (พิมพ์ `/compact` ในช่องแชตแล้วกดปุ่ม `Enter` เพื่อย่อประวัติในหน้าต่างเดิม)

---

## 5. คู่มือเริ่มต้นสำหรับโปรเจกต์ใหม่: ต้องมีอะไร • ต้องเตรียมอะไร • ต้องทำอะไร

### 5.1 สิ่งที่โปรเจกต์ใหม่ "ต้องมี" (Prerequisites)

| สิ่งที่ต้องมี | ความจำเป็น | รายละเอียดแบบเข้าใจง่าย |
|---|---|---|
| **1. แอป Antigravity** | **จำเป็น** | Antigravity 2.0, Antigravity IDE หรือ CLI (`agy`) ที่รองรับ `AGENTS.md` และ `.agents/` *(แนะนำเลือกโมเดลแชตหลักระดับ **`Neon` ขึ้นไป** เพื่อความแม่นยำของด่าน `/approve` และเมนู `ask_question` และสามารถ `/handoff` แผนที่อนุมัติแล้วไปลงมือทำบน `Helium` ได้ — ดูหัวข้อ 3.C)* |
| **2. Python 3.10+** | **จำเป็น** | Python 3.10 ขึ้นไป (`python` บน Windows; `python3` บน Mac/Linux) **ไม่ต้องลงไลบรารีเสริมใดๆ** |
| **3. โฟลเดอร์โปรเจกต์ชัดเจน** | **จำเป็น** | โฟลเดอร์หลักที่แยกโค้ด (`{{SRC_DIR}}`) และชุดทดสอบ (`{{TEST_DIR}}`) ออกจาก `.agents/`, `artifacts/`, และ `backup/` |
| **4. คำสั่งรันเทสต์ / ตรวจโค้ด** | **แนะนำอย่างยิ่ง** | คำสั่งรันเทสต์หรือ Linter อย่างน้อย 1 คำสั่ง เพื่อให้ `@verifier` ยืนยันผลได้จริง |
| **5. Git + `.gitignore`** | **มีจะดีมาก (ไม่บังคับ)** | ช่วยเก็บประวัติโค้ด แต่ถ้าไม่มี Git ระบบ Backup และ `.diff` ก็ทำงานแทนได้; ควรเพิ่ม `backup/`, `.agents/ck/last_alert.log`, และ `.env` ลง `.gitignore` (ไฟล์ชั่วคราวใช้โฟลเดอร์ `scratch/` ประจำแชตของ Antigravity ไม่เขียนลง `artifacts/scratch/`) |

### 5.2 สิ่งที่โปรเจกต์ใหม่ "ต้องเตรียม" (Checklist ครบทั้ง `30` Placeholders)

เตรียมข้อมูล 6 หมวดด้านล่างให้พร้อม ทุกรายการตรงกับ **`{{PLACEHOLDERS}}` ทั้ง `30` ตัว** ที่คำสั่ง `workflow_ops.py check-placeholders` ตรวจสอบได้จริง:

#### หมวด 1 — ตัวตนโปรเจกต์และภาษา (`3` ตัว)
| Placeholder | สิ่งที่ต้องเตรียม | ตัวอย่าง | ไฟล์หลักที่ใช้ |
|---|---|---|---|
| `{{PROJECT_NAME}}` | ชื่อโปรเจกต์ | `Acme Billing API` | `AGENTS.md`, `rules.md`, `lead.md`, `verifier.md`, `project-tasks`, `context.json`, templates |
| `{{PROJECT_OBJECTIVE}}` | เป้าหมายหลักของโปรเจกต์ 1–2 ประโยค | `Build a reliable invoice API that never double-charges` | `AGENTS.md`, `project-tasks`, `project_fanout.py` |
| `{{CHAT_AND_ARTIFACTS_LANGUAGE}}` | ภาษาที่ใช้คุยและบันทึกเอกสาร *(เลือกผ่านเมนูตอนเปิดครั้งแรกหรือคำสั่ง `set-language` ได้)* | `Thai` หรือ `English` | `AGENTS.md`, `lead.md`, `agents-and-handoff.md`, `coding-and-safety.md`, `workflow-ops`, `artifacts/README.md` |

#### หมวด 2 — เทคโนโลยี โฟลเดอร์หลัก และไฟล์สำคัญ (`6` ตัว)
| Placeholder | สิ่งที่ต้องเตรียม | ตัวอย่าง | ไฟล์หลักที่ใช้ |
|---|---|---|---|
| `{{TECH_STACK}}` | ภาษา เฟรมเวิร์ก และฐานข้อมูล | `Python 3.12, FastAPI, PostgreSQL, React 19` | `AGENTS.md`, `project-tasks` |
| `{{SRC_DIR}}` | โฟลเดอร์ซอร์สโค้ดหลัก *(เติมใน `workflow_hooks.py` แล้วระบบจะเปิดเกราะบังคับ Backup ให้ทันที)* | `src/` | `AGENTS.md`, `project-tasks`, `workflow_hooks.py` |
| `{{TEST_DIR}}` | โฟลเดอร์ชุดทดสอบ | `tests/` | `AGENTS.md`, `project-tasks`, `verify-and-debug` |
| `{{PROTECTED_PATHS}}` | โฟลเดอร์/ไฟล์ที่ต้อง Backup และขอ `/approve` ก่อนแก้ | `src/, config/, AGENTS.md, .agents/` | `AGENTS.md`, `coding-and-safety.md` |
| `{{HIGH_BLAST_RADIUS_MODULES}}` | ไฟล์หัวใจสำคัญที่แก้แล้วกระทบทั้งระบบ | `src/config.py, src/auth/jwt.py, src/db/schema.sql` | `coding-and-safety.md`, `project-tasks` |
| `{{NAMING_CONVENTIONS}}` | รูปแบบการตั้งชื่อไฟล์และโค้ด | `Python snake_case/PascalCase; TS camelCase/PascalCase` | `AGENTS.md` |

#### หมวด 3 — คำสั่งรัน บิลด์ เทสต์ และตรวจโค้ด (`5` ตัว)
| Placeholder | สิ่งที่ต้องเตรียม | ตัวอย่าง | ไฟล์หลักที่ใช้ |
|---|---|---|---|
| `{{INSTALL_COMMAND}}` | คำสั่งติดตั้งแพ็กเกจ | `pip install -r requirements.txt` หรือ `npm ci` | `AGENTS.md`, `project-tasks` |
| `{{RUN_COMMAND}}` | คำสั่งเปิดรันแอปในเครื่อง | `uvicorn src.main:app --reload` หรือ `npm run dev` | `AGENTS.md`, `project-tasks` |
| `{{BUILD_COMMAND}}` | คำสั่ง Build (ใส่ `N/A` ถ้าไม่มี) | `npm run build` หรือ `N/A` | `AGENTS.md`, `builder.md`, `project-tasks` |
| `{{TEST_COMMAND}}` | คำสั่งรันชุดทดสอบหลัก | `python -m unittest discover -s tests` หรือ `npm test` | `AGENTS.md`, `verifier.md`, `project-tasks`, `verify-and-debug` |
| `{{LINT_COMMAND}}` | คำสั่งตรวจคุณภาพโค้ด | `ruff check .` หรือ `npm run lint` | `AGENTS.md`, `builder.md`, `verifier.md`, `project-tasks`, `verify-and-debug` |

#### หมวด 4 — งานหลักและเกณฑ์ตรวจผ่าน (`9` ตัว)
| กลุ่ม Placeholder | สิ่งที่ต้องเตรียม | ตัวอย่าง | ไฟล์หลักที่ใช้ |
|---|---|---|---|
| `{{TASK_1_NAME}}`, `{{TASK_1_OBJECTIVE}}`, `{{TASK_1_ACCEPTANCE}}` | งานสำคัญอันดับ 1, เป้าหมาย และวิธีพิสูจน์ว่าผ่าน | `Auth API` / `เพิ่มระบบล็อกอิน` / `เทสต์ 12 ข้อผ่านครบ + ปฏิเสธโทเคนปลอม` | `AGENTS.md`, `project-tasks` |
| `{{TASK_2_NAME}}`, `{{TASK_2_OBJECTIVE}}`, `{{TASK_2_ACCEPTANCE}}` | งานสำคัญอันดับ 2, เป้าหมาย และวิธีพิสูจน์ว่าผ่าน | `Billing Webhook` / `ส่งซ้ำปลอดภัย` / `คำขอซ้ำไม่หักเงินเบิ้ล` | `AGENTS.md`, `project-tasks` |
| `{{TASK_3_NAME}}`, `{{TASK_3_OBJECTIVE}}`, `{{TASK_3_ACCEPTANCE}}` | งานสำคัญอันดับ 3, เป้าหมาย และวิธีพิสูจน์ว่าผ่าน | `Logging` / `เก็บ Log อ่านง่าย` / `รันทดสอบไม่มีแครช` | `AGENTS.md`, `project-tasks` |

#### หมวด 5 — ข้อห้ามเฉพาะโปรเจกต์และคำสั่งที่ต้องบล็อก (`3` ตัว)
| Placeholder | สิ่งที่ต้องเตรียม | ตัวอย่าง | ไฟล์หลักที่ใช้ |
|---|---|---|---|
| `{{DOMAIN_CONSTRAINTS}}` | ข้อห้ามสำคัญของธุรกิจหรือระบบ | `ห้ามยิงคำขอไประบบตัดเงินจริงตอนทดสอบ` | `AGENTS.md`, `coding-and-safety.md`, `project-tasks` |
| `{{NEVER_CUT_LIST}}` | ระบบป้องกันที่ห้ามลบหรือลดความเข้มงวด | `Input validation, Auth checks, DB transaction guards, Existing tests` | `AGENTS.md`, `coding-and-safety.md`, `verifier.md`, `project-tasks`, `verify-and-debug` |
| `{{FORBIDDEN_COMMAND_REGEX}}` | รูปแบบคำสั่งอันตรายให้ฮุคบล็อก (ใส่ `""` ถ้าไม่ใช้) | `\brm\s+-rf\s+/` | `.agents/scripts/workflow_hooks.py` |

#### หมวด 6 — เทมเพลตเสริม (กรอกเฉพาะเมื่อต้องการใช้ — `4` ตัว)
| Placeholder | สิ่งที่ต้องเตรียม | ตัวอย่าง | ไฟล์หลักที่ใช้ |
|---|---|---|---|
| `{{WORKFLOW_TARGET_GLOB}}` | รูปแบบไฟล์เริ่มต้นสำหรับสคริปต์ตรวจขนาน `run_workflow` | `src/**/*.py` | `.agents/workflows/project_fanout.py` |
| `{{MCP_SERVER_NAME}}`, `{{MCP_STDIO_COMMAND}}`, `{{MCP_HTTP_URL}}` | ชื่อและที่อยู่เซิร์ฟเวอร์ MCP (กรอกเมื่อเปิดใช้ MCP) | `db-tools`, `sqlite-mcp-server`, `https://mcp.example.com/mcp` | `.agents/templates/mcp_config.example.json` |

### 5.3 สิ่งที่โปรเจกต์ใหม่ "ต้องทำ" ทีละขั้น

1. **ติดตั้งอัตโนมัติลงโฟลเดอร์โปรเจกต์ของคุณ (ไม่ต้องติดตั้ง Git หรือก๊อปปี้ไฟล์เอง):**
   เปิด **โฟลเดอร์หลักของโปรเจกต์คุณ** ในแอป **Antigravity** แล้วคัดลอกข้อความด้านล่างไปวางในช่องแชต:
   ```text
   ช่วยติดตั้ง Antigravity Agent Workflow ลงในโฟลเดอร์โปรเจกต์นี้โดยรันตัวติดตั้งจาก https://raw.githubusercontent.com/strongerea-ops/Antigravity-Agent-Workflow-with-Auto-Swarm/main/install.py (ห้ามเขียนทับ README.md, LICENSE หรือ .git เดิมของฉัน) เมื่อติดตั้งเสร็จแล้วให้รันตรวจสุขภาพระบบ และช่วยพาฉันเลือกภาษาและกรอกข้อมูลโปรเจกต์ทีละขั้น
   ```
   *(สะดวกใช้ Terminal? รัน `irm https://raw.githubusercontent.com/strongerea-ops/Antigravity-Agent-Workflow-with-Auto-Swarm/main/install.py | python` บน Windows PowerShell หรือ `curl -fsSL https://raw.githubusercontent.com/strongerea-ops/Antigravity-Agent-Workflow-with-Auto-Swarm/main/install.py | python3` บน macOS/Linux ตัวติดตั้งจะคัดลอก `AGENTS.md`, `.agents/`, `artifacts/`, `Ref/`, และ `manual/` โดยไม่ทับ `README.md`/`.git` ของคุณ, เติม `backup/`, `.agents/ck/last_alert.log`, `.agents/ck/*.lock`, `.env` ลง `.gitignore`, ปรับ `python3` ใน `.agents/hooks.json` บน Mac/Linux ให้อัตโนมัติ, และรัน `verify_workflow.py` ให้ทันที)*
   - **อัปเกรดจากเวอร์ชันเก่าอย่างปลอดภัย (`--upgrade`):** รัน `irm https://raw.githubusercontent.com/strongerea-ops/Antigravity-Agent-Workflow-with-Auto-Swarm/main/install.py | python - --upgrade` (Windows PowerShell) หรือ `curl -fsSL https://raw.githubusercontent.com/strongerea-ops/Antigravity-Agent-Workflow-with-Auto-Swarm/main/install.py | python3 - --upgrade` (macOS/Linux) โหมด `--upgrade` จะตรวจความถูกต้องของ ZIP และป้องกัน Symlink ก่อน แล้วสำรองชุดเดิมแบบ `SHA-256` ลง `backup/<เวลา>_workflow_upgrade/` (ใช้ร่วมกับ `workflow_ops.py rollback` ได้ พร้อมย้อนกลับอัตโนมัติหากเกิดข้อผิดพลาดกลางคัน), อัปเดตสคริปต์ กฎ ฮุค เทมเพลต และ `manual/` (ย้าย/ล้างไฟล์คู่มือเก่าที่รากลง Backup อย่างปลอดภัย) โดยคง `.agents/ck/`, `artifacts/`, `Ref/`, `AGENTS.md` เดิมของคุณ *(ซิงค์เฉพาะเลขเวอร์ชัน `vX.Y.Z`)*, `project-tasks/SKILL.md`, กฎ/เอเจนต์/สกิลที่เพิ่มเอง, `alert-stop-gate`, และ `FORBIDDEN_COMMAND_PATTERNS` / `CUSTOM_PROTECTED_PREFIXES` ใน `workflow_hooks.py` พร้อมปรับใช้ภาษา โปรไฟล์ และค่า `placeholder_values` เดิมจาก `.agents/ck/context.json` ให้อัตโนมัติ และหากยังมี `{{PLACEHOLDER}}` ใช้งานจริงค้างอยู่ ระบบจะบันทึก `post_upgrade_placeholders_pending` เพื่อให้ฮุค `SessionStart` เปิดเมนูคลิกแนะนำการกรอกค่าที่จำเป็น (`ask_question`) ทันทีเมื่อเปิดแชต (เลือกได้ทั้ง `scan-project --apply`, กรอกทีละขั้นผ่าน `set-placeholders`, ดูรายการแก้เอง, หรือกดข้าม) *(ใช้ `--force` เฉพาะกรณีต้องการล้างเขียนทับ `AGENTS.md`, `.agents/`, และ `manual/` ใหม่ทั้งหมด)*
2. **ตรวจ Python บนเครื่อง (เฉพาะกรณีติดตั้งเองแบบ Manual):** รัน `python --version` (`3.10+`) บน Mac/Linux ที่มีเฉพาะ `python3` ให้แก้ `python` ใน [.agents/hooks.json](../.agents/hooks.json) เป็น `python3` โดยคง `scripts/workflow_hooks.py` ไว้เหมือนเดิม
3. **ตั้งค่าเริ่มต้น (ภาษา, สายงาน 4 แบบ, ตัวเลือก `.diff` & ระบบ Auto) และเติมช่องว่างที่เหลือ:**
   ```bash
   python .agents/scripts/workflow_ops.py scan-project [--apply]   # สำหรับโปรเจกต์เดิม: สแกนวิเคราะห์และเติมข้อมูลโปรเจกต์อัตโนมัติ
   python .agents/scripts/workflow_ops.py setup --lang "Thai" --profile coding --save-diff on --auto-preset balanced   # เพิ่ม --swarm-pool และ --swarm-trigger เฉพาะเมื่อเปิด auto_swarm
   python .agents/scripts/workflow_ops.py check-placeholders
   ```
   เติมข้อมูลลง [AGENTS.md](../AGENTS.md), `.agents/rules/*.md`, [.agents/skills/project-tasks/SKILL.md](../.agents/skills/project-tasks/SKILL.md), เอเจนต์/สกิล, [.agents/scripts/workflow_hooks.py](../.agents/scripts/workflow_hooks.py), [.agents/ck/context.json](../.agents/ck/context.json), และ [artifacts/README.md](../artifacts/README.md) *(ห้ามลบ `.agents/templates/profiles/` หรือ `.agents/templates/plugins/` เพราะใช้กับ `setup --profile` และ `install-context-plugin`; ช่องว่างเสริมของ MCP อยู่ใน `.agents/templates/mcp_config.example.json` เท่านั้น และถูกข้ามให้อัตโนมัติเมื่อใช้ `check-placeholders --active-only`)*
4. **รันตัวตรวจสุขภาพรวมและชุดทดสอบ (ควรได้ `Exit 0` ทั้งหมด):**
   ```bash
   python .agents/scripts/workflow_ops.py check-placeholders --fail-on-found
   python .agents/scripts/workflow_ops.py inspect --mode quick
   ```
   *(หรือรันแยกด้วย `verify_workflow.py` และ `python -m unittest discover -s .agents/scripts -p "test_*.py" -v` ก็ได้)*
5. **เปิดด่านกันจบงานเมื่อมี Alert (ทางเลือก):** เปลี่ยน `"enabled": false` เป็น `true` ที่ `"alert-stop-gate"` ใน [.agents/hooks.json](../.agents/hooks.json)
6. **ทดลองใช้งานรอบแรก:**
   - เปิดโปรเจกต์ใน Antigravity ยืนยันว่าเริ่มต้นได้เรียบร้อยไม่มี Error
   - เมื่อติดตั้งเสร็จ ให้ใช้ **`/plan`** เพื่อเริ่มวางแผนโปรเจกต์ หรือ **`/grill-me`** เพื่อซักถามเก็บความต้องการทีละขั้น
   - ลองถาม *"อธิบายโครงสร้างของโปรเจกต์นี้ให้เข้าใจง่ายๆ"* เพื่อตรวจการตอบสั้น `3–5` ข้อในภาษาที่เลือกไว้ตอนแรกเสมอ (แม้พิมพ์ถามด้วยภาษาอื่น)
   - ลองสั่งงานเล็ก 1 ชิ้นด้วย `/vibe` → คลิกอนุมัติ → `/finalize` เพื่อเช็กว่าได้ Backup, ผลเทสต์จริง, `.diff` และบันทึกประวัติครบ
7. **ขยายทีมเมื่อโปรเจกต์ใหญ่ขึ้น (เน้นกระชับ ไม่เพิ่มบทบาทซ้ำซ้อน):** เริ่มจากทีมมาตรฐาน `5` บทบาท (`lead`, `researcher`, `planner`, `builder`, `verifier`) ที่ปรับให้ตรงสายงาน (`coding`, `visual-video`, `docs-data`, หรือ `all-in-one`) และค่อยเพิ่มเฉพาะเมื่อจำเป็น:
   - แยก **`@verifier`** เป็น **`@tester`** (`flash` / ระดับ `medium` ใน `swarm_pool` ที่ใช้งานจริงโดยดึงจาก `swarm action:"models"`) และ **`@reviewer`** (`flash` / ระดับ `high` ใน `swarm_pool`, ขยายเป็น `highest` / `xhigh` ในงานระบบหลัก โดยรวมทั้งการตรวจ Diff และหลักฐานเชิงประจักษ์ไว้ที่ `@reviewer` โดยไม่ต้องแยกบทบาทซ้ำซ้อน)
   - เพิ่ม **`@risk-guardian`** (`pro`, อ่านอย่างเดียว + สิทธิ์ยับยั้ง / ระดับ `highest` หรือ `xhigh` ใน `swarm_pool` ที่ใช้งานจริงผ่าน `swarm action:"models"`) สำหรับงานการเงิน ความปลอดภัย หรือความปลอดภัยชีวิต และเพิ่ม **`@formatter`** / **`@docs-specialist`** เฉพาะเมื่อต้องส่งออก/โพสต์ข้อมูลซ้ำๆ เข้าระบบภายนอก (เช่น Notion/Slack/JSON)
   - หลังเพิ่มไฟล์ `.agents/agents/<name>.md` ให้อัปเดตตารางโมเดล Swarm และจำนวนเอเจนต์ใน `.agents/rules/agents-and-handoff.md` / `.agents/rules/rules.md` แล้วรัน `python .agents/scripts/workflow_ops.py inspect --mode quick` (`Exit 0`)

---

## 6. วิธีปรับแต่งเวิร์กโฟลว์: เพิ่ม Agent, กฎ, ข้อห้าม และ Skill (+ แนะนำเปิด Turbo Mode)

### 6.1 ตัวเลือกเสริม: "Turbo Mode" (ขอบเขตและข้อควรระวังด้านความปลอดภัย)

- **ข้อจำกัดที่ควรรู้ก่อนเปิด:** การเปิด **Turbo Mode** ช่วยลดป๊อปอัปขออนุมัติคำสั่งประจำ (เช่น รัน backup, รันเทสต์, ตรวจสุขภาพ) หลังคุณคลิก `/approve` แผนแล้ว แต่อย่างไรก็ตาม **ฮุค `PreToolUse` สำหรับตรวจ Pre-Action Backup คุ้มครองเฉพาะ `edit_file` และ `write_file` เท่านั้น** — ไม่ได้ดักจับการเขียนไฟล์ผ่าน `run_command` (เช่น shell redirection, `sed`, `python -c`) หรือเครื่องมือเขียนไฟล์จาก MCP ภายนอก และการตรวจ regex ใน `run_command` เป็นเพียงเกราะเสริมเชิงรับ (defense-in-depth) ไม่ใช่ security boundary
- **แนวทางที่ปลอดภัย:** แนะนำให้ **ปิด Turbo Mode เป็นค่าเริ่มต้น** ในโปรเจกต์ที่อ่อนไหว และเปิดใช้เฉพาะเมื่อทำงานในโปรเจกต์ที่มี Git หรือมี OS/host sandbox รองรับ โดยคง `.agents/hooks.json` (`PreToolUse`) เปิดไว้และตรวจสอบแผนในเมนู `/approve` ให้ครบทุกครั้ง

### 6.2 วิธีเพิ่ม Agent ใหม่ (`.agents/agents/<name>.md`)

- **วิธีที่ง่ายที่สุด (สั่งผ่านแชต):** พิมพ์บอก Antigravity ได้เลยว่า *"ช่วยเพิ่ม Agent ใหม่ชื่อ `@<name>` สำหรับงาน `<หน้าที่>` ให้ครบสคีมา 10 องค์ประกอบ อัปเดต `AGENTS.md` และรัน `inspect --mode quick`"*
- **เช็กลิสต์เมื่อสร้างเอง (ต้องผ่าน `verify_workflow.py`):**
  1. สร้างไฟล์ `.agents/agents/<name>.md` (`UTF-8` ปลอด BOM, ใช้ Relative Path เท่านั้น) ให้ครบ **`10` องค์ประกอบ**:
     - ส่วนหัว YAML: `name`, `description`, `tools` *(ห้ามว่าง เฉพาะเครื่องมือที่มีจริง และ **ห้าม** ใส่ `swarm` ใน `tools:`)*, `subagent: true`, `mainAgent: true/false`, `model` *(ใช้ได้เฉพาะ `inherit`, `flash_lite`, `flash`, หรือ `pro`)*, `commandExecutionPolicy` *(`auto`, `sandbox`, หรือ `off`)*, และ `skills` *(ระบุเฉพาะชื่อโฟลเดอร์สกิลที่มีอยู่จริง)*
     - ส่วนเนื้อหา Markdown: `# System Prompt` และ `# Review Guidelines`
  2. เพิ่มบทบาทใหม่ลงในดัชนีเอเจนต์ใน [.agents/rules/rules.md](../.agents/rules/rules.md) §2 (อัปเดตตัวเลขจำนวนเอเจนต์ เช่น `5` → `6` Agents) และตารางทีม Swarm ใน [.agents/rules/agents-and-handoff.md](../.agents/rules/agents-and-handoff.md) §5
  3. รัน `python .agents/scripts/workflow_ops.py inspect --mode quick` ยืนยัน `Exit 0`

### 6.3 วิธีเพิ่มกฎใหม่ (Rules)

ยึดหลัก **Progressive Disclosure** (เขียนกฎครั้งเดียวให้ถูกที่ ห้ามก๊อปปี้ข้อความซ้ำหลายไฟล์):
- **กฎสากลที่ต้องใช้ทุกเทิร์น:** เพิ่ม `1` ข้อย่อยสั้นๆ ใน [AGENTS.md](../AGENTS.md) (§2 หรือ §3) โดยคุมขนาด `AGENTS.md` ให้ `<= 10,000` bytes (หรือแยกกฎละเอียดไว้ใน `.agents/rules/*.md` รวมถึง [ai-safety-guardrails.md](../.agents/rules/ai-safety-guardrails.md))
- **กฎรายละเอียดเฉพาะงาน:** เพิ่มในไฟล์ที่ตรงหมวดใต้ `.agents/rules/`:
  - [coding-and-safety.md](../.agents/rules/coding-and-safety.md) — สุขอนามัยโค้ด, ขอบเขตความเสียหาย, Backup/Rollback
  - [commands-and-tools.md](../.agents/rules/commands-and-tools.md) — คำสั่ง CLI, ฮุค, การดูแล `artifacts/` และ `backup/`
  - [agents-and-handoff.md](../.agents/rules/agents-and-handoff.md) — การอนุมัติ, เมนูคลิก, `/handoff`, สคีมาเอเจนต์
- **สร้างหมวดกฎใหม่:** สร้างไฟล์ `.agents/rules/<topic>.md` แล้วเพิ่มแถวลิงก์ใน [.agents/rules/rules.md](../.agents/rules/rules.md)
- รัน `python .agents/scripts/workflow_ops.py inspect --mode quick` (`Exit 0`) เพื่อตรวจ `BOM=False` และลิงก์ไม่เสีย

### 6.4 วิธีเพิ่มข้อห้ามและเกราะป้องกัน (Restrictions — ระดับ Prompt vs ระดับฮุคอัตโนมัติ)

เลือกระดับการบังคับใช้ตามความเสี่ยง:
1. **ข้อห้ามระดับ Prompt (กติกาพฤติกรรม):**
   - เพิ่มข้อห้ามเฉพาะโดเมนหรือรายการห้ามตัดทอนลงใน [AGENTS.md](../AGENTS.md) §2 (`Hard Constraints`), [.agents/rules/coding-and-safety.md](../.agents/rules/coding-and-safety.md), และ [.agents/skills/project-tasks/SKILL.md](../.agents/skills/project-tasks/SKILL.md) §3 (`Domain Constraints` / `Never Cut List`)
2. **ข้อห้ามระดับฮุคอัตโนมัติ (`PreToolUse` — เกราะเสริมเชิงรับสำหรับ `edit_file`/`write_file` และ `run_command`):**
   - **บล็อกคำสั่งเทอร์มินัลอันตรายอัตโนมัติ:** เพิ่มรูปแบบ Regex ลงใน `FORBIDDEN_COMMAND_PATTERNS` ใน [.agents/scripts/workflow_hooks.py](../.agents/scripts/workflow_hooks.py)
   - **บังคับ Pre-Action Backup เพิ่มเติมกับไฟล์/โฟลเดอร์สำคัญ:** เพิ่มพาธสัมพัทธ์ลงใน `CUSTOM_PROTECTED_PREFIXES` ใน [.agents/scripts/workflow_hooks.py](../.agents/scripts/workflow_hooks.py) (หรือส่ง `--protect-dir <dir>` ให้ `workflow_ops.py setup`)
   - **เขียน Unit Test ยืนยัน:** เพิ่มเคสทดสอบใน [.agents/scripts/test_workflow_ops_and_hooks.py](../.agents/scripts/test_workflow_ops_and_hooks.py) ยืนยันว่าคำสั่งต้องห้ามคืนค่า `decision == "deny"` แล้วรัน `python .agents/scripts/workflow_ops.py inspect --mode quick` (`Exit 0`)

### 6.5 วิธีเพิ่ม Skill ใหม่ (`.agents/skills/<skill-name>/SKILL.md`)

1. **ตรวจไม่ให้ซ้ำกับคำสั่งระบบของ Harness ก่อน:** **ห้าม** สร้างสกิลที่ทำหน้าที่ซ้ำกับคำสั่งในตัวของ Antigravity (`/plan`, `/grill-me`, `/compact`, `/learn`, `/boost`, `/teamwork`, `/schedule`, `/automation`)
2. **สร้างไฟล์สกิล:** สร้าง `.agents/skills/<skill-name>/SKILL.md` (`<= 300` บรรทัด, `BOM=False`, ใช้ Relative Path เท่านั้น) พร้อมส่วนหัว YAML:
   ```yaml
   ---
   name: <skill-name>
   description: "คำอธิบายสั้น 1 บรรทัดว่าควรโหลดสกิลนี้เมื่อใด"
   ---
   ```
3. **เชื่อมตัวอ้างอิงให้ครบ 100% (`verify_workflow.py` บังคับตรวจ):**
   - เพิ่ม `<skill-name>` ลงใน `skills:` ของไฟล์ `.agents/agents/*.md` อย่างน้อย 1 ไฟล์ (เพื่อไม่ให้เกิดข้อผิดพลาด Orphan Skill)
   - เพิ่มลิงก์ไปยัง `.agents/skills/<skill-name>/SKILL.md` ใน [.agents/rules/rules.md](../.agents/rules/rules.md) §3 และอัปเดตตัวเลขจำนวนสกิล (เช่น `7` → `8` Skills)
4. **ตรวจความสมบูรณ์:** รัน `python .agents/scripts/workflow_ops.py inspect --mode quick` ยืนยัน `Exit 0`

---

## 7. การทำงานและหน้าที่ของ Agents และ Agent Skills

การเข้าใจความต่างระหว่าง **Agents** (ใครเป็นคนรับผิดชอบงาน) และ **Agent Skills** (คู่มือขั้นตอนการทำงานที่เปิดใช้ตามสถานการณ์) จะช่วยให้คุณสั่งงานได้ตรงจุด ปลอดภัย และประหยัดโควตาความจำแชตมากขึ้นครับ

### 7.1 หน้าที่และวงจรการทำงานร่วมกันของ Agents ทั้ง `5` บทบาท

**Agents** คือบทบาทเฉพาะทางของ AI ที่เก็บไว้ใน `.agents/agents/*.md` โดยแบ่งขอบเขตและสิทธิ์เครื่องมือชัดเจน เพื่อไม่ให้บทบาทใดแอบแก้ไฟล์หรือข้ามขั้นตอนโดยพลการ:

```text
[ผู้ใช้] -> @lead (รับโจทย์ ประเมินความเสี่ยง และขอ /approve)
              ├─> @researcher (ค้นหาข้อมูลแบบอ่านอย่างเดียว — ข้ามได้ถ้ารู้ข้อมูลครบแล้ว)
              ├─> @planner    (วางกลยุทธ์ เช็กลิสต์ และพิมพ์เขียว U-ID — ข้ามได้ในงานเล็กที่ชัดแล้ว)
              ├─> @builder    (สำรองไฟล์ + ลงมือสร้าง/แก้ไข — รับคำสั่งจาก @lead เท่านั้น)
              └─> @verifier   (รันเทสต์ ตรวจ Diff/สื่อ/ตัวเลขแบบอ่านอย่างเดียว -> รายงานกลับ @lead)
```

| Agent | หน้าที่หลัก | วิธีการทำงาน | ขอบเขตและข้อห้ามเด็ดขาด |
|---|---|---|---|
| **👑 `@lead`** | หัวหน้างาน รับโจทย์ และปิดงาน | พาตั้งค่าเริ่มต้น, ประเมินระดับงาน (`Tier 0–2`), ตรวจจุดขัดแย้ง, เปิดเมนูคลิก `/approve`, จ่ายงาน และสรุปปิดงานพร้อมบันทึกประวัติ | เป็นคนเดียวที่สั่ง `@builder` ได้; อธิบายก่อนและรอการอนุมัติ (ห้ามทำก่อนค่อยถามทีหลัง), แนบ `ask_question` ต่อท้ายคำอธิบายเสมอเมื่อเสนอทางเลือก และแนะนำให้พับหน้าต่างป๊อปอัปหากข้อความอ่านยาก; หยุดเมื่อพลาดครบ `3` รอบแล้วแนะนำ `/boost` |
| **🔎 `@researcher`** | นักค้นข้อมูลและสำรวจโครงสร้าง | ค้นหาโค้ด เอกสาร เทรนด์ หรือข้อมูลดิบแบบอ่านทีละช่วง ($\le 300$ บรรทัด) แล้วสรุปข้อเท็จจริงส่ง `@lead` | **อ่านอย่างเดียว 100%** (`commandExecutionPolicy: off`) ห้ามแก้ไฟล์หรือสั่งแก้โค้ดเอง |
| **🧭 `@planner`** | นักวางกลยุทธ์และออกแบบพิมพ์เขียว | แตกโจทย์ที่ไม่ชัด (แนะนำ `/grill-me` หรือ `/plan`) และเขียนพิมพ์เขียวลำดับขั้น (`U-IDs`), Storyboard หรือโครงร่างวิเคราะห์ลง `artifacts/blueprints/` | เขียนเฉพาะไฟล์พิมพ์เขียว (`commandExecutionPolicy: off`) ห้ามแก้โค้ดจริงและห้ามสั่ง `@builder` โดยตรง |
| **🏗️ `@builder`** | ช่างลงมือสร้างและเรนเดอร์งาน | สำรองไฟล์ก่อนแก้ (`backup/`), แก้ไขแบบ Minimal Diff `-U1`, รันสคริปต์สร้างสื่อ/เรนเดอร์ (`FFmpeg`/`Remotion`/Python) หรือสร้างรายงานข้อมูล แล้วขัดเกลาด้วย `/simplify` | ทำเฉพาะในขอบเขตที่ผ่าน `/approve`; ห้ามตัดทอนโค้ด (`// ...`) และเก็บโน้ตอธิบายไว้ใน `artifacts/comments/` |
| **🧪 `@verifier`** | ผู้ทดสอบและผู้ตรวจอิสระ | รันเทสต์จริง (`pytest`/`vitest`/Linter), ตรวจสื่อ/คีย์เฟรมด้วย `ffprobe` หรือทวนตัวเลขด้วย Python คู่กับการตรวจ Static Diff พร้อมรายงานคำสั่งและ Exit Code จริง | **อ่านอย่างเดียว 100%** (`commandExecutionPolicy: sandbox`) ห้ามแก้ซอร์สโค้ด ห้าม Mock โค้ดตัวเอง และห้ามสั่ง `@builder` โดยตรง |

- **การจัดเส้นทางอัตโนมัติ (Dynamic Routing):** งานเล็กหรือชัดเจน `@lead` จะข้าม `@researcher` และ `@planner` ไปยัง `@builder -> @verifier` ทันที (หรืองาน `1–2` บรรทัดจบใน Tier 0) เพื่อประหยัดโควตา
- **การปรับบทบาทตามสายงาน (`4` โปรไฟล์):** เมื่อรัน `workflow_ops.py setup --profile <coding|visual-video|docs-data|all-in-one>` ระบบจะปรับไฟล์ใน `.agents/agents/` และสกิลจาก `.agents/templates/profiles/` ให้ตรงสายงาน โดยยังคงช่องกรอกข้อมูลตั้งต้น `30` ช่องไว้เหมือนเดิม

### 7.2 การทำงานของ Agent Skills ทั้ง `7` สกิล (Progressive Disclosure)

**Agent Skills** (`.agents/skills/*/SKILL.md` ยาวไม่เกิน `300` บรรทัดต่อไฟล์) คือคู่มือขั้นตอนย่อยที่ Antigravity จะ **โหลดเข้าความจำเฉพาะตอนมีคำสั่งหรือสถานการณ์ตรงกันเท่านั้น** เพื่อให้ความจำแชตเบาและตอบได้แม่นยำ

| Skill | จังหวะเรียกใช้ / Trigger | ผู้ใช้งานหลัก | หน้าที่และผลลัพธ์ที่ได้ |
|---|---|---|---|
| **[project-tasks](../.agents/skills/project-tasks/SKILL.md)** | งานเฉพาะของโปรเจกต์และคำสั่งรัน | ทั้ง `5` Agents | เก็บ `{{TECH_STACK}}`, โฟลเดอร์งาน, งานทำซ้ำ (`TASK_1–3`), Never Cut List และคำสั่ง build/test/lint ของโปรเจกต์ |
| **[plan-and-build](../.agents/skills/plan-and-build/SKILL.md)** | `/vibe`, `/design`, `/approve`, `/code`, `/simplify`, `/finalize` | `@lead`, `@planner`, `@builder` | คุมวงจรการทำงานตั้งแต่ต้นจนจบ: วางแผน (`U-IDs`), ขอคลิก `/approve`, Backup, Minimal Diff, `/simplify` (`Behavior > Performance > Size`, ห้ามซ่อนตรรกะใน Config/DSL ปลอม, เช็กการผูกโยงซ่อนเร้นก่อนลบ Dead Code) และปิดงานด้วยหลักฐาน (ปรับตามโปรไฟล์สายงาน) |
| **[verify-and-debug](../.agents/skills/verify-and-debug/SKILL.md)** | `/test`, `/debug`, `/audit`, `/bug-hunt` | `@lead`, `@verifier` | คุมการรันเทสต์จริง (ห้ามสืบทอดผล `PASS` ข้ามรอบแก้ และนับ Timeout/เอาต์พุตถูกตัดเป็น `FAIL`), หาสาเหตุรากเหง้าแบบ Causal-Chain (`Attack the Premise` ที่รอบ `2`, Circuit Breaker ที่รอบ `3`), ตรวจ Static Diff ด้วยหลักฐานรันใหม่, ทางเลือกตรวจซ้ำจุดฝาแฝดแบบ 2 ขั้น (`Optional Similar Root-Cause / Sibling Re-check` ตาม `auto_sibling_recheck` เมื่อซับซ้อนหรือแก้ `>= 11` ไฟล์ — เลือกต่อได้ทั้ง `Perform standard verification` หรือ `Continue fixing until the bug count reaches 0 and the pass rate reaches 100%` เฉพาะรอบนั้นแม้ปิด `auto_fix` พร้อม Checkpoint Pause & Scope Guardrails) และห้ามทำ Reward Hacking |
| **[auto-boost](../.agents/skills/auto-boost/SKILL.md)** | `/auto-boost` หรือโจทย์ซับซ้อน/บั๊กแก้ไม่ตก | `@lead` (+ subagents) | ไปป์ไลน์อัตโนมัติ 3 ช่วง: แยกสายสืบสวนคู่ขนาน `2` ทาง (`invoke_subagent`) -> ตัวหลักสังเคราะห์ -> วน Build/Verify สูงสุด `3` รอบ (พลาดครบ `3` รอบจึงแนะนำ `/boost`) |
| **[auto-swarm](../.agents/skills/auto-swarm/SKILL.md)** | `/swarm` หรืองาน Tier 2 ที่ผ่าน `/approve` (`auto_swarm=true` + `check-swarm` ผ่าน) | `@lead` | สกิลเปิดใช้งานเครื่องมือ `swarm` อย่างถูกกติกาหลัง `/approve` พร้อม Pre-Action Backup, กฎ Dirty-Tree `workspace:"inherit"` และโหมดพูลที่ตั้งค่าไว้ (`gemini-first`/`claude-first`/`gemini-only`) |
| **[auto-learn](../.agents/skills/auto-learn/SKILL.md)** | `/auto-learn`, แก้บั๊กซ้ำ, เอเจนต์ทำพลาด, ปรับกฎ หรือสร้างสกิลใหม่ | `@lead` | ถอดบทเรียนเป็น `Test/Lint`, `Rule Draft` หรือ `New Skill Scaffold` (ผูก Agent YAML กัน `orphan_skills`), ตรวจไฟล์เดิม/Harness เพื่อไม่ให้ซ้ำซ้อน และร่าง Proposal รอคลิก `/approve` |
| **Task Following & เกราะ AI Safety (`9` ด้าน)** | `workflow_ops.py task` / [ai-safety-guardrails.md](../.agents/rules/ai-safety-guardrails.md) | `@lead` / Hooks | บันทึก/ติดตามงานค้างข้ามเซสชันลง `.agents/ck/tasks.json` (`SessionStart` แจ้งอัตโนมัติ, ใช้คู่กับ `update_steps` ของ Harness) พร้อมเกราะป้องกัน `9` ความเสี่ยงด้าน AI Safety |
| **[workflow-ops](../.agents/skills/workflow-ops/SKILL.md)** | `/ck`, `/handoff`, `/refactor-agents`, บันทึกและสำรองไฟล์ | ทั้ง `5` Agents | คุมคำสั่ง `workflow_ops.py`: จุดเซฟหมุนเวียน `15` ก้าว, แพ็กเกจ `/handoff` เมื่อเกิน `450K`, เก็บ Backup สูงสุด `30` วัน, สารบัญ `artifacts/` และตรวจสุขภาพ `verify_workflow.py` |

### 7.3 ความสามารถพื้นฐานตาม 3 สายงาน (`rules.md` §5)

นอกจาก `{{TECH_STACK}}` ที่ผู้ใช้กรอกเอง แต่ละสายงานมีชุดความสามารถและเกณฑ์ตรวจมาตรฐานติดมาให้ทันที (พร้อมใช้ Multimodal `read_file` ของ Antigravity ตรวจภาพ วิดีโอ/เสียง PDF/DOCX และสเปรดชีตโดยตรง):
- **Coding:** `terminal_execution`, `file_system_ops`, `code_verification` (`ruff`/`eslint`, `pytest`/`vitest`, type-check, ตรวจช่องโหว่แพ็กเกจและสแกนความลับหลุดใน Diff), เกณฑ์ DB/API Migration & Benchmark ก่อน-หลัง และ `@lead` -> `browser` subagent หรือ headless `playwright` (ตรวจหน้าเว็บและ Console Error)
- **Visual & Video:** เกราะ **Proxy/Draft-First** และด่าน `/approve` ต้นทุน/จำนวนชิ้นงาน, **Asset Manifest**, `api_media_generation` (ตรวจ `assets/ > 0KB`), `audio_duration_sync` & ตรวจระดับเสียง/Clipping (`ffprobe`/`ffmpeg`), ตรวจ Platform Safe Zone, `video_rendering` (`Remotion` / `FFmpeg` -> `.mp4`) และตรวจภาพ/เฟรมวิดีโอ/เสียงผ่าน Multimodal `read_file`
- **Docs & Data Analysis:** `code_interpreter_math` (คำนวณด้วย Python เท่านั้น + **Reproducible Audit Trail** ห้ามคิดเลขในใจ), `schema_profiling` & **มาสก์ PII** (ห้ามดึงตารางใหญ่เข้าแชตตรงๆ), แยกส่วน **ข้อเท็จจริง / สมมติฐาน / ข้อเสนอแนะ**, `chart_generation` (`.png`), `doc_formatting` (`.xlsx`, `.pdf`, `.docx`, `.md` ลง `output/`) และตรวจสูตร/หน้าตาไฟล์ด้วย Multimodal `read_file` (`formulas`/`visual`/`page_image`)

---

## 8. ปลั๊กอิน: Context Memory Usage (วิธีติดตั้งและใช้งาน)

ฟีเจอร์ **Plugins: Context Memory Usage** (`context-meter`) ช่วยแสดงแผงแดชบอร์ดกราฟวงกลมแบบเรียลไทม์ในแผงข้าง (Side Pane) ของแอป Antigravity เพื่อดูทั้ง **ปริมาณความจำแชต (Context Memory) ที่ใช้ไป** และ **โควตาโมเดล (Quota Usage) ที่คงเหลือ** โดย **ไม่กิน Token ของโมเดลแม้แต่ตัวเดียว (Zero-Token)**

### 8.1 โครงสร้างการทำงานแบบ Hybrid 3 ส่วน (Zero-Token)

1. **ปลั๊กอินแผงข้าง (`Context Memory Usage` — Sidecar UI):** รัน Sidecar ด้วย Node.js ในเครื่อง ([plugin.json](../.agents/templates/plugins/context-meter/plugin.json)) แสดงผล 2 ส่วนหลัก:
   - **กราฟวงกลม Context Memory (`1` วง):** อ่านค่า `input_tokens + cache_read_tokens` จากไฟล์ `transcript.jsonl` ของแชตที่เปิดอยู่แบบอ่านอย่างเดียว (Bounded Tail-Read `256 KB` → สูงสุด `4 MB` เพื่อไม่ให้กินแรมหรือค้างเมื่อแชตยาว) อัปเดตทุก `1.5` วินาที (`15` วินาทีเมื่อซ่อนแท็บ) พร้อมขีดมาร์กระดับสีที่ `45%`, `60%`, และ `80%`
   - **กราฟวงกลม Quota Usage:** เรียกคำสั่งทางการ `agy usage --json` อัตโนมัติทุก `60` วินาที (หรือกดปุ่ม `↻` เพื่อดึงทันที) แสดงเปอร์เซ็นต์โควตาคงเหลือแยกตามกลุ่มโมเดล (เช่น รอบ `5h` และ `Weekly`) พร้อมเวลานับถอยหลังก่อนรีเซ็ต
2. **ฮุคแถบสถานะในแชต (`context-usage-meter` ใน [.agents/hooks.json](../.agents/hooks.json)):** ทำงานอัตโนมัติในจังหวะ `PreInvocation` / `PostInvocation` แสดงแถบ 4 สีแบบ Zero-Token และเตือนแบบ Debounce เมื่อความจำข้ามระดับเหลือง ส้ม หรือแดง
3. **คำสั่งตรวจผ่านเทอร์มินัล (`workflow_ops.py context-usage`):** ตรวจตัวเลข Token จริงหรือดึงข้อมูล JSON ผ่าน Terminal ได้ทุกเวลา

### 8.2 สิ่งที่ต้องมีก่อนใช้งาน (Prerequisites)

| รายการ | สถานะ | รายละเอียด |
|---|---|---|
| **แอป Antigravity** | **จำเป็น** | รองรับการโหลด Global Plugins จากโฟลเดอร์ `~/.gemini/config/plugins/` |
| **Node.js** | **จำเป็น** | ใช้รัน Sidecar UI (`node main.mjs`) ตรวจสอบได้ด้วยคำสั่ง `node --version` |
| **`agy` CLI (ลงชื่อเข้าใช้แล้ว)** | **เสริม (สำหรับ Quota)** | จำเป็นเฉพาะส่วนแสดงผล **Quota Usage** (`agy usage --json`) หากไม่มี `agy` วงกลม Context Memory ยังทำงานได้ปกติ และส่วน Quota จะขึ้นสถานะ `Unavailable` |

### 8.3 วิธีติดตั้งและเปิดแผงข้าง (ทีละขั้น)

1. **ติดตั้งปลั๊กอินลงระดับ Global** โดยรันคำสั่งจากโฟลเดอร์หลักของโปรเจกต์:
   ```bash
   python .agents/scripts/workflow_ops.py install-context-plugin
   ```
   *(บน macOS/Linux ให้ใช้ `python3` หากไม่มี `python` คำสั่งนี้จะคัดลอก `.agents/templates/plugins/context-meter/` ไปยัง `~/.gemini/config/plugins/context-meter/` อย่างปลอดภัย พร้อมป้องกันการเขียนทับ Symlink หรือโฟลเดอร์อื่นที่ไม่ใช่ปลั๊กอินนี้)*
2. **รีสตาร์ตแอป Antigravity `1` ครั้ง** เพื่อให้แอปโหลดปลั๊กอิน Global และเริ่มต้น Sidecar `Context Memory Usage`
3. **เปิดแผงปลั๊กอินในแอป:**
   - เปิดแท็บ **`Context Memory Usage`** ใน **แผงข้าง (Side Pane / Auxiliary Pane)** ของ Antigravity
   - สามารถตรวจสอบ เปิด หรือปิดปลั๊กอินได้ทุกเมื่อผ่านเมนู **Plugins Manager** (หรือคำสั่ง `/plugin` ของ Antigravity)
4. **เริ่มหรือคุยต่อในแชต:** เมื่อโมเดลตอบกลับอย่างน้อย `1` รอบในแชตปัจจุบัน กราฟวงกลมจะอัปเดตตัวเลขและสีอัตโนมัติ

### 8.4 วิธีอ่านหน้าจอและการควบคุม

- **ปุ่มควบคุมมุมขวาบน:**
  - **ปุ่มสลับโหมดสีวงแหวน (`สี: ประเภท` / `สี: ระดับ`):** สลับสีวงแหวน Context Memory ระหว่างสีแยก 5 หมวดการใช้งาน (*สนทนา*, *เครื่องมือ*, *ซับเอเจนต์*, *การคิด AI*, *ฐานระบบและกฎ*) กับสีระดับเตือน 4 สี โดยภาษาของแผงปลั๊กอินซิงค์ตามภาษาที่ตั้งค่าไว้ (ไทย/อังกฤษ ผ่าน `ui_config.json` หรือระบุ `--language th|en` ตอนรัน `install-context-plugin`)
  - **ตัวเลือกความจุ (`Auto` / `1M` / `200K` / `2M`):** โหมด `Auto` อ่านเพดานจาก `.agents/ck/context_capacity.json`, `CONTEXT_METER_CAPACITY_MAP`, `CONTEXT_METER_CAPACITY` หรือเดาจากชื่อโมเดลอัตโนมัติ (`claude` หรือ `200k` → `200K`, `2m` → `2M`, โมเดลทั่วไป/Gemini → `1M`) และสลับเทียบเพดานอื่นได้ทันที
  - **ปุ่มรีเฟรชโควตา (`↻`):** สั่งดึงโควตาล่าสุดจาก `agy usage --json` ทันทีโดยไม่ต้องรอครบ `60` วินาที
- **การ์ด Context Memory:**
  - แสดง **ป้ายสถานะสีมุมขวาบน** (จุดสี + ป้ายสถานะ เช่น `ปกติ`, `เตือน`, `มาก`, `วิกฤต` — ชี้เมาส์เพื่อดูคำแนะนำ), **จำนวน Token ที่ใช้ / เพดาน** (กรองเฉพาะ `PLANNER_RESPONSE` แม่นยำ), **รายละเอียด Token** (`In`, `Cache`, `Out`), **ชื่อโมเดลปัจจุบัน**, **กราฟวงกลม (`% used`)** ที่มีขีดบอกเกณฑ์ `45%`, `60%`, `80%` และ **แถบ + สัญลักษณ์แยกความจำ 5 หมวด**
- **การ์ด Quota Usage:**
  - จัดเลย์เอาต์กะทัดรัด (สูง `~245px` พอดีขอบล่างพร้อมแถบ Footer ไม่ล้นจอ) แยกกลุ่มโมเดล (เช่น Gemini / Claude and GPT) วางป้าย `Weekly`/`5h` เหนือวงแหวน `48px` พร้อมสีเวลานับถอยหลังรอรีเซ็ต (`<25%`/`Full` เขียว, `25–50%` ส้ม, `>50%` แดง)
- **แถบด้านล่าง (Footer):** แสดงรหัสแชตแบบย่อ (`Conv:`) และสถานะอัปเดตสด (`Live • HH:MM`)

### 8.5 ตารางความหมายของ 4 ระดับสี

#### Context Memory (ความจำแชตที่ใช้ไป)

| สี | เกณฑ์วัด | ความหมายและสิ่งที่ควรทำ |
|---|---|---|
| 🟢 **เขียว (ปกติ / Normal)** | `< 45%` **และ** `< 450K` tokens | พื้นที่ความจำปกติ ใช้งานต่อได้ตามสบาย |
| 🟡 **เหลือง (เตือน / Warning)** | `≥ 450K` tokens **หรือ** `≥ 45%` | เตือน — กำลังเข้าใกล้ระดับมาก (`60%`) ควรจบงานย่อยปัจจุบันแล้วเริ่มเตรียม `/handoff` |
| 🟠 **ส้ม (มาก / High)** | `≥ 60%` | ใช้ความจำมากแล้ว — แนะนำรัน **`/handoff`** (ย้ายไปหน้าต่างใหม่) หรือพิมพ์ **`/compact`** แล้วกด `Enter` (ย่อประวัติเดิม) |
| 🔴 **แดง (วิกฤต / Critical)** | `≥ 80%` | วิกฤต — หยุดงานใหญ่ใหม่และรัน **`/handoff`** ทันที |

#### Quota Usage (โควตาโมเดลที่คงเหลือ)

| สี | โควตาคงเหลือ | ความหมาย |
|---|---|---|
| 🟢 **เขียว** | `> 40%` | โควตาเพียงพอ ใช้งานได้สบาย |
| 🟡 **เหลือง** | `21% – 40%` | โควตาระดับกลาง ควรระวังการสั่งงานหลายเอเจนต์พร้อมกัน |
| 🟠 **ส้ม** | `11% – 20%` | โควตาใกล้หมด — ตรงกับจุดชะลอ Auto-Swarm พูลสำรอง (`< 20%`) |
| 🔴 **แดง** | `≤ 10%` | โควตาเกือบหมด — รอเวลานับถอยหลังรีเซ็ตหรือสลับพูลโมเดล |

### 8.6 การอัปเดต ถอนการติดตั้ง และแก้ปัญหาเบื้องต้น

- **อัปเดตปลั๊กอินหลังอัปเกรดเวิร์กโฟลว์:** รัน `python .agents/scripts/workflow_ops.py install-context-plugin` ซ้ำ แล้วรีสตาร์ตปลั๊กอินหรือ Antigravity `1` ครั้งเพื่อให้ Sidecar โหลดโค้ดล่าสุด
- **ถอนการติดตั้ง:** ปิดการใช้งาน `Context Memory Usage` ใน **Plugins Manager** หรือลบโฟลเดอร์ `~/.gemini/config/plugins/context-meter/` แล้วรีสตาร์ต Antigravity
- **ตรวจสอบผ่าน Terminal (CLI):**
  ```bash
  python .agents/scripts/workflow_ops.py context-usage
  python .agents/scripts/workflow_ops.py context-usage --json --conversation-id "<conversation-id>"
  ```
- **แก้ปัญหาเบื้องต้น:**
  - *ไม่เห็นแท็บ `Context Memory Usage` ในแผงข้าง:* ตรวจว่าติดตั้งลง `~/.gemini/config/plugins/context-meter/` (ระดับ Global ไม่ใช่แค่ในโฟลเดอร์โปรเจกต์), ตรวจว่ามี `node --version`, แล้วรีสตาร์ต Antigravity `1` ครั้ง
  - *ส่วน Context Memory ค้างที่ `Waiting...` / `Idle`:* เปิดแชตและให้โมเดลตอบอย่างน้อย `1` รอบเพื่อให้ระบบสร้างไฟล์ `transcript.jsonl`
  - *ส่วน Quota Usage ขึ้น `Unavailable`:* ตรวจว่าติดตั้งและ Sign in `agy` CLI แล้วโดยลองรัน `agy usage --json` ใน Terminal จากนั้นกดปุ่ม `↻` บนแผงปลั๊กอิน
