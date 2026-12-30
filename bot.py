"""بوت سيرفر HaJi ALSHKA | discord.py 2.x
بعد التشغيل اكتب مرة وحدة: @البوت panels
"""
import os
from urllib.parse import urlparse

import discord
from discord import app_commands
from discord.ext import commands

STAFF = ["👑 الحجي | Owner", "🛡️ الإدارة | Admin", "⚔️ المشرفين | Moderator"]
CREATORS = ["🌟 صانع مميز | Featured Creator", "🎥 صانع محتوى | Creator",
            "🟢 Kick Creator", "🎵 TikTok Creator", "▶️ YouTube Creator"]
SELF_ROLES = ["🔔 Kick Alerts", "🔔 TikTok Alerts", "🔔 YouTube Alerts"]
FOLLOWER = "🎮 المتابعين | Follower"

CH_VERIFY = "✅┃التحقق・verify"
CH_ROLES = "🎭┃اختار-رتبك・roles"
CH_TICKET = "🎫┃تذكرة・ticket"
CH_APPLY = "📝┃التقديم・apply"
CH_STAFF = "🛠️┃شات-الإدارة・staff"
CH_CREATE_VOICE = "➕┃سوي-روم・create"
TEMP = "⏳・"

PLATFORMS = {  # المنصة: (روم البث، رتبة الإشعار، النطاق)
    "Kick": ("🟢┃بث-كك・kick-live", "🔔 Kick Alerts", "kick.com"),
    "TikTok": ("🔴┃بث-تيك・tiktok-live", "🔔 TikTok Alerts", "tiktok.com"),
    "YouTube": ("📡┃بث-يوتيوب・youtube-live", "🔔 YouTube Alerts", "youtube.com"),
}


def has_any(member, names):
    return any(r.name in names for r in member.roles)


async def reply(interaction, text):
    await interaction.response.send_message(text, ephemeral=True)


async def clean_temp(guild):
    """يمسح الرومات المؤقتة الفارغة التي بقيت بعد إعادة التشغيل"""
    for room in guild.voice_channels:
        if room.name.startswith(TEMP) and not room.members:
            try:
                await room.delete()
            except discord.HTTPException as e:
                print("clean_temp:", e)


async def toggle_role(interaction, name):
    role = discord.utils.get(interaction.guild.roles, name=name)
    if role is None:
        return await reply(interaction, "❌ الرتبة غير موجودة.")
    if role in interaction.user.roles:
        await interaction.user.remove_roles(role)
        return await reply(interaction, f"➖ انشالت رتبة {name}")
    await interaction.user.add_roles(role)
    await reply(interaction, f"➕ أخذت رتبة {name}")


class Verify(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="✅ تحقق | Verify", style=discord.ButtonStyle.success, custom_id="verify")
    async def verify(self, interaction, button):
        role = discord.utils.get(interaction.guild.roles, name=FOLLOWER)
        if role is None:
            return await reply(interaction, "❌ الرتبة غير موجودة.")
        await interaction.user.add_roles(role)
        await reply(interaction, "✅ هلا بيك!")


class RoleButton(discord.ui.Button):
    def __init__(self, name):
        super().__init__(label=name, custom_id=f"role:{name}")
        self.role_name = name

    async def callback(self, interaction):
        await toggle_role(interaction, self.role_name)


class Roles(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
        for name in SELF_ROLES:
            self.add_item(RoleButton(name))


class CloseTicket(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="🔒 إغلاق | Close", style=discord.ButtonStyle.danger, custom_id="close")
    async def close(self, interaction, button):
        owner = interaction.channel.topic == str(interaction.user.id)
        if not (owner or has_any(interaction.user, STAFF)):
            return await reply(interaction, "❌ ما عندك صلاحية.")
        await interaction.channel.delete()


class Ticket(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="🎫 افتح تذكرة | Open ticket", style=discord.ButtonStyle.primary, custom_id="ticket")
    async def open(self, interaction, button):
        await interaction.response.defer(ephemeral=True)
        guild, user = interaction.guild, interaction.user
        category = interaction.channel.category
        old = discord.utils.get(category.text_channels, topic=str(user.id))
        if old:
            return await interaction.followup.send(f"عندك تذكرة: {old.mention}", ephemeral=True)
        allow = discord.PermissionOverwrite(view_channel=True, send_messages=True)
        ow = {guild.default_role: discord.PermissionOverwrite(view_channel=False),
              user: allow, guild.me: allow}
        ow.update({r: allow for r in guild.roles if r.name in STAFF})
        channel = await category.create_text_channel(
            f"ticket-{user.id}", topic=str(user.id), overwrites=ow)
        await channel.send(f"{user.mention} اكتب مشكلتك وراح ترد عليك الإدارة.", view=CloseTicket())
        await interaction.followup.send(f"✅ {channel.mention}", ephemeral=True)


class ApplyForm(discord.ui.Modal, title="تقديم صانع محتوى"):
    name = discord.ui.TextInput(label="الاسم | Name", max_length=60)
    platform = discord.ui.TextInput(label="المنصة | Platform", max_length=40)
    link = discord.ui.TextInput(label="رابط القناة | Channel link", max_length=200)
    content = discord.ui.TextInput(label="نوع المحتوى | Content", style=discord.TextStyle.paragraph, max_length=500)

    async def on_submit(self, interaction):
        staff = discord.utils.get(interaction.guild.text_channels, name=CH_STAFF)
        if staff is None:
            return await reply(interaction, "❌ روم الإدارة غير موجود.")
        await staff.send(
            f"📝 طلب من {interaction.user.mention}\nالاسم: {self.name}\nالمنصة: {self.platform}\n"
            f"الرابط: {self.link}\nالمحتوى: {self.content}",
            allowed_mentions=discord.AllowedMentions.none())
        await reply(interaction, "✅ وصل طلبك للإدارة.")


class Apply(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="📝 قدّم هنا | Apply", style=discord.ButtonStyle.primary, custom_id="apply")
    async def apply(self, interaction, button):
        await interaction.response.send_modal(ApplyForm())


class Bot(commands.Bot):
    async def setup_hook(self):
        for view in (Verify(), Roles(), Ticket(), CloseTicket(), Apply()):
            self.add_view(view)


bot = Bot(command_prefix=commands.when_mentioned, intents=discord.Intents.default())


@bot.tree.command(name="live", description="أعلن عن بثك")
@app_commands.guild_only()
@app_commands.checks.cooldown(3, 600)
@app_commands.choices(platform=[app_commands.Choice(name=p, value=p) for p in PLATFORMS])
async def live(interaction: discord.Interaction, platform: app_commands.Choice[str], link: str):
    if not has_any(interaction.user, CREATORS + STAFF):
        return await reply(interaction, "❌ هذا الأمر لصناع المحتوى.")
    channel_name, role_name, domain = PLATFORMS[platform.value]
    url = urlparse(link)
    host = (url.hostname or "").lower()
    if url.scheme != "https" or not (host == domain or host.endswith("." + domain)) or " " in link:
        return await reply(interaction, f"❌ دز رابط يبدي بـ https من {domain}")
    channel = discord.utils.get(interaction.guild.text_channels, name=channel_name)
    role = discord.utils.get(interaction.guild.roles, name=role_name)
    if channel is None or role is None:
        return await reply(interaction, "❌ الروم أو الرتبة غير موجودة.")
    await channel.send(
        f"{role.mention} 🔴 {interaction.user.mention} فتح بث على {platform.value}!\n{link}",
        allowed_mentions=discord.AllowedMentions(roles=[role], users=False, everyone=False))
    await reply(interaction, "✅ انعلن بثك.")


@bot.event
async def on_ready():
    print(f"البوت شغال: {bot.user}")
    for guild in bot.guilds:
        await clean_temp(guild)
    await bot.change_presence(activity=discord.Activity(
        type=discord.ActivityType.watching, name="HaJi ALSHKA"))


@bot.tree.error
async def on_app_error(interaction, error):
    print("slash:", repr(error))
    if isinstance(error, app_commands.CommandOnCooldown):
        text = f"⏳ انتظر {int(error.retry_after // 60) + 1} دقيقة."
    else:
        text = "❌ صار خطأ، بلّغ الإدارة."
    if interaction.response.is_done():
        await interaction.followup.send(text, ephemeral=True)
    else:
        await reply(interaction, text)


@bot.event
async def on_command_error(ctx, error):
    print("command:", repr(error))
    if not isinstance(error, commands.CommandNotFound):
        await ctx.send("❌ ما تنفذ الأمر. تأكد من صلاحياتك وصلاحيات البوت.")


@bot.command()
@commands.guild_only()
@commands.has_permissions(administrator=True)
async def panels(ctx):
    """ينشر الأزرار ويفعّل أمر /live (شغّله مرة وحدة)"""
    panels_list = [
        (CH_VERIFY, "اضغط حتى تاخذ رتبة المتابعين:", Verify()),
        (CH_ROLES, "اختار إشعارات البث اللي تريدها:", Roles()),
        (CH_TICKET, "تحتاج مساعدة؟", Ticket()),
        (CH_APPLY, "تريد تصير صانع محتوى؟", Apply()),
    ]
    missing = []
    for name, text, view in panels_list:
        channel = discord.utils.get(ctx.guild.text_channels, name=name)
        if channel:
            # نمسح لوحة البوت القديمة حتى ما تتكرر
            async for message in channel.history(limit=50):
                if message.author == ctx.guild.me and message.components:
                    await message.delete()
            await channel.send(text, view=view)
        else:
            missing.append(name)
    bot.tree.copy_global_to(guild=ctx.guild)
    await bot.tree.sync(guild=ctx.guild)
    await ctx.send("✅ تم." + (" رومات ناقصة: " + "، ".join(missing) if missing else ""))


@bot.event
async def on_voice_state_update(member, before, after):
    if after.channel and after.channel.name == CH_CREATE_VOICE:
        category = after.channel.category
        ow = dict(category.overwrites) if category else {}
        ow[member] = discord.PermissionOverwrite(manage_channels=True, move_members=True, connect=True)
        room = await member.guild.create_voice_channel(
            f"{TEMP}{member.display_name}"[:100], category=category, overwrites=ow)
        try:
            await member.move_to(room)
        except discord.HTTPException:
            await room.delete()
    old = before.channel
    if old and old != after.channel and old.name.startswith(TEMP) and not old.members:
        try:
            await old.delete()
        except discord.NotFound:
            pass


if __name__ == "__main__":
    bot.run(os.environ["DISCORD_TOKEN"])
