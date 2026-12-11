# Фронтенд собирается прямо здесь, поэтому собранную статику в репозитории держать не обязательно
FROM public.ecr.aws/docker/library/node:22-alpine AS web
WORKDIR /app/frontend
COPY frontend/package*.json ./
RUN npm ci
COPY frontend ./
RUN npm run build

FROM public.ecr.aws/docker/library/python:3.12-slim
WORKDIR /app/backend
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY backend ./
COPY --from=web /app/backend/static ./static
ENV DATABASE_URL=sqlite:////data/brs.db
VOLUME /data
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
