# ChaosVerse 混沌视界

> 交互式混沌实验室：从蝴蝶效应到三体问题的全栈科普平台
>
> **设计理念**：从「展示混沌之美」到「让用户亲手做混沌实验」

[![Open in GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/moss-550-w/ChaosVerse)

> ☁️ 点击上方徽章，几分钟内即可在浏览器中拉起完整应用，并分享链接给他人临时体验，无需本地安装任何环境。详见 [GitHub Codespaces 在线体验](#️-github-codespaces-在线体验)。

---

## 🚀 快速启动

### Docker 一键部署（推荐）

```bash
docker compose up --build
```

访问：http://localhost:8080

### 本地开发

**后端**：
```bash
cd backend
uv sync
uv run uvicorn app.main:app --reload --port 8000
```

**前端**：
```bash
cd frontend
npm install
npm run dev
```

---

## ☁️ GitHub Codespaces 在线体验

无需本地安装 Docker/Node/Python，直接在 GitHub 云端开发机中一键运行整套应用，并把链接分享给他人临时体验。仓库已内置 `.devcontainer/devcontainer.json`，会自动在 Codespace 内通过 docker-in-docker 拉起 `docker compose`（nginx + FastAPI）。

### 启动步骤

1. **创建 Codespace**：点击页首的 **Open in GitHub Codespaces** 徽章，或在仓库页 `Code → Codespaces → Create codespace on main`。
2. **等待首次构建**：容器创建后会自动执行 `docker compose up -d --build`，首次构建前端（Three.js）与后端（Numba/SciPy）约需 **2–5 分钟**。可在终端 `docker compose logs -f` 观察进度。
3. **打开应用**：构建完成后，`PORTS` 面板会出现 **8080（ChaosVerse Web）** 端口，并自动弹出内嵌预览；点击地址即可访问。

### 分享给他人体验（设为 Public）

Codespaces 转发端口**默认私有**（仅本人可访问）。要让他人通过链接匿名访问，需将 8080 设为 **Public**：

- **图形界面**：`PORTS` 面板中右键 8080 端口 → `Port Visibility` → `Public`，再点击地址旁的复制图标，把 URL（形如 `https://<codespace>-8080.app.github.dev`）发给他人。
- **命令行**：在 Codespace 终端执行
  ```bash
  gh codespace ports visibility 8080:public -c "$CODESPACE_NAME"
  ```

> devcontainer 已在 `postAttachCommand` 中尝试自动执行上述公开命令；若因 token 权限未生效，按上述任一方式手动设置即可。

### ⚠️ 重要限制（临时演示，非长期托管）

| 限制 | 说明 |
|------|------|
| **自动休眠** | 默认 30 分钟无活动后 Codespace 停止，公开链接随之失效 |
| **重启回退私有** | 端口可见性无法写进配置；停止/重启后 8080 会回退为 Private，需重新设为 Public |
| **关机即下线** | Codespace 停止或删除后链接立即不可用，**不适合 7×24 长期挂载** |
| **保持 HTTP** | 切勿把端口协议改为 HTTPS，否则可见性会被强制重置为 Private（平台转发层已提供 HTTPS） |
| **免费额度** | 消耗个人账户 Codespaces 免费时长（默认每月 120 core-hours / 15GB 存储），演示结束请及时 `Stop codespace` |

> 如需 7×24 长期稳定公开访问，Codespaces 不胜任，请见下方 [Render 长期部署](#-render-长期部署单服务合并)。

---

## 🌐 Render 长期部署（单服务合并）

把整站部署到 [Render](https://render.com)，获得 **7×24 公开访问链接**。

> ⚠️ Render **不支持直接运行 `docker-compose.yml`**，须用其原生 Blueprint（`render.yaml`）声明服务。本仓库采用**单服务合并**架构：一个 Docker Web Service 内，FastAPI 同时托管前端 dist 与 `/api`，**同源、无 CORS、单一 URL**。

仓库已内置：

| 文件 | 作用 |
|------|------|
| 根级 `Dockerfile` | 多阶段构建：Node 构建前端 → 注入 FastAPI `app/static` |
| `render.yaml` | Render Blueprint，一键声明 `chaosverse` Web Service |
| `.dockerignore` | 精简构建上下文，排除 node_modules/缓存 |

### 部署步骤

1. 将含 `render.yaml`、`Dockerfile` 的改动推送到 GitHub。
2. 登录 [Render 控制台](https://dashboard.render.com/) → **New +** → **Blueprint**。
3. 选择本仓库，Render 自动读取 `render.yaml` 并创建 `chaosverse` 服务，点击 **Apply**。
4. 等待首次构建（前端 + 后端，约 **3–6 分钟**）。
5. 访问分配的 `https://chaosverse-xxxx.onrender.com` 即整站入口，分享给他人。

### 关键说明

| 项 | 说明 |
|----|------|
| 端口 | 容器监听 Render 注入的 `$PORT`；本地默认 `8000` |
| 健康检查 | `/health`，Render 据此判断就绪 |
| 免费层休眠 | 闲置 15 分钟休眠，下次访问冷启动约 30–60s；需常驻可升级付费实例 |
| 持久化 | 免费层无持久磁盘，分形瓦片缓存随重启清空（自动重算） |
| 并发 | 免费层内存有限，默认 `WEB_CONCURRENCY=1`；升级实例后可调高 |

### 本地验证合并镜像（可选）

```bash
docker build -t chaosverse .
docker run --rm -p 8000:8000 chaosverse
# 浏览器访问 http://localhost:8000      → 前端
# 接口/文档      http://localhost:8000/docs → Swagger
```

---

## 📚 项目概览

ChaosVerse 是一个全栈交互式混沌理论科普平台，包含 6 个核心功能模块：

| 模块 | 功能 | 实现技术 |
|------|------|---------|
| 🏗️ **3D吸引子实验室** | Lorenz/陈氏吸引子、扰动注入、截面切割 | Three.js + SciPy RK45 |
| 🔢 **分形无限探索** | Mandelbrot/Julia 瓦片、点迭代回放 | Numba + 瓦片缓存 |
| 📐 **庞加莱映射** | 3D-2D 双视口联动、截面点击播种 | ODE 事件检测 |
| 📊 **分岔图** | Logistic 映射、自定义表达式沙箱、Lyapunov 指数 | AST 白名单安全解析 |
| 🌌 **三体彩蛋** | 8 字周期轨道、辛积分器能量守恒、微扰对比 | Verlet/Yoshida 辛积分 |
| 🎓 **学习旅程** | 引导式任务、成就系统、实验手册 | Pinia + 本地存储 |

---

## 🛠️ 技术架构

```
┌─────────────────────────────────────────────────────────┐
│                      前端 (Vue 3 + TS)                   │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌────────┐ │
│  │ Attractor│  │ Fractal  │  │ Poincare │  │  ...   │ │
│  │   Lab    │  │ Explorer │  │   View   │  │        │ │
│  └────┬─────┘  └────┬─────┘  └────┬─────┘  └────┬───┘ │
│       │             │             │             │      │
│       └─────────────┴─────────────┴─────────────┘      │
│                     Three.js / D3                       │
└─────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────┐
│                    Nginx (端口 8080)                     │
│  - 前端静态资源托管                                       │
│  - /api/* 反代后端                                       │
│  - Gzip 压缩                                             │
│  - 浏览器缓存策略                                         │
└─────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────┐
│              后端 (FastAPI + Python 3.11)                │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌────────┐ │
│  │   ODE    │  │  Fractal │  │ Bifurcat │  │3-Body  │ │
│  │ Solver   │  │  Service │  │   ion   │  │ Service│ │
│  └──────────┘  └──────────┘  └──────────┘  └────────┘ │
│  ┌───────────────────────────────────────────────────┐ │
│  │  安全沙箱：AST 白名单，禁止危险操作                 │ │
│  └───────────────────────────────────────────────────┘ │
│  ┌───────────────────────────────────────────────────┐ │
│  │  性能优化：Numba JIT、瓦片缓存、降采样             │ │
│  └───────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────┐
│              持久化存储 (Docker Volume)                  │
│  - 分形瓦片缓存 (fractal_cache)                         │
└─────────────────────────────────────────────────────────┘
```

---

## 📦 部署文档

### Docker Compose 完整部署

```bash
# 构建并启动所有服务
docker compose up -d --build

# 查看日志
docker compose logs -f

# 停止服务
docker compose down

# 停止并清理缓存卷
docker compose down -v
```

### 服务说明

| 服务 | 访问地址 | 说明 |
|------|---------|------|
| **前端** | http://localhost:8080 | Nginx 托管的 SPA |
| **后端** | http://localhost:8000 | FastAPI（仅容器内暴露） |
| **API文档** | http://localhost:8000/docs | Swagger UI |
| **健康检查** | http://localhost:8000/health | 服务状态 |

### 环境变量（后端）

| 变量 | 默认值 | 说明 |
|------|--------|------|
| `CHAOS_DEBUG` | `false` | 开发模式 |
| `CHAOS_FRACTAL_CACHE_DIR` | `/app/.cache/fractal` | 瓦片缓存目录 |

---

## 🔬 性能优化总结（P6 收口）

### 后端性能
- ✅ **分形瓦片缓存**：磁盘持久化，重复请求无需重算
- ✅ **Numba JIT**：分形计算加速 10-100x
- ✅ **自适应积分器**：RK45 带 `max_step` 约束
- ✅ **辛积分器**：三体问题使用 Verlet/Yoshida 保证能量守恒
- ✅ **API 响应优化**：路径参数与查询参数正确分离

### 前端性能
- ✅ **WebGL 渲染**：Three.js Points 处理海量点云
- ✅ **降采样**：`decimateByFactor` 优化大数据显示
- ✅ **Web Worker**：距离计算等耗时操作后台运行
- ✅ **代码分割**：Vite 动态导入按需加载
- ✅ **Gzip 压缩**：Nginx 传输层优化

### 缓存策略
| 层级 | 内容 | 过期/持久化 |
|------|------|-----------|
| 浏览器缓存 | 静态资源、瓦片 | immutable/1y |
| 后端内存 | 计算结果（短生命周期） | 请求级 |
| Docker Volume | 分形瓦片 | 永久 |

---

## 🧪 测试

### 后端测试

```bash
cd backend
uv run pytest -v          # 全部测试
uv run pytest tests/test_threebody.py  # 重点：三体能量守恒
```

### 前端测试

```bash
cd frontend
npm run type-check        # TypeScript 类型检查
npm test                  # Vitest 单元测试
npm run build             # 生产构建
```

---

## 📈 开发路线图

| 阶段 | 状态 |
|------|------|
| **P1** 认知分层 + 吸引子补全 | ✅ 完成 |
| **P2** 分形无限探索 + Numba/Celery | ✅ 完成 |
| **P3** 庞加莱映射 3D-2D 联动 | ✅ 完成 |
| **P4** 分岔图 + 安全沙箱 | ✅ 完成 |
| **P5** 三体彩蛋 + 学习旅程 | ✅ 完成 |
| **P6** 性能收口 + 部署文档 | ✅ **完成** |

---

## 📝 许可证

本项目基于 [MIT License](./LICENSE) 开源，版权所有 © 2026 Boye Dai。

## 🙏 致谢

- 三体周期轨道：Chenciner-Montgomery 8 字形轨道
- 分形算法：Mandelbrot/Julia 集标准实现
- 设计文档：`design.md` + `claude.md`

---

**ChaosVerse** - 让每个人都能亲手探索混沌之美 🌌
