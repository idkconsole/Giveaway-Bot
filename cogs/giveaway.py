import   json
import   math
import   time
import   random
import   discord
from     typing                    import List
from     discord                   import app_commands
from     discord.ext               import commands, tasks
from     helpers.lister            import PaginationView

class gview(discord.ui.View):
    def __init__(self, gid: str):
        super().__init__(timeout=None)
        self.gid = gid
    
    @discord.ui.button(label="Enter Giveaway", emoji="🎉", style=discord.ButtonStyle.green, custom_id="enter")
    async def enter(self, interaction: discord.Interaction, button: discord.ui.Button):
        await enterga(interaction, self.gid)
    
    @discord.ui.button(label="View Participants", style=discord.ButtonStyle.secondary, custom_id="view")
    async def view(self, interaction: discord.Interaction, button: discord.ui.Button):
        await viewparts(interaction, self.gid)

async def loaddb():
    try:
        import os
        if not os.path.exists("database"):
            os.makedirs("database")
        with open("database/giveaway.json", "r") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}
    except json.JSONDecodeError:
        print("warning: corrupted database file, creating new one")
        return {}
    except Exception as e:
        print(f"error loading database: {e}")
        return {}

async def savedb(data):
    try:
        import os
        if not os.path.exists("database"):
            os.makedirs("database")
        with open("database/giveaway.json", "w") as f:
            json.dump(data, f, indent=2)
    except Exception as e:
        print(f"error saving database: {e}")
        raise

async def parseTime(duration: str) -> int:
    units = {"s": 1, "m": 60, "h": 3600, "d": 86400, "w": 604800}
    if duration[-1] in units:
        return int(duration[:-1]) * units[duration[-1]]
    return int(duration)

async def updatega(bot, gid: str, ga: dict):
    try:
        guild = bot.get_guild(ga["guild"])
        if not guild:
            return
        channel = guild.get_channel(ga["channel"])
        if not channel:
            return
        entry_count = len(ga["entries"])
        embed = discord.Embed(
            title="🎉 " + ga["prize"],
            description=f"**Winners:** {ga['winners']}\n**Entries:** {entry_count}\n**Ends:** <t:{ga['endtime']}:R> (<t:{ga['endtime']}:F>)",
            color=0xff69b4
        )
        host = await bot.fetch_user(ga["host"])
        embed.set_footer(text=f"👑 Hosted by {host.display_name} • React to enter!", icon_url=host.display_avatar.url)
        view = gview(gid)
        try:
            msg = await channel.fetch_message(ga["message"])
            await msg.edit(embed=embed, view=view)
        except:
            pass
    except Exception as e:
        print(f"error updating giveaway: {e}")

async def enterga(interaction: discord.Interaction, gid: str):
    db = await loaddb()
    if gid not in db:
        return await interaction.response.send_message("**Giveaway not found** - This giveaway may have been deleted or expired.", ephemeral=True)
    ga = db[gid]
    uid = str(interaction.user.id)
    if uid in ga["entries"]:
        if ga["entries"][uid] >= ga["max_entries"]:
            return await interaction.response.send_message("**Already entered!** You have reached your maximum entries (1) for this giveaway.", ephemeral=True)
    if uid not in ga["entries"]:
        ga["entries"][uid] = 0
    ga["entries"][uid] += 1
    await savedb(db)
    await updatega(interaction.client, gid, ga)
    embed = discord.Embed(description="🎉 **Success!** You have entered the giveaway!", color=0x00ff88)
    embed.set_footer(text="Good luck! 🍀")
    await interaction.response.send_message(embed=embed, ephemeral=True)

async def viewparts(interaction: discord.Interaction, gid: str):
    db = await loaddb()
    if gid not in db:
        return await interaction.response.send_message("**Giveaway not found** - This giveaway may have been deleted or expired.", ephemeral=True)
    ga = db[gid]
    participants = list(ga["entries"].keys())
    if not participants:
        embed = discord.Embed(title="Giveaway Participants", description="No participants yet... be the first to join!", color=0xffa500)
        return await interaction.response.send_message(embed=embed, ephemeral=True)
    pages = math.ceil(len(participants) / 10)
    embeds = []
    for page in range(pages):
        start_idx = page * 10
        end_idx = min(start_idx + 10, len(participants))
        page_participants = participants[start_idx:end_idx]
        plist = "\n".join([f"`[{start_idx + i + 1}]` <@{uid}>" for i, uid in enumerate(page_participants)])
        embed = discord.Embed(
            title="Giveaway Participants",
            description=plist,
            color=0x00d4ff
        )
        embed.set_footer(text=f"Total: {len(participants)} participants • Page {page + 1}/{pages}")
        embeds.append(embed)
    if len(embeds) == 1:
        await interaction.response.send_message(embed=embeds[0], ephemeral=True)
    else:
        await interaction.response.defer(ephemeral=True)

        class ctx_mock:
            def __init__(self, interaction):
                self.interaction = interaction
            
            async def send(self, **kwargs):
                await self.interaction.followup.send(**kwargs, ephemeral=True)
        
        ctx = ctx_mock(interaction)
        paginator = PaginationView(embeds, ctx)
        await paginator.start(ctx)

class give(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.checker.start()
    
    async def cog_unload(self):
        self.checker.cancel()
    
    giveaway = app_commands.Group(name="giveaway", description="giveaway commands")
    
    @giveaway.command(name="start", description="create a new giveaway with duration, winners count and prize")
    @app_commands.describe(
        duration="how long the giveaway runs (1m, 1h, 1d, 1w)",
        winners="number of winners to select",
        prize="what prize the winners will receive"
    )
    @app_commands.guild_only()
    @app_commands.checks.has_permissions(administrator=True)
    @app_commands.checks.bot_has_permissions(send_messages=True, embed_links=True, use_external_emojis=True, manage_messages=True)
    @app_commands.checks.cooldown(1, 30, key=lambda i: (i.guild_id, i.user.id))
    async def start(self, interaction: discord.Interaction, duration: str, winners: int, prize: str):
        if not interaction.guild or not interaction.channel:
            return await interaction.response.send_message("command must be used in a server", ephemeral=True)
        if len(prize.strip()) == 0:
            return await interaction.response.send_message("prize cannot be empty", ephemeral=True)
        if len(prize) > 100:
            return await interaction.response.send_message("prize description must be 100 characters or less", ephemeral=True)
        if winners > 50:
            return await interaction.response.send_message("maximum 50 winners allowed", ephemeral=True)
        try:
            secs = await parseTime(duration)
        except ValueError:
            return await interaction.response.send_message("invalid duration format. use: 1m, 1h, 1d, 1w", ephemeral=True)
        except:
            return await interaction.response.send_message("invalid duration format", ephemeral=True)
        if secs < 10:
            return await interaction.response.send_message("duration must be at least 10 seconds", ephemeral=True)
        if secs > 2419200:
            return await interaction.response.send_message("duration cannot exceed 4 weeks", ephemeral=True)
        if winners < 1:
            return await interaction.response.send_message("winners must be at least 1", ephemeral=True)
        endtime = int(time.time()) + secs
        gid = f"{interaction.guild.id}_{interaction.channel.id}_{int(time.time())}"
        db = await loaddb()
        active_count = sum(1 for ga in db.values() if isinstance(ga, dict) and ga.get("guild") == interaction.guild.id and not ga.get("ended", False))
        if active_count >= 10:
            return await interaction.response.send_message("too many active giveaways in this server (max 10)", ephemeral=True)
        db[gid] = {
            "guild": interaction.guild.id,
            "channel": interaction.channel.id,
            "host": interaction.user.id,
            "prize": prize,
            "winners": winners,
            "endtime": endtime,
            "entries": {},
            "max_entries": 1,
            "ended": False
        }
        await savedb(db)
        embed = discord.Embed(
            title="🎉 " + prize + " 🎉",
            description=f"**Winners:** {winners}\n**Entries:** 0\n**Ends:** <t:{endtime}:R> (<t:{endtime}:F>)",
            color=0xff69b4
        )
        embed.set_footer(text=f"👑 Hosted by {interaction.user.display_name} • React to enter!", icon_url=interaction.user.display_avatar.url)
        view = gview(gid)
        await interaction.response.send_message(embed=embed, view=view)
        msg = await interaction.original_response()
        db[gid]["message"] = msg.id
        await savedb(db)

    @giveaway.command(name="end", description="manually end a giveaway early using its message id")
    @app_commands.describe(
        message_id="the message id of the giveaway you want to end"
    )
    @app_commands.guild_only()
    @app_commands.checks.has_permissions(administrator=True)
    @app_commands.checks.bot_has_permissions(send_messages=True, embed_links=True, manage_messages=True)
    @app_commands.checks.cooldown(1, 10, key=lambda i: (i.guild_id, i.user.id))
    async def end(self, interaction: discord.Interaction, message_id: str):
        if not interaction.guild or not interaction.channel:
            return await interaction.response.send_message("command must be used in a server", ephemeral=True)
        try:
            target_msg_id = int(message_id)
        except:
            return await interaction.response.send_message(f"{interaction.user.mention} invalid message id format", ephemeral=True)
        db = await loaddb()
        found_giveaway = None
        for gid, ga in db.items():
            if ga.get("message") == target_msg_id and not ga.get("ended", False):
                found_giveaway = (gid, ga)
                break
        if not found_giveaway:
            return await interaction.response.send_message(f"{interaction.user.mention} no giveaway found with that message id", ephemeral=True)
        gid, ga = found_giveaway
        await self.endga(gid, ga, db)
        await interaction.response.send_message("ended giveaway successfully", ephemeral=True)
    
    @giveaway.command(name="notify", description="toggle dm notifications for giveaway winners")
    @app_commands.describe(
        enabled="enable or disable dm notifications to winners"
    )
    @app_commands.guild_only()
    @app_commands.checks.has_permissions(administrator=True)
    @app_commands.checks.bot_has_permissions(send_messages=True)
    @app_commands.checks.cooldown(1, 5, key=lambda i: (i.guild_id, i.user.id))
    async def notify(self, interaction: discord.Interaction, enabled: bool):
        if not interaction.guild:
            return await interaction.response.send_message("command must be used in a server", ephemeral=True)
        db = await loaddb()
        if "settings" not in db:
            db["settings"] = {}
        guild_id = str(interaction.guild.id)
        if guild_id not in db["settings"]:
            db["settings"][guild_id] = {}
        db["settings"][guild_id]["dm_winners"] = enabled
        await savedb(db)
        status = "enabled" if enabled else "disabled"
        await interaction.response.send_message(f"dm notifications for winners {status}", ephemeral=True)
    
    @giveaway.command(name="reroll", description="reroll winners of an ended giveaway")
    @app_commands.describe(
        message_id="the message id of the giveaway to reroll",
        winners="number of new winners to select (optional, defaults to 1)"
    )
    @app_commands.guild_only()
    @app_commands.checks.has_permissions(administrator=True)
    @app_commands.checks.bot_has_permissions(send_messages=True, embed_links=True, manage_messages=True)
    @app_commands.checks.cooldown(1, 15, key=lambda i: (i.guild_id, i.user.id))
    async def reroll(self, interaction: discord.Interaction, message_id: str, winners: int = 1):
        if not interaction.guild or not interaction.channel:
            return await interaction.response.send_message("command must be used in a server", ephemeral=True)
        if winners > 50:
            return await interaction.response.send_message("maximum 50 winners allowed", ephemeral=True)
        try:
            target_msg_id = int(message_id)
        except:
            return await interaction.response.send_message(f"{interaction.user.mention} invalid message id format", ephemeral=True)
        if winners < 1:
            return await interaction.response.send_message("winners must be at least 1", ephemeral=True)
        db = await loaddb()
        found_giveaway = None
        for gid, ga in db.items():
            if ga.get("message") == target_msg_id and ga.get("ended", False):
                found_giveaway = (gid, ga)
                break
        if not found_giveaway:
            return await interaction.response.send_message(f"{interaction.user.mention} no ended giveaway found with that message id", ephemeral=True)
        gid, ga = found_giveaway
        participants = list(ga["entries"].keys())
        if not participants:
            return await interaction.response.send_message("no participants to reroll from", ephemeral=True)
        if len(participants) < winners:
            new_winners = participants
        else:
            new_winners = random.sample(participants, winners)
        ga["winners"] = new_winners
        await savedb(db)
        try:
            guild = self.bot.get_guild(ga["guild"])
            channel = guild.get_channel(ga["channel"])
            wlist = "\n".join([f"{i+1}. <@{uid}>" for i, uid in enumerate(new_winners)])
            embed = discord.Embed(
                title="Giveaway Rerolled!",
                description=f"🏆 **Prize:** {ga['prize']}\n\n🎉 **New Winners:**\n{wlist}",
                color=0x00ff88
            )
            try:
                msg = await channel.fetch_message(ga["message"])
                await msg.edit(embed=embed, view=None)
            except:
                pass
            await channel.send(f"**Giveaway Rerolled!** Congratulations {', '.join([f'<@{uid}>' for uid in new_winners])}! You won the **{ga['prize']}**! 🎉")
            dm_enabled = False
            if "settings" in db:
                guild_settings = db["settings"].get(str(ga["guild"]), {})
                dm_enabled = guild_settings.get("dm_winners", False)
            if dm_enabled:
                for winner_id in new_winners:
                    try:
                        user = await self.bot.fetch_user(int(winner_id))
                        dm_embed = discord.Embed(
                            title="You Won a Giveaway!",
                            description=f"🎉 **Congratulations!** You won **{ga['prize']}** (rerolled)",
                            color=0x00ff88
                        )
                        dm_embed.add_field(
                            name="🏠 Server",
                            value=guild.name,
                            inline=True
                        )
                        dm_embed.add_field(
                            name="💬 Channel",
                            value=f"<#{ga['channel']}>",
                            inline=True
                        )
                        dm_embed.set_footer(text="🎉 Congratulations on your win! Enjoy your prize!")
                        await user.send(f"**Congratulations** <@{winner_id}>! You won **{ga['prize']}**! 🎉", embed=dm_embed)
                    except:
                        pass
            await interaction.response.send_message(f"rerolled {winners} new winner(s) successfully", ephemeral=True)
        except Exception as e:
            print(f"error rerolling giveaway: {e}")
            await interaction.response.send_message("error occurred while rerolling", ephemeral=True)
    
    @giveaway.command(name="ping", description="check if the bot is online and responsive")
    @app_commands.checks.cooldown(3, 10, key=lambda i: i.user.id)
    async def ping(self, interaction: discord.Interaction):
        await interaction.response.send_message("🎉 **Pong!** Bot is online and ready!", ephemeral=True)
    
    @giveaway.command(name="invite", description="get the bot invite link to add me to your server")
    @app_commands.checks.cooldown(2, 30, key=lambda i: i.user.id)
    async def invite(self, interaction: discord.Interaction):
        bot_id = self.bot.user.id
        invite_link = f"https://discord.com/oauth2/authorize?client_id={bot_id}&permissions=268528704&integration_type=0&scope=bot+applications.commands"
        embed = discord.Embed(
            title="Add Me To Your Server!",
            description="Ready for epic giveaways? Click the button below!\n\n✨ **What I Do:**\n• 🎉 Create giveaways easily\n• 🏆 Pick winners automatically\n• 💬 DM notifications\n• 👥 Track participants",
            color=0x00ff88
        )
        embed.set_footer(text="🎉 GiveawayBot - Making giveaways fun and fair!")
        
        class inviteview(discord.ui.View):
            def __init__(self, invite_url):
                super().__init__(timeout=None)
                self.add_item(discord.ui.Button(label="Add To Server", style=discord.ButtonStyle.link, url=invite_url))
        await interaction.response.send_message(embed=embed, view=inviteview(invite_link), ephemeral=True)
    
    @giveaway.command(name="list", description="show all active giveaways in this server")
    @app_commands.guild_only()
    @app_commands.checks.cooldown(3, 15, key=lambda i: (i.guild_id, i.user.id))
    async def list(self, interaction: discord.Interaction):
        if not interaction.guild:
            return await interaction.response.send_message("command must be used in a server", ephemeral=True)
        db = await loaddb()
        active_giveaways = []
        for gid, ga in db.items():
            if not isinstance(ga, dict) or gid == "settings":
                continue
            if ga.get("guild") == interaction.guild.id and not ga.get("ended", False):
                active_giveaways.append((gid, ga))
        if not active_giveaways:
            embed = discord.Embed(
                title="Active Giveaways",
                description="There are no giveaways currently running!",
                color=0xffa500
            )
            embed.set_footer(text="Use /giveaway start to create one!")
            return await interaction.response.send_message(embed=embed, ephemeral=True)
        giveaway_list = []
        for i, (gid, ga) in enumerate(active_giveaways[:10], 1):
            entry_count = len(ga["entries"])
            channel_mention = f"<#{ga['channel']}>"
            giveaway_list.append(
                f"`{i}.` **{ga['prize']}**\n"
                f"   🏆 Winners: {ga['winners']} | 📝 Entries: {entry_count}\n"
                f"   💬 Channel: {channel_mention} | ⏰ Ends: <t:{ga['endtime']}:R>"
            )
        embed = discord.Embed(
            title="🎉 Active Giveaways",
            description="\n\n".join(giveaway_list),
            color=0x00d4ff
        )
        embed.set_footer(text=f"Showing {len(active_giveaways)} active giveaway(s) in this server")
        await interaction.response.send_message(embed=embed, ephemeral=True)
    
    async def cog_app_command_error(self, interaction: discord.Interaction, error: app_commands.AppCommandError):
        if isinstance(error, app_commands.CommandOnCooldown):
            if error.retry_after < 60:
                time_left = f"{error.retry_after:.1f} seconds"
            elif error.retry_after < 3600:
                time_left = f"{error.retry_after/60:.1f} minutes"
            else:
                time_left = f"{error.retry_after/3600:.1f} hours"
            await interaction.response.send_message(
                f"command is on cooldown. try again in {time_left}",
                ephemeral=True
            )
        elif isinstance(error, app_commands.MissingPermissions):
            missing = ", ".join(error.missing_permissions)
            await interaction.response.send_message(
                f"you need these permissions: {missing}",
                ephemeral=True
            )
        elif isinstance(error, app_commands.BotMissingPermissions):
            missing = ", ".join(error.missing_permissions)
            await interaction.response.send_message(
                f"bot is missing required permissions: {missing}",
                ephemeral=True
            )
        elif isinstance(error, app_commands.NoPrivateMessage):
            await interaction.response.send_message(
                "this command can only be used in servers",
                ephemeral=True
            )
        elif isinstance(error, app_commands.TransformerError):
            await interaction.response.send_message(
                "invalid input format. please check your command parameters",
                ephemeral=True
            )
        elif isinstance(error, app_commands.CommandInvokeError):
            await interaction.response.send_message(
                "an internal error occurred. please try again later",
                ephemeral=True
            )
            print(f"command invoke error: {error.original}")
        else:
            if not interaction.response.is_done():
                await interaction.response.send_message(
                    "an unexpected error occurred",
                    ephemeral=True
                )
            print(f"unhandled command error: {type(error).__name__}: {error}")
    
    @tasks.loop(seconds=1)
    async def checker(self):
        try:
            db = await loaddb()
            now = int(time.time())
            for gid, ga in list(db.items()):
                if not isinstance(ga, dict) or gid == "settings":
                    continue
                if ga.get("ended", False) or ga.get("endtime", 0) > now:
                    continue
                await self.endga(gid, ga, db)
        except Exception as e:
            print(f"error in checker task: {e}")
    
    async def endga(self, gid: str, ga: dict, db: dict):
        try:
            guild = self.bot.get_guild(ga["guild"])
            if not guild:
                return
            channel = guild.get_channel(ga["channel"])
            if not channel:
                return
            participants = list(ga["entries"].keys())
            if len(participants) < ga["winners"]:
                winners = participants
            else:
                winners = random.sample(participants, ga["winners"])
            ga["ended"] = True
            ga["winners"] = winners
            await savedb(db)
            dm_enabled = False
            if "settings" in db:
                guild_settings = db["settings"].get(str(ga["guild"]), {})
                dm_enabled = guild_settings.get("dm_winners", False)
            if winners:
                wlist = "\n".join([f"{i+1}. <@{uid}>" for i, uid in enumerate(winners)])
                embed = discord.Embed(
                    title="Giveaway Ended!",
                    description=f"🏆 **Prize:** {ga['prize']}\n\n🎉 **Winners:**\n{wlist}",
                    color=0x00ff88
                )
                try:
                    msg = await channel.fetch_message(ga["message"])
                    await msg.edit(embed=embed, view=None)
                except:
                    pass
                await channel.send(f"**Giveaway Ended!** Congratulations {', '.join([f'<@{uid}>' for uid in winners])}! You won the **{ga['prize']}**! 🎉")
                if dm_enabled:
                    for winner_id in winners:
                        try:
                            user = await self.bot.fetch_user(int(winner_id))
                            dm_embed = discord.Embed(
                                title="You Won a Giveaway!",
                                description=f"🎉 **Congratulations!** You won **{ga['prize']}**",
                                color=0x00ff88
                            )
                            dm_embed.add_field(
                                name="🏠 Server",
                                value=guild.name,
                                inline=True
                            )
                            dm_embed.add_field(
                                name="💬 Channel",
                                value=f"<#{ga['channel']}>",
                                inline=True
                            )
                            dm_embed.set_footer(text="🎉 Congratulations on your win! Enjoy your prize!")
                            await user.send(f"**Congratulations** <@{winner_id}>! You won **{ga['prize']}**! 🎉", embed=dm_embed)
                        except:
                            pass
            else:
                embed = discord.Embed(
                    title="Giveaway Ended",
                    description=f"🏆 **Prize:** {ga['prize']}\n🚫 **Winners:** None (no participants)",
                    color=0xff6b6b
                )
                try:
                    msg = await channel.fetch_message(ga["message"])
                    await msg.edit(embed=embed, view=None)
                except:
                    pass
        except Exception as e:
            print(f"error ending giveaway: {e}")

async def setup(bot):
    await bot.add_cog(give(bot))
    bot.add_view(gview("placeholder"))