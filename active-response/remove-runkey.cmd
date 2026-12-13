@echo off
:: Wrapper để Wazuh Agent gọi script PowerShell cùng thư mục; STDIN (JSON của Wazuh) được chuyển tiếp nguyên vẹn.
powershell.exe -NoProfile -NonInteractive -ExecutionPolicy Bypass -File "%~dp0remove-runkey.ps1"
