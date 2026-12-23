"""Archived pre-refactor builder. Use the repository-root build.py entry point."""

import os,re,json,shutil,sys,hashlib,urllib.request,base64,io,tarfile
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
T={'en':('ltr','Search the research','Research','About','العربية','Independent research and documentation on digital freedom in Egypt.','EIDF is an independent project, not affiliated with any government, party, religious or armed group, company or organisation.','No research found.','Legal'),
'ar':('rtl','ابحث في الأبحاث','الأبحاث','من نحن','English','أبحاث وتوثيق مستقل حول الحرية الرقمية في مصر.','المبادرة مشروع مستقل، لا يتبع أي حكومة أو حزب أو جماعة دينية أو مسلحة أو شركة أو منظمة.','لا توجد أبحاث.','قانوني'),
}
NAV_CONTACT={'en':'Contact','ar':'تواصل معنا'}
SEARCH_STATUS={'en':('Showing {count} of {total} research items.','Showing {count} research items.'),'ar':('عرض {count} من أصل {total} بحث.','عرض {count} بحث.')}
COPYRIGHT={'en':'All rights reserved.','ar':'جميع الحقوق محفوظة.'}
AR='unicode-range:U+0600-06FF,U+0750-077F,U+0870-08FF,U+200C-200E,U+2010-2011,U+FB50-FDFF,U+FE70-FEFC'
# Cairo (OFL) is fetched once at build time, checksum-verified, and served from this site.
CAIRO_URL='https://registry.npmjs.org/@fontsource-variable/cairo/-/cairo-5.3.1.tgz'
CAIRO_SHA512='OK1b4jHy0QU2Wuf/+BvO2rMjQjU9cXiiAq1D0tYewk6IS8ryLhbZf4JO8kbOQVu1DY34TcW9M90KTHk2e1DlMA=='
CAIRO=f'{B}assets/fonts/cairo-arabic.woff2'
LOGO=f'{B}assets/images/logo.png'
INTER=f'{B}assets/fonts/inter-variable.woff2'
ANSI_STYLES={}
CSS=f'@font-face{{font-family:Cairo;src:url({CAIRO}) format("woff2");font-weight:200 1000;font-display:swap;{AR}}}@font-face{{font-family:Inter;src:url({INTER}) format("woff2");font-weight:100 900;font-display:swap}}'+''':root{--bg:#111720;--surface:#171f2a;--surface-raised:#1d2734;--fg:#e5eaf0;--muted:#9ba8b7;--ac:#f0a35f;--terminal:#8fc9a8;--ln:#2d3948;color-scheme:dark}
*{box-sizing:border-box}body{margin:auto;max-width:56rem;padding:1rem clamp(1rem,4vw,2rem);background:radial-gradient(ellipse at 50% 0,rgba(43,65,84,.2),transparent 38rem),var(--bg);color:var(--fg);font:1.05rem/1.75 Cairo,system-ui,sans-serif}
a{color:inherit;text-decoration-thickness:.08em;text-underline-offset:.22em}a:hover{color:var(--ac)}:focus-visible{outline:3px solid var(--terminal);outline-offset:3px}
.site-nav{display:flex;align-items:center;justify-content:space-between;gap:.75rem;padding:.55rem .7rem;border:1px solid var(--ln);border-radius:.8rem;background:rgba(23,31,42,.94)}
.nav-brand{display:inline-flex;align-items:center;gap:.6rem;font:700 .95rem/1 ui-monospace,SFMono-Regular,Consolas,monospace;letter-spacing:.08em;text-decoration:none}
.nav-brand img{display:block;width:2rem;height:2rem;object-fit:contain}.nav-links{display:flex;flex-wrap:wrap;align-items:center;gap:.25rem}
.nav-links a{padding:.35rem .7rem;border:1px solid transparent;border-radius:.5rem;color:var(--muted);font-size:.9rem;text-decoration:none;transition:background .15s,border-color .15s,color .15s}
.nav-links a:hover,.nav-links a[aria-current="page"]{border-color:var(--ln);background:var(--surface-raised);color:var(--fg)}
.nav-links a.language-switch{display:inline-flex;align-items:center;gap:.4rem;margin-inline-start:.65rem;padding:.35rem .75rem;border-color:var(--ln);background:var(--surface);color:var(--fg)}
.language-switch svg{width:1rem;height:1rem;flex:none}
header{text-align:center}.site-header{padding:1.75rem 0 1.25rem}.site-header h1{margin:.25rem 0;font-size:clamp(1.5rem,5vw,2rem);line-height:1.3}.site-header>p{max-width:38rem;margin:.5rem auto 1.25rem;color:var(--muted)}
.hero-frame{max-width:100%;margin:1rem auto 1.35rem;overflow:hidden;border:1px solid var(--ln);border-radius:.8rem;background:#0d131b;text-align:left;box-shadow:0 12px 32px rgba(0,0,0,.18)}
.hero-frame-bar{display:flex;align-items:center;gap:.4rem;padding:.55rem .75rem;border-bottom:1px solid var(--ln);color:var(--muted);font:500 .72rem/1.2 ui-monospace,SFMono-Regular,Consolas,monospace;letter-spacing:.04em}
.hero-frame-bar span:last-child{margin-inline-start:.5rem}.hero-dot{width:.48rem;height:.48rem;border-radius:50%;background:#687688}.hero-dot:first-child{background:#e58d6f}.hero-dot:nth-child(2){background:#e5bd70}.hero-dot:nth-child(3){background:var(--terminal)}
.hero-art{width:max-content;max-width:100%;margin:0 auto;padding:.8rem .5rem;overflow:hidden;color:var(--fg);font:500 clamp(2px,.68vw,7px)/1.12 ui-monospace,SFMono-Regular,Consolas,monospace;white-space:pre;tab-size:4;unicode-bidi:plaintext}
.about-logo{display:block;width:112px;height:112px;object-fit:contain;margin:0 auto 1rem}
.search{display:block;max-width:36rem;margin:1.25rem auto 0}.search input{width:100%;padding:.75rem 1rem;font:inherit;background:var(--surface);color:var(--fg);border:1px solid var(--ln);border-radius:.65rem}.search input:focus{border-color:var(--terminal)}
.visually-hidden{position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0}
.section-title{margin:1rem 0 .75rem;font-size:1.3rem}.research-list{display:grid;gap:.75rem;list-style:none;padding:0;margin:0}.research-card[hidden]{display:none}.research-card{display:grid;grid-template-columns:8rem minmax(0,1fr);align-items:center;gap:1rem;padding:.85rem;border:1px solid var(--ln);border-radius:.75rem;background:var(--surface);transition:border-color .15s,transform .15s}.research-card.no-thumbnail{grid-template-columns:minmax(0,1fr)}.research-card:hover{border-color:var(--terminal);transform:translateY(-1px)}.research-thumb{display:block;overflow:hidden;border:1px solid var(--ln);border-radius:.5rem;background:var(--surface-raised)}.research-thumb img{display:block;width:100%;aspect-ratio:16/10;object-fit:cover}.research-card h3{margin:0;font-size:1.13rem;line-height:1.45}.research-card h3 a{text-decoration:none}.research-card p{margin:.35rem 0 0;color:var(--muted);font-size:.94rem;line-height:1.55}.research-date{display:block;margin-top:.3rem;color:var(--muted);font-size:.85rem}.search-status{min-height:1.5em;margin:.4rem 0 0;color:var(--muted);font-size:.88rem}
article{padding-top:1.25rem}article h1{font-size:clamp(1.7rem,5vw,2.4rem);line-height:1.3;margin:.35rem 0 .75rem}article h2{margin-top:2rem;font-size:1.45rem;line-height:1.4}article h3{margin-top:1.5rem;font-size:1.2rem}.article-meta{display:flex;flex-wrap:wrap;gap:.25rem 1rem;margin:0 0 1.25rem;padding-bottom:.8rem;border-bottom:1px solid var(--ln);color:var(--muted);font-size:.92rem}.article-cover{display:block;width:100%;max-height:28rem;object-fit:cover;border-radius:.75rem;margin:1rem 0 1.5rem}article img{height:auto}article blockquote{margin:1.25rem 0;padding:.25rem 1rem;border-inline-start:3px solid var(--ac);color:var(--muted)}article a{overflow-wrap:anywhere}pre,table{display:block;overflow:auto}footer{font-size:.9rem;color:var(--muted);margin-top:3rem;padding:1.25rem 0;border-top:1px solid var(--ln)}footer p{margin:.25rem 0}
@media(max-width:520px){body{padding-inline:1rem}.site-nav{align-items:flex-start}.nav-brand{gap:.4rem}.nav-links{justify-content:flex-end;gap:.1rem}.nav-links a{padding:.35rem .45rem;font-size:.84rem}.site-header{padding-top:1.25rem}.research-card{grid-template-columns:6rem minmax(0,1fr);gap:.75rem;padding:.65rem}.research-card h3{font-size:1rem}.research-card p{font-size:.88rem}.article-meta{gap:.15rem .75rem}}
@media(prefers-reduced-motion:reduce){*,*::before,*::after{scroll-behavior:auto!important;transition:none!important}}
html[lang="en"] body{font-family:Inter,Cairo,ui-sans-serif,system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;font-size:1.02rem;line-height:1.72;letter-spacing:-.012em}
html[lang="en"] .nav-brand,html[lang="en"] .hero-frame-bar,html[lang="en"] .hero-art{font-family:ui-monospace,SFMono-Regular,Consolas,monospace}
html[lang="en"] .site-header h1,html[lang="en"] article h1{letter-spacing:-.04em;font-weight:750}
html[lang="en"] .site-header h1{font-size:clamp(1.65rem,5vw,2.2rem)}
html[lang="en"] .section-title,html[lang="en"] article h2,html[lang="en"] article h3{letter-spacing:-.025em;font-weight:700}
html[lang="en"] .research-card h3{letter-spacing:-.02em}
html[lang="en"] article .article-body{max-width:68ch;margin-inline:auto;line-height:1.82}
html[lang="en"] article .article-body p{margin-block:0 1.2em}
html[lang="en"] article .article-body h2{margin-top:2.2em}
html[lang="en"] article .article-body li+li{margin-top:.35em}
html[lang="en"] article .article-body :not(pre)>code{padding:.12em .35em;border-radius:.3em;background:var(--surface);font-size:.9em}
html[lang="en"] article .article-body a{text-decoration-color:var(--ln)}
html[lang="en"] article .article-body a:hover{text-decoration-color:var(--ac)}
'''

ANSI_RE=re.compile(r'(?:\x1b|\\x1b|\\033)\[([0-9;]*)m')
ANSI_BASE_COLORS=('000000','aa0000','00aa00','aa5500','0000aa','aa00aa','00aaaa','aaaaaa')

def ansi_color(code):
    if code<8:
        return '#'+ANSI_BASE_COLORS[code]
    if code<16:
        colors=('555555','ff5555','55ff55','ffff55','5555ff','ff55ff','55ffff','ffffff')
        return '#'+colors[code-8]
    if code<232:
        n=code-16
        levels=(0,95,135,175,215,255)
        return '#{:02x}{:02x}{:02x}'.format(levels[n//36],levels[(n//6)%6],levels[n%6])
    value=8+(code-232)*10
    return '#{:02x}{:02x}{:02x}'.format(value,value,value)

def ansi_state_class(foreground,background,bold):
    if foreground is None and background is None and not bold:
        return ''
    key=(foreground,background,bold)
    if key not in ANSI_STYLES:
        name=f'ansi-{len(ANSI_STYLES)}'
        rules=[]
        if foreground: rules.append(f'color:{foreground}')
        if background: rules.append(f'background-color:{background}')
        if bold: rules.append('font-weight:700')
        ANSI_STYLES[key]=(name,';'.join(rules))
    return ANSI_STYLES[key][0]

def render_ansi(text):
    text=text.replace('\r\n','\n').replace('\r','\n')
    foreground=background=None
    bold=False
    output=[]
    cursor=0
    active=''

    def append_segment(segment):
        if not segment: return
        safe=e(segment)
        output.append(f'<span class="{active}">{safe}</span>' if active else safe)

    for match in ANSI_RE.finditer(text):
        append_segment(text[cursor:match.start()])
        codes=[int(code or '0') for code in match.group(1).split(';')]
        i=0
        while i<len(codes):
            code=codes[i]
            if code==0: foreground=background=None; bold=False
            elif code==1: bold=True
            elif code==22: bold=False
            elif code==39: foreground=None
            elif code==49: background=None
            elif 30<=code<=37: foreground=ansi_color(code-30)
            elif 40<=code<=47: background=ansi_color(code-40)
            elif 90<=code<=97: foreground=ansi_color(code-90+8)
            elif 100<=code<=107: background=ansi_color(code-100+8)
            elif code in (38,48) and i+1<len(codes):
                is_foreground=code==38
                mode=codes[i+1]
                color=None
                if mode==5 and i+2<len(codes) and 0<=codes[i+2]<=255:
                    color=ansi_color(codes[i+2]); i+=2
                elif mode==2 and i+4<len(codes) and all(0<=c<=255 for c in codes[i+2:i+5]):
                    color='#{:02x}{:02x}{:02x}'.format(*codes[i+2:i+5]); i+=4
                if color:
                    if is_foreground: foreground=color
                    else: background=color
            i+=1
        active=ansi_state_class(foreground,background,bold)
        cursor=match.end()
    append_segment(text[cursor:])
    return ''.join(output)

def ansi_stylesheet():
    return ''.join(f'.ansi-art .{name},.hero-art .{name}{{{rules}}}' for name,rules in ANSI_STYLES.values())
def hero_art():
    artwork=Path('content/ascii-art.ans').read_text('utf-8')
    rendered=render_ansi(artwork)
    return f'<div class="hero-frame" aria-hidden="true"><div class="hero-frame-bar"><span class="hero-dot"></span><span class="hero-dot"></span><span class="hero-dot"></span><span>eidf / research</span></div><pre class="hero-art">{rendered}</pre></div>'
def load(p):
    slug,lang=p.stem.rsplit('.',1); s=p.read_text('utf-8-sig'); m={}
    h=re.match(r'---\s*\n(.*?)\n---\s*\n',s,re.S)
    if h:
        for l in h[1].splitlines():
            k,_,v=l.partition(':'); m[k.strip()]=v.strip().strip('"')
        s=s[h.end():]
    content_file=m.get('content_file','').strip()
    if content_file:
        content_path=(p.parent/content_file).resolve()
        if not content_path.is_relative_to(p.parent.resolve()):
            raise ValueError(f'{p}: content_file must stay inside the content directory')
        if not content_path.is_file():
            raise ValueError(f'{p}: content file not found: {content_file}')
        s=content_path.read_text('utf-8-sig')
    ansi_blocks=[]
    def replace_ansi_block(match):
        marker=f'EIDFANSIBLOCK{len(ansi_blocks)}TOKEN'
        ansi_blocks.append(f'<pre class="ansi-art">{render_ansi(match.group(1))}</pre>')
        return '\n\n'+marker+'\n\n'
    s=re.sub(r'^```ansi[ \t]*\r?\n(.*?)^```[ \t]*$',replace_ansi_block,s,flags=re.M|re.S|re.I)
    body=markdown.markdown(s,extensions=['extra','toc'])
    for index,block in enumerate(ansi_blocks):
        marker=f'EIDFANSIBLOCK{index}TOKEN'
        body=body.replace(f'<p>{marker}</p>',block)
    body=re.sub(r'src="(?:\./)?images/',f'src="{B}images/',body)
    body=bleach.clean(body,tags={'h1','h2','h3','h4','h5','h6','p','br','hr','strong','b','em','i','u','s','del','blockquote','pre','code','ul','ol','li','a','img','table','thead','tbody','tfoot','tr','th','td','caption','details','summary','sup','sub','dl','dt','dd','abbr','span'},attributes={'*':['id','class','title'],'a':['href','title','rel'],'img':['src','alt','title','width','height','loading'],'th':['align','colspan','rowspan'],'td':['align','colspan','rowspan'],'abbr':['title']},protocols={'http','https','mailto'},strip=True)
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
    d,_,res,about,other,_,note,_,legal=T[lang]; o='ar' if lang=='en' else 'en'
    org={'@type':'ResearchOrganization','@id':URL+'#org','name':N['en'],'alternateName':['EIDF',N['ar']],'url':URL,'logo':URL+'assets/images/logo.png'}
    ld=json.dumps({'@context':'https://schema.org','@graph':[org,node]},ensure_ascii=False).replace('<','\\u003c')
    al=''.join(f'<link rel="alternate" hreflang="{l}" href="{URL}{x}">' for l,x in alts.items())
    pic=full(img) if img else URL+'assets/images/logo.png'
    home_current=' aria-current="page"' if r==lang+'/' else ''
    about_current=' aria-current="page"' if r==lang+'/about/' else ''
    legal_current=' aria-current="page"' if r==lang+'/legal/' else ''
    contact_current=' aria-current="page"' if r==lang+'/contact/' else ''
    nav=f'<nav class="site-nav"><a class="nav-brand" href="{B}{lang}/"><img src="{LOGO}" alt="" width="32" height="32"><span>EIDF</span></a><div class="nav-links"><a href="{B}{lang}/"{home_current}>{res}</a><a href="{B}{lang}/about/"{about_current}>{about}</a><a href="{B}{lang}/legal/"{legal_current}>{legal}</a><a href="{B}{lang}/contact/"{contact_current}>{NAV_CONTACT[lang]}</a><a class="language-switch" href="{B}{alts.get(o,o+"/")}" lang="{o}"><svg aria-hidden="true" focusable="false" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a15 15 0 0 1 0 18M12 3a15 15 0 0 0 0 18"/></svg><span>{other}</span></a></div></nav>'
    copyright=f'<p class="copyright">© {date.today().year} {e(N[lang])}. {e(COPYRIGHT[lang])}</p>'
    write(r+'index.html',f'<!doctype html><html lang="{lang}" dir="{d}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(title)}</title><meta name="description" content="{e(desc)}"><meta name="robots" content="max-image-preview:large,max-snippet:-1"><link rel="canonical" href="{URL}{r}">{al}<link rel="icon" href="{LOGO}"><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{URL}{r}"><meta property="og:image" content="{e(pic)}"><script type="application/ld+json">{ld}</script><style>{CSS}{ansi_stylesheet()}.ansi-art{{margin:1rem 0;padding:1rem;overflow:auto;border:1px solid var(--ln);border-radius:.65rem;background:var(--surface);color:var(--fg);font:500 .9rem/1.2 ui-monospace,SFMono-Regular,Consolas,monospace;white-space:pre;tab-size:4;unicode-bidi:plaintext}}</style></head><body>{nav}<main>{main}</main><footer><p>{e(note)}</p>{copyright}</footer></body></html>')
    pages[r]=alts
def fetch_cairo(dest):
    cache=Path('.cache/cairo-5.3.1.tgz')
    data=cache.read_bytes() if cache.exists() else urllib.request.urlopen(CAIRO_URL,timeout=60).read()
    if base64.b64encode(hashlib.sha512(data).digest()).decode()!=CAIRO_SHA512: raise ValueError('Cairo font checksum mismatch')
    cache.parent.mkdir(exist_ok=True); cache.write_bytes(data)
    with tarfile.open(fileobj=io.BytesIO(data)) as tar:
        for name,out in (('package/files/cairo-arabic-wght-normal.woff2','cairo-arabic.woff2'),('package/LICENSE','Cairo-OFL.txt')):
            (dest/out).write_bytes(tar.extractfile(name).read())
def build():
    shutil.rmtree(O,ignore_errors=True); O.mkdir()
    (O/'assets/fonts').mkdir(parents=True)
    for f in ('inter-variable.woff2',): shutil.copy(Path('assets/fonts')/f,O/'assets/fonts'/f)
    fetch_cairo(O/'assets/fonts')
    logo=O/'assets/images/logo.png'; logo.parent.mkdir(parents=True)
    Image.open('assets/images/logo.png').resize((512,512)).save(logo)
    if Path('content/images').is_dir(): shutil.copytree('content/images',O/'images')
    source_pages=sorted(Path('content').glob('*.*.md'))
    docs=[d for d in (load(p) for p in source_pages if p.name[0]!='_') if not d['draft']]
    artwork=hero_art()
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
    rel=lambda d:d['lang']+('/about/' if d['slug']=='about' else ('/legal/' if d['slug']=='legal' else ('/contact/' if d['slug']=='contact' else f"/research/{d['slug']}/")))
    head=lambda n,with_art=False:f'<header class="site-header">{artwork if with_art else ""}<h1>{n}</h1>'
    for d in docs:
        r=rel(d); about=d['slug']=='about'
        page_type={'about':'AboutPage','contact':'ContactPage','legal':'WebPage'}.get(d['slug'],'ScholarlyArticle')
        node={'@type':page_type,'@id':URL+r+'#article','url':URL+r,'headline':d['title'],'description':d['desc'],'inLanguage':d['lang'],'publisher':{'@id':URL+'#org'},'author':{'@type':'Person','name':d['author']} if d['author'] else {'@id':URL+'#org'}}
        counterpart=next((x for x in docs if x['slug']==d['slug'] and x['lang']!=d['lang']),None)
        if counterpart:
            counterpart_id=URL+rel(counterpart)+'#article'
            node['workTranslation' if d['lang']=='en' else 'translationOfWork']={'@id':counterpart_id}
        if d['date']: node['datePublished']=d['date']
        about_logo=f'<img class="about-logo" src="{LOGO}" alt="EIDF logo" width="112" height="112">' if about else ''
        cover=f'<img class="article-cover" src="{e(d["img"])}" alt="" fetchpriority="high">' if d['img'] and d['img'] not in d['body'] else ''
        meta=[]
        if d['date']: meta.append(f'<time datetime="{e(d["date"])}">{e(d["date"])}</time>')
        if d['author']: meta.append(f'<span>{e(d["author"])}</span>')
        metadata=f'<div class="article-meta">{"".join(meta)}</div>' if meta else ''
        article_class=' class="about-page"' if about else ''
        page(d['lang'],r,d['title']+' | EIDF',d['desc'],f'<article{article_class}>{about_logo}<h1>{e(d["title"])}</h1>{metadata}{cover}<div class="article-body">{d["body"]}</div></article>',node,{x['lang']:rel(x) for x in docs if x['slug']==d['slug']},d['img'])
        write(r+'index.md',f'# {d["title"]}\n\n{d["raw"]}')
    home={'en':'en/','ar':'ar/'}
    for l,t in T.items():
        posts=sorted((d for d in docs if d['lang']==l and d['slug'] not in {'about','legal','contact'}),key=lambda d:d['date'],reverse=True)
        li=''
        for d in posts:
            thumb=f'<a class="research-thumb" href="{B}{rel(d)}" tabindex="-1" aria-hidden="true"><img src="{e(d["img"])}" alt="" loading="lazy"></a>' if d['img'] else ''
            published=f'<time class="research-date" datetime="{e(d["date"])}">{e(d["date"])}</time>' if d['date'] else ''
            li+=f'<li class="research-card{" no-thumbnail" if not d["img"] else ""}" data-search="{e((d["title"]+" "+d["plain"]).casefold())}">{thumb}<div><h3><a href="{B}{rel(d)}">{e(d["title"])}</a></h3>{published}<p>{e(d["desc"])}</p></div></li>'
        status,total=SEARCH_STATUS[l]
        main=head(N[l],True)
        main+=f'<p>{e(t[5])}</p><label class="search"><span class="visually-hidden">{e(t[1])}</span><input type="search" id="q" placeholder="{e(t[1])}" autocomplete="off"></label></header><h2 class="section-title">{e(t[2])}</h2><ul class="research-list">{li}</ul><p id="n"{" hidden" if posts else ""}>{e(t[7])}</p><p class="search-status" id="search-status" role="status" aria-live="polite"></p>'
        main+=f'<script>(()=>{{const input=document.querySelector("#q"),items=[...document.querySelectorAll(".research-card")],empty=document.querySelector("#n"),status=document.querySelector("#search-status");const update=()=>{{const query=input.value.trim().toLowerCase(),visible=items.filter(item=>{{const match=item.dataset.search.includes(query);item.hidden=!match;return match}}).length;empty.hidden=visible!==0;status.textContent=query?{json.dumps(status)}.replace("{{count}}",visible).replace("{{total}}",items.length):{json.dumps(total)}.replace("{{count}}",items.length)}};input.addEventListener("input",update);update()}})()</script>'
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
    root_posts=sorted((d for d in docs if d['slug'] not in {'about','legal','contact'}),key=lambda d:d['date'],reverse=True)
    root_cards=''
    for d in root_posts:
        thumb=f'<a class="research-thumb" href="{B}{rel(d)}" tabindex="-1" aria-hidden="true"><img src="{e(d["img"])}" alt="" loading="lazy"></a>' if d['img'] else ''
        published=f'<time class="research-date" datetime="{e(d["date"])}">{e(d["date"])}</time>' if d['date'] else ''
        scope=(d['title']+' '+d['desc']+' '+d['plain']).casefold()
        root_cards+=f'<li class="research-card{" no-thumbnail" if not d["img"] else ""}" data-search="{e(scope)}">{thumb}<div><h3><a href="{B}{rel(d)}" lang="{d["lang"]}" dir="{T[d["lang"]][0]}">{e(d["title"])}</a></h3><span class="research-date">{"English" if d["lang"]=="en" else "العربية"}</span>{published}<p>{e(d["desc"])}</p></div></li>'
    status,total=SEARCH_STATUS['en']
    root_main=head(N['en'],True)+f'<p><a href="{B}en/">English</a> | <a href="{B}ar/">العربية</a></p><label class="search"><span class="visually-hidden">Search research in English or Arabic</span><input type="search" id="q" placeholder="Search research in English or Arabic" autocomplete="off"></label></header><h2 class="section-title">Research</h2><ul class="research-list">{root_cards}</ul><p id="n"{" hidden" if root_posts else ""}>No research found.</p><p class="search-status" id="search-status" role="status" aria-live="polite"></p>'
    root_main+=f'<script>(()=>{{const input=document.querySelector("#q"),items=[...document.querySelectorAll(".research-card")],empty=document.querySelector("#n"),status=document.querySelector("#search-status");const update=()=>{{const query=input.value.trim().toLowerCase(),visible=items.filter(item=>{{const match=item.dataset.search.includes(query);item.hidden=!match;return match}}).length;empty.hidden=visible!==0;status.textContent=query?{json.dumps(status)}.replace("{{count}}",visible).replace("{{total}}",items.length):{json.dumps(total)}.replace("{{count}}",items.length)}};input.addEventListener("input",update);update()}})()</script>'
    page('en','',N['en'],T['en'][5],root_main,{'@type':'WebSite','url':URL,'name':N['en'],'alternateName':N['ar']},home)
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
if __name__ == '__main__':
    ping() if 'ping' in sys.argv else build()
