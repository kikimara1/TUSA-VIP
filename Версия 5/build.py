from pathlib import Path
import re
source=Path('../Версия 4/TUSA-Pulse-v4.html').read_text()
css=Path('themes.css').read_text().replace('url(posters.webp)',re.search(r'url\(data:image/webp;base64,.*?\)',source).group())
names=['Neon','Night','Space']
switch='<div id="sky"><i></i></div><div id="themes">'+''.join(f'<button>{x}</button>' for x in names)+'''</div>
<script>
for(const button of document.querySelectorAll('#themes button')){
 button.onclick=()=>{
  document.body.dataset.look=button.textContent
  for(const other of button.parentNode.children){
   other.classList.toggle('current',button===other)
   other.setAttribute('aria-pressed',String(button===other))
  }
 }
 if(button.textContent===document.body.dataset.look)button.click()
}
</script>'''
for name in names:
 html=source.replace('</head>','<style>'+css+'</style></head>').replace('<body>',f'<body data-look="{name}">').replace('<header>',switch+'<header>').replace('tusa-v4-demo','tusa-v5-demo')
 Path('Pulse-'+name+'.html').write_text(html)
