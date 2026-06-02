# ChaosVerse 前端镜像：Node 构建静态产物，Nginx 托管 + 反代后端
# 多阶段：builder 用 vite 构建 dist，runtime 用 nginx 托管。

FROM node:20-alpine AS builder

WORKDIR /app

# 先装依赖，利用层缓存
COPY package.json package-lock.json ./
RUN npm ci

# 构建（vue-tsc 类型检查 + vite build）
COPY . .
RUN npm run build


FROM nginx:1.27-alpine AS runtime

# 自定义 nginx 配置（SPA fallback + /api 反代 + Gzip + 缓存）
COPY nginx.conf /etc/nginx/conf.d/default.conf

# 拷贝构建产物
COPY --from=builder /app/dist /usr/share/nginx/html

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
