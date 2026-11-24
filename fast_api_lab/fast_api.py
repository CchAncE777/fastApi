#  python -m uvicorn fast_api:app --reload

from datetime import datetime

from fastapi import FastAPI, Form, Request, File, UploadFile
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.routing import Match
import pandas as pd
import hashlib
import shutil
import uuid
import os

def hash_password(password):
    return hashlib.sha256(password.encode("utf-8")).hexdigest()

app = FastAPI()
templates = Jinja2Templates(directory="templates")

@app.get('/', response_class=HTMLResponse)
@app.get('/main', response_class=HTMLResponse)
def getMain(request:Request):
    return templates.TemplateResponse(request=request, name='main.html')

@app.get('/home', response_class=HTMLResponse)
def getHome(request:Request):
    return templates.TemplateResponse(request=request, name='home.html')

@app.get('/login', response_class=HTMLResponse)
def getLogin(request:Request):
    return templates.TemplateResponse(request=request, name='login.html')

@app.get('/register', response_class=HTMLResponse)
def getRegister(request:Request):
    return templates.TemplateResponse(request=request, name='register.html')

@app.get('/news_music', response_class=HTMLResponse)
def getMusic(request:Request):
    return templates.TemplateResponse(request=request, name='news_music.html')

@app.get('/404', response_class=HTMLResponse)
def get404(request:Request):
    return templates.TemplateResponse(request=request, name='404.html')

