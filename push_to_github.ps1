# ============================================================
# SETUP GITHUB - Life Admin Agent (Agentware 2026)
# Jalankan script ini di PowerShell setelah:
# 1. Buat repo baru di https://github.com/new
#    - Nama repo: life-admin-agent
#    - Visibility: Public (WAJIB untuk hackathon)
#    - JANGAN centang "Add README" (biarkan kosong)
# 2. Ganti YOUR_GITHUB_USERNAME di baris di bawah
# ============================================================

$GITHUB_USERNAME = "YOUR_GITHUB_USERNAME"   # <-- GANTI INI
$REPO_NAME = "life-admin-agent"

Set-Location "C:\Users\HP\.gemini\antigravity\scratch\life-admin-agent"

Write-Host "🔗 Menghubungkan ke GitHub..." -ForegroundColor Cyan
git remote add origin "https://github.com/$GITHUB_USERNAME/$REPO_NAME.git"
git branch -M main
git push -u origin main

Write-Host ""
Write-Host "✅ BERHASIL! Repo lu ada di:" -ForegroundColor Green
Write-Host "   https://github.com/$GITHUB_USERNAME/$REPO_NAME" -ForegroundColor Yellow
Write-Host ""
Write-Host "📋 Langkah selanjutnya:" -ForegroundColor Cyan
Write-Host "   1. Jalankan: python agent.py (sambil direcord)"
Write-Host "   2. Upload video ke YouTube (Unlisted)"
Write-Host "   3. Submit di: https://agentwarehack.com"
