import logging
from telegram.ext import Application, CommandHandler, MessageHandler, filters

from app.core.config import settings
from app.bot.command_handler import Handler
from app.bot.jobs.price_check import TICK_SECONDS, check_prices

logger = logging.getLogger(__name__)

def run_bot():
    """Builds and runs the Telegram bot application."""
    app = Application.builder().token(settings.BOT_TOKEN).build()
    
    # Register handlers
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, Handler.echo))
    app.add_handler(CommandHandler("start", Handler.start))
    app.add_handler(CommandHandler("help", Handler.help_command))
    app.add_handler(CommandHandler("set_currency", Handler.set_currency))
    app.add_handler(CommandHandler("track", Handler.track))
    app.add_handler(CommandHandler("tracked", Handler.tracked))
    app.add_handler(CommandHandler("untrack", Handler.untrack))

    # Background price checks for tracked products.
    app.job_queue.run_repeating(check_prices, interval=TICK_SECONDS, first=60, name="price_check")
    
    logger.info("Starting bot polling...")
    app.run_polling()
