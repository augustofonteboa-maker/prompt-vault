#!/usr/bin/env python3
"""Publica uma imagem nova + o prompt dela no PROMPT VAULT (GitHub Pages).

Uso:
  python3 publicar.py --imagem /caminho/foto.png --titulo "Retrato no Deserto" \
      --categoria "Cinematográfico" --descricao "Frase curta" --prompt-file prompt.txt
  (ou --prompt "texto do prompt")

Copia a imagem para imagens/, adiciona o registro no topo de prompts.json,
faz commit e push. O site atualiza sozinho cerca de 1 minuto depois.
"""
import argparse, json, re, shutil, subprocess, sys, time, unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CATEGORIAS = ['Retratos profissionais', 'Fotografia editorial', 'Streetwear',
              'Preto e branco', 'Lifestyle', 'Cinematográfico', 'Criativos']


def slug(txt):
    t = unicodedata.normalize('NFKD', txt).encode('ascii', 'ignore').decode()
    return re.sub(r'[^a-z0-9]+', '-', t.lower()).strip('-')[:60] or 'imagem'


def git(*args):
    subprocess.run(['git', '-C', str(ROOT), *args], check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--imagem', required=True)
    ap.add_argument('--titulo', required=True)
    ap.add_argument('--categoria', default='Criativos', choices=CATEGORIAS)
    ap.add_argument('--descricao', default='')
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument('--prompt')
    g.add_argument('--prompt-file')
    ap.add_argument('--sem-push', action='store_true', help='só grava localmente')
    a = ap.parse_args()

    src = Path(a.imagem).expanduser()
    if not src.is_file():
        sys.exit(f'Imagem não encontrada: {src}')
    prompt = a.prompt if a.prompt is not None else Path(a.prompt_file).expanduser().read_text(encoding='utf-8')
    prompt = prompt.strip()
    if not prompt:
        sys.exit('Prompt vazio.')

    stamp = time.strftime('%Y-%m-%d')
    base = f'{stamp}-{slug(a.titulo)}'
    dest = ROOT / 'imagens' / f'{base}{src.suffix.lower()}'
    n = 2
    while dest.exists():
        dest = ROOT / 'imagens' / f'{base}-{n}{src.suffix.lower()}'
        n += 1
    dest.parent.mkdir(exist_ok=True)
    shutil.copy2(src, dest)

    data_file = ROOT / 'prompts.json'
    items = json.loads(data_file.read_text(encoding='utf-8')) if data_file.exists() else []
    now = int(time.time() * 1000)
    items.insert(0, {
        'id': f'pub-{dest.stem}',
        'title': a.titulo,
        'category': a.categoria,
        'description': a.descricao,
        'image': f'imagens/{dest.name}',
        'prompt': prompt,
        'favorite': False,
        'createdAt': now,
    })
    data_file.write_text(json.dumps(items, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(f'Adicionado: {a.titulo} -> imagens/{dest.name}')

    if a.sem_push:
        return
    git('add', 'prompts.json', str(dest.relative_to(ROOT)))
    git('commit', '-q', '-m', f'Novo prompt: {a.titulo}\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>')
    git('push', '-q')
    print('Publicado: https://augustofonteboa-maker.github.io/prompt-vault/')


if __name__ == '__main__':
    main()
