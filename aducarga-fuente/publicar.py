"""Genera ../aducarga (lo que se publica) a partir de index.html (lo que se edita).

La fuente usa Tailwind por CDN, cómodo para editar. La versión publicada lleva
el CSS ya compilado, para que cargue más rápido y sin depender del CDN.

Uso:  npm i tailwindcss@4 @tailwindcss/cli@4
      python3 publicar.py            (cambie DOMINIO al conectar el definitivo)
"""
import pathlib, re, shutil, subprocess, sys, tempfile

DOMINIO = 'https://aducargagroup.vercel.app'

aqui = pathlib.Path(__file__).resolve().parent
salida = aqui.parent / 'aducarga'
modulos = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else aqui).resolve()
html = (aqui / 'index.html').read_text()

bloque = re.search(r'  <!-- =+ Tailwind CSS v4 \(CDN\).*?<style type="text/tailwindcss">(.*?)</style>\n', html, re.S)
with tempfile.TemporaryDirectory(dir=modulos) as tmp:
    entrada, css = pathlib.Path(tmp, 'in.css'), pathlib.Path(tmp, 'out.css')
    entrada.write_text(f'@import "tailwindcss" source(none);\n@source "{aqui / "index.html"}";\n{bloque[1]}')
    subprocess.run([modulos / 'node_modules/.bin/tailwindcss', '-i', entrada, '-o', css, '--minify'], check=True, cwd=modulos)
    estilos = css.read_text()

html = html.replace(bloque[0], f'  <!-- CSS compilado: edite aducarga-fuente/index.html y ejecute publicar.py -->\n  <style>{estilos}</style>\n')
html = re.sub(r'<!--\s+=+\s+GUÍA DE PERSONALIZACIÓN.*?-->\s*$', '', html, flags=re.S)
html = html.replace('https://aducargagroup.com', DOMINIO)
(salida / 'index.html').write_text(html)
(salida / 'robots.txt').write_text(f'User-agent: *\nAllow: /\n\nSitemap: {DOMINIO}/sitemap.xml\n')
(salida / 'sitemap.xml').write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n  <url><loc>{DOMINIO}/</loc></url>\n</urlset>\n')
shutil.copytree(aqui / 'img', salida / 'img', dirs_exist_ok=True)
