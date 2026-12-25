FROM python:3.12-slim

WORKDIR /app

COPY pyproject.toml ./
ARG WITH_EMBEDDINGS=false
RUN if [ "$WITH_EMBEDDINGS" = "true" ]; then \
      pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu && \
      pip install --no-cache-dir -e '.[embeddings]'; \
    else pip install --no-cache-dir -e .; fi

COPY . .

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
