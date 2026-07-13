import os
from dotenv import load_dotenv
import os
os.environ["LANGCHAIN_TRACING_V2"] = "false"
os.environ["LANGSMITH_API_KEY"] = "none"

load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY" )
MODEL_NAME = os.getenv("MODEL_NAME","gpt-4o-mini")
EMBEDDING_MODEL= os.getenv("EMBEDDING_MODEL","text-embedding-3-small")