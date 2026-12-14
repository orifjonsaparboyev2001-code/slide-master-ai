SLIDE MASTER AI — boshlang‘ich ishlaydigan loyiha

MUHIM:
- Android telefonning o‘zi serverni 24/7 ishlatib turmaydi. Sayt va botni internetdagi hostingga joylash kerak.
- AI rejimi uchun OpenAI API kaliti kerak; API ishlatish pullik bo‘lishi mumkin.
- Telegram bot tokenini BotFather orqali o‘zingiz yarating. Token va API kalitni hech kimga yubormang.
- Shablon rejimi API kalitisiz ham ishlaydi. AI kaliti bo‘lmasa, AI rejimi o‘rniga oddiy namunaviy kontent qaytadi.

LOCAL TEST (kompyuter yoki bulutli hosting):
1. Python 3.11+ o‘rnating.
2. Terminalda: pip install -r requirements.txt
3. .env.example faylini .env deb nusxalang va kalitlarni o‘zingiz kiriting.
4. Sayt: uvicorn main:app --host 0.0.0.0 --port 8000
5. Bot: python bot.py

DEPLOY:
- GitHub akkaunt ochib loyiha fayllarini repository ga yuklang.
- Python web service hosting tanlang.
- Build command: pip install -r requirements.txt
- Start command: uvicorn main:app --host 0.0.0.0 --port $PORT
- Environment variables: OPENAI_API_KEY, OPENAI_MODEL, TELEGRAM_BOT_TOKEN
- Telegram botni alohida worker/service sifatida ishga tushiring: python bot.py
- Bir hostingda web va botni bitta jarayonda ishga tushirmang; alohida service qulayroq.

CHEKLOVLAR:
Bu MVP boshlang‘ich versiya. U matnli slaydlar va sodda dizayn yaratadi; avtomatik internetdan rasm qidirish, murakkab diagrammalar, foydalanuvchi akkauntlari va to‘liq tahrirlash muharriri hali qo‘shilmagan.
