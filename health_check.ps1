# health_check.ps1
# PowerShell Health Check Script for Twittes LR Sentiment API

# --- Configuration ---
$apiUrl = "http://localhost:5000/predict"
$testText = "I love this product!"
$redisContainer = "sentiment_redis_lr"
$dbContainer = "sentiment_db_lr"
$dbName = "sentiment_db"
$dbUser = "postgres"

# --- 1️⃣ Test API ---
Write-Host "1️⃣ Testing API..."
try {
    $response = Invoke-RestMethod -Uri $apiUrl -Method POST -Body (@{text=$testText} | ConvertTo-Json) -ContentType "application/json"
    Write-Host "API Response:`n$response" -ForegroundColor Green
} catch {
    Write-Host "API call failed: $_" -ForegroundColor Red
}

# --- 2️⃣ Check Redis cache ---
Write-Host "`n2️⃣ Checking Redis cache..."
Write-Host "Existing keys:"
docker exec $redisContainer redis-cli KEYS "*" | ForEach-Object { Write-Host $_ }
Write-Host "`nValue for test text:"
docker exec $redisContainer redis-cli GET "$testText" | ForEach-Object { Write-Host $_ }

# --- 3️⃣ Check PostgreSQL ---
Write-Host "`n3️⃣ Checking PostgreSQL..."
$psqlCmd = "psql -U $dbUser -d $dbName -c `"SELECT * FROM predictions ORDER BY created_at DESC LIMIT 5;`" -A -t"
docker exec -i $dbContainer sh -c $psqlCmd | ForEach-Object { Write-Host $_ }

# --- 4️⃣ List Docker Volumes ---
Write-Host "`n4️⃣ Listing Docker volumes..."
docker volume ls | ForEach-Object { Write-Host $_ }

# --- 5️⃣ Inspect PostgreSQL volume ---
Write-Host "`nInspecting PostgreSQL volume 'twittes_lr_postgres_data'..."
docker volume inspect twittes_lr_postgres_data | ConvertFrom-Json | ForEach-Object { $_.Mountpoint }

Write-Host "`n✅ Health check completed."
