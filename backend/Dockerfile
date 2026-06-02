# ChaosVerse 后端镜像：UV 构建 FastAPI 数值计算服务
# 多阶段：builder 安装依赖到 .venv，runtime 仅拷贝运行所需。

FROM python:3.11-slim AS builder

# 安装 uv（官方独立二进制）
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

WORKDIR /app

# 先拷贝依赖清单，利用 Docker 层缓存（依赖未变则不重装）
COPY pyproject.toml uv.lock ./

# 仅装运行依赖（不含 dev），生成 .venv
RUN uv sync --frozen --no-dev --no-install-project

# 拷贝应用源码并安装项目本身
COPY app ./app
COPY README.md ./
RUN uv sync --frozen --no-dev


FROM python:3.11-slim AS runtime

WORKDIR /app

# 非 root 运行
RUN useradd --create-home --uid 1000 appuser

# 拷贝虚拟环境与源码
COPY --from=builder /app/.venv /app/.venv
COPY --from=builder /app/app /app/app

# 瓦片缓存目录（compose 会挂载持久卷）
RUN mkdir -p /app/.cache/fractal && chown -R appuser:appuser /app

ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    CHAOS_FRACTAL_CACHE_DIR=/app/.cache/fractal

USER appuser

EXPOSE 8000

# 生产以多 worker 运行 uvicorn
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2"]
