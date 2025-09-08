from typing import Tuple, Optional
import os
import io
import httpx
from openai import OpenAI
from constants import OPENAI_API_KEY

# Настройка прокси для OpenAI
proxy_url = "http://user181699:0bw3ni@212.116.242.70:5603"

# Создаем HTTP клиент с прокси
http_client = httpx.Client(
    proxies={
        "http://": proxy_url,
        "https://": proxy_url
    },
    timeout=60.0
)

client = OpenAI(
    api_key=OPENAI_API_KEY,
    http_client=http_client
)

SYSTEM_PROMPT = (    "Ты ассистент, который проверяет полноту ответа на вопрос анкеты.\n"
    "Если ответ достаточно подробный и релевантный — ответь ровно 'OK'.\n"
    "Если недостаточно — задай один уточняющий вопрос без пояснений."
)

def review_answer(question: str, answer: str) -> Tuple[bool, str]:
    if not OPENAI_API_KEY:
        # Без ключа — пропускаем валидацию
        return True, ""
    
    # Basic validation - check if answer is not empty or too short
    if not answer or len(answer.strip()) < 3:
        return False, "Пожалуйста, дайте более развернутый ответ."
    
    msg = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"Вопрос: {question}\nОтвет: {answer}"}
    ]
    try:
        resp = client.chat.completions.create(
            model="gpt-4o-mini", 
            messages=msg, 
            temperature=0.0,
            max_tokens=200
        )
        content = resp.choices[0].message.content.strip()
        if content.upper().startswith("OK"):
            return True, ""
        return False, content
    except Exception as e:
        # В случае ошибки API — пропускаем
        print(f"OpenAI API error: {e}")
        return True, ""


async def transcribe_audio(audio_file_bytes: bytes, filename: str) -> Optional[str]:
    """Transcribe audio using OpenAI Whisper API"""
    if not OPENAI_API_KEY:
        return None
    
    try:
        # Create a file-like object from bytes
        audio_file = io.BytesIO(audio_file_bytes)
        audio_file.name = filename  # Set filename for proper format detection
        
        response = client.audio.transcriptions.create(
            model="whisper-1",
            file=audio_file,
            language="ru"  # Russian language
        )
        
        return response.text.strip()
    except Exception as e:
        print(f"Audio transcription error: {e}")
        return None
