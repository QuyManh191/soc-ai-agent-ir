# Runbook nội bộ

Đặt tệp `RB-WIN-PERSIST-01_Runbook_noi_bo.md` vào thư mục này.

Đây là runbook giả lập cho hai kỹ thuật T1547.001 và T1070.001, chứa các quy định riêng không có trong playbook công khai, dùng để kiểm thử khả năng truy xuất và hallucination của Agent:

- Thời hạn xử lý T1547.001: 15 phút với Domain Controller, 30 phút với máy trạm.
- Cảnh báo xóa nhật ký sự kiện luôn ở mức Critical.
- Cả hai cảnh báo trên cùng máy trong 24 giờ: leo thang ngay qua Discord #soc-escalation.
- Từ 3 engine VirusTotal trở lên đánh giá độc hại: True Positive.
- Lưu hồ sơ sự cố tối thiểu 90 ngày; đổi ca lúc 07:00 và 19:00.

Runbook được nạp vào collection `soc_playbooks` qua workflow `Insert Knowledge Base (Form)`, danh mục "Runbook nội bộ".
