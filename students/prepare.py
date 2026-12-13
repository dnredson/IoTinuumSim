"""Coordinator-only release check; no scientific simulation."""
import argparse,hashlib,io,json,os,platform,shutil,subprocess,sys,zipfile
from importlib.metadata import version
from pathlib import Path
from datetime import datetime
from students.common import rows,read,git
from certified import kios as k
ROOT=Path(__file__).resolve().parent.parent
INPUTS={
 "SyntheticWorkflows.zip":k.SHA256,
 "IoTinuumSim_v3_e.zip":"21fd27587bf6069ab7ffb637b6547a0b2518db06f63b3aff9b4bf81109f92ab3",
 "IoTinuumSim_v3_e3.zip":"b91ea8a09c01983bdcc339548d3d37299a21ea02c8a79aff9514ada1cffa90ad"}
COMMITS={"IoTinuumSim_v3_e.zip":"43c400cf2b53840ce578edbc0127c93ae7ecd0b5",
         "IoTinuumSim_v3_e3.zip":"f70dc6f3364021665ba43136079a2bd56725ba86"}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def check_inputs(source,overrides):
    source.mkdir(parents=True,exist_ok=True);found={}
    for name,expected in INPUTS.items():
        target=source/name
        choices=[target,Path.home()/"Downloads"/name]
        if name=="SyntheticWorkflows.zip":choices.append(ROOT/"study_outputs/external_sources/kios"/name)
        if overrides.get(name) is not None:choices=[overrides[name]]
        valid=next((p for p in choices if p.is_file() and sha(p)==expected),None)
        if valid is None:
            raise ValueError(f"ZIP original ausente ou hash divergente: {name}. Locais: {choices}. Use --kios, --e1 ou --e3.")
        if valid.resolve()!=target.resolve():
            if target.exists() and sha(target)!=expected:
                raise ValueError(f"Destino {target} contém arquivo divergente; mova-o antes de tentar novamente.")
            shutil.copy2(valid,target)
        with zipfile.ZipFile(target) as z:
            if z.testzip():raise ValueError(f"ZIP corrompido: {target}")
        if name in COMMITS:
            r=json.loads(read(target,"report.json"))
            if r["commit"]!=COMMITS[name] or r["quick"] or r["cap"]!=128:raise ValueError(f"Campanha incorreta: {target}")
        found[name]=target
    if len(k.load(found["SyntheticWorkflows.zip"]))!=25:raise ValueError("Esquema KIOS divergente")
    return found
def run(module,args,log):
    cmd=[sys.executable,"-m",module,*map(str,args)]
    print(">",subprocess.list2cmdline(cmd),flush=True)
    r=subprocess.run(cmd,cwd=ROOT,text=True,encoding="utf-8",errors="replace",stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,env={**os.environ,"PYTHONUTF8":"1"})
    log.write_text(subprocess.list2cmdline(cmd)+"\n"+r.stdout,encoding="utf-8")
    print(r.stdout,flush=True)
    if r.returncode:raise RuntimeError(f"{module} falhou; consulte {log}")
def must(path,*names):
    for name in names:
        p=path/name
        if not p.is_file() or not p.stat().st_size:raise ValueError(f"Saída ausente: {p}")
        if p.suffix==".png":
            from PIL import Image
            with Image.open(p) as im:im.verify()
            with Image.open(p) as im:
                if min(im.size)<200:raise ValueError(f"Figura muito pequena: {p}")
def verify(out):
    g=out/"gabriel_analysis";n=out/"nicolas_analysis";a=out/"ana_analysis";v=out/"figuras_e1";av=out/"ana_figuras";ad=out/"ana_dag"
    must(g,"matched_pairs.csv","by_size.csv","grouping_effect.png","examples.csv","provenance.json")
    must(n,"tradeoff.csv","by_workflow.csv","tradeoff.png","provenance.json")
    must(a,"label_balance.csv","per_context.csv","methods.csv","choices_by_graph.csv","quality.png","management.png","e2_budget.csv","provenance.json")
    must(v,"agrupamento_melhora.png","agrupamento_piora.png","agrupamento_empate.png","agrupamento_exemplos.csv","alocacao_melhora.png","alocacao_piora.png","alocacao_exemplos.csv","provenance.json")
    must(av,"label_balance.png","decision_tree.png","tree_reconstruction.csv","provenance.json")
    must(ad,"dag_teste.png","provenance.json")
    gp=rows(g,"matched_pairs.csv");nt=rows(n,"tradeoff.csv");at=rows(a,"per_context.csv")
    counts=dict(grouping_pairs=len(gp),grouping_gain=sum(r["sign"]=="gain" for r in gp),
        grouping_tie=sum(r["sign"]=="tie" for r in gp),grouping_loss=sum(r["sign"]=="loss" for r in gp),
        joint_gain=sum(float(r["latency_gain_pct"])>0 for r in nt),joint_preferred_h1=sum(r["joint_preferred_h1"]=="True" for r in nt),
        e1_contexts=len(nt),learning_context_method_rows=len(at))
    expected=(9304,2347,6061,896,81,76,100,200)
    if tuple(counts.values())!=expected:raise ValueError(f"Resultados oficiais divergentes: {counts}")
    tree=rows(av,"tree_reconstruction.csv")
    if len(tree)!=40:raise ValueError("Número de decisões reconstruídas incorreto")
    counts["tree_matching_archived"]=sum(r["same"]=="True" for r in tree)
    if counts["tree_matching_archived"]!=40:print("AVISO: árvore reconstruída diverge; use resultados arquivados.",flush=True)
    return counts
def package(out,inputs,head,versions):
    raw=subprocess.check_output(["git","archive","--format=zip",head,"students","certified","study","requirements-study.txt"],cwd=ROOT)
    roles={"Gabriel":("GROUPING.md",("gabriel_analysis","figuras_e1"),tuple(INPUTS)[:2]),
           "Nicolas":("PLACEMENT.md",("nicolas_analysis","figuras_e1"),tuple(INPUTS)[:2]),
           "Ana":("LEARNING.md",("ana_analysis","ana_figuras","ana_dag"),tuple(INPUTS))}
    lock="\n".join(f"{n}=={v}" for n,v in versions.items())+"\n"
    for role,(lesson,dirs,names) in roles.items():
        dest=out/f"WGRS_{role}.zip"
        with zipfile.ZipFile(dest,"w",zipfile.ZIP_DEFLATED) as z:
            with zipfile.ZipFile(io.BytesIO(raw)) as src:
                for item in src.infolist():
                    if not item.is_dir():z.writestr(item.filename,src.read(item))
            z.writestr("STUDENT_SOURCE_COMMIT.txt",head+"\n")
            z.writestr("requirements-validated.txt",lock)
            z.writestr("COMECE_AQUI.txt",f"""WGRS - experimento: {role}

1. Extraia TODO o ZIP em uma pasta nova. Não execute dentro do ZIP.
2. Abra students/CONCEPTS.md e students/{lesson}.
3. Em study_outputs/ estão figuras e CSVs já gerados: pode estudar sem Python.
4. Para executar, abra PowerShell na pasta extraída. Com Python 3.12 instalado:
     python -m venv .venv
     .\\.venv\\Scripts\\python.exe -m pip install -r requirements-validated.txt
   Se a instalação exata falhar, use requirements-study.txt.
   Os ZIPs de entrada já estão no lugar certo. Use --out com nome novo
   (por exemplo acrescente _local) nos comandos do tutorial.
5. Reproduzir simulações é opcional; use um clone Git no commit indicado
   em STUDENT_SOURCE_COMMIT.txt e copie os ZIPs de entrada.
6. Entregue uma breve discussão dos resultados com as figuras que escolher.
   Um ou dois parágrafos são suficientes; não há questionário.
   Declare eventual auxílio de IA. Não é necessário calcular métricas ou abrir CSVs.
   Se Python falhar, use os resultados pré-gerados e informe o impedimento.
7. Material privado: não publique ZIPs, dados ou resultados.

Python da homologação: {platform.python_version()}
Dependências diretas: {versions}
""")
            for name in names:z.write(inputs[name],f"study_outputs/student_inputs/{name}")
            for folder in dirs:
                for p in sorted((out/folder).rglob("*")):
                    if p.is_file():z.write(p,(Path("study_outputs")/folder/p.relative_to(out/folder)).as_posix())
        with zipfile.ZipFile(dest) as z:
            if z.testzip() or not all(f"study_outputs/student_inputs/{n}" in z.namelist() for n in names):
                raise ValueError(f"Pacote inválido: {dest}")
        print("Pacote privado:",dest,flush=True)
    return {p.name:sha(p) for p in sorted(out.glob("WGRS_*.zip"))}
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--inputs",type=Path,default=ROOT/"study_outputs/student_inputs")
    p.add_argument("--kios",type=Path);p.add_argument("--e1",type=Path);p.add_argument("--e3",type=Path)
    p.add_argument("--out",type=Path);p.add_argument("--check-only",action="store_true")
    a=p.parse_args()
    if Path.cwd().resolve()!=ROOT:p.error("Execute na raiz do repositório.")
    if not __debug__:p.error("Não use python -O.")
    try:
        # Compile every lesson module before starting a release.
        for path in sorted((ROOT/"students").glob("*.py")):
            compile(path.read_bytes(),str(path),"exec")
        inputs=check_inputs(a.inputs.resolve(),dict(zip(INPUTS,(a.kios,a.e1,a.e3))))
        print("Três ZIPs originais conferidos (SHA-256, CRC e esquema KIOS).",flush=True)
        if a.check_only:return
        head=git()
        if subprocess.check_output(["git","status","--porcelain","--untracked-files=no"],cwd=ROOT,text=True).strip():
            raise ValueError("Há alterações rastreadas; homologue um commit limpo.")
        out=(a.out or ROOT/"study_outputs"/("student_release_"+datetime.now().strftime("%Y%m%d_%H%M%S_%f"))).resolve()
        if out.exists() and any(out.iterdir()):raise ValueError(f"Escolha destino vazio: {out}")
        out.mkdir(parents=True,exist_ok=True);logs=out/"logs";logs.mkdir()
        kios,e1,e3=(inputs[n] for n in INPUTS)
        jobs=[
            ("students.visual",["--archive",kios,"--results",e1,"--out",out/"figuras_e1"]),
            ("students.gabriel",["analyze","--results",e1,"--out",out/"gabriel_analysis"]),
            ("students.nicolas",["analyze","--results",e1,"--out",out/"nicolas_analysis"]),
            ("students.learning_visual",["--results",e3,"--out",out/"ana_figuras"]),
            ("students.visual",["--mode","e3","--archive",kios,"--results",e3,"--out",out/"ana_dag"]),
            ("students.ana",["--results",e3,"--e2",e1,"--out",out/"ana_analysis"])]
        for i,(module,args) in enumerate(jobs,1):run(module,args,logs/f"{i}_{module}.txt")
        counts=verify(out)
        versions={n:version(n) for n in ("numpy","scikit-learn","matplotlib")}
        packages=package(out,inputs,head,versions)
        report=dict(status="PASS_AUTOMATED",source_commit=head,python=sys.version,packages_versions=versions,
            inputs={n:sha(v) for n,v in inputs.items()},checks=counts,package_sha256=packages,
            manual_review_pending=["visual inspection of PNGs","clean environment installation and package extraction","tutorial walkthrough"])
        (out/"acceptance.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
        print("\nPASS_AUTOMATED:",out,"\nLeia acceptance.json; revisão manual ainda necessária.",flush=True)
    except (SyntaxError,ValueError,OSError,RuntimeError,AssertionError,zipfile.BadZipFile,subprocess.CalledProcessError) as exc:
        p.exit(1,f"\nFALHA: {exc}\nNão distribuir sem acceptance.json PASS_AUTOMATED e revisão manual.\n")
if __name__=="__main__":main()
