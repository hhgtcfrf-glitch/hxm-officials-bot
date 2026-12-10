import os
import requests
import sqlite3
import threading
from flask import Flask, request

app = Flask(name)

TOKEN = os.getenv("9039950403:AAGXYg2ZMQKtmqFHJW6_2becPB76EHatfW8")
ADMIN_ID = os.getenv("8587355575")
BASE_URL = os.getenv("BASE_URL")
SECRET = os.getenv("WEBHOOK_SECRET")

API = f'' 9039950403:AAGXYg2ZMQKtmqFHJW6_2becPB76EHatfW8

def db():
return sqlite3.connect("/tmp/hxm.db")

def setup():
con = db()
con.execute("""
CREATE TABLE IF NOT EXISTS settings (
key TEXT PRIMARY KEY,
value TEXT
)
""")
con.execute("""
CREATE TABLE IF NOT EXISTS files (
id INTEGER PRIMARY KEY,
file_id TEXT,
name TEXT
)
""")
con.commit()
con.close()

def send(chat, text, markup=None):
data = {"chat_id": chat, "text": text}
if markup:
data["reply_markup"] = markup
return requests.post(API + "/sendMessage", json=data).json()

def save(key, value):
con = db()
con.execute(
"INSERT OR REPLACE INTO settings VALUES (?,?)",
(key, value)
)
con.commit()
con.close()

def get(key):
con = db()
row = con.execute(
"SELECT value FROM settings WHERE key=?",
(key,)
).fetchone()
con.close()
return row[0] if row else ""

def channels():
return [x for x in get("channels").splitlines() if x]

def is_admin(uid):
return str(uid) == str(ADMIN_ID)

def admin_menu():
return {
"inline_keyboard": [
[{"text": "📢 Set Channels", "callback_data": "channels"}],
[{"text": "📁 Upload Guide", "callback_data": "upload"}],
[{"text": "📊 Bot Status", "callback_data": "status"}]
]
}

def join_menu():
buttons = []
for i, ch in enumerate(channels(), 1):
buttons.append([{
"text": f"Join Channel {i}",
"url": "https://t.me/" + ch.replace("@", "")
}])

buttons.append([{  
    "text": "♻️ Try Again",  
    "callback_data": "verify"  
}])  
return {"inline_keyboard": buttons}

def check_join(uid):
for ch in channels():
r = requests.post(API + "/getChatMember", json={
"chat_id": ch,
"user_id": uid
}).json()

if not r.get("ok"):  
        return False  

    if r["result"]["status"] in ["left", "kicked"]:  
        return False  

return True

def delete_later(chat, mid):
def remove():
requests.post(API + "/deleteMessage", json={
"chat_id": chat,
"message_id": mid
})
t = threading.Timer(1800, remove)
t.daemon = True
t.start()

def send_file(chat):
con = db()
row = con.execute(
"SELECT file_id FROM files WHERE id=1"
).fetchone()
con.close()

if not row:  
    send(chat, "Admin এখনো ফাইল আপলোড করেনি।")  
    return  

r = requests.post(API + "/sendDocument", json={  
    "chat_id": chat,  
    "document": row[0],  
    "caption": "✅ HXM OFFICIALS"  
}).json()  

if r.get("ok"):  
    delete_later(chat, r["result"]["message_id"])

def process(u):
m = u.get("message")

if m:  
    chat = m["chat"]["id"]  
    uid = m["from"]["id"]  
    text = m.get("text", "")  

    if m.get("document") and is_admin(uid):  
        con = db()  
        con.execute(  
            "INSERT OR REPLACE INTO files VALUES (1,?,?)",  
            (m["document"]["file_id"],  
             m["document"].get("file_name", "document"))  
        )  
        con.commit()  
        con.close()  
        send(chat, "✅ Document আপলোড হয়েছে!")  
        return  

    if text == "/start":  
        if is_admin(uid):  
            send(chat, "👑 HXM OFFICIALS ADMIN", admin_menu())  
        else:  
            send(chat, "সব ৬টি Channel Join করে Try Again চাপো।",  
                 join_menu())  
        return  

    if text == "/admin":  
        if is_admin(uid):  
            send(chat, "👑 Admin Panel", admin_menu())  
        else:  
            send(chat, "⛔ Access Denied")  
        return  

    if text.startswith("/setchannels"):  
        if not is_admin(uid):  
            return  

        ch = text.splitlines()[1:]  
        if len(ch) == 6 and all(x.startswith("@") for x in ch):  
            save("channels", "\n".join(ch))  
            send(chat, "✅ ৬টি Channel Saved!")  
        else:  
            send(chat,  
            "/setchannels\n@channel1\n@channel2\n@channel3\n@channel4\n@channel5\n@channel6")  
        return  

cb = u.get("callback_query")  
if cb:  
    uid = cb["from"]["id"]  
    chat = cb["message"]["chat"]["id"]  
    data = cb["data"]  

    requests.post(API + "/answerCallbackQuery", json={  
        "callback_query_id": cb["id"]  
    })  

    if data == "verify":  
        if check_join(uid):  
            send_file(chat)  
        else:  
            send(chat, "❌ সব Channel Join করো।", join_menu())  

    elif is_admin(uid):  
        if data == "channels":  
            send(chat, "৬টি Channel দিতে /setchannels ব্যবহার করো।")  
        elif data == "upload":  
            send(chat, "আমাকে একটি Document পাঠাও।")  
        elif data == "status":  
            send(chat, f"Channels: {len(channels())}/6")

@app.get("/")
def home():
return "HXM OFFICIALS RUNNING"

@app.post("/webhook/" + SECRET)
def webhook():
u = request.get_json(silent=True)
if u:
process(u)
return "OK"

setup()

requests.post(API + "/setWebhook", json={
"url": BASE_URL + "/webhook/" + SECRET
})
