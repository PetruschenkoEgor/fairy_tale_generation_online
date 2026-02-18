import base64
import logging
from datetime import datetime, timedelta
from typing import Optional, Dict
import aiohttp
import uuid

from backend.config.config import GIGA_CHAT_SCOPE, GIGA_CHAT_AUTH_API_URL
logger = logging.getLogger(__name__)


class GigaChatAuth:
    """Авторизация в GigaChat."""
    def __init__(self, client_id: str, client_secret: str):
        self.giga_chat_auth_api_url = GIGA_CHAT_AUTH_API_URL
        self.client_id = client_id
        self.client_secret = client_secret
        self.scope = GIGA_CHAT_SCOPE
        self.access_token: Optional[str] = None
        self.token_expires_at: Optional[datetime] = None

        # client_id:client_secret закодированный в Base64
        self.basic_auth = self._get_basic_auth()

    def _get_basic_auth(self) -> str:
        """Формирует Basic Auth строку из client_id и client_secret."""
        auth_string = f"{self.client_id}:{self.client_secret}"
        base64_auth = base64.b64encode(auth_string.encode()).decode()
        return f"Basic {base64_auth}"

    def _generate_rquid(self) -> str:
        """Генерирует уникальный идентификатор запроса (RqUID)."""
        return str(uuid.uuid4())

    async def get_access_token(self) -> str:
        """Возвращает текущий валидный токен, при необходимости обновляя его."""
        if self.access_token and self.token_expires_at and datetime.utcnow() < self.token_expires_at:
            return self.access_token

        await self._request_new_token()
        return self.access_token

    async def _request_new_token(self) -> None:
        """Запрашивает новый токен у API GigaChat."""
        url = self.giga_chat_auth_api_url
        payload = f"scope={self.scope}"
        headers = {
            'Content-Type': 'application/x-www-form-urlencoded',
            'Accept': 'application/json',
            'RqUID': self._generate_rquid(),
            'Authorization': self.basic_auth
        }

        try:
            async with aiohttp.ClientSession() as session:
                # ssl=False - только для тестов, для продакшена - установить официальный сертификат НУЦ Минцифры
                async with session.post(url, headers=headers, data=payload, ssl=False) as response:
                    if response.status == 200:
                        result = await response.json()
                        self.access_token = result.get("access_token")
                        # expires_at(время до которого действует access_token) приходит в миллисекундах, переводим в секунды
                        expires_at_ms = result.get("expires_at")
                        if expires_at_ms:
                            expires_at = datetime.fromtimestamp(expires_at_ms / 1000.0)
                            # Отнимаем 5 минут для запаса
                            self.token_expires_at = expires_at - timedelta(minutes=5)

                        logger.info("Получен новый токен GigaChat")
                    else:
                        error_text = await response.text()
                        logger.error(f"Ошибка получения токена GigaChat: {response.status} - {error_text}")
                        raise Exception(f"Auth failed GigaChat: {response.status}")
        except Exception as e:
            logger.error(f"Ошибка при запросе токена GigaChat: {e}")
            raise

    async def get_headers(self) -> Dict[str, str]:
        """Возвращает заголовки с актуальным токеном."""
        token = await self.get_access_token()
        return {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
