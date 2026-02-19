FROM python:3.11-slim
WORKDIR /app
COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install --no-cache-dir --upgrade pip && pip install --no-cache-dir -e .[api,surrogate]
EXPOSE 8000
CMD ["uvicorn", "genesis_core.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
