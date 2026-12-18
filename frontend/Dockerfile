# Build from repository root with -f frontend/Dockerfile. Owner assets must be
# provisioned separately on a fresh checkout. They are read only as build input.
FROM node:22-bookworm-slim AS build
WORKDIR /workspace/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
COPY fonts/ /workspace/fonts/
COPY logo/png/ /workspace/logo/png/
RUN npm run build

# Export with BuildKit --target static --output type=local,dest=... .
# Ubuntu's existing TLS Nginx serves these files and proxies the same-origin API.
FROM scratch AS static
COPY --from=build /workspace/frontend/dist/ /
