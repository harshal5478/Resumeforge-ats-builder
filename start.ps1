Write-Host "Starting ResumeForge AI (FastAPI Backend + React Frontend)..." -ForegroundColor Cyan

$backend = Start-Process -FilePath "d:\Resume_project\backend\.venv\Scripts\uvicorn.exe" `
    -ArgumentList "app.main:app --reload --host 127.0.0.1 --port 8000" `
    -WorkingDirectory "d:\Resume_project\backend" `
    -PassThru

$frontend = Start-Process -FilePath "npm.cmd" `
    -ArgumentList "run dev" `
    -WorkingDirectory "d:\Resume_project\frontend" `
    -PassThru

Write-Host "Backend API running at: http://127.0.0.1:8000 (Docs: http://127.0.0.1:8000/docs)" -ForegroundColor Green
Write-Host "Frontend UI running at: http://localhost:5173" -ForegroundColor Green
Write-Host "Press Ctrl+C or close this window to stop..."

try {
    Wait-Process -Id $backend.Id, $frontend.Id
} finally {
    if (!$backend.HasExited) { Stop-Process -Id $backend.Id -Force }
    if (!$frontend.HasExited) { Stop-Process -Id $frontend.Id -Force }
}
