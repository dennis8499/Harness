"""Add trace probes to disposable sources only. Position data comes from each compiler."""

from __future__ import annotations

import ast
import re
from collections import defaultdict

from flow import DECISIONS, part

from pathlib import Path

PY_TRACE = (Path(__file__).parent / "native" / "driver.py").read_text(encoding="utf8")

JS_TRACE = """
globalThis.__vlc__={
  events:[],
  hit(k){if(this.events.length>=8192)throw new Error("trace limit");this.events.push(k)},
  test(k,v){this.hit(k+(v?".1":".0"));return v},
  arm(k,i){let p=this.events.lastIndexOf(k+".0");if(p>=0)this.events.splice(p,1);this.hit(k+"."+i)},
  expr(k,fn){this.hit(">"+k);try{return fn()}finally{this.hit("<"+k)}},
  *items(k,xs){for(const x of xs){this.hit(k+".1");yield x}this.hit(k+".0")}
};
(async()=>{
for(const [file,key,args] of require("./vlc_cases.json")){
    __vlc__.events=[];
    let out,stage="import";
    try{
        const mod=file.endsWith(".mjs") ? await import(require("node:url").pathToFileURL(require("node:path").resolve(file))) : require("./"+file);
        stage="binding";
        const fn=mod.__vlc_dispatch__[key.split("/")[0]];
        if(!fn)throw new Error();
        stage="call";
        __vlc__.events=[];
        const actual=await fn(...args);
        stage="encode";
        out={actual:actual===undefined?null:actual};
        JSON.stringify(out,(k,v)=>{if(typeof v==="number"&&!Number.isFinite(v))throw Error();return v});
    }catch(e){
        if(e?.name==="ReferenceError" && /^(window|document|chrome|WebView2|navigator) is not defined/.test(e.message))stage="platform";
        out={error:e?.name||"Error",stage};
    }
    console.log("__VLC__"+JSON.stringify([key,__vlc__.events,out]));
}
})();
"""

CS_TRACE = """using System.Reflection;
using System.Runtime.Loader;
using System.Text.Json;
public static class VLogic {
    static readonly List<string> events=new();
    public static void hit(string k){if(events.Count>=8192)throw new InvalidOperationException("trace limit");events.Add(k);}
    public static bool test(string k,bool v){hit(k+(v?".1":".0"));return v;}
    public static void arm(string k,int i){var x=events.LastIndexOf(k+".0");if(x>=0)events.RemoveAt(x);hit(k+"."+i);}
    public static T expr<T>(string k,Func<T> fn){hit(">"+k);try{return fn();}finally{hit("<"+k);}}
    public static IEnumerable<T> items<T>(string k,IEnumerable<T> xs){
        foreach(var x in xs){hit(k+".1");yield return x;}hit(k+".0");
    }
    public static async Task Main(string[] options){
        var input=Path.GetFullPath(Path.Combine(AppContext.BaseDirectory,".."));
        var bundle=Path.Combine(input,"vlc_dotnet");
        var variant=options.SingleOrDefault();
        var traced=variant=="traced"?Path.Combine(input,"vlc_dotnet_trace"):null;
        var prefix=variant=="original"?"__VLCBASE__":"__VLC__";
        string AssemblyPath(string name){
            var instrumented=traced==null?null:Path.Combine(traced,name);
            return File.Exists(instrumented)?instrumented!:Path.Combine(bundle,name);
        }
        if(Directory.Exists(bundle)){
            AssemblyLoadContext.Default.Resolving+=(context,reference)=>{
                var name=reference.Name+".dll";
                if(Path.GetFileName(name)!=name)return null;
                var path=AssemblyPath(name);
                return File.Exists(path)?context.LoadFromAssemblyPath(path):null;
            };
        }
        Action? start=null;
        Func<string[]>? stop=null;
        if(traced!=null){
            var probe=AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.Combine(traced,"VerifyCodeLogic.CSharpTrace.dll"))
                .GetType("VerifyCodeLogic.CSharpTrace",true)!;
            start=probe.GetMethod("Start")!.CreateDelegate<Action>();
            stop=probe.GetMethod("Stop")!.CreateDelegate<Func<string[]>>();
        }
        using var document=JsonDocument.Parse(File.ReadAllText(Path.Combine(input,"vlc_cases.json")));
        foreach(var row in document.RootElement.EnumerateArray()){
            events.Clear();
            string[]? trace=null;
            JsonElement outcome;
            var compiled=row.GetArrayLength()==6;
            var stage="binding";
            try {
                var assembly=compiled
                    ?AssemblyLoadContext.Default.LoadFromAssemblyPath(AssemblyPath(row[5].GetString()!))
                    :Assembly.GetExecutingAssembly();
                var t=assembly.GetType(row[0].GetString()!,true)!;
                var args=row[3].EnumerateArray().ToArray();
                var methods=t.GetMethods(BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance|BindingFlags.Static)
                    .Where(m=>m.Name==row[1].GetString() && m.GetParameters().Length==args.Length).ToArray();
                var method=methods.Length==1?methods[0]:methods.Single(m=>m.GetParameters()
                    .Select(x=>x.ParameterType.Name).SequenceEqual(row[4].EnumerateArray().Select(x=>x.GetString())));
                var values=method.GetParameters().Select((p,i)=>
                    p.ParameterType==typeof(System.Threading.CancellationToken) &&
                    args[i].ValueKind is JsonValueKind.True or JsonValueKind.False
                    ? (object)new System.Threading.CancellationToken(args[i].GetBoolean())
                    : args[i].Deserialize(p.ParameterType)).ToArray();
                stage="constructor";
                var target=method.IsStatic?null:Activator.CreateInstance(t,true);
                events.Clear();
                stage="call";
                start?.Invoke();
                object? actual;
                try{
                    actual=method.Invoke(target,values);
                    if(actual is ValueTask pending){await pending;actual=null;}
                    if(actual?.GetType() is {IsGenericType:true} type && type.GetGenericTypeDefinition()==typeof(ValueTask<>))
                        actual=type.GetMethod("AsTask")!.Invoke(actual,null);
                    if(actual is Task task){await task;actual=task.GetType().GetProperty("Result")?.GetValue(task);}
                }finally{
                    trace=stop?.Invoke();
                }
                stage="encode";
                outcome=JsonSerializer.SerializeToElement(new {actual});
            }catch(Exception e){
                var error=e.GetBaseException().GetType().Name;
                outcome=JsonSerializer.SerializeToElement(new {error,stage});
            }
            Console.WriteLine(prefix+JsonSerializer.Serialize(new object[]{row[2],trace ?? events.ToArray(),outcome}));
        }
    }
}"""

JAVA_TRACE = r"""
import java.util.*;
public class VLogic {
    public static List<String> events=new ArrayList<>();
    public static void hit(String key){if(events.size()>=8192)throw new IllegalStateException("trace limit");events.add(key);}
    public static boolean test(String key,boolean v){hit(key+(v?".1":".0"));return v;}
    public static void arm(String key,int i){int at=events.lastIndexOf(key+".0");if(at>=0)events.remove(at);hit(key+"."+i);}
    public static String json(Object v){
        if(v==null)return "null";
        if(v instanceof Number || v instanceof Boolean)return v.toString();
        if(v instanceof String || v instanceof Character)
            return "\""+v.toString().replace("\\","\\\\").replace("\"","\\\"").replace("\n","\\n")
                .replace("\r","\\r").replace("\t","\\t").replace("\b","\\b").replace("\f","\\f")+"\"";
        if(v instanceof Iterable<?> l){
            StringJoiner j=new StringJoiner(",","[","]");
            for(Object x:l)j.add(json(x));return j.toString();
        }
        if(v.getClass().isArray()){
            StringJoiner j=new StringJoiner(",","[","]");
            for(int i=0;i<java.lang.reflect.Array.getLength(v);i++)j.add(json(java.lang.reflect.Array.get(v,i)));
            return j.toString();
        }
        throw new UnsupportedOperationException();
    }
    public static void run(String owner,String name,String key,Class<?>[] types,Object[] values){
        events.clear();
        String outcome;
        String stage="binding";
        try {
            var t=Class.forName(owner);
            var m=t.getDeclaredMethod(name,types);
            m.setAccessible(true);
            stage="constructor";
            var target=java.lang.reflect.Modifier.isStatic(m.getModifiers())?null:t.getDeclaredConstructor().newInstance();
            events.clear();
            stage="call";
            var result=m.invoke(target,values);
            stage="encode";
            outcome="{\"actual\":"+json(result)+"}";
        } catch(Throwable e) {
            var cause=e.getCause()==null?e:e.getCause();
            outcome="{\"error\":"+json(cause.getClass().getSimpleName())+",\"stage\":"+json(stage)+"}";
        }
        System.out.println("__VLC__["+json(key)+","+json(events)+","+outcome+"]");
    }
    public static void main(String[] args){
        /*CASES*/
    }
}
"""


class Observe(ast.NodeTransformer):
    """Change only the current scope. Nested functions receive their own probes."""

    def __init__(self, key, is_async):
        self.key = key
        self.is_async = is_async

    def visit_FunctionDef(self, n):
        return n

    visit_AsyncFunctionDef = visit_Lambda = visit_ClassDef = visit_FunctionDef

    def visit_Return(self, n):
        if n.value is None:
            return n
        value = self.visit(n.value)
        return ast.Return(
            ast.Call(ast.Attribute(ast.Name("__vlc__", ast.Load()), "returned", ast.Load()), [value], [])
        )

    def visit_Yield(self, n):
        if self.is_async:
            return n
        return ast.YieldFrom(
            ast.Call(
                ast.Attribute(ast.Name("__vlc__", ast.Load()), "suspend", ast.Load()),
                [ast.Constant(self.key), n.value or ast.Constant(None)],
                [],
            )
        )


def python_blocks(src, funcs):
    tree = ast.parse(src)
    anchors = defaultdict(list)
    for f in funcs:
        anchors[f["line"], f["name"]].append(f)
    for n in ast.walk(tree):
        if not isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        items = anchors[n.lineno, n.name]
        if not items:
            continue
        f = items.pop(0)
        key = f["id"]
        marks = [s for s in f["steps"] if s["k"] in ("try", "switch")]
        for t in ast.walk(n):
            if not isinstance(t, (ast.Try, ast.TryStar, ast.Match)):
                continue
            mark = next((x for x in marks if x["line"] == t.lineno), None)
            if not mark:
                continue
            tag = mark["id"]
            if isinstance(t, ast.Match):
                for i, c in enumerate(t.cases):
                    c.body.insert(0, ast.parse(f'__vlc__.hit("{tag}.{i}")').body[0])
                if not mark["fallback"]:
                    t.cases.append(
                        ast.parse(f'match x:\n case _: __vlc__.hit("{tag}.{len(t.cases)}")')
                        .body[0]
                        .cases[0]
                    )
            else:
                t.body.insert(0, ast.parse(f'__vlc__.hit("{tag}.0")').body[0])
                for i, h in enumerate(t.handlers, 1):
                    h.body.insert(0, ast.parse(f'__vlc__.arm("{tag}",{i})').body[0])
        pos = int(ast.get_docstring(n) is not None)
        body = n.body[pos:] or [ast.Pass()]
        observe = Observe(key, isinstance(n, ast.AsyncFunctionDef))
        params = ",".join(f["inputs"])
        n.body[pos:] = [
            ast.parse(f'__vlc__.enter("{key}",[{params}])').body[0],
            ast.Try(
                body=[observe.visit(stmt) for stmt in body],
                handlers=[
                    ast.ExceptHandler(
                        type=None, name=None, body=ast.parse("__vlc__.failed(); raise").body
                    )
                ],
                orelse=[],
                finalbody=ast.parse(f'__vlc__.leave("{key}")').body,
            ),
        ]
    return ast.unparse(ast.fix_missing_locations(tree)) + "\n"


def trace_source(src, funcs, lang):
    edits = defaultdict(list)
    api = {
        "py": "__vlc__",
        "js": "globalThis.__vlc__",
        "java": "vlctrace.VLogic",
        "cs": "global::VLogic",
    }[lang]

    def wrap(span, before, after):
        a, b = span
        if a == b:
            edits[a].append((0, 1, before + after))
            return
        edits[a].append((1, -b, before))
        edits[b].append((0, -a, after))

    def insert(pos, code):
        edits[pos].append((0, 1, code))

    for f in funcs:
        key = f["id"]
        a, b = f["body"]
        if lang == "py" and f["name"] == "lambda":
            wrap(f["r"], f'{api}.wrap("{key}",(', "))")
        elif lang != "py" and f["block"] and src[a] == "{" and f["name"] not in ("<init>", "constructor"):
            wrap([a + 1, b - 1], f'{api}.hit(">{key}");try{{', f'}}finally{{{api}.hit("<{key}");}}')
        elif not f["block"] and lang in ("js", "cs") and f["name"] != "<main>":
            wrap([a, b], f'{api}.expr("{key}",()=>(', "))")
        for n in f["steps"]:
            k = n["k"]
            tag = n["id"]
            if k not in DECISIONS:
                continue
            if k == "try" and lang != "py":
                insert(n["yes"][0] + 1, f'{api}.hit("{tag}.0");')
                for i, s in enumerate(n["arms"], 1):
                    insert(s[0] + 1, f'{api}.arm("{tag}",{i});')
            elif k == "switch" and lang != "py":
                for i, s in enumerate(n["arms"]):
                    match = re.match(r"\s*(?:case\s+.*?|default)\s*:", part(src, s), re.S)
                    if match:
                        insert(s[0] + match.end(), f'{api}.hit("{tag}.{i}");')
            elif k == "each" and lang != "java":
                wrap(n["test"], f'{api}.items("{tag}",(', "))")
            elif k in ("if", "loop", "do", "and", "or") and n["test"]:
                wrap(n["test"], f'{api}.test("{tag}",(', "))")
    parts = []
    last = 0
    for pos in sorted(edits):
        parts.append(src[last:pos])
        parts.extend(t[2] for t in sorted(edits[pos], key=lambda e: e[:2]))
        last = pos
    src = "".join(parts) + src[last:]
    return python_blocks(src, funcs) if lang == "py" else src
