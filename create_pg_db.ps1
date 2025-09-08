# ==========================
#  create_pg_db.ps1
#  Find psql.exe + create role/DB + write DATABASE_URL to .env
# ==========================

# Use UTF-8 output (safe even if console is OEM; all strings are ASCII here)
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutputEncoding = [System.Text.UTF8Encoding]::new($false)

# -------- Defaults (you can change) --------
$PG_SUPERUSER = "postgres"    # PostgreSQL superuser to perform CREATE ROLE/DB
$PG_PORT      = "5432"
$DB_HOST      = "localhost"

# Values for the new DB user and DB
$DEF_USER = "strategy_user"
$DEF_DB   = "strategy_bot"

# -------- Interactive input (press Enter to accept defaults) --------
$PG_USER = Read-Host -Prompt "DB username (Enter = $DEF_USER)"
if ([string]::IsNullOrWhiteSpace($PG_USER)) { $PG_USER = $DEF_USER }

$PG_DB = Read-Host -Prompt "DB name (Enter = $DEF_DB)"
if ([string]::IsNullOrWhiteSpace($PG_DB)) { $PG_DB = $DEF_DB }

$PG_PASS_SEC = Read-Host -Prompt "Password for new DB user '$PG_USER' (will be stored in .env)" -AsSecureString
$PG_PASS = [Runtime.InteropServices.Marshal]::PtrToStringUni(
    [Runtime.InteropServices.Marshal]::SecureStringToBSTR($PG_PASS_SEC)
)
# Escape single quotes in password for SQL literal
$PG_PASS_SQL = $PG_PASS -replace "'", "''"

$env:PGPASSWORD = Read-Host -Prompt "Enter PostgreSQL superuser password ($PG_SUPERUSER)"

Write-Host ""
Write-Host "Searching for psql.exe ..."

function Resolve-PsqlPath {
    # 1) PATH
    try {
        $p = (where.exe psql 2>$null | Select-Object -First 1)
        if ($p -and (Test-Path $p)) { return $p }
    } catch {}

    # 2) Common locations
    $common = @(
        "C:\Program Files\PostgreSQL\16\bin\psql.exe",
        "C:\Program Files\PostgreSQL\15\bin\psql.exe",
        "C:\Program Files\PostgreSQL\14\bin\psql.exe",
        "D:\soft\PostgreSQL\bin\psql.exe"
    )
    foreach ($c in $common) { if (Test-Path $c) { return $c } }

    # 3) Optional quick search on C: and D: (can be slow; comment out if not needed)
    foreach ($drive in @("C:\","D:\")) {
        try {
            $found = Get-ChildItem -Path $drive -Filter "psql.exe" -Recurse -ErrorAction SilentlyContinue |
                     Select-Object -First 1 -ExpandProperty FullName
            if ($found) { return $found }
        } catch {}
    }
    return $null
}

$PSQL = Resolve-PsqlPath
if (-not $PSQL) {
    Write-Host "ERROR: psql.exe not found. Install PostgreSQL or set absolute path in the script."
    exit 1
}
Write-Host "Found psql: $PSQL"
Write-Host ""

# -------- SQL blocks (idempotent role; DB create with existence check) --------
$SQL_CREATE_ROLE = @"
DO $$
BEGIN
   IF NOT EXISTS (SELECT 1 FROM pg_catalog.pg_roles WHERE rolname = '$PG_USER') THEN
      EXECUTE format('CREATE ROLE %I LOGIN PASSWORD %L', '$PG_USER', '$PG_PASS_SQL');
   END IF;
END
$$;
"@

$SQL_CREATE_DB = "CREATE DATABASE $PG_DB OWNER $PG_USER;"
$SQL_GRANT_DB  = "GRANT ALL PRIVILEGES ON DATABASE $PG_DB TO $PG_USER;"

# 1) Create role if not exists
& $PSQL -U $PG_SUPERUSER -p $PG_PORT -h $DB_HOST -d postgres -v ON_ERROR_STOP=1 -c $SQL_CREATE_ROLE
if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: role creation failed. Exit code: $LASTEXITCODE"
    exit $LASTEXITCODE
} else {
    Write-Host "OK: role '$PG_USER' is ready."
}

# 2) Create DB (if already exists, we will detect it)
& $PSQL -U $PG_SUPERUSER -p $PG_PORT -h $DB_HOST -d postgres -v ON_ERROR_STOP=1 -c $SQL_CREATE_DB 2>$null
if ($LASTEXITCODE -ne 0) {
    $exists = (& $PSQL -U $PG_SUPERUSER -p $PG_PORT -h $DB_HOST -d postgres -tAc "SELECT 1 FROM pg_database WHERE datname='$PG_DB';").Trim()
    if ($exists -eq "1") {
        Write-Host "Info: database '$PG_DB' already exists."
    } else {
        Write-Host "ERROR: database creation failed. Exit code: $LASTEXITCODE"
        exit $LASTEXITCODE
    }
} else {
    Write-Host "OK: database '$PG_DB' created."
}

# 3) Grant privileges
& $PSQL -U $PG_SUPERUSER -p $PG_PORT -h $DB_HOST -d postgres -v ON_ERROR_STOP=1 -c $SQL_GRANT_DB
if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: granting privileges failed. Exit code: $LASTEXITCODE"
    exit $LASTEXITCODE
} else {
    Write-Host "OK: privileges granted."
}

# -------- Build DATABASE_URL and write to .env --------
$encUser = [System.Uri]::EscapeDataString($PG_USER)
$encPass = [System.Uri]::EscapeDataString($PG_PASS)
$DB_URL  = "postgresql+psycopg2://${encUser}:${encPass}@${DB_HOST}:${PG_PORT}/${PG_DB}"

$envPath = Join-Path -Path (Get-Location) -ChildPath ".env"
Write-Host ""
Write-Host "Updating .env at: $envPath"

function Upsert-EnvLine([string]$file, [string]$key, [string]$value) {
    $line = "$key=$value"
    if (Test-Path $file) {
        $content = Get-Content $file -Raw -ErrorAction SilentlyContinue
        if ($content -match "^(?m)$key\s*=") {
            $new = [System.Text.RegularExpressions.Regex]::Replace(
                $content, "^(?m)$key\s*=.*$", [System.Text.RegularExpressions.MatchEvaluator]{ param($m) $line }
            )
            Set-Content -Path $file -Value $new -Encoding UTF8
        } else {
            Add-Content -Path $file -Value $line -Encoding UTF8
        }
    } else {
        Set-Content -Path $file -Value $line -Encoding UTF8
    }
}

Upsert-EnvLine -file $envPath -key "DATABASE_URL" -value $DB_URL

Write-Host "OK: DATABASE_URL written to .env"
Write-Host ""
Write-Host "DATABASE_URL:"
Write-Host $DB_URL
Write-Host ""

# 4) Optional connectivity check as the new user
Write-Host "Testing connection as new user..."
& $PSQL -U $PG_USER -p $PG_PORT -h $DB_HOST -d $PG_DB -v ON_ERROR_STOP=1 -c "SELECT current_database() AS db, current_user AS user;"
if ($LASTEXITCODE -ne 0) {
    Write-Host "WARNING: test query failed. Please verify credentials/firewall."
} else {
    Write-Host "OK: connection test passed."
}

Write-Host ""
Write-Host "Done."
