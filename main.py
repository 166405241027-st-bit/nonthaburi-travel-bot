from fastapi import FastAPI, Request, BackgroundTasks, Header, HTTPException
from linebot import LineBotApi, WebhookHandler
from linebot.exceptions import InvalidSignatureError
from linebot.models import MessageEvent, TextMessage, TextSendMessage
import google.generativeai as genai
import os

app = FastAPI()

# 🔑 ดึงค่า Token จากระบบ (เราจะไปกรอกในเว็บ Vercel ทีหลังเพื่อความปลอดภัย)
LINE_CHANNEL_ACCESS_TOKEN = os.getenv("LINE_CHANNEL_ACCESS_TOKEN")
LINE_CHANNEL_SECRET = os.getenv("LINE_CHANNEL_SECRET")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

line_bot_api = LineBotApi(LINE_CHANNEL_ACCESS_TOKEN)
handler = WebhookHandler(LINE_CHANNEL_SECRET)
genai.configure(api_key=GEMINI_API_KEY)

# 🤖 ตัวตนของ AI
system_prompt = (
    "คุณคือ 'น้องนนท์' AI แนะนำการท่องเที่ยวนนทบุรี ตอบเป็นกันเอง สนุกสนาน "
    "เน้นแนะนำสถานที่ท่องเที่ยว ร้านอาหาร คาเฟ่ ในจังหวัดนนทบุรี "
    "และให้ลิงก์นำทางเสมอเมื่อแนะนำสถานที่"
)
model = genai.GenerativeModel('gemini-1.5-flash', system_instruction=system_prompt)

@app.get("/")
def read_root():
    return {"status": "Nonthaburi Bot is Online!"}

@app.post("/webhook")
async def webhook(request: Request, background_tasks: BackgroundTasks, x_line_signature: str = Header(None)):
    body = await request.body()
    try:
        background_tasks.add_task(handler.handle, body.decode("utf-8"), x_line_signature)
    except InvalidSignatureError:
        raise HTTPException(status_code=400, detail="Invalid signature")
    return "OK"

@handler.add(MessageEvent, message=TextMessage)
def handle_message(event):
    user_message = event.message.text
    reply_token = event.reply_token
    
    # 1. ส่งข้อความให้ Gemini AI คิดคำตอบ
    try:
        response = model.generate_content(user_message)
        ai_reply = response.text
    except Exception:
        ai_reply = "ขออภัยด้วยนะค้าบ ระบบขัดข้องนิดหน่อย ลองใหม่อีกครั้งนะครับ!"

    # 2. จำลองระบบดักจับคำเพื่อส่ง Link นำทาง (Deep Linking) ของแท้แบบฟรี
    navigation_link = ""
    if "เกาะเกร็ด" in user_message:
        navigation_link = "\n\n📍 นำทางไปท่าเรือเกาะเกร็ด: https://www.google.com/maps/search/?api=1&query=13.9130,100.4898"
    elif "วัดเล่งเน่ยยี่" in user_message or "วัดบรมราชา" in user_message:
        navigation_link = "\n\n📍 นำทางไปวัดเล่งเน่ยยี่ 2: https://www.google.com/maps/search/?api=1&query=13.9133,100.4223"

    final_text = f"{ai_reply}{navigation_link}"

    # 3. ตอบกลับไปที่ LINE
    line_bot_api.reply_message(reply_token, TextSendMessage(text=final_text))