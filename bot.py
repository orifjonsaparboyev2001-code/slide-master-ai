import os, logging
from dotenv import load_dotenv
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, ContextTypes, filters
from main import SlideRequest, generate

load_dotenv()
logging.basicConfig(level=logging.INFO)
HELP="Mavzuni yuboring. Masalan: Fotosintez, Amir Temur, Kvadrat tenglama."
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("SLIDE MASTER AI ga xush kelibsiz!\n\n"+HELP)
async def receive_topic(update: Update, context: ContextTypes.DEFAULT_TYPE):
    topic=update.message.text.strip()
    if len(topic)<2 or len(topic)>250:
        await update.message.reply_text("Mavzu 2–250 belgidan iborat bo‘lsin."); return
    context.user_data["topic"]=topic
    kb=[[InlineKeyboardButton("5 ta",callback_data="5"),InlineKeyboardButton("10 ta",callback_data="10"),
         InlineKeyboardButton("15 ta",callback_data="15")],
        [InlineKeyboardButton("AI",callback_data="ai"),InlineKeyboardButton("Shablon",callback_data="template")],
        [InlineKeyboardButton("PPTX",callback_data="pptx"),InlineKeyboardButton("PDF",callback_data="pdf")]]
    await update.message.reply_text("Sozlamalarni tanlang (avval slayd soni, keyin usul va format):",reply_markup=InlineKeyboardMarkup(kb))
async def choose(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q=update.callback_query; await q.answer()
    val=q.data
    if val in ("5","10","15"): context.user_data["count"]=int(val)
    elif val in ("ai","template"): context.user_data["mode"]=val
    elif val in ("pptx","pdf"): context.user_data["format"]=val
    else: return
    if all(k in context.user_data for k in ("topic","count","mode","format")):
        await q.edit_message_text("Taqdimot tayyorlanmoqda. Biroz kuting...")
        try:
            req=SlideRequest(topic=context.user_data["topic"],count=context.user_data["count"],
                mode=context.user_data["mode"],format=context.user_data["format"])
            path=generate(req)
            with open(path,"rb") as f:
                await q.message.reply_document(document=f,filename=path.name,
                    caption=f"Тayyor: {req.topic}")
            context.user_data.clear()
        except Exception as e:
            await q.message.reply_text(f"Xatolik yuz berdi: {str(e)[:300]}")
    else:
        await q.edit_message_text("Tanlov saqlandi. Qolgan sozlamalarni ham tanlang.")
def main():
    token=os.getenv("TELEGRAM_BOT_TOKEN")
    if not token: raise RuntimeError("TELEGRAM_BOT_TOKEN .env faylida ko‘rsatilmagan")
    app=Application.builder().token(token).build()
    app.add_handler(CommandHandler("start",start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND,receive_topic))
    app.add_handler(CallbackQueryHandler(choose))
    app.run_polling()
if __name__=="__main__": main()
