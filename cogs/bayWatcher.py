import discord, datetime
from discord import app_commands
from discord.ext import commands
from .bayWatcherModule.bayModal import BayModal, BAY_LIST_MESSAGE_ID, BAY_LIST_CHANNEL_ID

class BayWatcherPanel(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Enter Bay", style=discord.ButtonStyle.green, emoji='🚪', custom_id="persistent_view:enter_bay_button")
    async def enter_button(
        self, 
        interaction: discord.Interaction, 
        button: discord.ui.Button
    ):
        await interaction.response.send_modal(BayModal())

    @discord.ui.button(label="Leave Bay", style=discord.ButtonStyle.red, emoji='🏃‍♂️', custom_id="persistent_view:leave_bay_button")
    async def leave_button(
        self, 
        interaction: discord.Interaction, 
        button: discord.ui.Button
    ):
        try:
            target_message = await interaction.channel.fetch_message(BAY_LIST_MESSAGE_ID)
        except (discord.NotFound, discord.Forbidden, discord.HTTPException):
            await interaction.response.send_message(
                embed=discord.Embed(
                    title="Couldn't update the bay list message. Please contact an admin.",
                    color=0xFF0000
                ),
                ephemeral=True
            )
            return

        if not target_message.embeds:
            await interaction.response.send_message(
                embed=discord.Embed(
                    title="No bay list embed found to update.",
                    color=0xFF0000
                ),
                ephemeral=True
            )
            return

        embed = target_message.embeds[0]

        removed = False
        new_embed = discord.Embed(
            title=embed.title,
            description=embed.description,
            color=embed.color
        )

        import re
        def strip_number_prefix(name: str) -> str:
            m = re.match(r"^\s*\d+\.\s+(.*)$", name)
            return m.group(1) if m else name

        for field in embed.fields:
            if strip_number_prefix(field.name) == interaction.user.display_name:
                removed = True
                continue
            new_embed.add_field(name=field.name, value=field.value, inline=field.inline)

        if removed:
            from zoneinfo import ZoneInfo
            eastern = ZoneInfo("America/Toronto")
            now_est = datetime.datetime.now(eastern)
            date_str = now_est.strftime("%b %d, %Y")
            if interaction.guild and interaction.guild.icon:
                new_embed.set_footer(text=f"{interaction.guild.name} • {date_str}", icon_url=interaction.guild.icon.url)
            else:
                new_embed.set_footer(text=f"{interaction.guild.name if interaction.guild else 'Server'} • {date_str}")
            # Renumber remaining entries and set title to count
            numbered = discord.Embed(description=new_embed.description, color=new_embed.color)
            base_fields = [(strip_number_prefix(f.name), f.value, f.inline) for f in new_embed.fields]
            for idx, (base_name, value, inline) in enumerate(base_fields, start=1):
                numbered.add_field(name=f"{idx}. {base_name}", value=value, inline=inline)
            count = len(base_fields)
            numbered.title = f"There are {count} People In The Bay"
            # Reapply footer to the renumbered embed
            if interaction.guild and interaction.guild.icon:
                numbered.set_footer(text=f"{interaction.guild.name} • {date_str}", icon_url=interaction.guild.icon.url)
            else:
                numbered.set_footer(text=f"{interaction.guild.name if interaction.guild else 'Server'} • {date_str}")

            await target_message.edit(embed=numbered)
            await interaction.response.send_message(
                embed=discord.Embed(
                    title="You have left the bay.",
                    color=0x00ffff
                ),
                ephemeral=True
            )
        else:
            await interaction.response.send_message(
                embed=discord.Embed(
                    title="You were not listed as in the bay.",
                    color=0xFF0000
                ),
                ephemeral=True
            )
             
class BayWatcherCommands(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def _fetch_bay_message(self, interaction: discord.Interaction):
        # Prefer a known channel if configured
        if BAY_LIST_CHANNEL_ID and interaction.guild:
            try:
                channel = interaction.guild.get_channel(BAY_LIST_CHANNEL_ID)
                if channel is None:
                    channel = await interaction.guild.fetch_channel(BAY_LIST_CHANNEL_ID)
                if channel is not None:
                    return await channel.fetch_message(BAY_LIST_MESSAGE_ID)
            except (discord.NotFound, discord.Forbidden, discord.HTTPException):
                pass

        # Try current channel
        try:
            return await interaction.channel.fetch_message(BAY_LIST_MESSAGE_ID)
        except (discord.NotFound, discord.Forbidden, discord.HTTPException):
            pass

        # Fallback: scan text channels in guild
        if interaction.guild is None:
            return None
        for channel in getattr(interaction.guild, "text_channels", []):
            try:
                return await channel.fetch_message(BAY_LIST_MESSAGE_ID)
            except (discord.NotFound, discord.Forbidden, discord.HTTPException):
                continue
        return None

    @app_commands.guilds(1190069678136107018, 1115018604308611182)
    @app_commands.checks.has_any_role(1190069678148681748, 1190069678136107027, 1190069678136107026, 1160701359625080832, 1115143505216553100, 1115021530628374579)
    @app_commands.command(
        name="create_embed",
        description="Creates Bay Watcher Embed")
    async def create_embed(
        self,
        interaction:discord.Interaction
    ):
        watcher_embed = discord.Embed(
            title="Welcome to everyone in the Bay!",
            description="Click 'Enter Bay' to tell everyone you are in the bay!\nClick 'Leave Bay' if you are no longer in the bay.",
            color=0x00ffff
        )

        await interaction.channel.send(
            embed=watcher_embed,
            view=BayWatcherPanel()
        )

    @app_commands.guilds(1190069678136107018, 1115018604308611182)
    @app_commands.checks.has_any_role(1190069678148681748, 1190069678136107027, 1190069678136107026, 1160701359625080832, 1115143505216553100, 1115021530628374579)
    @app_commands.command(
        name="remove_from_bay",
        description="Admin only: remove a user from the bay list"
    )
    @app_commands.describe(user="User to remove from the bay")
    async def remove_from_bay(
        self,
        interaction: discord.Interaction,
        user: discord.Member
    ):
        # Defer immediately to avoid interaction timeout while processing
        try:
            await interaction.response.defer(ephemeral=True)
        except discord.InteractionResponded:
            pass
        # Extra runtime check just in case

        # Fetch the bay list message from the guild (any text channel)
        target_message = await self._fetch_bay_message(interaction)
        if target_message is None:
            await interaction.edit_original_response(
                embed=discord.Embed(
                    title="Couldn't find the bay list message.",
                    description="Ensure BAY_LIST_MESSAGE_ID (and BAY_LIST_CHANNEL_ID if set) are correct.",
                    color=0xFF0000
                )
            )
            return

        if not target_message.embeds:
            await interaction.edit_original_response(
                embed=discord.Embed(
                    title="No bay list embed found to update.",
                    color=0xFF0000
                )
            )
            return

        embed = target_message.embeds[0]

        removed = False
        new_embed = discord.Embed(
            title=embed.title,
            description=embed.description,
            color=embed.color
        )

        # Remove any field whose name matches the target member's display name (ignore numbering)
        import re
        def strip_number_prefix(name: str) -> str:
            m = re.match(r"^\s*\d+\.\s+(.*)$", name)
            return m.group(1) if m else name

        for field in embed.fields:
            if strip_number_prefix(field.name) == user.display_name:
                removed = True
                continue
            new_embed.add_field(name=field.name, value=field.value, inline=field.inline)

        if removed:
            from zoneinfo import ZoneInfo
            eastern = ZoneInfo("America/Toronto")
            now_est = datetime.datetime.now(eastern)
            date_str = now_est.strftime("%b %d, %Y")
            if interaction.guild and interaction.guild.icon:
                new_embed.set_footer(text=f"{interaction.guild.name} • {date_str}", icon_url=interaction.guild.icon.url)
            else:
                new_embed.set_footer(text=f"{interaction.guild.name if interaction.guild else 'Server'} • {date_str}")

            # Renumber remaining entries and set title to count
            numbered = discord.Embed(description=new_embed.description, color=new_embed.color)
            base_fields = [(strip_number_prefix(f.name), f.value, f.inline) for f in new_embed.fields]
            for idx, (base_name, value, inline) in enumerate(base_fields, start=1):
                numbered.add_field(name=f"{idx}. {base_name}", value=value, inline=inline)
            count = len(base_fields)
            numbered.title = f"There are {count} People In The Bay"
            # Reapply footer to the renumbered embed
            if interaction.guild and interaction.guild.icon:
                numbered.set_footer(text=f"{interaction.guild.name} • {date_str}", icon_url=interaction.guild.icon.url)
            else:
                numbered.set_footer(text=f"{interaction.guild.name if interaction.guild else 'Server'} • {date_str}")

            await target_message.edit(embed=numbered)
            await interaction.edit_original_response(
                embed=discord.Embed(
                    title=f"Removed {user.display_name} from the bay.",
                    color=0x00ffff
                )
            )
        else:
            await interaction.edit_original_response(
                embed=discord.Embed(
                    title=f"{user.display_name} was not listed as in the bay.",
                    color=0xFF0000
                )
            )

        
async def setup(bot):
    await bot.add_cog(BayWatcherCommands(bot))