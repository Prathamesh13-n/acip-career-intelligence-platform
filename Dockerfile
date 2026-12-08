FROM node:24-bookworm-slim AS frontend
WORKDIR /web
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.13-slim AS application
WORKDIR /acip
COPY backend/requirements.txt ./backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt gunicorn "PyMySQL[rsa]>=1.1,<2"
COPY backend/app/ ./backend/app/
COPY backend/wsgi.py ./backend/wsgi.py
COPY --from=frontend /web/dist ./frontend/dist/
RUN useradd --uid 10001 --create-home acip && mkdir -p backend/instance && chown acip backend/instance
USER acip
ENV PYTHONPATH=/acip/backend
EXPOSE 8000
CMD ["gunicorn", "--chdir", "/acip/backend", "--bind", "0.0.0.0:8000", "--workers", "1", "--threads", "4", "wsgi:app"]
