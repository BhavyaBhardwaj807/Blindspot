import {test} from "node:test";
import assert from "node:assert/strict";
import {allowed,safeHref,highlight} from "../lib/proxy-policy";
import {readEvent,terminal} from "../lib/sse";
test("route allow-list rejects arbitrary or privileged paths",()=>{
 assert(allowed("GET","experiments/fixture/events"));
 assert(allowed("POST","findings/fixture/review"));
 assert(!allowed("POST","admin/policies"));
 assert(!allowed("GET","../../private"));
 assert(!allowed("GET","https://evil.example/api"));
 assert(!allowed("GET","audit/datasets/fixture"));
 assert(!allowed("DELETE","policies/fixture"));
});
test("unsafe or credentialed links are removed",()=>{
 assert.equal(safeHref("javascript:alert(1)"),null);
 assert.equal(safeHref("file:///private.pdf"),null);
 assert.equal(safeHref("https://user:secret@example.test"),null);
 assert.equal(safeHref("https://example.test/source.pdf#page=3"),"https://example.test/source.pdf#page=3");
});
test("highlight validates code point offsets",()=>{
 assert.deepEqual(highlight("😀 आप पात्र नहीं हैं।",{start:2,end:4,text:"आप"}),{before:"😀 ",match:"आप",after:" पात्र नहीं हैं।"});
 assert.equal(highlight("पात्र नहीं",{start:0,end:4,text:"wrong"}),null);
 assert.equal(highlight("test",{start:-1,end:2,text:"te"}),null);
});
test("SSE parses message and ignores heartbeats or invalid IDs",()=>{
 assert.equal(readEvent(": heartbeat"),null);
 assert.equal(readEvent('id: no\nevent: progress\ndata: {}'),null);
 const event=readEvent('id: 19\nevent: experiment.completed\ndata: {"state":"COMPLETED"}');
 assert.equal(event?.id,"19");
 assert(terminal(event?.data.state));
});
