
from app.nl_router.nlu import NLURouter
from app.bot.controller.user.create_user import CreateUser
from app.bot.controller.price_tracker.price_tracker_controller import PriceTrackerController
from app.services.price_tracker import detect_store, extract_urls

import logging
logger = logging.getLogger(__name__)


def _sole_product_link(text: str):
    """Return the URL if the message is nothing but one Amazon/Flipkart link."""
    urls = extract_urls(text or "")
    if len(urls) == 1 and (text or "").strip().rstrip("/") == urls[0].rstrip("/") and detect_store(urls[0]):
        return urls[0]
    return None


class Handler:

    def __init__(self):
        self.router = NLURouter()

    async def echo(update, context):
        user_details = update.message.from_user
        user_obj = CreateUser(user_details).create_user()

        # A pasted product link on its own is unambiguous: track it without the LLM.
        link = _sole_product_link(update.message.text)
        if link:
            response = await PriceTrackerController(user_obj.id).track_product(link)
        else:
            response = await Handler().router.parse_user_message(update.message.text, str(user_obj.id))
        await update.message.reply_text(response, disable_web_page_preview=True)

    @staticmethod
    async def start(update, context):
        user_details = update.message.from_user
        user_obj = CreateUser(user_details).create_user()
        await update.message.reply_text(
            "Hello! 👋\n\nI am your first Telegram bot."
        )

    @staticmethod
    async def help_command(update, context):
        user_details = update.message.from_user
        user_obj = CreateUser(user_details).create_user()
        await update.message.reply_text(
            "Here are the commands you can use:\n"
            "/start - Start the bot\n"
            "/help - Show this help message\n"
            "/set_currency <currency_code> - Set your default currency (e.g. /set_currency USD)\n"
            "/track <link> - Track the price of an Amazon or Flipkart product (or just paste the link)\n"
            "/tracked - List the products you're tracking\n"
            "/untrack <id> - Stop tracking a product"
        )

    @staticmethod
    async def set_currency(update, context):
        user_details = update.message.from_user
        user_obj = CreateUser(user_details).create_user()

        if not context.args:
            await update.message.reply_text("Please provide a currency code. Usage: /set_currency USD")
            return

        currency_code = context.args[0]
        from app.bot.controller.user.user_controller import UserController
        controller = UserController(user_obj.id)
        result = controller.set_default_currency(currency_code)
        await update.message.reply_text(result)

    @staticmethod
    async def track(update, context):
        user_obj = CreateUser(update.message.from_user).create_user()
        if not context.args:
            await update.message.reply_text("Usage: /track <Amazon or Flipkart product link>")
            return
        response = await PriceTrackerController(user_obj.id).track_product(" ".join(context.args))
        await update.message.reply_text(response, disable_web_page_preview=True)

    @staticmethod
    async def tracked(update, context):
        user_obj = CreateUser(update.message.from_user).create_user()
        response = PriceTrackerController(user_obj.id).list_products()
        await update.message.reply_text(response, disable_web_page_preview=True)

    @staticmethod
    async def untrack(update, context):
        user_obj = CreateUser(update.message.from_user).create_user()
        if not context.args:
            await update.message.reply_text("Usage: /untrack <id> (see /tracked for ids)")
            return
        response = PriceTrackerController(user_obj.id).untrack_product(context.args[0])
        await update.message.reply_text(response)

