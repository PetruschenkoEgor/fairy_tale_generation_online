import logging
import asyncio
from typing import Dict, Any, Optional
import aiohttp

from backend.api.giga_chat.auth import GigaChatAuth
from backend.config.config import GIGA_CHAT_API_CHAT_URL

logger = logging.getLogger(__name__)


class GigaChatBase:
    """
    Базовый класс для генерации текста и изображений.
    Использует GigaChatAuth для авторизации.
    """
    # Url для генерации
    CHAT_URL = GIGA_CHAT_API_CHAT_URL

    # Повторные попытки
    MAX_RETRIES = 3
    RETRY_DELAY = 2  # в секундах

    def __init__(self, auth: GigaChatAuth):
        self.auth = auth
        self._session: Optional[aiohttp.ClientSession] = None

    async def _get_session(self) -> aiohttp.ClientSession:
        """Возвращает сессию (создаем если нет)."""
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession()
        return self._session

    async def _make_request_with_retry(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Отправляет запрос к API с повторными попытками при ошибках."""
        last_error = None

        for attempt in range(1, self.MAX_RETRIES + 1):
            try:
                return await self._make_request(payload)
            except aiohttp.ClientError as e:
                last_error = e
                if attempt < self.MAX_RETRIES:
                    logger.warning(f"Попытка {attempt}/{self.MAX_RETRIES}. Ошибка: {e}")
                    await asyncio.sleep(self.RETRY_DELAY)
                else:
                    logger.error(f"Все {self.MAX_RETRIES} попытки не удались")

        raise last_error or Exception("Неизвестная ошибка при запросе")

    async def _make_request(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Отправляет запрос к API с автоматическим обновлением токена."""
        headers = await self.auth.get_headers()
        session = await self._get_session()

        async with session.post(
                self.CHAT_URL,
                headers=headers,
                json=payload,
                ssl=False  # ssl=False - только для тестов, для продакшена - установить официальный сертификат НУЦ Минцифры
        ) as response:
            if response.status == 200:
                return await response.json()
            # Unauthorized
            elif response.status == 401:
                # Токен мог стать недействительным, пробуем сбросить
                logger.warning("Токен недействителен, сбрасываем")
                self.auth.access_token = None
                self.auth.token_expires_at = None
                new_headers = await self.auth.get_headers()
                # Создаем новый запрос
                async with session.post(
                        self.CHAT_URL,
                        headers=new_headers,
                        json=payload,
                        ssl=False  # ssl=False - только для тестов, для продакшена - установить официальный сертификат НУЦ Минцифры
                ) as retry_response:
                    if retry_response.status == 200:
                        return await retry_response.json()
                    else:
                        error_text = await retry_response.text()
                        logger.error(f"Ошибка API после обновления токена: {retry_response.status}")
                        raise Exception(f"API error: {retry_response.status} - {error_text}")
            else:
                error_text = await response.text()
                logger.error(f"Ошибка API: {response.status} - {error_text}")
                raise Exception(f"API error: {response.status} - {error_text}")

    async def close(self):
        """Закрывает сессию."""
        if self._session and not self._session.closed:
            await self._session.close()

    async def __aenter__(self):
        """async with."""
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Закрытие сессии при выходе."""
        await self.close()
