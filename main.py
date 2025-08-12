from fastapi import FastAPI, Request
from starlette.responses import RedirectResponse
from authlib.integrations.starlette_client import OAuth
from starlette.config import Config
import os, base64, requests
from email.mime.text import MIMEText
from apscheduler.schedulers.background import BackgroundScheduler
from starlette.middleware.sessions import SessionMiddleware
from dotenv import load_dotenv

load_dotenv()

os.environ["GOOGLE_CLIENT_ID"] = os.getenv("GOOGLE_CLIENT_ID")
os.environ["GOOGLE_CLIENT_SECRET"] = os.getenv("GOOGLE_CLIENT_SECRET")
os.environ["SECRET_KEY"] = os.getenv("SECRET_KEY")

config = Config(environ=os.environ)


# main.py
secret_key=os.getenv("SECRET_KEY")
config = Config(".env")
app = FastAPI()
app.add_middleware(
    SessionMiddleware,
    secret_key=config("SECRET_KEY"),
)
oauth = OAuth(config)

oauth.register(
    name="google",
    client_id=config("GOOGLE_CLIENT_ID"),
    client_secret=config("GOOGLE_CLIENT_SECRET"),
    server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
    client_kwargs={
        "scope": "openid email profile https://www.googleapis.com/auth/gmail.send"
    }
)

# Temporary storage for tokens (use DB in production)
USER_TOKENS = {}

@app.get("/login")
async def login(request: Request):
    redirect_uri = request.url_for("auth")
    return await oauth.google.authorize_redirect(request, redirect_uri)


@app.get("/auth")
async def auth(request: Request):
    token = await oauth.google.authorize_access_token(request)
    user_info = token.get("userinfo")
    email = user_info["email"]

    USER_TOKENS[email] = token["access_token"]
    return {"message": f"Logged in as {email}", "access_token": token["access_token"]}

def send_gmail_message(access_token: str, to_email: str, subject: str, message_text: str):
    message = MIMEText(message_text)
    message["to"] = to_email
    message["subject"] = subject
    raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode()

    url = "https://gmail.googleapis.com/gmail/v1/users/me/messages/send"
    headers = {"Authorization": f"Bearer {access_token}", "Content-Type": "application/json"}
    data = {"raw": raw_message}

    response = requests.post(url, headers=headers, json=data)
    return response.json()



def send_email(email:str):
    access_token = USER_TOKENS.get(email)
    if not access_token:
        return {"error": "User not logged in or no token stored"}
    result = send_gmail_message(
        access_token,
        email,
        "Hello from FastAPI",
        "This is a test email sent via Gmail API."
    )
    print(f'Result_ {result}')

scheduler=BackgroundScheduler()

scheduler.add_job(send_email,'interval',minutes=2,args=["cg1597616@gmail.com"])

scheduler.start()

