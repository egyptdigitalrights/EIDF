import os,re,json,shutil,sys,hashlib,urllib.request
from datetime import date, datetime, timezone
from html import escape as e
from pathlib import Path
import markdown
import bleach
from PIL import Image
URL=(os.environ.get('SITE_URL') or 'https://egyptdigitalrights.github.io/EIDF').rstrip('/')+'/'
BASE_PATH=URL.split('/',3)[3]
B='/'+BASE_PATH.strip('/')+'/' if BASE_PATH else '/'
KEY='7f3c9a1e5b2d48c6a0e4f917d3b85c21'; O=Path('dist')
N={'en':'Egyptian Initiative for Digital Freedom','ar':'المبادرة المصرية للحرية الرقمية'}
T={'en':('ltr','Search the research','Research','About','العربية','Independent research and documentation on digital freedom in Egypt.','EIDF is an independent project, not affiliated with any government, party, religious or armed group, company or organisation.','No research found.'),
'ar':('rtl','ابحث في الأبحاث','الأبحاث','من نحن','English','أبحاث وتوثيق مستقل حول الحرية الرقمية في مصر.','المبادرة مشروع مستقل، لا يتبع أي حكومة أو حزب أو جماعة دينية أو مسلحة أو شركة أو منظمة.','لا توجد أبحاث.')}
AR='unicode-range:U+0600-06FF,U+0750-077F,U+FB50-FDFF,U+FE70-FEFF'
LOGO=f'{B}assets/images/logo.png'
CSS=f'@font-face{{font-family:Arabic;src:url({B}assets/fonts/arabic-regular.otf);font-display:swap;{AR}}}@font-face{{font-family:Arabic;font-weight:700;src:url({B}assets/fonts/arabic-bold.otf);font-display:swap;{AR}}}'+''':root{--bg:#fdfdfd;--fg:#282728;--ac:#b34400;--ln:#e6e3e1;color-scheme:light dark}@media(prefers-color-scheme:dark){:root{--bg:#212737;--fg:#eaedf3;--ac:#ff8a3d;--ln:#3a4258}}
body{margin:auto;max-width:46rem;padding:1rem;background:var(--bg);color:var(--fg);font:1.05rem/1.75 Arabic,system-ui,sans-serif}a{color:inherit;text-decoration:underline dashed;text-underline-offset:.3em}a:hover,h2 a{color:var(--ac)}nav{display:flex;gap:1rem;justify-content:flex-end}header{text-align:center}
input{box-sizing:border-box;width:100%;padding:.8rem;font:inherit;background:none;color:inherit;border:1px solid var(--ln);border-radius:.4rem}ul.p{list-style:none;padding:0}.p li{display:flex;gap:1rem;border-bottom:1px solid var(--ln);padding:1rem 0}.p li[hidden]{display:none}.p img{width:7rem;height:5rem;object-fit:cover}h2{font-size:1.2rem}img{max-width:100%}article img{height:auto}pre,table{display:block;overflow:auto}footer{font-size:.9rem;margin-top:3rem}'''
def load(p):
    slug,lang=p.stem.rsplit('.',1); s=p.read_text('utf-8-sig'); m={}
    h=re.match(r'---\s*\n(.*?)\n---\s*\n',s,re.S)
    if h:
        for l in h[1].splitlines():
            k,_,v=l.partition(':'); m[k.strip()]=v.strip().strip('"')
        s=s[h.end():]
    body=markdown.markdown(s,extensions=['extra','toc'])
    body=re.sub(r'src="(?:\./)?images/',f'src="{B}images/',body)
    body=bleach.clean(body,tags={'h1','h2','h3','h4','h5','h6','p','br','hr','strong','b','em','i','u','s','del','blockquote','pre','code','ul','ol','li','a','img','table','thead','tbody','tfoot','tr','th','td','caption','details','summary','sup','sub','dl','dt','dd','abbr'},attributes={'*':['id','class','title'],'a':['href','title','rel'],'img':['src','alt','title','width','height','loading'],'th':['align','colspan','rowspan'],'td':['align','colspan','rowspan'],'abbr':['title']},protocols={'http','https','mailto'},strip=True)
    plain=' '.join(re.sub('<[^>]+>',' ',body).split())
    i=m.get('image',''); f=re.search(r'<img[^>]+src="([^"]+)"',body)
    i=(i if i.startswith('http') else B+i) if i else (f[1] if f else '')
    title=m.get('title','').strip()
    desc=m.get('description','').strip()
    draft=m.get('draft','false').lower()
    if not title: raise ValueError(f'{p}: missing required frontmatter field "title"')
    if not desc: raise ValueError(f'{p}: missing required frontmatter field "description"')
    if draft not in ('true','false',''): raise ValueError(f'{p}: draft must be true or false')
    published=m.get('date','').strip()
    if published:
        try: date.fromisoformat(published)
        except ValueError: raise ValueError(f'{p}: date must use YYYY-MM-DD')
    if i:
        image_path=i.removeprefix(B).removeprefix('/')
        if not i.startswith(('http://','https://')) and not (p.parent/image_path).exists():
            raise ValueError(f'{p}: image not found: {image_path}')
    return dict(slug=slug,lang=lang,body=body,raw=s,plain=plain,img=i,title=title,desc=desc,date=published,author=m.get('author','').strip(),draft=draft=='true')
full=lambda u:u if u.startswith('http') else URL+u.removeprefix(B)
def write(r,s):
    f=O/r; f.parent.mkdir(parents=True,exist_ok=True); f.write_text(s,'utf-8')
pages={}
def page(lang,r,title,desc,main,node,alts,img=''):
    d,_,res,about,other,_,note,_=T[lang]; o='ar' if lang=='en' else 'en'
    org={'@type':'ResearchOrganization','@id':URL+'#org','name':N['en'],'alternateName':['EIDF',N['ar']],'url':URL,'logo':URL+'assets/images/logo.png'}
    ld=json.dumps({'@context':'https://schema.org','@graph':[org,node]},ensure_ascii=False).replace('<','\\u003c')
    al=''.join(f'<link rel="alternate" hreflang="{l}" href="{URL}{x}">' for l,x in alts.items())
    pic=full(img) if img else URL+'assets/images/logo.png'
    write(r+'index.html',f'<!doctype html><html lang="{lang}" dir="{d}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(title)}</title><meta name="description" content="{e(desc)}"><meta name="robots" content="max-image-preview:large,max-snippet:-1"><link rel="canonical" href="{URL}{r}">{al}<link rel="icon" href="{LOGO}"><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{URL}{r}"><meta property="og:image" content="{e(pic)}"><script type="application/ld+json">{ld}</script><style>{CSS}</style></head><body><nav><a href="{B}{lang}/">{res}</a><a href="{B}{lang}/about/">{about}</a><a href="{B}{alts.get(o,o+"/")}" lang="{o}">{other}</a></nav><main>{main}</main><footer>{note}</footer></body></html>')
    pages[r]=alts
def build():
    shutil.rmtree(O,ignore_errors=True); O.mkdir()
    (O/'assets/fonts').mkdir(parents=True)
    for f in ('arabic-regular.otf','arabic-bold.otf'): shutil.copy(Path('assets/fonts')/f,O/'assets/fonts'/f)
    logo=O/'assets/images/logo.png'; logo.parent.mkdir(parents=True)
    Image.open('assets/images/logo.png').resize((512,512)).save(logo)
    if Path('content/images').is_dir(): shutil.copytree('content/images',O/'images')
    source_pages=sorted(Path('content').glob('*.*.md'))
    docs=[d for d in (load(p) for p in source_pages if p.name[0]!='_') if not d['draft']]
    seen=set()
    slugs={}
    for d in docs:
        key=(d['lang'],d['slug'])
        if key in seen: raise ValueError(f'duplicate content slug: {d["lang"]}/{d["slug"]}')
        seen.add(key)
        slugs.setdefault(d['slug'],set()).add(d['lang'])
    for slug,languages in slugs.items():
        if slug!='about' and languages != {'en','ar'}:
            print(f'Warning: {slug} is missing a language counterpart',file=sys.stderr)
    rel=lambda d:d['lang']+('/about/' if d['slug']=='about' else f"/research/{d['slug']}/")
    head=lambda n:f'<header><img src="{LOGO}" alt="EIDF" width="144" height="144"><h1>{n}</h1>'
    for d in docs:
        r=rel(d); about=d['slug']=='about'
        node={'@type':'AboutPage' if about else 'ScholarlyArticle','url':URL+r,'headline':d['title'],'description':d['desc'],'inLanguage':d['lang'],'publisher':{'@id':URL+'#org'},'author':{'@type':'Person','name':d['author']} if d['author'] else {'@id':URL+'#org'}}
        if d['date']: node['datePublished']=d['date']
        cover=f'<img src="{e(d["img"])}" alt="">' if d['img'] and d['img'] not in d['body'] else ''
        page(d['lang'],r,d['title']+' | EIDF',d['desc'],f'<article><h1>{e(d["title"])}</h1><p>{e(d["date"])} {e(d["author"])}</p>{cover}{d["body"]}</article>',node,{x['lang']:rel(x) for x in docs if x['slug']==d['slug']},d['img'])
        write(r+'index.md',f'# {d["title"]}\n\n{d["raw"]}')
    home={'en':'en/','ar':'ar/'}
    for l,t in T.items():
        posts=sorted((d for d in docs if d['lang']==l and d['slug']!='about'),key=lambda d:d['date'],reverse=True)
        li=''.join(f'<li data-s="{e((d["title"]+" "+d["plain"]).lower())}">'+(f'<img src="{e(d["img"])}" alt="" loading="lazy">' if d['img'] else '')+f'<div><h2><a href="{B}{rel(d)}">{e(d["title"])}</a></h2>{e(d["date"])}<p>{e(d["desc"])}</p></div></li>' for d in posts)
        main=head(N[l])+f'<p>{t[5]}</p><input type="search" id="q" placeholder="{t[1]}" aria-label="{t[1]}"></header><h2>{t[2]}</h2><ul class="p">{li}</ul><p id="n"{" hidden" if posts else ""}>{t[7]}</p>'+"<script>q.oninput=()=>{let c=0;document.querySelectorAll('.p li').forEach(x=>{x.hidden=!x.dataset.s.includes(q.value.toLowerCase());c+=!x.hidden});n.hidden=c>0}</script>"
        page(l,l+'/',N[l],t[5],main,{'@type':'CollectionPage','url':URL+l+'/','name':N[l],'inLanguage':l},home)
        items=''
        for d in posts:
            pub=''
            guid=f'<guid>{URL}{rel(d)}</guid>'
            if d['date']:
                pub_dt=datetime.strptime(d['date'],'%Y-%m-%d').replace(tzinfo=timezone.utc)
                pub=f'<pubDate>{pub_dt.strftime("%a, %d %b %Y %H:%M:%S GMT")}</pubDate>'
            items+=f'<item><title>{e(d["title"])}</title><link>{URL}{rel(d)}</link><description>{e(d["desc"])}</description>{pub}{guid}</item>'
        write(l+'/rss.xml',f'<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>{N[l]}</title><link>{URL}{l}/</link><description>{t[5]}</description>{items}</channel></rss>')
    page('en','',N['en'],T['en'][5],head(N['en'])+f'<p><a href="{B}en/">English</a> | <a href="{B}ar/">العربية</a></p></header>',{'@type':'WebSite','url':URL,'name':N['en'],'alternateName':N['ar']},home)
    page_dates={rel(d):d['date'] for d in docs}
    sm=''
    for r in pages:
        lastmod=f'<lastmod>{e(page_dates[r])}</lastmod>' if page_dates.get(r) else ''
        sm+=f'<url><loc>{e(URL+r)}</loc>{lastmod}</url>'
    write('sitemap.xml',f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{sm}</urlset>')
    write('robots.txt',f'User-agent: *\nAllow: /\n\nSitemap: {URL}sitemap.xml\n')
    write('llms.txt',f'# {N["en"]}\n\n'+''.join(f'- [{d["title"]}]({URL}{rel(d)}index.md): {d["desc"]}\n' for d in docs))
    write(KEY+'.txt',KEY)
    write('hashes.json',json.dumps({URL+r:hashlib.sha256((O/r/'index.html').read_bytes()).hexdigest() for r in pages}))
    print(len(pages),'pages')
def ping():
    try: old=json.loads(Path('old.json').read_text())
    except Exception: old={}
    new=json.loads((O/'hashes.json').read_text())
    u=[x for x in {*old,*new} if old.get(x)!=new.get(x) and x.startswith(URL)]
    if u: print(urllib.request.urlopen(urllib.request.Request('https://api.indexnow.org/indexnow',json.dumps({'host':URL.split('/')[2],'key':KEY,'keyLocation':URL+KEY+'.txt','urlList':u}).encode(),{'Content-Type':'application/json; charset=utf-8'})).status)
ping() if 'ping' in sys.argv else build()
