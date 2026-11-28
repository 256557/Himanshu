from playwright.sync_api import sync_playwright
rid=open("out/rid.txt").read().strip(); job=open("out/clustalo_job.txt").read().strip()
Q=open("bioinfo/run.py").read().split('Q="')[1].split('"')[0]
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={"width":1400,"height":900})
    def go(u,n,full=False,w=8000):
        try:
            pg.goto(u,timeout=90000); pg.wait_for_timeout(w); pg.screenshot(path=f"out/{n}.png",full_page=full)
        except Exception as e: print(n,e)
    go("https://blast.ncbi.nlm.nih.gov/Blast.cgi?PROGRAM=blastp&PAGE_TYPE=BlastSearch&LINK_LOC=blasthome","01_blast_home",w=5000)
    try:
        pg.fill("#seq",Q); pg.wait_for_timeout(1000); pg.screenshot(path="out/02_blast_input.png")
    except Exception as e: print(e)
    r=f"https://blast.ncbi.nlm.nih.gov/Blast.cgi?CMD=Get&RID={rid}&FORMAT_TYPE=HTML"
    go(r,"03_blast_descriptions",w=20000)
    for t,n in [("Graphic Summary","04_blast_graphic"),("Alignments","05_blast_alignments"),("Taxonomy","06_blast_taxonomy")]:
        try: pg.get_by_role("tab",name=t).first.click(); pg.wait_for_timeout(6000); pg.screenshot(path=f"out/{n}.png")
        except Exception as e:
            try: pg.get_by_text(t,exact=True).first.click(); pg.wait_for_timeout(6000); pg.screenshot(path=f"out/{n}.png")
            except Exception as e2: print(n,e2)
    go("https://www.ebi.ac.uk/jdispatcher/msa/clustalo","07_clustalo_home",w=6000)
    go(f"https://www.ebi.ac.uk/jdispatcher/msa/clustalo/summary?jobId={job}","08_clustalo_result",full=True,w=12000)
    b.close()
