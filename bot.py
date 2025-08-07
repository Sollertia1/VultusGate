import discord
from discord.ext import commands, tasks
from discord import app_commands
from utils.xrpl_utils import get_vultus_balance
from config import DISCORD_TOKEN, GUILD_ID, VULTUS_THRESHOLDS
import sqlite3

intents = discord.Intents.default()
intents.members = True
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)
tree = bot.tree

# ─── SQLite DB ─────────────────────
conn = sqlite3.connect("verified_users.db")
c = conn.cursor()
c.execute("""
    CREATE TABLE IF NOT EXISTS verified_users (
        user_id TEXT PRIMARY KEY,
        wallet TEXT NOT NULL
    )
""")
conn.commit()

# ─── Verify Button ─────────────────
class VerifyButtonView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
        self.add_item(discord.ui.Button(
            label="🔐 Verify Wallet",
            style=discord.ButtonStyle.primary,
            custom_id="verify_button"
        ))

@bot.event
async def on_ready():
    print(f"✅ Logged in as {bot.user}")
    await tree.sync(guild=discord.Object(id=GUILD_ID))
    send_daily_reverification.start()

# ─── /verify Slash Command ─────────
@tree.command(name="verify", description="Verify your wallet and get access", guild=discord.Object(id=GUILD_ID))
async def slash_verify(interaction: discord.Interaction, wallet: str):
    await interaction.response.defer(ephemeral=True)

    if not wallet.startswith("r") or len(wallet) < 25 or len(wallet) > 35:
        embed = discord.Embed(
            title="❌ Invalid Wallet",
            description="Please enter a valid XRPL wallet address (starts with `r` and is ~25–35 characters).",
            color=0xFF0000
        )
        await interaction.followup.send(embed=embed, ephemeral=True)
        return

    balance = await get_vultus_balance(wallet)

    if balance == -1.0:
        await interaction.followup.send("⚠️ Could not reach XRPL network. Please try again shortly.", ephemeral=True)
        return

    if balance == 0:
        embed = discord.Embed(
            title="🔍 Wallet Verified",
            description=f"`{wallet}` does not hold any $VULTUS.\nPlease double-check your holdings.",
            color=0xFF9900
        )
        await interaction.followup.send(embed=embed, ephemeral=True)
        return

    member = interaction.user
    guild = interaction.guild

    role_name = None
    for name, threshold in VULTUS_THRESHOLDS.items():
        if balance >= threshold:
            role_name = name

    if role_name:
        role = discord.utils.get(guild.roles, name=role_name)
        if role:
            await member.add_roles(role)
            embed = discord.Embed(
                title="✅ Verification Successful",
                description=(
                    f"Wallet: `{wallet}`\n"
                    f"$VULTUS Balance: **{balance:,.0f}**\n"
                    f"Assigned Role: **{role.name}**"
                ),
                color=0x00FF88
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            with sqlite3.connect("verified_users.db") as conn:
                c = conn.cursor()
                c.execute("REPLACE INTO verified_users (user_id, wallet) VALUES (?, ?)", (str(member.id), wallet))
                conn.commit()
        else:
            await interaction.followup.send(f"⚠️ Role **{role_name}** not found. Please contact an admin.", ephemeral=True)
    else:
        await interaction.followup.send("⚠️ Your balance did not meet any role thresholds.", ephemeral=True)

# ─── Admin Button Deploy ───────────
@bot.command()
@commands.has_permissions(administrator=True)
async def send_verify_button(ctx):
    view = VerifyButtonView()
    await ctx.send(
        "**Click the button below to begin your verification process.**",
        view=view
    )

# ─── Button Handler ────────────────
@bot.event
async def on_interaction(interaction: discord.Interaction):
    if interaction.type == discord.InteractionType.component and interaction.data.get("custom_id") == "verify_button":
        try:
            await interaction.user.send("Please use `/verify <wallet>` here or in the server to verify your XRPL wallet.")
            await interaction.response.send_message("📩 Check your DMs to verify your wallet.", ephemeral=True)
        except discord.Forbidden:
            await interaction.response.send_message("❌ I can't DM you. Please enable DMs and try again.", ephemeral=True)

# ─── Daily Reverification ──────────
@tasks.loop(hours=24)
async def send_daily_reverification():
    print("🔁 Running auto reverification...")
    guild = bot.get_guild(GUILD_ID)
    if not guild:
        print("⚠️ Guild not found.")
        return

    with sqlite3.connect("verified_users.db") as conn:
        c = conn.cursor()
        c.execute("SELECT user_id, wallet FROM verified_users")
        users = c.fetchall()

    for user_id, wallet in users:
        member = guild.get_member(int(user_id))
        if not member:
            continue

        balance = await get_vultus_balance(wallet)
        if balance == -1.0:
            print(f"⚠️ Could not check {wallet}. Skipping.")
            continue

        matched_role = None
        for role_name, threshold in VULTUS_THRESHOLDS.items():
            if balance >= threshold:
                matched_role = discord.utils.get(guild.roles, name=role_name)
                break

        if matched_role:
            for role in member.roles:
                if role.name in VULTUS_THRESHOLDS:
                    await member.remove_roles(role)
            await member.add_roles(matched_role)
            print(f"✅ Updated {member.name} to {matched_role.name}")

# ─── Message Handler ───────────────
@bot.event
async def on_message(message):
    if message.author == bot.user:
        return
    await bot.process_commands(message)

# ─── Launch ────────────────────────
bot.run(DISCORD_TOKEN)
