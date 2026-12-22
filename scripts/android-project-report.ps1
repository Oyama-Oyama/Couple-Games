# Read-only Android project environment report.
# Run from repository root: powershell -ExecutionPolicy Bypass -File .\scripts\android-project-report.ps1
$ErrorActionPreference = "Continue"
Write-Host "=== Android Project Report ==="
Write-Host "Root: $(Get-Location)"

$wrapper = "gradle/wrapper/gradle-wrapper.properties"
if (Test-Path $wrapper) {
    Write-Host "`n--- Gradle Wrapper ---"
    Select-String -Path $wrapper -Pattern "distributionUrl"
} else { Write-Host "Gradle Wrapper: not found" }

Write-Host "`n--- Gradle Runtime ---"
if (Test-Path ".\gradlew.bat") { .\gradlew.bat --version }

Write-Host "`n--- Build files ---"
Get-ChildItem -Recurse -File -Include "build.gradle","build.gradle.kts","settings.gradle","settings.gradle.kts","libs.versions.toml" |
    Where-Object { $_.FullName -notmatch "\\(build|\.gradle|\.idea)\\" } |
    ForEach-Object { Write-Host $_.FullName }

Write-Host "`n--- Manifests ---"
Get-ChildItem -Recurse -File -Filter "AndroidManifest.xml" |
    Where-Object { $_.FullName -notmatch "\\(build|\.gradle)\\" } |
    ForEach-Object { Write-Host $_.FullName }

Write-Host "`n--- Java source roots ---"
Get-ChildItem -Recurse -Directory -Filter "java" |
    Where-Object { $_.FullName -match "\\src\\(main|test|androidTest)\\java$" } |
    ForEach-Object { Write-Host $_.FullName }

Write-Host "`nNote: This script does not print local.properties, signing configs, environment variables, or secret values."
