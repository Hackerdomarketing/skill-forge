import os
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from forge_init import criar_habilidade, normalizar_nome
from forge_package import empacotar_habilidade
from forge_validate import validar_habilidade
from forge_inventory import escanear_pasta, render_tabela_scripts, substituir_bloco

class Distribution(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.skill = self.base / 'filha'
        self.skill.mkdir()
        self.manual = self.skill / 'SKILL.md'
        self.good = "---\nname: filha\ndescription: Usar quando precisar revisar o resultado desta operação com evidência.\nmetadata:\n  author: Rafa Marks\n  created: '2026-11-26'\nargument-hint: arquivo\n---\n# Filha\nConfira o resultado.\n"
        self.manual.write_text(self.good)

    def test_windows_and_claude_fields(self):
        self.manual.write_bytes(self.good.replace('\n','\r\n').encode('utf-8-sig'))
        self.assertTrue(validar_habilidade(self.skill)[0])

    def test_draft_and_unsigned(self):
        for text in [self.good + '[TODO: escrever]', self.good.replace('author: Rafa Marks','author: ""'), self.good.replace('Confira o resultado.', '').replace('# Filha','')]:
            with self.subTest(text=text):
                self.manual.write_text(text)
                self.assertFalse(validar_habilidade(self.skill)[0])

    def test_package_contents_and_atomic_failure(self):
        for name in ['workspace/results.json','assets/dados.csv','assets/.env.local','scripts/credentials.json','.claude/x','assets/temp.skill','references/key.pem']:
            p = self.skill / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text('data')
        dest = empacotar_habilidade(self.skill, self.skill)
        self.assertIsNotNone(dest)
        with zipfile.ZipFile(dest) as z:
            self.assertEqual(set(z.namelist()), {'filha/SKILL.md','filha/assets/dados.csv'})
        data = dest.read_bytes()
        with patch.object(zipfile.ZipFile, 'write', side_effect=OSError('simulated')):
            self.assertIsNone(empacotar_habilidade(self.skill, self.skill))
        self.assertEqual(data,dest.read_bytes())

    def test_draft_and_portable_inventory(self):
        self.assertEqual(normalizar_nome('Ação e Análise'),'acao-e-analise')
        draft = criar_habilidade('teste', self.base, author='Rafa Marks')
        self.assertIn('Rafa Marks',(draft/'SKILL.md').read_text())
        self.assertFalse(validar_habilidade(draft)[0])
        script = draft/'scripts'/'com espaço.py'
        script.write_text('"""Gera resultado."""')
        table = render_tabela_scripts(escanear_pasta(script.parent,'python3 {path}'))
        self.assertNotIn(str(self.base),table)
        self.assertIn('com espaço.py',table)
        self.assertIn(r'\g<1>',substituir_bloco('<!-- INVENTORY-A-START --><!-- INVENTORY-A-END -->','A',r'\g<1>')[0])
