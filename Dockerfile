# One image: the React UI is built with Node, then served by the FastAPI app.
FROM node:22-slim AS ui
WORKDIR /ui
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.11-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 HF_HOME=/app/.hf APP_DB=/app/state/app.db
# CPU-only torch first, otherwise pip pulls the multi-GB CUDA build
RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu
COPY pyproject.toml ./
COPY backend/ backend/
RUN pip install --no-cache-dir -e .  # editable: the code finds data/ and prompts/ next to it
COPY data/ data/
COPY prompts/ prompts/
COPY eval/ eval/
COPY examples/ examples/
COPY --from=ui /ui/dist frontend/dist
# Download the embedding model and build the search index now, so the first start is quick
RUN python -c "from backend.dense import get_collection; get_collection()"
EXPOSE 8000
CMD ["uvicorn", "backend.api:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]
