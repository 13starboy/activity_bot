import os
import logging
from telegram.ext import (
    Application, CommandHandler, MessageHandler, 
    ContextTypes, ConversationHandler, CallbackQueryHandler, filters
)

from config import *
from handlers import (
    start, set_profile_start, handle_gender, handle_weight,
    handle_height, handle_age, handle_activity, handle_city,
    handle_temperature_choice, handle_temperature_input, handle_weather_api,
    cancel, log_water, log_food, log_workout, check_progress,
    show_graph, give_advice, help_command, error_handler,
    set_api, handle_api_callback, reset_profile, handle_reset_callback,
    handle_manual_calories, handle_food_grams
)

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)


def main():
    if not TELEGRAM_BOT_TOKEN:
        logger.error("Токен бота не найден! Не могу запустить бота.")
        return
    
    logger.info(f"Запуск бота с токеном: {TELEGRAM_BOT_TOKEN[:10]}...")
    
    try:
        application = (
            Application.builder()
            .token(TELEGRAM_BOT_TOKEN)
            .read_timeout(30)
            .write_timeout(30)
            .connect_timeout(30)
            .pool_timeout(30)
            .build()
        )
        
        profile_conv_handler = ConversationHandler(
            entry_points=[CommandHandler('set_profile', set_profile_start)],
            states={
                GENDER: [CallbackQueryHandler(handle_gender)],
                WEIGHT: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_weight)],
                HEIGHT: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_height)],
                AGE: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_age)],
                ACTIVITY: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_activity)],
                CITY: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_city)],
                TEMPERATURE: [
                    CallbackQueryHandler(handle_temperature_choice, pattern='^temp_'),
                    MessageHandler(filters.TEXT & ~filters.COMMAND, handle_temperature_input)
                ],
                WEATHER_API: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_weather_api)],
            },
            fallbacks=[CommandHandler('cancel', cancel)],
        )
        
        api_conv_handler = ConversationHandler(
            entry_points=[CommandHandler('set_api', set_api)],
            states={
                WEATHER_API: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_weather_api)],
            },
            fallbacks=[CallbackQueryHandler(handle_api_callback, pattern='^api_')],
        )
        
        application.add_handler(profile_conv_handler)
        application.add_handler(api_conv_handler)
        application.add_handler(CommandHandler("start", start))
        application.add_handler(CommandHandler("reset_profile", reset_profile))
        application.add_handler(CommandHandler("log_water", log_water))
        application.add_handler(CommandHandler("log_food", log_food))
        application.add_handler(CommandHandler("log_workout", log_workout))
        application.add_handler(CommandHandler("check_progress", check_progress))
        application.add_handler(CommandHandler("graph", show_graph))
        application.add_handler(CommandHandler("advice", give_advice))
        application.add_handler(CommandHandler("help", help_command))
        
        application.add_handler(CallbackQueryHandler(handle_reset_callback, pattern='^reset_'))
        application.add_handler(CallbackQueryHandler(handle_api_callback, pattern='^api_'))
        
        application.add_handler(MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            lambda update, context: (
                handle_manual_calories(update, context) 
                if context.user_data.get('awaiting_calories') 
                else handle_food_grams(update, context) 
                if context.user_data.get('awaiting_grams') 
                else None
            )
        ))
        
        application.add_error_handler(error_handler)
        
        logger.info("Starting polling...")
        application.run_polling(allowed_updates=['message', 'callback_query'])
            
    except Exception as e:
        logger.error(f"Ошибка запуска бота: {e}")
        raise


if __name__ == '__main__':
    main()