"""SBB24 Smart Calculator Telegram bot.

Run locally with: python bot.py
Set BOT_TOKEN in the environment before starting.
"""

import ast
import logging
import math
import os
import re
from datetime import date

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

BOT_NAME = "SBB24 Smart Calculator"

MAIN_MENU = InlineKeyboardMarkup(
    [
        [
            InlineKeyboardButton("🧮 Basic Calculator", callback_data="mode:basic"),
            InlineKeyboardButton("％ Percentage", callback_data="menu:percentage"),
        ],
        [
            InlineKeyboardButton("💰 Finance Tools", callback_data="menu:finance"),
            InlineKeyboardButton("📊 Statistics", callback_data="mode:stats"),
        ],
        [
            InlineKeyboardButton("📏 Unit Converter", callback_data="mode:units"),
            InlineKeyboardButton("📅 Date Calculator", callback_data="mode:dates"),
        ],
        [InlineKeyboardButton("ℹ️ Help", callback_data="help")],
    ]
)

PERCENT_MENU = InlineKeyboardMarkup(
    [
        [InlineKeyboardButton("Find a percentage of a number", callback_data="mode:percent_of")],
        [InlineKeyboardButton("Percentage increase", callback_data="mode:percent_increase")],
        [InlineKeyboardButton("Percentage decrease", callback_data="mode:percent_decrease")],
        [InlineKeyboardButton("Percentage change", callback_data="mode:percent_change")],
        [InlineKeyboardButton("⬅️ Main menu", callback_data="home")],
    ]
)

FINANCE_MENU = InlineKeyboardMarkup(
    [
        [InlineKeyboardButton("🏷️ Discount calculator", callback_data="mode:discount")],
        [InlineKeyboardButton("📈 Profit margin", callback_data="mode:margin")],
        [InlineKeyboardButton("💹 Markup calculator", callback_data="mode:markup")],
        [InlineKeyboardButton("⬅️ Main menu", callback_data="home")],
    ]
)

PROMPTS = {
    "basic": (
        "Send a mathematical expression to calculate.\n\n"
        "Examples: `(25 + 15) * 2`, `sqrt(144)`, `sin(30)`, `5^3`.\n"
        "Use `^ ` or `**` for powers. Trigonometry uses degrees."
    ),
    "percent_of": "Send the percentage and the number, separated by a comma.\nExample: `15, 200`",
    "percent_increase": "Send the original value and the increase percentage.\nExample: `200, 15`",
    "percent_decrease": "Send the original value and the decrease percentage.\nExample: `200, 15`",
    "percent_change": "Send the original value and the new value.\nExample: `200, 250`",
    "discount": "Send the original price and discount percentage.\nExample: `50000, 20`",
    "margin": "Send the cost price and selling price.\nExample: `3000, 5000`",
    "markup": "Send the cost price and markup percentage.\nExample: `3000, 25`",
    "stats": "Send numbers separated by commas or spaces.\nExample: `12, 18, 20, 25, 30`",
    "units": (
        "Send a conversion in this format: `value from_unit to_unit`.\n"
        "Examples: `10 km mi`, `72 kg lb`, `25 c f`, `100 cm m`.\n"
        "Supported: mm, cm, m, km, in, ft, yd, mi; mg, g, kg, lb, oz; "
        "C/c, F/f, K/k."
    ),
    "dates": (
        "Send two dates in YYYY-MM-DD format, separated by a comma.\n"
        "Example: `2026-01-01, 2026-12-31`"
    ),
}

FUNCTIONS = {
    "sqrt": math.sqrt,
    "sin": lambda x: math.sin(math.radians(x)),
    "cos": lambda x: math.cos(math.radians(x)),
    "tan": lambda x: math.tan(math.radians(x)),
    "asin": lambda x: math.degrees(math.asin(x)),
    "acos": lambda x: math.degrees(math.acos(x)),
    "atan": lambda x: math.degrees(math.atan(x)),
    "log": math.log10,
    "ln": math.log,
    "abs": abs,
    "round": round,
    "floor": math.floor,
    "ceil": math.ceil,
    "factorial": math.factorial,
}
CONSTANTS = {"pi": math.pi, "e": math.e}


def safe_calculate(expression: str) -> float:
    """Evaluate a restricted arithmetic expression without using eval()."""
    expression = expression.replace("^", "**").strip()
    if not expression or len(expression) > 200:
        raise ValueError("Please send a valid expression (maximum 200 characters).")

    tree = ast.parse(expression, mode="eval")

    def visit(node):
        if isinstance(node, ast.Expression):
            return visit(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return node.value
        if isinstance(node, ast.Name):
            if node.id in CONSTANTS:
                return CONSTANTS[node.id]
            raise ValueError(f"Unknown value: {node.id}")
        if isinstance(node, ast.BinOp):
            left, right = visit(node.left), visit(node.right)
            operations = {
                ast.Add: lambda: left + right,
                ast.Sub: lambda: left - right,
                ast.Mult: lambda: left * right,
                ast.Div: lambda: left / right,
                ast.FloorDiv: lambda: left // right,
                ast.Mod: lambda: left % right,
                ast.Pow: lambda: left ** right,
            }
            operation = operations.get(type(node.op))
            if operation is None:
                raise ValueError("That operator is not supported.")
            if isinstance(node.op, ast.Pow) and abs(right) > 100:
                raise ValueError("The exponent is too large.")
            return operation()
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            value = visit(node.operand)
            return value if isinstance(node.op, ast.UAdd) else -value
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            function = FUNCTIONS.get(node.func.id)
            if function is None or node.keywords or len(node.args) not in (1, 2):
                raise ValueError("Unsupported function or arguments.")
            args = [visit(arg) for arg in node.args]
            if node.func.id == "factorial":
                if len(args) != 1 or not float(args[0]).is_integer() or not 0 <= args[0] <= 170:
                    raise ValueError("Factorial accepts whole numbers from 0 to 170.")
                return function(int(args[0]))
            return function(*args)
        raise ValueError("Please use only numbers, supported operators and functions.")

    result = visit(tree)
    if isinstance(result, complex) or not math.isfinite(float(result)):
        raise ValueError("The result is outside the supported range.")
    if abs(result) > 1e100:
        raise ValueError("The result is too large to display.")
    return result


def format_number(value: float) -> str:
    if isinstance(value, int) or (isinstance(value, float) and value.is_integer()):
        return f"{int(value):,}"
    return f"{value:,.10g}"


def parse_pair(text: str) -> tuple[float, float]:
    parts = [part.strip() for part in re.split(r"[,;]", text) if part.strip()]
    if len(parts) != 2:
        parts = text.split()
    if len(parts) != 2:
        raise ValueError("Please send exactly two numbers separated by a comma.")
    return float(parts[0]), float(parts[1])


def calculate_percentage(mode: str, first: float, second: float) -> str:
    if mode == "percent_of":
        result = first / 100 * second
        return f"{format_number(first)}% of {format_number(second)} = **{format_number(result)}**"
    if mode == "percent_increase":
        result = first * (1 + second / 100)
        return f"New value: **{format_number(result)}**\nIncrease: {format_number(result - first)}"
    if mode == "percent_decrease":
        result = first * (1 - second / 100)
        return f"New value: **{format_number(result)}**\nDecrease: {format_number(first - result)}"
    if mode == "percent_change":
        if first == 0:
            raise ValueError("The original value cannot be zero.")
        change = (second - first) / abs(first) * 100
        direction = "increase" if change > 0 else "decrease" if change < 0 else "no change"
        return f"Percentage {direction}: **{format_number(abs(change))}%**"
    raise ValueError("Unknown percentage calculation.")


def calculate_finance(mode: str, first: float, second: float) -> str:
    if mode == "discount":
        if not 0 <= second <= 100:
            raise ValueError("Discount must be between 0 and 100%.")
        savings = first * second / 100
        return (
            f"Discount: **{format_number(savings)}**\n"
            f"Final price: **{format_number(first - savings)}**"
        )
    if mode == "margin":
        if first == 0:
            raise ValueError("Cost price cannot be zero.")
        profit = second - first
        margin = profit / second * 100 if second else 0
        return (
            f"Profit: **{format_number(profit)}**\n"
            f"Profit margin: **{format_number(margin)}%**"
        )
    if mode == "markup":
        result = first * (1 + second / 100)
        return (
            f"Markup amount: **{format_number(result - first)}**\n"
            f"Selling price: **{format_number(result)}**"
        )
    raise ValueError("Unknown finance calculation.")


UNIT_GROUPS = {
    "length": {
        "mm": 0.001, "cm": 0.01, "m": 1, "km": 1000,
        "in": 0.0254, "ft": 0.3048, "yd": 0.9144, "mi": 1609.344,
    },
    "weight": {
        "mg": 0.001, "g": 1, "kg": 1000, "lb": 453.59237, "oz": 28.349523125,
    },
}


def convert_units(text: str) -> str:
    match = re.fullmatch(
        r"\s*(-?\d+(?:\.\d+)?)\s+([a-zA-Z]+)\s+(?:to\s+)?([a-zA-Z]+)\s*",
        text,
    )
    if not match:
        raise ValueError("Use this format: 10 km mi")
    value, source, target = float(match.group(1)), match.group(2).lower(), match.group(3).lower()

    if source in {"c", "f", "k"} and target in {"c", "f", "k"}:
        celsius = value if source == "c" else (value - 32) * 5 / 9 if source == "f" else value - 273.15
        result = celsius if target == "c" else celsius * 9 / 5 + 32 if target == "f" else celsius + 273.15
    else:
        group = next((units for units in UNIT_GROUPS.values() if source in units and target in units), None)
        if group is None:
            raise ValueError("Those units are not a supported conversion pair.")
        result = value * group[source] / group[target]
    return f"{format_number(value)} {source} = **{format_number(result)} {target}**"


def calculate_statistics(text: str) -> str:
    try:
        numbers = [float(item) for item in re.split(r"[,;\s]+", text.strip()) if item]
    except ValueError as exc:
        raise ValueError("Please enter numbers separated by commas or spaces.") from exc
    if not numbers or len(numbers) > 500:
        raise ValueError("Enter between 1 and 500 numbers.")
    if not all(math.isfinite(number) for number in numbers):
        raise ValueError("Please enter finite numbers.")
    ordered = sorted(numbers)
    count = len(numbers)
    middle = count // 2
    median = ordered[middle] if count % 2 else (ordered[middle - 1] + ordered[middle]) / 2
    mean = sum(numbers) / count
    variance = sum((number - mean) ** 2 for number in numbers) / count
    return (
        f"Count: **{count}**\n"
        f"Sum: **{format_number(sum(numbers))}**\n"
        f"Average: **{format_number(mean)}**\n"
        f"Median: **{format_number(median)}**\n"
        f"Minimum: **{format_number(min(numbers))}**\n"
        f"Maximum: **{format_number(max(numbers))}**\n"
        f"Population standard deviation: **{format_number(math.sqrt(variance))}**"
    )


def calculate_dates(text: str) -> str:
    parts = [part.strip() for part in text.split(",")]
    if len(parts) != 2:
        raise ValueError("Send two dates separated by a comma.")
    first, second = (date.fromisoformat(part) for part in parts)
    days = abs((second - first).days)
    return f"Difference: **{days:,} days**\nThat's approximately {days / 7:.1f} weeks."


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    context.user_data.pop("mode", None)
    await update.message.reply_text(
        "🧮 *Welcome to SBB24 Smart Calculator!*\n\n"
        "Your handy assistant for everyday calculations. Choose a tool below to get started.",
        reply_markup=MAIN_MENU,
        parse_mode="Markdown",
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "*How to use SBB24*\n\n"
        "1. Choose a calculator from the menu.\n"
        "2. Follow the example format.\n"
        "3. Send your values and receive your result.\n\n"
        "Use /start to open the main menu or /cancel to leave the current calculation.\n\n"
        "Basic calculator functions: sqrt, sin, cos, tan, asin, acos, atan, log, ln, "
        "abs, round, floor, ceil, factorial, pi and e. Trigonometry uses degrees.",
        parse_mode="Markdown",
        reply_markup=MAIN_MENU,
    )


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    context.user_data.pop("mode", None)
    await update.message.reply_text("Current calculation cancelled.", reply_markup=MAIN_MENU)


async def show_menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    context.user_data.pop("mode", None)
    await query.edit_message_text(
        "🧮 *SBB24 Smart Calculator*\nChoose a tool to continue:",
        reply_markup=MAIN_MENU,
        parse_mode="Markdown",
    )


async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    data = query.data

    if data == "home":
        context.user_data.pop("mode", None)
        await query.edit_message_text(
            "🧮 *SBB24 Smart Calculator*\nChoose a tool to continue:",
            reply_markup=MAIN_MENU,
            parse_mode="Markdown",
        )
        return
    if data == "help":
        await query.edit_message_text(
            "*How to use SBB24*\n\nChoose a tool, send the requested values, and the bot will calculate the result.\n"
            "Use /cancel to stop a calculation.",
            reply_markup=MAIN_MENU,
            parse_mode="Markdown",
        )
        return
    if data == "menu:percentage":
        context.user_data.pop("mode", None)
        await query.edit_message_text("％ *Percentage tools*\nChoose a calculation:", reply_markup=PERCENT_MENU, parse_mode="Markdown")
        return
    if data == "menu:finance":
        context.user_data.pop("mode", None)
        await query.edit_message_text("💰 *Finance tools*\nChoose a calculation:", reply_markup=FINANCE_MENU, parse_mode="Markdown")
        return
    if data.startswith("mode:"):
        mode = data.split(":", 1)[1]
        context.user_data["mode"] = mode
        await query.edit_message_text(
            f"*{mode.replace('_', ' ').title()}*\n\n{PROMPTS[mode]}",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ Main menu", callback_data="home")]]),
            parse_mode="Markdown",
        )


async def handle_calculation(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    mode = context.user_data.get("mode")
    if not mode:
        await update.message.reply_text("Choose a calculator from the menu first.", reply_markup=MAIN_MENU)
        return

    user_input = update.message.text.strip()
    try:
        if mode == "basic":
            result = f"Result: **{format_number(safe_calculate(user_input))}**"
        elif mode.startswith("percent_"):
            first, second = parse_pair(user_input)
            result = calculate_percentage(mode, first, second)
        elif mode in {"discount", "margin", "markup"}:
            first, second = parse_pair(user_input)
            result = calculate_finance(mode, first, second)
        elif mode == "stats":
            result = calculate_statistics(user_input)
        elif mode == "units":
            result = convert_units(user_input)
        elif mode == "dates":
            result = calculate_dates(user_input)
        else:
            raise ValueError("Please select a tool from the menu.")
        await update.message.reply_text(
            f"✅ *Calculation result*\n\n{result}",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(
                [
                    [InlineKeyboardButton("🔁 Calculate again", callback_data=f"mode:{mode}")],
                    [InlineKeyboardButton("🏠 Main menu", callback_data="home")],
                ]
            ),
        )
    except (ValueError, TypeError, ZeroDivisionError, OverflowError, SyntaxError) as exc:
        await update.message.reply_text(
            f"⚠️ {str(exc)}\n\n{PROMPTS.get(mode, 'Please try again.')}",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🏠 Main menu", callback_data="home")]]),
        )


def main() -> None:
    token = os.getenv("BOT_TOKEN", "").strip()
    if not token:
        raise RuntimeError("BOT_TOKEN is missing. Add your Telegram bot token as an environment variable.")

    application = Application.builder().token(token).build()
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("cancel", cancel))
    application.add_handler(CallbackQueryHandler(button_handler))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_calculation))

    logger.info("%s is starting...", BOT_NAME)
    application.run_polling()


if __name__ == "__main__":
    main()
