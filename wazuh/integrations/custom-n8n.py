#!/var/ossec/framework/python/bin/python3
"""Wazuh integration: gửi cảnh báo JSON sang webhook n8n.

Wazuh Integrator gọi script với các tham số:
    argv[1]  đường dẫn tệp tạm chứa cảnh báo (JSON)
    argv[2]  api_key (không dùng)
    argv[3]  hook_url khai báo trong khối <integration>

Cài đặt trong container Wazuh Manager:
    docker cp custom-n8n.py single-node-wazuh.manager-1:/var/ossec/integrations/
    docker exec single-node-wazuh.manager-1 chown root:wazuh /var/ossec/integrations/custom-n8n.py
    docker exec single-node-wazuh.manager-1 chmod 750 /var/ossec/integrations/custom-n8n.py

Chỉ dùng thư viện chuẩn để chạy được bằng Python đi kèm Wazuh.
"""
import json
import sys
import time
import urllib.error
import urllib.request

LOG_FILE = "/var/ossec/logs/integrations.log"


def log(msg):
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(f"{time.strftime('%Y/%m/%d %H:%M:%S')} custom-n8n: {msg}\n")
    except OSError:
        pass


def main():
    if len(sys.argv) < 4:
        log("thiếu tham số, cần: <alert_file> <api_key> <hook_url>")
        sys.exit(1)

    alert_file, hook_url = sys.argv[1], sys.argv[3]
    with open(alert_file, encoding="utf-8") as f:
        alert = json.load(f)

    req = urllib.request.Request(
        hook_url,
        data=json.dumps(alert).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            log(f"rule {alert.get('rule', {}).get('id')} -> HTTP {resp.status}")
    except urllib.error.HTTPError as e:
        # 404 thường do workflow n8n chưa Publish (webhook production chưa đăng ký)
        log(f"rule {alert.get('rule', {}).get('id')} -> HTTP {e.code}")
        sys.exit(1)
    except urllib.error.URLError as e:
        log(f"không kết nối được {hook_url}: {e.reason}")
        sys.exit(1)


if __name__ == "__main__":
    main()
