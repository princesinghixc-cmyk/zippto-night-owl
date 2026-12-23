"""Package the portable view and a WebAssembly-hosted Streamlit entry point."""
from pathlib import Path
from shutil import copyfile
import sys

root = Path(__file__).resolve().parent
public = Path(sys.argv[1]) if len(sys.argv)>1 else root/'.qa'/'web'
public.mkdir(exist_ok=True,parents=True)
d = root/'dashboard'
def get(name):
    return (d/name).read_text(encoding='utf8')

html = (get('shell.html').replace('REPORT_URL','report.pdf').replace('APP_SCRIPT',get('app.js'))
        .replace('DASH_DATA',get('data.json').replace('</','<\\/')))
(public/'index.html').write_text(html,encoding='utf8')
copyfile(root/'reports/Zippto-Night-Owl.pdf',public/'report.pdf')
copyfile(root/'reports/CFO-memo.pdf',public/'memo.pdf')
copyfile(root/'streamlit_app.py',public/'streamlit_app.py')
(public/'dashboard').mkdir(exist_ok=True)
for f in ('app.js','shell.html','data.json'):
    copyfile(d/f,public/'dashboard'/f)
copyfile(d/'streamlit.html',public/'streamlit.html')
print(public.resolve())
