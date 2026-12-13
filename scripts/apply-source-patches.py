#!/usr/bin/env python3
"""Apply small, reviewed fixes to the unpacked Fzueli source archive."""
from pathlib import Path
import sys

target = Path(sys.argv[1] if len(sys.argv) > 1 else "app") / "server.py"
source = target.read_text(encoding="utf-8")
old = '''@app.get("/api/creator/videos/{video_id}/comments")
def creator_comments(video_id:int):
    with db() as con:
        rows=con.execute("SELECT c.id,c.body,c.created_at,u.username,u.display_name FROM creator_video_comments c JOIN users u ON u.id=c.user_id WHERE c.video_id=? ORDER BY c.id LIMIT 100",(video_id,)).fetchall()
    return [dict(r) for r in rows]
'''
new = '''@app.get("/api/creator/videos/{video_id}/comments")
def creator_comments(video_id:int):
    with db() as con:
        video=con.execute("SELECT status FROM creator_videos WHERE id=?",(video_id,)).fetchone()
        if not video or video["status"] != "approved":
            raise HTTPException(404,"Vídeo indisponível.")
        rows=con.execute("SELECT c.id,c.body,c.created_at,u.username,u.display_name FROM creator_video_comments c JOIN users u ON u.id=c.user_id WHERE c.video_id=? ORDER BY c.id LIMIT 100",(video_id,)).fetchall()
    return [dict(r) for r in rows]
'''
if new in source:
    print(f"Already patched: {target}")
elif old in source:
    source = source.replace(old, new, 1)
    print(f"Applied moderation privacy fix: {target}")
else:
    raise SystemExit(f"Expected comments route was not found; refusing an unsafe partial patch: {target}")

# psycopg 3 treats percent signs as parameter placeholders even in SQL
# statements without parameters. Escape literal LIKE wildcards as %%.
# psycopg 3 interprets percent signs as placeholders when an empty parameter
# tuple is passed. Execute parameterless SQL without a params argument instead.
execute_old = "cur.execute(statement, params or ())"
execute_new = "cur.execute(statement, params) if params else cur.execute(statement)"
if execute_new in source:
    print(f"Already patched parameterless SQL execution: {target}")
elif execute_old in source:
    source = source.replace(execute_old, execute_new, 1)
    print(f"Fixed parameterless SQL execution: {target}")
else:
    raise SystemExit(f"Expected database execute wrapper was not found; refusing an unsafe partial patch: {target}")

target.write_text(source, encoding="utf-8")

# Fzueli 11.0 release metadata and cache invalidation.
app_root = target.parent
for item in app_root.rglob('*'):
    if not item.is_file() or item.suffix.lower() in {'.png', '.jpg', '.jpeg', '.webp', '.gif', '.ico', '.mp4', '.zip', '.woff', '.woff2'}:
        continue
    try:
        text_content = item.read_text(encoding='utf-8')
    except (UnicodeDecodeError, OSError):
        continue
    updated = (text_content.replace('10.0.0', '12.0.0')
                .replace('11.0.0', '12.0.0')
                .replace('11.1.0', '12.0.0')
                .replace('11.1.1', '12.0.0')
                .replace('11.1.2', '12.0.0')
                .replace('Fzueli 10.0', 'Fzueli 12.0.0')
                .replace('Fzueli 11.0', 'Fzueli 12.0.0')
                .replace('Fzueli 11.1', 'Fzueli 12.0.0')
                .replace('FZUELI CLIPS • 10.0', 'FZUELI CLIPS • 12.0.0')
                .replace('FZUELI CLIPS • 11.0', 'FZUELI CLIPS • 12.0.0')
                .replace('FZUELI CLIPS • 11.1.2', 'FZUELI CLIPS • 12.0.0')
                .replace('fzueli-shell-v10', 'fzueli-shell-v11-1')
                .replace('fzueli-shell-v11-1-2', 'fzueli-shell-v12-0-1')
                .replace('fzueli-shell-v11', 'fzueli-shell-v12-0-1'))
    if updated != text_content:
        item.write_text(updated, encoding='utf-8')
        print(f'Updated Fzueli 11.0 release metadata: {item}')


# Fzueli 12.0.0: installable PWA, honest offline state and global search routing.
index_file = app_root / "static" / "index.html"
if not index_file.is_file():
    raise SystemExit(f"Expected Fzueli homepage was not found: {index_file}")
html = index_file.read_text(encoding="utf-8")
header_old = '<header class="top"><a class="brand" href="?page=home" data-page-link="home">fzue<span>li</span></a><div class="right"><input class="search" id="topSearch" placeholder="Buscar título... ( / )" aria-label="Buscar título"><button class="menu-trigger" id="menuBtn" aria-label="Abrir menu de navegação" aria-expanded="false"><span></span></button><button class="avatar" id="profileBtn" title="Perfil local">V</button></div></header>'
header_new = '<header class="top"><a class="brand" href="?page=home" data-page-link="home">fzue<span>li</span></a><div class="right"><input class="search" id="topSearch" placeholder="Buscar título... ( / )" aria-label="Buscar título"><button class="install-app-btn" id="installAppBtn" type="button" hidden>＋ Instalar</button><button class="menu-trigger" id="menuBtn" aria-label="Abrir menu de navegação" aria-expanded="false"><span></span></button><button class="avatar" id="profileBtn" title="Perfil local">V</button></div></header>'
if header_new not in html:
    if header_old in html:
        html = html.replace(header_old, header_new, 1)
    elif 'id="installAppBtn"' in html:
        print("PWA install button already exists in the redesigned homepage; preserving its header.")
    else:
        raise SystemExit("Homepage header structure changed and install control is missing; refusing an unsafe PWA patch.")
network_old = '<div class="fz-progress" aria-hidden="true"><span id="fzProgressBar"></span></div>'
network_new = network_old + '\n<div class="fz-network-status" id="fzNetworkStatus" role="status" aria-live="polite" hidden></div>'
if network_new not in html:
    if network_old not in html:
        raise SystemExit("Progress bar anchor missing; refusing an unsafe offline-status patch.")
    html = html.replace(network_old, network_new, 1)
search_old = "search.addEventListener('input',()=>{topSearch.value=search.value;render();});topSearch.addEventListener('input',()=>{search.value=topSearch.value;render();});"
search_new = "search.addEventListener('input',()=>{topSearch.value=search.value;render();});topSearch.addEventListener('input',()=>{search.value=topSearch.value;if(topSearch.value.trim()&&document.body.dataset.page!=='films'&&document.body.dataset.page!=='series')routePage('films');else render();});"
if search_new not in html:
    if search_old not in html:
        raise SystemExit("Global search handler anchor missing; refusing an unsafe search patch.")
    html = html.replace(search_old, search_new, 1)
boot_old = " document.querySelectorAll('[data-feed-mode]').forEach(b=>b.addEventListener('click',()=>{\n   document.querySelectorAll('[data-feed-mode]').forEach(x=>x.classList.toggle('active',x===b));\n   loadCreatorClips(b.dataset.feedMode||'for-you');\n }));\n load();\n})();"
boot_new = """ document.querySelectorAll('[data-feed-mode]').forEach(b=>b.addEventListener('click',()=>{
   document.querySelectorAll('[data-feed-mode]').forEach(x=>x.classList.toggle('active',x===b));
   loadCreatorClips(b.dataset.feedMode||'for-you');
 }));
 // PWA installation is offered only when the browser confirms it is available.
 let fzInstallPrompt=null;
 const fzInstallButton=document.getElementById('installAppBtn');
 window.addEventListener('beforeinstallprompt',event=>{
   event.preventDefault();fzInstallPrompt=event;
   if(fzInstallButton)fzInstallButton.hidden=false;
 });
 if(fzInstallButton)fzInstallButton.addEventListener('click',async()=>{
   if(!fzInstallPrompt)return;
   fzInstallPrompt.prompt();
   try{await fzInstallPrompt.userChoice;}catch(e){}
   fzInstallPrompt=null;fzInstallButton.hidden=true;
 });
 window.addEventListener('appinstalled',()=>{
   if(fzInstallButton)fzInstallButton.hidden=true;
   const status=document.getElementById('fzNetworkStatus');
   if(status){status.textContent='Fzueli instalada neste aparelho.';status.hidden=false;}
 });
 // Keep a cached app shell available; API data and video playback still need connectivity.
 if('serviceWorker' in navigator){
   window.addEventListener('load',()=>navigator.serviceWorker.register('/sw.js',{scope:'/'}).catch(()=>{}),{once:true});
 }
 const fzNetworkStatus=document.getElementById('fzNetworkStatus');
 function fzUpdateNetworkStatus(){
   if(!fzNetworkStatus)return;
   if(!navigator.onLine){
     fzNetworkStatus.textContent='Você está sem conexão. A interface em cache pode abrir, mas catálogo, contas e vídeos precisam de internet.';
     fzNetworkStatus.hidden=false;
   }else{
     fzNetworkStatus.textContent='Conexão restabelecida.';
     fzNetworkStatus.hidden=false;
     window.setTimeout(()=>{if(navigator.onLine)fzNetworkStatus.hidden=true;},3200);
   }
 }
 window.addEventListener('offline',fzUpdateNetworkStatus);
 window.addEventListener('online',fzUpdateNetworkStatus);
 if(!navigator.onLine)fzUpdateNetworkStatus();
 load();
})();"""
if boot_new not in html:
    if boot_old in html:
        html = html.replace(boot_old, boot_new, 1)
    elif all(marker in html for marker in (
        "beforeinstallprompt", "fzNetworkStatus", "navigator.serviceWorker.register",
        "load();", "data-feed-mode"
    )):
        # The homepage already contains the reviewed PWA boot sequence plus
        # the newer cache-refresh/navigation changes. Preserve it on rebuild.
        print("Reviewed homepage boot sequence already contains PWA hooks; preserving it.")
    else:
        raise SystemExit("Homepage boot sequence changed and reviewed PWA hooks are incomplete; refusing an unsafe PWA patch.")
css = """
/* Fzueli 12.0.0 — PWA install and clear offline feedback */
.install-app-btn{border:1px solid #69dfd055;border-radius:999px;background:#173b3c;color:#b8fff0;padding:8px 12px;font-size:11px;font-weight:850;white-space:nowrap;cursor:pointer}
.fz-network-status{position:sticky;top:74px;z-index:18;margin:8px auto;max-width:1440px;padding:10px 16px;border:1px solid #e9b45a66;border-radius:10px;background:#392b18f2;color:#ffe1a6;font-size:12px;box-shadow:0 8px 24px #0007}
.fz-network-status[hidden],.install-app-btn[hidden]{display:none!important}
@media(max-width:520px){.install-app-btn{padding:8px 9px;font-size:10px}.search{width:36vw!important}}
"""
if "Fzueli 12.0.0 — PWA install and clear offline feedback" not in html:
    html = html.replace("</style>", css + "\n</style>", 1)

# Navigation hotfix: robust page switching and hard navigation for persistent tabs.
route_old = "function routePage(page,update=true){const known=pageTitles[page]?page:'home';let sectionPage=known==='films'||known==='series'?'catalog':known;pageSections.forEach(el=>el.classList.toggle('page-active',el.dataset.page===sectionPage));document.body.dataset.page=known;if(known==='clips'){loadCreatorClips(activeClipMode);}else{document.querySelectorAll('#vpFeed video').forEach(v=>v.pause());if(feedObserver){feedObserver.disconnect();feedObserver=null;}}catalogMode=known==='films'?'film':known==='series'?'series':'all';if(sectionPage==='catalog'){const t=document.getElementById('catalogPageTitle'),d=document.getElementById('catalogPageDescription'),e=document.getElementById('catalogEyebrow');if(t){t.textContent=known==='films'?'Filmes':'Séries';d.textContent=known==='films'?'Explore os filmes disponíveis, com informações de origem e reprodução.':'Explore séries, temporadas e episódios disponíveis.';e.textContent=known==='films'?'CINEMA FZUELI':'SÉRIES FZUELI';}render();}document.querySelectorAll('[data-page-link]').forEach(a=>{const on=a.dataset.pageLink===known;a.classList.toggle('current',on);if(on)a.setAttribute('aria-current','page');else a.removeAttribute('aria-current');});if(update){const url=new URL(location.href);url.searchParams.set('page',known);history.pushState({page:known},'',url);}window.scrollTo({top:0,behavior:'instant'});closeNavMenu();}"
route_new = "function routePage(page,update=true){\n   const known=Object.prototype.hasOwnProperty.call(pageTitles,page)?page:'home';\n   const sectionPage=(known==='films'||known==='series')?'catalog':known;\n   // Resolve from the live DOM on every navigation, not a potentially stale snapshot.\n   document.querySelectorAll('.wrap > section[data-page]').forEach(el=>{\n     el.classList.toggle('page-active',el.dataset.page===sectionPage);\n   });\n   document.body.dataset.page=known;\n   if(known==='clips'){loadCreatorClips(activeClipMode);}\n   else{document.querySelectorAll('#vpFeed video').forEach(v=>v.pause());if(feedObserver){feedObserver.disconnect();feedObserver=null;}}\n   catalogMode=known==='films'?'film':known==='series'?'series':'all';\n   if(sectionPage==='catalog'){\n     const t=document.getElementById('catalogPageTitle'),d=document.getElementById('catalogPageDescription'),e=document.getElementById('catalogEyebrow');\n     if(t){t.textContent=known==='films'?'Filmes':'Séries';d.textContent=known==='films'?'Explore os filmes disponíveis, com informações de origem e reprodução.':'Explore séries, temporadas e episódios disponíveis.';e.textContent=known==='films'?'CINEMA FZUELI':'SÉRIES FZUELI';}\n     render();\n   }\n   document.querySelectorAll('[data-page-link]').forEach(a=>{\n     const on=a.dataset.pageLink===known;\n     a.classList.toggle('current',on);a.classList.toggle('active',on);\n     if(on)a.setAttribute('aria-current','page');else a.removeAttribute('aria-current');\n   });\n   if(update){const url=new URL(location.href);url.searchParams.set('page',known);history.pushState({page:known},'',url);}\n   window.scrollTo({top:0,behavior:'instant'});closeNavMenu();\n }"
if route_new not in html:
    if route_old in html:
        html = html.replace(route_old, route_new, 1)
    elif "function routePage(page,update=true){" in html and "document.querySelectorAll('.wrap section[data-page]')" in html and "history.pushState" in html:
        print("Reviewed live-DOM page router already present; preserving it.")
    else:
        raise SystemExit("Expected page router was not found; refusing an unsafe navigation patch.")
capture = " // One authoritative navigation handler for the fixed bar and the hamburger menu.\n // It invokes the SPA router directly and prevents competing handlers/default reloads.\n document.addEventListener('click',event=>{\n   const link=event.target.closest('.mobile-nav a[data-page-link], .menu-links a[data-page-link]');\n   if(!link)return;\n   const page=link.dataset.pageLink;\n   if(!Object.prototype.hasOwnProperty.call(pageTitles,page))return;\n   event.preventDefault();event.stopImmediatePropagation();\n   routePage(page,true);\n },true);\n"
if capture.strip() not in html:
    anchors = [" // Home logo and CTAs navigate to independent pages.", " // O logo usa o mesmo roteador delegado dos demais links."]
    anchor = next((item for item in anchors if item in html), None)
    if not anchor:
        raise SystemExit("Navigation insertion anchor missing; refusing an unsafe navigation patch.")
    html = html.replace(anchor, capture + anchor, 1)
nav_css = "\n/* Fzueli 13.0.0 — home editorial e grids responsivos */\n.home-category-nav.page-view.page-active{display:grid!important;grid-template-columns:repeat(4,minmax(0,1fr))!important;gap:14px!important}\n.feature-ribbon.page-view.page-active{display:grid!important;grid-template-columns:repeat(3,minmax(0,1fr))!important;gap:12px!important}\n.hero-sintonia{width:100%;min-height:clamp(430px,42vw,590px);margin:18px 0 24px;border-radius:22px;align-items:flex-end}\n.hero-sintonia .hero-copy{max-width:650px}\n.mobile-nav{position:fixed!important;left:0;right:0;bottom:0;z-index:80!important;display:flex!important;padding-bottom:calc(9px + env(safe-area-inset-bottom))!important}\n.mobile-nav a{min-height:42px;justify-content:center}\n@media(max-width:800px){.home-category-nav.page-view.page-active{grid-template-columns:repeat(2,minmax(0,1fr))!important;gap:10px!important}.feature-ribbon.page-view.page-active{grid-template-columns:1fr!important;gap:8px!important}.hero-sintonia{min-height:clamp(420px,75svh,560px);margin:12px 0 18px;border-radius:16px}.hero-sintonia .hero-copy{padding:25px 20px}.hero-sintonia .hero-copy h1{font-size:clamp(42px,11vw,60px)}.home-category{min-width:0;min-height:96px;padding:12px;gap:10px}.home-category .category-icon{width:44px;height:44px;flex-basis:44px;font-size:23px}.home-category b{font-size:15px}.home-category small{font-size:10px}.home-category i{font-size:22px}.wrap{padding-bottom:calc(104px + env(safe-area-inset-bottom))}}\n@media(max-width:390px){.home-category-nav.page-view.page-active{gap:8px!important}.home-category{min-height:88px;padding:9px}.home-category .category-icon{width:38px;height:38px;flex-basis:38px}.home-category b{font-size:14px}.home-category small{font-size:9px}}\n"
if "Fzueli 13.0.0 — home editorial e grids responsivos" not in html:
    html = html.replace("</style>", nav_css + "\n</style>", 1)


# Fzueli 13.0.1 — single navigation and single featured title.
# Keep the featured series only in the cinematic hero; remove the redundant radar card.
radar_start = html.find('<section class="section sintonia-radar')
if radar_start >= 0:
    radar_end = html.find('</section>', radar_start)
    if radar_end < 0:
        raise SystemExit("Sintonia duplicate section is incomplete; refusing unsafe removal.")
    html = html[:radar_start] + html[radar_end + len('</section>'):]
# Keep the fixed bottom navigation as the sole primary navigation.
# Home category tiles are hidden to avoid duplicating the four destinations.
single_nav_css = """
/* Fzueli 13.0.1 — one primary navigation and one featured title */
.mobile-nav{display:none!important}
.wrap{padding-bottom:32px!important}
.hero-sintonia{min-height:clamp(390px,42vw,560px)!important}
.hero-sintonia-backdrop{background-position:center 34%}
.home-category-nav,.home-category-nav.page-view.page-active{display:none!important}
@media(max-width:900px){
 .mobile-nav{display:flex!important;position:fixed!important;left:0!important;right:0!important;bottom:0!important;top:auto!important;z-index:999!important;justify-content:space-around!important;padding:8px 5px calc(9px + env(safe-area-inset-bottom))!important;background:#090e1df7!important;border-top:1px solid #34415d!important;backdrop-filter:blur(18px)}
 .mobile-nav a{flex:1!important;display:flex!important;flex-direction:column!important;align-items:center!important;justify-content:center!important;gap:3px!important;min-height:48px!important;color:#aeb4c9!important;text-decoration:none!important;text-align:center!important;font-size:19px!important}
 .mobile-nav a.active,.mobile-nav a[aria-current="page"]{color:#ff83bb!important}
 .mobile-nav small{display:block!important;font-size:10px!important;font-weight:750!important}
 .wrap{padding-bottom:calc(112px + env(safe-area-inset-bottom))!important}
}
@media(min-width:901px){.mobile-nav{display:none!important}}
@media(max-width:390px){
 .hero-sintonia{min-height:390px!important}
 .home-category{min-height:88px!important;padding:9px!important}
}
"""
if "Fzueli 13.0.1 — one primary navigation and one featured title" not in html:
    html = html.replace("</style>", single_nav_css + "\n</style>", 1)


# Final navigation layer is deliberately placed after every existing stylesheet.
# This prevents legacy CSS appended by earlier release patches from winning.
final_navigation = """
<style id="fzueli-final-navigation-133">
.home-category-nav,.home-category-nav.page-view.page-active{display:none!important}
.mobile-nav{display:none!important}
@media(max-width:900px){
 .mobile-nav{display:grid!important;grid-template-columns:repeat(4,minmax(0,1fr))!important;align-items:center!important;gap:5px!important;position:fixed!important;inset:auto 10px calc(8px + env(safe-area-inset-bottom)) 10px!important;z-index:1000!important;padding:8px!important;border:1px solid #ffffff24!important;border-radius:22px!important;background:linear-gradient(135deg,#171a2cf2,#0c1020f5)!important;box-shadow:0 12px 38px #0009, inset 0 1px #ffffff12!important;backdrop-filter:blur(22px)!important}
 .mobile-nav a{display:flex!important;min-width:0!important;min-height:58px!important;flex-direction:column!important;align-items:center!important;justify-content:center!important;gap:4px!important;padding:6px 2px!important;border:1px solid transparent!important;border-radius:15px!important;color:#aeb8ce!important;text-decoration:none!important;font-size:21px!important;line-height:1!important;transition:background .18s ease,color .18s ease,transform .18s ease!important}
 .mobile-nav a small{display:block!important;font-size:10px!important;font-weight:800!important;letter-spacing:.1px!important}
 .mobile-nav a.active,.mobile-nav a.current,.mobile-nav a[aria-current="page"]{color:#fff!important;background:linear-gradient(135deg,#ff4f9a,#805eff)!important;border-color:#ffffff38!important;box-shadow:0 5px 18px #9d4dba55!important}
 .wrap{padding-bottom:calc(104px + env(safe-area-inset-bottom))!important}
 body[data-page="clips"] .mobile-nav{z-index:1000!important}
}
@media(min-width:901px){.mobile-nav{display:none!important}}
</style>
"""
if 'id="fzueli-final-navigation-133"' not in html:
    html = html.replace("</head>", final_navigation + "\\n</head>", 1)
index_file.write_text(html, encoding="utf-8")
print("Applied PWA install, offline status and global-search navigation improvements.")

sw_file = app_root / "static" / "sw.js"
if sw_file.is_file():
    sw = sw_file.read_text(encoding="utf-8")
    if "fzueli-shell-v12-0-1" not in sw:
        raise SystemExit("Expected Fzueli 12.0.0 service-worker cache marker is missing.")
    sw_file.write_text(sw, encoding="utf-8")
    print("Validated Fzueli 12.0.0 service-worker cache version.")
else:
    raise SystemExit("Service worker file missing; cannot validate PWA cache invalidation.")

changelog = app_root / "CHANGELOG-FZUELI-12.0.0.md"
changelog.write_text("""# Fzueli 12.0.0 — experiência instalável e navegação aprimorada

## Implementado
- Instalação da Fzueli como aplicativo quando o navegador oferece suporte ao fluxo PWA.
- Registro explícito do service worker e invalidação do cache anterior.
- Aviso acessível de perda e retorno de conexão, sem prometer reprodução offline de vídeos ou APIs.
- Busca global: ao pesquisar a partir de outra área, a plataforma abre o catálogo de filmes e preserva o termo digitado.
- Mantidos os limites de segurança: uploads continuam desativados até validação real do R2 e da moderação.

## Limitações conhecidas
- O cache offline disponibiliza apenas o shell da aplicação; catálogo dinâmico, autenticação e reprodução exigem conexão.
- Esta versão não libera beta público, upload de criadores ou transmissões ao vivo.
""", encoding="utf-8")

# Re-read after metadata edits so the readiness patch cannot overwrite them.
source = target.read_text(encoding='utf-8')

# Read-only security gate: all application tables must have RLS enabled.
readiness_old = '''    required = ["database_configured", "database_connection_ok", "r2_configured", "r2_connection_ok", "creator_uploads_enabled", "admin_key_configured"]
    return {"version":"12.0.0", "ready_for_public_beta": all(checks[k] for k in required), "checks":checks,
            "warnings":[k for k,v in checks.items() if not v]}
'''
readiness_new = '''    expected_tables = {
        "titles", "episodes", "users", "sessions", "login_attempts", "follows",
        "posts", "post_likes", "post_comments", "reports", "user_watchlist",
        "watch_progress", "creator_videos", "creator_video_likes",
        "creator_video_comments", "creator_video_reports", "creator_live_events",
        "notifications", "content_rights",
    }
    rls_enabled = False
    if USE_POSTGRES and database_connection_ok:
        try:
            with db() as con:
                rls_rows = con.execute("SELECT c.relname, c.relrowsecurity FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='public' AND c.relkind='r'").fetchall()
            rls_state = {row["relname"]: bool(row["relrowsecurity"]) for row in rls_rows}
            rls_enabled = expected_tables.issubset(rls_state) and all(rls_state[name] for name in expected_tables)
        except Exception:
            rls_enabled = False
    checks["rls_enabled_for_application_tables"] = rls_enabled
    required = ["database_configured", "database_connection_ok", "r2_configured", "r2_connection_ok", "creator_uploads_enabled", "admin_key_configured", "rls_enabled_for_application_tables"]
    return {"version":"12.0.0", "ready_for_public_beta": all(checks[k] for k in required), "checks":checks,
            "warnings":[k for k,v in checks.items() if not v]}
'''
if readiness_old in source:
    source = source.replace(readiness_old, readiness_new, 1)
    target.write_text(source, encoding='utf-8')
    print('Added read-only Supabase RLS readiness gate.')
elif 'checks["rls_enabled_for_application_tables"] = rls_enabled' in source and 'rls_enabled_for_application_tables' in source:
    print('Supabase RLS readiness gate already present; preserving the reviewed implementation.')
else:
    raise SystemExit('Expected readiness block not found; refusing partial release patch.')


# The existing root StaticFiles mount serves /sw.js from static/sw.js; because the
# script is at the root, its default service-worker scope is already '/'.

# Release integrity checks: fail the image build if stale release assets survive.
final_html = index_file.read_text(encoding="utf-8")
final_sw = sw_file.read_text(encoding="utf-8")
final_server = target.read_text(encoding="utf-8")
required_markers = ["Fzueli 12.0.0", "FZUELI CLIPS • 12.0.0", "hero-sintonia", "mobile-nav", 'data-page="home"', "/sw.js?v=12.0.0"]
missing = [marker for marker in required_markers if marker not in final_html]
if missing:
    raise SystemExit("Release validation failed; missing homepage markers: " + ", ".join(missing))
if "fzueli-shell-v12-0-1" not in final_sw or "Promise.allSettled" not in final_sw:
    raise SystemExit("Release validation failed; service worker cache/install strategy is outdated.")
if 'version="12.0.0"' not in final_server or '"version":"12.0.0"' not in final_server:
    raise SystemExit("Release validation failed; API version metadata is inconsistent.")
print("Fzueli 12.0.0 release integrity checks passed.")
