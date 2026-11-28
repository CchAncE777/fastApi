#  python -m uvicorn fast_api:app --reload --ssl-keyfile=key.pem --ssl-certfile=cert.pem

import os
import csv
import uuid
import shutil
import hashlib
import pandas as pd
from datetime import datetime
from fastapi import FastAPI, Request, Form, UploadFile, File
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware

app = FastAPI()
templates = Jinja2Templates(directory="templates")
os.makedirs("static/avatars", exist_ok=True)
os.makedirs("static/covers", exist_ok=True)
app.mount("/static", StaticFiles(directory="static"), name="static")

templates = Jinja2Templates(directory="templates")

csv_all_users = 'users.csv'
csv_another_files = 'data.csv'

white_urls = ['/', '/main', '/login', '/register', '/404']

def hash_password(password):
    return hashlib.sha256(password.encode("utf-8")).hexdigest()

def log(page, make, username = 'Гость'):
    time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    with open('logs.csv', mode='a', newline='', encoding='utf-8') as file:
        writer = csv.DictWriter(file, fieldnames=['time', 'username', 'page', 'make'])
        writer.writerow({
            'time': time,
            'username': username,
            'page': page,
            'make': make
        })
        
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

def resave_users(users: dict):
    fieldnames = ['username', 'mail', 'password', 'role', 'avatar']

    with open(csv_all_users, mode='w', newline='', encoding='utf-8') as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        for user_data in users.values():
            writer.writerow(user_data)

def save_avatar(avatar: UploadFile):
    if not avatar or not avatar.filename:
        return None
    
    ext = os.path.splitext(avatar.filename)[1] or '.jpg'
    filename = f"{uuid.uuid4().hex}{ext}"
    filepath = os.path.join('static', 'avatars', filename)

    with open(filepath, 'wb') as b:
        shutil.copyfileobj(avatar.file, b)

    return f'/static/avatars/{filename}'

def save_data(info):
    df = pd.DataFrame(info, columns=['heading', 'text', 'year', 'image'])
    df.to_csv(csv_another_files, index=False, encoding='utf-8')

def load_data():
    df = pd.read_csv(csv_another_files, encoding='utf-8').fillna('')
    return df.to_dict(orient='records')

def save_image_file(file, folder):
    ext = os.path.splitext(file.filename)[1] or '.jpg'
    filename = f"{uuid.uuid4().hex}{ext}"
    filepath = os.path.join('static', folder, filename)

    with open(filepath, 'wb') as b:
        shutil.copyfileobj(file.file, b)

    return f'/static/{folder}/{filename}'

def save_cover(cover):
    return save_image_file(cover, 'covers')

@app.middleware("http")
async def chech_middleware(request: Request, call_next):
    if request.url.path not in white_urls and not request.url.path.startswith('/static') and 'user' not in request.session:
        return templates.TemplateResponse(request=request, name='404.html')

    user = request.session.get('user')
    if user is None:
        username = 'Гость'
    else:
        username = user['username']

    if request.method == 'GET':
        log(request.url.path, make='Открытие страницы', username=username)

    return await call_next(request)

app.add_middleware(SessionMiddleware, secret_key='lol_error', https_only=True, max_age=300)

@app.get('/', response_class=HTMLResponse)
@app.get('/main', response_class=HTMLResponse)
def getMain(request: Request):
    user = request.session.get('user')
    info = load_data()
    return templates.TemplateResponse(request=request, name='main.html', context={'user': user, 'info': info})

@app.get('/profile', response_class=HTMLResponse)
def getProfile(request: Request):
    user = request.session.get('user')
    return templates.TemplateResponse(request=request, name='profile.html', context={'user': user})

@app.post('/profile/avatar')
def postProfileAvatar(request: Request, avatar: UploadFile = File(...)):
    user = request.session.get('user')

    if not user:
        return RedirectResponse(url='/login', status_code=303)

    avatar_ulr = save_avatar(avatar)
    if avatar_ulr:
        user['avatar'] = avatar_ulr
        request.session['user'] = user

        all_users = load_users()
        if user['username'] in all_users:
            all_users[user['username']]['avatar'] = avatar_ulr
            resave_users(all_users)

    log('/profile', 'Смена аватара', username=user['username'])
    return RedirectResponse(url='/profile', status_code=303)

@app.get('/login', response_class=HTMLResponse)
def getLogin(request:Request):
    user = request.session.get('user')
    return templates.TemplateResponse(request=request, name='login.html', context={'user': user})

@app.post('/login', response_class=HTMLResponse)
def postLogin(request: Request, username: str = Form(...), password: str = Form(...)):
    all_users = load_users()
    user_info = all_users.get(username)
    
    if not user_info or user_info['password'] != hash_password(password):
        return templates.TemplateResponse(
            request=request,
            name='login.html',
            context={'error': 'Неверное имя пользователя или пароль'}
        )

    request.session['user']={
        'username': user_info['username'],
        'mail': user_info['mail'],
        'role': user_info['role'],
        'avatar': user_info['avatar']
    }

    log('/profile','Залогинился старый пользователь' ,username=username)
    return RedirectResponse(url='/profile', status_code=303)

@app.get('/register', response_class=HTMLResponse)
def getRegister(request:Request):
    user = request.session.get('user')
    return templates.TemplateResponse(request=request, name='register.html', context={'user': user})

@app.post('/register', response_class=HTMLResponse)
def postRegister(request: Request, username: str = Form(...), mail: str = Form(...), password: str = Form(...), role: str = Form('reader'), avatar: UploadFile = File(None)):
    all_users = load_users()
    avatar_url = save_avatar(avatar)

    all_users[username] = {
        'username': username,
        'mail': mail,
        'password': hash_password(password),
        'role': role,
        'avatar': avatar_url
    }

    resave_users(all_users)
    log('/profile','Зарегистрировался новый пользователь' ,username=username)

    request.session['user'] = {
        'username': username,
        'mail': mail,
        'role': role,
        'avatar': avatar_url
    }
    
    return RedirectResponse(url='/profile', status_code=303)

@app.get('/edit', response_class=HTMLResponse)
def getEdit(request:Request):
    user = request.session.get('user')
    info = load_data()
    return templates.TemplateResponse(request=request, name='edit.html', context={'user': user, 'info': info})

@app.post('/edit/add')
def postEditAdd(request: Request, Heading: str = Form(...), text: str = Form(...), year: str = Form(...), cover: UploadFile = File(None)):
    user = request.session.get('user')

    records = load_data()
    cover_url = save_cover(cover)
    records.append({'heading': Heading, 'text': text, 'year': year, 'image': cover_url})
    save_data(records)

    log('/edit', 'Добавлена информация', username=user['username'])
    return RedirectResponse(url='/edit', status_code=303)

@app.post('/edit/update/{idx}')
def postEditUpdate(request: Request, idx: int, Heading: str = Form(...), text: str = Form(...), year: str = Form(...), cover: UploadFile = File(None)):
    user = request.session.get('user')

    records = load_data()
    cover_url = save_cover(cover)
    new_image = cover_url
    records[idx] = {'heading': Heading, 'text': text, 'year': year, 'image': new_image}
    save_data(records)
    log('/edit', 'Изменена информация', username=user['username'])

    return RedirectResponse(url='/edit', status_code=303)

@app.post('/edit/delete/{idx}')
def postEditDelete(request: Request, idx: int):
    user = request.session.get('user')

    records = load_data()
    records.pop(idx)
    save_data(records)
    log('/edit', 'Удалена информация', username=user['username'])

    return RedirectResponse(url='/edit', status_code=303)

@app.get('/404', response_class=HTMLResponse)
def get404(request:Request):
    user = request.session.get('user')
    return templates.TemplateResponse(request=request, name="404.html", status_code=404, context={'user': user})

@app.get('/logout', response_class=HTMLResponse)
def getLogout(request:Request):
    request.session.clear()
    return RedirectResponse(url='/main', status_code=303)