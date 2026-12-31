import copy
import json
import unittest
from pathlib import Path
from scripts.update_events import Page, rule_candidates, merge, candidate, dates, allowed, collect

ROOT=Path(__file__).resolve().parents[1]
DB=json.loads((ROOT/"data/events.json").read_text())
# Keep a stable duplicate-add fixture regardless of persisted daily updates.
DB["events"]=[e for e in DB["events"] if e["id"] not in {"greentech-americas","ipm-essen","fruit-logistica"}]
CONFIG=json.loads((ROOT/"data/sources.json").read_text())
AT="2026-12-31T09:15:00+09:00"

class TestUpdate(unittest.TestCase):
    def rule(self, id):
        return next(x for x in CONFIG["sources"] if x.get("id")==id)
    def test_original(self):
        self.assertGreaterEqual(len(DB["events"]),47)
        self.assertEqual(len({e["id"] for e in DB["events"]}),len(DB["events"]))
    def test_greentech(self):
        s=self.rule("greentech")
        p=Page("<p>Join us on 15 - 16 - 17 June 2027 at RAI Amsterdam</p>")
        cs=rule_candidates(p,s["url"],s)
        self.assertEqual((cs[0]["start"],cs[0]["end"]),("2027-06-15","2027-06-17"))
    def test_kfarm_location_separated(self):
        p=Page("<p>대구 케이팜 : 2027. 6. 17(목) – 19(토)</p><p>수원 케이팜 : 2027. 11. 11(목) - 13(토)</p>")
        for id,expected in [("kfarm-daegu","2027-06-17"),("kfarm-suwon","2027-11-11")]:
            s=self.rule(id)
            self.assertEqual(rule_candidates(p,s["url"],s)[0]["start"],expected)
    def test_new_then_no_duplicate(self):
        s=self.rule("greentech-americas")
        cs=rule_candidates(Page("<p>taking place on 9 - 10 - 11 March 2027!</p>"),s["url"],s)
        first,r=merge(DB,cs,AT)
        self.assertEqual(r["added"],1)
        self.assertEqual(len(first["events"]),len(DB["events"])+1)
        second,r=merge(first,cs,AT)
        self.assertEqual(r["added"],0)
        self.assertEqual(second["events"],first["events"])
    def test_changed_dates_and_stable_id(self):
        s=self.rule("greentech")
        base=copy.deepcopy(DB)
        old=next(e for e in base["events"] if e["id"]=="greentech")
        old.update(start="2027-06-15",end="2027-06-17",status="confirmed")
        cs=rule_candidates(Page("<p>Join us on 16 - 17 - 18 June 2027</p>"),s["url"],s)
        result,r=merge(base,cs,AT)
        self.assertEqual(r["modified"],1)
        self.assertEqual(len(result["events"]),len(DB["events"]))
        self.assertEqual(result["changes"][0]["before"]["start"],"2027-06-15")
        self.assertEqual(result["changes"][0]["after"]["start"],"2027-06-16")
        self.assertEqual(result["changes"][0]["after"]["id"],"greentech")
    def test_conflict_preserves(self):
        s=self.rule("greentech")
        a=candidate(s["name"],"2027-06-15","2027-06-17",s["url"],s)
        b=candidate(s["name"],"2027-06-16","2027-06-18",s["url"],s)
        result,r=merge(DB,[a,b],AT)
        self.assertEqual(result,DB); self.assertTrue(r["warnings"])
    def test_failure_preserves(self):
        class Bad:
            def get(self,*args): raise TimeoutError("test")
        found,report=collect(CONFIG,Bad())
        self.assertEqual(found,[])
        self.assertTrue(all(p["status"]=="failed" for p in report))
        result,r=merge(DB,found,AT)
        self.assertEqual(result,DB)
        self.assertEqual(r["verified"],0)
    def test_bad_dates(self):
        for start,end in [("2026-06-15","2027-06-17"),("2027-02-30","2027-03-02"),("2027-06-19","2027-06-17"),("2027-06-01","2027-12-31")]:
            with self.assertRaises(ValueError): dates(start,end)
    def test_host(self):
        self.assertTrue(allowed("https://www.coex.co.kr/event/example/",{"coex.co.kr"}))
        self.assertFalse(allowed("https://coex.co.kr.evil.invalid/",{"coex.co.kr"}))
        self.assertFalse(allowed("http://coex.co.kr/",{"coex.co.kr"}))
    def test_jsonld_discovery(self):
        source={"country":"대한민국","domains":["coex.co.kr"]}
        p=Page('<script type="application/ld+json">'+json.dumps({"@graph":[{"@type":"Event","name":"스마트농업 박람회","startDate":"2027-04-03","endDate":"2027-04-05","location":{"name":"COEX","address":{"addressLocality":"서울"}}},{"@type":"Event","name":"웨딩 박람회","startDate":"2027-04-03","endDate":"2027-04-05","location":{"name":"COEX","address":{"addressLocality":"서울"}}}]},ensure_ascii=False)+'</script>')
        cs=rule_candidates(p,"https://coex.co.kr/event/example/",source)
        self.assertEqual(len(cs),1)
        self.assertEqual(cs[0]["region"],"서울")
    def test_ipm(self):
        s=self.rule("ipm-essen")
        cs=rule_candidates(Page("<table><tr><td>Start date:</td><td>26.01.2027</td></tr><tr><td>End date:</td><td>29.01.2027</td></tr></table>"),s["url"],s)
        self.assertEqual(cs[0]["start"],"2027-01-26")
    def test_fruit(self):
        s=self.rule("fruit-logistica")
        cs=rule_candidates(Page("<p>03. - 02/05/2027</p>"),s["url"],s)
        self.assertEqual(cs[0]["start"],"2027-02-03")
if __name__=="__main__": unittest.main()
