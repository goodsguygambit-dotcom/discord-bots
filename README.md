# Discord Bots (Menu + Slip Verification)

โปรเจกต์นี้รันบอท Discord สองตัวจาก GitHub repository เดียว โดยใช้ Docker เพื่อให้ Node.js และ Python ทำงานร่วมกันใน App เดียว

- `bot-menu/bot.cpython-311.pyc` — บอทเมนู UI, แผงลิงก์กลุ่ม Roblox, แผงเรท และระบบส่งข้อความ/DM ตามโค้ดเดิม
- `bot-slip/index.js` — บอทตรวจสอบสลิป, บันทึกยอดสะสม, เพิ่มยศ และสรุปรายวัน

## MinNu Cloud

1. Push ไฟล์ทั้งหมดใน repository นี้ขึ้น GitHub
2. สร้าง App จาก GitHub Repository
3. เลือก Runtime เป็น **Docker** (ใช้ `Dockerfile` ที่อยู่ใน repository)
4. ตั้ง Environment Variables ตามรายการด้านล่างในหน้า MinNu
5. ให้ Persistent Storage ใช้โฟลเดอร์ `/app/data`
6. Deploy และตรวจ Runtime Logs ว่าบอททั้งสองตัวขึ้นสถานะ Ready

Dockerfile จะติดตั้ง Node.js 20, Python 3.11 และ dependencies ให้ทั้งสองภาษา จากนั้นรัน `npm start` เพื่อเปิดบอททั้งคู่

## Environment Variables

ตั้งค่าในหน้า MinNu เท่านั้น ห้ามอัปโหลดไฟล์ `.env` ลง GitHub

- `MENU_BOT_TOKEN` — Token ของบอทเมนู
- `SLIP_BOT_TOKEN` — Token ของบอทตรวจสลิป
- `RDCW_CLIENT_ID` — Client ID ของ RDCW
- `RDCW_CLIENT_SECRET` — Client Secret ของ RDCW
- `GUILD_ID` — Server ID
- `SLIP_LOG_CHANNEL_ID` — Channel ID สำหรับบันทึกสลิป
- `SLIP_PARENT_CHANNEL_IDS` — (ไม่บังคับ) Parent channel IDs คั่นด้วย comma
- `DAILY_SUMMARY_TIME` — (ไม่บังคับ) เวลาแจ้งสรุป เช่น `23:55`
- `PYTHON_BIN` — Dockerfile ตั้งเป็น `/opt/venv/bin/python` ให้อัตโนมัติ ไม่ต้องแก้

Launcher ส่ง Token แยกให้แต่ละโปรเซสผ่านตัวแปร `DISCORD_TOKEN` ภายในโปรเซสนั้น โดยไม่ต้องแก้ไฟล์ `.pyc` หรือ `index.js` และห้ามใช้ Token เดียวกันกับบอทสองตัว

## Local start (optional)

```bash
npm install
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
MENU_BOT_TOKEN=... SLIP_BOT_TOKEN=... npm start
```

## Persistent slip history

`index.js` เขียนข้อมูลไปที่ `data/verified-slips.json` โดย Docker ใช้ `/app` เป็น working directory จึงได้ไฟล์ `/app/data/verified-slips.json` ซึ่งควรเก็บใน Persistent Storage ของ MinNu เพื่อให้ข้อมูลไม่หายเมื่อ Deploy/Restart

## Important notes

- ไฟล์เมนูที่ได้รับเป็น CPython **3.11 bytecode** (`.pyc`) ไม่ใช่ source `.py` ดังนั้นต้องใช้ Python 3.11; Dockerfile เตรียม runtime นี้ไว้
- dependencies ฝั่ง Python ที่ตรวจพบจาก bytecode คือ `discord.py`, `aiohttp`, `python-dotenv`
- ตรวจสอบว่า Bot ทั้งสองตัวเป็นคนละ Discord application และใช้คนละ Token
- ตรวจสอบ permissions / intents ใน Discord Developer Portal ให้ตรงกับฟีเจอร์เดิมของแต่ละบอท
