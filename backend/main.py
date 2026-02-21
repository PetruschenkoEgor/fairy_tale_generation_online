import logging
import os
import uuid
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel
from starlette.staticfiles import StaticFiles

from backend.api.giga_chat.auth import GigaChatAuth
from backend.api.giga_chat.image_generate import GigaChatImageGenerator
from backend.api.giga_chat.text_generate import GigaChatTextGenerator
from backend.config.config import GIGA_CHAT_CLIENT_ID, GIGA_CHAT_CLIENT_SECRET
from backend.utils.voice import Voice

load_dotenv()

logger = logging.getLogger(__name__)

app = FastAPI()

BASE_DIR = Path(__file__).parent.parent

# Раздаем статические файлы
IMAGES_DIR = BASE_DIR / "generated_images"
# Создаем директорию для изображений
os.makedirs(IMAGES_DIR, exist_ok=True)
app.mount("/images", StaticFiles(directory=str(IMAGES_DIR)), name="images")

# Раздаем аудиофайлы
AUDIO_DIR = BASE_DIR / "generated_audio"
os.makedirs(AUDIO_DIR, exist_ok=True)
app.mount("/audio", StaticFiles(directory=str(AUDIO_DIR)), name="audio")

# Запросы только отсюда(для CORS)
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:5173")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_URL],
    allow_methods=["POST", "GET", "OPTIONS"],
    allow_credentials=True,
    allow_headers=["Content-Type", "Authorization"],
)

# Создаем экземпляр Voice
voice = Voice(voice_name="female_ru", rate=0, volume=0)


# Модель для запроса озвучки
class VoiceRequest(BaseModel):
    text: str
    filename: Optional[str] = None


# Модель запроса
class ThemeRequest(BaseModel):
    theme: str
    with_audio: bool = False  # Флаг для озвучки


@app.post("/generate")
async def generate_fairy_tale(request: ThemeRequest):
    global audio_filename
    theme = request.theme
    with_audio = request.with_audio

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

        # Если запрошена озвучка
        audio_url = None
        if with_audio:
            logger.info("Генерируем аудио")
            audio_filename = f"story_{uuid.uuid4()}.mp3"
            audio_path = await voice.text_to_speech(fairy_tale_text, audio_filename)
            audio_url = f"/audio/{audio_filename}"

        logger.info("Генерируем изображение")
        image = await image_generate.generate_and_download(title=theme, save_dir="./generated_images")

        response_data = {"success": True, "theme": theme, "story": fairy_tale_text}

        if image:
            image_filename = os.path.basename(image)
            response_data["image"] = {
                "file_id": image_filename.replace(".jpg", ""),
                "path": image,
                "url": f"/images/{image_filename}",  # Отдаем готовый URL
            }
        else:
            response_data["message"] = "Изображения не сгенерированы"

        if audio_url:
            response_data["audio"] = {
                "url": audio_url,
                "filename": audio_filename
            }

        return response_data

    except Exception as e:
        logger.error(f"Ошибка генерации: {e}")
        raise HTTPException(status_code=500, detail=f"Ошибка генерации: {str(e)}")

    finally:
        # Закрываем сессии
        await text_generate.close()
        await image_generate.close()
        logger.info("Сессии закрыты")


@app.post("/speak")
async def speak_text(request: VoiceRequest):
    """Преобразует текст в голос и возвращает аудиофайл."""
    try:
        audio_path = await voice.text_to_speech(
            text=request.text,
            filename=request.filename
        )

        # Возвращаем файл
        return FileResponse(
            path=audio_path,
            media_type="audio/mpeg",
            filename=os.path.basename(audio_path)
        )
    except Exception as e:
        logger.error(f"Ошибка в text-to-speech: {e}")
        raise HTTPException(status_code=500, detail=f"Ошибка TTS: {str(e)}")
