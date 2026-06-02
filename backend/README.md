# ChaosVerse Backend

混沌视界后端：FastAPI + NumPy/SciPy 数值计算服务。

## 开发

```bash
uv sync                 # 安装依赖
uv run pytest           # 运行单元测试
uv run uvicorn app.main:app --reload --port 8000
```

- API 文档：http://localhost:8000/docs
- 健康检查：http://localhost:8000/health

## 结构

```
app/
├── main.py        # FastAPI 实例、CORS、路由挂载
├── core/          # 配置
├── api/           # 路由端点
├── models/        # Pydantic 出入参模型
├── services/      # 数值计算服务
├── tasks/         # （预留）Celery 异步任务
└── utils/         # 辅助函数
```
