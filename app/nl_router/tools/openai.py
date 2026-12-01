
STD_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "add_expense",
            "description": "Add an expense transaction",
            "parameters": {
                "type": "object",
                "properties": {
                    "amount": {
                        "type": "number",
                        "description": "Amount spent",
                    },
                    "description": {
                        "type": "string",
                        "description": "Description of the expense",
                    },
                    "currency_code": {
                        "type": "string",
                        "description": "Currency code (e.g., USD, EUR). Optional if default set.",
                    },
                    "category": {
                        "type": "string",
                        "description": "Category of expense (e.g., food, transport). Optional.",
                    },
                    "date": {
                        "type": "string",
                        "description": "Date of transaction (YYYY-MM-DD). Optional.",
                    },
                },
                "required": ["amount", "description"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "add_income",
            "description": "Add an income transaction",
            "parameters": {
                "type": "object",
                "properties": {
                    "amount": {
                        "type": "number",
                        "description": "Amount earned",
                    },
                    "description": {
                        "type": "string",
                        "description": "Source of income",
                    },
                    "currency_code": {
                        "type": "string",
                        "description": "Currency code. Optional.",
                    },
                    "category": {
                        "type": "string",
                        "description": "Category (e.g., salary, gift). Optional.",
                    },
                    "date": {
                        "type": "string",
                        "description": "Date of transaction. Optional.",
                    },
                },
                "required": ["amount", "description"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_analytics",
            "description": "Get expense analytics for a time range. You can specify a preset time_range OR a custom date range (start_date and end_date).",
            "parameters": {
                "type": "object",
                "properties": {
                    "time_range": {
                        "type": "string",
                        "enum": ["current_month", "last_month", "today"],
                        "description": "Preset time range. Default is current_month.",
                    },
                    "start_date": {
                        "type": "string",
                        "description": "Start date for custom range (YYYY-MM-DD). Optional.",
                    },
                    "end_date": {
                        "type": "string",
                        "description": "End date for custom range (YYYY-MM-DD). Optional.",
                    },
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_transactions",
            "description": "List the user's most recent transactions in descending chronological order.",
            "parameters": {
                "type": "object",
                "properties": {
                    "limit": {
                        "type": "integer",
                        "description": "Number of most recent transactions to list (default 10, max 50).",
                    }
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "delete_transaction",
            "description": "Delete a specific transaction by its ID.",
            "parameters": {
                "type": "object",
                "properties": {
                    "transaction_id": {
                        "type": "string",
                        "description": "UUID of the transaction to delete (as shown in the transaction list).",
                    }
                },
                "required": ["transaction_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "track_product",
            "description": "Start tracking the price of an Amazon or Flipkart product. Use whenever the user shares a product link or asks to track/watch/monitor a product's price.",
            "parameters": {
                "type": "object",
                "properties": {
                    "url": {
                        "type": "string",
                        "description": "The full product URL exactly as the user sent it.",
                    }
                },
                "required": ["url"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_tracked_products",
            "description": "List the products whose prices the user is tracking, with their latest prices and ids.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "untrack_product",
            "description": "Stop tracking the price of a product by its id (as shown in the tracked products list).",
            "parameters": {
                "type": "object",
                "properties": {
                    "product_id": {
                        "type": "string",
                        "description": "Id or id prefix of the tracked product.",
                    }
                },
                "required": ["product_id"],
            },
        },
    },
]
