# Troubleshooting

## NAS Upload Returns 403

**Symptom**: File Browser API login returns 403 Forbidden with valid credentials.

**Root Cause**: Using `curl.exe` in PowerShell. JSON parameter escaping is broken — single quotes around JSON body don't work in PowerShell's curl alias.

**Fix**: Use `Invoke-RestMethod` instead:

```powershell
# ❌ BROKEN (curl in PowerShell)
curl.exe -X POST "http://NAS:8091/api/login" -H "Content-Type: application/json" -d '{"username":"admin","password":"pass"}'

# ✅ WORKS (Invoke-RestMethod)
$token = (Invoke-RestMethod -Uri "http://NAS:8091/api/login" -Method Post -Body '{"username":"admin","password":"pass"}' -ContentType "application/json")
```

## Upload File Corrupted (Garbage Content)

**Symptom**: Uploaded file has extra content (boundary strings, headers) mixed in.

**Root Cause**: PowerShell `Invoke-RestMethod` multipart upload writes boundary and headers into file content.

**Fix**: Use raw binary upload:

```powershell
# ❌ BROKEN (multipart)
Invoke-RestMethod -Uri $uploadUrl -Method Post -Headers @{"X-Auth"=$token} -Form @{file=Get-Item -Path $localPath}

# ✅ WORKS (raw binary)
Invoke-RestMethod -Uri $uploadUrl -Method Post -Headers @{"X-Auth"=$token} -ContentType "application/octet-stream" -InFile $localPath
```

## NAS Returns HTTP 414 (URL Too Long)

**Symptom**: Upload fails with 414 error on certain paths.

**Root Cause**: File Browser has a URL path length limit (~259 chars).

**Fix**: Keep remote paths short. Use shorter directory names.

## Windows CSV Opens with Garbled Chinese

**Symptom**: CSV with Chinese characters shows as mojibake in Excel.

**Root Cause**: File saved as UTF-8 without BOM. Windows Excel assumes ANSI encoding for CSV.

**Fix**: Use `utf-8-sig` (UTF-8 with BOM) encoding:

```python
with open("data.csv", "w", encoding="utf-8-sig") as f:
    f.write(content)
```

## Cron Job Uploads Fail Consistently

**Symptom**: Daily summary cron job fails every night.

**Root Cause**: Cron job instructions may default to using `curl` for API calls.

**Fix**: Make instructions explicit:

```
Upload to NAS (MUST use PowerShell Invoke-RestMethod, do NOT use curl):
  $token=(Invoke-RestMethod -Uri ... -Method Post -Body '...' -ContentType application/json)
  Invoke-RestMethod -Uri '...' -Method Post -Headers @{X-Auth=$token} -ContentType application/octet-stream -InFile ...
```

## SQLite Database Locked

**Symptom**: "database is locked" error.

**Root Cause**: Multiple processes writing to same SQLite file without WAL mode.

**Fix**: Enable WAL mode:

```sql
PRAGMA journal_mode=WAL;
```

This is already set in the schema files.
