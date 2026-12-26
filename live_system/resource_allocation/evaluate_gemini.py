"""Read-only evaluation of saved RESCUE AI Gemini reports."""
import csv
import re
import math
from pathlib import Path
from decimal import Decimal, ROUND_HALF_UP
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/processed/live/resource_allocation"
G = DATA / "groundwater"
W = DATA / "water_only"

def table_rows(text, district_names):
    rows = {}
    for line in text.splitlines():
        if not line.strip().startswith("|"):
            continue
        cells = [c.strip().replace("**", "") for c in line.strip().strip("|").split("|")]
        if cells[0] in district_names or cells[0] == "Total / Avg":
            if cells[0] in rows:
                raise ValueError("Duplicate report row: " + cells[0])
            rows[cells[0]] = cells[1:]
    return rows

def number(text):
    match = re.match(r"[-+]?\d[\d,]*(?:\.\d+)?", text.strip())
    return match.group().replace(",", "") if match else None

def evaluate():
    water = pd.read_csv(G / "apwrims_five_district_availability.csv").set_index("district")
    grid = pd.read_csv(DATA / "live_grid_context.csv")
    grid["district_name"] = grid["district_name"].str.strip()
    grid["population_sum"] = pd.to_numeric(grid["population_sum"], errors="coerce").fillna(0)
    grid["high"] = grid["population_sum"].where(grid["risk_category"].str.strip().str.lower().isin(["high","very high","severe","critical"]), 0)
    summary = grid.groupby("district_name").agg(pop=("population_sum","sum"), high=("high","sum"), avg=("risk_score","mean"), maximum=("risk_score","max"), rain=("max_rainfall_mm_hr","max"), cells=("grid_id","nunique"), age=("observation_age_hours","max"))
    summary["demand"] = summary.high * 45
    reports = {"Groundwater": (G / "groundwater_gemini_analysis.md").read_text(encoding="utf-8"), "Water planning": (W / "gemini_water_allocation_recommendations.md").read_text(encoding="utf-8")}
    results = []
    def check(module, district, metric, expected, actual, numeric=True):
        if actual is None:
            status = "MISSING"
        elif numeric:
            try:
                a = Decimal(actual)
                e = Decimal(str(expected))
                status = "PASS" if abs(a-e) <= Decimal("0.5") * Decimal(10) ** a.as_tuple().exponent + Decimal("0.0000001") else "FAIL"
            except Exception:
                status = "FAIL"
        else:
            status = "PASS" if str(expected).strip().upper() == actual.strip().upper() else "FAIL"
        results.append(dict(module=module,district=district,metric=metric,reference=expected,gemini=actual,status=status))
    def cell(rows,d,i):
        return rows[d][i] if d in rows and len(rows[d])>i else ""
    gr = table_rows(reports["Groundwater"], water.index)
    wr = table_rows(reports["Water planning"], water.index)
    fields = ["current_level_m_bgl","last_year_level_m_bgl","pre_monsoon_level_m_bgl","post_monsoon_level_m_bgl","reported_available_groundwater_tmc","reported_availability_billion_litres"]
    for d,r in water.iterrows():
        for i,f in enumerate(fields):
            check("Groundwater",d,f,r[f],number(cell(gr,d,i)))
        s = summary.loc[d]
        for i,f in enumerate(["pop","high","avg","maximum","rain","cells","demand"]):
            check("Water planning",d,f,s[f],number(cell(wr,d,i)))
        availability = cell(wr,d,7)
        check("Water planning",d,"billion litres",r[fields[-1]],number(availability))
        tmc = re.search(r"\(([\d,.]+)\s*TMC\)",availability)
        check("Water planning",d,"TMC",r[fields[-2]],tmc.group(1).replace(",","") if tmc else None)
        check("Water planning",d,"freshness status","STALE - PLANNING ONLY" if pd.isna(s.age) or s.age>6 else "WITHIN FRESHNESS LIMIT",cell(wr,d,8) or None,False)
    for i,f in enumerate(fields):
        expected = water[f].mean() if i<4 else water[f].sum()
        check("Groundwater","Total / Avg",f,expected,number(cell(gr,"Total / Avg",i)))
    df = pd.DataFrame(results)
    print("\nRESCUE AI - GEMINI MODEL EVALUATION (saved reports)")
    print(df.to_string(index=False))
    print("\nREFERENCE COMPARISON SUMMARY")
    for module,group in df.groupby("module"):
        numeric = group[group.metric != "freshness status"]
        passed = (numeric.status=="PASS").sum()
        print(f"{module}: numerical accuracy {passed}/{len(numeric)} = {100*passed/len(numeric):.2f}%")
        print(f"  Field completeness: {100*(group.status!='MISSING').mean():.2f}%")
        print(f"  Incorrect numeric fields: {(numeric.status=='FAIL').sum()}; missing: {(numeric.status=='MISSING').sum()}")
    print("Freshness checks:", df[df.metric=="freshness status"].status.value_counts().to_dict())
    print("Narrative faithfulness, hallucination rate, relevance, consistency and latency: NOT MEASURED by this saved-report test.")
    print("Accuracy is agreement with supplied data, not independent real-world validation.")
    output = DATA / "gemini_evaluation"
    output.mkdir(exist_ok=True)
    df.to_csv(output / "comparison.csv",index=False)
    print("Saved:",output / "comparison.csv")

if __name__ == "__main__":
    evaluate()
