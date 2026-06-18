from typing import Optional

from fastapi import FastAPI, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm, OAuth2PasswordBearer
from sqlalchemy.orm import Session

from backend import schemas, models, auth, mediamtx
from backend.database import engine, get_db
from backend.enums import UserRole

# Створюємо всі таблиці в БД якщо вони ще не існують
# SQLAlchemy читає всі моделі та генерує SQL команди автоматично
models.Base.metadata.create_all(engine)

# Ініціалізація програми FastAPI
app = FastAPI(title="WebNVR", description="WebNVR API")

# Необов'язковий токен — для ендпоінту реєстрації
oauth2_scheme_optional = OAuth2PasswordBearer(
    tokenUrl="/auth/login",
    auto_error=False,
)

# --- Авторизація ---


@app.post("/auth/register", response_model=schemas.UserResponse, status_code=201)
def register(
    user_data: schemas.UserCreate,
    db: Session = Depends(get_db),
    token_str: Optional[str] = Depends(oauth2_scheme_optional),
):
    """Створює нового користувача"""

    # Перевіряємо кількість користувачів в системі
    users_count = db.query(models.User).count()
    if users_count == 0:
        # першого користувача реєструємо адміном
        role = UserRole.admin
    else:
        # якщо користувачів більше ніж 1, авторизація адміна
        if token_str is None:
            raise HTTPException(
                status_code=401,
                detail="Для створення нового користувача, авторизуйтесь",
            )
        # перевіряємо токен
        current_user = auth.get_current_user(token_str=token_str, db=db)

        if current_user.role != UserRole.admin:
            raise HTTPException(
                status_code=403,
                detail="Тільки адмін може створювати користувачів",
            )
        role = user_data.role

    # Перевіряємо чи є користувач з таким username
    existing_user = (
        db.query(models.User).filter(models.User.username == user_data.username).first()
    )
    if existing_user:
        raise HTTPException(status_code=400, detail="Користувач уже існує")

    new_user = models.User(
        username=user_data.username,
        hashed_password=auth.hash_password(user_data.password),
        role=role,
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return new_user


@app.post("/auth/login", response_model=schemas.Token)
def login(
    form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)
):
    """Вхід користувача"""

    # Шукаємо користувача
    user = (
        db.query(models.User).filter(models.User.username == form_data.username).first()
    )
    # Перевіряємо пароль
    if not user or not auth.verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Невірний логін або пароль")

    # Створюємо токен
    access_token = auth.create_access_token(
        data={"sub": user.username, "role": user.role}
    )
    return {"access_token": access_token, "token_type": "bearer"}


@app.get("/auth/me", response_model=schemas.UserResponse)
def get_me(current_user: models.User = Depends(auth.get_current_user)):
    return current_user


@app.delete("/auth/{user_id}", status_code=204)
def delete_user(
    user_id: int,
    db: Session = Depends(get_db),
    _current_user: models.User = Depends(auth.require_admin),  # тільки адмін
):
    user = db.query(models.User).filter(models.User.id == user_id).first()

    if not user:
        raise HTTPException(status_code=404, detail="Користувача не знайдено")

    db.delete(user)
    db.commit()


# --- Камери ---


# Отримати всі камери
# Переглядати можуть всі авторизовані користувачі
@app.get("/cameras", response_model=list[schemas.CameraResponse])
def get_cameras(
    db: Session = Depends(get_db),
    _current_user: models.User = Depends(auth.get_current_user),
):
    cameras = db.query(models.Camera).all()

    # Додаємо HLS URL до кожної камери
    result = []
    for camera in cameras:
        camera_dict = schemas.CameraResponse.model_validate(camera).model_dump()
        camera_dict["hls_url"] = (
            f"http://localhost:8888/{mediamtx.get_stream_name(camera.id)}"
        )
        result.append(camera_dict)
    return result


# Отримати одну камеру за id
@app.get("/cameras/{camera_id}", response_model=schemas.CameraResponse)
def get_camera(
    camera_id: int,
    db: Session = Depends(get_db),
    _current_user: models.User = Depends(auth.get_current_user),
):
    camera = db.query(models.Camera).filter(models.Camera.id == camera_id).first()
    if not camera:
        raise HTTPException(status_code=404, detail="Камера не знайдена")
    return camera


# Створити камеру
# Додавати/редагувати/видаляти можуть тільки адміни
@app.post("/cameras", response_model=schemas.CameraResponse, status_code=201)
async def create_camera(
    camera: schemas.CameraCreate,
    db: Session = Depends(get_db),
    _current_user: models.User = Depends(auth.require_admin),  # тільки адмін
):
    new_camera = models.Camera(**camera.model_dump())
    db.add(new_camera)
    db.commit()
    db.refresh(new_camera)

    # Додаємо потік в MediaMTX
    await mediamtx.add_stream(new_camera.id, new_camera.rtsp_url)

    return new_camera


# Оновити камеру
@app.put("/cameras/{camera_id}", response_model=schemas.CameraResponse)
async def update_camera(
    camera_id: int,
    camera_data: schemas.CameraUpdate,
    db: Session = Depends(get_db),
    _current_user: models.User = Depends(auth.require_admin),  # тільки адмін
):
    camera = db.query(models.Camera).filter(models.Camera.id == camera_id).first()
    if not camera:
        raise HTTPException(status_code=404, detail="Камера не знайдена")

    for field, value in camera_data.model_dump(exclude_none=True).items():
        setattr(camera, field, value)

    db.commit()
    db.refresh(camera)

    # Якщо змінився RTSP URL — оновлюємо потік в MediaMTX
    if camera_data.rtsp_url:
        await mediamtx.update_stream(camera.id, camera.rtsp_url)

    return camera


@app.delete("/cameras/{camera_id}", status_code=204)
async def delete_camera(
    camera_id: int,
    db: Session = Depends(get_db),
    _current_user: models.User = Depends(auth.require_admin),  # тільки адмін
):
    camera = db.query(models.Camera).filter(models.Camera.id == camera_id).first()
    if not camera:
        raise HTTPException(status_code=404, detail="Камера не знайдена")

    # Видаляємо потік з MediaMTX
    await mediamtx.remove_stream(camera.id)

    db.delete(camera)
    db.commit()
