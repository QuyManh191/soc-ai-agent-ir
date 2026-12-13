#!/usr/bin/env bash
# Dựng các dịch vụ trên máy ảo Kali Linux (Docker). Chạy từng khối, không cần chạy cả tệp một lần.
# Mật khẩu để dạng biến; đặt giá trị thật trước khi chạy, KHÔNG đưa mật khẩu thật lên GitHub.
set -euo pipefail

POSTGRES_PASSWORD="${POSTGRES_PASSWORD:-<DOI_MAT_KHAU>}"
SOC_PG_PORT="${SOC_PG_PORT:-5433}"   # cổng 5432 đã dùng cho pgvector-container; kiểm tra: docker port soc-postgres

# ---------------------------------------------------------------- Wazuh 4.11.2 single-node
git clone https://github.com/wazuh/wazuh-docker.git -b v4.11.2
cd wazuh-docker/single-node
docker compose -f generate-indexer-certs.yml run --rm generator
docker compose up -d
cd ../..
# Dashboard: https://<IP_KALI>  (cổng 443). Tài khoản mặc định nằm trong docker-compose.yml, nên đổi ngay.

# ---------------------------------------------------------------- n8n
docker volume create n8n_data
docker run -d --name n8n --restart unless-stopped -p 5678:5678 \
  -v n8n_data:/home/node/.n8n \
  docker.n8n.io/n8nio/n8n
# Truy cập qua Tailscale serve (Form/Chat chạy sau proxy) thì thêm:
#   -e N8N_PROXY_HOPS=1 -e WEBHOOK_URL=https://<TEN_MAY>.<TAILNET>.ts.net/

# ---------------------------------------------------------------- ChromaDB (volume PHẢI gắn vào /data)
docker volume create chroma_data
docker run -d --name chromadb --restart unless-stopped -p 8000:8000 \
  -v chroma_data:/data \
  chromadb/chroma

# ---------------------------------------------------------------- PostgreSQL nhật ký sự cố
docker volume create soc_pg_data
docker run -d --name soc-postgres --restart unless-stopped -p "${SOC_PG_PORT}:5432" \
  -e POSTGRES_USER=soc -e POSTGRES_PASSWORD="${POSTGRES_PASSWORD}" -e POSTGRES_DB=soc \
  -v soc_pg_data:/var/lib/postgresql/data \
  postgres:16
sleep 5
docker exec -i soc-postgres psql -U soc -d soc < ../database/schema.sql

# Adminer để xem bảng incidents: http://<IP_KALI>:8081
docker run -d --name adminer --restart unless-stopped -p 8081:8080 adminer

# ---------------------------------------------------------------- Tailscale (kết nối tới Ollama trên máy thật)
curl -fsSL https://tailscale.com/install.sh | sh
sudo tailscale up
tailscale ip -4
sudo tailscale serve --bg 5678        # n8n qua https://<TEN_MAY>.<TAILNET>.ts.net

# ---------------------------------------------------------------- Kiểm tra volume đã gắn đúng
for c in chromadb soc-postgres n8n; do
  echo "$c:"; docker inspect "$c" --format '{{json .Mounts}}'
done
