#!/usr/bin/env python3
"""Leitura de documentos e nomes portáveis usados pelas ferramentas da Forge."""
import re
import unicodedata


def slugify(value):
    letters = unicodedata.normalize('NFKD', value).encode('ascii', 'ignore').decode()
    return re.sub(r'[^a-z0-9]+', '-', letters.lower()).strip('-')[:64].rstrip('-')


def split_frontmatter(text):
    import yaml

    text = text.removeprefix('\ufeff').replace('\r\n', '\n')
    match = re.match(r'^---[ \t]*\n(.*?)^---[ \t]*(?:\n|$)', text, re.S | re.M)
    if not match:
        raise ValueError('Cabeçalho ausente ou sem delimitador final.')
    try:
        data = yaml.safe_load(match[1])
    except yaml.YAMLError as exc:
        raise ValueError(f'Cabeçalho inválido: {exc}') from exc
    if not isinstance(data, dict):
        raise ValueError('O cabeçalho precisa conter campos nomeados.')
    return data, text[match.end():]


# A pasta de execuções pode conter materiais do usuário. Somente os casos
# selecionados explicitamente para distribuição acompanham as avaliações.
PUBLIC_DIRECTORIES = {"scripts", "references", "assets", "agents"}
PUBLIC_FILES = {"SKILL.md", "LICENSE", "requirements.txt", "evals/evals.json"}
PRIVATE_COMPONENTS = {"__pycache__", "node_modules", "workspace", "backups",
                      "credentials.json", "credentials", "secrets.json", "id_rsa", "id_ed25519"}
PRIVATE_SUFFIXES = {".pyc", ".pyo", ".pem", ".key", ".p12", ".skill", ".bak", ".tmp", ".swp"}


def recurso_publico(rel):
    if rel.as_posix() in PUBLIC_FILES:
        return True
    if not rel.parts or rel.parts[0] not in PUBLIC_DIRECTORIES:
        return False
    return (not any(part.startswith(".") or part.lower() in PRIVATE_COMPONENTS for part in rel.parts)
            and not rel.name.endswith("~") and rel.suffix.lower() not in PRIVATE_SUFFIXES)
