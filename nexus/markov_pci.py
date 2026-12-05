"""Markov anual pós-angioplastia/revascularização (vivo -> óbito hospitalar), com eventos coronários recorrentes.
Taxas, custo por evento e UTI por evento: Nexus (cuidado usual sem atorvastatina pela APAC). Efeitos: CTT e SECURE (literatura)."""
import numpy as np

CENARIOS = {
    "Atorvastatina 40 mg (adesão real 55%)": dict(tipo="ctt", adesao=0.55, custo_mes=10, app_ano=0),
    "Atorvastatina + app de adesão (80%)": dict(tipo="ctt", adesao=0.80, custo_mes=10, app_ano=60),
    "Polipílula SECURE (adesão real 55%)": dict(tipo="secure", adesao=0.55, custo_mes=40, app_ano=0),
    "Multimodal: polipílula + app (80%)": dict(tipo="secure", adesao=0.80, custo_mes=40, app_ano=60),
}
ADESAO_SECURE = 0.70  # adesão aproximada do braço polipílula no SECURE (efeito ITT corresponde a ela)


def efeitos(tipo, rng, S):
    if tipo == "ctt":  # CTT: RR por 1 mmol/L de LDL; atorvastatina 40 mg reduz ~1,3–1,9 mmol/L; efeito por adesão total
        ldl = rng.uniform(1.3, 1.9, S)
        return np.exp(np.log(rng.normal(0.76, 0.015, S)) * ldl), np.exp(np.log(rng.normal(0.90, 0.012, S)) * ldl), 1.0, False
    # SECURE (NEJM 2022): MACE HR 0,76 (0,60–0,96); morte CV HR 0,67 (0,47–0,97); aplica a morte CV só à fração CV dos óbitos
    rc = np.exp(rng.normal(np.log(0.76), (np.log(0.96) - np.log(0.60)) / 3.92, S))
    ro = np.exp(rng.normal(np.log(0.67), (np.log(0.97) - np.log(0.47)) / 3.92, S))
    return rc, ro, ADESAO_SECURE, True


def simular(par, cen, S=5000, anos=5, N=1000, desc=0.05, seed=2026, mult_efeito=1.0, mult_taxa=1.0):
    rng = np.random.default_rng(seed)
    taxa_cor = rng.gamma(par["ev_cor"], 1 / par["pa"], S) * mult_taxa
    taxa_ob = rng.gamma(par["obitos"], 1 / par["pa"], S)
    custo_ev = rng.gamma(100, par["custo_ev_cor"] / 100, S)
    uti_ev = par["uti_ev_cor"]
    rc, ro, adesao_ref, so_cv = efeitos(cen["tipo"], rng, S)
    escala = min(cen["adesao"] / adesao_ref, 1.0) * mult_efeito
    efc = np.clip(1 - (1 - rc) * escala, 0, 1); efo = np.clip(1 - (1 - ro) * escala, 0, 1)
    if so_cv:
        efo = 1 - par["frac_obito_cv"] * (1 - efo)
    res = {}
    for braco, trat in [("usual", 0), ("interv", 1)]:
        vivos = np.full(S, float(N)); out = {k: np.zeros((anos, S)) for k in ["ev", "ob", "uti", "custo", "anos"]}
        fc = efc if trat else 1.0; fo = efo if trat else 1.0
        for t in range(anos):
            d = 1 / (1 + desc) ** t
            e = vivos * taxa_cor * fc; m = vivos * (1 - np.exp(-taxa_ob * fo))
            custo_trat = trat * vivos * (12 * cen["custo_mes"] * cen["adesao"] + cen["app_ano"])
            out["ev"][t] = e; out["ob"][t] = m; out["uti"][t] = e * uti_ev
            out["custo"][t] = d * (e * custo_ev + custo_trat); out["anos"][t] = d * (vivos - m / 2); vivos = vivos - m
        res[braco] = out
    u, i = res["usual"], res["interv"]
    return dict(ev_evit=u["ev"] - i["ev"], ob_evit=u["ob"] - i["ob"], uti_evit=u["uti"] - i["uti"],
                custo_inc=i["custo"] - u["custo"], anos_ganhos=i["anos"] - u["anos"])


def resumir(r, h, limiar=40_000):
    s = lambda k: r[k][:h].sum(0)
    ev, ob, uti, c, a = s("ev_evit"), s("ob_evit"), s("uti_evit"), s("custo_inc"), s("anos_ganhos")
    f = lambda x: (float(np.mean(x)), float(np.percentile(x, 2.5)), float(np.percentile(x, 97.5)))
    return dict(horizonte=h, eventos_evitados=f(ev), obitos_evitados=f(ob), uti_dias_poupados=f(uti), custo_inc=f(c),
                custo_por_evento_evitado=float(np.mean(c) / np.mean(ev)), custo_por_ano_vida=float(np.mean(c) / np.mean(a)) if np.mean(a) > 0 else None,
                p_economiza=float(np.mean(c < 0)), p_custo_efetivo=float(np.mean(c - limiar * a < 0)))


def impacto_orcamentario(r, coorte_anual, anos=5):
    """Uma nova coorte por ano; custo incremental anual (não descontado aprox.) somando as coortes ativas."""
    por_ano = r["custo_inc"].mean(1) / 1000
    ev = r["ev_evit"].mean(1) / 1000
    return [dict(ano=t + 1, custo_inc=float(coorte_anual * por_ano[:t + 1].sum()), eventos_evitados=float(coorte_anual * ev[:t + 1].sum()))
            for t in range(anos)]
