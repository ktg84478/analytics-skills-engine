FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PORT=8080
WORKDIR /app
COPY requirements.txt requirements-mcp.txt ./
RUN pip install --no-cache-dir -r requirements-mcp.txt && useradd --create-home appuser
COPY engine ./engine
COPY skills ./skills
COPY start.sh ./
USER appuser
CMD ["sh", "/app/start.sh"]
