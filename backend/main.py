from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session

from backend import schemas, models
from backend.database import engine, get_db

# Створюємо всі таблиці в БД якщо вони ще не існують
# SQLAlchemy читає всі моделі та генерує SQL команди автоматично
models.Base.metadata.create_all(engine)

# Ініціалізація програми FastAPI
app = FastAPI(title="WebNVR", description="WebNVR API")


@app.get("/")
async def root():
    return {"message": "WebNVR API is running"}


# Отримати всі камери
# Depends(get_db) — FastAPI автоматично передає сесію БД у функцію
@app.get("/cameras", response_model=list[schemas.CameraResponse])
def get_cameras(db: Session = Depends(get_db)):
    cameras = db.query(models.Camera).all()
    return cameras


# Отримати одну камеру за id
@app.get("/cameras/{camera_id}", response_model=schemas.CameraResponse)
def get_camera(camera_id: int, db: Session = Depends(get_db)):
    camera = (
        db.query(models.Camera).filter(models.Camera.id == camera_id).first()
    )
    # Якщо камера не знайдена, повертаємо 404 помилку
    if not camera:
        raise HTTPException(status_code=404, detail="Camera not found")
    return camera


# Створити камеру
@app.post("/cameras", response_model=schemas.CameraResponse, status_code=201)
def create_camera(camera: schemas.CameraCreate, db: Session = Depends(get_db)):
    # Створюємо новий обʼєкт моделі
    new_camera = models.Camera(
        name=camera.name,
        rtsp_url=camera.rtsp_url,
        location=camera.location,
        is_active=True,
    )
    db.add(new_camera)  # додаємо в сесію
    db.commit()  # зберігаємо в БД
    db.refresh(new_camera)  # оновлюємо об'єкт (щоб отримати id)
    return new_camera


# Оновити камеру
@app.put("/cameras/{camera_id}", response_model=schemas.CameraResponse)
def update_camera(
    camera_id: int,
    camera_data: schemas.CameraUpdate,
    db: Session = Depends(get_db),
):
    camera = (
        db.query(models.Camera).filter(models.Camera.id == camera_id).first()
    )

    if not camera:
        raise HTTPException(status_code=404, detail="Камера не знайдена")

    # Оновлюємо тільки ті поля які прийшли від фронтенду
    for field, value in camera_data.model_dump(exclude_none=True).items():
        setattr(camera, field, value)

    db.commit()
    db.refresh(camera)

    return camera


# Видалити камеру
@app.delete("/cameras/{camera_id}", status_code=204)
def delete_camera(camera_id: int, db: Session = Depends(get_db)):
    camera = (
        db.query(models.Camera).filter(models.Camera.id == camera_id).first()
    )

    if not camera:
        raise HTTPException(status_code=404, detail="Камера не знайдена")

    db.delete(camera)
    db.commit()
