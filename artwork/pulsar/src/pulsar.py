from pathlib import Path
import base64
root=Path(__file__).parent
html=(root/'index.html').read_text().split('function fit()')[0]
html=html.replace('flex.woff2','data:font/woff2;base64,'+base64.b64encode((root/'flex.woff2').read_bytes()).decode()).replace('<script src="icons.js"></script>','<script>'+(root/'icons.js').read_text()+'</script>')
Path('Pulsar.html').write_text(html+(root/'pulsar.inc').read_text()+'<!--\n'+(root/'OFL.txt').read_text()+(root/'LICENSE-lucide').read_text()+'-->')
