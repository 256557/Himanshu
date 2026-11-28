import xml.etree.ElementTree as ET, re, requests, time, json
qlen=None; root=ET.parse("out/blast.xml").getroot()
qlen=int(root.find(".//BlastOutput_query-len").text)
rows=[]
for h in root.iter("Hit"):
    hs=h.find(".//Hsp"); d=h.find("Hit_def").text
    org=re.search(r"\[([^\]]+)\]",d); 
    al=int(hs.find("Hsp_align-len").text)
    rows.append(dict(acc=h.find("Hit_accession").text,desc=d.split(" >")[0],org=org.group(1) if org else "",
      ident=round(100*int(hs.find("Hsp_identity").text)/al,2),
      cov=round(100*(int(hs.find("Hsp_query-to").text)-int(hs.find("Hsp_query-from").text)+1)/qlen,1),
      evalue=hs.find("Hsp_evalue").text,bits=hs.find("Hsp_bit-score").text,len=h.find("Hit_len").text))
json.dump(rows,open("out/hits.json","w"),indent=1)
seen=set();sel=[]
for r in rows:
    g=r["org"]
    if g and g not in seen: seen.add(g); sel.append(r)
    if len(sel)==5: break
fa=requests.get("https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi",params=dict(db="protein",id=",".join(s["acc"] for s in sel),rettype="fasta",retmode="text")).text
open("out/selected.fasta","w").write(fa); json.dump(sel,open("out/selected.json","w"),indent=1)
E="https://www.ebi.ac.uk/Tools/services/rest/clustalo"
j=requests.post(E+"/run",data=dict(email="himanshu.bioinfo@example.org",sequence=fa,outfmt="clustal_num",stype="protein")).text.strip()
open("out/clustalo_job.txt","w").write(j)
while requests.get(E+"/status/"+j).text.strip()!="FINISHED": time.sleep(10)
for t,f in [("aln-clustal_num","aln.txt"),("pim","pim.txt"),("phylotree","tree.txt")]:
    open("out/"+f,"w").write(requests.get(f"{E}/result/{j}/{t}").text)
