import math
import re
from pathlib import Path
import os
import io
from datetime import date
import pandas as pd
import streamlit as st
from PIL import Image, ImageDraw, ImageFont

APP_DIR = Path(__file__).parent
ICON_PATH = APP_DIR / "assets" / "DrillingHydraulicsIcon_256.png"

# Header styling. The actual icon is rendered with Streamlit so it remains reliable on Streamlit Cloud.
PAGE_CSS = """
<style>
.block-container{max-width:1500px;padding-top:1.0rem;padding-bottom:1.2rem}
.pdha-spacer{height:2.2rem!important;line-height:2.2rem!important;display:block!important}
.pdha-header-wrap{display:block!important;visibility:visible!important;opacity:1!important;position:relative!important;z-index:999999!important;width:100%;margin:0 0 1.0rem 0!important;padding:0!important;overflow:visible!important;clear:both!important}
.pdha-title-row{display:flex!important;align-items:center!important;gap:14px!important;width:100%!important;overflow:visible!important}
.pdha-tool-icon{display:block!important;width:54px!important;height:54px!important;min-width:54px!important;max-width:54px!important;object-fit:contain!important;border-radius:8px!important}
.pdha-title-block{display:block!important;min-width:0!important;flex:1!important}
.pdha-title{display:block!important;visibility:visible!important;opacity:1!important;color:#f4f4f4!important;font-size:34px!important;font-weight:800!important;line-height:1.2!important;margin:0 0 10px 0!important;padding:0!important;letter-spacing:-.3px!important;white-space:normal!important;text-shadow:none!important}
.pdha-sub{display:block!important;visibility:visible!important;color:#9aa0a6!important;font-size:14px!important;font-weight:600!important;line-height:1.25!important;margin:0 0 20px 0!important;padding:0!important}
.pdha-note{display:block!important;visibility:visible!important;background:#19344e!important;color:#48a5ff!important;padding:17px 16px!important;border-radius:8px!important;font-size:14px!important;line-height:1.35!important;box-sizing:border-box;width:100%;overflow:visible!important}
.pdha-icon img{border-radius:10px!important}
[data-testid="stNumberInput"] input, div[data-testid="stNumberInput"] input, div[data-testid="stNumberInput"] input[type="number"]{font-size:16px!important;font-weight:500!important;line-height:1.25!important;min-height:2.6rem!important;font-family:inherit!important;opacity:1!important}
[data-testid="stNumberInput"] input::placeholder{font-size:16px!important}
[data-testid="stNumberInput"] button{min-height:2.6rem!important}
.section{color:#073b73;font-weight:800;font-size:18px;margin:.3rem 0 .45rem}.result{color:#0b63b6;font-weight:800;font-size:18px;margin:.3rem 0 .45rem}
[data-testid="stMetric"]{border:1px solid #d5dde6;border-radius:7px;padding:5px}
</style>
"""

HEADER_HTML = """
<div class="pdha-header-wrap">
  <div class="pdha-title-row">
    <img class="pdha-tool-icon" src="data:image/png;base64,ICON_BASE64_PLACEHOLDER" alt="Hydraulic Tool Icon">
    <div class="pdha-title-block">
      <div class="pdha-title">Preliminary Drilling Hydraulic Tool</div>
      <div class="pdha-sub">Power Law fluid model | developed by Didin Irwansyah for Rigsis Drilling Team</div>
    </div>
  </div>
  <div class="pdha-note">This prototype is intended for preliminary assessment only. It is not a replacement for detailed drilling hydraulic analysis from Mud Company.</div>
</div>
"""

def _render_shell():
    st.set_page_config(page_title="Preliminary Drilling Hydraulic Assessment", page_icon=str(ICON_PATH), layout="wide")
    st.markdown(PAGE_CSS, unsafe_allow_html=True)
    icon_b64=__import__("base64").b64encode(ICON_PATH.read_bytes()).decode("ascii")
    st.markdown(HEADER_HTML.replace("ICON_BASE64_PLACEHOLDER", icon_b64), unsafe_allow_html=True)

API_CASING = {
    "9-5/8 in × 29.30 lb/ft":{"od":9.625,"id":9.063,"drift":8.907},"9-5/8 in × 32.30 lb/ft":{"od":9.625,"id":9.001,"drift":8.845},"9-5/8 in × 36.00 lb/ft":{"od":9.625,"id":8.921,"drift":8.765},"9-5/8 in × 40.00 lb/ft":{"od":9.625,"id":8.835,"drift":8.679},"9-5/8 in × 47.00 lb/ft":{"od":9.625,"id":8.681,"drift":8.525},
    "10-3/4 in × 40.50 lb/ft":{"od":10.750,"id":10.050,"drift":9.984},"10-3/4 in × 51.00 lb/ft":{"od":10.750,"id":9.850,"drift":9.694},"10-3/4 in × 55.50 lb/ft":{"od":10.750,"id":9.760,"drift":9.604},"10-3/4 in × 65.70 lb/ft":{"od":10.750,"id":9.560,"drift":9.404},
    "11-3/4 in × 42.00 lb/ft":{"od":11.750,"id":11.084,"drift":10.928},"11-3/4 in × 47.00 lb/ft":{"od":11.750,"id":11.000,"drift":10.844},"11-3/4 in × 54.00 lb/ft":{"od":11.750,"id":10.880,"drift":10.724},"11-3/4 in × 60.00 lb/ft":{"od":11.750,"id":10.772,"drift":10.616},
    "13-3/8 in × 48.00 lb/ft":{"od":13.375,"id":12.715,"drift":12.559},"13-3/8 in × 54.50 lb/ft":{"od":13.375,"id":12.615,"drift":12.459},"13-3/8 in × 61.00 lb/ft":{"od":13.375,"id":12.515,"drift":12.359},"13-3/8 in × 68.00 lb/ft":{"od":13.375,"id":12.415,"drift":12.259},"13-3/8 in × 72.00 lb/ft":{"od":13.375,"id":12.347,"drift":12.191},
    "16 in × 65.00 lb/ft":{"od":16.000,"id":15.250,"drift":15.062},"16 in × 75.00 lb/ft":{"od":16.000,"id":15.124,"drift":14.936},"16 in × 84.00 lb/ft":{"od":16.000,"id":15.010,"drift":14.822},"18-5/8 in × 87.50 lb/ft":{"od":18.625,"id":17.755,"drift":17.567},
    "20 in × 94.00 lb/ft":{"od":20.000,"id":19.124,"drift":18.936},"20 in × 106.50 lb/ft":{"od":20.000,"id":19.000,"drift":18.812},"20 in × 133.00 lb/ft":{"od":20.000,"id":18.730,"drift":18.542},"20 in × 169.00 lb/ft":{"od":20.000,"id":18.376,"drift":18.188},
}

def _font(size,bold=False):
    # Use a bundled font first so local and Streamlit Cloud render the schematic identically.
    bundled = Path(__file__).parent / "assets" / ("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf")
    candidates=[bundled]
    win_font_dir=Path(os.environ.get("WINDIR","C:/Windows"))/"Fonts"
    candidates += ([win_font_dir/"arialbd.ttf",win_font_dir/"calibrib.ttf",Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),Path("/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf")] if bold else [win_font_dir/"arial.ttf",win_font_dir/"calibri.ttf",Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),Path("/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf")])
    for f in candidates:
        if f.exists(): return ImageFont.truetype(str(f),size=size)
    raise RuntimeError("No TrueType font available for Well Schematic rendering.")

def _center_text(draw,box,text,font,fill=(0,0,0)):
    x1,y1,x2,y2=box; bb=draw.textbbox((0,0),text,font=font); tw,th=bb[2]-bb[0],bb[3]-bb[1]
    draw.text(((x1+x2-tw)/2,(y1+y2-th)/2-2),text,font=font,fill=fill)

def render_schematic(td,previous_casing_depth,dp_len,hwdp_len,dc_len):
    img=Image.open(Path(__file__).parent/"assets"/"well_schematic.jpg").convert("RGB"); d=ImageDraw.Draw(img)
    sx,sy=img.width/1469,img.height/2048
    base={"dp":(856,585,1094,655),"csg":(593,956,830,1027),"hwdp":(1138,1212,1375,1282),"dc":(1138,1544,1376,1615),"oh":(940,1942,1177,2012)}
    boxes={k:tuple(int(v) for v in (x1*sx,y1*sy,x2*sx,y2*sy)) for k,(x1,y1,x2,y2) in base.items()}
    # These values are rasterized into the image.  Use a fixed, bundled font and
    # sizes that remain readable after Streamlit scales the image to the column width.
    fy,fw=_font(45,True),_font(26,True)
    vals={"dp":f"{dp_len:,.0f} m","hwdp":f"{hwdp_len:,.0f} m","dc":f"{dc_len:,.0f} m","csg":f"0 – {previous_casing_depth:,.0f} m","oh":f"{previous_casing_depth:,.0f} – {td:,.0f} m"}
    for key in ("dp","hwdp","dc"): _center_text(d,boxes[key],vals[key],fy)
    for key in ("csg","oh"): _center_text(d,boxes[key],vals[key],fw)
    return img

def pl(R600,R300):
    if R600<=R300 or R300<=0: raise ValueError("R600 must be greater than R300.")
    # WellPlan Power Law formulation in API units.
    n=3.32192809*math.log10(R600/R300)
    k=(0.01065*R300)/((1.70333*300)**n)
    return n,k

def gf(n,a):
    return (((3-a)*n+1)/((4-a)*n))*(1+a/2)

def pipe(Q,rho,L,ID,n,k):
    # WellPlan Power Law pipe-body pressure-loss calculation.
    # rho input is mud weight in ppg; convert to lbm/ft^3 for API-unit equations.
    rho_lbmft3=rho*7.48052
    V_fpm=24.51*Q/ID**2
    V_fps=V_fpm/60.0
    D_ft=ID/12.0
    Gp=(((3*n+1)/(4*n))**n)*8**(n-1)
    gc=32.174
    Re=(rho_lbmft3*V_fps**(2-n)*D_ft**n)/(gc*Gp*k)
    RL=3470-1370*n
    RT=4270-1370*n
    a=(math.log10(n)+3.93)/50
    b=(1.75-math.log10(n))/7
    if Re<=RL:
        f=16/Re
        regime="Laminar"
    elif Re<=RT:
        f=16/RL + (Re-RL)/800*(a/(RT**b)-16/RL)
        regime="Transitional"
    else:
        f=a/(Re**b)
        regime="Turbulent"
    L_ft=L*3.28084
    dp=(rho_lbmft3/gc)*V_fps**2*f*L_ft*(2/D_ft)/144.0
    return dp,V_fps,Re,f,regime

def tool_joint_coefficient(Re):
    if Re < 1000:
        return 0.0
    if Re <= 3000:
        return 1.91*math.log10(Re)-5.64
    if Re <= 13000:
        return 4.66-1.05*math.log10(Re)
    return 0.33

def tool_joint_loss(Q,rho,body_id,tj_id,n,k,avg_joint_length,component_length):
    # Internal Tool Joint (ITJ) minor loss. The WellPlan correlation uses
    # the component-body velocity/Reynolds number; TJ ID is retained as an
    # input/documentation field but is not an explicit term in the correlation.
    _, V_fps, Re, _, regime = pipe(Q,rho,1.0,body_id,n,k)
    ktj=tool_joint_coefficient(Re)
    gc=32.174
    one_tj_psi=(rho*7.48052)*ktj*V_fps**2/(2*gc)/144.0
    n_joints=component_length/avg_joint_length if avg_joint_length>0 else 0.0
    total_psi=one_tj_psi*n_joints
    return total_psi,V_fps,Re,ktj,n_joints,one_tj_psi,regime

def ann(Q,rho,L,hole,OD,n,k):
    # WellPlan Power Law annulus pressure-loss calculation.
    dh_in=hole-OD
    if dh_in<=0: raise ValueError(f"Hole size {hole:.3f} in must exceed pipe OD {OD:.3f} in.")
    rho_lbmft3=rho*7.48052
    V_fpm=24.51*Q/(hole**2-OD**2)
    V_fps=V_fpm/60.0
    dh_ft=dh_in/12.0
    Ga=(((2*n+1)/(2*n))**n)*8**(n-1)
    gc=32.174
    Re=(rho_lbmft3*V_fps**(2-n)*dh_ft**n)/(gc*(2/3)*Ga*k)
    RL=3470-1370*n
    RT=4270-1370*n
    a=(math.log10(n)+3.93)/50
    b=(1.75-math.log10(n))/7
    if Re<=RL:
        f=24/Re
        regime="Laminar"
    elif Re<=RT:
        f=24/RL + (Re-RL)/800*(a/(RT**b)-24/RL)
        regime="Transitional"
    else:
        f=a/(Re**b)
        regime="Turbulent"
    L_ft=L*3.28084
    dp=(rho_lbmft3/gc)*V_fps**2*f*L_ft*(2/dh_ft)/144.0
    return dp,V_fps,Re,f,regime

def bit(Q,rho,tfa,cd=0.95):
    """Bit hydraulic loss using WellPlan-style nozzle discharge coefficient.
    rho is mud weight in ppg; pressure loss is returned in psi.
    """
    if tfa<=0 or cd<=0:
        return 0.0, 0.0
    gc=32.174
    rho_lbmft3=rho*7.48051948
    nozzle_v=0.3208*Q/tfa
    dp=(rho_lbmft3*nozzle_v**2)/(2*gc*cd**2)/144.0
    return dp,tfa

# Pang benchmark assumptions used for the inclination-effect prototype benchmark.
# Pang et al. (2018), Fig. 18: e = 0.5, drill-pipe rotation = 100 rpm,
# S16 Power-Law mud, 3 mm cuttings, 4% injected concentration.
# The CTR table below is a digitized/extracted table supplied for this prototype.
PANG_ECCENTRICITY = 0.5
PANG_RPM = 100.0
PANG_VELOCITIES_MS = (0.508, 1.016, 1.524, 2.032)
PANG_ANGLES_DEG = tuple(range(91))
PANG_CTR = (
    (0.92, 0.95, 0.97, 0.98),
    (0.9, 0.94, 0.96, 0.98),
    (0.88, 0.92, 0.95, 0.97),
    (0.86, 0.91, 0.94, 0.96),
    (0.84, 0.89, 0.93, 0.96),
    (0.82, 0.88, 0.92, 0.95),
    (0.8, 0.86, 0.91, 0.94),
    (0.78, 0.84, 0.9, 0.93),
    (0.75, 0.82, 0.89, 0.92),
    (0.73, 0.81, 0.88, 0.92),
    (0.71, 0.79, 0.87, 0.91),
    (0.68, 0.77, 0.85, 0.9),
    (0.66, 0.75, 0.84, 0.89),
    (0.63, 0.73, 0.83, 0.885),
    (0.61, 0.71, 0.81, 0.88),
    (0.58, 0.69, 0.8, 0.875),
    (0.56, 0.67, 0.78, 0.87),
    (0.53, 0.65, 0.77, 0.865),
    (0.5, 0.63, 0.75, 0.86),
    (0.48, 0.61, 0.74, 0.855),
    (0.45, 0.59, 0.72, 0.85),
    (0.43, 0.57, 0.71, 0.845),
    (0.4, 0.55, 0.69, 0.84),
    (0.38, 0.53, 0.68, 0.835),
    (0.35, 0.51, 0.66, 0.83),
    (0.33, 0.49, 0.65, 0.825),
    (0.31, 0.47, 0.63, 0.82),
    (0.28, 0.45, 0.62, 0.815),
    (0.26, 0.44, 0.6, 0.805),
    (0.24, 0.42, 0.59, 0.795),
    (0.22, 0.4, 0.57, 0.785),
    (0.2, 0.39, 0.56, 0.775),
    (0.19, 0.37, 0.54, 0.765),
    (0.18, 0.36, 0.53, 0.755),
    (0.17, 0.35, 0.52, 0.745),
    (0.16, 0.34, 0.5, 0.735),
    (0.15, 0.33, 0.49, 0.725),
    (0.14, 0.32, 0.48, 0.715),
    (0.13, 0.31, 0.47, 0.705),
    (0.12, 0.3, 0.46, 0.695),
    (0.12, 0.3, 0.45, 0.685),
    (0.11, 0.29, 0.44, 0.675),
    (0.11, 0.29, 0.43, 0.665),
    (0.11, 0.28, 0.42, 0.655),
    (0.11, 0.28, 0.42, 0.645),
    (0.11, 0.28, 0.41, 0.638),
    (0.11, 0.28, 0.41, 0.634),
    (0.11, 0.28, 0.4, 0.63),
    (0.11, 0.28, 0.4, 0.626),
    (0.11, 0.28, 0.39, 0.622),
    (0.11, 0.28, 0.39, 0.618),
    (0.11, 0.28, 0.39, 0.614),
    (0.11, 0.28, 0.39, 0.612),
    (0.11, 0.28, 0.38, 0.61),
    (0.11, 0.28, 0.38, 0.608),
    (0.12, 0.28, 0.38, 0.606),
    (0.12, 0.28, 0.38, 0.604),
    (0.12, 0.28, 0.38, 0.602),
    (0.13, 0.28, 0.38, 0.599),
    (0.13, 0.28, 0.38, 0.596),
    (0.13, 0.28, 0.38, 0.592),
    (0.14, 0.28, 0.38, 0.588),
    (0.14, 0.29, 0.38, 0.584),
    (0.14, 0.29, 0.38, 0.58),
    (0.15, 0.29, 0.38, 0.58),
    (0.15, 0.29, 0.38, 0.58),
    (0.16, 0.3, 0.38, 0.58),
    (0.16, 0.3, 0.39, 0.59),
    (0.17, 0.3, 0.39, 0.59),
    (0.18, 0.31, 0.39, 0.59),
    (0.18, 0.31, 0.4, 0.6),
    (0.19, 0.32, 0.4, 0.6),
    (0.2, 0.32, 0.4, 0.6),
    (0.21, 0.33, 0.41, 0.61),
    (0.21, 0.33, 0.41, 0.61),
    (0.22, 0.34, 0.42, 0.62),
    (0.23, 0.34, 0.42, 0.62),
    (0.24, 0.35, 0.43, 0.63),
    (0.25, 0.35, 0.43, 0.63),
    (0.26, 0.36, 0.44, 0.64),
    (0.27, 0.36, 0.44, 0.64),
    (0.28, 0.37, 0.45, 0.65),
    (0.29, 0.37, 0.45, 0.65),
    (0.3, 0.38, 0.46, 0.66),
    (0.31, 0.38, 0.46, 0.66),
    (0.32, 0.39, 0.47, 0.67),
    (0.33, 0.39, 0.47, 0.67),
    (0.34, 0.4, 0.48, 0.68),
    (0.35, 0.4, 0.48, 0.68),
    (0.35, 0.41, 0.49, 0.69),
    (0.35, 0.41, 0.49, 0.69),
)

def _interp_1d(x, xs, ys):
    """Linear interpolation with endpoint clamping."""
    x=float(x)
    if x <= xs[0]:
        return float(ys[0])
    if x >= xs[-1]:
        return float(ys[-1])
    import bisect
    i=bisect.bisect_right(xs, x)-1
    x0,x1=xs[i],xs[i+1]
    y0,y1=ys[i],ys[i+1]
    if x1 == x0:
        return float(y0)
    return float(y0 + (y1-y0)*(x-x0)/(x1-x0))

def pang_ctr(theta_deg, va_fpm):
    """Interpolate Pang Fig. 18 CTR over inclination and annular/inlet velocity.

    Pang Fig. 18 provides four inlet-velocity curves. The prototype treats
    the tool annular velocity as the corresponding velocity coordinate and
    performs bilinear interpolation in (inclination, velocity). Values outside
    the published/extracted velocity range are clamped to the nearest curve;
    inclination is clamped to 0-90 deg.
    """
    th=max(0.0,min(90.0,float(theta_deg)))
    v_ms=max(PANG_VELOCITIES_MS[0], min(PANG_VELOCITIES_MS[-1], float(va_fpm)/196.8503937))
    # First interpolate inclination for each Pang velocity curve.
    ctr_by_v=[]
    for j in range(len(PANG_VELOCITIES_MS)):
        curve=[row[j] for row in PANG_CTR]
        ctr_by_v.append(_interp_1d(th, PANG_ANGLES_DEG, curve))
    return _interp_1d(v_ms, PANG_VELOCITIES_MS, ctr_by_v)

def pang_inclination_factor(theta_deg, va_fpm):
    """Normalized Pang transport factor = CTR(theta, Va) / CTR(0, Va).

    This is deliberately a normalized, Pang-based empirical correction rather
    than a published Pang equation. It preserves the existing PDHA vertical
    model at 0 deg and applies the extracted Fig. 18 inclination trend at the
    current annular velocity.
    """
    ctr_theta=pang_ctr(theta_deg, va_fpm)
    ctr_vertical=pang_ctr(0.0, va_fpm)
    if ctr_vertical <= 0:
        return 1.0
    return max(0.0, ctr_theta/ctr_vertical)

def moore_slip_velocity(Q,rho_m,hole,pipe_od,n,k,cutting_size,cutting_sg,inclination_deg=0.0):
    """Preliminary cutting-slip model with Pang-based inclination correction.

    Geometric annular velocity is unchanged by inclination. The existing base
    slip model is evaluated first, then its base transport velocity is scaled
    by the normalized Pang CTR factor: Vtransport_inc = Vtransport_base * F_inc.
    The effective slip velocity is back-calculated as Va - Vtransport_inc so
    the rest of the PDHA hole-cleaning engine remains unchanged.
    """
    if hole<=pipe_od: raise ValueError(f"Hole size {hole:.3f} in must exceed pipe OD {pipe_od:.3f} in.")
    if cutting_size<=0 or cutting_sg<=0 or rho_m<=0 or n<=0 or k<=0: raise ValueError("Invalid hole-cleaning input.")
    va_fpm=24.5*Q/(hole**2-pipe_od**2)
    K_moore=510*k
    mu_a=(K_moore/144)*(((hole-pipe_od)/(max(va_fpm,1e-9)/60))**(1-n))*(((2+1/n)/.0208)**n)
    rho_s=cutting_sg*8.3454; delta_rho=rho_s-rho_m
    if delta_rho<=0:
        return va_fpm,0.0,va_fpm,0.0,1.0
    v=174*cutting_size*(delta_rho**.667)/((rho_m*max(mu_a,1e-12))**.333)
    for _ in range(30):
        rep=928*rho_m*max(v,1e-12)*cutting_size/max(mu_a,1e-12)
        if rep<=1:
            nv=4972*cutting_size**2*delta_rho/(rho_m*max(mu_a,1e-12))
        elif rep<2000:
            nv=174*cutting_size*(delta_rho**.667)/((rho_m*max(mu_a,1e-12))**.333)
        else:
            nv=9.24*math.sqrt(cutting_size*delta_rho/rho_m)
        if abs(nv-v)<1e-8: v=nv; break
        v=nv
    rep=928*rho_m*max(v,1e-12)*cutting_size/max(mu_a,1e-12)
    v=max(v,0.0)
    vtransport_base=va_fpm-v
    inc_factor=pang_inclination_factor(inclination_deg,va_fpm)
    vtransport_inc=vtransport_base*inc_factor
    vslip_eff=va_fpm-vtransport_inc
    return va_fpm,vslip_eff,vtransport_inc,rep,inc_factor

def hole_cleaning_interval(Q,rho_m,hole,pipe_od,n,k,rop_mhr,cutting_size,cutting_sg,inclination_deg=0.0):
    """In-house preliminary HC screen with Pang-informed inclination effect.
    Limits: CC <= 5%, transport velocity > 0 ft/min, annular velocity >= 100 ft/min.
    """
    va,vslip,vtransport,rep,inc_factor=moore_slip_velocity(Q,rho_m,hole,pipe_od,n,k,cutting_size,cutting_sg,inclination_deg)
    qcut=rop_mhr*3.28084*hole**2/1471.0
    co=100.0*qcut/(qcut+Q) if (qcut+Q)>0 else float('inf')
    cca=co*va/vtransport if vtransport>0 else float('inf')
    tr=vtransport/va if va>0 else 0.0
    status=(cca<=5.0 and vtransport>0.0 and va>=100.0)
    return va,vslip,vtransport,tr,cca,rep,inc_factor

def hole_cleaning_limits(Q,rho_m,hole,pipe_od,n,k,cutting_size,cutting_sg,inclination_deg=0.0):
    """Return maximum ROP allowed at a given flow by the three HC screens."""
    va,vslip,vtransport,tr,_,rep,inc_factor=hole_cleaning_interval(Q,rho_m,hole,pipe_od,n,k,1.0,cutting_size,cutting_sg,inclination_deg)
    if vtransport<=0 or va<100.0:
        return {"va":va,"vslip":vslip,"vtransport":vtransport,"tr":tr,"rop_max":float('nan'),"criterion":"Transport Velocity / Annular Velocity","rep":rep,"inc_factor":inc_factor}
    target=5.0
    denom_factor=100.0*va/vtransport
    if denom_factor<=0 or target>=denom_factor:
        rop_max=float('inf')
    else:
        amax=target/denom_factor
        A=amax*Q/(1.0-amax)
        rop_max=A*1471.0/(3.28084*hole**2)
    return {"va":va,"vslip":vslip,"vtransport":vtransport,"tr":tr,"rop_max":rop_max,"criterion":"Cutting Concentration" if math.isfinite(rop_max) else "None","rep":rep,"inc_factor":inc_factor}

def trajectory(td,kop,eob,final_inc,azimuth_deg=0.0):
    eob=max(kop,min(eob,td)); stations=[(0.,0.,azimuth_deg,"Surface"),(float(kop),0.,azimuth_deg,"KOP"),(eob,float(final_inc),azimuth_deg,"EOB"),(float(td),float(final_inc),azimuth_deg,"TD")]
    clean=[]
    for row in stations:
        if clean and abs(row[0]-clean[-1][0])<1e-9: clean[-1]=row
        else: clean.append(row)
    N=E=TVD=0.; out=[]
    out.append([clean[0][3],clean[0][0],clean[0][1],clean[0][2],TVD,N,E,math.hypot(N,E),0.])
    for prev,cur in zip(clean[:-1],clean[1:]):
        md1,i1,a1,_=prev; md2,i2,a2,_=cur; dmd=md2-md1; i1r,i2r=map(math.radians,(i1,i2)); a1r,a2r=map(math.radians,(a1,a2))
        dl=math.acos(max(-1,min(1,math.cos(i1r)*math.cos(i2r)+math.sin(i1r)*math.sin(i2r)*math.cos(a2r-a1r))))
        rf=1 if abs(dl)<1e-10 else 2/dl*math.tan(dl/2)
        dN=dmd/2*(math.sin(i1r)*math.cos(a1r)+math.sin(i2r)*math.cos(a2r))*rf; dE=dmd/2*(math.sin(i1r)*math.sin(a1r)+math.sin(i2r)*math.sin(a2r))*rf; dT=dmd/2*(math.cos(i1r)+math.cos(i2r))*rf
        N+=dN; E+=dE; TVD+=dT; dls=math.degrees(dl)/dmd*30 if dmd else 0
        out.append([cur[3],md2,i2,a2,dTVD if False else TVD,N,E,math.hypot(N,E),dls])
    return pd.DataFrame(out,columns=["Point","MD (m)","Inc (°)","Azi (°)","TVD (m)","Northing (m)","Easting (m)","Displacement (m)","DLS (°/30m)"])


def _norm_header(value):
    """Normalize an Excel header so unit suffixes and punctuation do not matter."""
    s=str(value).strip().lower().replace("°"," deg ")
    s=re.sub(r"\(.*?\)"," ",s)
    s=s.replace("_"," ").replace("-"," ").replace("/"," ")
    s=re.sub(r"[^a-z0-9\s]"," ",s)
    s=re.sub(r"\s+"," ",s).strip()
    tokens=[t for t in s.split() if t not in {"m","ft","deg","degree","degrees","in","inch","inches","psi","ppg"}]
    return " ".join(tokens)


def _pick_header(columns, ranked_aliases, used):
    for alias in ranked_aliases:
        for col in columns:
            if col in used:
                continue
            if _norm_header(col)==alias:
                return col
    return None


def _map_headers(columns, groups):
    """groups is an ordered list of (key, ranked aliases). More specific groups should come first."""
    used=set(); mapping={}
    for key, aliases in groups:
        col=_pick_header(columns, aliases, used)
        if col is not None:
            mapping[key]=col
            used.add(col)
    return mapping


def _as_float(value):
    if value is None:
        return None
    if isinstance(value, str):
        s=value.strip()
        if s=="" or s.lower() in {"nan","none","null","-","—"}:
            return None
        s=s.replace(" ","").replace("°","")
        s=re.sub(r"(deg|degrees|degree|meters|meter|ft|psi|in)$","",s,flags=re.IGNORECASE)
        if s.count(",")==1 and "." not in s:
            s=s.replace(",",".")
        else:
            s=s.replace(",","")
        return float(s)
    try:
        if pd.isna(value):
            return None
    except TypeError:
        pass
    return float(value)


def _is_auto(value):
    if value is None:
        return True
    try:
        if not isinstance(value, str) and pd.isna(value):
            return True
    except TypeError:
        pass
    if isinstance(value, str) and value.strip().lower() in {"","auto","automatic","autofill","auto-fill","auto fill"}:
        return True
    return False


def _load_excel(source):
    name=getattr(source,"name","") or ""
    if hasattr(source,"read") and not isinstance(source,(str,Path)):
        data=source.read()
        if hasattr(source,"seek"):
            try: source.seek(0)
            except Exception: pass
        bio=io.BytesIO(data)
    elif isinstance(source,(bytes,bytearray)):
        bio=io.BytesIO(source); name=""
    else:
        bio=source
        name=str(source)
    ext=Path(name).suffix.lower()
    engine="xlrd" if ext==".xls" else "openpyxl"
    try:
        return pd.ExcelFile(bio, engine=engine)
    except Exception:
        if hasattr(bio,"seek"):
            bio.seek(0)
        return pd.ExcelFile(bio)


def _sheet_names_prefer(xl, preferred):
    names=list(xl.sheet_names)
    preferred={p.lower() for p in preferred}
    ordered=[n for n in names if n.strip().lower() in preferred]
    ordered+=[n for n in names if n.strip().lower() not in preferred and n.strip().lower() not in {"notes","note","instructions","readme"}]
    return ordered or names


def _table_from_sheet(xl, sheet, required_keys, groups):
    raw=pd.read_excel(xl, sheet_name=sheet, header=None, dtype=object)
    if raw is None or raw.empty:
        return None, {}, None
    raw=raw.dropna(axis=0, how="all").dropna(axis=1, how="all")
    if raw.empty:
        return None, {}, None
    raw=raw.reset_index(drop=True)
    scan=min(8, len(raw))
    for i in range(scan):
        headers=[]
        for j in range(raw.shape[1]):
            val=raw.iloc[i,j]
            headers.append("" if val is None or (isinstance(val,float) and math.isnan(val)) else str(val).strip())
        mapping=_map_headers(headers, groups)
        if all(k in mapping for k in required_keys):
            body=raw.iloc[i+1:].copy()
            body.columns=headers
            # Excel row number of the header (1-based) is unknown if rows were dropped; keep iloc offset.
            body.attrs["header_offset"]=i
            return body, mapping, i
    return None, {}, None


_SURVEY_GROUPS=[
    ("azi", ["grid azimuth","true azimuth","azimuth","azm","azi","az"]),
    ("inc", ["inclination angle","inclination","incl","inc","deviation","dev"]),
    ("md", ["measured depth","survey depth","hole depth","md","depth"]),
]


def survey_template_bytes():
    """Single-sheet survey template. The tool calculates the trajectory; this file has no formulas."""
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    wb=Workbook(); ws=wb.active; ws.title="Survey"
    headers=["MD (m)","Inc (deg)","Azimuth (deg)"]
    example=[(0,0,0),(400,0,45),(700,30,45),(2500,30,45)]
    header_fill=PatternFill("solid", fgColor="1F4E79")
    thin=Border(
        left=Side(style="thin", color="D9E2F3"), right=Side(style="thin", color="D9E2F3"),
        top=Side(style="thin", color="D9E2F3"), bottom=Side(style="thin", color="D9E2F3"))
    for col, text in enumerate(headers, start=1):
        cell=ws.cell(1, col, text)
        cell.font=Font(bold=True, color="FFFFFF", name="Calibri", size=12)
        cell.fill=header_fill
        cell.alignment=Alignment(horizontal="center")
    for r, row in enumerate(example, start=2):
        for c, val in enumerate(row, start=1):
            cell=ws.cell(r, c, val)
            cell.font=Font(name="Calibri", size=11)
            cell.border=thin
            cell.alignment=Alignment(horizontal="center")
            cell.number_format="0.00"
    ws.column_dimensions["A"].width=16
    ws.column_dimensions["B"].width=16
    ws.column_dimensions["C"].width=18
    ws.auto_filter.ref="A1:C5"
    ws.freeze_panes="A2"
    bio=io.BytesIO(); wb.save(bio); return bio.getvalue()


def parse_survey_excel(source):
    """Read MD / Inc / Azimuth from an Excel survey.

    Returns (dataframe with columns MD, Inc, Azi, errors, warnings).
    The dataframe is None when errors is non-empty. MD is strictly increasing
    and, when the file does not start at surface, a tie-in at MD 0 m is added
    that holds the first survey inclination.
    """
    errors=[]; warnings=[]
    try:
        xl=_load_excel(source)
    except Exception as exc:
        return None, [f"Could not read the Excel survey ({exc}). Save the file as .xlsx or .xls and try again."], []
    table=mapping=None
    for sheet in _sheet_names_prefer(xl, ("survey","well survey","directional survey","trajectory")):
        table, mapping, header_i=_table_from_sheet(xl, sheet, ("md","inc","azi"), _SURVEY_GROUPS)
        if table is not None:
            break
    if table is None:
        found=[]
        try:
            peek=pd.read_excel(xl, sheet_name=0, nrows=1)
            found=[str(c) for c in peek.columns]
        except Exception:
            found=[]
        return None, ["The survey must contain MD, Inc, and Azimuth columns. Recognized headers include MD, Measured Depth, Inc, Inclination, Azi, and Azimuth." + (f" Found: {', '.join(found)}." if found else "")], []
    md_col, inc_col, azi_col=mapping["md"], mapping["inc"], mapping["azi"]
    rows=[]
    excel_row0=header_i+2
    for offset, rec in enumerate(table.itertuples(index=False)):
        # itertuples does not help with duplicate column names; use iloc.
        raw_md=table.iloc[offset][md_col]
        raw_inc=table.iloc[offset][inc_col]
        raw_azi=table.iloc[offset][azi_col]
        if _is_auto(raw_md) and _is_auto(raw_inc) and _is_auto(raw_azi):
            continue
        excel_row=excel_row0+offset
        try:
            md=_as_float(raw_md); inc=_as_float(raw_inc); azi=_as_float(raw_azi)
        except (TypeError, ValueError):
            errors.append(f"Row {excel_row}: MD, Inc, and Azimuth must be numeric.")
            continue
        if md is None or inc is None or azi is None:
            errors.append(f"Row {excel_row}: MD, Inc, and Azimuth are required on every survey station.")
            continue
        if not math.isfinite(md) or not math.isfinite(inc) or not math.isfinite(azi):
            errors.append(f"Row {excel_row}: MD, Inc, and Azimuth must be finite numbers.")
            continue
        if md<0:
            errors.append(f"Row {excel_row}: MD ({md:g} m) cannot be negative.")
        if inc<0 or inc>180:
            errors.append(f"Row {excel_row}: Inclination ({inc:g}°) must be between 0 and 180.")
        rows.append((excel_row, md, inc, azi%360.0))
    if errors:
        return None, errors, warnings
    if len(rows)<2:
        return None, ["The survey needs at least two stations (MD, Inc, Azimuth)."], warnings
    for (row_a, md_a, _, _), (row_b, md_b, _, _) in zip(rows, rows[1:]):
        if md_b<=md_a+1e-9:
            errors.append(f"Measured depth must increase down the well. Row {row_b} (MD {md_b:g} m) is not deeper than row {row_a} (MD {md_a:g} m).")
    if errors:
        return None, errors, warnings
    if rows[0][1]>1e-6:
        warnings.append(
            f"Survey starts at MD {rows[0][1]:.2f} m. A surface tie-in was added at MD 0 m holding inclination {rows[0][2]:.2f}° and azimuth {rows[0][3]:.2f}°."
        )
        rows=[(1, 0.0, rows[0][2], rows[0][3])]+rows
    if rows[-1][1]>20000:
        errors.append(f"Survey TD ({rows[-1][1]:,.1f} m) is outside the supported range (0–20,000 m).")
        return None, errors, warnings
    df=pd.DataFrame({"MD":[r[1] for r in rows], "Inc":[r[2] for r in rows], "Azi":[r[3] for r in rows]})
    return df, [], warnings


def previous_casing_error(previous_casing_depth, td):
    """Survey-mode check: the previous casing shoe must be above TD."""
    if td is None:
        return "Upload a valid well survey before calculating."
    if not (float(previous_casing_depth)<float(td)):
        return f"Previous casing depth ({float(previous_casing_depth):,.1f} m) must be less than survey TD ({float(td):,.1f} m)."
    return None


def _dogleg_rf(i1, a1, i2, a2):
    """Minimum-curvature dogleg (rad) and ratio factor. Same formulation as trajectory()."""
    i1r,i2r=math.radians(i1),math.radians(i2)
    a1r,a2r=math.radians(a1),math.radians(a2)
    cos_dl=math.cos(i1r)*math.cos(i2r)+math.sin(i1r)*math.sin(i2r)*math.cos(a2r-a1r)
    dl=math.acos(max(-1.0, min(1.0, cos_dl)))
    rf=1.0 if abs(dl)<1e-10 else (2.0/dl)*math.tan(dl/2.0)
    return dl, rf, i1r, i2r, a1r, a2r


def min_curvature_trajectory(survey_df, vs_azimuth_deg=None):
    """Minimum-curvature TVD, North, East, DLS, closure, and vertical section.

    Vertical section is projected onto the closure direction at TD when
    vs_azimuth_deg is omitted, so vertical section at TD equals closure distance.
    """
    mds=[float(x) for x in survey_df["MD"].tolist()]
    incs=[float(x) for x in survey_df["Inc"].tolist()]
    azis=[float(x) for x in survey_df["Azi"].tolist()]
    if len(mds)<1:
        raise ValueError("Survey has no stations.")
    north=[0.0]; east=[0.0]; tvd=[0.0]; dls=[0.0]
    # Integrate from the first station. A non-zero first MD is treated as a hold
    # from surface only when the parser inserted that tie-in; callers that pass
    # an already-tied survey start at MD 0 with N=E=TVD=0.
    if mds[0]!=0.0:
        north[0]=0.0; east[0]=0.0; tvd[0]=0.0
    for i in range(1, len(mds)):
        dmd=mds[i]-mds[i-1]
        dl,rf,i1r,i2r,a1r,a2r=_dogleg_rf(incs[i-1], azis[i-1], incs[i], azis[i])
        dN=dmd/2.0*(math.sin(i1r)*math.cos(a1r)+math.sin(i2r)*math.cos(a2r))*rf
        dE=dmd/2.0*(math.sin(i1r)*math.sin(a1r)+math.sin(i2r)*math.sin(a2r))*rf
        dT=dmd/2.0*(math.cos(i1r)+math.cos(i2r))*rf
        north.append(north[-1]+dN); east.append(east[-1]+dE); tvd.append(tvd[-1]+dT)
        dls.append(math.degrees(dl)/dmd*30.0 if dmd else 0.0)
    closure=[math.hypot(n,e) for n,e in zip(north, east)]
    if vs_azimuth_deg is None:
        if closure[-1]<1e-8:
            vs_azimuth_deg=azis[-1]
        else:
            vs_azimuth_deg=math.degrees(math.atan2(east[-1], north[-1]))%360.0
    vs_r=math.radians(vs_azimuth_deg)
    vertical=[n*math.cos(vs_r)+e*math.sin(vs_r) for n,e in zip(north, east)]
    closure_azi=[(math.degrees(math.atan2(e,n))%360.0 if math.hypot(n,e)>=1e-8 else float(vs_azimuth_deg)) for n,e in zip(north, east)]
    points=[]
    for i, md in enumerate(mds):
        if i==0 and abs(md)<1e-9:
            points.append("Surface")
        elif i==len(mds)-1:
            points.append("TD")
        else:
            points.append(f"S{i}")
    out=pd.DataFrame({
        "Point":points,
        "MD (m)":mds,
        "Inc (°)":incs,
        "Azi (°)":azis,
        "TVD (m)":tvd,
        "Northing (m)":north,
        "Easting (m)":east,
        "Displacement (m)":closure,
        "DLS (°/30m)":dls,
        "Vertical Section (m)":vertical,
        "Closure Azimuth (°)":closure_azi,
    })
    out.attrs["vs_azimuth_deg"]=float(vs_azimuth_deg)
    return out


def _survey_arrays(survey_df):
    return (
        [float(x) for x in survey_df["MD"].tolist()],
        [float(x) for x in survey_df["Inc"].tolist()],
        [float(x) for x in survey_df["Azi"].tolist()],
    )


def _attitude_vector(inc_deg, azi_deg):
    i=math.radians(inc_deg); a=math.radians(azi_deg)
    return (math.sin(i)*math.cos(a), math.sin(i)*math.sin(a), math.cos(i))


def survey_inclination_arrays(mds, incs, azis, md):
    """Minimum-curvature inclination at MD (spherical interpolation along the arc)."""
    import bisect
    md=float(md)
    if md<=mds[0]:
        return float(incs[0])
    if md>=mds[-1]:
        return float(incs[-1])
    i=bisect.bisect_right(mds, md)-1
    md1,md2=mds[i],mds[i+1]
    span=md2-md1
    s=0.0 if span<=0 else (md-md1)/span
    i1,i2=incs[i],incs[i+1]
    a1,a2=azis[i],azis[i+1]
    beta=_dogleg_rf(i1,a1,i2,a2)[0]
    t1=_attitude_vector(i1,a1); t2=_attitude_vector(i2,a2)
    sin_b=math.sin(beta)
    if abs(sin_b)<1e-12:
        t=tuple((1.0-s)*t1[k]+s*t2[k] for k in range(3))
        norm=math.sqrt(sum(v*v for v in t)) or 1.0
        t=tuple(v/norm for v in t)
    else:
        w1=math.sin((1.0-s)*beta)/sin_b
        w2=math.sin(s*beta)/sin_b
        t=tuple(w1*t1[k]+w2*t2[k] for k in range(3))
    cos_inc=max(-1.0, min(1.0, t[2]))
    return math.degrees(math.acos(cos_inc))


def survey_inclination(survey_df, md):
    mds, incs, azis=_survey_arrays(survey_df)
    return survey_inclination_arrays(mds, incs, azis, md)


def component_family(name):
    """Classify a component for the three-box schematic (DP / HWDP / remaining BHA)."""
    n=" ".join(str(name).lower().replace("_"," ").replace("-"," ").split())
    compact=n.replace(" ","")
    if "hwdp" in compact or "heavyweight" in compact or "heavy weight" in n:
        return "hwdp"
    tokens=n.split()
    if compact in {"dp","drillpipe"} or n in {"drill pipe","drillpipe"} or n.startswith("drill pipe") or ("dp" in tokens and "hwdp" not in compact):
        return "dp"
    return "other"


_BHA_GROUPS=[
    ("tj", ["internal tool joint id","tool joint id","tooljoint id","tj id","itj id","itj"]),
    ("joint", ["average joint length","avg joint length","joint length"]),
    ("fixed", ["fixed pressure drop","fixed pressure loss","fixed dp","pressure drop","tool pressure loss"]),
    ("component", ["bha component","component","description","name","type","item"]),
    ("length", ["component length","length","len"]),
    ("od", ["outside diameter","outer diameter","body od","od"]),
    ("id", ["inside diameter","inner diameter","body id","id"]),
]


def bha_template_bytes():
    """Complex-BHA workbook: example components from the bit upward, plus a Notes sheet."""
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter
    wb=Workbook()
    ws=wb.active; ws.title="BHA"
    headers=["Component","Length (m)","OD (in)","ID (in)","Tool Joint ID (in)","Avg Joint Length (m)","Fixed Pressure Drop (psi)"]
    # Bottom / bit side first, surface DP last. DP length is Auto so it fills to TD.
    example=[
        ("Mud Motor", 9.6, 8.000, 2.500, None, None, 0),
        ("Stabilizer", 1.8, 12.125, 2.750, None, None, None),
        ("MWD", 9.2, 6.750, 2.813, None, None, None),
        ("NMDC", 9.5, 6.500, 2.250, None, None, None),
        ("DC", 150, 8.000, 2.750, None, None, None),
        ("HWDP", 270, 5.000, 3.000, 3.063, 9.144, None),
        ("DP", "Auto", 5.000, 4.276, 3.500, 9.144, None),
    ]
    header_fill=PatternFill("solid", fgColor="1F4E79")
    auto_fill=PatternFill("solid", fgColor="FFF2CC")
    thin=Border(
        left=Side(style="thin", color="D9E2F3"), right=Side(style="thin", color="D9E2F3"),
        top=Side(style="thin", color="D9E2F3"), bottom=Side(style="thin", color="D9E2F3"))
    for col, text in enumerate(headers, start=1):
        cell=ws.cell(1, col, text)
        cell.font=Font(bold=True, color="FFFFFF", name="Calibri", size=11)
        cell.fill=header_fill
        cell.alignment=Alignment(horizontal="center", wrap_text=True)
    for r, row in enumerate(example, start=2):
        for c, val in enumerate(row, start=1):
            cell=ws.cell(r, c, val if val is not None else None)
            cell.font=Font(name="Calibri", size=11)
            cell.border=thin
            cell.alignment=Alignment(horizontal="center")
            if c==1:
                cell.alignment=Alignment(horizontal="left")
            elif c in (3,4,5) and isinstance(val,(int,float)):
                cell.number_format="0.000"
            elif c in (2,6) and isinstance(val,(int,float)):
                cell.number_format="0.000"
            elif c==7 and isinstance(val,(int,float)):
                cell.number_format="0.0"
            if r==len(example)+1 and c==2:
                cell.fill=auto_fill
                cell.font=Font(name="Calibri", size=11, bold=True)
    widths=[22,14,12,12,20,22,28]
    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width=w
    ws.row_dimensions[1].height=32
    ws.freeze_panes="A2"
    ws.auto_filter.ref=f"A1:G{1+len(example)}"
    notes=wb.create_sheet("Notes")
    notes_lines=[
        "Complex BHA template",
        "List every component from the BIT (first data row) up to SURFACE (last data row). Do not include the bit — bit pressure is calculated from Bit TFA in the tool.",
        "Required columns: Component, Length (m), OD (in), ID (in).",
        "Length (m): enter a number. On the TOP row only (the last row, normally DP), Length may be blank or Auto. Auto fills the remaining length so the string reaches TD.",
        "If every length is explicit and the total is shorter than TD, the top component is extended to TD and a warning is shown. If the total is longer than TD, the file is rejected.",
        "OD (in) must be smaller than both the previous-casing ID and the open-hole size. ID (in) must be smaller than OD.",
        "Optional Tool Joint ID (in) and Avg Joint Length (m): internal tool-joint loss is calculated only when BOTH values are provided for that component.",
        "Optional Fixed Pressure Drop (psi): a constant tool loss (mud motor, MWD, and similar). These values are summed into a separate BHA Fixed Pressure Drop line.",
        "Section 5 Mud Motor Pressure Loss is additional. It is not replaced by a Mud Motor row in this sheet. If the motor loss is entered here as a fixed pressure drop, set Section 5 to 0 so it is not counted twice. If both are filled, they are added together.",
        "The tool calculates Power Law pipe pressure loss and annular pressure loss for each component on its measured-depth interval, and it moves the whole stack with bit depth for hole cleaning.",
    ]
    notes["A1"]="Instructions"
    notes["A1"].font=Font(bold=True, size=14, color="1F4E79", name="Calibri")
    for i, line in enumerate(notes_lines, start=3):
        cell=notes.cell(i, 1, line)
        cell.font=Font(bold=(i==3), name="Calibri", size=11)
        cell.alignment=Alignment(wrap_text=True, vertical="top")
    notes.column_dimensions["A"].width=140
    notes.row_dimensions[3].height=22
    bio=io.BytesIO(); wb.save(bio); return bio.getvalue()


def parse_bha_excel(source, td, open_hole=None, casing_id=None):
    """Parse a complex BHA workbook.

    Excel order is bit-side (first row) to surface (last row). The returned
    component list is surface-to-bit, with the top length resolved against TD.
    Each component dict has name, length, od, id, tj_id, joint_length, fixed_dp.
    Returns (components or None, errors, warnings, notes).
    """
    errors=[]; warnings=[]; notes=[]
    if td is None or not math.isfinite(float(td)) or float(td)<=0:
        return None, ["Total depth is required before a complex BHA can be checked against the well."], warnings, notes
    td=float(td)
    try:
        xl=_load_excel(source)
    except Exception as exc:
        return None, [f"Could not read the BHA workbook ({exc}). Save the file as .xlsx or .xls and try again."], warnings, notes
    table=mapping=None; header_i=0
    for sheet in _sheet_names_prefer(xl, ("bha","drillstring","drill string","components")):
        table, mapping, header_i=_table_from_sheet(xl, sheet, ("component","length","od","id"), _BHA_GROUPS)
        if table is not None:
            break
    if table is None:
        return None, ["The BHA sheet must contain Component, Length (m), OD (in), and ID (in) columns."], warnings, notes
    parsed=[]
    excel_row0=header_i+2
    for offset in range(len(table)):
        rec=table.iloc[offset]
        raw_name=rec[mapping["component"]]
        raw_len=rec[mapping["length"]]
        raw_od=rec[mapping["od"]]
        raw_id=rec[mapping["id"]]
        raw_tj=rec[mapping["tj"]] if "tj" in mapping else None
        raw_joint=rec[mapping["joint"]] if "joint" in mapping else None
        raw_fixed=rec[mapping["fixed"]] if "fixed" in mapping else None
        blank_name=_is_auto(raw_name) or (isinstance(raw_name,str) and raw_name.strip()=="")
        if blank_name and _is_auto(raw_len) and _is_auto(raw_od) and _is_auto(raw_id):
            continue
        excel_row=excel_row0+offset
        name="" if raw_name is None else str(raw_name).strip()
        if name=="" or name.lower() in {"nan","none"}:
            errors.append(f"Row {excel_row}: Component name is required.")
            continue
        auto=_is_auto(raw_len)
        length=None
        if not auto:
            try:
                length=_as_float(raw_len)
            except (TypeError, ValueError):
                errors.append(f"Row {excel_row} ({name}): Length must be a number or Auto.")
                continue
            if length is None or not math.isfinite(length) or length<=0:
                errors.append(f"Row {excel_row} ({name}): Length must be greater than 0 m, or Auto on the top row.")
                continue
        try:
            od=_as_float(raw_od); id_=_as_float(raw_id)
        except (TypeError, ValueError):
            errors.append(f"Row {excel_row} ({name}): OD and ID must be numeric.")
            continue
        if od is None or id_ is None or not math.isfinite(od) or not math.isfinite(id_):
            errors.append(f"Row {excel_row} ({name}): OD and ID are required.")
            continue
        if od<=0 or id_<=0:
            errors.append(f"Row {excel_row} ({name}): OD and ID must be greater than 0.")
            continue
        if id_>=od-1e-9:
            errors.append(f"Row {excel_row} ({name}): ID ({id_:.3f} in) must be smaller than OD ({od:.3f} in).")
        if open_hole is not None and od>=float(open_hole)-1e-9:
            errors.append(f"Row {excel_row} ({name}): OD ({od:.3f} in) must be smaller than the open-hole size ({float(open_hole):.3f} in).")
        if casing_id is not None and od>=float(casing_id)-1e-9:
            errors.append(f"Row {excel_row} ({name}): OD ({od:.3f} in) must be smaller than the previous casing ID ({float(casing_id):.3f} in), because the BHA is pulled through casing as bit depth changes.")
        tj_id=None; joint=None
        try:
            if not _is_auto(raw_tj):
                tj_id=_as_float(raw_tj)
            if not _is_auto(raw_joint):
                joint=_as_float(raw_joint)
        except (TypeError, ValueError):
            errors.append(f"Row {excel_row} ({name}): Tool Joint ID and Avg Joint Length must be numeric when provided.")
            continue
        if (tj_id is None) ^ (joint is None):
            warnings.append(f"{name}: tool-joint loss was skipped because both Tool Joint ID and Avg Joint Length are required.")
            tj_id=None; joint=None
        if tj_id is not None and (not math.isfinite(tj_id) or tj_id<=0 or not math.isfinite(joint) or joint<=0):
            errors.append(f"Row {excel_row} ({name}): Tool Joint ID and Avg Joint Length must be greater than 0 when provided.")
            tj_id=None; joint=None
        fixed=0.0
        if not _is_auto(raw_fixed):
            try:
                fixed_val=_as_float(raw_fixed)
            except (TypeError, ValueError):
                errors.append(f"Row {excel_row} ({name}): Fixed Pressure Drop must be numeric.")
                continue
            if fixed_val is None:
                fixed=0.0
            elif not math.isfinite(fixed_val) or fixed_val<0:
                errors.append(f"Row {excel_row} ({name}): Fixed Pressure Drop cannot be negative.")
                continue
            else:
                fixed=float(fixed_val)
        parsed.append({"name":name,"length":None if auto else float(length),"od":float(od),"id":float(id_),"tj_id":None if tj_id is None else float(tj_id),"joint_length":None if joint is None else float(joint),"fixed_dp":float(fixed),"auto":auto,"row":excel_row})
    if not parsed and not errors:
        errors.append("The BHA sheet has no component rows.")
    if errors:
        return None, errors, warnings, notes
    auto_rows=[c for c in parsed if c["auto"]]
    if len(auto_rows)>1:
        return None, ["Only one component can have a blank or Auto length, and it must be the top (last) row."], warnings, notes
    if len(auto_rows)==1 and not parsed[-1]["auto"]:
        return None, [f"Auto length is only allowed on the top row (last Excel row). {auto_rows[0]['name']} is not the surface component."], warnings, notes
    explicit=sum(c["length"] for c in parsed if not c["auto"])
    if parsed[-1]["auto"]:
        fill=td-explicit
        if fill<-1e-6:
            return None, [f"BHA length below the Auto row is {explicit:.2f} m, which already exceeds TD ({td:.2f} m). Shorten the components or increase TD."], warnings, notes
        fill=max(0.0, fill)
        parsed[-1]["length"]=fill
        if fill<=1e-9:
            warnings.append(f"Top component {parsed[-1]['name']} length is 0 m because the other components already equal TD ({td:.2f} m).")
        else:
            notes.append(f"Top component {parsed[-1]['name']} length was auto-filled to {fill:.2f} m so the string reaches TD ({td:.2f} m).")
    else:
        gap=td-explicit
        if gap<-0.01:
            return None, [f"Total BHA length ({explicit:.2f} m) exceeds TD ({td:.2f} m) by {-gap:.2f} m. Shorten the string or increase TD."], warnings, notes
        if gap>0.01:
            parsed[-1]["length"]=float(parsed[-1]["length"])+gap
            warnings.append(
                f"Total BHA length was {explicit:.2f} m, {gap:.2f} m shorter than TD ({td:.2f} m). "
                f"The top component {parsed[-1]['name']} was extended to {parsed[-1]['length']:.2f} m so the string reaches surface."
            )
        elif abs(gap)>1e-9:
            parsed[-1]["length"]=float(parsed[-1]["length"])+gap
    for comp in parsed:
        comp.pop("auto", None)
        comp.pop("row", None)
        comp["length"]=float(comp["length"])
    # Excel is bit -> surface. Hydraulics and the preview walk surface -> bit.
    surface_to_bit=list(reversed(parsed))
    return surface_to_bit, [], warnings, notes


def bha_preview_frame(components):
    """Surface-to-bit table with measured-depth intervals."""
    rows=[]; depth=0.0
    for comp in components:
        length=float(comp["length"])
        rows.append({
            "Component":comp["name"],
            "MD From (m)":depth,
            "MD To (m)":depth+length,
            "Length (m)":length,
            "OD (in)":comp["od"],
            "ID (in)":comp["id"],
            "Tool Joint ID (in)":comp.get("tj_id"),
            "Avg Joint Length (m)":comp.get("joint_length"),
            "Fixed Pressure Drop (psi)":comp.get("fixed_dp") or 0.0,
        })
        depth+=length
    return pd.DataFrame(rows)


def bha_ranges_at_bit_depth(bit_depth, components):
    """Place the surface-to-bit design in the hole, keeping the bottom of the string on the bit."""
    remaining=float(bit_depth)
    cursor=float(bit_depth)
    collected=[]
    for comp in reversed(components):
        if remaining<=1e-12:
            break
        length=min(float(comp["length"]), remaining)
        if length<=1e-12:
            continue
        top=cursor-length
        item=dict(comp)
        item["start"]=top
        item["end"]=cursor
        item["length_in_hole"]=length
        collected.append(item)
        cursor=top
        remaining-=length
    collected.reverse()
    return collected


def component_at_md(md, bit_depth, components):
    ranges=bha_ranges_at_bit_depth(bit_depth, components)
    for comp in ranges:
        start,end=comp["start"],comp["end"]
        if start<=md<end or (abs(md-end)<1e-9 and end>=float(bit_depth)-1e-9):
            return comp["name"], comp["od"]
    for comp in reversed(ranges):
        if comp["end"]>comp["start"] and md<=comp["end"]+1e-9:
            return comp["name"], comp["od"]
    if ranges:
        return ranges[-1]["name"], ranges[-1]["od"]
    return "—", 0.0


def _legacy_bha_dimensions(components, td):
    """DP / HWDP / remaining-BHA lengths and representative diameters for the schematic and PDF fallbacks."""
    buckets={"dp":[],"hwdp":[],"other":[]}
    for comp in components:
        buckets[component_family(comp["name"])].append(comp)
    def _sum(group):
        return float(sum(c["length"] for c in group))
    def _first(group, field, default):
        for comp in group:
            val=comp.get(field)
            if val not in (None, ""):
                return float(val)
        return float(default)
    dp_len=_sum(buckets["dp"]); hwdp_len=_sum(buckets["hwdp"]); other_len=_sum(buckets["other"])
    # Anything that is not DP or HWDP is drawn in the bottom schematic box.
    if abs((dp_len+hwdp_len+other_len)-float(td))>0.05 and buckets["other"]:
        other_len=max(0.0, float(td)-dp_len-hwdp_len)
    return {
        "dp_len":dp_len, "hwdp_len":hwdp_len, "dc_len":other_len,
        "dp_id":_first(buckets["dp"], "id", 4.276), "dp_od":_first(buckets["dp"], "od", 5.0),
        "dp_tj_id":_first(buckets["dp"], "tj_id", 0.0), "avg_joint_length":_first(buckets["dp"], "joint_length", 0.0) or _first(buckets["hwdp"], "joint_length", 9.144),
        "hwdp_id":_first(buckets["hwdp"], "id", 3.0), "hwdp_od":_first(buckets["hwdp"], "od", 5.0), "hwdp_tj_id":_first(buckets["hwdp"], "tj_id", 0.0),
        "dc_id":_first(buckets["other"], "id", 2.75), "dc_od":_first(buckets["other"], "od", 8.0),
    }


def _string_annulus_losses(Q, mw, n, k, components, pc, casing_id, oh):
    """Power Law pipe + optional tool-joint loss, and annular loss split at the casing shoe."""
    prows=[]; component_totals={}; ptotal=0.0; tj_loss=0.0; fixed_bha_dp=0.0
    for comp in components:
        fixed_bha_dp+=float(comp.get("fixed_dp") or 0.0)
        length=float(comp["length"])
        if length<=0:
            continue
        vals=pipe(Q, mw, length, comp["id"], n, k)
        tj=None
        if comp.get("tj_id") and comp.get("joint_length"):
            tj=tool_joint_loss(Q, mw, comp["id"], comp["tj_id"], n, k, comp["joint_length"], length)
            tj_loss+=tj[0]
        body=vals[0]
        component_totals[comp["name"]]=component_totals.get(comp["name"], 0.0)+body+(tj[0] if tj else 0.0)
        ptotal+=body+(tj[0] if tj else 0.0)
        prows.append([f"{comp['name']} Body", length, comp["id"], vals[1], vals[2], vals[4], vals[3], body])
        if tj:
            prows.append([f"{comp['name']} Internal Tool Joint (ITJ)", tj[4], comp["tj_id"], tj[1], tj[2], tj[6], tj[3], tj[0]])
    arows=[]; atotal=0.0; ann_map={}; depth=0.0
    for comp in components:
        length=float(comp["length"]); od=float(comp["od"]); name=comp["name"]
        start,end=depth, depth+length; depth=end
        if length<=0:
            continue
        if start<pc:
            stop=min(end, pc)
            if stop>start:
                vals=ann(Q, mw, stop-start, casing_id, od, n, k)
                atotal+=vals[0]; ann_map[name]=ann_map.get(name,0.0)+vals[0]
                arows.append([name, start, stop, stop-start, casing_id, od, "Casing", vals[1], vals[2], vals[4], vals[3], vals[0]])
        if end>pc:
            begin=max(start, pc)
            if end>begin:
                vals=ann(Q, mw, end-begin, oh, od, n, k)
                atotal+=vals[0]; ann_map[name]=ann_map.get(name,0.0)+vals[0]
                arows.append([name, begin, end, end-begin, oh, od, "Open Hole", vals[1], vals[2], vals[4], vals[3], vals[0]])
    return prows, component_totals, ptotal, tj_loss, fixed_bha_dp, arows, atotal, ann_map


def _contributor_pies(component_totals, ann_map):
    drill_labels=[]; drill_values=[]
    for name, value in component_totals.items():
        if value>1e-9:
            drill_labels.append(name); drill_values.append(value)
    if not drill_labels:
        drill_labels, drill_values=["String"], [0.0]
    ann_labels=[name for name, value in ann_map.items() if value>1e-9]
    ann_values=[ann_map[name] for name in ann_labels]
    if not ann_labels:
        ann_labels, ann_values=["Annulus"], [0.0]
    return drill_labels, drill_values, ann_labels, ann_values


def _pressure_summary_frame(surface, motor, fixed_bha_dp, string_total, bit_dp, annulus_total, complex_bha):
    total=surface+motor+fixed_bha_dp+string_total+bit_dp+annulus_total
    if complex_bha:
        rows=[
            ["Surface Line", surface],
            ["Mud Motor", motor],
            ["BHA Fixed Pressure Drop", fixed_bha_dp],
            ["String (BHA components)", string_total],
            ["Bit", bit_dp],
            ["Annulus (BHA components)", annulus_total],
            ["Total Pressure Loss", total],
        ]
    else:
        rows=[
            ["Surface Line", surface],
            ["Mud Motor", motor],
            ["String (DP + HWDP + DC)", string_total],
            ["Bit", bit_dp],
            ["Annulus (DP + HWDP + DC)", annulus_total],
            ["Total Pressure Loss", total],
        ]
    pressure_df=pd.DataFrame(rows, columns=["Section","Delta P (psi)"])
    pressure_df["% of Total"]=pressure_df["Delta P (psi)"]/total*100 if total else 0.0
    return pressure_df, total


def pressure_curve_bha(flow_values, mw, n, k, components, pc, casing, oh, tfa, surface, motor):
    """Total pressure loss versus flow for an arbitrary surface-to-bit component list."""
    rows=[]
    casing_id=casing["id"] if isinstance(casing, dict) else casing
    for q in flow_values:
        _, _, ptotal, _, fixed_bha_dp, _, atotal, _=_string_annulus_losses(q, mw, n, k, components, pc, casing_id, oh)
        bdp=bit(q, mw, tfa)[0]
        rows.append([q, surface+motor+fixed_bha_dp+ptotal+bdp+atotal])
    return pd.DataFrame(rows, columns=["Flow Rate (gpm)","Pressure Loss (psi)"])


def build_dynamic_hc_segments_bha(bit_depth, pc, td, components, casing_id, oh, inc_fn):
    """Cuttings-path segments for a moving arbitrary BHA, with the same 30 m stations as the simple string."""
    bit_depth=min(float(bit_depth), float(td))
    if bit_depth<=0:
        return []
    ranges=bha_ranges_at_bit_depth(bit_depth, components)
    boundaries={0.0, bit_depth}
    if 0.0<pc<bit_depth:
        boundaries.add(float(pc))
    for comp in ranges:
        if 0.0<comp["start"]<bit_depth:
            boundaries.add(float(comp["start"]))
        if 0.0<comp["end"]<bit_depth:
            boundaries.add(float(comp["end"]))
    x=30.0
    while x<bit_depth-1e-9:
        boundaries.add(x)
        x+=30.0
    ordered=sorted(boundaries)
    rows=[]
    for start, end in zip(ordered[:-1], ordered[1:]):
        if end-start<=1e-9:
            continue
        mid=0.5*(start+end)
        section="Casing" if mid<pc else "Open Hole"
        hole=casing_id if section=="Casing" else oh
        name, pod=component_at_md(mid, bit_depth, components)
        rows.append({
            "From MD (m)":start,
            "To MD (m)":end,
            "Mid MD (m)":mid,
            "Section":section,
            "Drillstring Component":name,
            "Hole Size (in)":hole,
            "Pipe OD (in)":pod,
            "Inclination (deg)":float(inc_fn(mid)),
        })
    return rows


def pressure_curve(flow_values,params):
    mw,n,k,dp_len,dp_id,dp_tj_id,avg_joint_length,hwdp_len,hwdp_id,hwdp_tj_id,dc_len,dc_id,pc,casing,oh,dp_od,hwdp_od,dc_od,tfa,surface,motor=params; rows=[]
    for q in flow_values:
        ds=0
        if dp_len: ds+=pipe(q,mw,dp_len,dp_id,n,k)[0] + tool_joint_loss(q,mw,dp_id,dp_tj_id,n,k,avg_joint_length,dp_len)[0]
        if hwdp_len: ds+=pipe(q,mw,hwdp_len,hwdp_id,n,k)[0] + tool_joint_loss(q,mw,hwdp_id,hwdp_tj_id,n,k,avg_joint_length,hwdp_len)[0]
        if dc_len: ds+=pipe(q,mw,dc_len,dc_id,n,k)[0]
        ann_total=0; depth=0
        for name,L,OD in [("Drill Pipe",dp_len,dp_od),("HWDP",hwdp_len,hwdp_od),("Drill Collar",dc_len,dc_od)]:
            s,e=depth,depth+L; depth=e
            if s<pc:
                b=min(e,pc)
                if b>s: ann_total+=ann(q,mw,b-s,casing["id"],OD,n,k)[0]
            if e>pc:
                a=max(s,pc)
                if e>a: ann_total+=ann(q,mw,e-a,oh,OD,n,k)[0]
        bp=bit(q,mw,tfa)[0]; rows.append([q,surface+motor+ds+bp+ann_total])
    return pd.DataFrame(rows,columns=["Flow Rate (gpm)","Pressure Loss (psi)"])


def local_inclination(md, kop, eob, final_inc):
    """J-type local inclination at measured depth."""
    if md <= kop or eob <= kop:
        return 0.0 if md <= kop else float(final_inc)
    if md < eob:
        return float(final_inc) * (md - kop) / (eob - kop)
    return float(final_inc)


def dynamic_string_ranges(bit_depth, dp_len, hwdp_len, dc_len):
    """Return the actual string component ranges from surface to the current bit.

    The BHA moves with bit depth.  The returned ranges are MD intervals occupied
    by DP/HWDP/DC for this particular bit depth.
    """
    bit_depth = float(bit_depth)
    dc_top = max(0.0, bit_depth - dc_len)
    hwdp_top = max(0.0, dc_top - hwdp_len)
    return [
        ("Drill Pipe", 0.0, hwdp_top),
        ("HWDP", hwdp_top, dc_top),
        ("Drill Collar", dc_top, bit_depth),
    ]


def dynamic_component_at(md, bit_depth, dp_len, hwdp_len, dc_len, dp_od, hwdp_od, dc_od):
    """Return the drillstring component/OD occupying MD for a given bit depth."""
    for name, start, end in dynamic_string_ranges(bit_depth, dp_len, hwdp_len, dc_len):
        if start <= md < end or (abs(md - end) < 1e-9 and end >= bit_depth):
            od = {"Drill Pipe": dp_od, "HWDP": hwdp_od, "Drill Collar": dc_od}[name]
            return name, od
    # Exact bit-depth endpoint: use the component immediately above the bit.
    ranges = dynamic_string_ranges(bit_depth, dp_len, hwdp_len, dc_len)
    for name, start, end in reversed(ranges):
        if end > start and md <= end + 1e-9:
            od = {"Drill Pipe": dp_od, "HWDP": hwdp_od, "Drill Collar": dc_od}[name]
            return name, od
    return "Drill Collar", dc_od


def build_dynamic_hc_segments(bit_depth, pc, kop, eob, inc, td, dp_len, hwdp_len, dc_len,
                              casing_id, oh, dp_od, hwdp_od, dc_od, inc_fn=None, bha_resolved=None):
    """Split the complete cuttings path (surface -> bit) at all geometry changes.

    inc_fn and bha_resolved are optional. When both are omitted the J-type
    inclination and the DP/HWDP/DC string are unchanged.
    """
    if bha_resolved is not None:
        fn=inc_fn if inc_fn is not None else (lambda md: local_inclination(md, kop, eob, inc))
        return build_dynamic_hc_segments_bha(bit_depth, pc, td, bha_resolved, casing_id, oh, fn)
    bit_depth = min(float(bit_depth), float(td))
    if bit_depth <= 0:
        return []
    ranges = dynamic_string_ranges(bit_depth, dp_len, hwdp_len, dc_len)
    boundaries = {0.0, bit_depth}
    if 0.0 < pc < bit_depth:
        boundaries.add(float(pc))
    for _, start, end in ranges:
        if 0.0 < start < bit_depth:
            boundaries.add(float(start))
        if 0.0 < end < bit_depth:
            boundaries.add(float(end))
    # Preserve the existing 30 m calculation resolution.
    x = 30.0
    while x < bit_depth - 1e-9:
        boundaries.add(x)
        x += 30.0
    b = sorted(boundaries)
    rows = []
    for a, z in zip(b[:-1], b[1:]):
        if z - a <= 1e-9:
            continue
        mid = 0.5 * (a + z)
        section = "Casing" if mid < pc else "Open Hole"
        hole = casing_id if section == "Casing" else oh
        comp, pod = dynamic_component_at(mid, bit_depth, dp_len, hwdp_len, dc_len, dp_od, hwdp_od, dc_od)
        inc_mid = local_inclination(mid, kop, eob, inc) if inc_fn is None else float(inc_fn(mid))
        rows.append({
            "From MD (m)": a,
            "To MD (m)": z,
            "Mid MD (m)": mid,
            "Section": section,
            "Drillstring Component": comp,
            "Hole Size (in)": hole,
            "Pipe OD (in)": pod,
            "Inclination (deg)": inc_mid,
        })
    return rows


def segment_min_flow(mw, hole, pod, n, k, rop, cutting_size, cutting_sg, inclination_deg):
    """Minimum Q for one active wellbore segment."""
    def acceptable(q):
        va, vslip, vt, tr, cc, rep, inc_factor = hole_cleaning_interval(
            q, mw, hole, pod, n, k, rop, cutting_size, cutting_sg, inclination_deg
        )
        return va >= 100.0 and vt > 0.0 and cc <= 5.0

    if hole <= pod:
        return float("nan"), "Invalid annular geometry"
    q_av = 100.0 * (hole**2 - pod**2) / 24.5
    if not math.isfinite(q_av):
        return float("nan"), "No feasible flowrate"
    lo = max(1.0, q_av)
    hi = max(lo * 1.25, lo + 50.0)
    if not acceptable(hi):
        for _ in range(30):
            hi *= 1.5
            if hi > 20000:
                return float("nan"), "No feasible flowrate"
            if acceptable(hi):
                break
        else:
            return float("nan"), "No feasible flowrate"
    for _ in range(30):
        mq = 0.5 * (lo + hi)
        if acceptable(mq):
            hi = mq
        else:
            lo = mq
    q = hi
    va, vslip, vt, tr, cc, rep, inc_factor = hole_cleaning_interval(
        q * 1.000001, mw, hole, pod, n, k, rop, cutting_size, cutting_sg, inclination_deg
    )
    margins = {
        "Cutting Concentration": 5.0 - cc,
        "Transport Velocity": vt,
        "Annular Velocity": va - 100.0,
    }
    return q, min(margins, key=margins.get)


def segment_max_rop(Q, mw, hole, pod, n, k, cutting_size, cutting_sg, inclination_deg):
    """Maximum ROP for one active segment at the selected flowrate."""
    lim = hole_cleaning_limits(Q, mw, hole, pod, n, k, cutting_size, cutting_sg, inclination_deg)
    if lim["vtransport"] <= 0 or lim["va"] < 100.0 or not math.isfinite(lim["rop_max"]):
        return float("nan"), lim["criterion"]
    return lim["rop_max"], lim["criterion"]


def calculate(p):
    td=p["td"]; pc=p["pc"]; kop=p["kop"]; eob=p["eob"]; inc=p["inc"]
    casing=p["casing"]; oh=p["oh"]
    dc_len=p["dc_len"]; dc_id=p["dc_id"]; dc_od=p["dc_od"]
    hwdp_len=p["hwdp_len"]; hwdp_id=p["hwdp_id"]; hwdp_od=p["hwdp_od"]; hwdp_tj_id=p["hwdp_tj_id"]
    dp_id=p["dp_id"]; dp_od=p["dp_od"]; dp_tj_id=p["dp_tj_id"]; avg_joint_length=p["avg_joint_length"]
    mw=p["mw"]; r600=p["r600"]; r300=p["r300"]; Q=p["Q"]; tfa=p["tfa"]
    surface=p["surface"]; motor=p["motor"]; rop=p["rop"]; cutting_size=p["cutting_size"]; cutting_sg=p["cutting_sg"]
    survey_df=p.get("survey_df"); bha_resolved=p.get("bha_components"); bha_components=bha_resolved
    geom_mode=p.get("geom_mode", "survey" if survey_df is not None else "jtype")
    bha_mode=p.get("bha_mode", "complex" if bha_resolved else "simple")
    n,k=pl(r600,r300); pv=r600-r300; yp=2*r300-r600
    inc_fn=None
    if survey_df is not None:
        traj=min_curvature_trajectory(survey_df)
        tvd_td=float(traj["TVD (m)"].iloc[-1])
        _mds,_incs,_azis=_survey_arrays(survey_df)
        def inc_fn(md, mds=_mds, incs=_incs, azis=_azis):
            return survey_inclination_arrays(mds, incs, azis, md)
        inc=float(max(_incs))
        vs_azimuth_deg=float(traj.attrs.get("vs_azimuth_deg", 0.0))
    else:
        traj=trajectory(td,kop,eob,inc)
        tvd_td=float(traj["TVD (m)"].iloc[-1])
        vs_azimuth_deg=None
    if bha_resolved is None:
        dp_len=max(td-dc_len-hwdp_len,0)
        fixed_bha_dp=0.0
        bha_table=None
        prows=[]; ptotal=0
        component_totals={"Drill Pipe":0.0,"HWDP":0.0,"Drill Collar":0.0}
        component_tj={"Drill Pipe":None,"HWDP":None}
        components=[("Drill Pipe",dp_len,dp_id,dp_tj_id,True),("HWDP",hwdp_len,hwdp_id,hwdp_tj_id,True),("Drill Collar",dc_len,dc_id,None,False)]
        for name,L,ID,TJID,has_tj in components:
            if L:
                vals=pipe(Q,mw,L,ID,n,k)
                tj=tool_joint_loss(Q,mw,ID,TJID,n,k,avg_joint_length,L) if has_tj else None
                component_totals[name]=vals[0]+(tj[0] if tj else 0.0)
                component_tj[name]=tj
                ptotal+=component_totals[name]
                prows.append([f"{name} Body",L,ID,vals[1],vals[2],vals[4],vals[3],vals[0]])
                if tj:
                    prows.append([f"{name} Internal Tool Joint (ITJ)",tj[4],TJID,tj[1],tj[2],tj[6],tj[3],tj[0]])
        arows=[]; atotal=0; depth=0
        for name,L,OD in [("Drill Pipe",dp_len,dp_od),("HWDP",hwdp_len,hwdp_od),("Drill Collar",dc_len,dc_od)]:
            s,e=depth,depth+L; depth=e
            if s<pc:
                b=min(e,pc)
                if b>s:
                    vals=ann(Q,mw,b-s,casing["id"],OD,n,k); atotal+=vals[0]; arows.append([name,s,b,b-s,casing["id"],OD,"Casing",vals[1],vals[2],vals[4],vals[3],vals[0]])
            if e>pc:
                a=max(s,pc)
                if e>a:
                    vals=ann(Q,mw,e-a,oh,OD,n,k); atotal+=vals[0]; arows.append([name,a,e,e-a,oh,OD,"Open Hole",vals[1],vals[2],vals[4],vals[3],vals[0]])
        bdp,_=bit(Q,mw,tfa); equipment=surface+motor; string_total=ptotal+bdp; total=equipment+string_total+atotal
        tj_loss=sum((component_tj[name][0] for name in component_tj if component_tj[name]),0.0)
        # Pressure-loss summary with Bit separated from drillstring body.
        string_body_total=ptotal
        pressure_df=pd.DataFrame([["Surface Line",surface],["Mud Motor",motor],["String (DP + HWDP + DC)",string_body_total],["Bit",bdp],["Annulus (DP + HWDP + DC)",atotal],["Total Pressure Loss",total]],columns=["Section","Delta P (psi)"]); pressure_df["% of Total"]=pressure_df["Delta P (psi)"]/total*100
        # Match WellPlan Page 7 contributor grouping: string by BHA component, annulus by BHA component.
        drill_labels=["Drill Pipe","HWDP","Drill Collar"]
        drill_values=[component_totals["Drill Pipe"],component_totals["HWDP"],component_totals["Drill Collar"]]
        ann_map={comp:0. for comp in ["Drill Pipe","HWDP","Drill Collar"]}
        for rr in arows: ann_map[rr[0]]+=rr[11]
        ann_labels=[x for x,v in ann_map.items() if v>0]; ann_values=[ann_map[x] for x in ann_labels]
    else:
        legacy=_legacy_bha_dimensions(bha_resolved, td)
        dp_len=legacy["dp_len"]; hwdp_len=legacy["hwdp_len"]; dc_len=legacy["dc_len"]
        dp_id=legacy["dp_id"]; dp_od=legacy["dp_od"]; dp_tj_id=legacy["dp_tj_id"]
        hwdp_id=legacy["hwdp_id"]; hwdp_od=legacy["hwdp_od"]; hwdp_tj_id=legacy["hwdp_tj_id"]
        dc_id=legacy["dc_id"]; dc_od=legacy["dc_od"]; avg_joint_length=legacy["avg_joint_length"]
        bha_table=bha_preview_frame(bha_resolved)
        prows, component_totals, ptotal, tj_loss, fixed_bha_dp, arows, atotal, ann_map=_string_annulus_losses(
            Q, mw, n, k, bha_resolved, pc, casing["id"], oh)
        bdp,_=bit(Q,mw,tfa)
        string_body_total=ptotal
        pressure_df, total=_pressure_summary_frame(surface, motor, fixed_bha_dp, ptotal, bdp, atotal, True)
        equipment=surface+motor+fixed_bha_dp
        string_total=ptotal+bdp
        drill_labels, drill_values, ann_labels, ann_values=_contributor_pies(component_totals, ann_map)
        component_tj=None
    # ------------------------------------------------------------------
    # Hole cleaning: two complementary views
    #   1) Local 30 m interval at each bit depth (for HC diagnostics).
    #   2) Wellbore minimum circulating requirement: at every bit depth,
    #      calculate ALL active casing/open-hole segments with the actual,
    #      dynamically positioned DP/HWDP/DC and take the governing Qmin.
    # ------------------------------------------------------------------
    def interval_geom(mid, bit_depth=None):
        """Geometry for a local bit-depth interval.

        When bit_depth is supplied, string component position follows the
        moving BHA.  This is intentionally different from the static TD
        string arrangement used for pressure-loss calculations.
        """
        bd = float(bit_depth if bit_depth is not None else mid)
        section = "Casing" if mid < pc else "Open Hole"
        hole = casing["id"] if section == "Casing" else oh
        if bha_resolved is None:
            comp, pod = dynamic_component_at(mid, bd, dp_len, hwdp_len, dc_len, dp_od, hwdp_od, dc_od)
        else:
            comp, pod = component_at_md(mid, bd, bha_resolved)
        inc_mid = local_inclination(mid, kop, eob, inc) if inc_fn is None else float(inc_fn(mid))
        return section, comp, hole, pod, inc_mid

    hc=[]
    stations=list(range(30,int(math.floor(td/30))*30+1,30))
    if not stations or stations[-1]<td:
        stations.append(float(td))
    for md in stations:
        top=max(0.,md-30); mid=(top+md)/2
        sec,comp,hole,pod,inc_mid=interval_geom(mid, md)
        try:
            vals=hole_cleaning_interval(Q,mw,hole,pod,n,k,rop,cutting_size,cutting_sg,inc_mid)
            hc.append([md,mid,inc_mid,sec,comp,hole,pod,*vals])
        except Exception:
            hc.append([md,mid,inc_mid,sec,comp,hole,pod,*([float('nan')]*7)])
    hc_df=pd.DataFrame(hc,columns=["MD (m)","Mid MD (m)","Inclination (deg)","Section","Drillstring Component","Hole Size (in)","Pipe OD (in)","Annular Velocity (ft/min)","Cutting Slip Velocity (ft/min)","Cutting Transport Velocity (ft/min)","Transport Ratio","Cutting Concentration (%)","Particle Re","Inclination Factor"])

    # Dynamic wellbore calculation.  For each bit depth the cuttings path is
    # surface -> bit and every active segment is checked.  Casing is included
    # exactly like open hole; the governing requirement is the maximum Qmin.
    dynamic_segments_by_depth={
        float(bit_depth): build_dynamic_hc_segments(
            bit_depth, pc, kop, eob, inc, td, dp_len, hwdp_len, dc_len,
            casing["id"], oh, dp_od, hwdp_od, dc_od, inc_fn=inc_fn, bha_resolved=bha_resolved
        )
        for bit_depth in stations
    }
    wb_rows=[]
    wb_segment_rows=[]
    for bit_depth in stations:
        segments=dynamic_segments_by_depth[float(bit_depth)]
        segment_results=[]
        for seg in segments:
            try:
                mq, crit=segment_min_flow(
                    mw, seg["Hole Size (in)"], seg["Pipe OD (in)"], n, k,
                    rop, cutting_size, cutting_sg, seg["Inclination (deg)"]
                )
                if math.isfinite(mq):
                    va,vslip,vt,tr,cc,rep,inc_factor=hole_cleaning_interval(
                        mq*1.000001, mw, seg["Hole Size (in)"], seg["Pipe OD (in)"],
                        n, k, rop, cutting_size, cutting_sg, seg["Inclination (deg)"]
                    )
                else:
                    va=vslip=vt=tr=cc=rep=inc_factor=float("nan")
            except Exception:
                mq=va=vslip=vt=tr=cc=rep=inc_factor=float("nan")
                crit="No feasible flowrate"
            item=dict(seg)
            item.update({"Minimum Flowrate (gpm)":mq,"Limiting Criterion":crit,
                         "Annular Velocity (ft/min)":va,"Cutting Slip Velocity (ft/min)":vslip,
                         "Cutting Transport Velocity (ft/min)":vt,"Transport Ratio":tr,
                         "Cutting Concentration (%)":cc,"Particle Re":rep,"Inclination Factor":inc_factor})
            segment_results.append(item)
            wb_segment_rows.append([bit_depth,item])

        finite=[x for x in segment_results if math.isfinite(x["Minimum Flowrate (gpm)"])]
        if finite:
            governing=max(finite,key=lambda x:x["Minimum Flowrate (gpm)"])
            well_q=governing["Minimum Flowrate (gpm)"]
            well_crit=governing["Limiting Criterion"]
            wb_rows.append([
                bit_depth, well_q, well_crit, governing["Section"], governing["Drillstring Component"],
                governing["From MD (m)"], governing["To MD (m)"], governing["Hole Size (in)"],
                governing["Pipe OD (in)"], governing["Inclination (deg)"],
            ])
        else:
            wb_rows.append([bit_depth,float("nan"),"No feasible flowrate","—","—",float("nan"),float("nan"),float("nan"),float("nan"),float("nan")])

    wellbore_minflow_df=pd.DataFrame(wb_rows,columns=[
        "Bit Depth (m)","Minimum Flowrate (gpm)","Limiting Criterion","Governing Section",
        "Governing Drillstring Component","Governing From MD (m)","Governing To MD (m)",
        "Hole Size (in)","Pipe OD (in)","Inclination (deg)"
    ])
    wellbore_segment_df=pd.DataFrame([x[1] | {"Bit Depth (m)":x[0]} for x in wb_segment_rows])

    # Convenience wrappers for the local 30 m bit-depth calculation.
    def hc_at(q,mid,rv,bit_depth=None):
        sec,comp,hole,pod,inc_mid=interval_geom(mid, bit_depth if bit_depth is not None else mid)
        return hole_cleaning_interval(q,mw,hole,pod,n,k,rv,cutting_size,cutting_sg,inc_mid)

    def hc_limits_at(q,mid,bit_depth=None):
        sec,comp,hole,pod,inc_mid=interval_geom(mid, bit_depth if bit_depth is not None else mid)
        return hole_cleaning_limits(q,mw,hole,pod,n,k,cutting_size,cutting_sg,inc_mid)

    # Minimum flowrate sensitivity uses the same complete-wellbore moving-string
    # logic.  This makes each plotted depth answer: "at this bit depth, what Q
    # is required through the entire active cuttings path?"
    def dynamic_minq(bit_depth, rv):
        segments=dynamic_segments_by_depth[float(bit_depth)]
        results=[]
        for seg in segments:
            mq,crit=segment_min_flow(
                mw, seg["Hole Size (in)"], seg["Pipe OD (in)"], n, k,
                rv, cutting_size, cutting_sg, seg["Inclination (deg)"]
            )
            if crit == "Invalid annular geometry":
                return float("nan"),crit,seg
            if math.isfinite(mq):
                results.append((mq,crit,seg))
        if not results:
            return float("nan"),"No feasible flowrate",None
        mq,crit,seg=max(results,key=lambda x:x[0])
        return mq,crit,seg

    minflow_rows=[]
    for bit_depth in stations:
        mq,crit,seg=dynamic_minq(bit_depth,rop)
        if seg is None:
            minflow_rows.append([bit_depth,mq,crit,"—","—",float("nan"),float("nan")])
        else:
            minflow_rows.append([
                bit_depth,mq,crit,seg["Section"],seg["Drillstring Component"],
                seg["From MD (m)"],seg["To MD (m)"]
            ])
    minflow=pd.DataFrame(minflow_rows,columns=[
        "Depth (m)","Minimum Flowrate (gpm)","Limiting Criterion","Governing Section",
        "Governing Drillstring Component","Governing From MD (m)","Governing To MD (m)"
    ])

    rop_sensitivity=[rop+i for i in [0,10,20,30,40,50]]
    minflow_sens_rows=[]
    for bit_depth in stations:
        row=[bit_depth]
        for rv in rop_sensitivity:
            row.append(dynamic_minq(bit_depth,rv)[0])
        minflow_sens_rows.append(row)
    minflow_sens_columns=["Depth (m)"]+[f"{rv:.0f} m/hr" + (" - current ROP" if abs(rv-rop)<1e-9 else "") for rv in rop_sensitivity]
    minflow_sens_df=pd.DataFrame(minflow_sens_rows,columns=minflow_sens_columns)

    # Maximum allowable ROP is also evaluated through the complete active
    # wellbore path, so the most restrictive upstream segment governs.
    rop_limits=[]
    for bit_depth in stations:
        segments=dynamic_segments_by_depth[float(bit_depth)]
        seg_limits=[]
        feasible=True
        for seg in segments:
            lim=hole_cleaning_limits(Q,mw,seg["Hole Size (in)"],seg["Pipe OD (in)"],n,k,cutting_size,cutting_sg,seg["Inclination (deg)"])
            if lim["vtransport"]<=0 or lim["va"]<100 or not math.isfinite(lim["rop_max"]):
                feasible=False
            else:
                seg_limits.append((lim["rop_max"],lim,seg))
        if feasible and seg_limits:
            rr,lim,seg=min(seg_limits,key=lambda x:x[0])
            rop_limits.append([bit_depth,seg["Mid MD (m)"],lim["va"],lim["vslip"],lim["vtransport"],rr,lim["criterion"],seg["Section"],seg["Drillstring Component"],seg["From MD (m)"],seg["To MD (m)"]])
        else:
            rop_limits.append([bit_depth,float("nan"),float("nan"),float("nan"),float("nan"),float("nan"),"Transport Velocity / Annular Velocity","—","—",float("nan"),float("nan")])
    rop_limit_df=pd.DataFrame(rop_limits,columns=["Depth (m)","Governing Mid MD (m)","Annular Velocity (ft/min)","Slip Velocity (ft/min)","Transport Velocity (ft/min)","Maximum ROP (m/hr)","Limiting Criterion","Governing Section","Governing Drillstring Component","Governing From MD (m)","Governing To MD (m)"])

    # Maximum allowable ROP versus depth at five flowrates centered on the input flowrate.
    rop_flow_points=[max(1.0,Q-100.0),max(1.0,Q-50.0),Q,Q+50.0,Q+100.0]
    rop_flow_points=list(dict.fromkeys(rop_flow_points))
    rop_depth_rows=[]
    for bit_depth in stations:
        row=[bit_depth]
        for fq in rop_flow_points:
            segments=build_dynamic_hc_segments(
                bit_depth, pc, kop, eob, inc, td, dp_len, hwdp_len, dc_len,
                casing["id"], oh, dp_od, hwdp_od, dc_od, inc_fn=inc_fn, bha_resolved=bha_resolved
            )
            seg_limits=[]; feasible=True
            for seg in segments:
                lim=hole_cleaning_limits(fq,mw,seg["Hole Size (in)"],seg["Pipe OD (in)"],n,k,cutting_size,cutting_sg,seg["Inclination (deg)"])
                if lim["vtransport"]<=0 or lim["va"]<100 or not math.isfinite(lim["rop_max"]):
                    feasible=False; break
                seg_limits.append(lim["rop_max"])
            row.append(min(seg_limits) if feasible and seg_limits else float("nan"))
        rop_depth_rows.append(row)
    rop_depth_columns=["Depth (m)"]+[f"{fq:.0f} gpm" + (" - current input" if abs(fq-Q)<1e-9 else "") for fq in rop_flow_points]
    rop_depth_df=pd.DataFrame(rop_depth_rows,columns=rop_depth_columns)

    # The flow-rate / ROP operating envelope is intentionally not generated in
    # the current tool UI.  Keep an empty dataframe for backward compatibility
    # with older report/session code.
    envelope_df=pd.DataFrame(columns=["Flow Rate (gpm)","Maximum Allowable ROP (m/hr)","Hydraulically Feasible"])

    finite_cc=hc_df["Cutting Concentration (%)"].dropna(); finite_ct=hc_df["Cutting Transport Velocity (ft/min)"].dropna()
    worst_cc=float(finite_cc.max()) if len(finite_cc) else float('nan'); worst_cc_md=float(hc_df.loc[hc_df["Cutting Concentration (%)"].idxmax(),"MD (m)"]) if len(finite_cc) else None
    worst_ct=float(finite_ct.min()) if len(finite_ct) else float('nan'); worst_ct_md=float(hc_df.loc[hc_df["Cutting Transport Velocity (ft/min)"].idxmin(),"MD (m)"]) if len(finite_ct) else None
    finite_rop=rop_limit_df["Maximum ROP (m/hr)"].dropna(); max_allowable_rop=float(finite_rop.min()) if len(finite_rop) else float('nan'); max_allowable_rop_md=float(rop_limit_df.loc[rop_limit_df["Maximum ROP (m/hr)"].idxmin(),"Depth (m)"]) if len(finite_rop) else None
    limiting_criterion="Cutting Concentration" if len(finite_rop) and math.isfinite(max_allowable_rop) else "Transport Velocity / Annular Velocity"
    bit_hp=bdp*Q/1714
    bit_power=100*bdp/total if total else 0
    nozzle_v=.3208*Q/tfa if tfa>0 else 0.0
    hole_area=math.pi/4*oh**2
    hsi=bit_hp/hole_area if hole_area>0 else 0.0
    impact=0.01823*0.95*Q*math.sqrt(max(mw*bdp,0.0))
    return locals()

def pie_fig(labels,values,title):
    import matplotlib.pyplot as plt
    # Same canvas size for the two WellPlan-style contributor charts.
    fig,ax=plt.subplots(figsize=(4.1,3.1))
    total=sum(values)
    def apct(pct):
        val=pct*total/100; return f"{pct:.0f}%\n({val:,.0f} psi)"
    ax.pie(values,labels=labels,autopct=apct,startangle=90,textprops={"fontsize":8},pctdistance=.67)
    ax.set_title(title,fontsize=10); fig.tight_layout(); return fig

def interactive_pressure(df,Q):
    import plotly.graph_objects as go
    fig=go.Figure()
    fig.add_trace(go.Scatter(x=df["Flow Rate (gpm)"],y=df["Pressure Loss (psi)"],mode="lines",name="Total Pressure Loss",hovertemplate="Flow: %{x:.0f} gpm<br>Pressure Loss: %{y:.1f} psi<extra></extra>"))
    exact=df.loc[(df["Flow Rate (gpm)"]-Q).abs().idxmin()]
    fig.add_trace(go.Scatter(x=[Q],y=[exact["Pressure Loss (psi)"]],mode="markers",name="Current Flowrate",hovertemplate="Current: %{x:.0f} gpm<br>ΔP: %{y:.1f} psi<extra></extra>"))
    fig.update_layout(height=360,margin=dict(l=45,r=20,t=45,b=45),xaxis_title="Flow Rate (gpm)",yaxis_title="Pressure Loss (psi)",hovermode="x unified")
    return fig

def interactive_minflow(df,pc):
    import plotly.graph_objects as go
    fig=go.Figure(); fig.add_trace(go.Scatter(x=df["Minimum Flowrate (gpm)"],y=df["Depth (m)"],mode="lines",name="Minimum Flowrate",hovertemplate="Min Flow: %{x:.0f} gpm<br>Depth: %{y:.0f} m<extra></extra>")); fig.add_hline(y=pc,line_dash="dash",annotation_text=f"Casing Point: {pc:,.0f} m"); fig.update_layout(height=360,margin=dict(l=45,r=20,t=45,b=45),xaxis_title="Minimum Flowrate (gpm)",yaxis_title="Depth (m)",yaxis=dict(autorange="reversed"),hovermode="x unified"); return fig

def interactive_rop_envelope(df):
    import plotly.graph_objects as go
    fig=go.Figure()
    v=df[df["Hydraulically Feasible"] & df["Maximum Allowable ROP (m/hr)"].notna()]
    if len(v):
        fig.add_trace(go.Scatter(x=v["Flow Rate (gpm)"],y=v["Maximum Allowable ROP (m/hr)"],mode="lines+markers",name="Max Allowable ROP",hovertemplate="Flow: %{x:.0f} gpm<br>Max ROP: %{y:.1f} m/hr<extra></extra>"))
    fig.add_hline(y=5, line_dash="dot", annotation_text="CC limit basis: 5%")
    fig.update_layout(height=360,margin=dict(l=45,r=20,t=45,b=45),xaxis_title="Flow Rate (gpm)",yaxis_title="Maximum Allowable ROP (m/hr)")
    return fig

def minflow_sensitivity_fig(df):
    import plotly.graph_objects as go
    fig=go.Figure()
    for col in df.columns[1:]:
        fig.add_trace(go.Scatter(x=df[col],y=df["Depth (m)"],mode="lines",name=col,hovertemplate=f"{col}<br>Minimum Flow: %{{x:.0f}} gpm<br>Depth: %{{y:.0f}} m<extra></extra>"))
    fig.update_layout(height=460,margin=dict(l=55,r=20,t=45,b=50),xaxis_title="Minimum Required Flowrate (gpm)",yaxis_title="Bit Depth (m)",yaxis=dict(autorange="reversed"),hovermode="y unified",legend_title="ROP Sensitivity")
    return fig

def matplotlib_minflow(df,pc):
    import matplotlib.pyplot as plt
    fig,ax=plt.subplots(figsize=(7,3)); v=df.dropna(); ax.plot(v.iloc[:,1],v.iloc[:,0],linewidth=2); ax.axhline(pc,linestyle="--",linewidth=1.2); ax.set_xlabel("Minimum Required Flowrate (gpm)"); ax.set_ylabel("Bit Depth (m)"); ax.set_title("Wellbore Minimum Circulating Flowrate vs Bit Depth"); ax.invert_yaxis(); ax.grid(True,alpha=.25); fig.tight_layout(); return fig

def matplotlib_rop(df):
    import matplotlib.pyplot as plt
    fig,ax=plt.subplots(figsize=(7,3)); v=df.dropna(); ax.plot(v.iloc[:,0],v.iloc[:,1],marker="o",linewidth=2); ax.set_xlabel("ROP (m/hr)"); ax.set_ylabel("Minimum Flowrate (gpm)"); ax.set_title("ROP vs Minimum Flowrate"); ax.grid(True,alpha=.25); fig.tight_layout(); return fig

def _report_plot_bytes(fig, dpi=150):
    import matplotlib.pyplot as plt
    bio=io.BytesIO(); fig.savefig(bio,format="png",dpi=dpi,bbox_inches="tight"); plt.close(fig); bio.seek(0); return bio

def report_rop_depth_matplotlib(df):
    import matplotlib.pyplot as plt
    fig,ax=plt.subplots(figsize=(7.2,4.0))
    for col in df.columns[1:]:
        ax.plot(df[col],df["Depth (m)"],linewidth=1.8,label=col)
    ax.set_xlabel("Maximum Allowable ROP (m/hr)"); ax.set_ylabel("Depth (m)")
    ax.set_title("Maximum Allowable ROP vs Depth — Flowrate Sensitivity")
    ax.invert_yaxis(); ax.grid(True,alpha=.25); ax.legend(fontsize=7,loc="best"); fig.tight_layout(); return fig

def report_minflow_rop_sensitivity_matplotlib(df):
    import matplotlib.pyplot as plt
    fig,ax=plt.subplots(figsize=(7.2,4.0))
    for col in df.columns[1:]:
        ax.plot(df[col],df["Depth (m)"],linewidth=1.8,label=col)
    ax.set_xlabel("Minimum Flowrate (gpm)"); ax.set_ylabel("Depth (m)")
    ax.set_title("Minimum Flowrate vs Depth — ROP Sensitivity")
    ax.invert_yaxis(); ax.grid(True,alpha=.25); ax.legend(fontsize=7,loc="best"); fig.tight_layout(); return fig

def make_pdf(r,meta,schematic,pressure_curve_df):
    from datetime import datetime
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle,PageBreak,Image as RLImage,KeepTogether,LongTable
    from reportlab.lib.enums import TA_CENTER,TA_LEFT
    from reportlab.pdfbase.pdfmetrics import stringWidth
    import matplotlib.pyplot as plt

    PAGE_W,PAGE_H=A4
    margin_x=16*mm
    buf=io.BytesIO()
    doc=SimpleDocTemplate(buf,pagesize=A4,rightMargin=margin_x,leftMargin=margin_x,topMargin=20*mm,bottomMargin=16*mm,title="Preliminary Drilling Hydraulic & Hole Cleaning Assessment",author=meta.get("prepared_by","Rigsis Drilling Team"))
    styles=getSampleStyleSheet()
    title=ParagraphStyle("ReportTitle",parent=styles["Title"],fontName="Helvetica-Bold",fontSize=18,leading=22,alignment=TA_CENTER,textColor=colors.black,spaceAfter=5*mm)
    cover_sub=ParagraphStyle("CoverSub",parent=styles["BodyText"],fontName="Helvetica",fontSize=11,leading=15,alignment=TA_CENTER,textColor=colors.HexColor("#555555"))
    h1=ParagraphStyle("H1",parent=styles["Heading1"],fontName="Helvetica-Bold",fontSize=15,leading=18,textColor=colors.HexColor("#202020"),spaceBefore=1*mm,spaceAfter=3*mm)
    h2=ParagraphStyle("H2",parent=styles["Heading2"],fontName="Helvetica-Bold",fontSize=10.5,leading=13,textColor=colors.HexColor("#222222"),spaceBefore=2*mm,spaceAfter=2*mm)
    body=ParagraphStyle("Body",parent=styles["BodyText"],fontName="Helvetica",fontSize=8.5,leading=12,textColor=colors.HexColor("#222222"),spaceAfter=2*mm)
    small=ParagraphStyle("Small",parent=body,fontSize=7,leading=9)
    tiny=ParagraphStyle("Tiny",parent=body,fontSize=8,leading=9.2)
    center=ParagraphStyle("Center",parent=body,alignment=TA_CENTER)
    table_head=ParagraphStyle("TableHead",parent=tiny,fontName="Helvetica-Bold",textColor=colors.white,leading=9.2)
    table_cell=ParagraphStyle("TableCell",parent=tiny,leading=9.2)

    logo_path=Path(__file__).parent/"assets"/"rigsis_logo.png"
    tool_icon_path=Path(__file__).parent/"assets"/"DrillingHydraulicsIcon_256.png"

    class NumberedCanvas(__import__("reportlab.pdfgen.canvas",fromlist=["Canvas"]).Canvas):
        def __init__(self,*args,**kwargs):
            super().__init__(*args,**kwargs)
            self._saved_page_states=[]
        def showPage(self):
            self._saved_page_states.append(dict(self.__dict__))
            self._startPage()
        def save(self):
            # Replay every saved page through ReportLab's normal showPage() path.
            # The previous implementation only called _startPage() while building
            # the original document, then called save() directly during replay.
            # That can produce a PDF with an invalid/empty page tree.
            total_pages=len(self._saved_page_states)
            for state in self._saved_page_states:
                self.__dict__.update(state)
                if self._pageNumber>1:
                    self.setFont("Helvetica-Bold",8)
                    self.setFillColor(colors.HexColor("#222222"))
                    self.drawString(margin_x,PAGE_H-11*mm,"Preliminary Drilling Hydraulic & Hole Cleaning Assessment")
                    if logo_path.exists():
                        self.drawImage(str(logo_path),PAGE_W-margin_x-18*mm,PAGE_H-15.0*mm,width=18*mm,height=10.8*mm,mask='auto',preserveAspectRatio=True,anchor='sw')
                    self.setStrokeColor(colors.HexColor("#bdbdbd")); self.setLineWidth(.5)
                    self.line(margin_x,PAGE_H-15*mm,PAGE_W-margin_x,PAGE_H-15*mm)
                self.setFont("Helvetica",7); self.setFillColor(colors.HexColor("#666666"))
                self.drawString(margin_x,7*mm,f"Report Date: {meta['report_date']}")
                self.drawCentredString(PAGE_W/2,7*mm,meta['project'])
                self.drawRightString(PAGE_W-margin_x,7*mm,f"Page {self._pageNumber} of {total_pages}")
                __import__("reportlab.pdfgen.canvas",fromlist=["Canvas"]).Canvas.showPage(self)
            __import__("reportlab.pdfgen.canvas",fromlist=["Canvas"]).Canvas.save(self)

    def P(x,style=body):
        return Paragraph(str(x),style)

    def fmt(v,nd=2):
        try: return f"{float(v):,.{nd}f}"
        except Exception: return str(v)

    def df_table(df, widths=None, font=5.7, header_bg="#2b2b2b", repeat=1, wrap=True, highlight_columns=None, highlight_bg="#d9d9d9"):
        cols=list(df.columns)
        if widths:
            max_width=PAGE_W-2*margin_x
            total_width=sum(widths)
            if total_width>max_width:
                scale=max_width/total_width
                widths=[w*scale for w in widths]
        data=[[Paragraph(str(c),table_head) for c in cols]]
        for row in df.itertuples(index=False,name=None):
            cells=[]
            for v in row:
                txt="" if pd.isna(v) else str(v)
                cells.append(Paragraph(txt,table_cell if wrap else tiny))
            data.append(cells)
        cls=LongTable if len(data)>25 else Table
        t=cls(data,colWidths=widths,repeatRows=repeat,hAlign="LEFT")
        cmds=[("BACKGROUND",(0,0),(-1,0),colors.HexColor(header_bg)),("GRID",(0,0),(-1,-1),.35,colors.HexColor("#b8b8b8")),("VALIGN",(0,0),(-1,-1),"MIDDLE"),("LEFTPADDING",(0,0),(-1,-1),2.2),("RIGHTPADDING",(0,0),(-1,-1),2.2),("TOPPADDING",(0,0),(-1,-1),2.2),("BOTTOMPADDING",(0,0),(-1,-1),2.2)]
        for i in range(1,len(data)):
            if i%2==0: cmds.append(("BACKGROUND",(0,i),(-1,i),colors.HexColor("#f6f6f6")))
        if highlight_columns:
            for col in highlight_columns:
                if col in cols:
                    j=cols.index(col)
                    cmds.append(("BACKGROUND",(j,1),(j,len(data)-1),colors.HexColor(highlight_bg)))
        t.setStyle(TableStyle(cmds)); return t

    def kv_table(rows):
        data=[[Paragraph("Parameter",table_head),Paragraph("Value",table_head)]]
        for k,v in rows: data.append([P(k,table_cell),P(v,table_cell)])
        t=Table(data,colWidths=[68*mm,104*mm],repeatRows=1)
        t.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#2b2b2b")),("GRID",(0,0),(-1,-1),.35,colors.HexColor("#b8b8b8")),("VALIGN",(0,0),(-1,-1),"MIDDLE"),("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,colors.HexColor("#f6f6f6")]),("FONTSIZE",(0,0),(-1,-1),7)])); return t

    story=[]
    # Cover page: retain the Rigsis logo at the previous report size, then place
    # the hydraulic icon below the report title.
    story += [Spacer(1,30*mm)]
    if logo_path.exists():
        story.append(RLImage(str(logo_path),width=55*mm,height=33*mm,hAlign="CENTER",kind="proportional"))
    else:
        story.append(Spacer(1,33*mm))
    story += [Spacer(1,16*mm),P("PRELIMINARY",title),P("DRILLING HYDRAULIC & HOLE CLEANING ASSESSMENT",title),Spacer(1,8*mm)]
    if tool_icon_path.exists():
        story.append(RLImage(str(tool_icon_path),width=33.6*mm,height=33.6*mm,hAlign="CENTER",kind="proportional"))
    else:
        story.append(Spacer(1,33.6*mm))
    story += [P(f"<b>Well:</b> {meta['well_name']}",cover_sub),P(f"<b>Project / Field:</b> {meta['project']}",cover_sub),P(f"<b>Location:</b> {meta['location']}",cover_sub),Spacer(1,34*mm),P(f"Prepared by: {meta['prepared_by']}",cover_sub),P(f"Report Date: {meta['report_date']}",cover_sub),P(f"Report No.: {meta['report_number']}    Revision: {meta['revision']}",cover_sub),PageBreak()]

    # 1. Report Summary
    story += [P("1. Report Summary",h1)]
    summary_rows=[
        ("Project / Field Name",meta['project']),("Client / Company",meta['client']),("Location",meta['location']),
        ("Prepared By",meta['prepared_by']),("Report Number",meta['report_number']),("Revision",meta['revision']),
        ("Assessment Type",meta['assessment_type']),("Report Date",meta['report_date']),("Well Name",meta['well_name']),
        ("Total Depth",f"{r['td']:,.0f} m"),("Previous Casing Depth",f"{r['pc']:,.0f} m"),
        ("Maximum Inclination" if r.get("geom_mode")=="survey" else "Final Inclination",f"{r.get('inc',0):,.1f}°"),("Flowrate",f"{r['Q']:,.0f} gpm"),("Total Pressure Loss",f"{r['pressure_df'].loc[r['pressure_df']['Section']=='Total Pressure Loss','Delta P (psi)'].iloc[0]:,.1f} psi"),("ROP",f"{r['rop']:,.1f} m/hr"),
        ("Maximum CC",f"{r['worst_cc']:,.2f} %"),("Minimum Transport Velocity",f"{r['worst_ct']:,.2f} ft/min"),
        ("Maximum Allowable ROP",f"{r['max_allowable_rop']:,.2f} m/hr"),("Minimum Flowrate",f"{r['minflow']['Minimum Flowrate (gpm)'].max():,.0f} gpm"),
        ("Limiting Criterion",r['limiting_criterion'])]
    if r.get("geom_mode")=="survey":
        summary_rows.insert(11, ("TVD at TD", f"{r.get('tvd_td', float('nan')):,.1f} m"))
    story.append(kv_table(summary_rows)); story.append(Spacer(1,4*mm))
    story.append(P("This report presents a preliminary hydraulic and hole-cleaning assessment based on the Power Law rheology model and the screening criteria implemented in the online tool. Results are intended for engineering screening and should be verified against detailed hydraulics software, field data, and applicable standards before operational use.",body))

    story += [P("1.1 Mud Data",h2),df_table(pd.DataFrame([[fmt(r['mw'],1),fmt(r['r600'],0),fmt(r['r300'],0),fmt(r['pv'],1),fmt(r['yp'],1),fmt(r['n'],3),fmt(r['k'],5)]],columns=["MW (ppg)","R600","R300","PV (cP)","YP (lb/100 ft²)","n","k"]),widths=[24*mm]*7,highlight_columns=["PV (cP)","YP (lb/100 ft²)","n","k"],highlight_bg="#d2d2d2")]
    story += [P("1.2 Hole Section",h2),df_table(pd.DataFrame([["Casing",f"0–{r['pc']:.0f} m",f"{r['pc']:.0f} m",f"ID {r['casing']['id']:.3f} in"],["Open Hole",f"{r['pc']:.0f}–{r['td']:.0f} m",f"{r['td']-r['pc']:.0f} m",f"{r['oh']:.3f} in"]],columns=["Section","Depth","Length","ID / Hole Diameter"]),widths=[30*mm,48*mm,35*mm,55*mm])]
    if r.get("bha_mode")=="complex" and r.get("bha_table") is not None:
        bha_show=r["bha_table"].copy()
        for col in bha_show.columns:
            if col!="Component":
                bha_show[col]=bha_show[col].apply(lambda v: "" if pd.isna(v) else (f"{float(v):.3f}" if "in" in col or "Length" in col else f"{float(v):.2f}"))
        story += [P("1.3 Drillstring Component",h2),df_table(bha_show),P("Components are listed from surface to bit. Tool-joint loss is calculated only when both Tool Joint ID and Average Joint Length are present. Fixed pressure drops are added to equipment loss and are not included in the pipe-friction total.",small)]
    else:
        dsrows=[["DP",fmt(r['dp_len'],0),f"0–{r['dp_len']:.0f}",fmt(r['dp_od'],3),fmt(r['dp_id'],3)],["HWDP",fmt(r['hwdp_len'],0),f"{r['dp_len']:.0f}–{r['dp_len']+r['hwdp_len']:.0f}",fmt(r['hwdp_od'],3),fmt(r['hwdp_id'],3)],["DC",fmt(r['dc_len'],0),f"{r['dp_len']+r['hwdp_len']:.0f}–{r['td']:.0f}",fmt(r['dc_od'],3),fmt(r['dc_id'],3)]]
        story += [P("1.3 Drillstring Component",h2),df_table(pd.DataFrame(dsrows,columns=["Type","Length (m)","Depth (m)","OD (in)","ID (in)"]),widths=[25*mm,30*mm,52*mm,30*mm,30*mm]),P(f"Tool Joint inputs: DP ITJ ID {r['dp_tj_id']:.3f} in | HWDP ITJ ID {r['hwdp_tj_id']:.3f} in | Average Joint Length {r['avg_joint_length']:.3f} m",small)]
    traj_show=r["traj"].round(2)
    if traj_show.shape[1]==9:
        traj_widths=[24*mm,20*mm,19*mm,19*mm,24*mm,25*mm,25*mm,25*mm,22*mm]
    else:
        avail=PAGE_W-2*margin_x
        traj_widths=[avail/traj_show.shape[1]]*traj_show.shape[1]
    story += [P("1.4 Well Trajectory Summary",h2),df_table(traj_show,widths=traj_widths)]
    if r.get("geom_mode")=="survey":
        story.append(P(f"Uploaded survey, minimum-curvature method. Vertical section uses the closure azimuth at TD ({r.get('vs_azimuth_deg', 0):.1f}°). TVD at TD is {r.get('tvd_td', float('nan')):,.1f} m.",small))
    story.append(PageBreak())

    # 2. Methodology before Well Schematic, as requested.
    story += [P("2. Hydraulic & Hole Cleaning Methodology",h1)]
    methodology=[
        ("Fluid rheology", "Power Law model is derived from the input R600 and R300 readings. PV and YP are reported for reference, while the hydraulic calculation uses the Power Law parameters n and k."),
        ("Drillstring pressure loss", "Pressure loss is calculated for DP, HWDP and DC body sections using the Power Law formulation. DP and HWDP internal tool-joint (ITJ) losses are added using the implemented minor-loss correlation. DC ITJ loss is not included."),
        ("Annulus pressure loss", "Annular pressure loss is calculated by section using the applicable hole diameter and drillstring OD, including the casing/open-hole transition."),
        ("Bit hydraulics", "Bit pressure loss is calculated from flowrate, mud density, TFA and an internal discharge coefficient of 0.95. Bit HP, power at bit, nozzle velocity, HSI and impact force are then derived."),
        ("Hole-cleaning screening", "At every bit depth, all active wellbore segments from the bit to surface are evaluated, including both casing and open hole. Each segment is checked against three independent screening limits: Cutting Concentration ≤ 5%, Transport Velocity > 0 ft/min, and Annular Velocity ≥ 100 ft/min."),
        ("Dynamic drillstring position", "The DP, HWDP and DC positions are recalculated for every bit depth. The actual string component occupying each casing/open-hole segment is therefore used in the local annular geometry; the string is not treated as a fixed surface-to-TD arrangement for hole-cleaning analysis."),
        ("Hole-cleaning calculation method", "Annular Velocity is calculated from the flowrate and local annular area using Va = 24.5Q/(Dh² − Dp²), with velocity in ft/min, Q in gpm, and diameters in inches. Cutting Concentration is calculated from the volumetric feed concentration Co and the net transport velocity: Co = [ROP(ft/hr)·Dh²/1471] / [ROP(ft/hr)·Dh²/1471 + Q], and CC = Co·Va/Vtransport. Transport Velocity is first calculated from the existing preliminary cutting-slip model as Vtransport,base = Va − Vslip,base. For non-vertical intervals, an internal empirical inclination factor F_inc is determined as a function of inclination and annular velocity. The adjusted transport velocity is Vtransport,inc = Vtransport,base × F_inc; effective slip is then back-calculated as Vslip,eff = Va − Vtransport,inc. The geometric annular velocity itself is not modified by inclination."),
        ("Wellbore minimum circulating flowrate", "For each bit depth, minimum flowrate is solved for every active segment. The wellbore requirement is the maximum of those segment requirements: Qmin,wellbore = max(Qmin,segment). The governing segment and criterion are retained in the detailed results."),
        ("Maximum allowable ROP", "At the selected flowrate, maximum allowable ROP is evaluated across the complete active wellbore path at each bit depth. The most restrictive segment governs the reported maximum allowable ROP."),
    ]
    for name,desc in methodology:
        story += [P(f"<b>{name}</b>",body),P(desc,body)]
    if r.get("geom_mode")=="survey":
        story += [P("<b>Uploaded well survey</b>",body),P("Measured depth, inclination, and azimuth come from the uploaded survey. The trajectory (TVD, north, east, dogleg severity, closure, and vertical section) is calculated with the minimum-curvature method. Local inclination for hole cleaning, including the inclination factor, is interpolated along each minimum-curvature arc instead of a J-type KOP/EOB build.",body)]
    if r.get("bha_mode")=="complex":
        story += [P("<b>Complex BHA</b>",body),P("Pipe and annular losses are calculated for each uploaded component on its measured-depth interval. Internal tool-joint loss is added only when that component has both a tool-joint ID and an average joint length. Fixed pressure drops are summed into a separate equipment line and are added to the Section 5 mud-motor loss; they are not double-counted inside the string friction total. For hole cleaning, the whole component stack moves upward from the bit as bit depth changes.",body)]
    story += [PageBreak()]

    # 3. Well schematic
    story += [P("3. Well Schematic",h1),P(f"{meta['well_name']} Well - Hole Section {r['oh']:.2f} in",ParagraphStyle("schemec",parent=center,fontSize=11,fontName="Helvetica-Bold"))]
    if r.get("geom_mode")=="survey":
        story.append(P(f"Survey trajectory | TD {r['td']:,.0f} m | Max inclination {r.get('inc',0):.1f}° | TVD {r.get('tvd_td', float('nan')):,.0f} m",center))
    if r.get("bha_mode")=="complex":
        story.append(P("Schematic boxes group drill pipe, HWDP, and the remaining bottomhole assembly. Component-by-component intervals are in Section 1.3.",small))
    story.append(Spacer(1,3*mm))
    sb=io.BytesIO(); schematic.save(sb,format="PNG"); sb.seek(0); story += [RLImage(sb,width=105*mm,height=147*mm,hAlign="CENTER"),PageBreak()]

    # 4. Hydraulic setup and assessment result
    story += [P("4. Hydraulic Setup Data",h1),P("4.1 Setup Parameters",h2)]
    story += [df_table(pd.DataFrame([[fmt(r['Q'],0),fmt(r['tfa'],3),fmt(r['rop'],1),fmt(r['cutting_size'],3),fmt(r['cutting_sg'],2)]],columns=["Flowrate (gpm)","Bit TFA (in²)","ROP (m/hr)","Cutting Size (in)","Cutting Density (SG)"]),widths=[31*mm,32*mm,31*mm,39*mm,45*mm]),P("Bit discharge coefficient (Cd): 0.95",small)]
    if r.get("bha_mode")=="complex":
        story += [P("4.2 Equipment Pressure Loss",h2),df_table(pd.DataFrame([[fmt(r['surface'],1),fmt(r['motor'],1),fmt(r.get('fixed_bha_dp',0),1)]],columns=["Surface Line (psi)","Mud Motor (psi)","BHA Fixed Pressure Drop (psi)"]),widths=[45*mm,45*mm,58*mm]),P("Section 5 mud-motor loss and BHA fixed pressure drops are added together. Put the motor loss in only one of those two places: if it is a fixed pressure drop on the BHA Mud Motor row, leave Section 5 at 0. Filling both counts both.",small),Spacer(1,4*mm)]
    else:
        story += [P("4.2 Equipment Pressure Loss",h2),df_table(pd.DataFrame([[fmt(r['surface'],1),fmt(r['motor'],1)]],columns=["Surface Line (psi)","Mud Motor (psi)"]),widths=[45*mm,45*mm]),Spacer(1,4*mm)]

    story += [P("5. Hydraulic & Hole Cleaning Assessment Results",h1),P("5.1 Pressure Loss Summary",h2)]
    # Keep bit separate from string in the summary.
    ps=r['pressure_df'].copy().rename(columns={"Delta P (psi)":"Pressure Loss (psi)"})
    story.append(df_table(ps.round(2),widths=[65*mm,42*mm,42*mm]))
    story += [P("5.2 String Pressure Loss Contributor",h2)]
    f=pie_fig(r['drill_labels'],r['drill_values'],"String Pressure Loss Contributor"); story.append(RLImage(_report_plot_bytes(f),width=82*mm,height=62*mm,hAlign="CENTER",kind="proportional"))
    story += [P("5.3 Annulus Pressure Loss Contributor",h2)]
    f=pie_fig(r['ann_labels'],r['ann_values'],"Annulus Pressure Loss Contributor"); story.append(RLImage(_report_plot_bytes(f),width=82*mm,height=62*mm,hAlign="CENTER",kind="proportional"))
    story += [PageBreak(),P("5.4 Flowrate vs Pressure Loss",h2)]
    f=interactive_pressure_matplotlib(pressure_curve_df,r['Q']); story.append(RLImage(_report_plot_bytes(f),width=170*mm,height=62*mm,hAlign="CENTER"))
    story += [P("5.5 Bit Summary",h2),df_table(pd.DataFrame([[fmt(r['bit_hp'],1),fmt(r['bit_power'],1),fmt(r['nozzle_v'],1),fmt(r['hsi'],2),fmt(r['impact'],1)]],columns=["Bit HP","% Power at Bit","Nozzle Velocity (ft/s)","HSI (hp/in²)","Impact Force (lbf)"]),widths=[32*mm,34*mm,38*mm,32*mm,38*mm]),P(f"Bit hydraulics: Cd = 0.95 | Hole area = {r['hole_area']:.2f} in².",small),Spacer(1,4*mm)]

    # 6. Hole Cleaning Summary, with both sensitivity charts used by the tool.
    story += [P("6. Hole Cleaning Summary",h1)]
    hc_summary_rows=[
        ("Maximum CC (%)",fmt(r['worst_cc'],2)),
        ("MD at Max CC (m)",fmt(r['worst_cc_md'],0)),
        ("Minimum Transport Velocity (ft/min)",fmt(r['worst_ct'],2)),
        ("MD at Min CTV (m)",fmt(r['worst_ct_md'],0)),
        ("Maximum Allowable ROP (m/hr)",fmt(r['max_allowable_rop'],2)),
        ("Minimum Flowrate (gpm)",fmt(r['minflow']['Minimum Flowrate (gpm)'].max(),0)),
        ("Limiting Criterion",r['limiting_criterion'])]
    story.append(kv_table(hc_summary_rows))
    story += [P("6.1 Maximum Allowable ROP vs Depth — Flowrate Sensitivity",h2)]
    f=report_rop_depth_matplotlib(r['rop_depth_df']); story.append(RLImage(_report_plot_bytes(f),width=170*mm,height=82*mm,hAlign="CENTER"))
    story += [PageBreak(),P("6.2 Minimum Flowrate vs Depth — ROP Sensitivity",h2)]
    f=report_minflow_rop_sensitivity_matplotlib(r['minflow_sens_df']); story.append(RLImage(_report_plot_bytes(f),width=170*mm,height=82*mm,hAlign="CENTER"))
    story += [P("Screening limits: Cutting Concentration ≤ 5% | Transport Velocity > 0 ft/min | Annular Velocity ≥ 100 ft/min",small),Spacer(1,4*mm)]

    # 7. Detailed Assessment Result — requested tables included.
    story += [PageBreak(),P("7. Attachment - Detailed Assessment Result",h1),P(f"7.1 Maximum Allowable ROP by Depth at {r['Q']:,.0f} gpm",h2)]
    rop_rep=r['rop_limit_df'][["Depth (m)","Maximum ROP (m/hr)","Limiting Criterion","Governing Section","Governing Drillstring Component","Governing From MD (m)","Governing To MD (m)"]].copy().round(2)
    story.append(df_table(rop_rep,widths=[18*mm,28*mm,30*mm,25*mm,34*mm,22*mm,22*mm]))
    story += [P("7.2 Wellbore Minimum Circulating Flowrate by Bit Depth",h2)]
    mf=r['minflow'][["Depth (m)","Minimum Flowrate (gpm)","Limiting Criterion","Governing Section","Governing Drillstring Component","Governing From MD (m)","Governing To MD (m)"]].copy().round(2)
    story.append(df_table(mf,widths=[18*mm,27*mm,29*mm,23*mm,30*mm,21*mm,21*mm]))
    if r.get("bha_mode")=="complex":
        story += [P("7.3 Drillstring Pressure Loss — Detailed (component body + tool joint)",h2),P(f"Total internal tool-joint loss {r['tj_loss']:.1f} psi. Tool-joint loss is included only for components with both Tool Joint ID and Average Joint Length. Fixed tool pressure drops total {r.get('fixed_bha_dp',0):.1f} psi and are reported in the pressure summary, not in this friction table.",small)]
    else:
        story += [P("7.3 Drillstring Pressure Loss — Detailed (DP/HWDP Body + ITJ + DC)",h2),P(f"ITJ inputs: DP ID {r['dp_tj_id']:.3f} in | HWDP ID {r['hwdp_tj_id']:.3f} in | Average Joint Length {r['avg_joint_length']:.3f} m | Total Internal ITJ Loss {r['tj_loss']:.1f} psi",small)]
    prows=pd.DataFrame(r['prows'],columns=["Component","Length / Connections","ID (in)","Velocity (ft/s)","Reynolds","Flow Regime / TJ K","Fanning f / Ktj","Pressure Loss (psi)"]).round(2)
    story.append(df_table(prows,widths=[24*mm,30*mm,20*mm,25*mm,25*mm,34*mm,26*mm,22*mm]))
    story += [P("7.4 Annulus Pressure Loss — Detailed",h2)]
    arows=pd.DataFrame(r['arows'],columns=["Component","MD From (m)","MD To (m)","Length (m)","Hole ID (in)","Pipe OD (in)","Section","Velocity (ft/s)","Reynolds","Flow Regime","Fanning f","Pressure Loss (psi)"]).round(2)
    story.append(df_table(arows,widths=[22*mm,18*mm,18*mm,18*mm,22*mm,20*mm,23*mm,24*mm,23*mm,24*mm,20*mm,20*mm]))
    story += [P("7.5 Hole Cleaning — 30 m Local Interval",h2)]
    local_hc=r['hc_df'].drop(columns=['Transport Ratio','Inclination Factor']).round(2)
    story.append(df_table(local_hc,widths=[17*mm,18*mm,20*mm,23*mm,26*mm,19*mm,18*mm,24*mm,25*mm,27*mm,24*mm,20*mm]))

    doc.build(story,canvasmaker=NumberedCanvas)
    buf.seek(0); return buf.getvalue()

def rop_depth_fig(df):
    import plotly.graph_objects as go
    fig=go.Figure()
    for col in df.columns[1:]:
        fig.add_trace(go.Scatter(x=df[col],y=df["Depth (m)"],mode="lines",name=col,hovertemplate=f"{col}<br>Max ROP: %{{x:.2f}} m/hr<br>Depth: %{{y:.0f}} m<extra></extra>"))
    fig.update_layout(height=460,margin=dict(l=55,r=20,t=45,b=50),xaxis_title="Maximum Allowable ROP (m/hr)",yaxis_title="Depth (m)",yaxis=dict(autorange="reversed"),hovermode="y unified",legend_title="Flowrate")
    return fig

def rop_envelope_fig(df):
    import plotly.graph_objects as go
    fig=go.Figure()
    v=df[df["Hydraulically Feasible"] & df["Maximum Allowable ROP (m/hr)"].notna()]
    if len(v):
        fig.add_trace(go.Scatter(x=v["Flow Rate (gpm)"],y=v["Maximum Allowable ROP (m/hr)"],mode="lines+markers",name="Max Allowable ROP",hovertemplate="Flow: %{x:.0f} gpm<br>Max ROP: %{y:.1f} m/hr<extra></extra>"))
    fig.update_layout(height=360,margin=dict(l=45,r=20,t=45,b=45),xaxis_title="Flow Rate (gpm)",yaxis_title="Maximum Allowable ROP (m/hr)",hovermode="x unified")
    return fig

def interactive_pressure_matplotlib(df,Q):
    import matplotlib.pyplot as plt
    fig,ax=plt.subplots(figsize=(8,3)); ax.plot(df.iloc[:,0],df.iloc[:,1],linewidth=2); row=df.iloc[(df.iloc[:,0]-Q).abs().argmin()]; ax.scatter([Q],[row.iloc[1]],s=28); ax.set_xlabel("Flow Rate (gpm)"); ax.set_ylabel("Pressure Loss (psi)"); ax.grid(True,alpha=.25); fig.tight_layout(); return fig

def trajectory_figure(traj):
    """Vertical section and inclination preview for an uploaded survey."""
    import plotly.graph_objects as go
    from plotly.subplots import make_subplots
    vs_col="Vertical Section (m)" if "Vertical Section (m)" in traj.columns else "Displacement (m)"
    fig=make_subplots(rows=1, cols=2, subplot_titles=("Vertical section", "Inclination"), horizontal_spacing=0.12)
    fig.add_trace(go.Scatter(x=traj[vs_col], y=traj["TVD (m)"], mode="lines+markers", name="Vertical section", hovertemplate="VS %{x:.1f} m<br>TVD %{y:.1f} m<extra></extra>"), row=1, col=1)
    fig.add_trace(go.Scatter(x=traj["Inc (°)"], y=traj["MD (m)"], mode="lines+markers", name="Inclination", hovertemplate="Inc %{x:.2f}°<br>MD %{y:.1f} m<extra></extra>"), row=1, col=2)
    fig.update_yaxes(autorange="reversed", title_text="TVD (m)", row=1, col=1)
    fig.update_yaxes(autorange="reversed", title_text="MD (m)", row=1, col=2)
    fig.update_xaxes(title_text=vs_col, row=1, col=1)
    fig.update_xaxes(title_text="Inclination (°)", row=1, col=2)
    fig.update_layout(height=380, margin=dict(l=40, r=10, t=40, b=40), showlegend=False)
    return fig

XLSX_MIME="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

# ---------------- INPUTS ----------------
def main():
    _render_shell()
    left,mid,right=st.columns([.27,.43,.30],gap="small")
    with left:
        st.markdown('<div class="section">1. Well Geometry</div>',unsafe_allow_html=True)
        geom_mode=st.radio("Geometry input",["Manual J-Type Profile","Upload Well Survey (Excel)"],index=0,key="geom_mode")
        survey_df=None
        survey_errors=[]
        survey_warnings=[]
        traj_preview=None
        tvd_td=None
        if geom_mode=="Manual J-Type Profile":
            td=st.number_input("Total Depth (TD), m",1.,15000.,2500.,50.)
            previous_casing_depth=st.number_input("Previous Casing Depth, m",1.,15000.,1000.,50.)
            kop=st.number_input("KOP, m",0.,14000.,400.,50.)
            eob=st.number_input("EOB, m",0.,14000.,700.,50.)
            inc=st.number_input("Final Inclination, °",0.,90.,30.,1.)
            casing_spec=st.selectbox("Previous Casing Spec",list(API_CASING.keys()),index=list(API_CASING.keys()).index("13-3/8 in × 72.00 lb/ft"))
            casing_data=API_CASING[casing_spec]; st.caption(f"OD {casing_data['od']:.3f} in | ID {casing_data['id']:.3f} in | Drift {casing_data['drift']:.3f} in")
            oh_hole=st.number_input("Open Hole Size, in",1.,30.,12.25,.25)
        else:
            st.download_button("Download Survey Template",data=survey_template_bytes(),file_name="well_survey_template.xlsx",mime=XLSX_MIME,use_container_width=True,key="survey_template_download")
            st.caption("Template columns are MD, Inc, and Azimuth only. The tool calculates TVD, north, east, dogleg, and vertical section.")
            survey_file=st.file_uploader("Upload Well Survey (Excel)",type=["xlsx","xls"],key="survey_upload")
            if survey_file is not None:
                survey_df,survey_errors,survey_warnings=parse_survey_excel(survey_file)
            for msg in survey_errors:
                st.error(msg)
            for msg in survey_warnings:
                st.warning(msg)
            if survey_df is not None and not survey_errors:
                td=float(survey_df["MD"].max())
                inc=float(survey_df["Inc"].max())
                traj_preview=min_curvature_trajectory(survey_df)
                tvd_td=float(traj_preview["TVD (m)"].iloc[-1])
                st.caption(f"Survey loaded | TD {td:,.1f} m | max inclination {inc:,.2f}° | TVD {tvd_td:,.1f} m")
            else:
                td=None
                inc=0.0
                st.info("Upload an Excel survey with MD (m), Inc (deg), and Azimuth (deg).")
            kop=0.0
            eob=0.0
            previous_casing_depth=st.number_input("Previous Casing Depth, m",1.,15000.,1000.,50.)
            casing_spec=st.selectbox("Previous Casing Spec",list(API_CASING.keys()),index=list(API_CASING.keys()).index("13-3/8 in × 72.00 lb/ft"))
            casing_data=API_CASING[casing_spec]; st.caption(f"OD {casing_data['od']:.3f} in | ID {casing_data['id']:.3f} in | Drift {casing_data['drift']:.3f} in")
            oh_hole=st.number_input("Open Hole Size, in",1.,30.,12.25,.25)
            casing_err=previous_casing_error(previous_casing_depth, td)
            if td is not None and casing_err:
                st.error(casing_err)
            elif td is not None:
                st.caption(f"Survey TD {td:,.1f} m is used for hydraulics, hole cleaning, and the report. KOP / EOB / final inclination are not used in survey mode.")

        st.markdown('<div class="section">2. Drill String Components</div>',unsafe_allow_html=True)
        bha_mode=st.radio("BHA input",["Simple BHA","Complex BHA"],index=0,key="bha_mode")
        bha_components=None
        bha_errors=[]
        bha_warnings=[]
        bha_notes=[]
        if bha_mode=="Simple BHA":
            if td is None:
                st.info("Load a valid survey (or switch to the manual profile) before entering the simple BHA. Drill-pipe length is TD minus HWDP and DC.")
                dp_len=hwdp_len=dc_len=0.0
                dc_id,dc_od=2.750,8.000
                hwdp_id,hwdp_od,hwdp_tj_id=3.000,5.000,3.063
                dp_id,dp_od,dp_tj_id=4.276,5.000,3.500
                avg_joint_length=9.144
            else:
                dc_len=st.number_input("Drill Collar (DC) length, m",0.,10000.,200.,50.); dc_id=st.number_input("DC ID, in",.1,15.,2.750,.001,format="%.3f"); dc_od=st.number_input("DC OD, in",.1,20.,8.000,.001,format="%.3f")
                hwdp_len=st.number_input("HWDP length, m",0.,10000.,300.,50.); hwdp_id=st.number_input("HWDP ID, in",.1,15.,3.000,.001,format="%.3f"); hwdp_od=st.number_input("HWDP OD, in",.1,20.,5.000,.001,format="%.3f"); hwdp_tj_id=st.number_input("HWDP Tool Joint ID, in",.1,15.,3.063,.001,format="%.3f")
                dp_len=max(td-dc_len-hwdp_len,0.); st.number_input("Drill Pipe (DP) length, m",value=float(dp_len),disabled=True); dp_id=st.number_input("DP ID, in",.1,15.,4.276,.001,format="%.3f"); dp_od=st.number_input("DP OD, in",.1,20.,5.000,.001,format="%.3f"); dp_tj_id=st.number_input("DP Tool Joint ID, in",.1,15.,3.500,.001,format="%.3f")
                avg_joint_length=st.number_input("Average Joint Length, m",1.,20.,9.144,.001)
        else:
            st.download_button("Download BHA Excel Template",data=bha_template_bytes(),file_name="complex_bha_template.xlsx",mime=XLSX_MIME,use_container_width=True,key="bha_template_download")
            st.caption("Fill the sheet from the bit (first row) to surface (last row). Leave the top DP length blank or Auto to fill the rest of the well. Fixed pressure drops are added to Section 5 Mud Motor loss — if the motor loss is already in the sheet, leave Section 5 at 0.")
            bha_file=st.file_uploader("Upload Complex BHA (Excel)",type=["xlsx","xls"],key="bha_upload")
            if bha_file is None:
                st.info("Upload a complex BHA workbook to replace the simple DP / HWDP / DC string.")
            elif td is None:
                bha_errors=["A valid TD is required before the BHA length can be checked."]
            else:
                bha_components,bha_errors,bha_warnings,bha_notes=parse_bha_excel(bha_file,td,oh_hole,casing_data["id"])
            for msg in bha_errors:
                st.error(msg)
            for msg in bha_warnings:
                st.warning(msg)
            for msg in bha_notes:
                st.info(msg)
            if bha_components:
                legacy=_legacy_bha_dimensions(bha_components, td)
                dp_len,hwdp_len,dc_len=legacy["dp_len"],legacy["hwdp_len"],legacy["dc_len"]
                dp_id,dp_od,dp_tj_id=legacy["dp_id"],legacy["dp_od"],legacy["dp_tj_id"]
                hwdp_id,hwdp_od,hwdp_tj_id=legacy["hwdp_id"],legacy["hwdp_od"],legacy["hwdp_tj_id"]
                dc_id,dc_od=legacy["dc_id"],legacy["dc_od"]
                avg_joint_length=legacy["avg_joint_length"] or 9.144
                st.success(f"{len(bha_components)} components loaded. String length {sum(c['length'] for c in bha_components):,.2f} m, TD {td:,.2f} m.")
            else:
                dp_len=hwdp_len=dc_len=0.0
                dc_id,dc_od=2.750,8.000
                hwdp_id,hwdp_od,hwdp_tj_id=3.000,5.000,3.063
                dp_id,dp_od,dp_tj_id=4.276,5.000,3.500
                avg_joint_length=9.144
    with mid:
        st.markdown('<div class="section">Well Schematic</div>',unsafe_allow_html=True)
        if td is None:
            st.info("Upload a valid well survey to display the schematic.")
        else:
            if traj_preview is not None:
                st.plotly_chart(trajectory_figure(traj_preview),use_container_width=True,key="survey_trajectory_plot")
            st.image(render_schematic(td,previous_casing_depth,dp_len,hwdp_len,dc_len),use_container_width=True)
            if geom_mode=="Upload Well Survey (Excel)" and traj_preview is not None:
                caption=f"Survey trajectory (minimum curvature) | TD {td:,.0f} m | Max inclination {inc:.1f}° | TVD {tvd_td:,.0f} m"
            else:
                caption=f"J-Type profile | TD {td:,.0f} m | KOP {kop:,.0f} m | EOB {eob:,.0f} m | Final Inclination {inc:.1f}°"
            if bha_mode=="Complex BHA" and bha_components:
                stack=" → ".join(f"{c['name']} {c['length']:.0f} m" for c in reversed(bha_components))
                if len(stack)>220:
                    stack=stack[:217]+"..."
                caption+=f" | BHA, bit to surface: {stack}"
            st.caption(caption)
    with right:
        st.markdown('<div class="result">3. Mud Properties</div>',unsafe_allow_html=True)
        mw=st.number_input("Mud Weight (MW), ppg",1.,25.,9.2,.1); r600=st.number_input("R600",.1,500.,50.,1.); r300=st.number_input("R300",.1,500.,40.,1.)
        try:
            n,k=pl(r600,r300); pv=r600-r300; yp=2*r300-r600; st.write(f"**PV:** {pv:.1f} cP"); st.write(f"**YP:** {yp:.1f} lb/100 ft²"); st.write(f"**Power Law n:** {n:.3f}"); st.write(f"**Power Law k:** {k:.5f}")
        except ValueError as e: n=k=None; pv=yp=None; st.error(str(e))
        st.markdown('<div class="result">4. Flow Rate & Bit</div>',unsafe_allow_html=True); Q=st.number_input("Flow Rate, gpm",1.,5000.,900.,10.); tfa=st.number_input("Bit TFA, in²",.001,10.,2.086,.001,format="%.3f")
        st.markdown('<div class="result">5. Equipment Pressure Loss</div>',unsafe_allow_html=True); surface=st.number_input("Surface Line Pressure Loss, psi",0.,10000.,100.,10.); motor=st.number_input("Mud Motor Pressure Loss, psi",0.,10000.,0.,10.)
        if bha_mode=="Complex BHA":
            st.caption("This mud-motor value is added to any Fixed Pressure Drop on the uploaded BHA. Use only one of them for the motor, or both will be included.")
        st.markdown('<div class="result">6. Hole Cleaning Input</div>',unsafe_allow_html=True); rop=st.number_input("Rate of Penetration (ROP), m/hr",.1,500.,8.,1.); cutting_size=st.number_input("Cutting Size, in",.001,2.,.250,.001,format="%.3f"); cutting_sg=st.number_input("Cutting Density, SG",.1,5.,2.65,.01)

    if traj_preview is not None:
        st.markdown("**Survey preview — minimum curvature**")
        closure=float(traj_preview["Displacement (m)"].iloc[-1])
        vs_azi=float(traj_preview.attrs.get("vs_azimuth_deg",0.0))
        s1,s2,s3,s4,s5=st.columns(5)
        s1.metric("Survey TD",f"{td:,.1f} m")
        s2.metric("Max Inclination",f"{inc:,.2f}°")
        s3.metric("TVD at TD",f"{tvd_td:,.1f} m")
        s4.metric("Closure",f"{closure:,.1f} m")
        s5.metric("Max DLS",f"{float(traj_preview['DLS (°/30m)'].max()):,.2f} °/30m")
        st.caption(f"{len(survey_df)} stations. Vertical section is projected on the closure azimuth at TD ({vs_azi:.1f}°).")
        survey_fmt={c:"{:,.2f}" for c in traj_preview.columns if c!="Point"}
        st.dataframe(traj_preview.style.format(survey_fmt),use_container_width=True,hide_index=True)
    if bha_components:
        st.markdown("**Complex BHA preview — surface to bit**")
        bha_view=bha_preview_frame(bha_components)
        st.dataframe(bha_view.style.format({
            "MD From (m)":"{:,.2f}","MD To (m)":"{:,.2f}","Length (m)":"{:,.2f}",
            "OD (in)":"{:,.3f}","ID (in)":"{:,.3f}","Tool Joint ID (in)":"{:,.3f}",
            "Avg Joint Length (m)":"{:,.3f}","Fixed Pressure Drop (psi)":"{:,.1f}",
        }, na_rep=""),use_container_width=True,hide_index=True)

    st.markdown('<div class="section">7. Report Information</div>',unsafe_allow_html=True)
    ri1,ri2,ri3,ri4=st.columns(4)
    with ri1: well_name=st.text_input("Well Name",value="WP07"); project=st.text_input("Project / Field Name",value="KKI Make-up Well Patuha 2026")
    with ri2: client=st.text_input("Client / Company",value="Geo Dipa Energi"); location=st.text_input("Location",value="Patuha, West Java")
    with ri3: prepared_by=st.text_input("Prepared By",value="Rigsis Drilling Team"); report_number=st.text_input("Report Number",value="1")
    with ri4: revision=st.text_input("Revision",value="0"); st.text_input("Assessment Type",value="Preliminary Hydraulic & Hole Cleaning Assessment",disabled=True)
    report_date=date.today()
    st.caption(f"Report Date: {report_date.strftime('%d/%m/%Y')} (automatic)")

    if "calc" not in st.session_state: st.session_state.calc=None
    calc_errors=[]
    if geom_mode=="Manual J-Type Profile":
        if not (kop<eob<td and previous_casing_depth<td):
            calc_errors.append("Check KOP, EOB, casing depth, and TD.")
    else:
        if survey_df is None or survey_errors or td is None:
            calc_errors.append("Upload a valid well survey before calculating.")
        else:
            casing_err=previous_casing_error(previous_casing_depth, td)
            if casing_err:
                calc_errors.append(casing_err)
    if bha_mode=="Complex BHA" and (not bha_components or bha_errors):
        calc_errors.append("Upload a valid complex BHA. The total component length cannot exceed TD.")
    if n is None:
        calc_errors.append("Check the mud rheology inputs. R600 must be greater than R300.")

    if st.button("Calculate Hydraulic Pressure",type="primary",use_container_width=True):
        if calc_errors:
            for msg in calc_errors:
                st.error(msg)
        else:
            p={"td":td,"pc":previous_casing_depth,"kop":kop,"eob":eob,"inc":inc,"casing":casing_data,"oh":oh_hole,"dc_len":dc_len,"dc_id":dc_id,"dc_od":dc_od,"hwdp_len":hwdp_len,"hwdp_id":hwdp_id,"hwdp_od":hwdp_od,"hwdp_tj_id":hwdp_tj_id,"dp_id":dp_id,"dp_od":dp_od,"dp_tj_id":dp_tj_id,"avg_joint_length":avg_joint_length,"mw":mw,"r600":r600,"r300":r300,"Q":Q,"tfa":tfa,"surface":surface,"motor":motor,"rop":rop,"cutting_size":cutting_size,"cutting_sg":cutting_sg,"geom_mode":"survey" if geom_mode=="Upload Well Survey (Excel)" else "jtype","bha_mode":"complex" if bha_mode=="Complex BHA" else "simple"}
            if p["geom_mode"]=="survey":
                p["survey_df"]=survey_df
            if p["bha_mode"]=="complex":
                p["bha_components"]=bha_components
            try:
                st.session_state.calc=calculate(p)
            except ValueError as exc:
                st.error(str(exc))
            except Exception as exc:
                st.error(f"Calculation failed: {exc}")

    r=st.session_state.calc
    if r:
        st.divider(); st.markdown('<div class="result">Hydraulic & Hole Cleaning Assessment Results</div>',unsafe_allow_html=True)
        c1,c2,c3=st.columns([.34,.33,.33],gap="small")
        with c1:
            st.markdown("**Pressure Loss Summary**")
            st.dataframe(r["pressure_df"].style.format({"Delta P (psi)":"{:,.1f}","% of Total":"{:,.1f}%"}),use_container_width=True,hide_index=True)
            if r.get("bha_mode")=="complex":
                st.caption("BHA fixed pressure drops are their own line. Section 5 Mud Motor is extra. A motor loss entered in both places is counted twice; leave Section 5 at 0 when the loss is already on the BHA.")
        with c2:
            st.markdown("**String Pressure Loss Contributor**")
            st.pyplot(pie_fig(r["drill_labels"],r["drill_values"],"String Pressure Loss Contributor"),use_container_width=True)
        with c3:
            st.markdown("**Annulus Pressure Loss Contributor**")
            st.pyplot(pie_fig(r["ann_labels"],r["ann_values"],"Annulus Pressure Loss Contributor"),use_container_width=True)

        st.markdown("**Bit Summary**")
        bs=st.columns(5)
        for i,(lbl,val) in enumerate([("Bit HP",f"{r['bit_hp']:,.1f}"),("% Power at Bit",f"{r['bit_power']:,.1f}%"),("Nozzle Velocity",f"{r['nozzle_v']:,.0f} ft/s"),("HSI",f"{r['hsi']:,.1f} hp/in²"),("Impact Force",f"{r['impact']:,.0f} lbf")]):
            bs[i].metric(lbl,val)
        st.caption(f"Bit hydraulics: Cd = 0.95 | Hole area = {r['hole_area']:,.2f} in² | HSI based on hole area")

        st.markdown("**Hole Cleaning Summary**")
        hca,hcb,hcc,hcd,hce=st.columns(5)
        hca.metric("Maximum CC",f"{r['worst_cc']:,.2f} %")
        hcb.metric("Minimum Transport Velocity",f"{r['worst_ct']:,.2f} ft/min")
        hcc.metric("Maximum Allowable ROP",f"{r['max_allowable_rop']:,.2f} m/hr")
        hcd.metric("Minimum Flowrate",f"{r['minflow']['Minimum Flowrate (gpm)'].max():,.0f} gpm")
        with hce:
            st.markdown(f"""<div style='border:1px solid rgba(250,250,250,.35);border-radius:8px;padding:8px 10px;min-height:88px;box-sizing:border-box;'>
<div style='font-size:0.82rem;color:rgba(250,250,250,.72);margin-bottom:4px;'>Limiting Criterion</div>
<div style='font-size:1.15rem;line-height:1.18;white-space:normal;overflow-wrap:anywhere;word-break:break-word;'>{r['limiting_criterion']}</div>
</div>""",unsafe_allow_html=True)
        st.caption("Screening limits: Cutting Concentration ≤ 5% | Transport Velocity > 0 ft/min | Annular Velocity ≥ 100 ft/min")

        st.markdown("**Flowrate vs Pressure Loss**")
        curve=None
        if n is None:
            st.error("Mud rheology is invalid, so the flowrate curve cannot be redrawn. Correct R600 and R300.")
        else:
            qmax=max(1000.,Q*1.75,2000.)
            flows=[max(50.,qmax*i/30) for i in range(1,31)]
            flows=sorted(set(flows+[Q]))
            if r.get("bha_mode")=="complex" and r.get("bha_components"):
                curve=pressure_curve_bha(flows,mw,n,k,r["bha_components"],previous_casing_depth,casing_data,oh_hole,tfa,surface,motor)
            else:
                curve=pressure_curve(flows,(mw,n,k,r["dp_len"],dp_id,dp_tj_id,avg_joint_length,hwdp_len,hwdp_id,hwdp_tj_id,dc_len,dc_id,previous_casing_depth,casing_data,oh_hole,dp_od,hwdp_od,dc_od,tfa,surface,motor))
            st.plotly_chart(interactive_pressure(curve,Q),use_container_width=True,key="pressure_loss_vs_flowrate")

        st.markdown("**Maximum Allowable ROP vs Depth**")
        st.plotly_chart(rop_depth_fig(r["rop_depth_df"]),use_container_width=True,key="max_rop_vs_depth")
        st.markdown("**Wellbore Minimum Circulating Flowrate vs Bit Depth**")
        st.plotly_chart(minflow_sensitivity_fig(r["minflow_sens_df"]),use_container_width=True,key="minimum_flowrate_vs_depth")
        if r.get("bha_mode")=="complex":
            st.caption("At each bit depth, the tool checks every active casing/open-hole segment with the uploaded BHA stacked upward from the bit. The reported minimum flowrate is the governing maximum Qmin among those segments.")
        else:
            st.caption("At each bit depth, the tool checks every active casing/open-hole segment with the dynamically positioned DP/HWDP/DC. The reported minimum flowrate is the governing maximum Qmin among those segments.")

        st.markdown('<div class="result">Detailed Pressure Loss & Hole Cleaning</div>',unsafe_allow_html=True)
        traj_display=r["traj"]
        st.markdown("**Well Trajectory Summary — Minimum Curvature Method**")
        st.dataframe(traj_display.style.format({c:"{:,.2f}" for c in traj_display.columns if c!="Point"}),use_container_width=True,hide_index=True)
        if r.get("bha_mode")=="complex":
            st.markdown("**Drillstring Pressure Loss — Detailed (component body + tool joint)**")
        else:
            st.markdown("**Drillstring Pressure Loss — Detailed (DP/HWDP Body + ITJ + DC)**")
        tjc1,tjc2,tjc3,tjc4=st.columns(4)
        tjc1.metric("Total ITJ Loss",f"{r['tj_loss']:,.1f} psi")
        if r.get("bha_mode")=="complex":
            tjc2.metric("BHA Fixed Pressure Drop",f"{r.get('fixed_bha_dp',0):,.1f} psi")
            tjc3.metric("BHA Components",f"{len(r.get('bha_components') or [])}")
            tjc4.metric("Section 5 Mud Motor",f"{motor:,.1f} psi")
        else:
            tjc2.metric("Average Joint Length",f"{avg_joint_length:,.3f} m")
            tjc3.metric("DP ITJ ID",f"{dp_tj_id:.3f} in")
            tjc4.metric("HWDP ITJ ID",f"{hwdp_tj_id:.3f} in")
        st.dataframe(pd.DataFrame(r["prows"],columns=["Component","Length / Connections","ID (in)","Velocity (ft/s)","Reynolds","Flow Regime / TJ K","Fanning f / Ktj","Pressure Loss (psi)"]).style.format({"Length / Connections":"{:,.1f}","ID (in)":"{:,.3f}","Velocity (ft/s)":"{:,.2f}","Reynolds":"{:,.0f}","ΔP (psi)":"{:,.1f}"}),use_container_width=True,hide_index=True)
        st.markdown("**Annulus Pressure Loss — Detailed**")
        st.dataframe(pd.DataFrame(r["arows"],columns=["Component","MD From (m)","MD To (m)","Length (m)","Hole ID (in)","Pipe OD (in)","Section","Velocity (ft/s)","Reynolds","Flow Regime","Fanning f","Pressure Loss (psi)"]).style.format({"MD From (m)":"{:,.0f}","MD To (m)":"{:,.0f}","Length (m)":"{:,.1f}","Hole ID (in)":"{:,.3f}","Pipe OD (in)":"{:,.3f}","Velocity (ft/s)":"{:,.2f}","Reynolds":"{:,.0f}","Fanning f":"{:,.4f}","ΔP (psi)":"{:,.1f}"}),use_container_width=True,hide_index=True)
        st.markdown("**Hole Cleaning — 30 m Interval**")
        st.dataframe(r["hc_df"].drop(columns=["Transport Ratio","Inclination Factor"]).style.format({c:"{:,.2f}" for c in r["hc_df"].columns if c not in ["Section","Drillstring Component","Inclination Factor"]}),use_container_width=True,hide_index=True)
        st.markdown("**Maximum Allowable ROP by Depth — Current Input Flowrate**")
        rop_limit_display = r["rop_limit_df"].copy()
        rop_numeric_cols = rop_limit_display.select_dtypes(include="number").columns.tolist()
        st.dataframe(rop_limit_display.style.format({c: "{:,.2f}" for c in rop_numeric_cols}), use_container_width=True, hide_index=True)
        st.markdown("**Wellbore Minimum Circulating Flowrate by Bit Depth**")
        st.dataframe(r["minflow"].style.format({"Depth (m)":"{:,.0f}","Minimum Flowrate (gpm)":"{:,.1f}","Governing From MD (m)":"{:,.0f}","Governing To MD (m)":"{:,.0f}"}),use_container_width=True,hide_index=True)

        st.divider(); st.markdown("### Generate Report")
        if st.button("Generate PDF Report",type="secondary",use_container_width=True):
            if curve is None or td is None:
                st.error("The report needs a successful calculation and a flowrate curve. Check the rheology and geometry, then calculate again.")
            else:
                meta={"well_name":well_name,"project":project,"client":client,"location":location,"prepared_by":prepared_by,"report_number":report_number,"revision":revision,"report_date":report_date.strftime("%d %B %Y"),"assessment_type":"Preliminary Hydraulic & Hole Cleaning Assessment"}
                r["well_name"]=well_name; r["traj"]=traj_display; r["pc"]=previous_casing_depth; r["td"]=td; r["oh"]=oh_hole; r["casing"]=casing_data; r["mw"]=mw; r["r600"]=r600; r["r300"]=r300; r["pv"]=r["pv"]; r["yp"]=r["yp"]; r["n"]=r["n"]; r["k"]=r["k"]; r["Q"]=Q; r["tfa"]=tfa; r["rop"]=rop; r["cutting_size"]=cutting_size; r["cutting_sg"]=cutting_sg; r["surface"]=surface; r["motor"]=motor; r["drill_labels"]=r["drill_labels"]; r["drill_values"]=r["drill_values"]; r["ann_labels"]=r["ann_labels"]; r["ann_values"]=r["ann_values"]
                if r.get("geom_mode")=="survey":
                    r["inc"]=r.get("inc", inc)
                else:
                    r["inc"]=inc
                if r.get("bha_mode")=="complex":
                    schem_hw,schem_dc=r["hwdp_len"],r["dc_len"]
                else:
                    r["dp_len"]=r["dp_len"]; r["hwdp_len"]=hwdp_len; r["dc_len"]=dc_len; r["dp_od"]=dp_od; r["dp_id"]=dp_id; r["hwdp_od"]=hwdp_od; r["hwdp_id"]=hwdp_id; r["dc_od"]=dc_od; r["dc_id"]=dc_id; r["avg_joint_length"]=avg_joint_length; r["dp_tj_id"]=dp_tj_id; r["hwdp_tj_id"]=hwdp_tj_id
                    schem_hw,schem_dc=hwdp_len,dc_len
                pdf=make_pdf(r,meta,render_schematic(td,previous_casing_depth,r["dp_len"],schem_hw,schem_dc),curve)
                st.download_button("Download PDF Report",data=pdf,file_name=f"{well_name}_PDHA_Report_Rev{revision}.pdf",mime="application/pdf",use_container_width=True)

    st.caption("Preliminary engineering assessment only. Hydraulic equations and hole-cleaning correlations should be verified against licensed API RP 13D and applicable field/vendor data before operational use.")

if __name__ == "__main__":
    main()
