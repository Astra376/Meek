import deploy_task_routing as api
import json,hashlib,urllib.request,time,secrets,subprocess,re

def once(s, old, new):
    assert s.count(old)==1, old[:55]
    return s.replace(old,new)

def repair(s):
    for tier, old in [("STANDARD","deepseek/deepseek-v4-flash-0731"),("ULTRA","deepseek/deepseek-v4-pro-0813")]:
        s=once(s,f'var {tier}_MODEL = "{old}";',f'var {tier}_MODEL = "xiaomi/mimo-v2.6-pro";')
    s=once(s,'OPENROUTER_PROVIDERS: tier === "ultra" ? env.OPENROUTER_ULTRA_PROVIDERS ?? "" : env.OPENROUTER_PROVIDERS ?? ""','OPENROUTER_PROVIDERS: ""')
    s=once(s,'reasoning: reasoningEnabled ? { enabled: true, effort: "low", exclude: true } : { enabled: false, exclude: true },\n    reasoningEnabled,','reasoning: { enabled: false, exclude: true },\n    reasoningEnabled: false,')
    guard='throw new AppError(410, "BACKGROUND_GENERATION_DISABLED", "Background generation is disabled.");\n'
    for name in ("generateChatBackground","conversationBackground","generateAppearance"):
        s=api.insert_at_entry(s,name,"  "+('if (input.kind === "background") ' if name=="generateAppearance" else '')+guard)
    return s

def publish(before, after):
    subprocess.run(["node","--input-type=module","--check"],input=after.encode(),check=True)
    modules,etag=api.download()
    assert len(modules)==1 and modules[0][2]==before.encode()
    name,mime,_=modules[0]
    body,typ=api.encode_multipart([(name,mime,after.encode())],name)
    headers={**api.HEADERS,"Content-Type":typ}
    if etag and not etag.startswith("W/"):
        headers["If-Match"]=etag if etag.startswith('"') else '"'+etag+'"'
    print("Conditional write", bool(etag), bool(etag and etag.startswith("W/")),flush=True)
    req=urllib.request.Request(api.ROOT+"/content",data=body,headers=headers,method="PUT")
    with urllib.request.urlopen(req,timeout=60) as response:
        assert json.load(response)["success"]
    assert api.download()[0][0][2]==after.encode()

def main():
    source=api.download()[0][0][2].decode()
    assert hashlib.sha256(source.encode()).hexdigest()=="3104c11ab96c49481f05d63de807deace9a860eaf1c9909530866295d83c769e"
    fixed=repair(source)
    key=secrets.token_hex(32)
    entry="  async fetch(request, env, executionContext) {"
    probe=once(fixed,entry,entry+"""
    if (request.method === "POST" && new URL(request.url).pathname === "/_reply_check" &&
        Date.now() < EXPIRY && request.headers.get("X-Meek-Check") === "CHECK_KEY") {
      const model = modelResolution(env, "auto", "standard");
      try {
        let n = 0;
        for await (const part of streamChatText(model.env, [{role:"user",content:"Reply with the single word OK."}],request.signal,{reasoning:model.reasoning,maxTokens:64})) n += part.trim().length;
        return Response.json({model:model.modelId, characters:n});
      } catch (e) {
        return Response.json({code:e.code, status:e.status, kind:e.name});
      }
    }""".replace("EXPIRY",str(int(time.time()*1000)+180000)).replace("CHECK_KEY",key))
    if api.download()[0][0][2]!=source.encode(): raise ValueError('Concurrent update')
    publish(source,probe)
    try:
        for attempt in range(4):
            time.sleep(5)
            req=urllib.request.Request("https://character-chat-worker.robloxproxy.workers.dev/_reply_check",data=b"",headers={"X-Meek-Check":key,"User-Agent":"okhttp/4.12.0"})
            try:
                with urllib.request.urlopen(req,timeout=85) as response:
                    result=json.load(response)
                print("Synthetic stream",result,flush=True)
                assert result.get("characters",0)>0
                break
            except urllib.error.HTTPError as e:
                if e.code!=404 or attempt==3: raise
    finally:
        publish(probe,fixed)
        time.sleep(10)
        assert api.download()[0][0][2]==fixed.encode()
        print("Final Worker verified",api.active()["versions"],flush=True)

if __name__=="__main__":
    main()
