#!/usr/bin/env bash
set -u; U=${1:?url}; L=${WY_LOOT:-${WY_T:-/tmp/delen}/loot}; mkdir -p "$L"
for E in /.gitlab-ci.yml /Jenkinsfile /.github/workflows/main.yml /azure-pipelines.yml /bitbucket-pipelines.yml /.circleci/config.yml /.travis.yml /Dockerfile /docker-compose.yml; do
  B=$(curl -sk -m 15 "${U%/}$E" 2>/dev/null)
  if grep -qiE 'stages:|pipeline|jobs:|^FROM |services:|script:' <<<"$B"; then
    echo "CI $E"; echo "$B" > "$L/ci-$(date +%H%M%S).txt"
  else echo "-    $E"; fi
done
