# Hugging Face Space (Docker SDK) for Fetch. Also runs anywhere Docker does:
#   docker build -t fetch . && docker run -p 8501:8501 -e GEMINI_API_KEY=... fetch
FROM python:3.12-slim

RUN useradd -m -u 1000 user
WORKDIR /app

# CPU-only torch first (much smaller than the default CUDA build), then the rest.
COPY requirements.txt .
RUN pip install --no-cache-dir torch==2.15.0 --index-url https://download.pytorch.org/whl/cpu \
 && pip install --no-cache-dir -r requirements.txt

USER user
ENV HOME=/home/user \
    PATH=/home/user/.local/bin:$PATH \
    HF_HOME=/home/user/.cache/huggingface \
    CHROMA_DIR=/tmp/fetch/chroma_db \
    FETCH_PUBLIC_DEMO=1 \
    FETCH_DAILY_QUESTION_LIMIT=100

# Download the embedding model at build time so the first visitor doesn't wait for it.
RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('all-MiniLM-L6-v2')"

COPY --chown=user . .

EXPOSE 8501
# The sample documents are indexed automatically on first start (the Space's disk is temporary).
CMD ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0", "--server.headless=true", "--browser.gatherUsageStats=false"]
