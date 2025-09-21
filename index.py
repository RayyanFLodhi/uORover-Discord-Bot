import os, discord, datetime
from zoneinfo import ZoneInfo
from discord.ext import commands
from discord.ext.commands import Greedy
from discord.object import Object 
from typing import Optional, Literal
from dotenv import load_dotenv

load_dotenv()
BOT_TOKEN = os.getenv("BOT_TOKEN")
token = BOT_TOKEN

class ZiggyBot(commands.Bot):
    def __init__(
        self
    ):
        intents = discord.Intents.default()
        intents.message_content = True
        intents.members = True
        intents.reactions = True
        intents.presences = False
        super().__init__(
            command_prefix=".",
            case_insensitive=True, 
            intents = intents,    
            application_id=1418711728484778088
        )

    async def setup_hook(self):
        for filename in os.listdir('./cogs'):
            if filename.endswith('.py'):
                await bot.load_extension(f'cogs.{filename[:-3]}')
                print(f'cogs.{filename[:-3]} loaded')
        # Register persistent views so buttons do not expire after restarts
        try:
            from cogs.bayWatcher import BayWatcherPanel
            self.add_view(BayWatcherPanel())
        except Exception:
            pass

bot = ZiggyBot()
bot.remove_command("help")
    
@commands.is_owner()
@bot.command()
async def shutdown(ctx):
    await ctx.send("shutting down")
    await bot.pool.close()    
    await bot.close()
    bot.clear()
    
@bot.command()
@commands.is_owner()
async def reload(ctx, args):
    for filename in os.listdir('./cogs'):
        if filename == args:
            await bot.unload_extension(f'cogs.{filename[:-3]}')
            print((f'cogs.{filename[:-3]} unloaded'))
            await bot.load_extension(f'cogs.{filename[:-3]}')
            await ctx.send(f'cogs.{filename[:-3]} loaded')
            print(f'cogs.{filename[:-3]} re-loaded')

@bot.command()
@commands.is_owner()
async def echo(ctx, *, args):
    await ctx.send(f"{args}")

@bot.command()
async def ping(ctx):
    await ctx.send(f"{bot.latency*1000}")

@commands.has_any_role(1190069678148681748, 1190069678136107027, 1190069678136107026, 1160701359625080832, 1115143505216553100, 1115021530628374579)
@bot.command(name="insert_bay_tracker")
async def insert_bay_tracker(ctx):
    embed = discord.Embed(
        title="There are 0 People In The Bay",
        color=0x00ffff
    )

    now_est = datetime.datetime.now(ZoneInfo("America/Toronto"))
    date_str = now_est.strftime("%b %d, %Y")

    if ctx.guild and ctx.guild.icon:
        embed.set_footer(text=f"{ctx.guild.name} • {date_str}", icon_url=ctx.guild.icon.url)
    else:
        embed.set_footer(text=f"{ctx.guild.name if ctx.guild else 'Server'} • {date_str}")

    # embed.footer.icon_url=ctx.guild.icon.url
    await ctx.send(embed=embed)

@bot.command()
@commands.is_owner()
async def sync(ctx, guilds: Greedy[Object], spec: Optional[Literal["~", "*"]] = None):
    if not guilds:
        if spec == "~":
            fmt = await ctx.bot.tree.sync(guild=ctx.guild)   
        elif spec == "*":
            ctx.bot.tree.copy_global_to(guild=ctx.guild)
            fmt = await ctx.bot.tree.sync(guild=ctx.guild)
        else:
            fmt = await ctx.bot.tree.sync()

        await ctx.send(
            f"Synced {len(fmt)} commands {'globally' if spec is None else 'to the current guild.'}"
        )
        return

    fmt = 0
    for guild in guilds:
        try:
            await ctx.bot.tree.sync(guild=guild)
        except discord.HTTPException:
            pass
        else:
            fmt += 1

    await ctx.send(f"Synced the tree to {fmt}/{len(guilds)} guilds.")
    
@bot.command()
@commands.is_owner()
async def embed(ctx):
    await ctx.send(embed=discord.Embed(title="N/A", description="", color=0xff0000))

bot.run(token)
