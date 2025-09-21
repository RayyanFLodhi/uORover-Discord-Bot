import discord
import re
from zoneinfo import ZoneInfo

BAY_LIST_MESSAGE_ID = 1419065043064197301
# If known, set the channel ID that contains the bay list message to avoid scanning
BAY_LIST_CHANNEL_ID = 1419051454563352668

class BayModal(discord.ui.Modal, title="Bay Watcher"):
    role_field = discord.ui.TextInput(
        label="What is your role on the team? (optional)",
        style=discord.TextStyle.short,
        placeholder="e.g., Mechanical, Electrical, Software, etc.",
        required=False,
        min_length=0,
        max_length=100
    )


    async def on_submit(
        self, 
        interaction: discord.Interaction
    ):
        def strip_number_prefix(name: str) -> str:
            match = re.match(r"^\s*\d+\.\s+(.*)$", name)
            return match.group(1) if match else name

        def rebuild_embed_with_user(embed: discord.Embed, display_name: str, value: str) -> discord.Embed:
            rebuilt = discord.Embed(description=embed.description, color=embed.color)
            replaced = False
            for field in embed.fields:
                base_name = strip_number_prefix(field.name)
                if base_name == display_name:
                    rebuilt.add_field(name=display_name, value=value, inline=field.inline)
                    replaced = True
                else:
                    rebuilt.add_field(name=field.name, value=field.value, inline=field.inline)

            if not replaced:
                rebuilt.add_field(name=display_name, value=value, inline=False)
            return rebuilt

        def renumber_embed_fields(embed: discord.Embed) -> discord.Embed:
            numbered = discord.Embed(description=embed.description, color=embed.color)
            base_fields = [(strip_number_prefix(f.name), f.value, f.inline) for f in embed.fields]
            for index, (base_name, value, inline) in enumerate(base_fields, start=1):
                numbered.add_field(name=f"{index}. {base_name}", value=value, inline=inline)

            count = len(base_fields)
            numbered.title = f"There are {count} People In The Bay"
            return numbered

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

        embed = target_message.embeds[0] if target_message.embeds else discord.Embed(color=0x00ffff)

        eastern = ZoneInfo("America/Toronto")
        submission_time = interaction.created_at.astimezone(eastern)

        role_text = (self.role_field.value or "").strip()
        new_value = f"> Team Role: {role_text}\n" if role_text else "\u200b"

        embed = rebuild_embed_with_user(
            embed=embed,
            display_name=interaction.user.display_name,
            value=new_value
        )

        # Re-number and set the count-based title
        numbered = renumber_embed_fields(embed)

        # Update footer to server name • date (EST)
        date_str = submission_time.strftime("%b %d, %Y")
        if interaction.guild and interaction.guild.icon:
            numbered.set_footer(text=f"{interaction.guild.name} • {date_str}", icon_url=interaction.guild.icon.url)
        else:
            numbered.set_footer(text=f"{interaction.guild.name if interaction.guild else 'Server'} • {date_str}")

        embed = numbered

        await target_message.edit(embed=embed)

        await interaction.response.send_message(
            embed=discord.Embed(
                title="You have entered the bay.",
                color=0x00ffff
            ),
            ephemeral=True
        )