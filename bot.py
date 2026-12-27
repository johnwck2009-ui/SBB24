"""SBB24 ម៉ាស៊ីនគណនាឆ្លាតវៃ Telegram bot.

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

BOT_NAME = "SBB24 ម៉ាស៊ីនគណនាឆ្លាតវៃ"

MAIN_MENU = InlineKeyboardMarkup(
    [
        [
            InlineKeyboardButton("🧮 ម៉ាស៊ីនគណនាមូលដ្ឋាន", callback_data="mode:basic"),
            InlineKeyboardButton("％ ភាគរយ", callback_data="menu:percentage"),
        ],
        [
            InlineKeyboardButton("💰 ឧបករណ៍ហិរញ្ញវត្ថុ", callback_data="menu:finance"),
            InlineKeyboardButton("📊 ស្ថិតិ", callback_data="mode:stats"),
        ],
        [
            InlineKeyboardButton("📏 បម្លែងឯកតា", callback_data="mode:units"),
            InlineKeyboardButton("📅 គណនាកាលបរិច្ឆេទ", callback_data="mode:dates"),
        ],
        [InlineKeyboardButton("ℹ️ ជំនួយ", callback_data="help")],
    ]
)

PERCENT_MENU = InlineKeyboardMarkup(
    [
        [InlineKeyboardButton("គណនាភាគរយនៃចំនួនមួយ", callback_data="mode:percent_of")],
        [InlineKeyboardButton("ការកើនឡើងជាភាគរយ", callback_data="mode:percent_increase")],
        [InlineKeyboardButton("ការថយចុះជាភាគរយ", callback_data="mode:percent_decrease")],
        [InlineKeyboardButton("ការផ្លាស់ប្តូរជាភាគរយ", callback_data="mode:percent_change")],
        [InlineKeyboardButton("⬅️ ម៉ឺនុយមេ", callback_data="home")],
    ]
)

FINANCE_MENU = InlineKeyboardMarkup(
    [
        [InlineKeyboardButton("🏷️ គណនាការបញ្ចុះតម្លៃ", callback_data="mode:discount")],
        [InlineKeyboardButton("📈 អត្រាចំណេញ", callback_data="mode:margin")],
        [InlineKeyboardButton("💹 គណនាការបន្ថែមតម្លៃ", callback_data="mode:markup")],
        [InlineKeyboardButton("⬅️ ម៉ឺនុយមេ", callback_data="home")],
    ]
)

PROMPTS = {
    "basic": (
        "សូមផ្ញើកន្សោមគណិតវិទ្យាដែលអ្នកចង់គណនា។\n\n"
        "ឧទាហរណ៍៖ `(25 + 15) * 2`, `sqrt(144)`, `sin(30)`, `5^3`។\n"
        "ប្រើ `^` ឬ `**` សម្រាប់ស្វ័យគុណ។ ការគណនាត្រីកោណមាត្រប្រើឯកតាដឺក្រេ។"
    ),
    "percent_of": "សូមផ្ញើភាគរយ និងចំនួន ដោយបំបែកគ្នាដោយសញ្ញាក្បៀស។\nឧទាហរណ៍៖ `15, 200`",
    "percent_increase": "សូមផ្ញើតម្លៃដើម និងភាគរយនៃការកើនឡើង។\nឧទាហរណ៍៖ `200, 15`",
    "percent_decrease": "សូមផ្ញើតម្លៃដើម និងភាគរយនៃការថយចុះ។\nឧទាហរណ៍៖ `200, 15`",
    "percent_change": "សូមផ្ញើតម្លៃដើម និងតម្លៃថ្មី។\nឧទាហរណ៍៖ `200, 250`",
    "discount": "សូមផ្ញើតម្លៃដើម និងភាគរយបញ្ចុះតម្លៃ។\nឧទាហរណ៍៖ `50000, 20`",
    "margin": "សូមផ្ញើថ្លៃដើម និងតម្លៃលក់។\nឧទាហរណ៍៖ `3000, 5000`",
    "markup": "សូមផ្ញើថ្លៃដើម និងភាគរយបន្ថែមតម្លៃ។\nឧទាហរណ៍៖ `3000, 25`",
    "stats": "សូមផ្ញើលេខ ដោយបំបែកគ្នាដោយសញ្ញាក្បៀស ឬដកឃ្លា។\nឧទាហរណ៍៖ `12, 18, 20, 25, 30`",
    "units": (
        "សូមផ្ញើទិន្នន័យបម្លែងតាមទម្រង់នេះ៖ `តម្លៃ ឯកតាដើម ឯកតាគោលដៅ`។\n"
        "ឧទាហរណ៍៖ `10 km mi`, `72 kg lb`, `25 c f`, `100 cm m`។\n"
        "ឯកតាដែលគាំទ្រ៖ mm, cm, m, km, in, ft, yd, mi; mg, g, kg, lb, oz; "
        "C/c, F/f, K/k។"
    ),
    "dates": (
        "សូមផ្ញើកាលបរិច្ឆេទពីរ តាមទម្រង់ YYYY-MM-DD ដោយបំបែកគ្នាដោយសញ្ញាក្បៀស។\n"
        "ឧទាហរណ៍៖ `2026-01-01, 2026-12-31`"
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
        raise ValueError("សូមផ្ញើកន្សោមគណិតវិទ្យាដែលត្រឹមត្រូវ (មិនលើស ២០០ តួអក្សរ)។")

    tree = ast.parse(expression, mode="eval")

    def visit(node):
        if isinstance(node, ast.Expression):
            return visit(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return node.value
        if isinstance(node, ast.Name):
            if node.id in CONSTANTS:
                return CONSTANTS[node.id]
            raise ValueError(f"មិនស្គាល់តម្លៃ៖ {node.id}")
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
                raise ValueError("មិនគាំទ្រសញ្ញាប្រមាណវិធីនេះទេ។")
            if isinstance(node.op, ast.Pow) and abs(right) > 100:
                raise ValueError("ស្វ័យគុណមានតម្លៃធំពេក។")
            return operation()
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            value = visit(node.operand)
            return value if isinstance(node.op, ast.UAdd) else -value
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            function = FUNCTIONS.get(node.func.id)
            if function is None or node.keywords or len(node.args) not in (1, 2):
                raise ValueError("អនុគមន៍ ឬអាគុយម៉ង់នេះមិនត្រូវបានគាំទ្រទេ។")
            args = [visit(arg) for arg in node.args]
            if node.func.id == "factorial":
                if len(args) != 1 or not float(args[0]).is_integer() or not 0 <= args[0] <= 170:
                    raise ValueError("អនុគមន៍ Factorial ទទួលយកតែចំនួនគត់ពី ០ ដល់ ១៧០ ប៉ុណ្ណោះ។")
                return function(int(args[0]))
            return function(*args)
        raise ValueError("សូមប្រើតែលេខ សញ្ញាប្រមាណវិធី និងអនុគមន៍ដែលបានគាំទ្រប៉ុណ្ណោះ។")

    result = visit(tree)
    if isinstance(result, complex) or not math.isfinite(float(result)):
        raise ValueError("លទ្ធផលនេះស្ថិតនៅក្រៅជួរតម្លៃដែលគាំទ្រ។")
    if abs(result) > 1e100:
        raise ValueError("លទ្ធផលធំពេក មិនអាចបង្ហាញបានទេ។")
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
        raise ValueError("សូមផ្ញើលេខចំនួនពីរ ដោយបំបែកគ្នាដោយសញ្ញាក្បៀស។")
    return float(parts[0]), float(parts[1])


def calculate_percentage(mode: str, first: float, second: float) -> str:
    if mode == "percent_of":
        result = first / 100 * second
        return f"{format_number(first)}% នៃ {format_number(second)} = **{format_number(result)}**"
    if mode == "percent_increase":
        result = first * (1 + second / 100)
        return f"តម្លៃថ្មី៖ **{format_number(result)}**\nចំនួនកើនឡើង៖ {format_number(result - first)}"
    if mode == "percent_decrease":
        result = first * (1 - second / 100)
        return f"តម្លៃថ្មី៖ **{format_number(result)}**\nចំនួនថយចុះ៖ {format_number(first - result)}"
    if mode == "percent_change":
        if first == 0:
            raise ValueError("តម្លៃដើមមិនអាចស្មើសូន្យបានទេ។")
        change = (second - first) / abs(first) * 100
        direction = "កើនឡើង" if change > 0 else "ថយចុះ" if change < 0 else "មិនមានការផ្លាស់ប្តូរ"
        return f"ការផ្លាស់ប្តូរជាភាគរយ ({direction})៖ **{format_number(abs(change))}%**"
    raise ValueError("មិនស្គាល់ប្រភេទការគណនាភាគរយនេះទេ។")


def calculate_finance(mode: str, first: float, second: float) -> str:
    if mode == "discount":
        if not 0 <= second <= 100:
            raise ValueError("ភាគរយបញ្ចុះតម្លៃត្រូវតែស្ថិតនៅចន្លោះ ០ និង ១០០%។")
        savings = first * second / 100
        return (
            f"ចំនួនបញ្ចុះតម្លៃ៖ **{format_number(savings)}**\n"
            f"តម្លៃចុងក្រោយ៖ **{format_number(first - savings)}**"
        )
    if mode == "margin":
        if first == 0:
            raise ValueError("ថ្លៃដើមមិនអាចស្មើសូន្យបានទេ។")
        profit = second - first
        margin = profit / second * 100 if second else 0
        return (
            f"ប្រាក់ចំណេញ៖ **{format_number(profit)}**\n"
            f"អត្រាចំណេញ៖ **{format_number(margin)}%**"
        )
    if mode == "markup":
        result = first * (1 + second / 100)
        return (
            f"ចំនួនទឹកប្រាក់បន្ថែម៖ **{format_number(result - first)}**\n"
            f"តម្លៃលក់៖ **{format_number(result)}**"
        )
    raise ValueError("មិនស្គាល់ប្រភេទការគណនាហិរញ្ញវត្ថុនេះទេ។")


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
        raise ValueError("សូមប្រើទម្រង់នេះ៖ 10 km mi")
    value, source, target = float(match.group(1)), match.group(2).lower(), match.group(3).lower()

    if source in {"c", "f", "k"} and target in {"c", "f", "k"}:
        celsius = value if source == "c" else (value - 32) * 5 / 9 if source == "f" else value - 273.15
        result = celsius if target == "c" else celsius * 9 / 5 + 32 if target == "f" else celsius + 273.15
    else:
        group = next((units for units in UNIT_GROUPS.values() if source in units and target in units), None)
        if group is None:
            raise ValueError("ឯកតាទាំងពីរនេះមិនអាចបម្លែងជាមួយគ្នាបានទេ។")
        result = value * group[source] / group[target]
    return f"{format_number(value)} {source} = **{format_number(result)} {target}**"


def calculate_statistics(text: str) -> str:
    try:
        numbers = [float(item) for item in re.split(r"[,;\s]+", text.strip()) if item]
    except ValueError as exc:
        raise ValueError("សូមបញ្ចូលលេខ ដោយបំបែកគ្នាដោយសញ្ញាក្បៀស ឬដកឃ្លា។") from exc
    if not numbers or len(numbers) > 500:
        raise ValueError("សូមបញ្ចូលលេខចាប់ពី ១ ដល់ ៥០០។")
    if not all(math.isfinite(number) for number in numbers):
        raise ValueError("សូមបញ្ចូលលេខដែលមានតម្លៃកំណត់។")
    ordered = sorted(numbers)
    count = len(numbers)
    middle = count // 2
    median = ordered[middle] if count % 2 else (ordered[middle - 1] + ordered[middle]) / 2
    mean = sum(numbers) / count
    variance = sum((number - mean) ** 2 for number in numbers) / count
    return (
        f"ចំនួនធាតុ៖ **{count}**\n"
        f"ផលបូក៖ **{format_number(sum(numbers))}**\n"
        f"មធ្យមភាគ៖ **{format_number(mean)}**\n"
        f"មេដ្យាន៖ **{format_number(median)}**\n"
        f"តម្លៃអប្បបរមា៖ **{format_number(min(numbers))}**\n"
        f"តម្លៃអតិបរមា៖ **{format_number(max(numbers))}**\n"
        f"គម្លាតស្តង់ដារប្រជាជន៖ **{format_number(math.sqrt(variance))}**"
    )


def calculate_dates(text: str) -> str:
    parts = [part.strip() for part in text.split(",")]
    if len(parts) != 2:
        raise ValueError("សូមផ្ញើកាលបរិច្ឆេទពីរ ដោយបំបែកគ្នាដោយសញ្ញាក្បៀស។")
    first, second = (date.fromisoformat(part) for part in parts)
    days = abs((second - first).days)
    return f"ចន្លោះពេល៖ **{days:,} ថ្ងៃ**\nប្រហែលជា {days / 7:.1f} សប្តាហ៍។"


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    context.user_data.pop("mode", None)
    await update.message.reply_text(
        "🧮 *Welcome to SBB24 ម៉ាស៊ីនគណនាឆ្លាតវៃ!*\n\n"
        "ជំនួយការរបស់អ្នកសម្រាប់ការគណនាប្រចាំថ្ងៃ។ សូមជ្រើសរើសឧបករណ៍ខាងក្រោម ដើម្បីចាប់ផ្តើម។",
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
        "អនុគមន៍ម៉ាស៊ីនគណនាមូលដ្ឋាន៖ sqrt, sin, cos, tan, asin, acos, atan, log, ln, "
        "abs, round, floor, ceil, factorial, pi និង e។ ការគណនាត្រីកោណមាត្រប្រើឯកតាដឺក្រេ។",
        parse_mode="Markdown",
        reply_markup=MAIN_MENU,
    )


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    context.user_data.pop("mode", None)
    await update.message.reply_text("ការគណនាបច្ចុប្បន្នត្រូវបានបោះបង់។", reply_markup=MAIN_MENU)


async def show_menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    context.user_data.pop("mode", None)
    await query.edit_message_text(
        "🧮 *SBB24 ម៉ាស៊ីនគណនាឆ្លាតវៃ*\nChoose a tool to continue:",
        reply_markup=MAIN_MENU,
        parse_mode="Markdown",
    )


MODE_LABELS = {
    "basic": "ម៉ាស៊ីនគណនាមូលដ្ឋាន",
    "percent_of": "គណនាភាគរយនៃចំនួនមួយ",
    "percent_increase": "ការកើនឡើងជាភាគរយ",
    "percent_decrease": "ការថយចុះជាភាគរយ",
    "percent_change": "ការផ្លាស់ប្តូរជាភាគរយ",
    "discount": "គណនាការបញ្ចុះតម្លៃ",
    "margin": "អត្រាចំណេញ",
    "markup": "គណនាការបន្ថែមតម្លៃ",
    "stats": "ស្ថិតិ",
    "units": "បម្លែងឯកតា",
    "dates": "គណនាកាលបរិច្ឆេទ",
}


async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    data = query.data

    if data == "home":
        context.user_data.pop("mode", None)
        await query.edit_message_text(
            "🧮 *SBB24 ម៉ាស៊ីនគណនាឆ្លាតវៃ*\nChoose a tool to continue:",
            reply_markup=MAIN_MENU,
            parse_mode="Markdown",
        )
        return
    if data == "help":
        await query.edit_message_text(
            "*How to use SBB24*\n\nChoose a tool, send the requested values, and the bot will calculate the result.\n"
            "ប្រើ /cancel ដើម្បីបញ្ឈប់ការគណនា។",
            reply_markup=MAIN_MENU,
            parse_mode="Markdown",
        )
        return
    if data == "menu:percentage":
        context.user_data.pop("mode", None)
        await query.edit_message_text("％ *ឧបករណ៍គណនាភាគរយ*\nសូមជ្រើសរើសប្រភេទការគណនា៖", reply_markup=PERCENT_MENU, parse_mode="Markdown")
        return
    if data == "menu:finance":
        context.user_data.pop("mode", None)
        await query.edit_message_text("💰 *ឧបករណ៍ហិរញ្ញវត្ថុ*\nសូមជ្រើសរើសប្រភេទការគណនា៖", reply_markup=FINANCE_MENU, parse_mode="Markdown")
        return
    if data.startswith("mode:"):
        mode = data.split(":", 1)[1]
        context.user_data["mode"] = mode
        await query.edit_message_text(
            f"*{mode.replace('_', ' ').title()}*\n\n{PROMPTS[mode]}",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ ម៉ឺនុយមេ", callback_data="home")]]),
            parse_mode="Markdown",
        )


async def handle_calculation(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    mode = context.user_data.get("mode")
    if not mode:
        await update.message.reply_text("សូមជ្រើសរើសម៉ាស៊ីនគណនាពីម៉ឺនុយជាមុនសិន។", reply_markup=MAIN_MENU)
        return

    user_input = update.message.text.strip()
    try:
        if mode == "basic":
            result = f"លទ្ធផល៖ **{format_number(safe_calculate(user_input))}**"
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
            raise ValueError("សូមជ្រើសរើសឧបករណ៍ពីម៉ឺនុយ។")
        await update.message.reply_text(
            f"✅ *លទ្ធផលនៃការគណនា*\n\n{result}",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(
                [
                    [InlineKeyboardButton("🔁 គណនាម្តងទៀត", callback_data=f"mode:{mode}")],
                    [InlineKeyboardButton("🏠 ម៉ឺនុយមេ", callback_data="home")],
                ]
            ),
        )
    except (ValueError, TypeError, ZeroDivisionError, OverflowError, SyntaxError) as exc:
        await update.message.reply_text(
            f"⚠️ {str(exc)}\n\n{PROMPTS.get(mode, 'សូមព្យាយាមម្តងទៀត។')}",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🏠 ម៉ឺនុយមេ", callback_data="home")]]),
        )


def main() -> None:
    token = os.getenv("BOT_TOKEN", "").strip()
    if not token:
        raise RuntimeError("រកមិនឃើញ BOT_TOKEN ទេ។ សូមកំណត់ Telegram bot token ជា environment variable។")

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
