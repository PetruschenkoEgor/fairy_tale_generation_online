import logging
import os
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware  # Разрешим запросы с фронта
from pydantic import BaseModel
# from openai import OpenAI
from dotenv import load_dotenv

from backend.api.giga_chat.auth import GigaChatAuth
from backend.api.giga_chat.text_generate import GigaChatTextGenerator
from backend.config.config import GIGA_CHAT_CLIENT_ID, GIGA_CHAT_CLIENT_SECRET

load_dotenv()

logger = logging.getLogger(__name__)

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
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

    try:
        fairy_tale_text = await text_generate.generate_fairy_tale(title=theme)
        return {
            "success": True,
            "theme": theme,
            "story": fairy_tale_text
                }
    except Exception as e:
        logger.error(f"Не удалось сгенерировать сказку: {e}")
        raise HTTPException(status_code=500, detail=f"Ошибка генерации: {str(e)}")
    finally:
        await text_generate.close()
        logger.info("Сессии закрыты")
