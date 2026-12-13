# remove-runkey.ps1 - Wazuh Active Response tùy chỉnh: xóa một giá trị trong khóa Registry Run/RunOnce.
#
# Vị trí trên Endpoint (chép bằng PowerShell chạy quyền Administrator):
#   C:\Program Files (x86)\ossec-agent\active-response\bin\remove-runkey.ps1
#   C:\Program Files (x86)\ossec-agent\active-response\bin\remove-runkey.cmd   (wrapper)
#
# Được kích hoạt qua Wazuh API:
#   PUT /active-response?agents_list=<id>
#   {"command": "!remove-runkey.cmd", "arguments": ["<đường dẫn đầy đủ tới giá trị Registry>"]}
#
# Wazuh Agent truyền một dòng JSON qua STDIN; tham số nằm ở parameters.extra_args[0].
# Kết quả ghi vào active-responses.log để Wazuh sinh cảnh báo xác minh:
#   SUCCESS  -> luật 100110      FAILED / REJECTED -> luật 100111

$ErrorActionPreference = 'Stop'
$LogFile = Join-Path (Split-Path $PSScriptRoot -Parent) 'active-responses.log'

function Write-ArLog([string]$Status, [string]$Detail) {
    $line = '{0} remove-runkey: {1} {2}' -f (Get-Date -Format 'yyyy/MM/dd HH:mm:ss'), $Status, $Detail
    $bytes = [Text.Encoding]::UTF8.GetBytes($line + [Environment]::NewLine)
    # Agent đang mở tệp log để đọc, nên Add-Content báo lỗi; mở với FileShare.ReadWrite và thử lại.
    for ($i = 0; $i -lt 10; $i++) {
        try {
            $fs = [IO.File]::Open($LogFile, 'Append', 'Write', 'ReadWrite')
            try { $fs.Write($bytes, 0, $bytes.Length) } finally { $fs.Close() }
            return
        } catch { Start-Sleep -Milliseconds 200 }
    }
}

# Allowlist: chỉ chấp nhận một giá trị nằm ngay dưới khóa Run hoặc RunOnce.
# Active Response chạy bằng tài khoản SYSTEM, nên khóa của người dùng phải ở dạng HKU\<SID>, không dùng HKCU.
$Allow = '^(HKU\\[^\\]+|HKLM)\\SOFTWARE\\(WOW6432Node\\)?Microsoft\\Windows\\CurrentVersion\\(Run|RunOnce)\\[^\\]+$'

try {
    $raw = [Console]::In.ReadLine()
    $msg = $raw | ConvertFrom-Json
    $target = [string]$msg.parameters.extra_args[0]
} catch {
    Write-ArLog 'FAILED' 'invalid input from Wazuh agent'
    exit 1
}

if ([string]::IsNullOrWhiteSpace($target) -or $target -notmatch $Allow) {
    Write-ArLog 'REJECTED' ("{0} (outside allowlist)" -f $target)
    exit 1
}

$idx     = $target.LastIndexOf('\')
$keyPath = $target.Substring(0, $idx)
$name    = $target.Substring($idx + 1)
$psPath  = 'Registry::' + ($keyPath -replace '^HKU\\', 'HKEY_USERS\' -replace '^HKLM\\', 'HKEY_LOCAL_MACHINE\')

try {
    $old = (Get-ItemProperty -LiteralPath $psPath -Name $name -ErrorAction Stop).$name
} catch {
    Write-ArLog 'FAILED' ("{0} (value not found)" -f $target)
    exit 1
}

try {
    Remove-ItemProperty -LiteralPath $psPath -Name $name -ErrorAction Stop
} catch {
    Write-ArLog 'FAILED' ("{0} (delete error: {1})" -f $target, $_.Exception.Message)
    exit 1
}

# Tự xác minh: đọc lại để chắc chắn giá trị đã biến mất.
$still = Get-ItemProperty -LiteralPath $psPath -Name $name -ErrorAction SilentlyContinue
if ($null -ne $still) {
    Write-ArLog 'FAILED' ("{0} (value still present after delete)" -f $target)
    exit 1
}

Write-ArLog 'SUCCESS' ("{0} old_data=""{1}""" -f $target, $old)
exit 0
