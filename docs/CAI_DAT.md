# Hướng dẫn cài đặt

Thứ tự: máy thật (Ollama, Tailscale) → Kali (Docker, Wazuh, n8n, ChromaDB, PostgreSQL) → WIN-01 (Wazuh Agent, Sysmon, script Active Response) → nạp cơ sở tri thức → nhập workflow n8n → kiểm thử.

## 1. Môi trường

| Máy | Vai trò | Địa chỉ trong lab |
|---|---|---|
| Kali Linux, VM VMware | Wazuh, n8n, ChromaDB, PostgreSQL, Docker | `192.168.2.128`, mạng VMnet2 |
| WIN-01, VM Windows 10 | Endpoint giám sát: Wazuh Agent, Sysmon | `192.168.2.5`, mạng VMnet2 |
| Máy thật Windows | Ollama: `llama3.1:8b`, `nomic-embed-text-v2-moe` | IP Tailscale |

VMnet2 là mạng Custom NAT của VMware, subnet `192.168.2.0/24`, gateway `192.168.2.2`.

| Cổng | Dịch vụ |
|---|---|
| 1514/TCP, 1515/TCP | Wazuh Agent gửi log, đăng ký agent |
| 443 | Wazuh Dashboard |
| 55000/TCP | Wazuh API, dùng để gọi Active Response |
| 5678 | n8n |
| 8000 | ChromaDB |
| 5433 | PostgreSQL nhật ký sự cố, kiểm tra bằng `docker port soc-postgres` |
| 11434 | Ollama |

## 2. Máy thật: Ollama

1. Cài Ollama từ https://ollama.com/download rồi tải mô hình:
   ```powershell
   ollama pull llama3.1:8b
   ollama pull nomic-embed-text-v2-moe
   ```
2. Thêm biến môi trường hệ thống, sau đó thoát hẳn Ollama ở khay hệ thống và mở lại:

   | Biến | Giá trị |
   |---|---|
   | `OLLAMA_HOST` | `0.0.0.0` |
   | `OLLAMA_CONTEXT_LENGTH` | `8192` |
   | `OLLAMA_FLASH_ATTENTION` | `1` |
   | `OLLAMA_KV_CACHE_TYPE` | `q8_0` |
   | `OLLAMA_KEEP_ALIVE` | `30m` |

3. Mở cổng tường lửa, PowerShell quyền Administrator:
   ```powershell
   New-NetFirewallRule -DisplayName "Ollama" -Direction Inbound -Protocol TCP -LocalPort 11434 -Action Allow
   ```
4. Cài Tailscale, đăng nhập cùng tài khoản với Kali. Từ Kali kiểm tra: `curl http://<IP_TAILSCALE_MAY_THAT>:11434/api/tags`.

## 3. Kali: các dịch vụ Docker

Làm theo [`infra/setup-kali.sh`](../infra/setup-kali.sh), chạy từng khối. Lưu ý:

- ChromaDB bản mới lưu dữ liệu ở `/data`. Gắn volume sai vào `/chroma/chroma` sẽ mất dữ liệu khi tạo lại container.
- Tạo bảng nhật ký sự cố bằng [`database/schema.sql`](../database/schema.sql).

## 4. Wazuh Manager

1. Thêm luật [`wazuh/local_rules.xml`](../wazuh/local_rules.xml) qua Dashboard → Server management → Rules → Custom rules.
2. Chép script tích hợp vào container Manager:
   ```bash
   M=single-node-wazuh.manager-1
   docker cp wazuh/integrations/custom-n8n.py $M:/var/ossec/integrations/
   docker exec $M chown root:wazuh /var/ossec/integrations/custom-n8n.py
   docker exec $M chmod 750 /var/ossec/integrations/custom-n8n.py
   ```
3. Thêm khối [`wazuh/manager-integration.xml`](../wazuh/manager-integration.xml) vào `wazuh-docker/single-node/config/wazuh_cluster/wazuh_manager.conf`, rồi chạy `docker compose restart wazuh.manager`.
4. Gỡ lỗi khi cảnh báo không sang n8n: thêm `integrator.debug=2` vào `/var/ossec/etc/local_internal_options.conf`, khởi động lại Manager, xem `/var/ossec/logs/integrations.log`.

## 5. WIN-01: Wazuh Agent, Sysmon, Active Response

1. Cài Wazuh Agent 4.11.2, PowerShell quyền Administrator. Phải có `-Wait`, nếu không lệnh `NET START WazuhSvc` báo service không hợp lệ:
   ```powershell
   Start-Process msiexec.exe -Wait -ArgumentList "/i wazuh-agent-4.11.2-1.msi /q WAZUH_MANAGER=192.168.2.128 WAZUH_AGENT_NAME=WIN-01"
   NET START WazuhSvc
   ```
2. Cài Sysmon với cấu hình [SwiftOnSecurity/sysmon-config](https://github.com/SwiftOnSecurity/sysmon-config):
   ```powershell
   .\Sysmon64.exe -accepteula -i sysmonconfig-export.xml
   ```
3. Thêm khối [`wazuh/agent-ossec-localfile.xml`](../wazuh/agent-ossec-localfile.xml) vào bên trong `<ossec_config>` của `C:\Program Files (x86)\ossec-agent\ossec.conf`, rồi chạy `Restart-Service WazuhSvc`.
4. Chép hai tệp trong [`active-response/`](../active-response) vào `C:\Program Files (x86)\ossec-agent\active-response\bin\`, dùng PowerShell quyền Administrator vì thư mục này cần quyền quản trị.

## 6. Cơ sở tri thức ChromaDB

| Collection | Nội dung | Cách nạp |
|---|---|---|
| `soc_playbooks` | Playbook [socfortress/Playbooks](https://github.com/socfortress/Playbooks), tài liệu Incident Response Plan, runbook nội bộ | Workflow `Insert Knowledge Base (Form)` |
| `mitre_attack` | Kỹ thuật ATT&CK Enterprise nền Windows | [`knowledge-base/ingest_mitre.py`](../knowledge-base/ingest_mitre.py) |

```bash
python3 knowledge-base/ingest_mitre.py --chroma http://localhost:8000 --ollama http://<IP_OLLAMA>:11434
python3 knowledge-base/kb_inventory.py --chroma http://localhost:8000
```

Mô hình embedding khi nạp và khi truy vấn phải giống nhau: `nomic-embed-text-v2-moe:latest`, vector 768 chiều. Mỗi tài liệu chỉ nạp một lần, nộp lại sẽ nhân đôi số đoạn. Xóa theo nguồn:

```bash
BASE=http://localhost:8000/api/v2/tenants/default_tenant/databases/default_database
curl -s -X POST $BASE/collections/<ID>/delete -H "Content-Type: application/json" \
  -d '{"where":{"source_name":"<tên tài liệu>"}}'
```

## 7. n8n

1. Mở n8n → **Import from File** lần lượt hai tệp trong [`n8n/`](../n8n).
2. Tạo các credential và chọn lại cho từng node:

   | Credential | Loại | Node sử dụng |
   |---|---|---|
   | Ollama | Ollama API, Base URL `http://<IP_OLLAMA>:11434` | Ollama Chat Model, Embeddings Ollama |
   | ChromaDB | Chroma Self-Hosted, `http://<IP_KALI>:8000` | knowledge_base, Chroma Vector Store |
   | PostgreSQL | Postgres, database `soc`, user `soc` | Ghi lại incident, Ghi quyết định, Ghi kết quả ActiveResponse |
   | Discord Bot | Discord Bot API | Các node Discord |
   | Wazuh API | HTTP Basic Auth, user `wazuh-wui` | Wazuh API: lấy token |

3. Trong node **Enrichment TI**, điền `<VIRUSTOTAL_API_KEY>`, `<SHODAN_API_KEY>`, `<CHROMA_HOST>` ở khối `CFG` đầu mã.
4. Trong các node Discord, chọn lại server và kênh.
5. Bấm **Publish**. Chưa Publish thì webhook production `/webhook/wazuh-alert` trả về 404. Mỗi lần sửa workflow phải Publish lại.

## 8. Kiểm thử

Tạo một giá trị Run vô hại trên WIN-01, sinh cảnh báo 100101:

```powershell
reg add "HKCU\Software\Microsoft\Windows\CurrentVersion\Run" /v ArTest /d "C:\Windows\System32\notepad.exe" /f
```

Xóa nhật ký Security theo Atomic Red Team T1070.001 test #1, sinh cảnh báo 100102:

```powershell
wevtutil cl Security
```

Gọi thử Active Response trực tiếp từ Kali:

```bash
TOKEN=$(curl -sk -u 'wazuh-wui:<MAT_KHAU_API>' -X POST "https://localhost:55000/security/user/authenticate?raw=true")
curl -sk -X PUT "https://localhost:55000/active-response?agents_list=001" \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"command":"!remove-runkey.cmd","arguments":["HKLM\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Run\\ArTest"]}'
```

Xem nhật ký sự cố: `docker exec -it soc-postgres psql -U soc -d soc -c "SELECT * FROM v_incidents;"`

## 9. Lỗi thường gặp

| Hiện tượng | Nguyên nhân và cách xử lý |
|---|---|
| Webhook n8n trả 404 | Workflow chưa Publish |
| Agent WIN-01 Disconnected sau khi sửa ossec.conf | Khối `<localfile>` đặt ngoài `<ossec_config>` |
| Mất collection ChromaDB khi tạo lại container | Volume gắn sai đường dẫn, phải là `/data` |
| Lỗi "Expected metadata to be a string…" khi nạp PDF | Đã xử lý trong workflow: PDF được chuyển sang văn bản thuần trước khi nạp |
| Script AR không ghi được log | Agent đang mở tệp log; script đã dùng FileShare.ReadWrite và thử lại 10 lần |
| Kali mất Internet, Tailscale offline | Restart VMware NAT Service trên máy thật; xung đột Hyper-V/WSL: `bcdedit /set hypervisorlaunchtype off` rồi khởi động lại |
| Nhiều cảnh báo cùng lúc làm chậm gấp đôi | Ollama xử lý tuần tự; khi đo, sinh từng cảnh báo một |
