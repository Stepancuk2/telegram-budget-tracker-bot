import json
import os
from typing import Any

from telegram import ReplyKeyboardMarkup, ReplyKeyboardRemove, Update
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    ContextTypes,
    ConversationHandler,
    MessageHandler,
    filters,
)

TOKEN = "8753407742:AAGqX-5bM4l61yLj8IgDIc3yDkf1QG9To_Y"
DATA_FILE = "expenses_data.json"

(
    MENU,
    ADD_CATEGORY,
    ADD_AMOUNT,
    ADD_CONFIRM,
    EDIT_SELECT,
    EDIT_CATEGORY,
    EDIT_AMOUNT,
    EDIT_CONFIRM,
    DELETE_SELECT,
    DELETE_CONFIRM,
    CLEAR_CONFIRM,
) = range(11)

MAIN_MENU = ReplyKeyboardMarkup(
    [
        ["Add expense", "View expenses"],
        ["Edit expense", "Delete expense"],
        ["Total", "Clear all"],
    ],
    resize_keyboard=True,
)

YES_NO_MENU = ReplyKeyboardMarkup(
    [["Confirm", "Cancel"]],
    resize_keyboard=True,
)

DELETE_MENU = ReplyKeyboardMarkup(
    [["Delete", "Cancel"]],
    resize_keyboard=True,
)


def load_data() -> dict[str, list[dict[str, Any]]]:
    if not os.path.exists(DATA_FILE):
        return {}

    try:
        with open(DATA_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)
            if isinstance(data, dict):
                return data
            return {}
    except (json.JSONDecodeError, OSError):
        return {}


def save_data(data: dict[str, list[dict[str, Any]]]) -> None:
    with open(DATA_FILE, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=2, ensure_ascii=False)


def get_user_expenses(user_id: int) -> list[dict[str, Any]]:
    data = load_data()
    return data.get(str(user_id), [])


def save_user_expenses(user_id: int, expenses: list[dict[str, Any]]) -> None:
    data = load_data()
    data[str(user_id)] = expenses
    save_data(data)


def generate_expense_id(expenses: list[dict[str, Any]]) -> int:
    if not expenses:
        return 1
    return max(expense["id"] for expense in expenses) + 1


def format_expenses(expenses: list[dict[str, Any]]) -> str:
    if not expenses:
        return "No expenses found."

    lines = ["Your expenses:"]
    for index, expense in enumerate(expenses, start=1):
        lines.append(
            f"{index}. {expense['category']} - {expense['amount']:.2f} (id: {expense['id']})"
        )
    return "\n".join(lines)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    await update.message.reply_text(
        "Welcome to Budget Tracker Bot.\nChoose an action:",
        reply_markup=MAIN_MENU,
    )
    context.user_data.clear()
    return MENU


async def menu_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = update.message.text

    if text == "Add expense":
        await update.message.reply_text(
            "Enter category:",
            reply_markup=ReplyKeyboardRemove(),
        )
        return ADD_CATEGORY

    if text == "View expenses":
        expenses = get_user_expenses(update.effective_user.id)
        await update.message.reply_text(
            format_expenses(expenses),
            reply_markup=MAIN_MENU,
        )
        return MENU

    if text == "Edit expense":
        expenses = get_user_expenses(update.effective_user.id)
        if not expenses:
            await update.message.reply_text(
                "No expenses to edit.",
                reply_markup=MAIN_MENU,
            )
            return MENU

        await update.message.reply_text(
            f"{format_expenses(expenses)}\n\nEnter the expense number to edit:",
            reply_markup=ReplyKeyboardRemove(),
        )
        return EDIT_SELECT

    if text == "Delete expense":
        expenses = get_user_expenses(update.effective_user.id)
        if not expenses:
            await update.message.reply_text(
                "No expenses to delete.",
                reply_markup=MAIN_MENU,
            )
            return MENU

        await update.message.reply_text(
            f"{format_expenses(expenses)}\n\nEnter the expense number to delete:",
            reply_markup=ReplyKeyboardRemove(),
        )
        return DELETE_SELECT

    if text == "Total":
        expenses = get_user_expenses(update.effective_user.id)
        total = sum(expense["amount"] for expense in expenses)
        await update.message.reply_text(
            f"Total expenses: {total:.2f}",
            reply_markup=MAIN_MENU,
        )
        return MENU

    if text == "Clear all":
        expenses = get_user_expenses(update.effective_user.id)
        if not expenses:
            await update.message.reply_text(
                "Your expense list is already empty.",
                reply_markup=MAIN_MENU,
            )
            return MENU

        await update.message.reply_text(
            "Are you sure you want to delete all expenses?",
            reply_markup=DELETE_MENU,
        )
        return CLEAR_CONFIRM

    await update.message.reply_text(
        "Choose an action from the menu.",
        reply_markup=MAIN_MENU,
    )
    return MENU


async def add_category(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    category = update.message.text.strip()

    if not category:
        await update.message.reply_text("Category cannot be empty. Enter category:")
        return ADD_CATEGORY

    context.user_data["new_category"] = category
    await update.message.reply_text("Enter amount:")
    return ADD_AMOUNT


async def add_amount(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    amount_text = update.message.text.strip().replace(",", ".")

    try:
        amount = float(amount_text)
        if amount <= 0:
            raise ValueError
    except ValueError:
        await update.message.reply_text("Please enter a valid positive number:")
        return ADD_AMOUNT

    context.user_data["new_amount"] = amount
    category = context.user_data["new_category"]

    await update.message.reply_text(
        f"Confirm expense?\n\nCategory: {category}\nAmount: {amount:.2f}",
        reply_markup=YES_NO_MENU,
    )
    return ADD_CONFIRM


async def add_confirm(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    choice = update.message.text

    if choice == "Confirm":
        user_id = update.effective_user.id
        expenses = get_user_expenses(user_id)

        new_expense = {
            "id": generate_expense_id(expenses),
            "category": context.user_data["new_category"],
            "amount": context.user_data["new_amount"],
        }

        expenses.append(new_expense)
        save_user_expenses(user_id, expenses)

        context.user_data.pop("new_category", None)
        context.user_data.pop("new_amount", None)

        await update.message.reply_text(
            "Expense added successfully.",
            reply_markup=MAIN_MENU,
        )
        return MENU

    await update.message.reply_text(
        "Add expense canceled.",
        reply_markup=MAIN_MENU,
    )
    context.user_data.pop("new_category", None)
    context.user_data.pop("new_amount", None)
    return MENU


async def edit_select(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = update.message.text.strip()
    user_id = update.effective_user.id
    expenses = get_user_expenses(user_id)

    try:
        index = int(text) - 1
        if index < 0 or index >= len(expenses):
            raise ValueError
    except ValueError:
        await update.message.reply_text("Enter a valid expense number:")
        return EDIT_SELECT

    context.user_data["edit_index"] = index
    await update.message.reply_text("Enter new category:")
    return EDIT_CATEGORY


async def edit_category(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    category = update.message.text.strip()

    if not category:
        await update.message.reply_text("Category cannot be empty. Enter new category:")
        return EDIT_CATEGORY

    context.user_data["edit_category"] = category
    await update.message.reply_text("Enter new amount:")
    return EDIT_AMOUNT


async def edit_amount(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    amount_text = update.message.text.strip().replace(",", ".")

    try:
        amount = float(amount_text)
        if amount <= 0:
            raise ValueError
    except ValueError:
        await update.message.reply_text("Please enter a valid positive number:")
        return EDIT_AMOUNT

    context.user_data["edit_amount"] = amount
    category = context.user_data["edit_category"]

    await update.message.reply_text(
        f"Confirm update?\n\nNew category: {category}\nNew amount: {amount:.2f}",
        reply_markup=YES_NO_MENU,
    )
    return EDIT_CONFIRM


async def edit_confirm(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    choice = update.message.text

    if choice == "Confirm":
        user_id = update.effective_user.id
        expenses = get_user_expenses(user_id)

        index = context.user_data["edit_index"]
        expenses[index]["category"] = context.user_data["edit_category"]
        expenses[index]["amount"] = context.user_data["edit_amount"]

        save_user_expenses(user_id, expenses)

        context.user_data.pop("edit_index", None)
        context.user_data.pop("edit_category", None)
        context.user_data.pop("edit_amount", None)

        await update.message.reply_text(
            "Expense updated successfully.",
            reply_markup=MAIN_MENU,
        )
        return MENU

    await update.message.reply_text(
        "Edit canceled.",
        reply_markup=MAIN_MENU,
    )
    context.user_data.pop("edit_index", None)
    context.user_data.pop("edit_category", None)
    context.user_data.pop("edit_amount", None)
    return MENU


async def delete_select(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = update.message.text.strip()
    user_id = update.effective_user.id
    expenses = get_user_expenses(user_id)

    try:
        index = int(text) - 1
        if index < 0 or index >= len(expenses):
            raise ValueError
    except ValueError:
        await update.message.reply_text("Enter a valid expense number:")
        return DELETE_SELECT

    context.user_data["delete_index"] = index
    expense = expenses[index]

    await update.message.reply_text(
        f"Delete this expense?\n\n{index + 1}. {expense['category']} - {expense['amount']:.2f}",
        reply_markup=DELETE_MENU,
    )
    return DELETE_CONFIRM


async def delete_confirm(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    choice = update.message.text

    if choice == "Delete":
        user_id = update.effective_user.id
        expenses = get_user_expenses(user_id)

        index = context.user_data["delete_index"]
        deleted_expense = expenses.pop(index)
        save_user_expenses(user_id, expenses)

        context.user_data.pop("delete_index", None)

        await update.message.reply_text(
            f"Deleted: {deleted_expense['category']} - {deleted_expense['amount']:.2f}",
            reply_markup=MAIN_MENU,
        )
        return MENU

    await update.message.reply_text(
        "Delete canceled.",
        reply_markup=MAIN_MENU,
    )
    context.user_data.pop("delete_index", None)
    return MENU


async def clear_confirm(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    choice = update.message.text

    if choice == "Delete":
        user_id = update.effective_user.id
        save_user_expenses(user_id, [])

        await update.message.reply_text(
            "All expenses deleted.",
            reply_markup=MAIN_MENU,
        )
        return MENU

    await update.message.reply_text(
        "Clear all canceled.",
        reply_markup=MAIN_MENU,
    )
    return MENU


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data.clear()
    await update.message.reply_text(
        "Action canceled.",
        reply_markup=MAIN_MENU,
    )
    return MENU


def main() -> None:
    app = ApplicationBuilder().token(TOKEN).build()

    conversation_handler = ConversationHandler(
        entry_points=[
            CommandHandler("start", start),
            MessageHandler(filters.Regex("^Add expense$"), menu_handler),
            MessageHandler(filters.Regex("^View expenses$"), menu_handler),
            MessageHandler(filters.Regex("^Edit expense$"), menu_handler),
            MessageHandler(filters.Regex("^Delete expense$"), menu_handler),
            MessageHandler(filters.Regex("^Total$"), menu_handler),
            MessageHandler(filters.Regex("^Clear all$"), menu_handler),
        ],
        states={
            MENU: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, menu_handler),
            ],
            ADD_CATEGORY: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, add_category),
            ],
            ADD_AMOUNT: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, add_amount),
            ],
            ADD_CONFIRM: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, add_confirm),
            ],
            EDIT_SELECT: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, edit_select),
            ],
            EDIT_CATEGORY: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, edit_category),
            ],
            EDIT_AMOUNT: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, edit_amount),
            ],
            EDIT_CONFIRM: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, edit_confirm),
            ],
            DELETE_SELECT: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, delete_select),
            ],
            DELETE_CONFIRM: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, delete_confirm),
            ],
            CLEAR_CONFIRM: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, clear_confirm),
            ],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
        allow_reentry=True,
    )

    app.add_handler(conversation_handler)

    print("Bot is running...")
    app.run_polling()


if __name__ == "__main__":
    main()