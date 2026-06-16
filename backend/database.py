from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from dotenv import load_dotenv
import os

# Завантажуємо змінні з .env файлу
load_dotenv()

# Читаємо URL бази даних з .env
DATABASE_URL = os.getenv("DATABASE_URL")

# Перевіряємо чи задано DATABASE_URL
if DATABASE_URL is None:
    raise ValueError("DATABASE_URL не задано в .env")

# з'єднання з базою даних
engine = create_engine(DATABASE_URL)

# Фабрика сесій
# Кожен запит до API отримує свою окрему сесію (з'єднання з БД)
session_local = sessionmaker(autocommit=False, autoflush=False, bind=engine)


# Base — базовий клас від якого будуть наслідуватись всі наші моделі
class Base(DeclarativeBase):
    pass


# Функція яка повертає сесію БД для кожного запиту
# yield означає що після завершення запиту сесія автоматично закриється
def get_db():
    db = session_local()
    try:
        yield db
    finally:
        db.close()
