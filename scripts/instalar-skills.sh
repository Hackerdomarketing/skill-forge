#!/bin/bash
# Atalho para quem já usa o comando de instalação em Bash.
set -eu
exec python3 -B "$(dirname "$0")/instalar_skills.py" "$@"
