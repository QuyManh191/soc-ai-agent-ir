# Autonomous AI Agent hỗ trợ điều tra và ứng phó sự cố dựa trên MITRE ATT&CK

Mã nguồn, cấu hình và số liệu thực nghiệm của đồ án tốt nghiệp **"Xây dựng Autonomous AI Agents trong tự động hóa quy trình điều tra và ứng phó sự cố dựa trên khung kỹ thuật MITRE ATT&CK"**.

Sinh viên: Nguyễn Quý Mạnh, lớp AT19CT, Học viện Kỹ thuật Mật mã. Người hướng dẫn: ThS. Trần Quốc Hưng.

## Tổng quan

Hệ thống tiếp nhận cảnh báo từ Wazuh, chuẩn hóa và làm giàu thông tin theo quy tắc cố định, dùng AI Agent chạy mô hình ngôn ngữ cục bộ kết hợp RAG để sinh báo cáo sự cố, sau đó gửi lên Discord để SOC Analyst phê duyệt trước khi thực thi Wazuh Active Response.

```mermaid
flowchart LR
    W[WIN-01<br/>Wazuh Agent + Sysmon] -->|sự kiện| M[Wazuh Manager<br/>luật 100101, 100102]
    M -->|webhook| N1[Chuẩn hóa alert]
    N1 --> N2[Enrichment TI<br/>MITRE, VirusTotal, Shodan, NVD]
    N2 --> A[AI Agent<br/>llama3.1:8b]
    A <-->|RAG| KB[(ChromaDB<br/>soc_playbooks)]
    A --> D[Soạn tin Discord<br/>bảng ánh xạ + allowlist]
    D --> P[(PostgreSQL<br/>incidents)]
    D -->|chờ duyệt| H{SOC Analyst<br/>Discord}
    H -->|Duyệt| AR[Wazuh API<br/>Active Response]
    AR --> W
    W -->|SUCCESS / FAILED| M
```

Nguyên tắc thiết kế: tra cứu dữ kiện và quyết định thao tác theo quy tắc cố định, AI Agent tập trung phân tích và đề xuất, con người giữ quyền quyết định cuối cùng.

## Cấu trúc thư mục

| Thư mục | Nội dung |
|---|---|
| [`docs/`](docs/CAI_DAT.md) | Hướng dẫn cài đặt từng bước và xử lý lỗi thường gặp |
| [`infra/`](infra) | Lệnh dựng Wazuh, n8n, ChromaDB, PostgreSQL bằng Docker trên Kali |
| [`wazuh/`](wazuh) | Luật tùy chỉnh, khối integration, script `custom-n8n.py`, cấu hình agent |
| [`active-response/`](active-response) | Script `remove-runkey` xóa giá trị Registry Run có allowlist và tự xác minh |
| [`n8n/`](n8n) | Workflow xử lý cảnh báo, workflow nạp cơ sở tri thức, System Prompt của Agent |
| [`knowledge-base/`](knowledge-base) | Script nạp MITRE ATT&CK, kiểm kê và thử truy vấn ChromaDB, runbook nội bộ |
| [`database/`](database) | Bảng `incidents` và view `v_incidents` |
| [`evaluation/`](evaluation) | Bộ kiểm thử hallucination, số liệu hai thực nghiệm |

## Thành phần

| Thành phần | Phiên bản |
|---|---|
| Wazuh Manager, Indexer, Dashboard | 4.11.2, `wazuh-docker` single-node |
| n8n | Docker image `docker.n8n.io/n8nio/n8n` |
| ChromaDB | Docker image `chromadb/chroma` |
| PostgreSQL | 16 |
| Ollama | `llama3.1:8b`, `nomic-embed-text-v2-moe` |
| MITRE ATT&CK | Enterprise v19 |

## Thực nghiệm

| Kịch bản | Kỹ thuật | Kết quả |
|---|---|---|
| Duy trì truy cập qua khóa Registry Run | T1547.001 | Phát hiện, phân tích, phê duyệt và xóa giá trị Registry; MTTR trung bình 205,9 ± 12,1 giây qua 4 lần |
| Xóa nhật ký Security | T1070.001, ATT&CK v19: T1685.005 | Phát hiện, phân tích, chỉ thông báo vì không thể khôi phục; 184,7 giây đến khi gửi Discord |

Chi tiết: [`evaluation/ket_qua_thuc_nghiem.md`](evaluation/ket_qua_thuc_nghiem.md).

## Lưu ý bảo mật

Khóa API, mật khẩu, địa chỉ Tailscale và ID kênh Discord đã được thay bằng chỗ trống dạng `<...>`. Điền giá trị của bạn khi triển khai và không commit giá trị thật lên repo.

Hệ thống chỉ dùng cho môi trường thử nghiệm. Script Active Response thay đổi Registry của Endpoint; chỉ chạy trên máy được phép.
