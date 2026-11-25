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




def save_all_users(users: dict):
    """Перезаписывает users.csv актуальными данными."""
    with open(CSV_FILE, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_FIELDS)
        writer.writeheader()
        for u in users.values():
            writer.writerow({
                "username": u["username"],
                "email": u["email"],
                "password": u["password"],
                "role": u["role"],
                "avatar": u.get("avatar") or ""
            })


def save_avatar(avatar: UploadFile | None) -> str | None:
    if not avatar or not avatar.filename:
        return None
    ext = os.path.splitext(avatar.filename) or ".jpg"
    filename = f"{uuid.uuid4().hex}{ext}"
    filepath = os.path.join("static", "avatars", filename)
    with open(filepath, "wb") as buffer:
        shutil.copyfileobj(avatar.file, buffer)
    return f"/static/avatars/{filename}"


# Инициализируем файл при старте
init_csv()

# --- Маршруты ---

@app.get("/", response_class=HTMLResponse)
def root():
    return RedirectResponse(url="/main", status_code=303)


@app.get("/main", response_class=HTMLResponse)
def get_main(request: Request):
    user = request.session.get("user")
    return templates.TemplateResponse(request=request, name="main.html", context={"user": user})


@app.get("/login", response_class=HTMLResponse)
def get_login(request: Request):
    user = request.session.get("user")
    return templates.TemplateResponse(request=request, name="login.html", context={"user": user})


@app.post("/login", response_class=HTMLResponse)
def post_login(request: Request, username: str = Form(...), password: str = Form(...)):
    users = load_users()
    user_record = users.get(username)
    
    if not user_record or user_record["password"] != password:
        return templates.TemplateResponse(
            request=request,
            name="login.html",
            context={"error": "Неверное имя пользователя или пароль"}
        )
    
    request.session["user"] = {
        "username": user_record["username"],
        "email": user_record["email"],
        "role": user_record["role"],
        "avatar": user_record["avatar"]
    }
    return RedirectResponse(url="/profile", status_code=303)


@app.get("/register", response_class=HTMLResponse)
def get_register(request: Request):
    user = request.session.get("user")
    return templates.TemplateResponse(request=request, name="register.html", context={"user": user})


@app.post("/register", response_class=HTMLResponse)
async def post_register(
    request: Request,
    username: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
    role: str = Form("reader"),
    avatar: UploadFile = File(None)
):
    users = load_users()
    avatar_url = save_avatar(avatar)
    
    users[username] = {
        "username": username,
        "email": email,
        "password": password,
        "role": role,
        "avatar": avatar_url
    }
    save_all_users(users)
    
    request.session["user"] = {
        "username": username,
        "email": email,
        "role": role,
        "avatar": avatar_url
    }
    return RedirectResponse(url="/profile", status_code=303)


@app.get("/profile", response_class=HTMLResponse)
def get_profile(request: Request):
    user = request.session.get("user")
    return templates.TemplateResponse(request=request, name="profile.html", context={"user": user})


@app.post("/profile/avatar")
async def update_avatar(request: Request, avatar: UploadFile = File(...)):
    user = request.session.get("user")
    if not user:
        return RedirectResponse(url="/login", status_code=303)
    
    avatar_url = save_avatar(avatar)
    if avatar_url:
        # Обновляем текущую сессию
        user["avatar"] = avatar_url
        request.session["user"] = user
        
        # Обновляем запись в users.csv
        users = load_users()
        if user["username"] in users:
            users[user["username"]]["avatar"] = avatar_url
            save_all_users(users)
            
    return RedirectResponse(url="/profile", status_code=303)


@app.get("/edit", response_class=HTMLResponse)
def get_edit(request: Request):
    user = request.session.get("user")
    return templates.TemplateResponse(request=request, name="edit.html", context={"user": user})


@app.get("/logout")
def logout(request: Request):
    request.session.clear()
    return RedirectResponse(url="/main", status_code=303)


@app.exception_handler(404)
def not_found_handler(request: Request, exc):
    return templates.TemplateResponse(request=request, name="404.html", status_code=404)

@app.post("/profile/avatar")
async def update_avatar(request: Request, avatar: UploadFile = File(...)):
    user = request.session.get("user")
    if not user:
        return RedirectResponse(url="/login", status_code=303)
    
    avatar_url = save_avatar(avatar)
    if avatar_url:
        # 1. Обновляем фото в текущей сессии браузера
        user["avatar"] = avatar_url
        request.session["user"] = user
        
        # 2. Обновляем только колонку avatar в users.csv (пароль не трогаем)
        users = load_users()
        if user["username"] in users:
            users[user["username"]]["avatar"] = avatar_url
            save_all_users(users)
            
    return RedirectResponse(url="/profile", status_code=303)