"""Telegram bot with voice notes support."""
import logging
import os
import asyncio
from typing import Optional

logger = logging.getLogger(__name__)


class TelegramBot:
    def __init__(self, token: Optional[str] = None, allowed_chat_id: Optional[int] = None) -> None:
        self.token = token or os.getenv("TELEGRAM_BOT_TOKEN", "")
        self.allowed_chat_id = allowed_chat_id
        self._app = None

    def is_configured(self) -> bool:
        return bool(self.token)

    def is_authorized(self, chat_id: int) -> bool:
        if self.allowed_chat_id is None:
            return True  # Allow all if no restriction
        return chat_id == self.allowed_chat_id

    async def start(self) -> None:
        """Start the Telegram bot polling."""
        if not self.is_configured():
            logger.warning("Telegram bot not configured. Set TELEGRAM_BOT_TOKEN env var.")
            return

        try:
            from telegram import Update
            from telegram.ext import Application, MessageHandler, filters, ContextTypes

            app = Application.builder().token(self.token).build()

            async def handle_voice(update: Update, context: ContextTypes.DEFAULT_TYPE):
                chat_id = update.effective_chat.id
                if not self.is_authorized(chat_id):
                    await update.message.reply_text("Unauthorized chat.")
                    return

                # Download voice note
                voice = update.message.voice
                file = await context.bot.get_file(voice.file_id)
                file_path = await file.download_to_drive()

                # Transcribe via STT
                from app.voice.stt import STT
                stt = STT()
                text = stt.transcribe_file(str(file_path))

                # Process as chat (would need backend integration)
                await update.message.reply_text(f"Heard: {text}")

            async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
                chat_id = update.effective_chat.id
                if not self.is_authorized(chat_id):
                    await update.message.reply_text("Unauthorized chat.")
                    return

                text = update.message.text
                await update.message.reply_text(f"JARVIS: {text}")

            app.add_handler(MessageHandler(filters.VOICE, handle_voice))
            app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))

            self._app = app
            await app.initialize()
            await app.start()
            await app.updater.start_polling()
            logger.info("Telegram bot started")
        except ImportError:
            logger.warning("python-telegram-bot not installed. Run: pip install python-telegram-bot")
        except Exception as exc:
            logger.error(f"Telegram bot failed: {exc}")

    async def stop(self) -> None:
        if self._app:
            await self._app.stop()
            await self._app.shutdown()
