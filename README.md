# SBB24 Smart Calculator

SBB24 is a Telegram utility bot for everyday calculations. It includes a basic expression calculator, percentage tools, finance calculations, statistics, unit conversions, and date differences.

## Features

- **Basic calculator:** arithmetic, brackets, powers, square roots, trigonometry, logarithms, factorials, and common constants.
- **Percentage tools:** percentage of a number, percentage increase/decrease, and percentage change.
- **Finance tools:** discounts, profit margin, and markup.
- **Statistics:** count, sum, average, median, minimum, maximum, and population standard deviation.
- **Unit converter:** length, weight, and temperature.
- **Date calculator:** number of days between two dates.

The bot uses Python and the Telegram Bot API through `python-telegram-bot`. Calculations are performed locally. No external API or database is required.

## Requirements

- Python 3.10 or newer
- A Telegram bot token from [@BotFather](https://t.me/BotFather)

## Setup

1. Clone this repository.
2. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

3. Set your Telegram bot token as an environment variable named `BOT_TOKEN`.

   **Linux / macOS**
   ```bash
   export BOT_TOKEN="YOUR_TELEGRAM_BOT_TOKEN"
   ```

   **Windows PowerShell**
   ```powershell
   $env:BOT_TOKEN="YOUR_TELEGRAM_BOT_TOKEN"
   ```

4. Start the bot:

   ```bash
   python bot.py
   ```

## Deploying on Render

Create a **Background Worker** and connect this repository.

- Runtime: Python
- Build command: `pip install -r requirements.txt`
- Start command: `python bot.py`
- Environment variable: `BOT_TOKEN` = your Telegram bot token

Do not run multiple polling instances with the same bot token at the same time. Telegram allows only one active polling process per bot token.

## Commands

- `/start` - Open the calculator menu
- `/help` - Show usage help
- `/cancel` - Cancel the current calculation

## Notes

- Trigonometric input is in degrees.
- Unit conversions support common length, weight, and temperature units.
- The calculator accepts a restricted set of mathematical expressions; it does not execute arbitrary Python code.
