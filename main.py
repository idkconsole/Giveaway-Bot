import   os
import   sys
import   asyncio                    as a
import   json                       as j
import   discord                    as d
from     discord.ext.commands       import Bot as B

with open("config.json", "r") as f: cfg = j.load(f)

bot = B(
    command_prefix=lambda bot, msg: [],
    intents=d.Intents.all(),
    allowed_mentions=d.AllowedMentions(everyone=False, roles=False, users=True, replied_user=False),
    help_command=None,
    strip_after_prefix=True,
    case_insensitive=True,
    owner_ids=cfg.get("owners", []),
    status=d.Status.dnd,
    activity=d.CustomActivity(name="🎉 making giveaways epic")
)

def _r(): os.execv(sys.executable, ["python"] + sys.argv)

def _pc():
    commands = [
        "╭─ Giveaway Commands",
        "│",
        "├── /giveaway start     → Create new giveaway",
        "├── /giveaway end       → End giveaway early",
        "├── /giveaway list      → Show active giveaways",
        "├── /giveaway notify    → Toggle DM notifications",
        "├── /giveaway reroll    → Reroll giveaway winners",
        "├── /giveaway ping      → Check bot status",
        "├── /giveaway invite    → Get bot invite link",
        "│",
        "╰─"
        ]

@bot.event
async def on_ready():
    try:
        s = await bot.tree.sync()
        _pc()
    except Exception as e:
        print(f"sync failed: {e}")
        _r()

@bot.event
async def on_disconnect(): _r()

@bot.event
async def on_command_error(ctx, e): pass

@bot.event
async def on_error(e, *args): _r()

async def _l():
    for x in os.listdir("cogs"):
        if x.endswith(".py"):
            try:
                await bot.load_extension(f"cogs.{x[:-3]}")
            except Exception as e:
                print(f"failed to load {x}: {e}")
    try:
        await bot.load_extension("jishaku")
        for k in ["NO_DM_TRACEBACK", "HIDE", "NO_UNDERSCORE", "FORCE_PAGINATOR", "RETAIN"]:
            os.environ[f"JISHAKU_{k}"] = "1"
    except:
        print("jishaku not found (optional)")

async def _s():
    async with bot:
        await _l()
        try:
            await bot.start(cfg["token"])
        except d.LoginFailure:
            print("invalid token")
            sys.exit(1)
        except d.HTTPException as e:
            print(f"http error: {e}")
            _r()
        except KeyboardInterrupt:
            print("shutting down gracefully")
            await bot.close()
        except Exception as e:
            print(f"unexpected error: {e}")
            _r()

if __name__ == "__main__":
    try:
        a.run(_s())
    except KeyboardInterrupt:
        print("peace out")
    except Exception as e:
        print(f"catastrophic failure: {e}")
        _r()