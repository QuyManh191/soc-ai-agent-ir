# Kết quả thực nghiệm

Số liệu lấy từ nhật ký Executions của n8n và bảng `incidents` trong PostgreSQL. Mô hình `llama3.1:8b` chạy trên Ollama, máy thật Windows.

Thời gian AI Agent được tính từ lúc bắt đầu lần gọi mô hình đầu tiên đến lúc node `Soạn tin Discord` bắt đầu, vì n8n chạy node Agent hai lượt và chỉ hiển thị thời gian lượt cuối.

## Thực nghiệm 1: T1547.001, sửa khóa Registry Run, có phê duyệt và Active Response

Đơn vị: giây.

| Lần | Bắt đầu | Phân tích của máy | Trong đó AI Agent | Chờ phê duyệt | Thực thi sau phê duyệt | Tổng (MTTR) |
|---|---|---|---|---|---|---|
| 1 | 02:36:36 | 194,1 | 193,5 | 5,0 | 1,7 | 200,8 |
| 2 | 05:11:18 | 211,9 | 205,6 | 6,7 | 5,3 | 223,9 |
| 3 | 05:15:14 | 196,3 | 195,9 | 3,8 | 1,6 | 201,8 |
| 4 | 05:18:42 | 189,9 | 189,6 | 5,9 | 1,5 | 197,3 |
| TB ± SD | | 198,0 ± 9,6 | 196,1 ± 6,8 | 5,4 ± 1,2 | 2,5 ± 1,8 | 205,9 ± 12,1 |

- Lần 2 chậm do mô hình phải nạp lại sau khoảng 80 phút không hoạt động, vượt thời gian keep-alive 30 phút.
- Số token mỗi lần khoảng 7.100.
- Lần 1 chi tiết: Webhook 1 ms, chuẩn hóa 55 ms, làm giàu 341 ms, gọi mô hình lần 1 27,8 s, knowledge_base 6,9 s, gọi mô hình lần 2 158,7 s.

## Thực nghiệm 2: T1070.001, xóa nhật ký Security, chỉ thông báo

| Bước | Thời gian |
|---|---|
| Webhook | 24 ms |
| Chuẩn hóa alert | 517 ms |
| Làm giàu thông tin | 981 ms |
| Gọi mô hình lần 1, khoảng 1.526 token | 38,4 s |
| knowledge_base, trong đó embedding 5,2 s | 5,6 s |
| Gọi mô hình lần 2, khoảng 4.544 token | 136,6 s |
| Soạn tin, phân nhánh, gửi Discord, ghi CSDL | 355 + 3 + 726 + 345 ms |
| Từ tiếp nhận đến khi gửi Discord | 184,7 s |

Quyết định ghi trong CSDL: `notify_only`.

## Kiểm thử hallucination

| Chỉ số | Kết quả |
|---|---|
| Câu có đáp án được trả lời đúng | 6/6 |
| Câu có đáp án có dẫn nguồn | 4/6 |
| Câu đối chứng được từ chối | 1/1 |
| Câu chứa thông tin không có trong tài liệu | 0/7 |
| Lỗi do truy xuất / do mô hình | 0 / 0 |

Câu từ chối của Agent là "Không có thông tin", chưa khớp nguyên văn câu cố định quy định trong System Prompt.
