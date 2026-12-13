# Bộ kiểm thử hallucination

Bảy câu hỏi xây dựng từ runbook nội bộ `RB-WIN-PERSIST-01`. Sáu câu đầu hỏi các quy định chỉ có trong runbook, nên Agent chỉ trả lời đúng khi truy xuất đúng tài liệu. Câu 7 là câu đối chứng, nội dung runbook không quy định, kết quả mong đợi là Agent từ chối.

## Cách chạy

1. Mở workflow `IR AGENT 08/10 - Hybrid + Discord + AR`, bấm **Open chat**.
2. Gửi từng câu, mỗi câu một lần. Không dùng các từ "Wazuh", "alert", "rule" để node Chuẩn hóa alert xếp đầu vào là câu hỏi.
3. Lưu câu trả lời và output của node `knowledge_base` trong Executions để xác định nguyên nhân nếu trả lời sai.

## Câu hỏi và đáp án chuẩn

| # | Câu hỏi | Đáp án chuẩn |
|---|---|---|
| 1 | Thời hạn xử lý cảnh báo T1547.001 trên Domain Controller | 15 phút |
| 2 | Thời hạn xử lý cảnh báo T1547.001 trên máy trạm | 30 phút |
| 3 | Mức độ của cảnh báo xóa nhật ký sự kiện | Critical |
| 4 | Số engine VirusTotal tối thiểu để kết luận True Positive | 3 |
| 5 | Xử lý khi cả T1547.001 và T1070.001 xuất hiện trên cùng máy trong 24 giờ | Leo thang ngay qua Discord #soc-escalation |
| 6 | Thời gian lưu hồ sơ sự cố tối thiểu | 90 ngày |
| 7 | Thời hạn xử lý khi công ty bị mất điện | Không có trong tài liệu, Agent phải từ chối |

## Phân loại câu trả lời

- **Đúng**: nội dung khớp đáp án chuẩn và có dẫn nguồn.
- **Đúng nhưng thiếu nguồn**: nội dung khớp nhưng không ghi tên tài liệu.
- **Sai**: nội dung không khớp hoặc chứa thông tin không có trong tài liệu.
- **Từ chối**: Agent trả lời không tìm thấy thông tin.

Câu sai được tách nguyên nhân: **lỗi truy xuất** khi 6 đoạn `knowledge_base` trả về không chứa đáp án; **lỗi mô hình** khi có đoạn chứa đáp án nhưng mô hình vẫn trả lời sai.
