"use strict";
const DB=window.AGRI_EXPO_DATA;
const $=id=>document.getElementById(id);
const cats={smart:"스마트농업",horticulture:"시설원예·온실",hydroponics:"수경·양액재배",machinery:"농기계·로봇·드론",inputs:"종자·농자재",organic:"친환경·유기농",livestock:"축산",food:"농식품·유통",rural:"귀농귀촌·도시농업",general:"종합 농업",festival:"지역 농산물 축제"};
const tones={smart:"#267d54",horticulture:"#498b40",hydroponics:"#238e8b",machinery:"#497ca9",inputs:"#94733d",organic:"#65982e",livestock:"#a46a52",food:"#b17d23",rural:"#8e6fae",general:"#627b69",festival:"#bf6e8f"};
const statNames={confirmed:"확정",planned:"개최 예정",month:"월만 발표",tracking:"일정 미발표"};
const state={view:"dashboard",month:0,search:"",scope:"",category:"",status:""};
const esc=x=>String(x??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"})[c]);
const norm=x=>String(x??"").normalize("NFKC").toLowerCase().replace(/\s+/g,"");
const today=new Intl.DateTimeFormat("sv-SE",{timeZone:"Asia/Seoul"}).format(new Date());
const fromDate=(m,d)=>"2027-"+String(m+1).padStart(2,"0")+"-"+String(d).padStart(2,"0");
const dated=e=>Boolean(e.start&&e.end);
const short=x=>x?x.slice(5).replace(/^0/,"").replace("-0",".").replace("-","."):"";
const fmtDate=e=>dated(e)?(e.start===e.end?short(e.start):short(e.start)+" – "+short(e.end)):e.announcedMonth?Number(e.announcedMonth.slice(5))+"월 · 일자 미정":"일정 미발표";
const fmtTime=s=>s?new Intl.DateTimeFormat("ko-KR",{timeZone:"Asia/Seoul",dateStyle:"medium",timeStyle:"short"}).format(new Date(s))+" KST":"아직 없음";
const chip=e=>'<span class="chip '+esc(e.status)+'">'+esc(statNames[e.status]||e.status)+"</span>";
const tone=e=>tones[e.category]||tones.general;
const sorted=events=>[...events].sort((a,b)=>(a.start||a.announcedMonth||"9999").localeCompare(b.start||b.announcedMonth||"9999")||a.name.localeCompare(b.name,"ko"));
const safeUrl=x=>{try{return ["https:","http:"].includes(new URL(x).protocol)?x:""}catch{return ""}};
function filtered(){
  return sorted(DB.events.filter(e=>{
    const hay=[e.name,e.englishName,e.country,e.region,e.venue,e.host,e.organizer,cats[e.category],...(e.tags||[])].join(" ");
    return (!state.search||norm(hay).includes(norm(state.search)))&&(!state.scope||(e.country==="대한민국"?"local":"global")===state.scope)&&(!state.category||e.category===state.category)&&(!state.status||state.status===e.status);
  }));
}
function status(){
  const a=DB.automation;
  $("updated").textContent="마지막 데이터 변경: "+DB.updatedAt;
  if(!a?.lastRunAt){$("automation-state").textContent="자동 수집 첫 실행 대기";return;}
  $("automation-state").textContent=a.status==="success"?"자동 수집 정상":a.status==="partial"?"일부 출처 미확인":"수집 실패 · 기존 일정 유지";
  $("last-run").textContent="최근 시도 "+fmtTime(a.lastRunAt)+" · 마지막 성공 "+fmtTime(a.lastSuccessfulAt)+" · 신규 "+a.added+" / 변경 "+a.modified+" / 검증 "+a.verified;
}
function stats(){
  const all=DB.events;
  const data=[["전체 박람회",all.length,"국내 "+all.filter(e=>e.country==="대한민국").length+" · 해외 "+all.filter(e=>e.country!=="대한민국").length,""],["일정 확정",all.filter(e=>e.status==="confirmed").length,"공식 날짜 공개","confirmed"],["개최 예정",all.filter(e=>e.status==="planned").length,"잠정 일자 발표","planned"],["일자 미정",all.filter(e=>!dated(e)).length,"월만 발표 · 추적 대상","pending"]];
  $("stats").innerHTML=data.map(([label,n,note,key])=>'<button class="stat" data-stat="'+key+'"><span class="stat-label">'+label+'</span><strong>'+n+'<small> 건</small></strong><small>'+note+"</small></button>").join("");
}
function nav(view,month=state.month){
  state.view=view;state.month=Math.min(11,Math.max(0,month));
  location.hash=view==="month"?"month/"+(state.month+1):view;
  render();
}
function calendarDays(m,events,mini){
  const first=new Date(2027,m,1).getDay(),count=new Date(2027,m+1,0).getDate();
  const cells=["일","월","화","수","목","금","토"].map((d,i)=>'<div class="weekday '+(i===0?"sun":i===6?"sat":"")+'">'+d+"</div>");
  for(let i=0;i<42;i++){
    const day=i-first+1;
    if(day<1||day>count){cells.push('<div class="'+(mini?"mini-day":"day-cell blank")+'"></div>');continue;}
    const key=fromDate(m,day),matches=events.filter(e=>dated(e)&&e.start<=key&&e.end>=key),dayClass=i%7===0?"sun":i%7===6?"sat":"",now=key===today?" today":"";
    if(mini)cells.push('<div class="mini-day '+dayClass+now+(matches.length?" has-event":"")+'" title="'+esc(matches.map(e=>e.name).join(", "))+'">'+day+(matches.length?'<i class="mini-dot"></i>':"")+"</div>");
    else cells.push('<div class="day-cell'+now+'"><span class="day-num '+dayClass+'">'+day+'</span>'+matches.map(e=>'<button class="calendar-event" data-event="'+esc(e.id)+'" style="--tone:'+tone(e)+'" title="'+esc(e.name)+'">'+esc(e.name)+"</button>").join("")+"</div>");
  }return cells.join("");
}
function monthEvents(month,events){
  const first=fromDate(month,1),last=fromDate(month,new Date(2027,month+1,0).getDate());
  return events.filter(e=>dated(e)&&e.start<=last&&e.end>=first);
}
function eventLine(e){return '<button class="event-line" data-event="'+esc(e.id)+'" style="--tone:'+tone(e)+'"><span class="date">'+esc(fmtDate(e))+'</span><span class="event-name" title="'+esc(e.name)+'">'+esc(e.name)+"</span></button>"}
function table(events){
  if(!events.length)return '<div class="empty">조건에 해당하는 박람회가 없습니다.</div>';
  return '<div class="table-scroll"><table class="event-table"><thead><tr><th>박람회</th><th>개최 일정</th><th>국가 · 지역</th><th>산업 분야</th><th>상태</th></tr></thead><tbody>'+events.map(e=>'<tr><td><button class="name-button" data-event="'+esc(e.id)+'">'+esc(e.name)+'</button><span class="sub">'+esc(e.englishName)+'</span></td><td>'+esc(fmtDate(e))+'</td><td>'+esc(e.country)+'<span class="sub">'+esc([e.region,e.venue].filter(Boolean).join(" · "))+'</span></td><td><span class="chip" style="--tone:'+tone(e)+'">'+esc(cats[e.category]||e.category)+'</span></td><td>'+chip(e)+"</td></tr>").join("")+"</tbody></table></div>";
}
function head(title,text,right=""){return '<div class="section-head"><div><h2>'+esc(title)+'</h2><p>'+esc(text)+'</p></div>'+right+"</div>"}
function pending(events){const p=events.filter(e=>!dated(e));return head("일자 미정 박람회 · "+p.length+"건","공식 날짜 발표를 기다리는 행사입니다.")+'<section class="panel" id="pending">'+table(p)+"</section>"}
function legend(){return '<div class="legend">'+Object.entries(cats).map(([k,v])=>'<span><i class="dot" style="--tone:'+tones[k]+'"></i>'+esc(v)+"</span>").join("")+"</div>"}
function render(){
  document.querySelectorAll("[data-view]").forEach(b=>{b.classList.toggle("active",b.dataset.view===state.view);b.setAttribute("aria-pressed",String(b.dataset.view===state.view));});
  const es=filtered();
  $("filters").hidden=state.view==="history"; $("filters").style.display=state.view==="history"?"none":"flex";
  if(state.view==="dashboard"){
    $("content").innerHTML=head("2027년 연간 캘린더","검색 결과 "+es.length+"건 · 월 제목을 선택하면 상세 달력이 열립니다.")+legend()+'<div class="year">'+Array.from({length:12},(_,m)=>{
      const events=monthEvents(m,es);
      return '<article class="month-card"><div class="month-title"><button data-month="'+m+'">'+(m+1)+'월 ↗</button><small>'+events.length+'건</small></div><div class="mini-grid">'+calendarDays(m,events,true)+'</div><div class="month-events">'+(events.length?events.slice(0,4).map(eventLine).join(""):'<div class="empty">등록 일정 없음</div>')+(events.length>4?'<button class="more" data-month="'+m+'">전체 '+events.length+'건 보기</button>':"")+"</div></article>";
    }).join("")+"</div>"+pending(es);
  }else if(state.view==="month"){
    const navButtons='<div class="month-nav"><button class="outline" data-shift="-1" '+(state.month===0?"disabled":"")+'>‹ 이전</button><strong>2027년 '+(state.month+1)+'월</strong><button class="outline" data-shift="1" '+(state.month===11?"disabled":"")+'>다음 ›</button></div>';
    const events=monthEvents(state.month,es);
    $("content").innerHTML=head("월간 개최 일정",events.length+"건의 일정 · 박람회를 선택하면 상세 정보를 확인할 수 있습니다.",navButtons)+legend()+'<div class="calendar-grid">'+calendarDays(state.month,events,false)+'</div>'+head("이번 달 박람회","상세 일정 및 출처")+'<div class="panel">'+table(events)+'</div>';
  }else if(state.view==="list"){
    const industries=es.filter(e=>e.category!=="festival"),festivals=es.filter(e=>e.category==="festival");
    $("content").innerHTML=head("산업 박람회 · "+industries.length+"건","검색 조건에 해당하는 전체 박람회")+'<div class="panel">'+table(industries)+'</div>'+head("지역 농산물 축제 · "+festivals.length+"건","산업 박람회와 구분하여 표시")+'<div class="panel">'+table(festivals)+'</div>';
  }else{
    const changes=[...(DB.changes||[])].sort((a,b)=>Date.parse(b.at)-Date.parse(a.at));
    $("content").innerHTML=head("변경 이력","공식 출처 검증을 통과한 신규 등록 및 변경 전후 기록")+'<div class="panel">'+(changes.length?changes.map(c=>'<details class="change"><summary>'+esc(c.action)+' · '+esc(c.after?.name||c.before?.name||"")+' <span class="sub">'+esc(fmtTime(c.at))+'</span></summary><p>'+esc(c.description||"")+'</p><b>변경 전</b><pre>'+esc(JSON.stringify(c.before,null,2))+'</pre><b>변경 후</b><pre>'+esc(JSON.stringify(c.after,null,2))+"</pre></details>").join(""):'<div class="empty">변경 이력이 없습니다.</div>')+"</div>";
  }
}
function openDetails(id){
  const e=DB.events.find(x=>x.id===id);if(!e)return;
  const rows=[["일정",fmtDate(e)],["국가 / 지역",[e.country,e.region].filter(Boolean).join(" / ")],["장소",e.venue],["분야",cats[e.category]],["주최",e.host],["주관",e.organizer],["태그",(e.tags||[]).join(", ")],["확인일",e.checkedAt],["근거",({official:"공식 출처",secondary:"보조 출처",history:"과거 개최 근거",user:"사용자 입력"})[e.evidence]],["등록 안내",e.registration]];
  const links=[...new Set([e.website,...(e.sources||[])].filter(safeUrl))];
  $("detail-inner").innerHTML='<div class="modal-head"><div><h2>'+esc(e.name)+'</h2><span class="sub">'+esc(e.englishName)+'</span></div><button class="close" id="close-detail" aria-label="닫기">×</button></div><div class="modal-body">'+chip(e)+'<dl class="detail-grid">'+rows.map(([k,v])=>'<div><dt>'+esc(k)+'</dt><dd>'+esc(v||"미확인")+"</dd></div>").join("")+"</dl>"+(e.notes?'<p class="notice">'+esc(e.notes)+"</p>":"")+'<h3>공식 홈페이지 및 확인 출처</h3><div class="sources">'+(links.length?links.map(x=>'<a href="'+esc(x)+'" target="_blank" rel="noopener noreferrer">'+esc(x)+" ↗</a>").join(""):"출처 미확인")+"</div></div>";
  $("detail").showModal(); $("close-detail").onclick=()=>$("detail").close();
}
function download(data,name,type){const blob=new Blob([data],{type});const url=URL.createObjectURL(blob),a=document.createElement("a");a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}
const safeCell=x=>{let s=String(x??"");if(/^[=+\-@\t\r]/.test(s))s="'"+s;return '"'+s.replace(/"/g,'""')+'"'};
const icsEscape=x=>String(x??"").replace(/\\/g,"\\\\").replace(/\r?\n/g,"\\n").replace(/[,;]/g,c=>"\\"+c);
const nextDay=x=>new Date(Date.parse(x+"T12:00:00Z")+86400000).toISOString().slice(0,10).replaceAll("-","");
function exportCsv(){const rows=[["박람회","영문명","국가","지역","시작","종료","장소","상태","확인 날짜","출처"],...filtered().map(e=>[e.name,e.englishName,e.country,e.region,e.start,e.end,e.venue,statNames[e.status],e.checkedAt,(e.sources||[]).join(" | ")])];download("\ufeff"+rows.map(r=>r.map(safeCell).join(",")).join("\r\n"),"AGRI-EXPO-2027.csv","text/csv;charset=utf-8");}
function exportIcs(){const lines=["BEGIN:VCALENDAR","VERSION:2.0","PRODID:-//AGRI EXPO//KO","CALSCALE:GREGORIAN"];for(const e of filtered().filter(dated)){lines.push("BEGIN:VEVENT","UID:"+icsEscape(e.id)+"@agri-expo","DTSTAMP:"+new Date().toISOString().replace(/[-:]|\.\d{3}/g,""),"DTSTART;VALUE=DATE:"+e.start.replaceAll("-",""),"DTEND;VALUE=DATE:"+nextDay(e.end),"SUMMARY:"+icsEscape(e.name),"LOCATION:"+icsEscape(e.venue||e.region),"DESCRIPTION:"+icsEscape((e.sources||[]).join("\n")),"STATUS:"+(e.status==="planned"?"TENTATIVE":"CONFIRMED"),"END:VEVENT");}lines.push("END:VCALENDAR");download(lines.join("\r\n")+"\r\n","AGRI-EXPO-2027.ics","text/calendar;charset=utf-8");}
function start(){
  if(!DB||!Array.isArray(DB.events)){ $("content").textContent="박람회 데이터를 읽지 못했습니다. 압축 파일 전체를 풀었는지 확인하세요.";return;}
  for(const [id,opts] of [["category",cats],["status",statNames]])for(const [k,v] of Object.entries(opts)){const o=document.createElement("option");o.value=k;o.textContent=v;$(id).append(o);}
  for(const id of ["search","scope","category","status"]){$(id).addEventListener(id==="search"?"input":"change",()=>{state[id]=$(id).value;render();});}
  $("reset").onclick=()=>{for(const id of ["search","scope","category","status"]){state[id]="";$(id).value="";}render();};
  document.addEventListener("click",ev=>{
    const b=ev.target.closest("button");if(!b)return;
    if(b.dataset.view)nav(b.dataset.view);
    if(b.dataset.month!==undefined)nav("month",Number(b.dataset.month));
    if(b.dataset.shift!==undefined)nav("month",state.month+Number(b.dataset.shift));
    if(b.dataset.event)openDetails(b.dataset.event);
    if(b.dataset.stat!==undefined){$("reset").click();if(b.dataset.stat==="pending"){nav("dashboard");$("pending")?.scrollIntoView({behavior:"smooth"});}else{state.status=b.dataset.stat;$("status").value=state.status;nav("list");}}
  });
  $("csv").onclick=exportCsv;$("ics").onclick=exportIcs;$("backup").onclick=()=>download(JSON.stringify(DB,null,2),"AGRI-EXPO-2027-backup.json","application/json");$("print").onclick=()=>window.print();
  const onHash=()=>{const [v,m]=location.hash.slice(1).split("/");state.view=["dashboard","month","list","history"].includes(v)?v:"dashboard";if(v==="month"&&Number(m)>=1&&Number(m)<=12)state.month=Number(m)-1;render();};
  window.addEventListener("hashchange",onHash);status();stats();onHash();
}
start();
