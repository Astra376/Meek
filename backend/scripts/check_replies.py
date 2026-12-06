import deploy_task_routing as api
import re,json,hashlib,urllib.request,time
modules,etag=api.download()
source=modules[0][2].decode()
print(api.active()["versions"],hashlib.sha256(source.encode()).hexdigest())
for fn in ("modelResolution","chatProviderSelection","buildAssistantContext","processOfflineMessages","generateChatBackground","conversationBackground","generateAppearance","processGroupFollowups"):
    m=re.search(r'^(?:async )?function '+fn+r'\(.*?^}',source,re.M|re.S)
    if m: print(m[0][:950])
for line in source.splitlines():
    if "scheduled(" in line or "processGroupFollowups(" in line or "generate-chat-background" in line or "handleError(" in line: print(line[:150])
for path in ("/v1/home","/v1/conversations","/health"):
    try:
        with urllib.request.urlopen(urllib.request.Request("https://character-chat-worker.robloxproxy.workers.dev"+path,headers={"User-Agent":"okhttp/4.12.0"}),timeout=10) as r: print(path,r.status)
    except urllib.error.HTTPError as e: print(path,e.code,e.read(140))
