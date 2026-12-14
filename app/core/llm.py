from functools import lru_cache
from langchain_openai import ChatOpenAI
from config.settings import settings


@lru_cache(maxsize=1)
def get_llm(temperature: float | None = None):
    temp = temperature if temperature is not None else settings.temperature
    return ChatOpenAI(
        model=settings.llm_model,
        temperature=temp,
        openai_api_key=settings.openai_api_key,
        openai_api_base=settings.openai_api_base,
        max_tokens=4096,
    )