import requests, re, time, json, os, xml.etree.ElementTree as ET
Q="MELKWVSCRKQSLFLISCLALLCLASLDTISCESTQNATDFKKRSQTVSCPPDWIIGPNQTKCYAYFKNSTSWEKSEMFCRTYGGHLASLASSKELSFVQKLCNGNVSSCWIGGRSMNSSTSGFRWSWSDPKTPQWNQSMFPKVPIRTRCGNGNGSSSCRANICIAVTNGSSSIFGERCNASHAFVCAVDSDIKCRNCHKYLVILAVVSGLILFTTFAIILWLL"
U="https://blast.ncbi.nlm.nih.gov/Blast.cgi"
os.makedirs("out",exist_ok=True)
r=requests.post(U,data=dict(CMD="Put",PROGRAM="blastp",DATABASE="nr",QUERY=Q,HITLIST_SIZE=100))
rid=re.search(r"RID = (\S+)",r.text).group(1); print("RID",rid)
open("out/rid.txt","w").write(rid)
while True:
    time.sleep(20)
    s=requests.get(U,params=dict(CMD="Get",FORMAT_OBJECT="SearchInfo",RID=rid)).text
    if "Status=READY" in s: break
    if "Status=FAILED" in s or "UNKNOWN" in s: raise SystemExit(s[:500])
x=requests.get(U,params=dict(CMD="Get",FORMAT_TYPE="XML",RID=rid)).text
open("out/blast.xml","w").write(x)
t=requests.get(U,params=dict(CMD="Get",FORMAT_TYPE="Text",RID=rid,DESCRIPTIONS=50,ALIGNMENTS=10)).text
open("out/blast.txt","w").write(t)
