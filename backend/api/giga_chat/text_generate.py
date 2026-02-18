import logging
from typing import Optional, Dict, Any

from backend.api.giga_chat.auth import GigaChatAuth
from backend.api.giga_chat.base import GigaChatBase

logger = logging.getLogger(__name__)


class GigaChatTextGenerator(GigaChatBase):
    """Генерация текста для сказки через GigaChat."""

    def __init__(self, auth: GigaChatAuth):
        super().__init__(auth)

    async def generate(
            self,
            prompt: str,
            system_prompt: Optional[str] = None,
            model: str = "GigaChat-2",
            temperature: float = 0.8,
            max_tokens: int = 200,
            top_p: Optional[float] = None,
            repetition_penalty: Optional[float] = 1.1,
    ) -> str:
        """
        Генерирует текст на основе промпта.

        Args:
            prompt: Запрос пользователя
            system_prompt: Системный промпт (задает роль модели)
            model: Модель для генерации
            temperature: Температура
            max_tokens: Максимальное количество токенов при ответе
            top_p: Альтернатива temperature
            repetition_penalty: Количество повторений слов(больше 1 - меньше повторений)

        Returns:
            Сгенерированный текст
        """
        messages = []

        if system_prompt:
            messages.append({
                "role": "system",
                "content": system_prompt
            })

        messages.append({
            "role": "user",
            "content": prompt
        })

        payload: Dict[str, Any] = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": False
        }

        if top_p is not None:
            payload["top_p"] = top_p
        if repetition_penalty is not None:
            payload["repetition_penalty"] = repetition_penalty

        result = await self._make_request_with_retry(payload)

        try:
            return result["choices"][0]["message"]["content"]
        except (KeyError, IndexError) as e:
            logger.error(f"Неожиданный формат ответа: {result}")
            raise ValueError("Не удалось извлечь текст из ответа") from e

    async def generate_fairy_tale(
            self,
            title: str,
            user_length: str = "Сказка должна быть очень короткой, 5-10 предложений.",
            role: str = "профессиональный детский писатель.",
            style: str = "добрые и волшебные",
            age_group: str = "для детей",
            characteristic: str = "добрые, поучительные и интересные",
            system_length: str = "Твои сказки короткие 5-10 предложений.",
            **kwargs
    ) -> str:
        """Генерация сказки."""
        system_prompt = (
            f"Ты - {role}"
            f"Ты сочиняешь {style} сказки {age_group}."
            f"Твои сказки {characteristic}."
            f"{system_length}"
        )

        user_prompt = f"Напиши сказку на тему: {title}. {user_length}"

        return await self.generate(
            prompt=user_prompt,
            system_prompt=system_prompt,
            **kwargs
        )
