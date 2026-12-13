# Runbook nội bộ RB-WIN-PERSIST-01
## Xử lý cảnh báo duy trì truy cập và xóa nhật ký trên Windows Endpoint

Mã tài liệu: RB-WIN-PERSIST-01
Phiên bản: 1.0 (tài liệu thử nghiệm cho môi trường Lab)
Đơn vị sở hữu: Nhóm SOC Lab AT19CT
Phạm vi áp dụng: Windows Endpoint đã cài Wazuh Agent
Kỹ thuật MITRE ATT&CK liên quan: T1547.001, T1070.001

---

## 1. Mục đích

Runbook này hướng dẫn SOC Analyst tiếp nhận, phân loại và xử lý hai nhóm cảnh báo trên Windows Endpoint: kẻ tấn công tạo khóa Registry Run Keys để duy trì truy cập (T1547.001) và kẻ tấn công xóa Windows Event Log để che giấu dấu vết (T1070.001). Hai hành vi này thường xuất hiện liên tiếp trong cùng một chuỗi tấn công, vì vậy khi gặp một trong hai cảnh báo, Analyst phải chủ động kiểm tra cảnh báo còn lại trên cùng máy trong khoảng 24 giờ trước đó.

## 2. Nguồn cảnh báo

| Kỹ thuật | Wazuh Rule ID | Level | Nguồn log |
|---|---|---|---|
| T1547.001 Registry Run Keys | 91844 | 12 | PowerShell / Sysmon Event ID 13 |
| T1070.001 Clear Windows Event Logs | 593 | 9 | Windows Security Event ID 1102, System Event ID 104 |

Lưu ý: Rule 593 trong ruleset mặc định chỉ gắn nhãn kỹ thuật cha T1070. Analyst cần tự xác định đây là sub-technique T1070.001 nếu Event ID là 1102 hoặc 104.

## 3. Mức độ ưu tiên và SLA

Cảnh báo T1547.001 trên máy chủ (Domain Controller, File Server) được xếp mức Critical, SLA phản hồi 15 phút. Trên máy trạm người dùng xếp mức High, SLA phản hồi 30 phút.

Cảnh báo T1070.001 luôn xếp mức Critical bất kể loại máy, vì việc xóa nhật ký gần như không có lý do hợp lệ ngoài quy trình bảo trì đã được phê duyệt trước.

Nếu cả hai cảnh báo xuất hiện trên cùng một máy trong vòng 24 giờ, Analyst phải leo thang ngay lên Trưởng ca SOC qua kênh Discord #soc-escalation, không chờ hết SLA.

## 4. Quy trình xử lý T1547.001 (Registry Run Keys)

### 4.1 Phân loại (Triage)

Analyst kiểm tra giá trị Registry vừa được tạo hoặc sửa tại các vị trí sau:

- HKCU\Software\Microsoft\Windows\CurrentVersion\Run
- HKCU\Software\Microsoft\Windows\CurrentVersion\RunOnce
- HKLM\Software\Microsoft\Windows\CurrentVersion\Run
- HKLM\Software\Microsoft\Windows\CurrentVersion\RunOnce

Các dấu hiệu nghi ngờ cao: đường dẫn thực thi nằm trong thư mục Temp, AppData hoặc ProgramData; tên giá trị giả mạo tên phần mềm hợp lệ (ví dụ "WindowsUpdate", "OneDriveSync") nhưng trỏ tới file không có chữ ký số; lệnh chứa powershell -enc, mshta, rundll32 hoặc regsvr32.

### 4.2 Làm giàu thông tin (Enrichment)

Tính SHA256 của file mà khóa Run trỏ tới, tra cứu trên VirusTotal. Nếu từ 3 engine trở lên đánh giá độc hại thì coi là True Positive. Nếu file không có trên VirusTotal, kiểm tra chữ ký số và thời điểm tạo file so với thời điểm cảnh báo.

### 4.3 Ngăn chặn và loại bỏ

Chỉ thực hiện sau khi Trưởng ca SOC phê duyệt trên Discord:

1. Xuất bản sao khóa Registry làm bằng chứng bằng lệnh reg export.
2. Xóa giá trị Run độc hại bằng lệnh reg delete.
3. Dừng tiến trình liên quan nếu đang chạy.
4. Cách ly file thực thi vào thư mục quarantine, không xóa trực tiếp.
5. Nếu Mức độ Critical, cô lập máy khỏi mạng qua Wazuh Active Response.

## 5. Quy trình xử lý T1070.001 (Xóa Event Log)

### 5.1 Phân loại

Xác định tài khoản thực hiện thao tác xóa (trường SubjectUserName trong Event 1102). Nếu tài khoản thuộc nhóm quản trị và có phiếu bảo trì đã phê duyệt trong hệ thống quản lý thay đổi thì đánh dấu False Positive. Mọi trường hợp còn lại coi là True Positive.

### 5.2 Điều tra bổ sung

Vì nhật ký trên máy đã bị xóa, Analyst phải dựa vào bản sao log đã được Wazuh Agent gửi về Wazuh Manager trước thời điểm xóa. Tìm kiếm trên Wazuh Dashboard các sự kiện của cùng máy trong 24 giờ trước, đặc biệt là rule 91844 và các lần đăng nhập thất bại (Event ID 4625).

### 5.3 Ngăn chặn

1. Vô hiệu hóa tạm thời tài khoản đã thực hiện thao tác xóa.
2. Cô lập máy khỏi mạng.
3. Leo thang lên Trưởng ca SOC, mở hồ sơ sự cố mức Critical.

## 6. Tiêu chí đóng sự cố

Sự cố chỉ được đóng khi đáp ứng đủ ba điều kiện: đã loại bỏ toàn bộ khóa Run độc hại và file liên quan; đã xác định được tài khoản và nguồn gốc ban đầu của kẻ tấn công; Trưởng ca SOC xác nhận đóng trên Discord. Hồ sơ sự cố phải lưu tối thiểu 90 ngày.

## 7. Liên hệ

- Trưởng ca SOC: kênh Discord #soc-escalation
- Quản trị hệ thống Windows: kênh Discord #win-admin
- Thời gian trực: 24/7, đổi ca lúc 07:00 và 19:00
