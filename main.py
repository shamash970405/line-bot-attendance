import os
from flask import Flask, request, abort
from linebot import LineBotApi, WebhookHandler
from linebot.exceptions import InvalidSignatureError
from dotenv import load_dotenv
from linebot.models import MessageEvent, TextMessage, TextSendMessage
from apscheduler.schedulers.background import BackgroundScheduler
from datetime import datetime
import pytz


load_dotenv()

app = Flask(__name__)

LINE_CHANNEL_ACCESS_TOKEN = os.getenv('LINE_CHANNEL_ACCESS_TOKEN')
LINE_CHANNEL_SECRET = os.getenv('LINE_CHANNEL_SECRET')

line_bot_api = LineBotApi(LINE_CHANNEL_ACCESS_TOKEN)
handler = WebhookHandler(LINE_CHANNEL_SECRET)

# 檢查變數是否成功讀取（防止忘記設定 .env）
if not LINE_CHANNEL_ACCESS_TOKEN or not LINE_CHANNEL_SECRET:
    raise ValueError("請確認 .env 檔案中已設定正確的 LINE Tokens！")

# 簡易的記憶體資料庫（重啟程式後會清空，適合開發測試）
checked_in_users = {}

# 設定台灣時區
tw_timezone = pytz.timezone('Asia/Taipei')




# 2. 定義清空資料的函式
def reset_attendance():
    global checked_in_users
    checked_in_users.clear()
    print("【系統訊息】已自動重置今日點名清單。")

# 3. 設定排程：每天凌晨 00:00 執行
scheduler = BackgroundScheduler()
scheduler.add_job(func=reset_attendance, trigger='cron', hour=0, minute=0)
scheduler.start()

@app.route("/callback", methods=['POST'])
def callback():
    signature = request.headers['X-Line-Signature']
    body = request.get_data(as_text=True)

    try:
        handler.handle(body, signature)
    except InvalidSignatureError:
        abort(400)

    return 'OK'

@handler.add(MessageEvent, message=TextMessage)
def handle_message(event):
    user_text = event.message.text.strip()
    user_id = event.source.user_id

    # 4 個空格縮排
    if user_text == "1":
        profile = line_bot_api.get_profile(user_id)
        user_name = profile.display_name
        now_time = datetime.now(tw_timezone).strftime("%H:%M:%S")
        checked_in_users[user_id] = {
            "name": user_name,
            "time": now_time
        }
        reply_text = f"{user_name} 點名成功！\n時間：{now_time}"

    # 4 個空格縮排，必須與上面的 if 完美對齊
    elif user_text == "ls" or user_text == "LS":
        if not checked_in_users:
            reply_text = "目前還沒有人點名。"
        else:
            formatted_list = []
            for user in checked_in_users.values():
                formatted_list.append(f"• {user['name']} ({user['time']})")
                
            reply_text = "已點名清單：\n" + "\n".join(formatted_list)
            
    # 4 個空格縮排
    else:
        return

    line_bot_api.reply_message(
        event.reply_token,
        TextSendMessage(text=reply_text)
    )

if __name__ == "__main__":
    # 本地測試使用 5000 port
    app.run(port=5001)