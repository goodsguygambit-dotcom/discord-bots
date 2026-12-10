import asyncio
import io
import os
import sqlite3
import time

import aiohttp
import discord
from discord import app_commands
from dotenv import load_dotenv

# ต้องใช้ discord.py เวอร์ชัน 2.6 ขึ้นไป (Components V2)
load_dotenv()
TOKEN = os.environ["DISCORD_TOKEN"]

# ================= ตั้งค่าตรงนี้ =================
EMBED_COLOR = 0xFF3D8B
TITLE = "อย่าลืมเข้ากลุ่มชุมชน (มีอัพเดตกลุ่มใหม่ๆ ทุกเดือน)"
BANNER_URL = "https://i.postimg.cc/qMwVk7w9/0c3b7578-1238-4520-8c2a-96a8345b7096.png"   # รูปแบนเนอร์ใหญ่ของ /sendpanel (ใส่ลิงก์ หรือชื่อไฟล์ในโปรเจกต์ เช่น "assets/sendpanel.png")
GROUPS_UPDATED_AT = "09/12/2026"   # วันที่อัพเดตรายชื่อกลุ่มล่าสุด (แก้เองทุกครั้งที่เพิ่ม/เปลี่ยนกลุ่ม)
FOOTER_ICON = "https://i.postimg.cc/tgbWSrWY/fgk.png"   # (V2 ไม่มีไอคอนท้ายการ์ด ไม่ได้ใช้แล้ว)
BUTTON_LABEL = "จิ้มตรงนี้เพื่อเอาลิ้งกลุ่มชุมชน"
BUTTON_EMOJI = "😺"
BUTTON_COOLDOWN = 10   # วินาที: ดีเลย์ต่อคนต่อปุ่ม กันกดรัว (ตั้งเป็น 0 = ปิด)

# ID ช่อง "จดวันที่เข้ากลุ่มทั้งหมด" (คลิกขวาช่อง > Copy Channel ID ต้องเปิด Developer Mode)
CH_DATE_LOG = 1523646523391611010
# ID ห้องสอบถามว่าเข้ากลุ่มหรือยัง
CH_QUESTION = 1523639164376055920

# ---------- แผงเรท (/setup) ----------
SHOP_NAME = "Waway"
PANEL_TOP_BANNER_URL = "https://i.postimg.cc/GpvMz74Q/3e6c4be1-fe40-4749-817c-bc3a9148be77.png"    # แบนเนอร์แถบยาวด้านบน (เว้นว่าง = ไม่แสดง)
PANEL_MAIN_BANNER_URL = "https://i.postimg.cc/02nR8NnH/62d15bfd-9d1a-468c-aee2-bc0799be854e.png"   # แบนเนอร์ใหญ่ (เว้นว่าง = ไม่แสดง)
TICKET_CHANNEL_ID = 0        # ID ห้องสั่งซื้อ/ตั๋ว (0 = ไม่ใส่ลิงก์ห้อง)
RATE_TITLE = "เรท Robux"
RATE_COLOR = 0x2ECC71
RATE_BANNER_URL = ""   # รูปแบนเนอร์ของแผงเรท (เว้นว่าง = ไม่แสดง)
# ปุ่มเขียวของแผง /setup  (key, ชื่อปุ่ม, อีโมจิ, หัวข้อ, ข้อความ, ลิงก์ภาพเรท)
# กดปุ่มแล้วบอทจะตอบ หัวข้อ + ข้อความ + ภาพ (ใส่ลิงก์รูปในช่องสุดท้าย เว้นว่าง "" = ไม่แสดงภาพ)
PRODUCTS = [
    ("group", "โรกลุ่ม", "👥", "💸 เติมโรบัค (Robux)",
     "✨ เรทเติม : 3.8\n💰 เติมได้ทุกยอดตามต้องการขั้นต่ำ 50 บาทขึ้นไป\n📌 เงื่อนไขการเติม\n"
     "• ใช้ Username ในการเติมเงินเท่านั้น\n• ลูกค้าจะต้องอยู่ในกลุ่มของร้านก่อนใช้บริการ\n\n"
     "💗 อ่านเงื่อนไขให้ครบก่อนสั่งเติมนะคั้บบ",
     ""),
    ("preorder", "โรกลุ่มพรีออเดอร์", "📦", "📦 โรกลุ่มพรีออเดอร์",
     "✨ เรทเติม : 4-5\n💰 เติมได้ทุกยอดตามต้องการขั้นต่ำ 50 บาทขึ้นไป\n📌 เงื่อนไขการเติม\n"
     "• ใช้ Username ในการเติมเงินเท่านั้น\n• ลูกค้าจะต้องอยู่ในกลุ่มของร้านก่อนใช้บริการ\n"
     "• สินค้ามีระยะเวลาในการจัดส่งนานเหมาะสำหรับลูกค้าที่รอได้\n\n"
     "💗 อ่านเงื่อนไขให้ครบก่อนสั่งเติมนะคั้บบ",
     ""),
    ("robloxplus", "โรพลัส", "➕", "💸 เติมโรพลัส",
     "✨ เรทเติม : 3.5\n💰 เติมได้ทุกยอดตามต้องการ ขั้นต่ำ 50 บาทขึ้นไป\n📌 เงื่อนไขการเติม\n"
     "• ใช้ Username ในการเติมเงินเท่านั้น\n\n"
     "💗 อ่านเงื่อนไขให้ครบก่อนสั่งเติมนะคั้บบ",
     ""),
    ("item", "กดไอเทม", "🎮", "💸 เติมกดไอเทม",
     "💰 ทางร้านรับกดได้ทุกไอเทม ขั้นต่ำ 5000 โรบัคขึ้นไป\n📌 เงื่อนไขการเติม\n"
     "• ใช้ Username และ Password ในการซื้อสินค้า\n\n"
     "💗 อ่านเงื่อนไขให้ครบก่อนสั่งเติมนะคั้บบ",
     ""),
]

# (ชื่อ, ID กลุ่ม Roblox, บทบาท, จำนวนวันที่ต้องรอ)
GROUPS = [
    ("Gourmet Goot",   440974268, "กลุ่มหลัก",       14),
    ("OutlierStudio",  922625456, "กลุ่มหลัก",       14),
    ("Monstiez World", 274337609, "กลุ่มสำรอง",      14),
    ("Prlz's Den",     4651630,   "กลุ่มพรีออเดอร์",  3),
]
# =================================================


def group_url(gid: int) -> str:
    return f"https://www.roblox.com/communities/{gid}"


def build_group_message() -> str:
    n = len(GROUPS)
    days_list = [d for *_, d in GROUPS]
    lo, hi = min(days_list), max(days_list)
    wait = f"{lo} - {hi}" if lo != hi else f"{hi}"
    lines = [
        f"# กลุ่มของทางร้านที่ต้องเข้าทั้งหมด {n} กลุ่ม",
        "ลูกค้ากดข้อความสีฟ้าจะไปหน้าชุมชนแล้วกดเข้าได้เลยนะฮะ",
        "",
    ]
    for i, (name, gid, role, _days) in enumerate(GROUPS, start=1):
        # <> ครอบลิงก์ เพื่อไม่ให้ Discord สร้างพรีวิวซ้ำกับการ์ดที่เราทำเอง
        lines.append(f"{i}. {role} [{name}](<{group_url(gid)}>) <— กดสีฟ้าตรงนี้")
    lines += [
        "",
        f"🎀 หลังจากเข้าครบทั้ง {n} กลุ่มแล้วอย่าลืมไปจดวันที่เข้ากลุ่มที่ห้อง <#{CH_DATE_LOG}> ด้วยนะฮะ",
        f"⏳ ระยะเวลารอหลังจากเข้ากลุ่ม {wait} วันคั้บ",
        f"หากสงสัยว่าเข้ากลุ่มหรือไม่พิมพ์สอบถามได้ในช่องนี้ได้เลย <#{CH_QUESTION}>",
        f"อัพเดท {GROUPS_UPDATED_AT}",
    ]
    return "\n".join(lines)


# ---------- การ์ดกลุ่ม Roblox (ใช้ตอนส่ง DM) ----------
_cache: dict[int, tuple[float, discord.Embed]] = {}
CACHE_SECONDS = 600  # แคช 10 นาที


ROBLOX_TIMEOUT = 4  # วินาทีต่อคำขอ ถ้า Roblox ช้า/บล็อก บอทจะข้ามไปใช้การ์ดแบบย่อ ไม่ค้างรอ
ROBLOX_GROUPS_API = "https://groups.roblox.com"
ROBLOX_THUMBS_API = "https://thumbnails.roblox.com"


async def fetch_group_embed(session: aiohttp.ClientSession, gid: int, fallback_name: str) -> discord.Embed:
    now = time.time()
    if gid in _cache and now - _cache[gid][0] < CACHE_SECONDS:
        return _cache[gid][1]

    # การ์ดแบบย่อ (ใช้เมื่อดึงข้อมูลจาก Roblox ไม่ได้) ยังมีชื่อกลุ่มและลิงก์กดได้
    embed = discord.Embed(title=fallback_name, url=group_url(gid), color=0x4F9BEA)
    embed.description = "กดชื่อกลุ่มเพื่อเปิดหน้าชุมชนบน Roblox"
    ok = False
    try:
        async with session.get(f"{ROBLOX_GROUPS_API}/v1/groups/{gid}") as r:
            if r.status != 200:
                raise RuntimeError(f"HTTP {r.status}")
            info = await r.json(content_type=None)
        name = info.get("name", fallback_name)
        owner = (info.get("owner") or {}).get("username", "-")
        members = info.get("memberCount", 0)
        desc = (info.get("description") or "").strip()
        text = f"{name} is a community on Roblox owned by {owner} with {members:,} members."
        if desc:
            text += f" {desc[:150]}"
        embed.title = name
        embed.description = text
        ok = True
    except Exception as e:
        print(f"[roblox api] group {gid} error: {e!r}")

    if ok:
        try:
            async with session.get(
                f"{ROBLOX_THUMBS_API}/v1/groups/icons",
                params={"groupIds": gid, "size": "150x150", "format": "Png"},
            ) as r:
                if r.status != 200:
                    raise RuntimeError(f"HTTP {r.status}")
                thumb = await r.json(content_type=None)
            img = thumb["data"][0].get("imageUrl")
            if img:
                embed.set_thumbnail(url=img)
        except Exception as e:
            print(f"[roblox api] icon {gid} error: {e!r}")
        # แคชเฉพาะตอนดึงข้อมูลสำเร็จ (ถ้าล้มเหลวจะลองใหม่ในครั้งถัดไป)
        _cache[gid] = (now, embed)
    return embed


async def build_group_embeds() -> list[discord.Embed]:
    timeout = aiohttp.ClientTimeout(total=ROBLOX_TIMEOUT)
    async with aiohttp.ClientSession(timeout=timeout) as session:
        # ดึงทุกกลุ่มพร้อมกัน ไม่รอทีละกลุ่ม
        return list(await asyncio.gather(
            *(fetch_group_embed(session, gid, name) for name, gid, _, _ in GROUPS)
        ))


# ---------- ดีเลย์กันกดรัว ----------
_last_click: dict[tuple[int, str], float] = {}


async def on_cooldown(interaction: discord.Interaction, key: str) -> bool:
    """คืนค่า True ถ้าคนนี้ยังอยู่ในช่วงดีเลย์ของปุ่มนี้ (และตอบแจ้งเตือนให้แล้ว)"""
    if BUTTON_COOLDOWN <= 0:
        return False
    now = time.monotonic()
    k = (interaction.user.id, key)
    last = _last_click.get(k)
    if last is not None and now - last < BUTTON_COOLDOWN:
        left = int(BUTTON_COOLDOWN - (now - last)) + 1
        await interaction.response.send_message(
            f"⏳ กดเร็วเกินไปนะฮะ รออีก {left} วินาทีแล้วกดใหม่ได้เลย", ephemeral=True
        )
        return True
    _last_click[k] = now
    if len(_last_click) > 2000:  # ล้างรายการเก่าไม่ให้กินหน่วยความจำ
        for old in [x for x, t in _last_click.items() if now - t >= BUTTON_COOLDOWN]:
            del _last_click[old]
    return False


# ---------- แผงลิงก์กลุ่ม (/sendpanel) : Components V2 ----------
class GroupLinkRow(discord.ui.ActionRow):
    @discord.ui.button(
        label=BUTTON_LABEL,
        emoji=BUTTON_EMOJI,
        style=discord.ButtonStyle.danger,
        custom_id="group_link_button",
    )
    async def group_link(self, interaction: discord.Interaction, button: discord.ui.Button):
        if await on_cooldown(interaction, "group_link"):
            return
        await interaction.response.defer(ephemeral=True)
        try:
            embeds = await build_group_embeds()
            text = build_group_message()

            try:
                # ส่งข้อความลิงก์ทุกกลุ่ม + การ์ด เข้า DM
                await interaction.user.send(text, embeds=embeds)
            except discord.Forbidden:
                # ถ้าลูกค้าปิดรับ DM ให้ส่งในห้องแบบเห็นคนเดียวแทน
                await interaction.followup.send(
                    "⚠️ ส่ง DM ไม่ได้ (ปิดรับข้อความส่วนตัวอยู่) เลยส่งให้ตรงนี้แทนนะคะ "
                    "ถ้าอยากรับทาง DM ให้เปิดรับข้อความส่วนตัวจากสมาชิกเซิร์ฟเวอร์แล้วกดปุ่มใหม่",
                    ephemeral=True,
                )
                await interaction.followup.send(text, embeds=embeds, ephemeral=True)
                return
            except discord.HTTPException as e:
                # การ์ดมีปัญหา (เช่นข้อมูลจาก Roblox แปลก) ส่งเฉพาะข้อความลิงก์แทน
                print(f"[group_link] ส่ง DM พร้อมการ์ดไม่ได้ ({e!r}) ลองส่งเฉพาะข้อความ")
                await interaction.user.send(text)

            await interaction.followup.send("✅ **ส่งข้อความไปทาง DM แล้ว**", ephemeral=True)
        except Exception as e:
            import traceback
            print(f"[group_link] error: {e!r}")
            traceback.print_exc()
            _last_click.pop((interaction.user.id, "group_link"), None)  # ให้กดลองใหม่ได้ทันที
            try:
                await interaction.followup.send(
                    "❌ ส่งลิงก์ไม่สำเร็จ ลองกดอีกครั้งนะฮะ ถ้ายังไม่ได้ทักแอดมินได้เลย", ephemeral=True
                )
            except Exception:
                pass


class GroupPanel(discord.ui.LayoutView):
    def __init__(self, banner_refs=()):
        super().__init__(timeout=None)

        # ภาพใหญ่เต็มความกว้าง ไม่มีกรอบ (banner_refs = attachment://ชื่อไฟล์)
        for ref in banner_refs:
            self.add_item(discord.ui.MediaGallery(discord.MediaGalleryItem(ref)))

        self.add_item(
            discord.ui.Container(
                discord.ui.TextDisplay(f"## {TITLE}"),
                discord.ui.TextDisplay(
                    f"จำนวนกลุ่มในร้าน **{len(GROUPS)}** กดปุ่มเพื่อแสดงรายชื่อชุมชนทั้งหมด"
                ),
                GroupLinkRow(),
                discord.ui.TextDisplay(f"-# อัพเดท {GROUPS_UPDATED_AT}"),
                accent_colour=EMBED_COLOR,
            )
        )


# ---------- ฐานข้อมูลบัญชีลูกค้า (เงินคงเหลือ + พ้อยท์) ----------
# บนโฮสต์ตั้ง DATA_DIR=/app/data (โฟลเดอร์ที่เก็บถาวร) / รันในเครื่องไม่ต้องตั้ง จะเก็บข้างไฟล์ bot.py เหมือนเดิม
DATA_DIR = os.environ.get("DATA_DIR") or os.path.dirname(os.path.abspath(__file__))
os.makedirs(DATA_DIR, exist_ok=True)
DB_PATH = os.path.join(DATA_DIR, "data.db")


def _db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        "CREATE TABLE IF NOT EXISTS accounts ("
        "user_id INTEGER PRIMARY KEY, balance_satang INTEGER NOT NULL DEFAULT 0, "
        "points INTEGER NOT NULL DEFAULT 0)"
    )
    # จำข้อความแผงที่ส่งล่าสุด (เพื่อให้บอทแก้ไขข้อความเดิมให้เองตอนเปิดบอท)
    conn.execute(
        "CREATE TABLE IF NOT EXISTS panels ("
        "kind TEXT NOT NULL, guild_id INTEGER NOT NULL, channel_id INTEGER NOT NULL, "
        "message_id INTEGER NOT NULL, PRIMARY KEY (kind, guild_id))"
    )
    return conn


def get_account(user_id: int) -> tuple[int, int]:
    """คืนค่า (เงินเป็นสตางค์, พ้อยท์)"""
    with _db() as conn:
        row = conn.execute(
            "SELECT balance_satang, points FROM accounts WHERE user_id = ?", (user_id,)
        ).fetchone()
    return row if row else (0, 0)


def change_account(user_id: int, d_satang: int = 0, d_points: int = 0) -> tuple[int, int] | None:
    """เพิ่ม/หักยอด คืนค่ายอดใหม่ หรือ None ถ้าจะทำให้ติดลบ"""
    bal, pts = get_account(user_id)
    new_bal, new_pts = bal + d_satang, pts + d_points
    if new_bal < 0 or new_pts < 0:
        return None
    with _db() as conn:
        conn.execute(
            "INSERT INTO accounts (user_id, balance_satang, points) VALUES (?, ?, ?) "
            "ON CONFLICT(user_id) DO UPDATE SET balance_satang = ?, points = ?",
            (user_id, new_bal, new_pts, new_bal, new_pts),
        )
    return new_bal, new_pts


def build_account_embed(user: discord.abc.User) -> discord.Embed:
    satang, points = get_account(user.id)
    embed = discord.Embed(color=RATE_COLOR)
    embed.set_author(name=f"{SHOP_NAME} • ระบบบัญชีลูกค้า")
    embed.set_image(url=user.display_avatar.url)
    embed.add_field(name="👤 บัญชีของ", value=user.mention, inline=False)
    embed.add_field(name="💵 เงินคงเหลือ", value=f"### {satang / 100:,.2f} บาท", inline=False)
    embed.add_field(name="⭐ พ้อยท์สะสม", value=f"### {points:,} แต้ม", inline=False)
    embed.set_footer(text=f"{SHOP_NAME} • ระบบบัญชีลูกค้า")
    return embed


# ---------- แผงเรท 4 ปุ่ม (/setup) : Components V2 ----------
def _make_rate_callback(key, title, body, image_url):
    async def callback(interaction: discord.Interaction):
        if await on_cooldown(interaction, f"rate_{key}"):
            return
        embed = discord.Embed(title=title, description=body, color=RATE_COLOR)
        if image_url:
            embed.set_image(url=image_url)  # ภาพเรทราคา
        await interaction.response.send_message(embed=embed, ephemeral=True)
    return callback


class RatePanel(discord.ui.LayoutView):
    def __init__(self, banner_refs=()):
        super().__init__(timeout=None)

        # แบนเนอร์ใหญ่เต็มความกว้าง วางซ้อนกันแบบไม่มีกรอบ
        for ref in banner_refs:
            self.add_item(discord.ui.MediaGallery(discord.MediaGalleryItem(ref)))

        row = discord.ui.ActionRow()
        for key, label, emoji, title, body, image_url in PRODUCTS:
            btn = discord.ui.Button(
                label=label,
                emoji=emoji,
                style=discord.ButtonStyle.success,  # สีเขียว
                custom_id=f"rate_{key}",
            )
            btn.callback = _make_rate_callback(key, title, body, image_url)
            row.add_item(btn)

        self.add_item(
            discord.ui.Container(
                discord.ui.TextDisplay(f"-# {SHOP_NAME} • ร้านบริการรับเติมโรบัค"),
                discord.ui.TextDisplay(
                    "## 📝 ขั้นตอนการเช็คเรทราคา\n"
                    "กดปุ่มสีเขียวเพื่อแสดงภาพเรทราคาสินค้าต่างๆ ของทางร้าน"
                ),
                row,
                accent_colour=RATE_COLOR,
            )
        )


class MyBot(discord.Client):
    def __init__(self):
        super().__init__(intents=discord.Intents.default())
        self.tree = app_commands.CommandTree(self)
        self._panels_refreshed = False

    async def setup_hook(self):
        # ลงทะเบียนปุ่มถาวร (ให้ปุ่มของแผงเก่าที่ส่งไปแล้วยังกดได้หลังรีสตาร์ท)
        self.add_view(GroupPanel())
        self.add_view(RatePanel())
        await self.tree.sync()

    async def on_ready(self):
        print(f"ออนไลน์แล้ว: {self.user}")
        # แก้ไขข้อความแผงล่าสุดให้ตรงกับค่าตั้งค่าใหม่ (ทำครั้งเดียวต่อการเปิดบอท)
        if not self._panels_refreshed:
            self._panels_refreshed = True
            await refresh_panels()


bot = MyBot()


# ---------- ส่งแผง ----------
# บอทโหลดรูปเองแล้วแนบเป็นไฟล์ (attachment://) เพื่อให้รูปขึ้นแน่นอน
# ไม่ต้องพึ่งให้ Discord ไปดึงรูปจากเว็บฝากรูปเอง
_image_cache: dict[str, bytes] = {}


async def fetch_image_bytes(url: str) -> bytes | None:
    data = _image_cache.get(url)
    if data is not None:
        return data
    if not url.lower().startswith(("http://", "https://")):
        # ไม่ใช่ลิงก์ = ไฟล์ในโปรเจกต์ เช่น "assets/banner1.png" (ไม่ต้องพึ่งเว็บฝากรูป)
        path = url if os.path.isabs(url) else os.path.join(os.path.dirname(os.path.abspath(__file__)), url)
        try:
            with open(path, "rb") as f:
                data = f.read()
        except OSError as e:
            print(f"[banner] เปิดไฟล์รูปไม่ได้: {path} ({e!r})")
            return None
        _image_cache[url] = data
        return data
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url, timeout=aiohttp.ClientTimeout(total=30)) as r:
                if r.status != 200:
                    print(f"[banner] โหลดรูปไม่สำเร็จ {r.status}: {url}")
                    return None
                data = await r.read()
    except Exception as e:
        print(f"[banner] error: {e!r} ({url})")
        return None
    _image_cache[url] = data
    return data


def admin_only(func):
    """จำกัดให้แอดมินใช้คำสั่ง / นี้เท่านั้น (ปุ่มบนแผง ทุกคนกดได้ตามปกติ)"""
    func = app_commands.checks.has_permissions(administrator=True)(func)
    func = app_commands.guild_only()(func)
    return app_commands.default_permissions(administrator=True)(func)


@bot.tree.error
async def on_app_command_error(interaction: discord.Interaction, error: app_commands.AppCommandError):
    if isinstance(error, app_commands.MissingPermissions):
        text = "❌ คำสั่งนี้ใช้ได้เฉพาะแอดมินเท่านั้น"
    else:
        print(f"[command error] {error!r}")
        text = "❌ เกิดข้อผิดพลาด ลองใหม่อีกครั้ง"
    if interaction.response.is_done():
        await interaction.followup.send(text, ephemeral=True)
    else:
        await interaction.response.send_message(text, ephemeral=True)


# ---------- จำข้อความแผงล่าสุด + อัพเดตอัตโนมัติ ----------
def save_panel(kind: str, guild_id: int, channel_id: int, message_id: int) -> None:
    with _db() as conn:
        conn.execute(
            "INSERT INTO panels (kind, guild_id, channel_id, message_id) VALUES (?, ?, ?, ?) "
            "ON CONFLICT(kind, guild_id) DO UPDATE SET "
            "channel_id = excluded.channel_id, message_id = excluded.message_id",
            (kind, guild_id, channel_id, message_id),
        )


def list_panels() -> list[tuple[str, int, int, int]]:
    with _db() as conn:
        return conn.execute("SELECT kind, guild_id, channel_id, message_id FROM panels").fetchall()


def delete_panel(kind: str, guild_id: int) -> None:
    with _db() as conn:
        conn.execute("DELETE FROM panels WHERE kind = ? AND guild_id = ?", (kind, guild_id))


def panel_spec(kind: str):
    """คืนค่า (คลาสของแผง, รายการลิงก์แบนเนอร์)"""
    if kind == "sendpanel":
        return GroupPanel, [BANNER_URL]
    return RatePanel, [PANEL_TOP_BANNER_URL, PANEL_MAIN_BANNER_URL]


async def build_panel(kind: str):
    """สร้างแผงใหม่จากค่าตั้งค่าปัจจุบัน คืนค่า (view, files, จำนวนรูปที่โหลดไม่สำเร็จ)"""
    view_cls, banner_urls = panel_spec(kind)
    files: list[discord.File] = []
    refs: list[str] = []
    failed = 0
    for i, url in enumerate(banner_urls, start=1):
        if not url:
            continue
        data = await fetch_image_bytes(url)
        if data is None:
            failed += 1
            continue
        ext = os.path.splitext(url.split("?")[0])[1] or ".png"
        filename = f"banner{i}{ext}"
        files.append(discord.File(io.BytesIO(data), filename=filename))
        refs.append(f"attachment://{filename}")
    return view_cls(refs), files, failed


async def refresh_panels() -> None:
    """แก้ไขข้อความแผงที่ส่งไปล่าสุดให้ตรงกับค่าตั้งค่าปัจจุบัน (ทำตอนเปิดบอท)"""
    for kind, guild_id, channel_id, message_id in list_panels():
        if kind not in ("sendpanel", "setup"):
            continue
        try:
            channel = bot.get_channel(channel_id) or await bot.fetch_channel(channel_id)
            msg = await channel.fetch_message(message_id)
        except (discord.NotFound, discord.Forbidden):
            # ข้อความหรือห้องถูกลบไปแล้ว เลิกติดตาม
            delete_panel(kind, guild_id)
            print(f"[panel] {kind} ไม่พบข้อความเดิม เลิกติดตาม")
            continue
        except discord.HTTPException as e:
            print(f"[panel] ดึงข้อความ {kind} ไม่สำเร็จ: {e!r}")
            continue

        view, files, failed = await build_panel(kind)
        if failed:
            # โหลดรูปไม่ครบ ไม่แก้ เพื่อไม่ให้รูปเดิมหาย
            print(f"[panel] {kind} โหลดรูปไม่สำเร็จ {failed} รูป ข้ามการอัพเดต")
            continue
        try:
            await msg.edit(view=view, attachments=files)
            print(f"[panel] อัพเดต {kind} แล้ว")
        except discord.HTTPException as e:
            print(f"[panel] แก้ไข {kind} ไม่สำเร็จ: {e!r}")


async def post_panel(interaction: discord.Interaction, kind: str) -> None:
    """ส่งแผง Components V2 ลงห้องที่พิมพ์คำสั่ง แล้วจำข้อความไว้เพื่ออัพเดตอัตโนมัติ"""
    await interaction.response.defer(ephemeral=True)

    perms = interaction.channel.permissions_for(interaction.guild.me)
    need = {
        "view_channel": "ดูช่อง",
        "send_messages": "ส่งข้อความ",
        "attach_files": "แนบไฟล์",
    }
    missing = [th for key, th in need.items() if not getattr(perms, key)]
    if missing:
        await interaction.followup.send(
            "❌ บอทขาดสิทธิ์ในห้องนี้: " + ", ".join(missing) + " กรุณาเปิดสิทธิ์แล้วลองใหม่",
            ephemeral=True,
        )
        return

    view, files, failed = await build_panel(kind)
    msg = await interaction.channel.send(view=view, files=files)
    save_panel(kind, interaction.guild_id, interaction.channel_id, msg.id)

    note = "ส่งแล้ว ✅"
    if failed:
        note += f"\n⚠️ โหลดรูปแบนเนอร์ไม่สำเร็จ {failed} รูป (ตรวจลิงก์รูปแล้วลองใหม่)"
    await interaction.followup.send(note, ephemeral=True)


@bot.tree.command(name="sendpanel", description="ส่งแผงลิงก์กลุ่มชุมชน")
@admin_only
async def sendpanel(interaction: discord.Interaction):
    await post_panel(interaction, "sendpanel")


@bot.tree.command(name="setup", description="ส่งแผงเรท 4 ปุ่ม")
@admin_only
async def setup(interaction: discord.Interaction):
    await post_panel(interaction, "setup")


@bot.tree.command(name="addmoney", description="เพิ่ม/หักเงินในบัญชีลูกค้า (ใส่ค่าติดลบเพื่อหัก)")
@app_commands.describe(member="ลูกค้า", amount="จำนวนเงิน (บาท) เช่น 100 หรือ -50")
@admin_only
async def addmoney(interaction: discord.Interaction, member: discord.Member, amount: float):
    result = change_account(member.id, d_satang=round(amount * 100))
    if result is None:
        await interaction.response.send_message("❌ หักแล้วยอดเงินจะติดลบ ทำรายการไม่ได้", ephemeral=True)
        return
    await interaction.response.send_message(
        f"✅ {member.mention} เงินคงเหลือ **{result[0] / 100:,.2f} บาท**", ephemeral=True
    )


@bot.tree.command(name="addpoints", description="เพิ่ม/หักพ้อยท์ลูกค้า (ใส่ค่าติดลบเพื่อหัก)")
@app_commands.describe(member="ลูกค้า", amount="จำนวนแต้ม เช่น 10 หรือ -5")
@admin_only
async def addpoints(interaction: discord.Interaction, member: discord.Member, amount: int):
    result = change_account(member.id, d_points=amount)
    if result is None:
        await interaction.response.send_message("❌ หักแล้วพ้อยท์จะติดลบ ทำรายการไม่ได้", ephemeral=True)
        return
    await interaction.response.send_message(
        f"✅ {member.mention} พ้อยท์สะสม **{result[1]:,} แต้ม**", ephemeral=True
    )


bot.run(TOKEN)
