"""Parse reviewed paths as text only; never import or execute scanned projects."""
from __future__ import annotations
import ast
import os
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from .rules import READS, MODULE, GRAPH_FIELDS, MUTATIONS, MUTATION_RULE, PIN_RULE, PACKAGE_RULE, DOC, Rule

SKIP_DIRS={".git",".venv","venv","env","node_modules","__pycache__",".mypy_cache",".pytest_cache","dist","build"}
MAX_BYTES=1_000_000
MAX_FILES=5000
DEPENDENCY_NAME=re.compile(r"(?i)^\s*(bittensor(?:[-_]cli|[-_]wallet)?)(?=\s|[<>=!~;\[\"',)]|$)([^\n]*)")
LEGACY_PIN=re.compile(r"(?:~=\s*(?:9|10)(?:[.\s,]|$)|===?\s*(?:9|10)(?:[.*\s,]|$)|<\s*11(?:\.0(?:\.0)?)?(?:[\s,;\"']|$)|<=\s*10(?:[.\s,;\"']|$))")

@dataclass(frozen=True)
class Finding:
    path: str
    line: int
    column: int
    symbol: str
    severity: str
    group: str
    hint: str
    doc: str

class Scanner(ast.NodeVisitor):
    def __init__(self,path):
        self.path=path
        self.frames=[{}]
        self.findings={}
    @property
    def frame(self):return self.frames[-1]
    def lookup(self,name):return self.frame.get(name,"unknown")
    def emit(self,node,symbol,rule):
        item=Finding(self.path,node.lineno,node.col_offset+1,symbol,rule.severity,rule.group,rule.hint,DOC)
        self.findings[(item.line,item.column,symbol)]=item
    def kind(self,node):
        if isinstance(node,ast.Name):
            return self.lookup(node.id)
        if isinstance(node,ast.Attribute):
            if self.kind(node.value)=="module":
                return {"Subtensor":"constructor","AsyncSubtensor":"constructor","MockSubtensor":"constructor","Metagraph":"graph_constructor"}.get(node.attr,"unknown")
            return "unknown"
        if isinstance(node,ast.Await):return self.kind(node.value)
        if isinstance(node,ast.Call):
            k=self.kind(node.func)
            if k=="constructor":return "client"
            if k=="graph_constructor":return "graph"
            f=node.func
            if isinstance(f,ast.Attribute):
                if self.kind(f.value)=="client" and f.attr=="metagraph":return "graph"
                if f.attr=="metagraph" and isinstance(f.value,ast.Attribute) and f.value.attr=="subnets" and self.kind(f.value.value)=="client":return "graph_v11"
        return "unknown"
    def bind(self,node,kind):
        if isinstance(node,ast.Name):self.frame[node.id]=kind
        elif isinstance(node,(ast.Tuple,ast.List)):
            for elt in node.elts:self.bind(elt,"unknown")
    def visit_Import(self,node):
        for alias in node.names:
            name=alias.asname or alias.name.split(".")[0]
            self.frame[name]="module" if alias.name=="bittensor" else "unknown"
    def visit_ImportFrom(self,node):
        for a in node.names:
            name=a.asname or a.name
            kind="unknown"
            if node.module=="bittensor":
                kind={"Subtensor":"constructor","AsyncSubtensor":"constructor","MockSubtensor":"constructor","Metagraph":"graph_constructor"}.get(a.name,"unknown")
                if a.name in MODULE:self.emit(node,a.name,MODULE[a.name])
            self.frame[name]=kind
    def visit_Assign(self,node):
        self.visit(node.value)
        k=self.kind(node.value)
        for target in node.targets:self.bind(target,k)
    def visit_AnnAssign(self,node):
        if node.value is not None:
            self.visit(node.value);k=self.kind(node.value)
        else:
            k="client" if self.kind(node.annotation)=="constructor" else "unknown"
        self.bind(node.target,k)
    def visit_AugAssign(self,node):
        self.visit(node.value);self.bind(node.target,"unknown")
    def visit_Attribute(self,node):
        if isinstance(node.ctx,ast.Load):
            k=self.kind(node.value)
            if k=="module" and node.attr in MODULE:
                self.emit(node,node.attr,MODULE[node.attr])
            if k=="graph" and node.attr in GRAPH_FIELDS:
                self.emit(node,node.attr,GRAPH_FIELDS[node.attr])
        self.generic_visit(node)
    def visit_Call(self,node):
        f=node.func
        if isinstance(f,ast.Attribute) and self.kind(f.value)=="client":
            if f.attr in MUTATIONS:self.emit(node,f.attr,MUTATION_RULE)
            elif f.attr in READS:self.emit(node,f.attr,READS[f.attr])
        self.generic_visit(node)
    def visit_With(self,node):
        for item in node.items:
            self.visit(item.context_expr)
            if item.optional_vars:self.bind(item.optional_vars,self.kind(item.context_expr))
        for stmt in node.body:self.visit(stmt)
    visit_AsyncWith=visit_With
    def _branch(self, base, statements):
        self.frames[-1]=base.copy()
        for stmt in statements:self.visit(stmt)
        return self.frame.copy()
    def _merge(self,*branches):
        names=set().union(*(b.keys() for b in branches))
        self.frames[-1]={n:branches[0].get(n,"unknown") if all(b.get(n,"unknown")==branches[0].get(n,"unknown") for b in branches) else "unknown" for n in names}
    def visit_If(self,node):
        self.visit(node.test)
        baseline=self.frame.copy()
        yes=self._branch(baseline,node.body)
        no=self._branch(baseline,node.orelse)
        self._merge(yes,no)
    def visit_For(self,node):
        self.visit(node.iter)
        baseline=self.frame.copy()
        self.bind(node.target,"unknown")
        changed=self._branch(self.frame.copy(),node.body)
        self._merge(baseline,changed)
        for stmt in node.orelse:self.visit(stmt)
    visit_AsyncFor=visit_For
    def visit_While(self,node):
        self.visit(node.test)
        base=self.frame.copy()
        changed=self._branch(base,node.body)
        self._merge(base,changed)
        for stmt in node.orelse:self.visit(stmt)
    def visit_Try(self,node):
        base=self.frame.copy()
        successful=self._branch(base,node.body+node.orelse)
        paths=[base,successful]
        for handler in node.handlers:
            env=base.copy()
            if handler.name:env[handler.name]="unknown"
            paths.append(self._branch(env,handler.body))
        self._merge(*paths)
        for stmt in node.finalbody:self.visit(stmt)
    visit_TryStar=visit_Try
    def _function(self,node):
        prev=self.frame.copy()
        # A local assignment anywhere in a Python function shadows the outer name.
        # Do not walk into nested functions/classes, whose local bindings differ.
        class Locals(ast.NodeVisitor):
            def __init__(self):self.names=set();self.nonlocal_names=set()
            def visit_Name(self,n):
                if isinstance(n.ctx,(ast.Store,ast.Del)):self.names.add(n.id)
            def visit_Import(self,n):
                self.names.update(a.asname or a.name.split(".")[0] for a in n.names)
            def visit_ImportFrom(self,n):
                self.names.update(a.asname or a.name for a in n.names)
            def visit_FunctionDef(self,n):self.names.add(n.name)
            visit_AsyncFunctionDef=visit_FunctionDef
            def visit_ClassDef(self,n):self.names.add(n.name)
            def visit_Lambda(self,n):pass
            def visit_Global(self,n):self.nonlocal_names.update(n.names)
            visit_Nonlocal=visit_Global
        local=Locals()
        for stmt in node.body:local.visit(stmt)
        for name in local.names|local.nonlocal_names:prev[name]="unknown"
        for arg in [*node.args.posonlyargs,*node.args.args,*node.args.kwonlyargs]:
            prev[arg.arg]="unknown"
        for arg in [node.args.vararg,node.args.kwarg]:
            if arg:prev[arg.arg]="unknown"
        self.frames.append(prev)
        for stmt in node.body:self.visit(stmt)
        self.frames.pop()
        self.frame[node.name]="unknown"
    visit_FunctionDef=_function
    visit_AsyncFunctionDef=_function
    def visit_ClassDef(self,node):
        self.frames.append(self.frame.copy())
        for stmt in node.body:self.visit(stmt)
        self.frames.pop()
        self.frame[node.name]="unknown"

def scan_python(text,path):
    tree=ast.parse(text,filename=path)
    s=Scanner(path);s.visit(tree)
    return list(s.findings.values())

def scan_dependencies(text,path):
    out=[]
    for i,line in enumerate(text.splitlines(),1):
        # Requirements lines or quoted dependency elements in pyproject arrays.
        candidates=[line.strip()]
        if path.endswith("pyproject.toml"): candidates=[m.group(1) for m in re.finditer(r"""["']([^"']+)["']""",line)]
        for part in candidates:
            m=DEPENDENCY_NAME.match(part)
            if not m:continue
            pkg=m.group(1).lower().replace("_","-")
            rule=PACKAGE_RULE if pkg!="bittensor" else PIN_RULE if LEGACY_PIN.search(m.group(2)) else None
            if rule:out.append(Finding(path,i,1,pkg,rule.severity,rule.group,rule.hint,DOC))
    return out

def scan(root:Path):
    root=root.resolve();base=root if root.is_dir() else root.parent
    paths=[]
    if root.is_file():paths=[root]
    else:
        for dirname,dirs,files in os.walk(root,followlinks=False):
            dirs[:]=sorted(d for d in dirs if d not in SKIP_DIRS and not d.startswith(".") and not (Path(dirname)/d).is_symlink())
            for file in sorted(files):
                p=Path(dirname)/file
                if file.endswith(".py") or file=="pyproject.toml" or (file.startswith("requirements") and file.endswith(".txt")):
                    if not p.is_symlink():paths.append(p)
    severity={"critical":0,"high":1,"medium":2}
    issues=[];errors=[];files=0
    for p in sorted(paths)[:MAX_FILES]:
        path=str(p.relative_to(base))
        try:
            if p.stat().st_size>MAX_BYTES:errors.append({"path":path,"reason":"file size limit"});continue
            data=p.read_text("utf-8")
            result=scan_python(data,path) if p.suffix==".py" else scan_dependencies(data,path)
            issues.extend(result);files+=1
        except (SyntaxError,UnicodeError,OSError,RecursionError,ValueError) as e:
            errors.append({"path":path,"reason":type(e).__name__})
    if len(paths)>MAX_FILES:errors.append({"path":".","reason":"file count limit"})
    ordered=sorted(issues,key=lambda x:(severity[x.severity],x.path,x.line,x.column,x.symbol))
    return {"schema":"bitshift-report-v1","files_scanned":files,"summary":{s:sum(x.severity==s for x in ordered) for s in severity},"findings":[asdict(x) for x in ordered],"skipped":errors}
