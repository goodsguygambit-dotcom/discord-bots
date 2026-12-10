import 'dotenv/config';
import cron from 'node-cron';
import { Client, EmbedBuilder, Events, GatewayIntentBits, Partials } from 'discord.js';
import fs from 'node:fs/promises';
import path from 'node:path';

const required = ['DISCORD_TOKEN', 'RDCW_CLIENT_ID', 'RDCW_CLIENT_SECRET', 'GUILD_ID', 'SLIP_LOG_CHANNEL_ID'];
for (const key of required) if (!process.env[key]) throw new Error(`Missing ${key} in .env`);

const config = {
  guildId: process.env.GUILD_ID,
  logChannelId: process.env.SLIP_LOG_CHANNEL_ID,
  allowedParents: new Set((process.env.SLIP_PARENT_CHANNEL_IDS || '').split(',').map(x => x.trim()).filter(Boolean)),
  dailyTime: process.env.DAILY_SUMMARY_TIME || '23:55'
};

// ===================== ข้อความทั้งหมด (แก้ตรงนี้ที่เดียว) =====================
// {ชื่อ} ในข้อความ = ค่าที่บอทใส่ให้เอง อย่าลบวงเล็บปีกกา
const MSG = {
  // หลักฐานที่ส่งเข้าห้อง log ทุกครั้งที่ลูกค้าส่งรูป
  evidenceTitle: '📝 รายการใหม่ จาก',
  evidenceDesc: '<@{userId}>  `{userId}`',
  evidenceFooter: 'หลักฐานจาก Ticket: {thread}',
  // สลิปผ่าน
  okTitle: '✅ สลิปธนาคารถูกต้อง',
  fAmount: '💰 **จำนวนเงิน**',
  fSender: '📤 **ผู้โอน**',
  fReceiver: '📥 **ผู้รับ**',
  fDate: '📅 **วันที่**',
  fUserTotal: '🧾 **ยอดสะสมของผู้ส่ง**',      // ใช้ทั้งใน ticket และห้อง log
  fUserCount: '🔢 **จำนวนครั้งที่ส่งสลิป**',   // เฉพาะห้อง log
  fUserCountValue: '`{count} ครั้ง`',
  logFooter: 'ผู้ส่ง Discord: {tag} | Thread: {thread}',
  // สลิปไม่ผ่าน
  failTitle: '❌ ตรวจสอบสลิปไม่ผ่าน',
  errDownload: 'ดาวน์โหลดไฟล์สลิปไม่สำเร็จ',
  errTooBig: 'รูปสลิปใหญ่เกิน 4 MB',
  errVerify: 'ตรวจสอบสลิปไม่สำเร็จ',
  errDuplicate: 'สลิปนี้ถูกใช้ไปแล้ว',
  errWrongReceiver: 'บัญชีผู้รับเงินไม่ตรงกับบัญชีร้านที่กำหนด (`{receiver}`)',
  // เพิ่มยศอัตโนมัติ: ข้อความนี้ส่งในแชท ticket ของลูกค้า (ลูกค้าเห็นในห้องส่วนตัวของตัวเอง)
  roleTitle: 'ยินดีด้วยคุณได้รับยศ',
  roleDesc: 'ขอบคุณสำหรับการสั่งซื้อร้านเรา ได้รับยศ {roles}',
  // ข้อความเตือนแอดมินในห้อง log เมื่อเพิ่มยศไม่สำเร็จ
  roleFailTitle: '🎖️ เพิ่มยศอัตโนมัติ',
  roleFailDesc: '⚠️ เพิ่มยศให้ <@{userId}> ไม่สำเร็จ\nตรวจสอบว่าบอทมีสิทธิ์ Manage Roles และยศของบอทอยู่สูงกว่ายศเหล่านี้',
  // สรุปประจำวัน
  dailyTitle: '📊 สรุปยอดประจำวัน',
  dailyDesc: '📅 วันที่ `{date}`\n🧾 สลิปที่ตรวจผ่าน: **`{count}` รายการ**\n💰 ยอดรวมวันนี้: **{total}**\n📚 ยอดสะสมทั้งหมด: **{lifetime}**\n🔎 โควต้าตรวจสลิปคงเหลือ: **{quota}**',
  quotaValue: '`{n}` ครั้ง',
  unknown: 'ยังไม่มีข้อมูล (รอตรวจสลิปแรก)'
};
const t = (text, vars = {}) => text.replace(/\{(\w+)\}/g, (_, k) => vars[k] ?? '');
// ===========================================================================

// ===================== ยศตามยอดสะสม =====================
// ลูกค้าโอนสะสมถึงยอด (บาท) ที่กำหนด บอทจะเพิ่มยศให้อัตโนมัติ
const ROLE_TIERS = [
  { amount: 1,     roleId: '1526204187526824026' },
  { amount: 500,   roleId: '1540594420171153509' },
  { amount: 1000,  roleId: '1526204492394004572' },
  { amount: 5000,  roleId: '1526204359900266518' },
  { amount: 10000, roleId: '1538487938730561636' }
  // ยศด้านล่างยังไม่ได้ระบุยอด: ใส่ตัวเลขแทน ??? แล้วลบ // ออก (ลำดับไม่สำคัญ)
  // { amount: ???, roleId: '1536733151441854538' },
  // { amount: ???, roleId: '1536749343774867526' }
];
// false = ได้ยศครบทุกขั้นที่ถึงยอดและเก็บยศเก่าไว้ | true = เหลือเฉพาะยศสูงสุด (ถอดยศขั้นต่ำกว่าออก)
const REPLACE_LOWER_TIERS = false;
// =========================================================

// ===================== รายชื่อบัญชีผู้รับที่อนุญาต =====================
// ใส่ชื่อบัญชีผู้รับเงินที่ถูกต้องได้หลายชื่อ (รองรับทั้งไทย/อังกฤษ ไม่สนคำนำหน้า ช่องว่างเกิน และตัวพิมพ์เล็ก-ใหญ่)
// ถ้าปล่อยว่าง [] บอทจะยังไม่เช็กชื่อผู้รับจากรายการนี้ (ปล่อยผ่านตามปกติจนกว่าจะเพิ่มชื่อ)
const ALLOWED_RECEIVERS = [
  // 'ตัวอย่าง ชื่อบัญชีไทย',
  // 'EXAMPLE ACCOUNT NAME',
];
// =====================================================================

let latestQuota = null;

const dataFile = path.resolve('data', 'verified-slips.json');
const imageTypes = new Set(['image/jpeg', 'image/png', 'image/gif', 'image/webp']);
const processedMessageIds = new Set();

const client = new Client({
  intents: [GatewayIntentBits.Guilds, GatewayIntentBits.GuildMessages, GatewayIntentBits.MessageContent],
  partials: [Partials.Channel, Partials.Message]
});

async function readRecords() {
  try { return JSON.parse(await fs.readFile(dataFile, 'utf8')); } catch { return []; }
}
async function addRecord(record) {
  await fs.mkdir(path.dirname(dataFile), { recursive: true });
  const records = await readRecords();
  records.push(record);
  await fs.writeFile(dataFile, JSON.stringify(records, null, 2));
  return records;
}
function thaiDate(value) {
  return new Intl.DateTimeFormat('th-TH', { dateStyle: 'short', timeStyle: 'short', timeZone: 'Asia/Bangkok' }).format(new Date(value));
}
function isAllowedThread(channel) {
  if (!channel?.isThread?.()) return false;
  return config.allowedParents.size === 0 || config.allowedParents.has(channel.parentId);
}
function normalizeReceiverName(value) {
  return String(value || '')
    .trim()
    .replace(/\s+/g, ' ')
    .replace(/^(นาย|นางสาว|นาง|น\.ส\.|ด\.ช\.|ด\.ญ\.|mr\.?|mrs\.?|ms\.?|miss)\s+/i, '')
    .toLowerCase();
}
function isAllowedReceiver(slip) {
  const allowed = ALLOWED_RECEIVERS.map(normalizeReceiverName).filter(Boolean);
  if (allowed.length === 0) return true;
  const candidates = (slip.receiverNames || []).map(normalizeReceiverName).filter(Boolean);
  return candidates.some(name => allowed.includes(name));
}
function parseSlipDate(raw) {
  const direct = raw.transTimestamp || raw.date;
  if (direct) {
    const parsed = new Date(direct);
    if (Number.isFinite(parsed.getTime())) return parsed;
  }
  const rawDate = String(raw.transDate || '').trim();
  const isoDate = /^\d{8}$/.test(rawDate)
    ? `${rawDate.slice(0, 4)}-${rawDate.slice(4, 6)}-${rawDate.slice(6, 8)}`
    : rawDate;
  const time = String(raw.transTime || '00:00:00').trim();
  if (isoDate) {
    const parsed = new Date(`${isoDate}T${time}+07:00`);
    if (Number.isFinite(parsed.getTime())) return parsed;
  }
  return new Date();
}
function normalizeSlip(result) {
  const raw = result.data?.data ?? result.data ?? {};
  const senderNames = [raw.sender?.displayName, raw.sender?.name, raw.sender?.account?.name?.th, raw.sender?.account?.name?.en].filter(Boolean);
  const receiverNames = [raw.receiver?.displayName, raw.receiver?.name, raw.receiver?.account?.name?.th, raw.receiver?.account?.name?.en].filter(Boolean);
  return {
    transRef: String(raw.transRef || result.discriminator || '').trim(),
    amount: Number(raw.amount?.amount ?? raw.amount ?? raw.paidLocalAmount ?? 0),
    date: parseSlipDate(raw),
    senderName: senderNames[0] || '-',
    receiverName: receiverNames[0] || '-',
    receiverNames
  };
}
async function verifySlip(attachment) {
  const downloaded = await fetch(attachment.url);
  if (!downloaded.ok) throw new Error(MSG.errDownload);
  const bytes = await downloaded.arrayBuffer();
  if (bytes.byteLength > 4 * 1024 * 1024) throw new Error(MSG.errTooBig);
  const type = attachment.contentType || 'image/png';
  const form = new FormData();
  form.append('file', new Blob([bytes], { type }), attachment.name || 'slip.png');
  const auth = Buffer.from(`${process.env.RDCW_CLIENT_ID}:${process.env.RDCW_CLIENT_SECRET}`).toString('base64');
  const response = await fetch('https://suba.rdcw.co.th/v2/inquiry', {
    method: 'POST', headers: { Authorization: `Basic ${auth}` }, body: form
  });
  const result = await response.json().catch(() => ({}));
  if (typeof result.quota?.limit === 'number' && typeof result.quota?.usage === 'number') {
    latestQuota = Math.max(result.quota.limit - result.quota.usage, 0);
  }
  if (!response.ok || (result.code && result.code !== 0) || result.valid === false || !result.data) {
    throw new Error(result?.message || MSG.errVerify);
  }
  const slip = normalizeSlip(result);
  if (slip.transRef) {
    const records = await readRecords();
    if (records.some(r => r.transRef && r.transRef === slip.transRef)) {
      throw new Error(MSG.errDuplicate);
    }
  }
  if (!isAllowedReceiver(slip)) {
    throw new Error(t(MSG.errWrongReceiver, { receiver: slip.receiverName }));
  }
  return slip;
}
function totalSummary(records) {
  const day = value => new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Bangkok' }).format(new Date(value));
  const today = day(new Date());
  const todayRecords = records.filter(r => day(r.verifiedAt) === today);
  return { todayCount: todayRecords.length, todayTotal: todayRecords.reduce((sum, r) => sum + r.amount, 0), lifetimeTotal: records.reduce((sum, r) => sum + r.amount, 0) };
}
function baht(value) {
  return `฿\`${Number(value || 0).toLocaleString('th-TH', { minimumFractionDigits: 2 })}\``;
}
function successEmbed(slip, totals = {}, forLog = false) {
  return new EmbedBuilder().setColor(0x2ecc71).setTitle(MSG.okTitle)
    .addFields(
      { name: MSG.fAmount, value: baht(slip.amount), inline: false },
      { name: MSG.fSender, value: `\`${slip.senderName}\``, inline: true },
      { name: MSG.fReceiver, value: `\`${slip.receiverName}\``, inline: true },
      { name: MSG.fDate, value: `\`${thaiDate(slip.date)}\``, inline: false },
      { name: MSG.fUserTotal, value: baht(totals.userTotal), inline: true },
      // จำนวนครั้งโชว์เฉพาะในห้อง log (ลูกค้าไม่เห็น)
      ...(forLog ? [{ name: MSG.fUserCount, value: t(MSG.fUserCountValue, { count: totals.userCount || 0 }), inline: true }] : [])
    ).setTimestamp();
}
async function logSuccessfulSlip(message, attachment, slip) {
  const channel = await client.channels.fetch(config.logChannelId);
  const amount = Number(slip.amount || 0);
  const records = await addRecord({ verifiedAt: new Date().toISOString(), amount, discordUserId: message.author.id, threadId: message.channel.id, imageUrl: attachment.url, transRef: slip.transRef });
  const totals = totalSummary(records);
  const mine = records.filter(r => r.discordUserId === message.author.id);
  totals.userTotal = mine.reduce((sum, r) => sum + r.amount, 0);
  totals.userCount = mine.length;
  const embed = successEmbed(slip, totals, true).setFooter({ text: t(MSG.logFooter, { tag: message.author.tag, thread: message.channel.name }) });
  await channel.send({ embeds: [embed] });
  return totals;
}
async function logIncomingEvidence(message, attachment) {
  const channel = await client.channels.fetch(config.logChannelId);
  const embed = new EmbedBuilder()
    .setColor(0x5865f2)
    .setTitle(MSG.evidenceTitle)
    .setDescription(t(MSG.evidenceDesc, { userId: message.author.id }))
    .setImage(attachment.url)
    .setFooter({ text: t(MSG.evidenceFooter, { thread: message.channel.name }) })
    .setTimestamp();
  await channel.send({ embeds: [embed] });
}
async function updateTierRoles(message, totalAmount) {
  try {
    const member = message.member ?? await message.guild.members.fetch(message.author.id);
    const earned = ROLE_TIERS.filter(tier => totalAmount >= tier.amount).sort((a, b) => a.amount - b.amount);
    if (earned.length === 0) return;
    const highest = earned[earned.length - 1];
    const wanted = REPLACE_LOWER_TIERS ? [highest] : earned;
    const toAdd = wanted.filter(tier => !member.roles.cache.has(tier.roleId));
    const toRemove = REPLACE_LOWER_TIERS
      ? ROLE_TIERS.filter(tier => tier.roleId !== highest.roleId && member.roles.cache.has(tier.roleId))
      : [];
    if (toAdd.length === 0 && toRemove.length === 0) return;
    try {
      if (toAdd.length) await member.roles.add(toAdd.map(tier => tier.roleId), 'ยศอัตโนมัติจากยอดสะสม');
      if (toRemove.length) await member.roles.remove(toRemove.map(tier => tier.roleId), 'ยศอัตโนมัติจากยอดสะสม');
    } catch (error) {
      console.error('Role update failed:', error);
      const channel = await client.channels.fetch(config.logChannelId);
      await channel.send({ embeds: [new EmbedBuilder().setColor(0xe67e22).setTitle(MSG.roleFailTitle)
        .setDescription(t(MSG.roleFailDesc, { userId: message.author.id })).setTimestamp()] });
      return;
    }
    if (toAdd.length) {
      // แจ้งลูกค้าในแชท ticket ของตัวเอง
      // ใช้ชื่อยศเป็นตัวหนังสือธรรมดา ไม่แท็กยศ (แท็กยศในเธรดจะดึงคนอื่นที่มียศนั้นเข้ามาด้วย)
      const roles = toAdd
        .map(tier => `**${message.guild.roles.cache.get(tier.roleId)?.name ?? 'ยศใหม่'}**`)
        .join(', ');
      await message.reply({ embeds: [new EmbedBuilder().setColor(0xf1c40f).setTitle(MSG.roleTitle)
        .setDescription(t(MSG.roleDesc, { roles })).setTimestamp()] }).catch(error => console.error('Role notice failed:', error));
    }
  } catch (error) {
    console.error('Role update error:', error);
  }
}
async function processSlipMessage(message) {
  // Ticket/payment panels are commonly sent by bots, webhooks, or as embeds.
  // They are not customer slips and must never enter slip verification.
  if (message.author.bot || message.webhookId || message.embeds.length > 0 || !isAllowedThread(message.channel)) return;
  if (processedMessageIds.has(message.id)) return;
  processedMessageIds.add(message.id);
  const attachment = [...message.attachments.values()].find(a => imageTypes.has(a.contentType) || /\.(jpe?g|png|gif|webp)$/i.test(a.name || ''));
  if (!attachment) return;
  try {
    await logIncomingEvidence(message, attachment);
    const slip = await verifySlip(attachment);
    const totals = await logSuccessfulSlip(message, attachment, slip);
    await message.reply({ embeds: [successEmbed(slip, totals)] });
    await updateTierRoles(message, totals.userTotal);
  } catch (error) {
    await message.reply({ embeds: [new EmbedBuilder().setColor(0xe74c3c).setTitle(MSG.failTitle).setDescription(error.message).setTimestamp()] });
  }
}
// ดึงโควต้าคงเหลือล่าสุดจากผลตรวจสลิปของ RDCW (ถ้ายังไม่เคยตรวจตั้งแต่เปิดบอท จะแสดงข้อความรอตรวจสลิปแรก)
function rdcwStatus() {
  return {
    quota: latestQuota === null ? MSG.unknown : t(MSG.quotaValue, { n: latestQuota.toLocaleString('th-TH') })
  };
}
async function sendDailySummary() {
  const records = await readRecords();
  const today = new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Bangkok' }).format(new Date());
  const totals = totalSummary(records);
  const channel = await client.channels.fetch(config.logChannelId);
  await channel.send({ embeds: [new EmbedBuilder().setColor(0x5865f2).setTitle(MSG.dailyTitle).setDescription(t(MSG.dailyDesc, {
    date: today, count: totals.todayCount, total: baht(totals.todayTotal), lifetime: baht(totals.lifetimeTotal),
    ...rdcwStatus()
  })).setTimestamp()] });
}

client.once(Events.ClientReady, async ready => {
  console.log(`Ready as ${ready.user.tag}`);
  // ลบคำสั่ง /menu และ /sell ที่เคยลงทะเบียนไว้ออกจากเซิร์ฟเวอร์
  const guild = await client.guilds.fetch(config.guildId);
  await guild.commands.set([]);
  const [hour, minute] = config.dailyTime.split(':');
  cron.schedule(`${minute} ${hour} * * *`, sendDailySummary, { timezone: 'Asia/Bangkok' });
});
client.on(Events.MessageCreate, processSlipMessage);
client.login(process.env.DISCORD_TOKEN);
