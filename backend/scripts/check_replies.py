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
    print("Current",api.active()["versions"],hashlib.sha256(source.encode()).hexdigest(),flush=True)
    print("Markers",source.count("BACKGROUND_GENERATION_DISABLED"),"_reply_check" in source,flush=True)
    print([line.strip() for line in source.splitlines() if 'var STANDARD_MODEL =' in line or 'var ULTRA_MODEL =' in line or 'OPENROUTER_PROVIDERS: tier' in line],flush=True)
    if hashlib.sha256(source.encode()).hexdigest()=="3104c11ab96c49481f05d63de807deace9a860eaf1c9909530866295d83c769e":
        publish(source,repair(source))
        time.sleep(12)
    current=api.download()[0][0][2].decode()
    if "BACKGROUND_GENERATION_DISABLED" not in current and hashlib.sha256(current.encode()).hexdigest()=="fd7e50c68a117fbd199053761ed3df1a09a575eee6a34c97584758bc6866f974":
        updated=current
        for name in ("generateChatBackground","conversationBackground","generateAppearance"):
            guard='throw new AppError(410, "BACKGROUND_GENERATION_DISABLED", "Background generation is disabled.");\n'
            updated=api.insert_at_entry(updated,name,"  "+('if (input.kind === "background") ' if name=="generateAppearance" else '')+guard)
        publish(current,updated)
        time.sleep(14)
        current=api.download()[0][0][2].decode()
    assert "_reply_check" not in current
    print("Background guards",current.count("BACKGROUND_GENERATION_DISABLED"))
    print("Memory and character routes",[(name, model in re.search(r"^async function "+name+r"\(.*?^}",current,re.M|re.S)[0]) for name,model in [("consolidateCharacterMemory",api.MODEL),("autoCreateCharacter","xiaomi/mimo-v2.6-pro"),("generateCharacterGreeting","xiaomi/mimo-v2.6-pro")]])
    for tier in ("STANDARD","ULTRA"):
        assert 'var '+tier+'_MODEL = "xiaomi/mimo-v2.6-pro";' in current
    assert "OPENROUTER_PROVIDERS: tier" not in current
    print("Verified MiMo chat and removed synthetic check",api.active()["versions"])
main()
