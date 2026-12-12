#### ----- Imports ----- ####
# For Security & Dotenv
from dotenv import load_dotenv
from os import getenv
import json
import asyncio
# For Run System Commands
from subprocess import run, getoutput, TimeoutExpired
import html

# For Telegram Connection
from telegram import Update
from telegram.constants import ChatAction
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    filters,
    ContextTypes,
)
# HTTPXRequest for Proxy support
from telegram.request import HTTPXRequest

#for screenshot
import io
from mss import MSS
from PIL import Image
#for os command and sysinfo
import platform

#for sysinfo
import psutil
from datetime import datetime

#### ----- Load CONSTANTS from .env ----- ####
load_dotenv()
# --- Get Allowed USER IDs - Method 1
# Read String and Convert it to List
allowed_ids_str = getenv("ALLOWED_USER_IDS", "[]") # Define default value
ALLOWED_USER_IDS = set(json.loads(allowed_ids_str))

# --- Get Allowed USER IDs - Method 2
# ALLOWED_USER_ID = {
#     int(x.strip())
#     for x in getenv("ALLOWED_USER_ID", "").split(",")
#     if x.strip().isdigit()
# }
# How Define in .env
#ALLOWED_USER_ID=9135401858,2365986,2368989

# --- Get Bot Token
BOT_TOKEN = getenv("TELEGRAM_TOKEN")
BOT_TOKEN = str(BOT_TOKEN)

# --- Get Proxy URL
#PROXY_URL = getenv("PROXY_URL")
PROXY_URL = getenv("PROXY_URL", "").strip() or None
MAX_MESSAGE_LENGTH = 4000

#### ----- Security Mechanism ----- ####
def is_authorized(update: Update) -> bool:
    # Users , Users from Group or Channel, Clickable
    user = update.effective_user
    # for bot which do not have USER ID
    if user is None:
        return False

    # Check USER ID in the ALLOWED_USER_IDS or not
    # if define = True | if not define = False
    return user.id in ALLOWED_USER_IDS

#### ----- Functions for Commands ----- ####

# ==================== START - /start ====================
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_authorized(update):
        await update.message.reply_text("⛔ You don't not Access to this Bot.")
        return

    await update.message.reply_text(f"""
        Hello! Welcome to your bot.\n
        - Telegram Bot Running...\n
        - Operation System: {platform.system()}\n
        - Allow Access for: {ALLOWED_USER_IDS}\n
        """)

# ==================== HELP - /help ====================
async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_authorized(update):
        await update.message.reply_text("⛔ You don't not Access to this Bot.")
        return

    help_text = """
            <b>Available commands</b>

            <b> Basic Commands </b>            
            <code>/start</code>  - Start the bot
            <code>/help</code>   - Show this help message 

            <b> Command Execution </b>
            <code>/cmd</code>  -  Run system command based on OS(PowerShell on Windows / shell on Linux/macOS)
            Example: <code>/cmd ipconfig</code> - <code>/cmd whoami</code>

            <b> Custom Functions </b>
            <code>/clipboard</code>   -  Get Clipboard Data 
            <code>/screenshot</code>  - Take Screenshot from Primary Monitor
            <code>/screenshot multi</code>  - Take Screenshot from All Monitors
            
            <b> Test </b>
            <pre>
            /clipboard   -  Get Clipboard Data 
            /screenshot  - Take Screenshot from Primary Monitor
            /screenshot multi  - Take Screenshot from All Monitors
            </pre>
            """

    await update.message.reply_text(
        help_text,
        parse_mode="HTML"
    )

# ==================== ECHO User Message - /echo ====================
async def echo(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """ send user message to user """
    if not is_authorized(update):
        await update.message.reply_text("⛔ You don't not Access to this Bot.")
        return

    echo_text = update.message.text
    echo_text = echo_text.split("/echo")
    await update.message.reply_text(echo_text[1])

# ==================== Clipboard - /clipboard ====================
async def get_clipboard(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """ Obtain Clipboard Data and send it to telegram """
    if not is_authorized(update):
        await update.message.reply_text("⛔ You don't not Access to this Bot.")
        return

    clipbrd = run(["powershell.exe", "-NoProfile", "-command", "get-clipboard"],
                  capture_output=True,
                  text=True)
    await update.message.reply_text(f"Cipboard: \n {clipbrd.stdout}")

    # if clipbrd.stderr:
    #     await update.message.reply_text(f"Cipboard: \n {clipbrd.stderr}")
    # else:
    #     await update.message.reply_text(f"Cipboard: \n {clipbrd.stdout}")

# ==================== Run System Commands - /cmd ====================
async def run_system_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """ below function used for running shell commands based on os """
    if not is_authorized(update):
        await update.message.reply_text("⛔ You don't not Access to this Bot.")
        return

    # print(context.args)
    command = " ".join(context.args).strip()
    # print(command)
    # user_cmd = update.message.text
    # user_cmd = str(user_cmd).split("/cmd")
    try:
        if platform.system() == "Windows":
            output = run(["powershell", "-NoProfile", "-command", command],
                         capture_output=True,
                         text=True,
                         encoding="utf-8",
                         timeout=60,
                         errors="replace")
        else:
            output = run(
                command,
                shell=True,
                capture_output=True,
                text=True,
                timeout=60,
                encoding="utf-8",
                errors="replace",
            )

        result = ""
        if output.stdout:
            result += output.stdout
            await update.message.reply_text(f"Command Response:\n {result}")

        elif output.stderr:
            result += "\n[ERROR]\n" + output.stderr
            await update.message.reply_text(f"Error:\n {result}")

        elif not output.stdout.strip():
            result = "[Command executed successfully - no output]"
            await update.message.reply_text(result)

        #await context.bot.send_chat_action(ChatAction.TYPING)
        #status = await update.message.reply_text(f"Executing...\n<code>{html.escape(command)}</code>", parse_mode="HTML")

        # if output.returncode == 0:
        #     await update.message.reply_text(f"Command Response:\n {output.stdout}")
        # else:
        #     await update.message.reply_text(f"Error:\n {output.stderr}")
    except TimeoutExpired:
        await update.message.reply_text("[ERROR] Command timed out after 60 seconds.")

    except Exception as e:
        await update.message.reply_text(f"[ERROR]\n {e}")

# ==================== SCREENSHOT-PRIMARY - /screenshot-primary ====================
async def screenshot_primary(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """ take screenshot from primary monitor or all monitors and send it to telegram bot. """
    if not is_authorized(update):
        await update.message.reply_text("⛔ You don't not Access to this Bot.")
        return

    # send upload photo status
    await context.bot.send_chat_action(
        chat_id=update.effective_chat.id,
        action=ChatAction.UPLOAD_PHOTO
    )
    await update.message.reply_text("Taking screenshot...")

    try:
        with MSS() as sct:
            monitor = sct.monitors[1]
            sct_img = sct.grab(monitor)
            img = Image.frombytes("RGB", sct_img.size, sct_img.bgra, "raw", "BGRX")

            bio = io.BytesIO()
            bio.name = "screenshot.png"
            img.save(bio, "PNG")
            bio.seek(0)

        await update.message.reply_photo(photo=bio, caption="Screenshot")
    except Exception as e:
        await update.message.reply_text(f"Error taking screenshot:\n{e}")


# ==================== SCREENSHOT - /screenshot ====================
async def screenshot(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_authorized(update):
        return await update.message.reply_text("Access denied.")
        # check multi monitor or not
    multi = bool(context.args and context.args[0].lower() == "multi")

    # send upload photo action
    await context.bot.send_chat_action(update.effective_chat.id, ChatAction.UPLOAD_PHOTO)
    await update.message.reply_text("Taking screenshot...")

    try:
        with MSS() as sct:
            if multi:
                # All monitors
                for i, monitor in enumerate(sct.monitors[1:], 1):
                    sct_img = sct.grab(monitor)
                    img = Image.frombytes("RGB", sct_img.size, sct_img.bgra, "raw", "BGRX")
                    bio = io.BytesIO()
                    bio.name = f"monitor_{i}.png"
                    img.save(bio, "PNG")
                    bio.seek(0)
                    await update.message.reply_photo(photo=bio, caption=f"Monitor {i}")
            else:
                # Primary monitor only
                monitor = sct.monitors[1]
                sct_img = sct.grab(monitor)
                img = Image.frombytes("RGB", sct_img.size, sct_img.bgra, "raw", "BGRX")
                bio = io.BytesIO()
                bio.name = "screenshot.png"
                img.save(bio, "PNG")
                bio.seek(0)
                await update.message.reply_photo(photo=bio, caption="Screenshot")
    except Exception as e:
        await update.message.reply_text(f"Error: {html.escape(str(e))}")








# ==================== Helper Functions ====================
# --- Helper functions for sysinfo & netinfo Functions
def _bytes_to_gb(bytes_val: int) -> float:
    """Convert bytes to gigabytes with two decimal places."""
    return round(bytes_val / (1024**3), 2)

def _format_uptime(seconds: float) -> str:
    """Format uptime as days, hours, and minutes."""
    days = int(seconds // 86400)
    hours = int((seconds % 86400) // 3600)
    minutes = int((seconds % 3600) // 60)
    return f"{days} days, {hours} hours, {minutes} minutes"

async def _send_long_message(update: Update, text: str) -> None:
    """ Send a long message in chunks (Telegram's 4096-char limit)."""
    max_len = 4000
    for i in range(0, len(text), max_len):
        await update.message.reply_text(text[i:i + max_len])

# ==================== System Info - /sysinfo ====================
async def sysinfo_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """ Collect and Send System & Hardware Information. """
    try:
        # OS information
        uname = platform.uname()
        boot_time = datetime.fromtimestamp(psutil.boot_time())
        uptime_seconds = (datetime.now() - boot_time).total_seconds()

        # CPU information
        cpu_freq = psutil.cpu_freq()
        cpu_percent = psutil.cpu_percent(interval=1)  # 1-second sampling

        # Memory information
        mem = psutil.virtual_memory()
        swap = psutil.swap_memory()

        # Disk information
        disk = psutil.disk_usage('/')

        lines = [
            "🖥️ **System Information**",
            "",
            f"**OS:** {uname.system} {uname.release}",
            f"**Version:** {uname.version}",
            f"**Architecture:** {uname.machine}",
            f"**Hostname:** {uname.node}",
            "",
            f"**Boot Time:** {boot_time.strftime('%Y-%m-%d %H:%M:%S')}",
            f"**Uptime:** {_format_uptime(uptime_seconds)}",
            "",
            "⚙️ **CPU**",
            f"**Logical Cores:** {psutil.cpu_count(logical=True)}",
            f"**Physical Cores:** {psutil.cpu_count(logical=False)}",
            f"**Current Frequency:** {cpu_freq.current:.0f} MHz" if cpu_freq else "**Frequency:** Unknown",
            f"**CPU Usage:** {cpu_percent}%",
            "",
            "🧠 **Memory (RAM)**",
            f"**Total:** {_bytes_to_gb(mem.total)} GB",
            f"**Used:** {_bytes_to_gb(mem.used)} GB ({mem.percent}%)",
            f"**Available:** {_bytes_to_gb(mem.available)} GB",
            "",
            "💾 **Swap**",
            f"**Total:** {_bytes_to_gb(swap.total)} GB",
            f"**Used:** {_bytes_to_gb(swap.used)} GB ({swap.percent}%)",
            "",
            "💿 **Disk (root /)**",
            f"**Total:** {_bytes_to_gb(disk.total)} GB",
            f"**Used:** {_bytes_to_gb(disk.used)} GB ({disk.percent}%)",
            f"**Free:** {_bytes_to_gb(disk.free)} GB",
        ]

        await _send_long_message(update, "\n".join(lines))
    except Exception as e:
        await update.message.reply_text(f"❌ Failed to retrieve system information:\n`{e}`")


# ==================== Net Info - /netinfo ====================
async def netinfo_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """ Collect and send network information. """
    try:
        lines = ["🌐 **Network Information**", ""]

        # Addresses per interface
        if_addrs = psutil.net_if_addrs()
        for iface_name, addrs in if_addrs.items():
            lines.append(f"**Interface: {iface_name}**")
            for addr in addrs:
                # Only show IPv4 and MAC for readability
                if addr.family.name == 'AF_INET':
                    lines.append(f"  • IPv4: {addr.address}")
                elif addr.family.name == 'AF_LINK':
                    lines.append(f"  • MAC: {addr.address}")
            lines.append("")

        # Interface status
        if_stats = psutil.net_if_stats()
        lines.append("📊 **Interface Status**")
        for iface_name, stats in if_stats.items():
            status = "✅ Up" if stats.isup else "❌ Down"
            lines.append(f"  • {iface_name}: {status} | Speed: {stats.speed} Mbps | MTU: {stats.mtu}")
        lines.append("")

        # Traffic statistics per interface
        io_counters = psutil.net_io_counters(pernic=True)
        lines.append("📈 **Traffic Statistics**")
        for iface_name, io in io_counters.items():
            lines.append(
                f"  • {iface_name}: "
                f"Sent {_bytes_to_gb(io.bytes_sent)} GB / "
                f"Received {_bytes_to_gb(io.bytes_recv)} GB"
            )

        await _send_long_message(update, "\n".join(lines))
    except Exception as e:
        await update.message.reply_text(f"❌ Failed to retrieve network information:\n`{e}`")

# --- Bind for User Normal Messages (none of available commands)
async def non_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_authorized(update):
        await update.message.reply_text("⛔ You don't not Access to this Bot.")
        return
    await update.message.reply_text("Command not Available, See /help for Available Commands.")

# --- Error Handling for Telegram Bot
async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    print(f"Update {update} caused error {context.error}")

# Section 2: Connect to Telegram Bot, Register Commands
def main():

    # USER_ID = getenv("TELEGRAM_USER_ID")

    # Build a Telegram Bot - Without Proxy
    # application = ApplicationBuilder().token(BOT_TOKEN).build()

    # Build a Telegram Bot - Proxy
    # *** NEW: Configure proxy if PROXY_URL is set and not empty ***
    builder = ApplicationBuilder().token(BOT_TOKEN)

    if PROXY_URL and PROXY_URL.strip():
        print(f"🔌 Using proxy: {PROXY_URL}")
        # Create request objects with proxy for both sending and receiving updates
        request = HTTPXRequest(proxy=PROXY_URL)
        get_updates_request = HTTPXRequest(proxy=PROXY_URL)
        builder.request(request).get_updates_request(get_updates_request)
    else:
        print("🌐 No proxy configured. Using direct connection.")

    # Build the application
    application = builder.build()


    # Register Commands
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("echo", echo))
    application.add_handler(CommandHandler("clipboard", get_clipboard))
    application.add_handler(CommandHandler("cmd", run_system_command))
    application.add_handler(CommandHandler("screenshot_primary", screenshot_primary))
    application.add_handler(CommandHandler("screenshot", screenshot))
    application.add_handler(CommandHandler("sysinfo", sysinfo_command))
    application.add_handler(CommandHandler("netinfo", netinfo_command))

    # Response Non-Command Messages
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, non_cmd))

    application.add_error_handler(error_handler)

    # Run Polling(Bot)
    application.run_polling()

if __name__ == "__main__":
    try:
        print("Telegram Bot Running...")
        print(f"Platform: {platform.system()}")
        print(f"Access for: {ALLOWED_USER_IDS}")
        main()
    except KeyboardInterrupt:
        print("\nBye 🥷👋. Closing Telegram Bot...")

