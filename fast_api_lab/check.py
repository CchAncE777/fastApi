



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