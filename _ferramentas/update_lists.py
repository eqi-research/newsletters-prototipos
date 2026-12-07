import json,re,sys
cfg=json.load(open(sys.argv[1],encoding='utf-8'))
B=cfg['site']+'/'+cfg['brand']; P=cfg['colors']['primary']
E=cfg['editions']; keys=sorted(E,reverse=True)
def item(n):
    e=E[n]; d=e.get('date','')
    short=''
    if d:
        m=re.search(r'(\d+) de (\w+)',d); meses={'novembro':'11','dezembro':'12','outubro':'10'}
        short=f"{d[:3]}, {int(m.group(1)):02d}/{meses.get(m.group(2),'')}"
    return (f'<a href="edicao-{n}.html" style="display: flex; gap: 32px; flex-wrap: wrap; padding: 28px 0; border-bottom: 1px solid #DCDFE4; text-decoration: none; color: #141414">\n'
            f'<div style="flex: 0 0 120px; display: flex; flex-direction: column; gap: 4px"><span style="font-size: 14px; font-weight: 700; color: {P}">#{n}</span><span style="font-size: 14px; color: #585858">{short}</span></div>\n'
            f'<div style="flex: 1 1 400px; min-width: 0; display: flex; flex-direction: column; gap: 6px"><span style="font-size: 24px; font-weight: 500; line-height: 1.25">{e["title"]}</span><span style="font-size: 16px; line-height: 1.6; color: #585858">{e.get("sub","")}</span></div>\n</a>')
s=open(B+'/arquivo.html',encoding='utf-8').read()
start=re.search(r'<div style="border-top: 1px solid #DCDFE4"><a href="edicao(-\d\d)?\.html"',s).start()
if 'href="edicao.html"' in s[start:start+200]:
    end=s.index('</nav>',start)+len('</nav>')  # primeira execução: modelo com paginação
else:
    end=[m.end() for m in re.finditer(r'<a href="edicao-\d\d\.html".*?</a>',s[start:],re.S)][-1]+start
    end=s.index('</div>',end)+len('</div>')  # execuções seguintes: só a lista já gerada
block=s[start:end]
signup=re.search(r'<div style="background: #[0-9A-F]+; border-radius: 8px; padding: 32px; margin: 32px 0;.*?</div></div>\n</div>',block,re.S).group(0)
items=[item(n) for n in keys]
items.insert(min(4,len(items)),signup)
new='<div style="border-top: 1px solid #DCDFE4">'+''.join(items)+'</div>'
s=s[:start]+new+s[end:]
open(B+'/arquivo.html','w',encoding='utf-8').write(s)
# Home: card "Edição de hoje"
h=open(B+'/index.html',encoding='utf-8').read()
n=keys[0]; e=E[n]
m=re.search(r'<a href="edicao(?:-\d\d)?\.html"([^>]*)>\s*<span([^>]*)>(?:Edição de hoje|Última edição ·)[^<]*</span>\s*<span([^>]*)>[^<]*</span>\s*<span([^>]*)>[^<]*</span>',h)
assert m, 'card'
h=h[:m.start()]+f'<a href="edicao-{n}.html"{m.group(1)}>\n<span{m.group(2)}>Última edição · #{n}</span>\n<span{m.group(3)}>{e["title"]}</span>\n<span{m.group(4)}>{e.get("sub","")}</span>'+h[m.end():]
# Home: lista "Edições" ao lado do destaque, as 5 anteriores à última, da mais nova para a mais antiga
if '<h2 style="margin: 0; font-size: 22px; font-weight: 500">Edições</h2></div>' in h:
    a=h.index('<h2 style="margin: 0; font-size: 22px; font-weight: 500">Edições</h2></div>'); a=h.index('</div>',a)+len('</div>')
    b=h.index('</div>\n</section>',a)
    lk=re.search(r'<a href="arquivo\.html".*?</a>',h[a:b],re.S)
    def li(k):
        e=E[k]
        return (f'<a href="edicao-{k}.html" style="display: flex; flex-direction: column; gap: 6px; padding: 18px 0; border-bottom: 1px solid #DCDFE4; text-decoration: none; color: #141414">'
                f'<span style="font-size: 12px; font-weight: 700; letter-spacing: 0.06em; text-transform: uppercase; color: #005D47">{e.get("tag","Edição")}</span>'
                f'<span style="font-size: 18px; font-weight: 500; line-height: 1.35">{e["title"]}</span><span style="font-size: 13px; color: #585858">Edição #{k}</span></a>')
    h=h[:a]+'\n'+''.join(li(k) for k in keys[1:6])+'\n'+(lk.group(0) if lk else '')+'\n'+h[b:]
open(B+'/index.html','w',encoding='utf-8').write(h)
print('ok')
