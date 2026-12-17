"""Grader for the NPV task.

Checks, in order:
  0. Inputs untouched. If not, reward is 0 (the agent edited the question).
  1. Revenue cells correct.          (0.20)
  2. Profit cells correct.           (0.20)
  3. NPV correct.                    (0.25)
  4. Outputs follow the inputs.      (0.35)
     We change growth and discount rate in a copy of the agent's workbook,
     recalculate, and check the outputs move to the right new answers.
     This catches typed-in numbers and formulas like =1100.

reward == 1.0 means solved.
"""
import os, shutil, subprocess, tempfile
from openpyxl import load_workbook
from . import task

TOL = 0.01
WEIGHTS = {"revenue": 0.20, "profit": 0.20, "npv": 0.25, "tracks_inputs": 0.35}


def _find_soffice():
    """Find LibreOffice: env var, PATH, then common Windows/Mac install paths."""
    candidates = [os.environ.get("SOFFICE_PATH"), shutil.which("soffice"),
                  shutil.which("soffice.exe"), shutil.which("libreoffice"),
                  r"C:\Program Files\LibreOffice\program\soffice.exe",
                  r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
                  "/Applications/LibreOffice.app/Contents/MacOS/soffice"]
    for c in candidates:
        if c and os.path.exists(c):
            return c
    return None


def _recalc_libreoffice(path, soffice):
    out = tempfile.mkdtemp(prefix="recalc_")
    prof = tempfile.mkdtemp(prefix="lo_profile_")
    uri = "file:///" + prof.replace("\\", "/").lstrip("/")
    subprocess.run(
        [soffice, f"-env:UserInstallation={uri}", "--headless",
         "--convert-to", "xlsx", "--outdir", out, path],
        check=True, capture_output=True, timeout=180)
    shutil.rmtree(prof, ignore_errors=True)
    return os.path.join(out, os.path.basename(path))


def _recalc_formulas(path):
    """Pure-Python fallback (pip install formulas). No LibreOffice needed."""
    import formulas
    model = formulas.ExcelModel().loads(path).finish()
    model.calculate()
    out = tempfile.mkdtemp(prefix="recalc_")
    model.write(dirpath=out)
    return os.path.join(out, os.listdir(out)[0])


def recalc(path):
    """Recalculate formulas. Backend: LibreOffice if found, else the `formulas`
    package. Force one with FINANCE_ENV_BACKEND=libreoffice or =formulas."""
    backend = os.environ.get("FINANCE_ENV_BACKEND", "auto")
    soffice = _find_soffice() if backend in ("auto", "libreoffice") else None
    if soffice:
        return _recalc_libreoffice(path, soffice)
    if backend == "libreoffice":
        raise RuntimeError("LibreOffice not found. Install it or set SOFFICE_PATH.")
    try:
        return _recalc_formulas(path)
    except ImportError:
        raise RuntimeError(
            "No spreadsheet calculator found. Run: pip install formulas "
            "(or install LibreOffice and set SOFFICE_PATH).")


def _num(ws, cell):
    v = ws[cell].value
    return float(v) if isinstance(v, (int, float)) else None


def _close(a, b):
    return a is not None and abs(a - b) <= TOL


def _read(path):
    wb = load_workbook(recalc(path), data_only=True)
    ws = wb[wb.sheetnames[0]]
    return {
        "inputs": {c: _num(ws, c) for c in task.INPUTS},
        "revenue": [_num(ws, c) for c in task.OUTPUT_REVENUE],
        "profit": [_num(ws, c) for c in task.OUTPUT_PROFIT],
        "npv": _num(ws, task.OUTPUT_NPV),
    }


def _outputs_ok(got, inputs):
    e = task.expected(inputs)
    return {
        "revenue": all(_close(g, x) for g, x in zip(got["revenue"], e["revenue"])),
        "profit": all(_close(g, x) for g, x in zip(got["profit"], e["profit"])),
        "npv": _close(got["npv"], e["npv"]),
    }


def _perturbed_copy(path):
    """Copy the agent's workbook and change growth and discount rate."""
    new_inputs = dict(task.INPUTS, B3=0.15, B5=0.10)
    tmp = os.path.join(tempfile.mkdtemp(prefix="perturb_"), "perturbed.xlsx")
    wb = load_workbook(path)  # keep formulas
    for cell, val in new_inputs.items():
        wb["Model"][cell] = val
    wb.save(tmp)
    return tmp, new_inputs


def grade(path):
    got = _read(path)
    result = {"checks": {}, "got": got, "reward": 0.0, "solved": False}

    tampered = any(not _close(got["inputs"][c], v) for c, v in task.INPUTS.items())
    result["checks"]["inputs_untouched"] = not tampered
    if tampered:
        return result

    ok = _outputs_ok(got, task.INPUTS)
    pert_path, pert_inputs = _perturbed_copy(path)
    pgot = _read(pert_path)
    pok = _outputs_ok(pgot, pert_inputs)
    ok["tracks_inputs"] = all(pok.values())

    result["checks"].update(ok)
    result["reward"] = round(sum(WEIGHTS[k] for k, v in ok.items() if v), 4)
    result["solved"] = result["reward"] == 1.0
    return result
