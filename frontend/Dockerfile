# syntax=docker/dockerfile:1
# Development image: runs the Vite dev server, proxying /api to the backend service.
FROM node:20.19-alpine
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY . .
ENV FRONTEND_HOST=0.0.0.0 FRONTEND_PORT=5173 VITE_API_BASE_URL=/api
USER node
EXPOSE 5173
CMD ["npx", "vite"]
