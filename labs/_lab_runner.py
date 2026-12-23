"""Run a lab notebook top to bottom from Python and save its step outputs.

Used to (re)generate each lab's OUTPUTS.md data files:
    import sys; sys.path.append("/Workspace/autopulse-repo/autopulse-databricks/labs")
    import _lab_runner as R
    R.init(spark, dbutils, display)
    out, G = R.run_lab("/Workspace/autopulse-repo/autopulse-databricks/labs/11_auto_loader/lab_11_auto_loader")
    R.save_outputs("11_auto_loader", "<same path>", ["autopulse_dev.silver.telematics_events"])

run_lab: executes every python / %sql cell (``%run ../_lab_utils`` is resolved), captures printed
output per cell title. save_outputs: runs the lab again with log_metric turned off, snapshots every
new DataFrame variable right after the cell that created it (first 1000 rows, full row count), plus
the input tables and the final state of the lab tables, and writes NN_<name>.csv + DATA.md to
/Volumes/autopulse_dev/lab/lab_outputs/<lab_key>/.
"""
import base64, builtins, contextlib, io, json, os, re

VOL = "/Volumes/autopulse_dev/lab/lab_outputs"
_ctx = {}
LAST = {}          # outputs + globals of the last run_lab, kept when a cell fails


def init(spark, dbutils, display=None):
    _ctx.update(spark=spark, dbutils=dbutils, display=display)
    builtins.dbutils = dbutils          # helpers that reference dbutils as a global


def cells(nb_path):
    """[(title, source)] of a notebook, via workspace export (Jupyter format)."""
    from databricks.sdk import WorkspaceClient
    from databricks.sdk.service.workspace import ExportFormat
    p = nb_path.replace("/Workspace", "", 1) if nb_path.startswith("/Workspace/") else nb_path
    raw = WorkspaceClient().workspace.export(p, format=ExportFormat.JUPYTER).content
    nb = json.loads(base64.b64decode(raw))
    out = []
    for c in nb["cells"]:
        src = "".join(c["source"]) if isinstance(c["source"], list) else c["source"]
        meta = c.get("metadata", {}).get("application/vnd.databricks.v1+cell", {})
        if c["cell_type"] == "markdown" or src.lstrip().startswith("%md"):
            continue
        out.append((meta.get("title") or "", src))
    return out


def _display_fn(buf):
    def show(obj, *a, **k):
        try:
            pdf = obj.limit(20).toPandas() if hasattr(obj, "toPandas") else obj
            print(pdf.to_string(max_colwidth=250))
        except Exception as e:
            print(f"<display failed: {e}>")
    return show


def _exec_cell(src, G, nb_dir):
    s = src.lstrip()
    if s.startswith("%run"):
        target = os.path.normpath(os.path.join(nb_dir, s.split()[1]))
        for _, sub in cells(target):
            _exec_cell(sub, G, os.path.dirname(target))
        return
    if s.startswith("%sql"):
        res = _ctx["spark"].sql(s[4:])
        try:
            G["display"](res)
        except Exception:
            pass
        return
    if s.startswith("%python"):
        s = s[len("%python"):]
    exec(compile(s, "<cell>", "exec"), G)


def run_lab(nb_path, stub_log=False, on_cell=None):
    """Run a lab notebook; returns ({cell title: printed output}, globals)."""
    spark, dbutils = _ctx["spark"], _ctx["dbutils"]
    buf = io.StringIO()
    G = {"spark": spark, "dbutils": dbutils, "display": _display_fn(buf), "__name__": "__lab__"}
    nb_dir = os.path.dirname(nb_path)
    outputs = {}
    LAST.clear(); LAST.update(outputs=outputs, G=G)
    for i, (title, src) in enumerate(cells(nb_path)):
        title = title or f"cell {i + 1}"
        buf = io.StringIO()
        G["display"] = _display_fn(buf)
        outputs[title] = ""
        with contextlib.redirect_stdout(buf):
            try:
                _exec_cell(src, G, nb_dir)
            finally:
                outputs[title] = buf.getvalue()
            if stub_log and "log_metric" in G and getattr(G["log_metric"], "__name__", "") != "_no_log":
                def _no_log(*a, **k):
                    print("log_metric skipped (outputs run)")
                G["log_metric"] = _no_log
        outputs[title] = buf.getvalue()
        if on_cell:
            on_cell(title, G)
    return outputs, G


def _md_table(pdf, n=100):
    pdf = pdf.head(n).astype(str).apply(lambda col: col.str.replace("|", "\\|").str.replace("\n", " ").str.slice(0, 200))
    head = "| " + " | ".join(pdf.columns) + " |\n| " + " | ".join(["---"] * len(pdf.columns)) + " |\n"
    return head + "".join("| " + " | ".join(r) + " |\n" for r in pdf.values.tolist())


def save_outputs(lab_key, nb_path, inputs=(), table_prefix=None):
    """Run the lab with log_metric off and write NN_<var>.csv + DATA.md. Returns the index rows."""
    spark, dbutils = _ctx["spark"], _ctx["dbutils"]
    from pyspark.sql import DataFrame as _DF
    try:
        from pyspark.sql.connect.dataframe import DataFrame as _CDF
        df_types = (_DF, _CDF)
    except Exception:
        df_types = (_DF,)
    snaps, seen = [], set()
    for t in inputs:
        df = spark.table(t)
        snaps.append(("input table", f"input_{t.split('.')[-1]}", df.limit(1000).toPandas(), df.count(), len(df.columns)))

    def on_cell(title, G):
        for k, v in list(G.items()):
            if k.startswith("_") or not isinstance(v, df_types) or id(v) in seen:
                continue
            seen.add(id(v))
            try:
                snaps.append((title, k, v.limit(1000).toPandas(), v.count(), len(v.columns)))
            except Exception as e:
                print(f"skip {k}: {type(e).__name__}")

    key_num = lab_key.split("_")[0]
    prefix = table_prefix or f"l{key_num}_"
    run_lab(nb_path, stub_log=True, on_cell=on_cell)
    for r in spark.sql("SHOW TABLES IN autopulse_dev.lab").collect():
        if r.tableName.startswith(prefix) and not r.isTemporary:
            df = spark.table(f"autopulse_dev.lab.{r.tableName}")
            snaps.append(("final state of lab table", f"table_{r.tableName}", df.limit(1000).toPandas(), df.count(), len(df.columns)))

    out_dir = f"{VOL}/{lab_key}"
    try:
        dbutils.fs.rm(out_dir, True)
    except Exception:
        pass
    os.makedirs(out_dir, exist_ok=True)
    index, md = [], [f"# {lab_key}: data snapshots (first 100 rows each)\n"]
    for i, (cell, name, pdf, n, ncols) in enumerate(snaps):
        fname = f"{i:02d}_{name}.csv"
        pdf.to_csv(f"{out_dir}/{fname}", index=False)
        index.append(dict(file=fname, cell=cell, variable=name, rows=n, columns=ncols))
        md.append(f"\n## {fname}\nCell: {cell} | rows: {n:,} | columns: {ncols}\n\n" + _md_table(pdf))
    with open(f"{out_dir}/DATA.md", "w") as f:
        f.write("".join(md))
    return index
