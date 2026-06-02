# ChaosVerse (混沌视界) – AI 协作开发指南

## 1. 项目定位
一个以“亲手实验”驱动的混沌理论科普平台，帮助用户在浏览器中通过3D吸引子、高分辨率分形、庞加莱映射、参数扫描以及三体问题彩蛋，直观理解混沌现象的本质。

**核心设计哲学**：从“观看混沌”到“做混沌实验”。
- 被动参数调节 → 实时反馈与平滑过渡
- 孤立展示 → 多视图联动、对比实验
- 静态说明 → 引导式任务与实验手册
- 计算展示分离 → 前端专注交互，后端专注数值计算

## 2. 技术栈
- **前端**：Vue 3 (Composition API) + TypeScript + Vite
  - 3D：Three.js (通过 `@tresjs/core` 或原生封装)
  - 2D 大数据渲染：WebGL (Three.js Points) / D3.js + Canvas (回退方案)
  - UI 框架：Naive UI (暗色主题，响应式)
  - 状态管理：Pinia，全局事件总线
  - 公式渲染：MathJax
  - 分形瓦片：自建瓦片系统 (复用 Leaflet 思路)
- **后端**：FastAPI (Python 3.10+)
  - 数值计算：SciPy, NumPy, Numba (加速分形)
  - 异步任务：Celery + Redis (多优先级队列)
  - 图像生成：Matplotlib (瓦片后端渲染) 或直接返回原始数据
  - 实时推送：WebSocket (任务进度、状态通知)
- **部署**：Docker Compose (Nginx, FastAPI, Celery Worker, Redis)
- **可选用户系统**：JWT 认证 (用于保存快照与成就)

## 3. 项目结构约定
```
chaosverse/
├── frontend/            # Vue 3 前端
│   ├── src/
│   │   ├── components/  # 可视化组件 (Attractor3D, MandelbrotExplorer...)
│   │   ├── composables/ # 共享逻辑 (useChaosExperiment, useWebSocket...)
│   │   ├── stores/      # Pinia 状态 (experimentStore, snapshotStore...)
│   │   ├── router/      # 路由 (含隐藏彩蛋路由 /threebody)
│   │   ├── views/       # 页面视图
│   │   ├── utils/       # 工具函数、Web Worker 封装
│   │   └── assets/      # 静态资源、样式
│   └── package.json
├── backend/             # FastAPI
│   ├── app/
│   │   ├── api/         # 路由端点 (attractor, fractal, poincare...)
│   │   ├── core/        # 配置、安全沙箱
│   │   ├── models/      # 数据库模型 (可选)
│   │   ├── services/    # 计算服务 (ode_solver, mandelbrot_gen...)
│   │   ├── tasks/       # Celery 任务定义
│   │   └── utils/       # 辅助函数
│   ├── requirements.txt
│   └── Dockerfile
└── docker-compose.yml
```

## 4. 核心功能模块与 API 设计

### 4.1 3D 吸引子实验室
- **组件** `Attractor3D.vue`：渲染轨迹管道，支持时间轴同步、扰动注入、截面切割。
- **关键交互**
  - 多个粒子同时发射，时间滑块控制同步生长，右侧显示粒子间距曲线。
  - 点击轨迹注入扰动 Δ=1e-6，实时分叉新轨迹。
  - 按住 Shift 拖动平面切割吸引子，实时显示交线。
  - “寻找周期轨道”按钮，后端聚类庞加莱截面点。
- **API**
  - `POST /api/attractor/trajectory`  
    入参：`{ type, params, initial, steps, dt }`  
    返回：`{ points: [[x,y,z],...] }` (≤5000 点)
  - `POST /api/attractor/perturb`  
    入参：`{ base_trajectory_id, inject_step, delta }`  
    返回：新的扰动轨迹点集。
  - `POST /api/attractor/periodic`  
    入参：`{ type, params }`  
    返回：`{ orbits: [ { period, points } ] }`

### 4.2 高分辨率分形探索
- **组件** `MandelbrotExplorer.vue`：Canvas 瓦片加载，支持点选迭代回放、朱利亚集联动。
- **关键交互**
  - 点击任意点，侧栏显示迭代序列与复平面路径动画。
  - 拖动 c 值标记，朱利亚集平滑变形。
  - 框选区域，后端计算盒计数维数。
- **API**
  - `GET /api/fractal/tile?type=mandelbrot&level=12&x=1024&y=2048&...`  
    返回 PNG 图片流。后端 Numba 加速，瓦片缓存。
  - `POST /api/fractal/iteration`  
    入参：`{ type, c_real, c_imag, max_iter }`  
    返回：迭代序列 `{ z: [[re,im],...], escaped, period }`。
  - `POST /api/fractal/boxcount`  
    入参：`{ type, bounds, max_iter }`  
    返回：`{ dimension, loglog_data }`。

### 4.3 庞加莱映射实验室
- **组件** `PoincareSection.vue`：左侧 3D 轨迹，右侧 2D 截面点。完全联动。
- **关键交互**
  - 轨迹穿过截面时双视图高亮，截面保留点。
  - 点击截面任意位置作为初始点，动态生长后续映射点。
  - 周期轨道自动识别与标注。
- **API**
  - `POST /api/poincare/section`  
    入参：`{ system, params, plane_definition, plane_value, num_crossings }`  
    返回：`{ points: [[x,y],...], periodic_orbits: [...] }`。
  - `POST /api/poincare/seed`  
    入参：`{ system, params, seed_point }`  
    返回：迭代序列。

### 4.4 分岔图与参数扫描
- **组件** `BifurcationDiagram.vue`：支持动态生成动画、用户自定义映射。
- **关键交互**
  - 拖动 r 值时低分辨率预览，松开后完整计算。
  - 播放按钮：r 缓慢增加，分岔点暂停提示。
  - 热力图模式：双参数空间着色（最大 Lyapunov 指数）。
- **API**
  - `POST /api/bifurcation/scan`  
    入参：`{ map, param_range, steps, transient, samples }`  
    返回：`{ data: [[r, x],...] }`。
  - `POST /api/bifurcation/custom`  
    入参：`{ expression, param_range, ... }`  
    后端安全沙箱执行。
  - `POST /api/bifurcation/lyapunov_heatmap`  
    入参：`{ map, param1_range, param2_range, ... }`  
    返回：二维数组。

### 4.5 三体彩蛋
- **路径** `/threebody`，通过右下角闪烁图标进入，不在主导航显示。
- **组件** `ThreeBody.vue`：3D 引力模拟，微扰对比，庞加莱截面。
- **关键交互**
  - 预置轨道，用户调整初值。
  - 微扰对比：复制当前状态，偏移 1e-5 量级，并排显示，下方展示距离曲线。
  - 三体庞加莱截面模式，寻找混沌海与稳定岛。
  - 随机探索按钮寻找周期轨道。
- **API**
  - `POST /api/threebody/trajectory`  
    入参：`{ masses, initial_positions, initial_velocities, steps, dt }`  
    返回：`{ trajectories: [[body1: [[x,y,z]...], ...]] }`。
  - `POST /api/threebody/poincare`  
    入参：`{ ...params, section_condition }`  
    返回：截面点集。
  - `POST /api/threebody/search_orbits`  
    入参：`{ param_grid }`  
    返回：候选周期轨道。

### 4.6 全局功能
- **参数快照与对比台**  
  - 状态管理：`snapshotStore`，支持存储、恢复、删除快照。
  - 对比台组件 `ComparisonPanel.vue`，可并排 2-4 个视图。
- **引导式学习旅程**  
  - `/journey` 路由，线性解锁：蝴蝶效应 → 无限细节 → 有序到混沌 → 隐藏秩序 → 三体。
  - 任务检查通过后端记录（可选登录），前端解锁。
- **实验手册面板**  
  每个模块右侧抽屉：`ExperimentManual.vue`，包含“想一下、动手做、观察、为什么、延伸”。

## 5. 交互与反馈原则
- **预览与平滑过渡**：参数滑块按住时低分辨率快速计算，松开后全精度替换。吸引子过渡使用淡出+生长，分岔图使用增量绘制。
- **任务取消与优先级**：快速连续操作时，前端取消之前的未完成 API 请求。后端 Celery 队列分三级：`high_priority` (交互), `default` (瓦片/扫描), `low_priority` (热力图/批量)。
- **实时通信**：长时间任务通过 WebSocket 推送进度百分比，前端显示进度条或骨架屏。
- **错误处理**：数值发散时前端弹出提示“参数导致系统发散，请调整”。

## 6. 渲染性能要求
- 吸引子轨迹：3D 管道使用 `THREE.TubeGeometry` 或自定义 BufferGeometry，限制点数 5000。
- 庞加莱截面/分岔图：超过 5000 点使用 WebGL Points 渲染，Three.js 或 `regl`。Web Worker 处理数据减采样。
- 分形瓦片：动态加载，256×256 PNG，浏览器缓存策略 `immutable`。
- 全局 60fps 目标，旧设备降级为 30fps。

## 7. 后端计算器规范
- **ODE 求解**：洛伦兹/陈氏等使用 `scipy.integrate.solve_ivp` 配合 `RK45`，设置 `max_step` 参数。三体必须使用 **Verlet 辛积分器** 或高阶 Yoshida 格式，确保长时间能量守恒。
- **分形生成**：Numba `@njit(parallel=True)` 加速曼德勃罗/朱利亚集。颜色映射使用 HSV 转 RGB 循环配色。
- **庞加莱截面**：积分过程中通过 `event` 函数检测穿越，线性插值定位精确交点。
- **最大 Lyapunov 指数**：两粒子云方法，后端提供并行实现。

## 8. 开发约定与代码风格
- **前端**：Vue 3 `<script setup>`，组合式 API。TypeScript 严格模式。CSS 使用 Scoped 样式 + CSS 变量（主题色）。命名遵循 camelCase。
- **后端**：Python 类型注解完整。使用 Pydantic 模型定义 API 入参出参。服务层与端点层分离，便于测试。用UV进行python环境管理。
- **错误处理**：后端返回标准 JSON `{ detail: "message" }`，HTTP 异常使用 FastAPI 自带处理器。
- **测试**：关键计算函数需单元测试 (pytest)。前端 E2E 可选 (Cypress)。
- **文档**：重要函数添加 JSDoc / docstring。API 自动生成 OpenAPI 文档（FastAPI 自带）。

## 9. 彩蛋与成就系统
- 三体入口：全局 `ThreeBodyTrigger.vue`，右下角固定定位，闪烁动画，悬停 3 秒提示。点击后星空隧道动画进入。
- 成就存储：前端 `achievementStore`，基于 localStorage 或后端 API。徽章：蝴蝶效应初探、无限缩放、周期猎人等。

## 10. 未来扩展方向
- 蔡氏电路、电子混沌演示。
- 用户上传自定义分形着色器。
- AR/VR 模式吸引子探索。

---
*使用此文档作为与 AI 协作开发的系统上下文。请始终遵循“实验优先、即时反馈、认知引导”的设计原则。*