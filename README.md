# CBPA - Chat Based Privet Assistant

CBPA (Chat Based Privet Assistant) is an intelligent, chat-first personal assistant. It currently focuses on expense tracking and financial management through a Telegram bot, and is evolving into a fully fledged assistant with reminders, integrations, and multi-platform support (including a future app frontend). Powered by any Large Language Model (LLM) that supports OpenAPI-compatible API calls, CBPA understands natural language commands, making interacting with your assistant as simple as chatting with a friend.

> **Note**: CBPA is a work in progress. Features and APIs are actively evolving.

## 🚀 Features (Current)

- **Natural Language Expense Logging**: Simply type "Spent $15 on lunch" and the assistant automatically categorizes and logs the transaction.
- **General Q&A**: Ask normal questions and get intelligent answers powered by LLMs - CBPA can help with general knowledge, explanations, and conversations beyond just expense tracking.
- **Multi-Currency Support**: Handle expenses in various currencies with ease. Set your default currency and log transactions in any other currency.
- **Price Tracking**: Paste an Amazon or Flipkart product link (or use `/track <link>`) and the bot checks it periodically, messaging you whenever the price or stock status changes. Manage with `/tracked` and `/untrack <id>`.
- **Interactive Chat Interface**: A user-friendly chat experience (currently via Telegram) powered by `python-telegram-bot`.
- **Robust Data Management**: Built on PostgreSQL with TimescaleDB for efficient handling of time-series data.
- **Dockerized Deployment**: easy to deploy and scale using Docker and Docker Compose.
- **Modern Python Stack**: Built with Python 3.13+, using `uv` for fast package management.

## 🧭 Roadmap & Vision

CBPA is planned to grow beyond a Telegram-only, finance-focused bot into a general-purpose, chat-based personal assistant, including:

- **Reminders & Scheduling**: Create, manage, and receive reminders and notifications.
- **3rd-Party Integrations**: Connect with external apps and services for richer workflows.
- **Multi-Platform Frontends**: In addition to Telegram, provide an app frontend (and potentially other clients).
- **Broader Personal Assistant Capabilities**: Go beyond expense tracking to support everyday tasks and productivity.

## 🛠️ Tech Stack

- **Language**: Python 3.13+
- **Bot Framework**: [python-telegram-bot](https://github.com/python-telegram-bot/python-telegram-bot)
- **Database**: PostgreSQL (TimescaleDB), SQLAlchemy (ORM), Alembic (Migrations)
- **AI/LLM**: Any LLM with OpenAPI-compatible API support (e.g., OpenAI, Google GenAI, Anthropic Claude, etc.)
- **Package Manager**: [uv](https://github.com/astral-sh/uv)
- **Containerization**: Docker, Docker Compose
- **Scraping & Scheduling**: httpx, BeautifulSoup (lxml), python-telegram-bot JobQueue (APScheduler)

## 📋 Prerequisites

Before you begin, ensure you have the following requirements:

- **Docker** and **Docker Compose** installed on your machine.
- A **Telegram Bot Token** (obtained from [@BotFather](https://t.me/BotFather)).
- An **API Key** for an LLM provider that supports OpenAPI-compatible API calls (e.g., OpenAI, Google GenAI, Anthropic Claude, etc.).
- (Optional) **Python 3.13+** and **uv** installed for local development.

## ⚙️ Installation & Setup

1.  **Clone the Repository**

    ```bash
    git clone https://github.com/yourusername/tpa.git
    cd tpa
    ```

2.  **Environment Configuration**

    Create a `.env` file in the root directory based on the following template:

    ```ini
    # Database Configuration
    POSTGRES_SERVER=db
    POSTGRES_USER=your_db_user
    POSTGRES_PASSWORD=your_db_password
    POSTGRES_DB=tpa_db

    # Bot Configuration
    BOT_TOKEN=your_telegram_bot_token

    # AI Configuration
    # Choose your LLM provider: "open_ai" for OpenAPI-compatible endpoints, "gen_ai" for Google GenAI
    MODEL_TYPE=open_ai

    # OpenAPI-compatible LLM Configuration (for MODEL_TYPE=open_ai)
    # Works with any LLM provider that supports OpenAPI-compatible API calls
    OPEN_AI_MODEL_URL=https://api.openai.com/v1  # Or your OpenAPI-compatible endpoint URL
    OPEN_AI_MODEL_NAME=gpt-4  # Or your model name
    OPEN_AI_API_KEY=your_openai_api_key  # API key (can be dummy-key-not-needed for local models)

    # Google GenAI Configuration (for MODEL_TYPE=gen_ai)
    GEN_AI_API_KEY=your_google_api_key
    GEN_AI_MODEL_NAME=gemini-3-pro-preview

    # Price tracker (optional, defaults shown)
    PRICE_CHECK_INTERVAL_MINUTES=360
    PRICE_MAX_FAILURES=5
    PRICE_TRACK_LIMIT_PER_USER=20

    # System
    BACKEND_SYSTEM_PORT=8000
    ```

3.  **Run with Docker (Recommended)**

    Build and start the services using Docker Compose:

    ```bash
    docker-compose up --build
    ```

    The bot will start, run database migrations automatically, and be ready to accept messages.

4.  **Run Locally (Development)**

    If you prefer to run the bot locally without Docker (requires a running Postgres instance):

    ```bash
    # Install dependencies
    uv sync

    # Run migrations
    uv run alembic upgrade head

    # Start the bot
    uv run app/main.py
    ```

## 📖 Usage

1.  Open your bot in Telegram.
2.  Send the `/start` command to initiate the session.
3.  **Set your currency**:
    ```text
    /set_currency USD
    ```
4.  **Log an expense** naturally:
    ```text
    I spent 50 EUR on groceries today.
    ```
5.  **Ask general questions**:
    ```text
    How do large language models work?
    What's the difference between AI and machine learning?
    ```
6.  **Track a product's price** by pasting an Amazon or Flipkart link:
    ```text
    https://www.amazon.in/dp/B0FC2W8WJM
    /track https://www.flipkart.com/some-product/p/itm123?pid=ABC
    ```
    The bot replies with the current price and checks it every `PRICE_CHECK_INTERVAL_MINUTES` (default 6 hours), messaging you whenever the price or stock status changes. Manage tracked products with:
    ```text
    /tracked          # list tracked products and their ids
    /untrack 1a2b3c4d # stop tracking a product
    ```
    Products that fail `PRICE_MAX_FAILURES` checks in a row (e.g. the store keeps showing a bot check) are paused, and you're notified; paste the link again to resume.
7.  **View Help**:
    ```text
    /help
    ```

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

1.  Fork the project
2.  Create your feature branch (`git checkout -b feature/AmazingFeature`)
3.  Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4.  Push to the branch (`git push origin feature/AmazingFeature`)
5.  Open a Pull Request

## 📄 License

[MIT License](LICENSE)
