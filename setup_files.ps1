# setup_files.ps1 - Creates all project files

# Create directories if they don't exist
$dirs = @("data_pipeline", "agents", "backend", "dashboard", "models", "data", "config")
foreach ($dir in $dirs) {
    if (!(Test-Path $dir)) {
        New-Item -ItemType Directory -Path $dir -Force
    }
}

# Create empty placeholder files
$files = @(
    "agents\__init__.py",
    "backend\__init__.py",
    "data_pipeline\__init__.py",
    "config\config.py",
    "requirements.txt"
)

foreach ($file in $files) {
    New-Item -ItemType File -Path $file -Force
}

Write-Host "✅ Directory structure created!" -ForegroundColor Green
Write-Host "Now create the actual Python files using the code provided" -ForegroundColor Yellow