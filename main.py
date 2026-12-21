from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters

TOKEN = "9218932960:AAH1hIuyMmLmRDb15AVGZ0o0RD6cajdj2Vs"

# Responds when you send /start
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Hello! Your bot is up and running.")

# Repeats back any normal text message you send
async def echo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_text = update.message.text
    await update.message.reply_text(f"You said: {user_text}")

def main():
    # Initialize the bot application
    app = Application.builder().token(TOKEN).build()

    # Register command and message handlers
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, echo))

    print("Bot is running... Press Ctrl+C to stop.")
    # Start polling Telegram for new messages
    app.run_polling()

if __name__ == "__main__":
    main()
