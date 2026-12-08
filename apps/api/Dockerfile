FROM python:3.12-slim

WORKDIR /app
COPY pyproject.toml README.md LICENSE ./
COPY apps/api ./apps/api
RUN pip install --no-cache-dir .

ENV MIJIA_DESKTOP_MODE=mock
ENV MIJIA_DESKTOP_HOST=0.0.0.0
EXPOSE 8787
CMD ["python", "-m", "mijia_desktop"]
