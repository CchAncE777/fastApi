#  python -m uvicorn fast_api:app --reload

import os
import csv
import uuid
import shutil
import hashlib
from fastapi import FastAPI, Request, Form, UploadFile, File
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware

def hash_password(password):
    return hashlib.sha256(password.encode("utf-8")).hexdigest()

app = FastAPI()
templates = Jinja2Templates(directory="templates")
os.makedirs("static/avatars", exist_ok=True)
app.mount("/static", StaticFiles(directory="static"), name="static")

templates = Jinja2Templates(directory="templates")

csv_all_users = 'users.csv'
csv_another_files = 'data.csv'

white_urls = ["/", '/main', "/login", "/register", '/404']

def hash_password(password):
    password_hash = hashlib.sha256(password.encode('utf-8'))
    return password_hash.hexdigest()

def load_users():
    users = {}

    with open(csv_all_users, mode='r', newline='',encoding='utf-8') as file:
        reader = csv.DictReader(file)
        for row in reader:
            users[row['username']] = {
                'username': row['username'],
                'mail': row['mail'],
                'password': row['password'],
                'role': row['role'],
                'avatar': row['avatar'] or None
            }

    return users

def save_avatar(avatar: UploadFile):
    if not avatar or not avatar.filename:
        return None
    ext = os.path.splitext(avatar.filename) or ".jpg"
    filename = f"{uuid.uuid4().hex}{ext}"
    filepath = os.path.join("static", "avatars", filename)
    with open(filepath, "wb") as b:
        shutil.copyfileobj(avatar.file, b)
    return f"/static/avatars/{filename}"

@app.middleware("http")
async def chech_middleware(request: Request, call_next):
    if request.url.path not in white_urls and "username" not in request.session:
        return RedirectResponse(url="/404", status_code=303)

    return await call_next(request)

app.add_middleware(SessionMiddleware, secret_key='lol_error')

@app.get('/', response_class=HTMLResponse)
@app.get('/main', response_class=HTMLResponse)
def getMain(request:Request):
    return templates.TemplateResponse(request=request, name='main.html')

@app.get('/profile', response_class=HTMLResponse)
def getProfile(request:Request):
    return templates.TemplateResponse(request=request, name='profile.html')

@app.get('/login', response_class=HTMLResponse)
def getLogin(request:Request):
    return templates.TemplateResponse(request=request, name='login.html')

@app.get('/register', response_class=HTMLResponse)
def getRegister(request:Request):
    return templates.TemplateResponse(request=request, name='register.html')

@app.get('/edit', response_class=HTMLResponse)
def getEdit(request:Request):
    return templates.TemplateResponse(request=request, name='edit.html')

@app.get('/404', response_class=HTMLResponse)
def get404(request:Request):
    return templates.TemplateResponse(request=request, name='404.html')
