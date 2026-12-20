import os, time, subprocess as sp, json, pathlib, sys, shutil, datetime as dt, secrets
from PIL import ImageGrab
from playwright.sync_api import sync_playwright
from zoneinfo import ZoneInfo
import httpx
from urllib.parse import urlsplit, parse_qs
P=pathlib.Path
n=int(os.environ["STAGE"])
out=P("evidence").resolve()
os.chdir("src")
today=dt.datetime.now(ZoneInfo("Europe/Moscow")).date()
def date(days):
    return str(today+dt.timedelta(days=days))
def shot(name):
    ImageGrab.grab().save(out/(name+".png"))
def win(*args):
    return sp.run(["xdotool",*args],capture_output=True,text=True).stdout.strip()
def editor():
    settings=P('/tmp/profile/User')
    settings.mkdir(parents=True,exist_ok=True)
    (settings/'settings.json').write_text(json.dumps({"workbench.startupEditor":"none","workbench.secondarySideBar.defaultVisibility":"hidden","chat.disableAIFeatures":True,"editor.fontSize":19,"editor.minimap.enabled":False,"editor.stickyScroll.enabled":False,"workbench.tips.enabled":False,"update.mode":"none","telemetry.telemetryLevel":"off","workbench.colorTheme":"Default Dark Modern","workbench.editor.showTabs":"single","window.restoreWindows":"none","editor.wordWrap":"on","editor.scrollBeyondLastLine":False}))
    files={9:["main.py:84","README.md:24"],10:["main.py:1","routers/tasks.py:65"],11:["main.py:1","routers/tasks.py:86","routers/stats.py:1","database.py:30"],12:["database.py:44","models/task.py:1","test_connection.py:49"],13:["models/task.py:33","routers/tasks.py:97","routers/stats.py:35","schemas.py:30","database.py:82"],15:["scheduler.py:20","routers/tasks.py:108","routers/stats.py:60","deadlines.py:23"],16:["models/user.py:1","routers/auth.py:42","dependencies.py:30","routers/tasks.py:35","routers/admin.py:1","routers/stats.py:23"]}[n]
    for i,file in enumerate(files):
        path,line=file.split(":")
        args=["/tmp/VSCode-linux-x64/bin/code","--user-data-dir=/tmp/profile","--no-sandbox","--disable-extensions","--disable-gpu","--disable-workspace-trust","--skip-welcome","--skip-release-notes","--reuse-window","--goto",str(P(path).absolute())+":"+line]
        sp.Popen(args)
        time.sleep(8 if i==0 else 1.8)
        if i==0:
            win("key","alt+F10")
            time.sleep(.6)
            win("key","Escape")
        print("EDITOR",file,win("getactivewindow","getwindowname"))
        time.sleep(.45)
        shot("code"+str(i))
def terminal(command,name):
    proc=sp.Popen(["xterm","-u8","-fa","DejaVu Sans Mono","-fs","15","-geometry","87x21+0+0","-bg","#121b28","-fg","white","-T","FastAPI | PostgreSQL","-e","bash","-c","echo '$ "+command+"'; "+command+"; sleep 60"])
    time.sleep(3)
    ImageGrab.grab().crop((0,0,1060,505)).save(out/(name+".png"))
    proc.terminate()
url="http://127.0.0.1:8000"
def browser(p):
    global page
    b=p.chromium.launch(executable_path=shutil.which("google-chrome"),args=["--no-sandbox"])
    page=b.new_page(viewport={"width":1024,"height":960},device_scale_factor=1.25)
    page.set_default_timeout(5500)
    dist=P(os.environ["RUNNER_TEMP"])/"node_modules/swagger-ui-dist"
    page.route("**/swagger-ui-bundle.js",lambda r:r.fulfill(path=str(dist/"swagger-ui-bundle.js"),content_type="application/javascript"))
    page.route("**/swagger-ui.css",lambda r:r.fulfill(path=str(dist/"swagger-ui.css"),content_type="text/css"))
    page.goto(url+"/docs",wait_until="domcontentloaded")
    page.locator(".opblock").first.wait_for()
    page.add_style_tag(content=".swagger-ui .microlight {font-size:16px!important;line-height:1.23!important} .swagger-ui .responses-inner {padding:8px!important} .swagger-ui .response-col_links{display:none} .swagger-ui .highlight-code pre{max-height:390px!important} .swagger-ui .request-url pre {font-size:17px!important}")
    return b
results=[]
def call(method,path,code=200,body=None,role=""):
    global page
    route=urlsplit(path)
    spec=httpx.get(url+"/openapi.json").json()
    import re
    key=next(k for k,v in spec["paths"].items() if method.lower() in v and re.fullmatch(re.sub(r"{[^}]+}",r"[^/]+",k),route.path))
    op=page.locator('.opblock.opblock-'+method.lower()).filter(has=page.locator('.opblock-summary-path[data-path="'+key+'"]')).first
    if not op.count():
        op=page.locator('.opblock.opblock-'+method.lower()).filter(has=page.locator('.opblock-summary-path').filter(has_text=re.compile('^'+re.escape(key)+'$'))).first
    op.locator(".opblock-summary-control").click()
    action=op.locator(".try-out__btn")
    if "Try" in action.inner_text(): action.click()
    data={a.strip("{}"):b for a,b in zip(key.split("/"),route.path.split("/")) if a.startswith("{")}
    data.update({k:v[0] for k,v in parse_qs(route.query).items()})
    for k,v in data.items():
        op.locator('tr[data-param-name="'+k+'"] input').first.fill(v)
    if body is not None:
        if path.endswith("/login"):
            for k,v in body.items():
                row=op.locator("tr").filter(has=page.locator(".parameter__name").filter(has_text=k)).last
                row.locator("input").first.fill(v)
        else:
            op.locator("textarea.body-param__text").fill(json.dumps(body,ensure_ascii=False))
    if path.endswith("?q=a"):
        op.locator("input").first.evaluate("(el)=>el.removeAttribute('minlength')")
    with page.expect_response(lambda r:r.request.method==method and urlsplit(r.url).path==route.path) as response:
        op.locator("button.execute").click()
    resp=response.value
    resp.finished()
    print("SHOT",role,method,path,resp.status,"expected",code)
    op.locator(".live-responses-table").wait_for()
    page.wait_for_timeout(180)
    top=op.locator(".request-url").first
    bot=op.locator(".live-responses-table").first
    top.evaluate("(e)=>e.scrollIntoView({block:'start'})")
    page.wait_for_timeout(80)
    a=top.bounding_box()
    z=bot.bounding_box()
    clip=dict(x=z["x"]-4,y=max(0,a["y"]-36),width=z["width"]+8,height=min(z["y"]+z["height"]+3,952)-max(0,a["y"]-36))
    name=f"test{len(results):02}.png"
    mask=[bot.locator(".highlight-code")] if path.endswith("/login") and resp.status==200 else []
    page.screenshot(path=out/name,clip=clip,mask=mask,mask_color="#25344a")
    results.append([name,role,method,path,resp.status,code])
    (out/"results.json").write_text(json.dumps(results,ensure_ascii=False))
    op.locator(".opblock-summary-control").click()
    return resp.json() if resp.body() else None
def scenarios():
    root="" if n<11 else "/api/v1" if n==11 else "/api/v2"
    t=root+"/tasks"
    s=t+"/stats" if n<11 else root+"/stats"
    c=call
    c("GET","/")
    if n>=13:c("GET","/health")
    if n==15:
        for d in [5,2,None,0,-1]:
            body={"title":"Срок "+str(d) if d is not None else "Без срока","is_important":True}
            if d is not None:body.update(deadline_at=date(d))
            c("POST",t,201,body)
        c("GET",t+"/today")
        c("GET",s)
        c("GET",s+"/deadlines")
        c("GET",s+"/timing")
        return
    if n==16:
        return roles()
    c("GET",t)
    for q in (["Q1","Q2","Q3","Q4"] if n==10 else ["Q1"]): c("GET",t+"/quadrant/"+q)
    for i in range(1,5 if n==10 else 2): c("GET",t+"/"+str(i))
    c("GET",s)
    c("GET",t+"/status/completed")
    if n==10:c("GET",t+"/status/pending")
    for q in (["проект","сериал","лекция"] if n==10 else ["проект"]):c("GET",t+"/search?q="+q)
    if n==9:return
    if n<=11:
        c("GET",t+"/quadrant/Q7",400)
        c("GET",t+"/999",404)
        c("GET",t+"/status/unknown",404)
        c("GET",t+"/search?q=несуществующее",404)
    body={"title":"Сдать отчёт по API","is_important":True}
    if n==13:body["deadline_at"]=date(5)
    else:body["is_urgent"]=False
    row=c("POST",t,201,body)
    c("POST",t,422,{"title":"","wrong_field":1})
    if n==10:return
    a=t+"/"+str(row["id"])
    c("PUT",a,200,{"deadline_at":date(2)} if n==13 else {"is_urgent":True})
    if n==13:c("GET",s+"/deadlines")
    c("PATCH",a+"/complete")
    c("DELETE",a,204 if n==11 else 200)
    if n==11:
        c("PUT",t+"/1",422,{"title":None})
        c("PATCH",t+"/999/complete",404)
        c("DELETE",a,404)
        c("GET",s)
def roles():
    import asyncio, asyncpg
    t="/api/v2/tasks"
    auth="/api/v2/auth/"
    s="/api/v2/stats"
    passwords={r:secrets.token_urlsafe(15) for r in ["user","admin"]}
    async def promote():
        db=await asyncpg.connect(os.environ["DATABASE_URL"],ssl="require")
        await db.execute("UPDATE public.users SET role='ADMIN' WHERE nickname='admin'")
        await db.close()
    call("GET",t,401)
    for r,pw in passwords.items():
        call("POST",auth+"register",201,{"nickname":r,"email":r+"@example.com","password":pw},r)
    asyncio.run(promote())
    tokens={}
    ids={}
    for r,pw in passwords.items():
        form={"username":r+"@example.com","password":pw}
        token=call("POST",auth+"login",200,form,r)["access_token"]
        tokens[r]={"Authorization":"Bearer "+token}
        page.set_extra_http_headers(tokens[r])
        call("GET",auth+"me",role=r)
        row=call("POST",t,201,{"title":"План "+r,"is_important":True,"deadline_at":date(0)},r)
        ids[r]=row["id"]
    for r,pw in passwords.items():
        page.set_extra_http_headers(tokens[r])
        me=t+"/"+str(ids[r])
        other=t+"/"+str(ids["user" if r=="admin" else "admin"])
        def req(m,path,code=200,body=None):
            return call(m,path,code,body,r)
        for path in [t,t+"/today",t+"/quadrant/Q1",t+"/search?q=План",t+"/status/pending",me,s,s+"/timing",s+"/deadlines"]:
            req("GET",path)
        req("GET",other,200 if r=="admin" else 404)
        req("GET","/api/v2/admin/users",200 if r=="admin" else 403)
        req("PUT",other,404,{"title":"Недоступная запись"})
        req("PATCH",other+"/complete",404)
        req("DELETE",other,404)
        req("PUT",me,200,{"title":"План работы "+r})
        temp=req("POST",t,201,{"title":"Временная задача","is_important":False})
        item=t+"/"+str(temp["id"])
        req("PATCH",item+"/complete")
        req("DELETE",item)
        new=secrets.token_urlsafe(19)
        for old,expected in [("incorrect",400),(pw,200)]:
            req("PATCH",auth+"change-password",expected,{"old_password":old,"new_password":new})
        req("GET",auth+"me",401)
        req("POST",auth+"login",200,{"username":r+"@example.com","password":new})
if n==12:
    sp.run([sys.executable,"test_connection.py"],check=True)
    terminal("env -u DATABASE_URL python test_connection.py","error")
    terminal("python test_connection.py","console")
else:
    server=sp.Popen([sys.executable,"-m","uvicorn","main:app","--port","8000","--no-access-log"])
    time.sleep(3)
    try:
        with sync_playwright() as p:
            b=browser(p)
            try:
                scenarios()
                if n==15:
                    import asyncio,asyncpg
                    async def check():
                        db=await asyncpg.connect(os.environ['DATABASE_URL'],ssl='require')
                        await db.execute("UPDATE tasks SET is_urgent=true,quadrant='Q1' WHERE id=1")
                        for i in range(65):
                            row=await db.fetchrow('SELECT is_urgent,quadrant FROM tasks WHERE id=1')
                            print("TIMER",i*5,dict(row))
                            if not row["is_urgent"] and row["quadrant"]=="Q2":break
                            await asyncio.sleep(5)
                        else:raise RuntimeError("Timer")
                        await db.close()
                    asyncio.run(check())
            except Exception:
                import traceback
                traceback.print_exc()
                if n!=16:page.screenshot(path=out/"debug.png")
                print("DEBUG",page.locator(".opblock.is-open").count())
                if n!=16:print(page.locator(".opblock.is-open").first.inner_text()[:650] if page.locator(".opblock.is-open").count() else page.locator(".opblock-summary-path").all_text_contents())
                raise
            finally:b.close()
    finally:
        server.terminate()
        editor()
if n==12: editor()
assert all(a[-1]==a[-2] for a in results)
