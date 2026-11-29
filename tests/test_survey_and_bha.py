"""Headless checks for survey minimum curvature and complex BHA hydraulics.

Run from the repository root:

    python tests/test_survey_and_bha.py
"""
import io
import math
import sys
import tempfile
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import app

CASING = app.API_CASING["13-3/8 in × 72.00 lb/ft"]
FAILURES = []


def check(name, fn):
    try:
        fn()
    except Exception as exc:
        FAILURES.append(name)
        print(f"FAIL  {name}\n      {type(exc).__name__}: {exc}")
        return
    print(f"PASS  {name}")


def base_params(**overrides):
    params = {
        "td": 2500.0, "pc": 1000.0, "kop": 400.0, "eob": 700.0, "inc": 30.0,
        "casing": CASING, "oh": 12.25,
        "dc_len": 200.0, "dc_id": 2.750, "dc_od": 8.000,
        "hwdp_len": 300.0, "hwdp_id": 3.000, "hwdp_od": 5.000, "hwdp_tj_id": 3.063,
        "dp_id": 4.276, "dp_od": 5.000, "dp_tj_id": 3.500, "avg_joint_length": 9.144,
        "mw": 9.2, "r600": 50.0, "r300": 40.0, "Q": 900.0, "tfa": 2.086,
        "surface": 100.0, "motor": 0.0, "rop": 8.0, "cutting_size": 0.250, "cutting_sg": 2.65,
        "geom_mode": "jtype", "bha_mode": "simple",
    }
    params.update(overrides)
    return params


def total_psi(result):
    frame = result["pressure_df"]
    return float(frame.loc[frame["Section"] == "Total Pressure Loss", "Delta P (psi)"].iloc[0])


def section_psi(result, name):
    frame = result["pressure_df"]
    return float(frame.loc[frame["Section"] == name, "Delta P (psi)"].iloc[0])


def meta():
    return {
        "well_name": "WP07", "project": "Test Field", "client": "Test Client",
        "location": "Test", "prepared_by": "Test", "report_number": "1",
        "revision": "0", "report_date": "29 November 2026",
        "assessment_type": "Preliminary Hydraulic & Hole Cleaning Assessment",
    }


def assert_pdf(result, schematic_lengths):
    curve = app.pressure_curve_bha(
        [200, 500, 900, 1200], result["mw"], result["n"], result["k"],
        result["bha_components"], result["pc"], result["casing"], result["oh"],
        result["tfa"], result["surface"], result["motor"],
    ) if result.get("bha_mode") == "complex" else app.pressure_curve(
        [200, 500, 900, 1200],
        (result["mw"], result["n"], result["k"], result["dp_len"], result["dp_id"], result["dp_tj_id"],
         result["avg_joint_length"], result["hwdp_len"], result["hwdp_id"], result["hwdp_tj_id"],
         result["dc_len"], result["dc_id"], result["pc"], result["casing"], result["oh"],
         result["dp_od"], result["hwdp_od"], result["dc_od"], result["tfa"], result["surface"], result["motor"]),
    )
    # The curve at the calculation flowrate has to match the pressure summary.
    at_q = float(curve.iloc[(curve.iloc[:, 0] - result["Q"]).abs().argmin(), 1])
    if abs(at_q - total_psi(result)) > 0.05:
        raise AssertionError(f"pressure curve {at_q} != summary {total_psi(result)}")
    schematic = app.render_schematic(result["td"], result["pc"], *schematic_lengths)
    pdf = app.make_pdf(result, meta(), schematic, curve)
    if not pdf.startswith(b"%PDF") or len(pdf) < 20_000:
        raise AssertionError(f"PDF missing or too small ({len(pdf)} bytes)")
    return pdf


def independent_min_curve(mds, incs, azis):
    north = east = tvd = 0.0
    out = []
    for i, md in enumerate(mds):
        if i == 0:
            out.append((tvd, north, east, 0.0))
            continue
        dmd = md - mds[i - 1]
        i1, i2 = math.radians(incs[i - 1]), math.radians(incs[i])
        a1, a2 = math.radians(azis[i - 1]), math.radians(azis[i])
        cos_dl = math.cos(i1) * math.cos(i2) + math.sin(i1) * math.sin(i2) * math.cos(a2 - a1)
        dl = math.acos(max(-1.0, min(1.0, cos_dl)))
        rf = 1.0 if abs(dl) < 1e-10 else (2.0 / dl) * math.tan(dl / 2.0)
        north += dmd / 2.0 * (math.sin(i1) * math.cos(a1) + math.sin(i2) * math.cos(a2)) * rf
        east += dmd / 2.0 * (math.sin(i1) * math.sin(a1) + math.sin(i2) * math.sin(a2)) * rf
        tvd += dmd / 2.0 * (math.cos(i1) + math.cos(i2)) * rf
        dls = math.degrees(dl) / dmd * 30.0 if dmd else 0.0
        out.append((tvd, north, east, dls))
    return out


def excel_bytes(frame, sheet="Survey", name="survey.xlsx"):
    bio = io.BytesIO()
    with pd.ExcelWriter(bio, engine="openpyxl") as writer:
        frame.to_excel(writer, sheet_name=sheet, index=False)
    bio.seek(0)
    bio.name = name
    return bio


def test_simple_matches_existing_behavior():
    result = app.calculate(base_params())
    if abs(result["dp_len"] - 2000) > 1e-9:
        raise AssertionError(result["dp_len"])
    if abs(total_psi(result) - 2270.048478) > 1e-4:
        raise AssertionError(total_psi(result))
    expected = {
        "Surface Line": 100.0,
        "Mud Motor": 0.0,
        "String (DP + HWDP + DC)": 1908.703749,
        "Bit": 157.652172,
        "Annulus (DP + HWDP + DC)": 103.692556,
    }
    for name, value in expected.items():
        if abs(section_psi(result, name) - value) > 1e-3:
            raise AssertionError(f"{name}: {section_psi(result, name)} != {value}")
    if abs(result["tj_loss"] - 350.92989903356016) > 1e-6:
        raise AssertionError(result["tj_loss"])
    if abs(float(result["traj"]["TVD (m)"].iloc[-1]) - 2245.324624) > 1e-3:
        raise AssertionError(result["traj"]["TVD (m)"].iloc[-1])
    if list(result["traj"]["Point"]) != ["Surface", "KOP", "EOB", "TD"]:
        raise AssertionError(list(result["traj"]["Point"]))
    if abs(result["worst_cc"] - 0.611238229682605) > 1e-6:
        raise AssertionError(result["worst_cc"])
    if abs(float(result["minflow"]["Minimum Flowrate (gpm)"].max()) - 520.19758787622) > 1e-3:
        raise AssertionError(result["minflow"]["Minimum Flowrate (gpm)"].max())
    if abs(result["max_allowable_rop"] - 48.6958297119059) > 1e-3:
        raise AssertionError(result["max_allowable_rop"])
    hc = result["hc_df"].set_index("MD (m)")
    if abs(float(hc.loc[30, "Inclination (deg)"]) - 0.0) > 1e-9:
        raise AssertionError(hc.loc[30, "Inclination (deg)"])
    if abs(float(hc.loc[510, "Inclination (deg)"]) - 9.5) > 1e-9:
        raise AssertionError(hc.loc[510, "Inclination (deg)"])
    if abs(float(hc.loc[720, "Inclination (deg)"]) - 30.0) > 1e-9:
        raise AssertionError(hc.loc[720, "Inclination (deg)"])
    flows = app.pressure_curve(
        [100, 500, 900, 1200],
        (9.2, result["n"], result["k"], 2000, 4.276, 3.5, 9.144, 300, 3.0, 3.063, 200, 2.75, 1000, CASING, 12.25, 5.0, 5.0, 8.0, 2.086, 100, 0),
    )
    expected_curve = {100: 335.890807, 500: 1083.825809, 900: 2270.048478, 1200: 3490.501867}
    for flow, psi in expected_curve.items():
        got = float(flows.loc[flows.iloc[:, 0] == flow].iloc[0, 1])
        if abs(got - psi) > 1e-3:
            raise AssertionError(f"curve {flow}: {got} != {psi}")
    drill = dict(zip(result["drill_labels"], result["drill_values"]))
    if abs(drill["Drill Pipe"] - 919.35452185) > 1e-4:
        raise AssertionError(drill)
    assert_pdf(result, (result["dp_len"], result["hwdp_len"], result["dc_len"]))


def test_minimum_curvature_accuracy():
    straight = pd.DataFrame({"MD": [0, 1000], "Inc": [30, 30], "Azi": [90, 90]})
    traj = app.min_curvature_trajectory(straight)
    expected_tvd = 1000 * math.cos(math.radians(30))
    expected_east = 1000 * math.sin(math.radians(30))
    if abs(float(traj["TVD (m)"].iloc[-1]) - expected_tvd) > 1e-6:
        raise AssertionError(traj["TVD (m)"].iloc[-1])
    if abs(float(traj["Easting (m)"].iloc[-1]) - expected_east) > 1e-6:
        raise AssertionError(traj["Easting (m)"].iloc[-1])
    if abs(float(traj["Northing (m)"].iloc[-1])) > 1e-6:
        raise AssertionError(traj["Northing (m)"].iloc[-1])
    if abs(float(traj["DLS (°/30m)"].iloc[-1])) > 1e-8:
        raise AssertionError(traj["DLS (°/30m)"].iloc[-1])
    if abs(float(traj["Displacement (m)"].iloc[-1]) - expected_east) > 1e-6:
        raise AssertionError("closure")
    if abs(float(traj["Vertical Section (m)"].iloc[-1]) - expected_east) > 1e-6:
        raise AssertionError("vertical section should equal closure when projected on the closure azimuth")
    if abs(float(traj.attrs["vs_azimuth_deg"]) - 90) > 1e-6:
        raise AssertionError(traj.attrs["vs_azimuth_deg"])

    build = ([0, 400, 700, 2500], [0, 0, 30, 30], [0, 0, 0, 0])
    ref = app.trajectory(2500, 400, 700, 30)
    got = app.min_curvature_trajectory(pd.DataFrame({"MD": build[0], "Inc": build[1], "Azi": build[2]}))
    for col in ["TVD (m)", "Northing (m)", "Easting (m)", "Displacement (m)", "DLS (°/30m)"]:
        delta = (got[col] - ref[col]).abs().max()
        if delta > 1e-8:
            raise AssertionError(f"{col} differs from the existing J-type minimum curvature by {delta}")
    indep = independent_min_curve(*build)
    for i, (tvd, north, east, dls) in enumerate(indep):
        if abs(float(got["TVD (m)"].iloc[i]) - tvd) > 1e-8:
            raise AssertionError("independent TVD")
        if abs(float(got["Northing (m)"].iloc[i]) - north) > 1e-8:
            raise AssertionError("independent north")
        if abs(float(got["Easting (m)"].iloc[i]) - east) > 1e-8:
            raise AssertionError("independent east")
        if abs(float(got["DLS (°/30m)"].iloc[i]) - dls) > 1e-8:
            raise AssertionError("independent dls")
    # Constant-curvature 2D build: inclination is linear in measured depth.
    build_df = pd.DataFrame({"MD": build[0], "Inc": build[1], "Azi": build[2]})
    if abs(app.survey_inclination(build_df, 550) - 15) > 1e-6:
        raise AssertionError("2D build midpoint inclination")
    # 3D arc: midpoint inclination is not the arithmetic mean.
    turn = pd.DataFrame({"MD": [0, 300], "Inc": [10, 50], "Azi": [0, 90]})
    mid = app.survey_inclination(turn, 150)
    if abs(mid - 30) < 0.2:
        raise AssertionError(f"3D midpoint inclination looked linear ({mid})")
    if abs(app.survey_inclination(turn, 0) - 10) > 1e-9 or abs(app.survey_inclination(turn, 300) - 50) > 1e-9:
        raise AssertionError("survey inclination does not recover the stations")


def test_survey_excel_validation_and_headers():
    template = app.survey_template_bytes()
    from openpyxl import load_workbook
    book = load_workbook(io.BytesIO(template))
    if book.sheetnames != ["Survey"]:
        raise AssertionError(book.sheetnames)
    formulas = [cell.value for row in book["Survey"].iter_rows() for cell in row if isinstance(cell.value, str) and str(cell.value).startswith("=")]
    if formulas:
        raise AssertionError(formulas)
    parsed, errors, warnings = app.parse_survey_excel(io.BytesIO(template))
    if errors or warnings or list(parsed.columns) != ["MD", "Inc", "Azi"]:
        raise AssertionError((errors, warnings, None if parsed is None else list(parsed.columns)))
    if abs(float(parsed["MD"].max()) - 2500) > 1e-9:
        raise AssertionError(parsed["MD"].max())

    renamed = excel_bytes(pd.DataFrame({
        "Measured Depth (m)": [0, 100, 400],
        "Inclination": [0, 5, 20],
        "Azi": [10, 12, 15],
        "Comment": ["a", "b", "c"],
    }), name="directional.xlsx")
    parsed, errors, warnings = app.parse_survey_excel(renamed)
    if errors or len(parsed) != 3:
        raise AssertionError(errors)

    titled = io.BytesIO()
    with pd.ExcelWriter(titled, engine="openpyxl") as writer:
        frame = pd.DataFrame({"MD (m)": [0, 500], "INC (deg)": [0, 15], "Azimuth (deg)": [0, 40]})
        frame.to_excel(writer, index=False, startrow=2)
    titled.seek(0)
    titled.name = "titled.xlsx"
    parsed, errors, _warnings = app.parse_survey_excel(titled)
    if errors or abs(float(parsed["Inc"].iloc[-1]) - 15) > 1e-9:
        raise AssertionError(errors)

    bad, errors, _warnings = app.parse_survey_excel(excel_bytes(pd.DataFrame({"MD": [0, 100, 50], "Inc": [0, 1, 2], "Azimuth": [0, 0, 0]})))
    if bad is not None or not any("increase" in msg for msg in errors):
        raise AssertionError(errors)
    bad, errors, _warnings = app.parse_survey_excel(excel_bytes(pd.DataFrame({"MD": [0, 100], "Inc": [0, "abc"], "Azimuth": [0, 10]})))
    if bad is not None or not errors:
        raise AssertionError("non-numeric inclination was accepted")
    bad, errors, _warnings = app.parse_survey_excel(excel_bytes(pd.DataFrame({"MD": [-10, 100], "Inc": [0, 1], "Azimuth": [0, 0]})))
    if bad is not None or not any("negative" in msg for msg in errors):
        raise AssertionError(errors)
    bad, errors, warnings = app.parse_survey_excel(excel_bytes(pd.DataFrame({"MD": [50, 150], "Inc": [8, 12], "Azimuth": [20, 25]})))
    if errors or not warnings or float(bad["MD"].iloc[0]) != 0.0 or abs(float(bad["Inc"].iloc[0]) - 8) > 1e-9:
        raise AssertionError((errors, warnings))
    if app.previous_casing_error(2500, 2500) is None or app.previous_casing_error(1000, 2500) is not None:
        raise AssertionError("previous casing validation")
    if app.previous_casing_error(1000, None) is None:
        raise AssertionError("missing TD should be rejected")


def test_survey_drives_hydraulics_and_pdf():
    survey = pd.DataFrame({"MD": [0, 400, 700, 2500], "Inc": [0, 0, 30, 30], "Azi": [0, 0, 0, 0]})
    simple = app.calculate(base_params())
    surveyed = app.calculate(base_params(survey_df=survey, geom_mode="survey", kop=10, eob=20, inc=80))
    if abs(total_psi(surveyed) - total_psi(simple)) > 1e-4:
        raise AssertionError(f"survey pressure {total_psi(surveyed)} != simple {total_psi(simple)}")
    if abs(float(surveyed["traj"]["TVD (m)"].iloc[-1]) - float(simple["traj"]["TVD (m)"].iloc[-1])) > 1e-6:
        raise AssertionError("TVD")
    if abs(surveyed["worst_cc"] - simple["worst_cc"]) > 1e-4:
        raise AssertionError((surveyed["worst_cc"], simple["worst_cc"]))
    if abs(float(surveyed["minflow"]["Minimum Flowrate (gpm)"].max()) - float(simple["minflow"]["Minimum Flowrate (gpm)"].max())) > 1e-2:
        raise AssertionError("minimum flowrate changed for an equivalent survey")
    inc_delta = (surveyed["hc_df"]["Inclination (deg)"] - simple["hc_df"]["Inclination (deg)"]).abs().max()
    if inc_delta > 1e-6:
        raise AssertionError(inc_delta)
    # A vertical survey must not inherit the J-type build, including the Pang inclination factor.
    vertical = pd.DataFrame({"MD": [0, 300, 600], "Inc": [0, 0, 0], "Azi": [0, 0, 0]})
    vertical_result = app.calculate(base_params(td=600, pc=200, kop=100, eob=300, inc=60, dc_len=40, hwdp_len=40, survey_df=vertical, geom_mode="survey"))
    if float(vertical_result["hc_df"]["Inclination (deg)"].max()) > 1e-6:
        raise AssertionError(vertical_result["hc_df"]["Inclination (deg)"].max())
    if abs(float(vertical_result["traj"]["TVD (m)"].iloc[-1]) - 600) > 1e-6:
        raise AssertionError(vertical_result["traj"]["TVD (m)"].iloc[-1])
    assert_pdf(surveyed, (surveyed["dp_len"], surveyed["hwdp_len"], surveyed["dc_len"]))
    assert_pdf(vertical_result, (vertical_result["dp_len"], vertical_result["hwdp_len"], vertical_result["dc_len"]))


def mirror_components():
    return [
        {"name": "Drill Pipe", "length": 2000.0, "od": 5.0, "id": 4.276, "tj_id": 3.5, "joint_length": 9.144, "fixed_dp": 0.0},
        {"name": "HWDP", "length": 300.0, "od": 5.0, "id": 3.0, "tj_id": 3.063, "joint_length": 9.144, "fixed_dp": 0.0},
        {"name": "Drill Collar", "length": 200.0, "od": 8.0, "id": 2.75, "tj_id": None, "joint_length": None, "fixed_dp": 0.0},
    ]


def test_complex_bha_matches_simple_and_moves_with_bit():
    simple = app.calculate(base_params())
    complex_result = app.calculate(base_params(bha_components=mirror_components(), bha_mode="complex"))
    if abs(total_psi(complex_result) - total_psi(simple)) > 1e-4:
        raise AssertionError(f"complex {total_psi(complex_result)} != simple {total_psi(simple)}")
    if abs(complex_result["tj_loss"] - simple["tj_loss"]) > 1e-4:
        raise AssertionError((complex_result["tj_loss"], simple["tj_loss"]))
    if abs(section_psi(complex_result, "BHA Fixed Pressure Drop")) > 1e-9:
        raise AssertionError("unexpected fixed drop")
    if abs(float(complex_result["minflow"]["Minimum Flowrate (gpm)"].max()) - float(simple["minflow"]["Minimum Flowrate (gpm)"].max())) > 1e-2:
        raise AssertionError("hole-cleaning minimum flow changed for an equivalent BHA")
    if abs(complex_result["worst_cc"] - simple["worst_cc"]) > 1e-4:
        raise AssertionError("cutting concentration changed")
    # Shallow bit depth keeps only the bottom of the string in the hole.
    name, od = app.component_at_md(50, 100, mirror_components())
    if name != "Drill Collar" or abs(od - 8.0) > 1e-9:
        raise AssertionError((name, od))
    name, _od = app.component_at_md(2100, 2500, mirror_components())
    if name != "HWDP":
        raise AssertionError(name)
    assert_pdf(complex_result, (complex_result["dp_len"], complex_result["hwdp_len"], complex_result["dc_len"]))


def _workbook_with_dp_length(length):
    book_bytes = app.bha_template_bytes()
    from openpyxl import load_workbook
    book = load_workbook(io.BytesIO(book_bytes))
    sheet = book["BHA"]
    # Template order is bit to surface, so DP is the last data row.
    for row in range(2, sheet.max_row + 1):
        if sheet.cell(row, 1).value == "DP":
            sheet.cell(row, 2).value = length
    bio = io.BytesIO()
    book.save(bio)
    bio.seek(0)
    bio.name = "bha.xlsx"
    return bio


def test_bha_template_auto_explicit_and_validation():
    from openpyxl import load_workbook
    template = app.bha_template_bytes()
    book = load_workbook(io.BytesIO(template))
    if "Notes" not in book.sheetnames or "BHA" not in book.sheetnames:
        raise AssertionError(book.sheetnames)
    notes = " ".join(str(cell.value) for row in book["Notes"].iter_rows() for cell in row if cell.value)
    if "BIT" not in notes.upper() or "Section 5" not in notes:
        raise AssertionError("notes sheet does not explain order and motor loss")
    if "BOTH" not in notes.upper():
        raise AssertionError("notes should require both tool-joint inputs")
    auto, errors, warnings, notes_out = app.parse_bha_excel(io.BytesIO(template), 2500, 12.25, CASING["id"])
    if errors or warnings or not auto:
        raise AssertionError((errors, warnings))
    if not any("auto-filled" in msg for msg in notes_out):
        raise AssertionError(notes_out)
    if abs(sum(item["length"] for item in auto) - 2500) > 1e-6:
        raise AssertionError(sum(item["length"] for item in auto))
    dp = auto[0]
    if dp["name"] != "DP" or abs(dp["length"] - 2049.9) > 1e-6:
        raise AssertionError(dp)
    explicit, errors, warnings, notes_out = app.parse_bha_excel(_workbook_with_dp_length(2049.9), 2500, 12.25, CASING["id"])
    if errors or warnings or notes_out:
        raise AssertionError((errors, warnings, notes_out))
    if abs(explicit[0]["length"] - auto[0]["length"]) > 1e-6:
        raise AssertionError((explicit[0]["length"], auto[0]["length"]))
    short, errors, warnings, _notes = app.parse_bha_excel(_workbook_with_dp_length(1000), 2500, 12.25, CASING["id"])
    if errors or not short or not any("extended" in msg for msg in warnings):
        raise AssertionError((errors, warnings))
    if abs(sum(item["length"] for item in short) - 2500) > 1e-6:
        raise AssertionError("extended BHA does not reach TD")
    too_long, errors, _warnings, _notes = app.parse_bha_excel(_workbook_with_dp_length(5000), 2500, 12.25, CASING["id"])
    if too_long is not None or not any("exceeds" in msg for msg in errors):
        raise AssertionError(errors)
    tight_hole, errors, _warnings, _notes = app.parse_bha_excel(io.BytesIO(template), 2500, 12.0, CASING["id"])
    if tight_hole is not None or not any("open-hole" in msg for msg in errors):
        raise AssertionError(errors)

    # Optional tool joint on only one column is ignored, with a warning.
    partial = pd.DataFrame({
        "Component": ["DC", "DP"],
        "Length (m)": [100, "Auto"],
        "OD (in)": [8, 5],
        "ID (in)": [2.75, 4.276],
        "Tool Joint ID (in)": [None, 3.5],
        "Avg Joint Length (m)": [None, None],
    })
    comps, errors, warnings, _notes = app.parse_bha_excel(excel_bytes(partial, sheet="BHA", name="partial.xlsx"), 400, 12.25, CASING["id"])
    if errors or comps[0].get("tj_id") is not None or not warnings:
        raise AssertionError((errors, warnings, comps))

    auto_result = app.calculate(base_params(bha_components=auto, bha_mode="complex"))
    explicit_result = app.calculate(base_params(bha_components=explicit, bha_mode="complex"))
    if abs(total_psi(auto_result) - total_psi(explicit_result)) > 1e-4:
        raise AssertionError("auto-filled DP and the same explicit DP length disagree")
    if auto_result["hc_df"].empty or auto_result["minflow"].empty or auto_result["rop_depth_df"].empty:
        raise AssertionError("hole cleaning did not run")
    # The bit-side component of the template is the mud motor.
    name, _od = app.component_at_md(2495, 2500, auto)
    if name != "Mud Motor":
        raise AssertionError(name)
    name, _od = app.component_at_md(15, 20, auto)
    if name != "Mud Motor":
        raise AssertionError(f"BHA did not move with the bit: {name}")
    flows = app.pressure_curve_bha([300, 900, 1400], 9.2, auto_result["n"], auto_result["k"], auto, 1000, CASING, 12.25, 2.086, 100, 0)
    if len(flows) != 3 or abs(float(flows.iloc[1, 1]) - total_psi(auto_result)) > 0.05:
        raise AssertionError(flows)
    assert_pdf(auto_result, (auto_result["dp_len"], auto_result["hwdp_len"], auto_result["dc_len"]))
    assert_pdf(explicit_result, (explicit_result["dp_len"], explicit_result["hwdp_len"], explicit_result["dc_len"]))


def test_fixed_pressure_drop_combines_with_section5_motor():
    def pack(fixed, motor):
        components = [
            {"name": "DP", "length": 500.0, "od": 5.0, "id": 4.276, "tj_id": 3.5, "joint_length": 9.144, "fixed_dp": 0.0},
            {"name": "Mud Motor", "length": 100.0, "od": 8.0, "id": 2.5, "tj_id": None, "joint_length": None, "fixed_dp": fixed},
        ]
        return app.calculate(base_params(td=600, pc=200, dc_len=0, hwdp_len=0, bha_components=components, bha_mode="complex", motor=motor, geom_mode="jtype"))
    base = pack(0, 0)
    fixed_only = pack(250, 0)
    both = pack(250, 100)
    if abs(total_psi(fixed_only) - (total_psi(base) + 250)) > 1e-4:
        raise AssertionError((total_psi(fixed_only), total_psi(base)))
    if abs(section_psi(fixed_only, "BHA Fixed Pressure Drop") - 250) > 1e-6:
        raise AssertionError(section_psi(fixed_only, "BHA Fixed Pressure Drop"))
    if abs(section_psi(fixed_only, "Mud Motor")) > 1e-9:
        raise AssertionError("Section 5 was not left at zero")
    if abs(section_psi(fixed_only, "String (BHA components)") - section_psi(base, "String (BHA components)")) > 1e-4:
        raise AssertionError("fixed drop was also added inside the string friction total")
    if abs(section_psi(both, "Mud Motor") - 100) > 1e-6 or abs(section_psi(both, "BHA Fixed Pressure Drop") - 250) > 1e-6:
        raise AssertionError(both["pressure_df"])
    if abs(total_psi(both) - (total_psi(base) + 350)) > 1e-4:
        raise AssertionError(total_psi(both))
    # Tool-joint loss is present only when both optional fields are supplied.
    without = dict(base["bha_components"][0])
    without["tj_id"] = None
    without["joint_length"] = None
    components = [without, dict(base["bha_components"][1])]
    no_tj = app.calculate(base_params(td=600, pc=200, bha_components=components, bha_mode="complex", motor=0))
    if no_tj["tj_loss"] > 1e-8:
        raise AssertionError(no_tj["tj_loss"])
    if base["tj_loss"] <= no_tj["tj_loss"]:
        raise AssertionError("tool-joint loss was not added")
    assert_pdf(both, (both["dp_len"], both["hwdp_len"], both["dc_len"]))


def test_xls_survey_upload():
    import xlwt
    path = Path(tempfile.gettempdir()) / "pdha_survey.xls"
    book = xlwt.Workbook()
    sheet = book.add_sheet("Survey")
    for col, header in enumerate(["MD (m)", "Inc (deg)", "Azimuth (deg)"]):
        sheet.write(0, col, header)
    rows = [(0, 0, 0), (200, 0, 30), (500, 25, 30)]
    for r, row in enumerate(rows, start=1):
        for c, value in enumerate(row):
            sheet.write(r, c, value)
    book.save(str(path))
    parsed, errors, warnings = app.parse_survey_excel(path)
    if errors or warnings or abs(float(parsed["MD"].max()) - 500) > 1e-9:
        raise AssertionError((errors, warnings))
    traj = app.min_curvature_trajectory(parsed)
    if float(traj["TVD (m)"].iloc[-1]) <= 0 or float(traj["DLS (°/30m)"].max()) <= 0:
        raise AssertionError(traj)


def main():
    check("simple BHA + manual J-type matches existing results and PDF", test_simple_matches_existing_behavior)
    check("minimum curvature TVD, closure, vertical section, and inclination", test_minimum_curvature_accuracy)
    check("survey Excel template, header variants, and validation", test_survey_excel_validation_and_headers)
    check("uploaded survey drives hydraulics, hole cleaning, and PDF", test_survey_drives_hydraulics_and_pdf)
    check("complex BHA equivalent to simple BHA, including dynamic position", test_complex_bha_matches_simple_and_moves_with_bit)
    check("BHA template auto length, explicit length, validation, hydraulics, and PDF", test_bha_template_auto_explicit_and_validation)
    check("fixed pressure drop combines with Section 5 without double counting", test_fixed_pressure_drop_combines_with_section5_motor)
    check("legacy .xls survey upload", test_xls_survey_upload)
    print()
    if FAILURES:
        print(f"{len(FAILURES)} test(s) failed: {', '.join(FAILURES)}")
        return 1
    print("All survey and complex-BHA tests passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
