from pydantic_settings import BaseSettings
from pydantic import Field
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent.resolve()


class Settings(BaseSettings):
    openai_api_key: str = Field(default="", alias="OPENAI_API_KEY")
    openai_api_base: str = Field(default="https://api.openai.com/v1", alias="OPENAI_API_BASE")

    llm_model: str = Field(default="gpt-4o-mini", alias="LLM_MODEL")
    embedding_model: str = Field(default="text-embedding-3-small", alias="EMBEDDING_MODEL")
    use_local_embeddings: bool = Field(default=False, alias="USE_LOCAL_EMBEDDINGS")
    local_embedding_model: str = Field(default="all-MiniLM-L6-v2", alias="LOCAL_EMBEDDING_MODEL")

    hld_docs_dir: Path = Field(default=PROJECT_ROOT / "data" / "hld_docs", alias="HLD_DOCS_DIR")
    vectorstore_dir: Path = Field(default=PROJECT_ROOT / "data" / "vectorstore", alias="VECTORSTORE_DIR")
    chroma_collection_name: str = Field(default="hld_kb_v2", alias="CHROMA_COLLECTION_NAME")

    chunk_size: int = Field(default=1000, alias="CHUNK_SIZE")
    chunk_overlap: int = Field(default=250, alias="CHUNK_OVERLAP")
    top_k: int = Field(default=10, alias="TOP_K")
    score_threshold: float = Field(default=0.30, alias="SCORE_THRESHOLD")
    hybrid_alpha: float = Field(default=0.65, alias="HYBRID_ALPHA")

    max_agent_iterations: int = Field(default=8, alias="MAX_AGENT_ITERATIONS")
    temperature: float = Field(default=0.1, alias="TEMPERATURE")
    enable_llm_metadata: bool = Field(default=True, alias="ENABLE_LLM_METADATA")

    api_host: str = Field(default="0.0.0.0", alias="API_HOST")
    api_port: int = Field(default=8000, alias="API_PORT")

    class Config:
        env_file = str(PROJECT_ROOT / ".env")
        env_file_encoding = "utf-8"
        extra = "ignore"

    def ensure_dirs(self):
        self.hld_docs_dir.mkdir(parents=True, exist_ok=True)
        self.vectorstore_dir.mkdir(parents=True, exist_ok=True)


settings = Settings()
settings.ensure_dirs()