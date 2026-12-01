from typing import Any, Dict

from app.bot.controller.expense.transaction_controller import (
    TransactionController,
    TransactionType,
)
from app.bot.controller.price_tracker.price_tracker_controller import (
    PriceTrackerController,
)


class FunctionRouter:
    @staticmethod
    async def call_function(parsed_call: Dict[str, Any], user_id: str) -> Any:
        fn = parsed_call.get("function")
        args = parsed_call.get("arguments", {})

        if fn == "track_product":
            return await PriceTrackerController(user_id=user_id).track_product(
                url=args.get("url"),
            )

        if fn == "list_tracked_products":
            return PriceTrackerController(user_id=user_id).list_products()

        if fn == "untrack_product":
            return PriceTrackerController(user_id=user_id).untrack_product(
                product_id=args.get("product_id"),
            )

        controller = TransactionController(user_id=user_id)

        if fn == "add_expense":
            return controller.add_transaction(
                amount=args.get("amount"),
                description=args.get("description"),
                transaction_type=TransactionType.EXPENSE,
                currency_code=args.get("currency_code"),
                category=args.get("category"),
                date=args.get("date"),
            )

        if fn == "add_income":
            return controller.add_transaction(
                amount=args.get("amount"),
                description=args.get("description"),
                transaction_type=TransactionType.INCOME,
                currency_code=args.get("currency_code"),
                category=args.get("category"),
                date=args.get("date"),
            )

        if fn == "get_analytics":
            return controller.get_analytics(
                time_range=args.get("time_range", "current_month"),
                start_date=args.get("start_date"),
                end_date=args.get("end_date"),
            )

        if fn == "list_transactions":
            return controller.list_transactions(
                limit=args.get("limit"),
            )

        if fn == "delete_transaction":
            return controller.delete_transaction(
                transaction_id=args.get("transaction_id"),
            )

        return "❌ Unknown function"
