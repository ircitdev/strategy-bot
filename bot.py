import logging
import os
from typing import Optional

import telegram  # для Update.ALL_TYPES в run_polling
from telegram import Update, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import (
    Application, CommandHandler, MessageHandler, filters,
    ConversationHandler, CallbackQueryHandler, ContextTypes
)

from constants import (
    START, INTRO_NAME, INTRO_AGE, INTRO_LOCATION, AFTER_SUBSCRIPTION, AFTER_INTRO,
    QUESTION, WAITING_FOR_CLARIFICATION, VOICE_CONFIRMATION, FINISHED,
    GROUP_CHAT_ID, ADMIN_USER_IDS,
    TELEGRAM_BOT_TOKEN, USE_WEBHOOK, WEBHOOK_URL, WEBAPP_HOST, WEBAPP_PORT,
    REMIND_AFTER_HOURS, REMIND_SECOND_AFTER_HOURS, REMINDER_CHECK_INTERVAL_MINUTES
)
from logger import setup_logger
from database import (
    SessionLocal, get_or_create_user, update_user_intro, set_status, set_progress,
    save_answer, get_answers_concat, users_needing_reminders
)
from messages import INTRO_QUESTIONS, INTRO_IMAGES, QUESTIONNAIRE_QUESTIONS, QUESTIONNAIRE_IMAGES
from openai_helpers import review_answer, transcribe_audio
from pdf_generator import generate_strategy_pdf
from strategy_analyzer import StrategyAnalyzer

logger = setup_logger()


# ---------- Helper for sending messages with fallback ----------
async def send_question_message(message, index, questions, images):
    """Send question with image, fallback to text-only if image fails"""
    question_text = questions[index]
    
    if index < len(images):
        image_url = images[index]
        try:
            await message.reply_photo(photo=image_url, caption=question_text)
            return
        except Exception as e:
            logger.warning(f"Failed to send image {image_url}: {e}")
    
    # Fallback to text-only message
    await message.reply_text(question_text)


# ---------- Helpers ----------
def db_session():
    return SessionLocal()


def ready_keyboard():
    kb = [
        [InlineKeyboardButton("Готов ✅", callback_data="ready")],
        [InlineKeyboardButton("FAQ ❓", url="https://t.me/DusenkoAsk_bot")]
    ]
    return InlineKeyboardMarkup(kb)


def after_intro_keyboard():
    kb = [[InlineKeyboardButton("Я подписался ✅", callback_data="check_subscription")]]
    return InlineKeyboardMarkup(kb)


def start_questionnaire_keyboard():
    kb = [[InlineKeyboardButton("Перейти к анкете ▶️", callback_data="start_questionnaire")]]
    return InlineKeyboardMarkup(kb)


def voice_confirmation_keyboard():
    kb = [
        [InlineKeyboardButton("✅ Отправить", callback_data="send_answer")],
        [InlineKeyboardButton("✏️ Дополнить", callback_data="edit_answer")]
    ]
    return InlineKeyboardMarkup(kb)


# ---------- Handlers ----------
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    with db_session() as s:
        dbu = get_or_create_user(s, user.id, user.username)
        set_status(s, dbu, "new")
        set_progress(s, dbu, 0)

    text = f"Привет, {user.first_name}! Я помогу создать твою персональную стратегию. Нажми «Готов» чтобы начать."
    await update.message.reply_text(text, reply_markup=ready_keyboard())
    return START


async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if query.data == "ready":
        await send_question_message(query.message, 0, INTRO_QUESTIONS, INTRO_IMAGES)
        return INTRO_NAME
    return START


async def intro_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    with db_session() as s:
        user = get_or_create_user(s, update.effective_user.id, update.effective_user.username)
        update_user_intro(s, user, name=update.message.text)
    await send_question_message(update.message, 1, INTRO_QUESTIONS, INTRO_IMAGES)
    return INTRO_AGE


async def intro_age(update: Update, context: ContextTypes.DEFAULT_TYPE):
    txt = update.message.text.strip()
    age = None
    try:
        age = int("".join(filter(str.isdigit, txt)))
    except Exception:
        pass
    with db_session() as s:
        user = get_or_create_user(s, update.effective_user.id, update.effective_user.username)
        update_user_intro(s, user, age=age)
    await send_question_message(update.message, 2, INTRO_QUESTIONS, INTRO_IMAGES)
    return INTRO_LOCATION


async def intro_location(update: Update, context: ContextTypes.DEFAULT_TYPE):
    with db_session() as s:
        user = get_or_create_user(s, update.effective_user.id, update.effective_user.username)
        update_user_intro(s, user, location=update.message.text)
        set_status(s, user, "in_progress")
    await update.message.reply_text(
        "Пожалуйста, подпишись на канал @DusenkoRoman, затем нажми кнопку ниже.",
        reply_markup=after_intro_keyboard()
    )
    return AFTER_SUBSCRIPTION


async def check_subscription(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    # Check subscription using get_chat_member if bot has admin rights
    try:
        member = await context.bot.get_chat_member("@DusenkoRoman", query.from_user.id)
        if member.status in ["left", "kicked"]:
            await query.message.reply_text("Пожалуйста, подпишитесь на канал @DusenkoRoman и попробуйте снова.")
            return AFTER_SUBSCRIPTION
    except Exception:
        # If we can't check membership (no admin rights), continue anyway
        pass
    await query.message.reply_text(
        "Спасибо за подписку! Начинаем анкету.\n\n"
        "💬 Отвечать можно как текстом, так и голосовыми сообщениями.\n"
        "❓ Кнопка FAQ откроет ссылку https://dusenko.ru/persstrbotfaq", 
        reply_markup=start_questionnaire_keyboard()
    )
    return AFTER_INTRO


async def questionnaire_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    idx = 0
    await send_question_message(query.message, idx, QUESTIONNAIRE_QUESTIONS, QUESTIONNAIRE_IMAGES)
    return QUESTION


async def questionnaire_question(update: Update, context: ContextTypes.DEFAULT_TYPE):
    with db_session() as s:
        user = get_or_create_user(s, update.effective_user.id, update.effective_user.username)
        idx = user.progress
        
        # Validate progress index
        if idx >= len(QUESTIONNAIRE_QUESTIONS):
            logger.error(f"User {user.telegram_id} has invalid progress {idx}")
            set_status(s, user, "finished")
            await update.message.reply_text("Анкета уже завершена.")
            return FINISHED
            
        question = QUESTIONNAIRE_QUESTIONS[idx]
        answer_text = update.message.text
        ok, clar = review_answer(question, answer_text)
        if ok:
            save_answer(s, user, idx, answer_text)
            idx += 1
            set_progress(s, user, idx)
            if idx >= len(QUESTIONNAIRE_QUESTIONS):
                set_status(s, user, "finished")
                await finalize_questionnaire(update, s, user)
                return FINISHED
            await send_question_message(update.message, idx, QUESTIONNAIRE_QUESTIONS, QUESTIONNAIRE_IMAGES)
            return QUESTION
        else:
            await update.message.reply_text(clar)
            return WAITING_FOR_CLARIFICATION


async def handle_voice_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle voice messages in questionnaire"""
    voice = update.message.voice
    
    # Download voice file
    try:
        file = await context.bot.get_file(voice.file_id)
        file_bytes = await file.download_as_bytearray()
        
        # Transcribe audio
        transcription = await transcribe_audio(bytes(file_bytes), f"voice_{voice.file_id}.ogg")
        
        if transcription:
            # Store transcription temporarily in user data
            context.user_data['voice_transcription'] = transcription
            
            await update.message.reply_text(
                f"🎤 *Ваш голосовой ответ:*\n\n{transcription}\n\n*Желаете дополнить или отправить ответ?*",
                reply_markup=voice_confirmation_keyboard(),
                parse_mode='Markdown'
            )
            return VOICE_CONFIRMATION
        else:
            await update.message.reply_text(
                "❌ Не удалось распознать голосовое сообщение. Пожалуйста, попробуйте еще раз или напишите текстом."
            )
            return QUESTION
            
    except Exception as e:
        logger.error(f"Voice message handling error: {e}")
        await update.message.reply_text(
            "❌ Произошла ошибка при обработке голосового сообщения. Пожалуйста, попробуйте еще раз."
        )
        return QUESTION


async def handle_voice_confirmation(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle voice message confirmation buttons"""
    query = update.callback_query
    await query.answer()
    
    if query.data == "send_answer":
        # Process the transcribed text as a regular answer
        transcription = context.user_data.get('voice_transcription', '')
        if transcription:
            # Create a mock update with the transcription as text
            mock_message = type('MockMessage', (), {'text': transcription})()
            mock_update = type('MockUpdate', (), {
                'message': mock_message,
                'effective_user': update.effective_user
            })()
            
            # Process as regular text answer
            result = await questionnaire_question(mock_update, context)
            await query.message.edit_text("✅ Ваш ответ записан!")
            return result
        else:
            await query.message.edit_text("❌ Ошибка: текст не найден. Попробуйте снова.")
            return QUESTION
            
    elif query.data == "edit_answer":
        await query.message.edit_text(
            "✏️ Напишите дополнения к вашему ответу текстом или отправьте новое голосовое сообщение:"
        )
        # Stay in QUESTION state to allow editing
        return QUESTION


async def clarification_response(update: Update, context: ContextTypes.DEFAULT_TYPE):
    with db_session() as s:
        user = get_or_create_user(s, update.effective_user.id, update.effective_user.username)
        idx = user.progress
        
        # Validate progress index
        if idx >= len(QUESTIONNAIRE_QUESTIONS):
            logger.error(f"User {user.telegram_id} has invalid progress {idx}")
            set_status(s, user, "finished")
            await update.message.reply_text("Анкета уже завершена.")
            return FINISHED
            
        save_answer(s, user, idx, update.message.text)
        idx += 1
        set_progress(s, user, idx)
        if idx >= len(QUESTIONNAIRE_QUESTIONS):
            set_status(s, user, "finished")
            await finalize_questionnaire(update, s, user)
            return FINISHED
        await send_question_message(update.message, idx, QUESTIONNAIRE_QUESTIONS, QUESTIONNAIRE_IMAGES)
        return QUESTION


async def finalize_questionnaire(update: Update, session, user):
    # Сбор ответов и генерация интеллектуального PDF
    from database import Answer
    from sqlalchemy import select
    
    # Получаем структурированные ответы
    answer_rows = session.execute(
        select(Answer).where(Answer.user_id == user.id).order_by(Answer.question_id)
    ).scalars().all()
    
    # Создаем словарь ответов по индексам вопросов
    answers_dict = {row.question_id: row.answer for row in answer_rows}
    
    # Создаем анализатор и проводим комплексный анализ
    analyzer = StrategyAnalyzer()
    
    try:
        # Выполняем интеллектуальный анализ
        await update.message.reply_text("🔍 Анализирую ваши ответы и формирую персональную стратегию...")
        
        analysis = analyzer.generate_comprehensive_analysis(answers_dict)
        
        # Добавляем оригинальные ответы для новой mindmap системы
        analysis['original_answers'] = answers_dict
        
        # Формируем мета-информацию
        title = "🎯 Персональная стратегия развития"
        meta = (
            f"Имя: {user.name or 'Не указано'}\n"
            f"Возраст: {user.age or 'Не указано'}\n"
            f"Город: {user.location or 'Не указано'}\n"
            f"Telegram: @{user.username or 'Не указано'}\n"
            f"Дата создания: {user.updated_at.strftime('%d.%m.%Y') if user.updated_at else 'Сегодня'}"
        )
        
        # Исходный контент с ответами
        content = get_answers_concat(session, user)
        
        # Создаем PDF с анализом
        os.makedirs("out", exist_ok=True)
        pdf_path = f"out/strategy_{user.telegram_id}.pdf"
        generate_strategy_pdf(pdf_path, title, meta, content, analysis)
        
        await update.message.reply_text("✅ Ваша персональная стратегия готова! Отправляю подробный анализ...")
        
        # Отправляем краткую сводку в чат
        summary = f"""
🎯 <b>КРАТКАЯ СВОДКА ВАШЕЙ СТРАТЕГИИ</b>

<b>📊 Анализ мечты и ценности:</b>
{analysis['dreams_values_analysis']['analysis'][:200]}...

<b>💡 Ключевые рекомендации:</b>
{analysis['recommendations'][:300]}...

📄 <i>Полный анализ отправлен в PDF-файле</i>
        """
        
        await update.message.reply_text(summary, parse_mode='HTML')
        
        # Отправляем файл (PDF или HTML)
        if os.path.exists(pdf_path):
            if pdf_path.endswith('.html'):
                # Отправляем HTML файл как документ
                with open(pdf_path, "rb") as file:
                    await update.message.reply_document(
                        document=file,
                        caption="📋 Ваша персональная стратегия (HTML файл - откройте в браузере)"
                    )
            else:
                # Отправляем PDF файл
                with open(pdf_path, "rb") as pdf_file:
                    await update.message.reply_document(
                        document=pdf_file,
                        caption="📋 Ваша персональная стратегия с детальным анализом"
                    )
        else:
            await update.message.reply_text("❌ Произошла ошибка при создании файла стратегии")
            
    except Exception as e:
        logger.error(f"Strategy analysis error: {e}")
        # Fallback к простому PDF если анализ не удался
        content = get_answers_concat(session, user)
        title = "Персональная стратегия"
        meta = (
            f"Имя: {user.name or ''}\n"
            f"Возраст: {user.age or ''}\n"
            f"Город: {user.location or ''}\n"
            f"Telegram: @{user.username or ''}"
        )
        
        os.makedirs("out", exist_ok=True)
        pdf_path = f"out/strategy_{user.telegram_id}.pdf"
        generate_strategy_pdf(pdf_path, title, meta, content)
        
        await update.message.reply_text("✅ Ваша персональная стратегия готова!")
        
        # Отправляем файл (PDF или HTML)
        if os.path.exists(pdf_path):
            if pdf_path.endswith('.html'):
                # Отправляем HTML файл как документ
                with open(pdf_path, "rb") as file:
                    await update.message.reply_document(
                        document=file,
                        caption="📋 Ваша персональная стратегия (HTML файл - откройте в браузере)"
                    )
            else:
                # Отправляем PDF файл
                with open(pdf_path, "rb") as pdf_file:
                    await update.message.reply_document(document=pdf_file)
        else:
            await update.message.reply_text("❌ Произошла ошибка при создании файла стратегии")


async def receive_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # После завершения анкеты — простая пересылка в группу + echo
    try:
        await context.bot.forward_message(
            chat_id=GROUP_CHAT_ID,
            from_chat_id=update.effective_chat.id,
            message_id=update.message.message_id
        )
    except Exception as e:
        logger.warning(f"Cannot forward to group: {e}")
    await update.message.reply_text("Спасибо! Твоё сообщение передано команде.")


async def admin_broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if user_id not in ADMIN_USER_IDS:
        return
    args = update.message.text.split(maxsplit=2)
    if len(args) < 3:
        await update.message.reply_text("Формат: /BROADCAST [ALL|WAIT|OK] <текст>")
        return
    segment, text = args[1].upper(), args[2]

    # Простая версия: рассылаем всем пользователям в БД по сегменту
    from sqlalchemy import select
    from database import SessionLocal, User
    with SessionLocal() as s:
        q = select(User.telegram_id)
        if segment == "WAIT":
            q = q.where(User.status == "in_progress")
        elif segment == "OK":
            q = q.where(User.status == "finished")
        users = [x[0] for x in s.execute(q).all()]
    sent = 0
    for uid in users:
        try:
            await context.bot.send_message(chat_id=uid, text=text)
            sent += 1
        except Exception as e:
            logger.warning(f"Broadcast to {uid} failed: {e}")
    await update.message.reply_text(f"Готово. Разослано: {sent}")


# ---------- Reminders via APScheduler ----------
async def reminder_job_standalone(application):
    """Standalone reminder job for APScheduler"""
    from database import SessionLocal
    with SessionLocal() as s:
        users1 = users_needing_reminders(s, REMIND_AFTER_HOURS)
        users2 = users_needing_reminders(s, REMIND_SECOND_AFTER_HOURS)
    ids_to_ping = {u.telegram_id for u in (users1 + users2)}
    for uid in ids_to_ping:
        try:
            await application.bot.send_message(
                chat_id=uid,
                text="Напоминание: вы не завершили анкету. Нажмите, чтобы продолжить — мы сохранили прогресс 💡"
            )
        except Exception as e:
            logger.warning(f"Reminder to {uid} failed: {e}")


# ---------- Entry point ----------
def main():
    token = TELEGRAM_BOT_TOKEN
    
    # Build application without JobQueue to avoid compatibility issues
    application = Application.builder().token(token).job_queue(None).build()

    conv_handler = ConversationHandler(
        entry_points=[CommandHandler('start', start)],
        states={
            START: [CallbackQueryHandler(button_handler)],
            INTRO_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, intro_name)],
            INTRO_AGE: [MessageHandler(filters.TEXT & ~filters.COMMAND, intro_age)],
            INTRO_LOCATION: [MessageHandler(filters.TEXT & ~filters.COMMAND, intro_location)],
            AFTER_SUBSCRIPTION: [CallbackQueryHandler(check_subscription, pattern='^check_subscription$')],
            AFTER_INTRO: [CallbackQueryHandler(questionnaire_start)],
            QUESTION: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, questionnaire_question),
                MessageHandler(filters.VOICE, handle_voice_message)
            ],
            WAITING_FOR_CLARIFICATION: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, clarification_response),
                MessageHandler(filters.VOICE, handle_voice_message)
            ],
            VOICE_CONFIRMATION: [CallbackQueryHandler(handle_voice_confirmation)],
            FINISHED: [MessageHandler(filters.ALL & ~filters.COMMAND, receive_message)],
        },
        fallbacks=[CommandHandler('start', start)],
        per_message=False
    )

    application.add_handler(conv_handler)
    application.add_handler(CommandHandler('BROADCAST', admin_broadcast))

    # Use APScheduler for reminders - will be started with the bot
    from apscheduler.schedulers.asyncio import AsyncIOScheduler
    
    scheduler = AsyncIOScheduler()
    scheduler.add_job(
        reminder_job_standalone, 
        'interval',
        minutes=REMINDER_CHECK_INTERVAL_MINUTES,
        args=[application]
    )
    
    # Start scheduler with the application
    async def post_init(app):
        scheduler.start()
        
    async def post_shutdown(app):
        scheduler.shutdown()
        
    application.post_init = post_init
    application.post_shutdown = post_shutdown

    # Запуск бота (синхронный вызов; внутри PTB сам управляет event loop)
    if USE_WEBHOOK and WEBHOOK_URL:
        listen_host = WEBAPP_HOST or os.getenv("WEBAPP_HOST", "0.0.0.0")
        listen_port = int(WEBAPP_PORT or os.getenv("WEBAPP_PORT", "8443"))
        application.run_webhook(
            listen=listen_host,
            port=listen_port,
            webhook_url=WEBHOOK_URL,
            allowed_updates=telegram.Update.ALL_TYPES,
        )
    else:
        application.run_polling(allowed_updates=telegram.Update.ALL_TYPES)


if __name__ == '__main__':
    main()
