#!/usr/bin/env bash
# Read-only Android project environment report.
# Run from repository root: bash scripts/android-project-report.sh
set +e
echo "=== Android Project Report ==="
echo "Root: $(pwd)"

if [ -f gradle/wrapper/gradle-wrapper.properties ]; then
  echo
  echo "--- Gradle Wrapper ---"
  grep -E '^distributionUrl=' gradle/wrapper/gradle-wrapper.properties
else
  echo "Gradle Wrapper: not found"
fi

echo
echo "--- Gradle Runtime ---"
if [ -x ./gradlew ]; then
  ./gradlew --version
elif [ -f ./gradlew ]; then
  bash ./gradlew --version
fi

echo
echo "--- Build files ---"
find . -type f \( -name 'build.gradle' -o -name 'build.gradle.kts' -o -name 'settings.gradle' -o -name 'settings.gradle.kts' -o -name 'libs.versions.toml' \) \
  -not -path '*/build/*' -not -path '*/.gradle/*' -print

echo
echo "--- Manifests ---"
find . -type f -name AndroidManifest.xml -not -path '*/build/*' -not -path '*/.gradle/*' -print

echo
echo "--- Java source roots ---"
find . -type d \( -path '*/src/main/java' -o -path '*/src/test/java' -o -path '*/src/androidTest/java' \) -print

echo
echo "Note: This script does not print local.properties, signing configs, environment variables, or secret values."
