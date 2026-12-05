"""Mejor prop de cada partido (solo seleccion y presentacion: no recalcula nada del modelo).

Usa las proyecciones que ya existen (extras["P"]) y las mismas reglas que «Props destacados» (extras.py):
mercados donde el backtest mostro senal (SENAL), jugador con >= 4 partidos previos, contexto que mueve la proyeccion >= 8 %
y lado con respaldo historico >= 52 %. Para no recomendar a suplentes se piden jugadores que juegan (>= 75 %) y con rol de titular.
Entre los candidatos de un partido gana el de mayor  |ajuste| x (respaldo - 50 %): el que mas mueve el contexto en un lado que ha funcionado.
Si ningun jugador del partido cumple, se muestra el jugador con mas probabilidad de anotar touchdown como dato informativo.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

SENAL = ("pass_yds", "pass_cmp", "rush_yds", "rush_att", "rec_yds")
TITULARES = {"QB1", "RB1", "RB2", "WR1", "WR2", "WR3", "TE1"}
MIN_AJUSTE, MIN_EVID, MIN_JUEGA = 0.08, 0.52, 0.75
ETIQ = {"pass_yds": "Yardas por pase", "pass_cmp": "Pases completos", "rush_yds": "Yardas por tierra", "rush_att": "Acarreos", "rec_yds": "Yardas de recepción"}


def _razon(x, lg_imp):
    try:
        import extras as EXM
        return EXM._razon(x, lg_imp)
    except Exception:
        return ""


def por_juego(P: pd.DataFrame, ev: dict, log=print) -> dict:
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
    if len(c):
        c["score"] = c.ajuste.abs() * (c.evid_p - 0.5)
        best = c.sort_values("score", ascending=False).drop_duplicates("game_id")
        for x in best.itertuples():
            out[x.game_id] = {"tipo": "prop", "name": x.name, "team": x.team, "opp": x.opp, "pos": x.position, "label": ETIQ.get(x.market, x.label),
                              "lado": x.lado, "line": float(x.line_n), "mu": float(x.mu), "ajuste": float(x.ajuste), "evid_p": float(x.evid_p),
                              "evid_n": int(x.evid_n), "razon": _razon(x, lg_imp)}
    td = P[(P.market == "td") & P.p_td.notna()].copy()
    if len(td):
        if "p_juega" in td:
            td = td[td.p_juega.fillna(1.0) >= MIN_JUEGA]
        for gid, g in td.groupby("game_id"):
            if gid in out:
                continue
            x = g.sort_values("p_td", ascending=False).iloc[0]
            out[gid] = {"tipo": "td", "name": x["name"], "team": x["team"], "p": float(x["p_td"])}
    return out


def _num(v: float) -> str:
    return f"{v:.0f}" if v >= 20 else f"{v:.1f}"


def texto_corto(m: dict | None) -> str:
    """Una linea de texto plano (para la tarjeta de compartir y el resumen copiable)."""
    if not m:
        return ""
    if m["tipo"] == "prop":
        return f"{m['name']} · {m['label']} · {m['lado']} {m['line']:g}"
    if m["tipo"] == "td":
        return f"{m['name']} anota TD · {m['p'] * 100:.0f}%"
    return ""
