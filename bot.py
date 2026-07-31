import json
import os
import discord
from discord import app_commands
from discord.ext import commands
from dotenv import load_dotenv

# --- LOAD ENVIRONMENT VARIABLES ---
load_dotenv()
BOT_TOKEN = os.getenv("DISCORD_TOKEN")

if not BOT_TOKEN:
    raise ValueError("DISCORD_TOKEN is missing from your .env file!")

# --- SETUP & CONFIGURATION ---
DATA_FILE = "balances.json"

def load_balances():
    """Load user balances from a JSON file."""
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r") as f:
            return json.load(f)
    return {}

def save_balances(data):
    """Save user balances to a JSON file."""
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=4)

def get_balance(user_id: int) -> int:
    """Retrieve balance for a specific user ID."""
    balances = load_balances()
    return balances.get(str(user_id), 0)

def set_balance(user_id: int, amount: int):
    """Set balance for a specific user ID."""
    balances = load_balances()
    balances[str(user_id)] = max(0, amount)  # Prevent negative balances
    save_balances(balances)

# Bot Client Setup
intents = discord.Intents.default()
bot = commands.Bot(command_prefix="!", intents=intents)


@bot.event
async def on_ready():
    print(f"Logged in as {bot.user} (ID: {bot.user.id})")
    try:
        # Sync slash commands globally across all servers
        synced = await bot.tree.sync()
        print(f"Synced {len(synced)} slash command(s).")
    except Exception as e:
        print(f"Failed to sync commands: {e}")


# --- SLASH COMMANDS ---

@bot.tree.command(name="balance", description="Check your balance or another user's balance.")
@app_commands.describe(user="The member whose balance you want to check (optional).")
async def balance(interaction: discord.Interaction, user: discord.Member = None):
    target = user or interaction.user
    user_bal = get_balance(target.id)
    
    embed = discord.Embed(
        title="Wallet Balance",
        description=f"{target.mention} currently has **${user_bal:,}**",
        color=discord.Color.green()
    )
    await interaction.response.send_message(embed=embed)


@bot.tree.command(name="addmoney", description="[Admin Only] Add money to a user's wallet.")
@app_commands.checks.has_permissions(administrator=True)
@app_commands.describe(user="Target member", amount="Amount of money to add")
async def add_money(interaction: discord.Interaction, user: discord.Member, amount: int):
    if amount <= 0:
        await interaction.response.send_message("Amount must be greater than zero.", ephemeral=True)
        return

    current = get_balance(user.id)
    new_balance = current + amount
    set_balance(user.id, new_balance)

    embed = discord.Embed(
        title="Money Added",
        description=f"Added **${amount:,}** to {user.mention}.\nNew balance: **${new_balance:,}**",
        color=discord.Color.gold()
    )
    await interaction.response.send_message(embed=embed)


@bot.tree.command(name="removemoney", description="[Admin Only] Remove money from a user's wallet.")
@app_commands.checks.has_permissions(administrator=True)
@app_commands.describe(user="Target member", amount="Amount of money to remove")
async def remove_money(interaction: discord.Interaction, user: discord.Member, amount: int):
    if amount <= 0:
        await interaction.response.send_message("Amount must be greater than zero.", ephemeral=True)
        return

    current = get_balance(user.id)
    new_balance = max(0, current - amount)
    set_balance(user.id, new_balance)

    embed = discord.Embed(
        title="Money Removed",
        description=f"Deducted **${amount:,}** from {user.mention}.\nNew balance: **${new_balance:,}**",
        color=discord.Color.red()
    )
    await interaction.response.send_message(embed=embed)


# --- ERROR HANDLING ---

@add_money.error
@remove_money.error
async def admin_command_error(interaction: discord.Interaction, error: app_commands.AppCommandError):
    if isinstance(error, app_commands.MissingPermissions):
        await interaction.response.send_message("You must be an Administrator to use this command.", ephemeral=True)
    else:
        await interaction.response.send_message("An unexpected error occurred.", ephemeral=True)


# --- START BOT ---
if __name__ == "__main__":
    bot.run(BOT_TOKEN)
