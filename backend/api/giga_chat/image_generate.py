import logging
import re
import asyncio
from typing import List, Optional, Dict, Any

import aiohttp

from backend.api.giga_chat.auth import GigaChatAuth
from backend.api.giga_chat.base import GigaChatBase
from backend.config.config import GIGA_CHAT_API_FILE_URL

logger = logging.getLogger(__name__)


class GigaChatImageGenerator(GigaChatBase):
    """Генерация изображений через GigaChat."""

    # URL для скачивания файлов
    FILE_URL = GIGA_CHAT_API_FILE_URL

    # Повторные попытки для скачивания
    DOWNLOAD_MAX_RETRIES = 3
    DOWNLOAD_RETRY_DELAY = 2

    def __init__(self, auth: GigaChatAuth):
        super().__init__(auth)

    async def generate(
            self,
            prompt: str,
            model: str = "GigaChat-2",
            temperature: float = 0.9,
            max_tokens: int = 200,
            **kwargs
    ) -> List[str]:
        """
        Генерирует изображения по промпту.

        Args:
            prompt: Описание желаемого изображения
            model: Модель для генерации
            temperature: Температура
            max_tokens: Максимальное количество токенов
            **kwargs: Дополнительные параметры

        Returns:
            Список file_id сгенерированных изображений
        """
        payload = {
            "model": model,
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "function_call": "auto",  # Включаем функции text2image для генерации изображения
            "temperature": temperature,
            "max_tokens": max_tokens
        }

        result = await self._make_request_with_retry(payload)

        file_ids = self._extract_file_ids(result)

        if not file_ids:
            logger.warning(f"Не найдены file_id в ответе. Ответ: {result}")

        return file_ids

    def _extract_file_ids(self, response: Dict[str, Any]) -> List[str]:
        """Извлекает file_id из ответа модели(<img src="file_id"/>)."""
        try:
            content = response["choices"][0]["message"]["content"]

            # Ищем все теги img с src
            pattern = r'<img src="([^"]+)"'
            file_ids = re.findall(pattern, content)

            logger.debug(f"Найдены file_id: {file_ids}")
            return file_ids
        except (KeyError, IndexError) as e:
            logger.error(f"Неожиданный формат ответа: {response}. Ошибка: {e}")
            return []

    async def download_image(self, file_id: str, save_path: Optional[str] = None) -> bytes:
        """Скачивает изображение по file_id с повторными попытками."""
        last_error = None

        for attempt in range(1, self.DOWNLOAD_MAX_RETRIES + 1):
            try:
                return await self._download_image_once(file_id, save_path)
            except aiohttp.ClientError as e:
                last_error = e
                if attempt < self.DOWNLOAD_MAX_RETRIES:
                    logger.warning(f"Попытка скачивания {attempt}/{self.DOWNLOAD_MAX_RETRIES} не удалась. Ошибка: {e}")
                    await asyncio.sleep(self.DOWNLOAD_RETRY_DELAY)
                else:
                    logger.error(f"Все {self.DOWNLOAD_MAX_RETRIES} попытки скачивания не удались")

        raise last_error or Exception("Не удалось скачать изображение")

    async def _download_image_once(self, file_id: str, save_path: Optional[str] = None) -> bytes:
        """Одна попытка скачивания изображения."""
        headers = await self.auth.get_headers()
        session = await self._get_session()

        url = self.FILE_URL.format(file_id=file_id)

        async with session.get(url, headers=headers, ssl=False) as response:
            if response.status == 200:
                data = await response.read()

                if save_path:
                    with open(save_path, 'wb') as f:
                        f.write(data)
                    logger.info(f"Изображение сохранено: {save_path}")

                return data
            else:
                error_text = await response.text()
                logger.error(f"Ошибка скачивания файла {file_id}: {response.status}")
                raise aiohttp.ClientError(f"Download failed: {response.status} - {error_text}")

    async def generate_and_download(
            self,
            title: str,
            style: str = "добрая и волшебная",
            age_group: str = "для детей",
            save_dir: Optional[str] = None,
            **kwargs
    ) -> Optional[str]:
        """Генерирует изображения и сразу скачивает их(одно изображение)."""
        import os
        from pathlib import Path

        if save_dir is None:
            base_dir = Path(__file__).parent.parent.parent.parent
            save_dir = str(base_dir / "generated_images")

        # Создаем директорию если её нет
        Path(save_dir).mkdir(parents=True, exist_ok=True)

        prompt = f"Сгенерируй изображение для сказки с названием: {title}. Сказка {style}, написана для {age_group}."

        file_ids = await self.generate(prompt, **kwargs)

        if not file_ids:
            logger.warning("Нет file_id для скачивания")
            return None

        # Берем только первый id
        first_file_id = file_ids[0]
        save_path = os.path.join(save_dir, f"{first_file_id}.jpg")
        try:
            await self.download_image(first_file_id, save_path)
            return save_path
        except Exception as e:
            logger.error(f"Не удалось скачать {first_file_id}: {e}")
            return None
