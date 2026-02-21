import uuid
import logging
from pathlib import Path
from typing import Optional
import edge_tts

logger = logging.getLogger(__name__)


class Voice:
    """Озвучивание сказок с помощью TTS(и при ошибке с gTTS)."""

    # Доступные голоса
    VOICES = {
        "female_ru": "ru-RU-SvetlanaNeural",  # Женский
        "female_ru_2": "ru-RU-DariyaNeural",  # Женский
        "male_ru": "ru-RU-DmitryNeural",  # Мужской
    }

    def __init__(self, voice_name: str = "female_ru", rate: int = 0, volume: int = 0):
        self.voice = self.VOICES.get(voice_name, self.VOICES["female_ru"])
        self.rate = rate
        self.volume = volume
        self.output_dir = Path(__file__).parent.parent.parent / "generated_audio"
        self.output_dir.mkdir(exist_ok=True)

        logger.info(f"Инициализация голоса: {self.voice}")

    async def text_to_speech(self, text: str, filename: Optional[str] = None) -> str:
        """Преобразует текст в голос и сохраняет в файл."""
        if not filename:
            filename = f"{uuid.uuid4()}.mp3"

        if not filename.endswith('.mp3'):
            filename += '.mp3'

        output_path = self.output_dir / filename

        try:
            # Используем edge-tts для генерации речи(без rate и volume)
            communicate = edge_tts.Communicate(
                text=text,
                voice=self.voice
            )

            await communicate.save(str(output_path))
            logger.info(f"Голос сохранен: {output_path}")
            return str(output_path)

        except Exception as e:
            logger.error(f"Ошибка генерации голоса: {e}", exc_info=True)

            # Пробуем с gTTS как запасной вариант
            logger.info("Пробуем gTTS как запасной вариант")
            return await self._fallback_gtts(text, filename)

    async def text_to_speech_with_fallback(self, text: str, filename: Optional[str] = None) -> str:
        """Преобразует текст в речь с запасным вариантом (gTTS) если edge-tts не работает."""
        try:
            return await self.text_to_speech(text, filename)
        except Exception as e:
            logger.warning(f"Edge-TTS не сработал, пробую с gTTS: {e}")
            return await self._fallback_gtts(text, filename)

    async def _fallback_gtts(self, text: str, filename: Optional[str] = None) -> str:
        """Запасной вариант с gTTS."""
        try:
            from gtts import gTTS

            if not filename:
                filename = f"{uuid.uuid4()}.mp3"
            elif not filename.endswith('.mp3'):
                filename += '.mp3'

            output_path = self.output_dir / filename

            # gTTS всегда женский голос
            tts = gTTS(text=text, lang='ru', slow=False)
            tts.save(str(output_path))

            logger.info(f"Голос сохранен с gTTS: {output_path}")
            return str(output_path)

        except Exception as e:
            logger.error(f"С gTTS тоже не удалось: {e}", exc_info=True)
            raise
