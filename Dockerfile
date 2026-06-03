# ChaosVerse —— Render 单服务合并镜像
#
# 一个容器内：FastAPI 同时托管前端静态产物（app/static）与 /api 接口，
# 同源、无 CORS、单一 URL，最贴近「一个网站」。
#
# 多阶段：
#   1) frontend  —— Node 构建 Vue 前端 dist
#   2) backend   —— uv 安装后端依赖到 .venv
#   3) runtime   —— 拷贝 .venv + app + 前端 dist，监听 Render 注入的 $PORT

# ---- 1) 前端构建 ----
FROM node:20-alpine AS frontend
WORKDIR /fe
# 先装依赖，利用层缓存
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build          # 产出 /fe/dist


# ---- 2) 后端依赖 ----
FROM python:3.11-slim AS backend-builder
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/
WORKDIR /app
# 依赖清单先行，依赖未变则命中缓存
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project
# 拷贝源码并安装项目本身
COPY backend/app ./app
COPY backend/README.md ./
RUN uv sync --frozen --no-dev


# ---- 3) 运行镜像 ----
FROM python:3.11-slim AS runtime
WORKDIR /app

# 非 root 运行
RUN useradd --create-home --uid 1000 appuser

# 后端虚拟环境与源码
COPY --from=backend-builder /app/.venv /app/.venv
COPY --from=backend-builder /app/app /app/app
# 前端构建产物 → FastAPI 同源静态目录（main.py 自动挂载）
COPY --from=frontend /fe/dist /app/app/static

# 瓦片缓存目录（免费层无持久磁盘，重启清空，会自动重算）
RUN mkdir -p /app/.cache/fractal && chown -R appuser:appuser /app

ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    CHAOS_FRACTAL_CACHE_DIR=/app/.cache/fractal \
    PORT=8000 \
    WEB_CONCURRENCY=1

USER appuser

EXPOSE 8000

# Render 会注入 $PORT（默认 10000）；本地默认 8000。绑定 0.0.0.0 以对外可达。
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --workers ${WEB_CONCURRENCY:-1}"]
