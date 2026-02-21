import asyncio
import logging
import os
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
# from openai import OpenAI
from dotenv import load_dotenv
from starlette.staticfiles import StaticFiles

from backend.api.giga_chat.auth import GigaChatAuth
from backend.api.giga_chat.image_generate import GigaChatImageGenerator
from backend.api.giga_chat.text_generate import GigaChatTextGenerator
from backend.config.config import GIGA_CHAT_CLIENT_ID, GIGA_CHAT_CLIENT_SECRET

load_dotenv()

logger = logging.getLogger(__name__)

app = FastAPI()

BASE_DIR = Path(__file__).parent.parent
IMAGES_DIR = BASE_DIR / "generated_images"
# Создаем директорию для изображений
os.makedirs(IMAGES_DIR, exist_ok=True)

# Раздаем статические файлы
app.mount("/images", StaticFiles(directory=str(IMAGES_DIR)), name="images")

FRONTEND_URL = os.getenv("FRONTEND_URL")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_URL],
    allow_methods=["POST", "GET", "OPTIONS"],
    allow_credentials=True,
    allow_headers=["Content-Type", "Authorization"],
)


# Модель запроса
class ThemeRequest(BaseModel):
    theme: str


@app.post("/generate")
async def generate_fairy_tale(request: ThemeRequest):
    theme = request.theme

    if not theme or not theme.strip():
        raise HTTPException(status_code=400, detail="Тема не может быть пустой")

    logger.info(f"Получен запрос на генерацию сказки по теме: {theme}")

    auth = GigaChatAuth(client_id=GIGA_CHAT_CLIENT_ID, client_secret=GIGA_CHAT_CLIENT_SECRET)

    # Запрос к GigaChat на генерацию сказки
    text_generate = GigaChatTextGenerator(auth)

    # Запрос к GigaChat на генерацию изображений
    image_generate = GigaChatImageGenerator(auth)

    try:
        # Генерация теста и картинки последовательная, тк если генерировать параллельно, то возникает 429 ошибка
        # Генерация текста и картинки не совсем быстрая(это уже особенность GigaChat), для ускорения можно использовать
        # более легкую модель для генерации текста, либо использовать другой более быстрый ИИ-API, но цели на скорость
        # не было, поэтому я использовал первый попавшийся бесплатный ИИ-API
        logger.info("Генерируем текст сказки")
        fairy_tale_text = await text_generate.generate_fairy_tale(title=theme)
        logger.info("Генерируем изображение")
        image = await image_generate.generate_and_download(title=theme, save_dir="./generated_images")

        response_data = {
            "success": True,
            "theme": theme,
            "story": fairy_tale_text
        }

        if image:
            image_filename = os.path.basename(image)
            response_data["image"] = {
                "file_id": image_filename.replace(".jpg", ""),
                "path": image,
                "url": f"/images/{image_filename}"  # Отдаем готовый URL
            }
        else:
            response_data["message"] = "Изображения не сгенерированы"

        return response_data

    except Exception as e:
        logger.error(f"Ошибка генерации: {e}")
        raise HTTPException(status_code=500, detail=f"Ошибка генерации: {str(e)}")

    finally:
        # Закрываем сессии
        await text_generate.close()
        await image_generate.close()
        logger.info("Сессии закрыты")
