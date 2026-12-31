#!/usr/bin/env python3
"""Conservative, deterministic 2027 official-source monitor. No API key needed."""
from __future__ import annotations
import argparse, copy, hashlib, json, re, sys, time, unicodedata
from datetime import date, datetime, timezone, timedelta
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit, urldefrag
from urllib.request import Request, urlopen, build_opener, HTTPRedirectHandler
from urllib.robotparser import RobotFileParser

ROOT = Path(__file__).resolve().parents[1]
KST = timezone(timedelta(hours=9))
AGRI = re.compile(r"농업|농산|농기계|스마트팜|시설원예|화훼|종자|축산|농식품|귀농|원예|식품|수경|horticultur|agricultur|agritech|agri[- ]|farm|greenhouse|hydroponic|seed|livestock|fresh produce|fruit|flori|vegetable|organic food|food (?:expo|fair|show)|ipm essen|agrar", re.I)
EXPO = re.compile(r"박람회|전시회|엑스포|페어|산업전|expo|exhibition|trade fair|trade show|messe|show|logistica|greentech|ipm essen|agritechnica", re.I)
CATEGORIES = {"smart","horticulture","hydroponics","machinery","inputs","organic","livestock","food","rural","general","festival"}
UA = "AgriExpoCalendarBot/1.0"
MAX_BYTES = 3_000_000

def norm(s):
    return "".join(c for c in unicodedata.normalize("NFKC", str(s)).casefold().replace("2027","") if c.isalnum())

def host(url):
    return (urlsplit(url).hostname or "").lower().removeprefix("www.")

def allowed(url, domains):
    p = urlsplit(url)
    return p.scheme == "https" and not p.username and not p.password and p.port in (None,443) and host(url) in domains

def iso(value):
    if not isinstance(value,str) or not re.match(r"^2027-\d{2}-\d{2}(?:$|T)",value):
        raise ValueError("2027년 명시 날짜 필요")
    return date.fromisoformat(value[:10]).isoformat()

def dates(start,end):
    start,end = iso(start),iso(end)
    if end < start or (date.fromisoformat(end)-date.fromisoformat(start)).days > 60:
        raise ValueError("날짜 범위 검토 필요")
    return start,end

class Page(HTMLParser):
    def __init__(self, html):
        super().__init__(convert_charrefs=True)
        self.parts=[]; self.links=[]; self.json=[]; self.script=None; self.skip=0; self.link=None
        self.feed(html)
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=="script":
            self.skip+=1
            self.script=[] if "ld+json" in a.get("type","") else None
        elif tag=="style": self.skip+=1
        elif tag=="a" and a.get("href"): self.link=[a["href"],[]]
    def handle_endtag(self,tag):
        if tag=="script":
            if self.script is not None:
                try: self.json.append(json.loads("".join(self.script)))
                except ValueError: pass
            self.script=None; self.skip=max(0,self.skip-1)
        elif tag=="style": self.skip=max(0,self.skip-1)
        elif tag=="a" and self.link:
            self.links.append((self.link[0]," ".join(self.link[1])))
            self.link=None
    def handle_data(self,data):
        if self.script is not None: self.script.append(data)
        elif not self.skip:
            self.parts.append(data)
            if self.link: self.link[1].append(data)
    @property
    def text(self): return re.sub(r"\s+"," "," ".join(self.parts)).strip()

def nodes(value):
    if isinstance(value,list):
        for item in value: yield from nodes(item)
    elif isinstance(value,dict):
        t=value.get("@type",[])
        if isinstance(t,str): t=[t]
        if any(str(i).rsplit("/",1)[-1].endswith("Event") for i in t): yield value
        for k,v in value.items():
            if k not in ("superEvent","subEvent","location","organizer","performer"): yield from nodes(v)

class SafeRedirect(HTTPRedirectHandler):
    def __init__(self,domains): self.domains=domains
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        if not allowed(newurl,self.domains): raise ValueError("허용되지 않은 리다이렉트")
        return super().redirect_request(req,fp,code,msg,headers,newurl)

class Fetcher:
    def __init__(self): self.cache={}; self.robots={}
    def get(self,url,domains):
        if not allowed(url,domains): raise ValueError("공식 허용 도메인 아님")
        if url in self.cache: return self.cache[url]
        origin=f"https://{urlsplit(url).netloc}"
        opener=build_opener(SafeRedirect(domains))
        if origin not in self.robots:
            parser=RobotFileParser()
            try:
                with opener.open(Request(origin+"/robots.txt",headers={"User-Agent":UA}),timeout=10) as r:
                    parser.parse(r.read(200_000).decode("utf-8","replace").splitlines())
            except Exception as e:
                if getattr(e,"code",None)==404: parser.parse([])
                else: raise ValueError("robots.txt 확인 실패") from e
            self.robots[origin]=parser
        if not self.robots[origin].can_fetch(UA,url): raise ValueError("robots.txt 수집 제한")
        delay=self.robots[origin].crawl_delay(UA) or 1
        if delay>10: raise ValueError("crawl-delay 과다")
        time.sleep(max(delay,1))
        with opener.open(Request(url,headers={"User-Agent":UA,"Accept":"text/html,application/xhtml+xml"}),timeout=20) as r:
            if not allowed(r.geturl(),domains): raise ValueError("공식 출처 아님")
            if "html" not in r.headers.get("Content-Type","").lower(): raise ValueError("HTML 이외 자료")
            raw=r.read(MAX_BYTES+1)
            if len(raw)>MAX_BYTES: raise ValueError("페이지 크기 제한")
            result=Page(raw.decode(r.headers.get_content_charset() or "utf-8","replace"))
        self.cache[url]=result
        return result

def category(name):
    for key,pattern in [("horticulture",r"원예|온실|화훼|horticultur|greenhouse|flori|greentech|ipm"),("smart",r"스마트|agritech|smart farm"),("machinery",r"농기계|machinery|agritechnica"),("livestock",r"축산|livestock"),("inputs",r"종자|seed"),("food",r"식품|농식품|fruit|food|logistica")]:
        if re.search(pattern,name,re.I): return key
    return "general"

def candidate(name,start,end,url,source,venue="",status="confirmed",region="",country="",event_id=""):
    start,end=dates(start,end)
    return {"name":name.strip(),"start":start,"end":end,"url":url,"country":country or source.get("country",""),"region":region or source.get("region",""),"venue":venue or source.get("venue",""),"status":status,"category":source.get("category") or category(name),"id":event_id or source.get("id",""),"displayName":source.get("displayName",""),"englishName":source.get("englishName","")}

def rule_candidates(page,url,source):
    results=[]
    if source.get("pattern"):
        matches=list(re.finditer(source["pattern"],page.text,re.I))
        if not matches: raise ValueError("공식 날짜 문구 추출 실패")
        for m in matches:
            g=m.groupdict()
            def fmt(prefix):
                y=g.get(prefix+"y") or g.get("y")
                mo=g.get(prefix+"m") or g.get("m")
                d=g.get(prefix+"d")
                if mo and mo.isalpha(): mo=datetime.strptime(mo[:3],"%b").month
                return date(int(y),int(mo),int(d)).isoformat()
            results.append(candidate(source["name"],fmt("s"),fmt("e"),url,source,status=source.get("status","confirmed")))
    else:
        aliases={norm(x) for x in source.get("aliases",[]) + ([source["name"]] if source.get("name") else [])}
        for row in nodes(page.json):
            name=row.get("name")
            if not isinstance(name,str): continue
            if aliases:
                if norm(name) not in aliases: continue
            elif not (AGRI.search(name) and EXPO.search(name)): continue
            event_status=str(row.get("eventStatus","")).rsplit("/",1)[-1]
            if event_status not in ("","EventScheduled","EventRescheduled"): continue
            if event_status=="EventRescheduled" and not row.get("startDate"): continue
            loc=row.get("location") or {}
            if not isinstance(loc,dict): continue
            addr=loc.get("address") or {}
            if not isinstance(addr,dict): addr={}
            venue=loc.get("name") or ""
            if not isinstance(venue,str): venue=""
            region=source.get("region") or addr.get("addressLocality") or ""
            if not isinstance(region,str): region=""
            try:
                results.append(candidate(name,row.get("startDate"),row.get("endDate"),url,source,venue=venue,region=region))
            except (ValueError,TypeError): continue
    return results

def collect(config,fetch):
    found=[]; reports=[]
    for source in config["sources"]:
        url=source["url"]; domains={x.lower().removeprefix("www.") for x in source["domains"]}
        try:
            page=fetch.get(url,domains)
            rows=rule_candidates(page,url,source)
            errors=[]; checked=1
            if source.get("discover"):
                links=[]
                for href,label in page.links:
                    child=urldefrag(urljoin(url,href))[0]
                    if child!=url and child not in links and allowed(child,domains) and AGRI.search(label+" "+child) and EXPO.search(label+" "+child) and re.search(source["linkPattern"],urlsplit(child).path): links.append(child)
                for child in links[:source.get("limit",12)]:
                    try:
                        checked+=1
                        rows.extend(rule_candidates(fetch.get(child,domains),child,source))
                    except Exception as exc: errors.append(f"{child}: {type(exc).__name__}: {exc}")
            found.extend(rows)
            reports.append({"url":url,"status":"verified" if rows else "unverified","verified":len(rows),"pages":checked,"warnings":errors})
        except Exception as exc:
            reports.append({"url":url,"status":"failed","verified":0,"error":f"{type(exc).__name__}: {exc}"})
    return found,reports

def matching(events,c):
    if c["id"]:
        exact=[e for e in events if e["id"]==c["id"]]
        if exact: return exact
    same=[e for e in events if norm(e["country"])==norm(c["country"]) and norm(c["name"]) in {norm(e["name"]),norm(e["englishName"])}]
    if len(same)>1:
        return [e for e in same if norm(e["region"])==norm(c["region"])] or same
    return same

def merge(db,candidates,at):
    result=copy.deepcopy(db); events=result["events"]; warnings=[]
    groups={}
    for c in candidates:
        if not c["country"] or not c["name"] or c["category"] not in CATEGORIES: continue
        matches=matching(events,c)
        if len(matches)>1:
            warnings.append(f"중복 후보: {c['name']}"); continue
        if matches and c["id"] and c["id"]!=matches[0]["id"]:
            warnings.append(f"ID 충돌: {c['name']}"); continue
        if matches and not c["id"] and matches[0]["region"] and c["region"] and norm(c["region"])!=norm(matches[0]["region"]):
            warnings.append(f"동일 행사명 다른 지역: {c['name']}"); continue
        if matches and norm(c["country"])!=norm(matches[0]["country"]):
            warnings.append(f"국가 충돌: {c['name']}"); continue
        key=matches[0]["id"] if matches else c["id"] or "auto-"+hashlib.sha256((norm(c["name"])+"|"+norm(c["country"])+"|"+norm(c["region"])).encode()).hexdigest()[:16]
        groups.setdefault(key,[]).append(c)
    added=modified=0; verified=0
    for key,rows in groups.items():
        if len({(r["start"],r["end"],r["status"]) for r in rows})>1:
            warnings.append(f"공식 출처 일정 충돌: {rows[0]['name']}"); continue
        c=rows[0]; old=next((e for e in events if e["id"]==key),None)
        if old and old["status"]=="confirmed" and c["status"]!="confirmed":
            warnings.append(f"확정 일정의 하향 변경 보류: {old['name']}"); continue
        if not old and not c["id"] and any(norm(e["country"])==norm(c["country"]) and any(
                a and b and min(len(a),len(b))>=7 and (a in b or b in a)
                for a in (norm(e["name"]),norm(e["englishName"])) for b in (norm(c["name"]),norm(c["displayName"]),norm(c["englishName"])))
                for e in events):
            warnings.append(f"유사 이름 중복 검토: {c['name']}"); continue
        if not old and not c["region"]:
            warnings.append(f"지역 미확인 신규 후보: {c['name']}"); continue
        venues={r["venue"] for r in rows if r["venue"]}
        if len(venues)>1:
            warnings.append(f"장소 충돌: {c['name']}"); continue
        before=copy.deepcopy(old)
        row=copy.deepcopy(old) if old else {
            "id":key,"name":c["displayName"] or c["name"],"englishName":c["englishName"] or (c["name"] if c["country"]!="대한민국" else ""),
            "country":c["country"],"region":c["region"],"start":"","end":"","announcedMonth":"","venue":"",
            "category":c["category"],"tags":[],"host":"","organizer":"","cycle":"","website":c["url"],"registration":"",
            "status":"tracking","priority":"normal","evidence":"official","sources":[],"checkedAt":"","notes":"공식 웹페이지 자동 수집"
        }
        row.update(start=c["start"],end=c["end"],announcedMonth="",status=c["status"],evidence="official")
        if venues: row["venue"]=next(iter(venues))
        row["sources"]=list(dict.fromkeys(row["sources"]+[r["url"] for r in rows]))
        row["checkedAt"]=at[:10]
        fields=[k for k in row if k!="checkedAt" and (before is None or row[k]!=before[k])]
        if old: events[events.index(old)]=row
        else: events.append(row)
        verified+=1
        if fields:
            action="수정" if before else "추가"
            added+=not bool(before); modified+=bool(before)
            result["changes"].insert(0,{"id":hashlib.sha256((at+key+action).encode()).hexdigest()[:24],"at":at,"action":action,"before":before,"after":row,"description":"공식 출처 자동 검증: "+", ".join(fields)})
    if added or modified: result["updatedAt"]=at[:10]
    return result,{"added":added,"modified":modified,"verified":verified,"warnings":warnings}

def read_json(path): return json.loads(path.read_text(encoding="utf-8"))
def atomic(path,data):
    tmp=path.with_suffix(path.suffix+".tmp")
    tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    tmp.replace(path)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--dry-run",action="store_true")
    args=parser.parse_args()
    db=read_json(ROOT/"data/events.json")
    config=read_json(ROOT/"data/sources.json")
    at=datetime.now(KST).isoformat(timespec="seconds")
    found,reports=collect(config,Fetcher())
    result,summary=merge(db,found,at)
    failures=sum(r["status"]!="verified" or bool(r.get("warnings")) for r in reports)
    state="failed" if not summary["verified"] else "partial" if failures or summary["warnings"] else "success"
    previous=db.get("automation",{})
    result["automation"]={"lastRunAt":at,"lastSuccessfulAt":at if summary["verified"] else previous.get("lastSuccessfulAt",""),"status":state,"added":summary["added"],"modified":summary["modified"],"verified":summary["verified"],"sourceCount":len(reports),"unverifiedSourceCount":failures}
    report={"at":at,"status":state,**summary,"sources":reports}
    print(json.dumps(report,ensure_ascii=False,indent=2))
    if not args.dry_run:
        atomic(ROOT/"data/events.json",result)
        atomic(ROOT/"data/latest-run.json",report)
    # Failures are reported explicitly; still publish the last verified dataset.
    return 0

if __name__=="__main__": sys.exit(main())
