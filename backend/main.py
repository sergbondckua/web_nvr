from fastapi import FastAPI, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from backend import schemas, models, auth
from backend.database import engine, get_db

# Створюємо всі таблиці в БД якщо вони ще не існують
# SQLAlchemy читає всі моделі та генерує SQL команди автоматично
models.Base.metadata.create_all(engine)

# Ініціалізація програми FastAPI
app = FastAPI(title="WebNVR", description="WebNVR API")


# --- Авторизація ---


@app.post("/auth/register", response_model=schemas.UserResponse, status_code=201)
def register(user_data: schemas.UserCreate, db: Session = Depends(get_db)):
    """Створює нового користувача"""

    # Перевіряємо чи є користувач з таким username
    existing_user = (
        db.query(models.User).filter(models.User.username == user_data.username).first()
    )
    if existing_user:
        raise HTTPException(status_code=400, detail="Користувач уже існує")

    new_user = models.User(
        username=user_data.username,
        hashed_password=auth.hash_password(user_data.password),
        role=user_data.role,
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
    return db.query(models.Camera).all()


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
def create_camera(
    camera: schemas.CameraCreate,
    db: Session = Depends(get_db),
    _current_user: models.User = Depends(auth.require_admin),  # тільки адмін
):
    new_camera = models.Camera(**camera.model_dump())
    db.add(new_camera)
    db.commit()
    db.refresh(new_camera)
    return new_camera


# Оновити камеру
@app.put("/cameras/{camera_id}", response_model=schemas.CameraResponse)
def update_camera(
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
    return camera


@app.delete("/cameras/{camera_id}", status_code=204)
def delete_camera(
    camera_id: int,
    db: Session = Depends(get_db),
    _current_user: models.User = Depends(auth.require_admin),  # тільки адмін
):
    camera = db.query(models.Camera).filter(models.Camera.id == camera_id).first()
    if not camera:
        raise HTTPException(status_code=404, detail="Камера не знайдена")

    db.delete(camera)
    db.commit()
