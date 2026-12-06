"""Mejor prop de cada partido (solo seleccion y presentacion: no recalcula nada del modelo).

Usa las proyecciones que ya existen (extras["P"]) y las mismas reglas que «Props destacados» (extras.py):
mercados donde el backtest mostro senal (SENAL), jugador con >= 4 partidos previos, contexto que mueve la proyeccion >= 8 %
y lado con respaldo historico >= 52 %. Para no recomendar a suplentes se piden jugadores que juegan (>= 75 %) y con rol de titular.
Entre los candidatos de un partido gana el de mayor  |ajuste| x (respaldo - 50 %): el que mas mueve el contexto en un lado que ha funcionado.
Si ningun jugador del partido cumple, se muestra el jugador con mas probabilidad de anotar touchdown como dato informativo.
Validacion con la linea real: si Kalshi publica linea para ese jugador y mercado (la misma «linea automatica» de la pestana Jugadores y Props),
la opcion se presenta con ESA linea y con el lado que el modelo ya calcula contra ella (misma formula de ventaja que la pestana: probabilidad del
modelo menos lo que exige el precio, comision incluida; «posible valor» desde UMBRAL_VALOR). Primero van las que tienen posible valor frente a
Kalshi, luego las que no tienen linea real para comparar (se avisa que la linea normal puede no ser la real) y al final las que Kalshi no respalda.
Para el boton «No está, dame otra» se guardan hasta MAX_OPC candidatos por partido en el mismo orden de puntaje (ninguno baja los umbrales) y el touchdown informativo como ultima opcion.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

SENAL = ("pass_yds", "pass_cmp", "rush_yds", "rush_att", "rec_yds")
TITULARES = {"QB1", "RB1", "RB2", "WR1", "WR2", "WR3", "TE1"}
MIN_AJUSTE, MIN_EVID, MIN_JUEGA = 0.08, 0.52, 0.75
UMBRAL_VALOR = 0.02   # igual que la pestaña Jugadores y Props (thr=0.02 en reporte_extra.py)
DIST_LINEA = 0.15     # si la linea normal difiere mas de 15 % de la real, se avisa que no coincidia
MAX_OPC = 5   # cuantas opciones se guardan por partido para el boton «No está, dame otra»
ETIQ = {"pass_yds": "Yardas por pase", "pass_cmp": "Pases completos", "rush_yds": "Yardas por tierra", "rush_att": "Acarreos", "rec_yds": "Yardas de recepción"}


def _razon(x, lg_imp):
    try:
        import extras as EXM
        return EXM._razon(x, lg_imp)
    except Exception:
        return ""


def _real(pid, mkt, auto, V):
    """Linea real de Kalshi para (jugador, mercado) y ventaja del modelo contra ella (misma cuenta de la pestaña Props). None si no hay."""
    if not auto or V is None or len(V) == 0:
        return None
    a = auto.get((pid, mkt))
    if not a:
        return None
    d = V[(V.player_id == pid) & (V.mercado == mkt) & (np.isclose(V.linea.astype(float), float(a["linea"]))) & (V.fuente == a["fuente"])]
    if d.empty:
        return None
    r = d.iloc[0]
    p, bid, ask, c = float(r.p_modelo), float(r.bid), float(r.ask), float(r.comision)
    if np.isnan([p, bid, ask, c]).any():
        return None
    e_si = p - ask - c * ask * (1 - ask) if 0.02 <= ask <= 0.97 else np.nan
    e_no = bid - p - c * bid * (1 - bid) if 0.03 <= bid <= 0.98 else np.nan
    if np.isnan(e_si) and np.isnan(e_no):
        return None
    mas = (not np.isnan(e_si)) and (np.isnan(e_no) or e_si >= e_no)
    e = float(e_si if mas else e_no)
    return {"linea": float(a["linea"]), "lado": "Más de" if mas else "Menos de", "edge": e, "pv": e >= UMBRAL_VALOR, "fuente": str(a["fuente"])}


def por_juego(P: pd.DataFrame, ev: dict, V=None, auto=None, log=print) -> dict:
    """{game_id: {tipo: 'prop'|'td'|'ninguno', ...}} para cada partido que tenga proyecciones."""
    out: dict = {}
    if P is None or len(P) == 0 or not ev:
        return out
    try:
        lg_imp = float(P.drop_duplicates(["game_id", "team"]).implied.mean())
    except Exception:
        lg_imp = 0.0
    c = P[(P.n_prior >= 4) & P.market.isin(SENAL) & (P.ajuste.abs() >= MIN_AJUSTE) & (P.base >= 1)].copy()
    if "p_juega" in c:
        c = c[c.p_juega.fillna(1.0) >= MIN_JUEGA]
    if "rol" in c:
        c = c[(c.rol == "") | c.rol.isin(TITULARES)]
    if len(c):
        c["lado"] = np.where(c.ajuste > 0, "Más de", "Menos de")
        up = c.ajuste > 0
        c["evid_p"] = [ev[m]["adj"]["p_over_up"] if u else 1 - ev[m]["adj"]["p_over_dn"] for m, u in zip(c.market, up)]
        c["evid_n"] = [ev[m]["adj"]["n_up"] if u else ev[m]["adj"]["n_dn"] for m, u in zip(c.market, up)]
        c = c[c.evid_p >= MIN_EVID].copy()
    tds: dict = {}
    td = P[(P.market == "td") & P.p_td.notna()].copy()
    if len(td):
        if "p_juega" in td:
            td = td[td.p_juega.fillna(1.0) >= MIN_JUEGA]
        for gid, g in td.groupby("game_id"):
            x = g.sort_values("p_td", ascending=False).iloc[0]
            tds[gid] = {"tipo": "td", "name": x["name"], "team": x["team"], "p": float(x["p_td"])}
    if len(c):
        c["score"] = c.ajuste.abs() * (c.evid_p - 0.5)
        # Mismas reglas y mismo puntaje de siempre para ELEGIR candidatos. Despues cada uno se valida contra la linea real de Kalshi (si existe):
        # con linea real se presenta con esa linea y con el lado que el modelo ve contra ella; sin linea real se conserva la «linea normal» con aviso.
        for gid, g in c.sort_values("score", ascending=False).groupby("game_id", sort=False):
            cs = []
            for x in g.itertuples():
                d = {"tipo": "prop", "name": x.name, "market": x.market, "team": x.team, "opp": x.opp, "pos": x.position, "label": ETIQ.get(x.market, x.label),
                     "lado": x.lado, "line": float(x.line_n), "mu": float(x.mu), "ajuste": float(x.ajuste), "evid_p": float(x.evid_p),
                     "evid_n": int(x.evid_n), "razon": _razon(x, lg_imp), "real": None, "score": float(x.score)}
                r = _real(x.player_id, x.market, auto, V)
                if r:
                    d.update(lado=r["lado"], line=r["linea"], evid_p=None, evid_n=None,
                             real={"fuente": r["fuente"], "edge": r["edge"], "pv": r["pv"], "normal": float(x.line_n),
                                   "lejos": abs(r["linea"] - float(x.line_n)) > DIST_LINEA * max(abs(r["linea"]), 1e-9)})
                cs.append(d)
            # 0: posible valor frente a Kalshi (mayor ventaja primero) · 1: sin linea real (por puntaje de siempre) · 2: Kalshi no ve ventaja
            cs.sort(key=lambda d: (0, -d["real"]["edge"]) if (d["real"] and d["real"]["pv"]) else ((1, -d["score"]) if not d["real"] else (2, -d["real"]["edge"])))
            cs = cs[:MAX_OPC]
            out[gid] = dict(cs[0], gid=gid, cands=cs, td=tds.get(gid))
    for gid, t in tds.items():
        if gid not in out:
            out[gid] = dict(t, gid=gid, cands=[], td=None)
    return out


def _num(v: float) -> str:
    return f"{v:.0f}" if v >= 20 else f"{v:.1f}"


def texto_corto(m: dict | None) -> str:
    """Una linea de texto plano (para la tarjeta de compartir y el resumen copiable)."""
    if not m:
        return ""
    if m["tipo"] == "prop":
        return f"{m['name']} · {m['label']} · {m['lado']} {m['line']:g}" + (" (línea de Kalshi)" if m.get("real") else "")
    if m["tipo"] == "td":
        return f"{m['name']} anota TD · {m['p'] * 100:.0f}%"
    return ""
