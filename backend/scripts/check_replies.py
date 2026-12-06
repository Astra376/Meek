import deploy_task_routing as api
import re,json,hashlib,urllib.request,time
modules,etag=api.download()
source=modules[0][2].decode()
print(api.active()["versions"],hashlib.sha256(source.encode()).hexdigest())
for line in source.splitlines():
    if "async fetch(" in line or "resolveChatModel(" in line or "scheduled(" in line or "reap" in line or "streamChatText(" in line: print(line[:240])
print(source[source.index("async function buildAssistantContext"):][:2850])
