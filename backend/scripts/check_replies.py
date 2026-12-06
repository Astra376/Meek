import deploy_task_routing as api
import re,json,hashlib,urllib.request,time
modules,etag=api.download()
source=modules[0][2].decode()
print(api.active()["versions"],hashlib.sha256(source.encode()).hexdigest())
for line in source.splitlines():
    if re.search(r'var (STANDARD_MODEL|ULTRA_MODEL)|OPENROUTER_PROVIDERS|streamChatText\(|provider: chatProvider|OPENROUTER_MODEL ===|processOfflineMessages\(|BACKGROUND_GENERATION_DISABLED',line): print(line[:280])
def query(sql):
    url=api.ROOT.split('/workers/')[0]+'/d1/database/ad611737-fc84-4002-bcfe-0f0ce257f2ae/query'
    request=urllib.request.Request(url,data=json.dumps({"sql":sql}).encode(),headers={**api.HEADERS,"Content-Type":"application/json"})
    with urllib.request.urlopen(request) as res: print(json.load(res)['result'][0]['results'])
query("SELECT role,count(*) AS n,max(datetime(created_at/1000,'unixepoch')) AS last FROM messages WHERE created_at > (unixepoch()-86400)*1000 GROUP BY role")
query("SELECT count(*) AS locks, sum(active_run_expires_at<unixepoch()*1000) AS expired, max(active_run_expires_at-unixepoch()*1000) AS remaining FROM conversations WHERE active_run_id IS NOT NULL")
query("SELECT role, datetime(created_at/1000,'unixepoch') AS at FROM messages ORDER BY created_at DESC LIMIT 10")
