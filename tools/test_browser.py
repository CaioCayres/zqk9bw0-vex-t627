"""Run with Python, Playwright and either system Chromium or Playwright Chromium."""
from pathlib import Path
import shutil
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
URL = "https://orbita.test/"
SOURCE = (ROOT / 'index.html').read_text(encoding="utf-8")
# The in-memory fixture has access to the game scope. No debug commands in production.
TEST = r"""
window.regress = () => {save.lang='pt';applyLang();
  const ok=(v,m)=>{if(!v)throw Error(m)};
  const tick=n=>{for(let i=0;i<n*20&&running&&!paused;i++)update(.05)};
  const board=()=>JSON.stringify(planets.map(p=>[p.x,p.y,p.k,p.o,p.t]));
  let maps=0;
  const paint=renderBelts;renderBelts=()=>{};
  for(const plus of [false,true]){
    advanced=plus;
    for(let i=0;i<LV.length;i++){
      const level=campaignLevel(i);
      for(const wide of [false,true])for(const homeSeed of [1,5,7,8]){
        const l={...level,wide,homeSeed};
        cur=l;gen(l);maps++;
        ok(connected(),'disconnected '+i);
        ok(l.obj!=='hold'||(l.goal<planets.length&&l.txt.includes(String(l.goal))),'goal '+i);
        ok(l.obj!=='core'||planets.some(p=>p.k==='core'),'core '+i);
        if(i<3&&!plus)ok(nearN(1).length,'missing tutorial target '+i);
      }
    }
  }
  renderBelts=paint;advanced=false;
  for(const [i,goal] of [[34,11],[46,15],[70,27],[72,19],[76,23],[78,23],[82,23],[91,22],[94,17]]){
    brief(i-1);
    ok($('bInfo').textContent.includes(goal+' planetas'),'brief '+i);
    $('bStart').click();
    ok(cur.goal===goal&&objText().includes('/'+goal),'actual '+i);
  }
  brief(0);$('bStart').click();
  const a=homeP(),b=nearN(3).find(p=>inReach(p,a));
  b.o=2;b.t=20;send(a,b,20);send(b,a,5);tick(28);
  ok(!fleets.length,'duel survivor stuck');
  home();brief(15);$('bStart').click();cur.aiOff=true;
  const src=homeP(),dst=planets.find(p=>p.orb);
  dst.x=src.x;dst.y=src.y+.1;dst.orb=null;mode=1;act(src,dst);
  dst.x=1-src.x;dst.y=1-src.y;tick(4);
  ok(!fleets.length&&routes.get(src)?.waiting,'route launched out of range');
  dst.x=src.x;dst.y=src.y+.1;tick(3);ok(fleets.length||dst.o===1,'route failed to resume');
  for(let i=0;i<20;i++){
    brief(104);$('bStart').click();tick(20);ok(world.emp.phase===1,'premature royal guard');
  }
  for(let i=0;i<10;i++){
    brief(3);$('bStart').click();tick(125);
    ok(!running&&$('eTitle').textContent==='Derrota','idle victory');
  }
  home();save.up.prod=9;save.ts=.7;
  startLeague(false);const initial=board();
  ok(TS()===.5625&&up.prod===0,'unfair bonus');
  retry();ok(initial===board(),'different arena');
  tick(2);end(true);const record=weekTable().best;
  ok(record>0&&up.prod===9,'lost upgrade or time');
  leagueScreen();$('scoreCode').value='ORB-L1|'+monday()+'|12000|Vega';$('addTime').click();
  ok(weekTable().peers.length===1,'score import');
  $('scoreCode').value='ORB-L1|'+monday()+'|0|Oops';$('addTime').click();
  ok(weekTable().peers.length===1,'invalid time accepted');
  ok(isWeekend(new Date(2026,0,3))&&!isWeekend(new Date(2026,0,5)),'weekend');
  start(leagueCfg(monday(),true));tick(1);end(true);ok(weekTable().weekend,'weekend');
  startDaily();tick(1);end(true);ok(save.daily.best[dayKey()],'daily');
  startSurv();tick(50);ok(world.wave>0,'no wave');
  home();$('skGo').click();const sk=board();retry();ok(board()===sk,'skirmish replay');
  home();brief(104);$('bStart').click();tick(1);end(true);
  ok(save.unl===105&&save.owned.planet.includes('boss6'),'end campaign');
  levels();$('switchCampaign').click();ok(advanced,'locked plus');
  brief(0);$('bStart').click();tick(1);end(true);
  ok(save.plus.unl===1&&save.unl===105&&save.stars[104],'separate progress');
  const backup=cleanSave(JSON.parse(decodeURIComponent(escape(atob(bkCode().slice(5))))));
  ok(backup.plus.unl===1&&backup.league.best===record&&backup.up.prod===9,'backup');
  /* metas somam entre tentativas e nunca tiram estrelas antigas */
  advanced=false;save.goals=[];save.stars[20]=2;ok(bits(goalMask(save,20))===2,'legacy stars');
  curIdx=20;start(campaignLevel(20));el=1e4;cur.lost=true;report.lost=99;report.abilities=9;report.routes=9;end(true);
  ok(save.stars[20]===2&&save.goals[20]===3,'goals lost');
  LV.forEach((l,i)=>ok(chalOf(i)&&chalOf(i).t,'challenge '+i));
  /* melhorias da sobrevivência valem só na partida */
  const saved=JSON.stringify(save.up);startSurv();world.wave=3;world.waveT=.01;update(.05);
  ok(paused&&$('pkList').children.length===3,'no upgrade offer');
  for(const x of PERKS)x.go();ok(up.prod===save.up.prod+3,'upgrade not applied');
  $('pkList').children[0].click();ok(!paused&&cur.perks.length===1,'upgrade stuck');
  end(false,'');home();ok(JSON.stringify(save.up)===saved&&up===save.up,'upgrade leaked to save');
  /* comandantes: valem na campanha, nunca em modos de disputa igual, e não mexem no inimigo */
  for(const c of CMDS){save.cmd=c.k;save.unl=c.u-1;ok(!cmdPick(),'locked commander '+c.k);save.unl=105;
    brief(20);$('bStart').click();const e=planets.find(p=>p.o===2),me=homeP();ok(cm===c,'commander '+c.k);
    const mine=[speedOf(me,1),capAs(me,1),armorAs(me,1),rateAs(me,1)],foe=[speedOf(e,2),capAs(e,2),armorAs(e,2),rateAs(e,2)];
    cm=CM0;ok(foe.join()===[speedOf(e,2),capAs(e,2),armorAs(e,2),rateAs(e,2)].join(),'enemy changed '+c.k);
    ok(c.loot||c.en>1||mine.join()!==[speedOf(me,1),capAs(me,1),armorAs(me,1),rateAs(me,1)].join(),'no effect '+c.k);
    startDaily();ok(cm===CM0,'daily commander');startLeague(false);ok(cm===CM0,'league commander')}
  save.cmd='';home();
  /* o menu cresce com as vitórias e nunca some para quem já abriu */
  {const u=save.unl,w=save.stats.wins,c=save.coins,m=save.menu,vis=()=>MENU.filter(k=>!$(k).hidden).length;
    save.menu=[];save.coins=0;save.unl=save.stats.wins=0;home();ok(vis()===0&&!$('hSet').hidden,'menu for a new player');
    save.unl=1;home();ok(vis()===2,'menu after the first win');save.unl=3;home();ok(vis()===5,'full menu');
    save.unl=0;save.menu=['hCol'];home();ok(!$('hCol').hidden,'opened tile vanished');save.unl=u;save.stats.wins=w;save.coins=c;save.menu=m;home()}
  /* conjuntos: preço com desconto, compra das peças que faltam e uso das três */
  {const o=JSON.stringify(save.owned),e={...save.eq},g=save.gems;for(const S of SETS)for(const k of SET_T)ok(itemsOf(k).some(i=>i.k===S[k]),'set piece missing '+S.n);
    save.gems=151;collection('set');const b=()=>document.querySelector('[data-setk="0"]');ok(setPrice(SETS[0])===152&&b().disabled,'set price');
    save.gems=152;collection('set');b().click();ok(save.gems<152&&SET_T.every(k=>save.eq[k]===SETS[0][k]&&save.owned[k].includes(SETS[0][k])),'set purchase');
    for(const k in ART)for(const u of[0,.3,.99]){ART[k].f(X,20,u)}for(const k in HULL)HULL[k].f(X,9,'#3ec6ff',.4);for(const k in WAKE)WAKE[k](X,9,1.7);
    ok(cleanSave(JSON.parse(JSON.stringify(save))).eq.planet==='azulejo','skin survives the save');save.owned=JSON.parse(o);save.eq=e;save.gems=g;home()}
  /* etiquetas de frota: a soma se mantém e nenhuma cobre o número de um planeta */
  {brief(51);$('bStart').click();tick(20);draw(0);const n=l=>l.reduce((s,f)=>s+f.n,0),g=fleetLabels(12,16);
    ok(n(g)===n(fleets),'fleet labels lost troops');home()}
  /* sair do app pausa a partida */
  brief(20);$('bStart').click();Object.defineProperty(document,'hidden',{configurable:true,get:()=>true});
  document.dispatchEvent(new Event('visibilitychange'));ok(paused&&!$('vPause').hidden,'no auto pause');home();
  return maps;
};
"""

PEEK = """window.peek=()=>({view:VIEWS.find(v=>!$(v).hidden)||'',running,paused,frac,mode,targeting});
window.setup=()=>{save.tut={0:1,1:1,2:1};save.unl=5;brief(4)};window.fill=()=>{energy=ENERGY_MAX};"""

def keyboard(page):
    """PC: real key presses drive the same buttons the player can touch."""
    page.set_viewport_size({"width":1366,"height":768})
    def key(k,**want):
        page.keyboard.press(k)
        state=page.evaluate("peek()")
        for name,value in want.items():
            assert state[name]==value,(k,name,state)
    key("Enter",running=True);key("Escape",view="vPause")
    page.locator("#pMenu").click()
    page.evaluate("setup()")
    key("Escape",view="vLevels");key("Escape",view="vPlay");key("Escape",view="vHome")
    page.evaluate("setup()")
    key("Enter",running=True,paused=False,view="")
    page.evaluate("fill()")
    key("1",targeting="shield");key("Escape",targeting=None,paused=False)
    key("2",targeting="shock");key("2",targeting=None);key("3",targeting="freeze");key("3",targeting=None)
    key("q",frac=1);key("q",frac=.5);key("e",mode=1);key("q",frac=.5);key("e",mode=0)
    key("Space",paused=True,view="vPause");key("q",frac=.5);key("Space",paused=False,view="")
    key("Escape",paused=True);key("Escape",paused=False)
    page.locator("#bPause").click()
    key("Space",paused=False,view="")
    # a button that kept the focus after a click must not swallow the pause key
    page.locator("#ab-shield").click();key("Space",paused=True,view="vPause");key("Enter",paused=False)
    page.keyboard.press("Escape");page.locator("#pMenu").click();page.locator("#hSet").click()
    page.locator("#bkTxt").click();page.keyboard.type("q 1 e");key("Enter",view="vSet")
    assert page.locator("#bkTxt").input_value()=="q 1 e\n"
    key("Escape",view="vSet");key("Escape",view="vHome")

CLICK = """window.lab=(k=1)=>{save.tut={0:1,1:1,2:1};save.unl=40;save.coins=0;brief(k===1?4:40);$('bStart').click();cur.aiOff=true;const h=homeP();h.t=500;draw(0);
  return at2(h)};
window.me=()=>at2(homeP());window.prep=lv=>{const h=homeP();h.t=500;if(lv!=null)h.lv=lv};window.noFleets=()=>{fleets.length=0};window.goHome=()=>home();
window.target=()=>at2(planets.filter(p=>p.o!==1&&inReach(homeP(),p)&&!blocked(homeP(),p))[0]);window.zoomIn=()=>{camHome(ZMAX);return at2(homeP())};
window.setLang=l=>{save.lang=l;applyLang()};
window.at2=p=>{const q=toScr(px(p),py(p)),r=C.getBoundingClientRect();return{x:q.x+r.left,y:q.y+r.top,r:rad(p)*cam.z}};
window.st=()=>{draw(0);const r=C.getBoundingClientRect(),u=upBox&&toScr(upBox.x,upBox.y);
  return{sel:!!tapSel,lv:homeP().lv||0,fleets:fleets.length,ox:cam.ox,box:u&&{x:u.x+r.left,y:u.y+r.top,w:upBox.w*cam.z,h:upBox.h*cam.z}}};
window.empty=()=>{const r=C.getBoundingClientRect();for(let y=60;y<VH-60;y+=8)for(let x=60;x<VW-60;x+=8)
  if(planets.every(p=>{const q=toScr(px(p),py(p));return Math.hypot(q.x-x,q.y-y)>rad(p)*cam.z+45})&&!(upBox&&Math.hypot(toScr(upBox.x,upBox.y).x-x,toScr(upBox.x,upBox.y).y-y)<upBox.w*cam.z/2+20))return{x:x+r.left,y:y+r.top}};
window.wins=(coins,lvls)=>{save.coins=coins;for(const u of UPS)save.up[u.k]=lvls;brief(5);$('bStart').click();end(true);const b=$('eResearch');return{hidden:b.hidden,txt:b.textContent}};"""

def clicks(page):
    """Upgrade button, clearing the selection on empty space, and mouse precision."""
    for w,h in [(1366,768),(1920,1080),(390,844),(320,568),(844,390)]:
        page.set_viewport_size({"width":w,"height":h})
        page.evaluate("lab()");page.wait_for_timeout(500);home=page.evaluate("me()");m=page.mouse;st=lambda:page.evaluate("st()")
        m.click(home["x"],home["y"]);s=st()
        assert s["sel"] and s["box"] and s["box"]["h"]>=34,(w,s)
        b=s["box"];assert b["x"]-b["w"]/2>=0 and b["x"]+b["w"]/2<=w,(w,b)
        m.click(b["x"],b["y"]);s=st();assert s["lv"]==1 and not s["fleets"],(w,s)
        # tapping the planet twice keeps working, with a finger too
        page.evaluate("prep()");page.touchscreen.tap(home["x"],home["y"]);assert st()["sel"]
        b=st()["box"];page.touchscreen.tap(b["x"],b["y"]);assert st()["lv"]==2
        page.evaluate("prep(0)");m.click(home["x"],home["y"]);m.click(home["x"],home["y"]);assert st()["lv"]==1
        # empty space: a still click, a click that slips, a drag on a map that cannot move
        for dx in (0,14,60):
            m.click(home["x"],home["y"]);assert st()["sel"],(w,dx)
            e=page.evaluate("empty()");assert e,w
            m.move(e["x"],e["y"]);m.down();m.move(e["x"]+dx,e["y"],steps=4);m.up()
            assert not st()["sel"],(w,dx)
        assert not st()["fleets"]
        # drag still sends troops
        t=page.evaluate("target()")
        m.move(home["x"],home["y"]);m.down();m.move(t["x"],t["y"],steps=8);m.up();assert st()["fleets"]==1,w
        # mouse just outside a planet is empty space; the finger keeps its slack
        page.evaluate("noFleets()");x,y=home["x"],home["y"]+max(home["r"]+9,20)
        m.click(x,y);assert not st()["sel"],w
        if y<h-2 and home["r"]+9<home["r"]+14:page.touchscreen.tap(x,y);assert st()["sel"],w
        page.evaluate("goHome()")
    # a real drag of a big map keeps the selection
    page.set_viewport_size({"width":390,"height":844});page.evaluate("lab(2)");page.wait_for_timeout(500)
    home=page.evaluate("zoomIn()");page.mouse.click(home["x"],home["y"]);a=page.evaluate("st()");assert a["sel"]
    e=page.evaluate("empty()");m.move(e["x"],e["y"]);m.down()
    dx=-150 if e["x"]>195 else 150
    m.move(e["x"]+dx,e["y"]+100,steps=6);m.move(e["x"]-dx,e["y"]-100,steps=6);page.wait_for_timeout(450);m.up()
    b=page.evaluate("st()");assert b["ox"]!=a["ox"] and b["sel"],(a,b)
    page.evaluate("goHome()")
    # research reminder after a win
    for lang,word in (("pt","melhorar"),("en","Upgrade available"),("es","mejorar")):
        page.evaluate("l=>setLang(l)",lang)
        r=page.evaluate("wins(500,0)");assert not r["hidden"] and word in r["txt"],r
    assert page.evaluate("wins(9e5,10)")["hidden"]

def language(new_page):
    """English is the default; a save from before that change stays in Portuguese."""
    page=new_page(SOURCE)
    play=lambda p:p.locator("#primaryText").inner_text().lower()
    assert page.evaluate("document.documentElement.lang")=="en" and play(page)=="start training",play(page)
    pick=lambda l:page.locator(f"[data-lang={l}]").click()
    assert not page.locator("[data-lang=en]").is_visible()
    pick("es")
    assert page.evaluate("document.documentElement.lang")=="es-419" and play(page)=="comenzar entrenamiento",play(page)
    page.reload();assert play(page)=="comenzar entrenamiento"
    pick("pt")
    assert page.evaluate("document.documentElement.lang")=="pt-BR" and play(page)=="começar treinamento"
    page.reload();assert play(page)=="começar treinamento"
    pick("en");page.reload();assert play(page)=="start training"
    for old,want in (({"unl":3,"ecoV":3},"pt-BR"),({"unl":3,"ecoV":3,"lang":"en"},"en"),({"unl":3,"ecoV":3,"lang":"es"},"es-419"),({"unl":3,"ecoV":3,"lang":"xx"},"pt-BR")):
        page.evaluate("d=>{window.dispatchEvent(new Event('x'));Storage.prototype.setItem.call(localStorage,'orbita2',JSON.stringify(d));Storage.prototype.setItem=()=>{}}",old)
        page.reload();assert page.evaluate("document.documentElement.lang")==want,(old,want)
        assert page.locator("[data-lang]:visible").count()==0
    page.close()

def check():
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        errors = []
        def new_page(source):
            page = browser.new_page(has_touch=True)
            page.on("pageerror", lambda err: errors.append(str(err)))
            page.route("**/*",lambda r: r.fulfill(content_type="text/html",body=source)
                       if r.request.url==URL else r.abort())
            page.goto(URL)
            return page

        page=new_page(SOURCE)
        for w,h in [(320,568),(360,640),(390,844),(844,390),(1366,768),(1920,1080)]:
            page.set_viewport_size({"width":w,"height":h})
            page.locator("#hPlay").click()
            page.wait_for_timeout(180)
            board=page.locator("#c").bounding_box()
            help_box=page.locator("#tutBox").bounding_box()
            assert board and help_box and board["height"]>=165
            assert (board["x"]+board["width"] <= help_box["x"]+1 or
                    board["y"]+board["height"] <= help_box["y"]+1), (w, h)
            page.locator("#minTut").click()
            page.locator("#bPause").click()
            page.locator("#pMenu").click()
        page.close()
        marker='home();requestAnimationFrame(loop);'
        page=new_page(SOURCE.replace(marker,'home();'+TEST))
        count=page.evaluate("regress()")
        assert count==1680
        page.close()
        page=new_page(SOURCE.replace(marker,'home();'+CLICK));clicks(page);page.close()
        language(new_page)
        keyboard(new_page(SOURCE.replace(marker,PEEK+marker)))
        assert not errors,errors
        print(f'[PASS] {count} maps, 6 viewports, combat, routes, objectives, bosses, modes, saves, languages and keyboard')
        browser.close()

if __name__ == '__main__':
    check()
