"""Dashboard — prevenção secundária após angioplastia/revascularização no SUS (rodar: streamlit run dashboard/pci_app.py)."""
import sys, json
from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from nexus.markov_pci import CENARIOS, simular, resumir, impacto_orcamentario
from nexus.regras import CITACAO

S = RAIZ / "saidas/pci"
st.set_page_config(page_title="Do evento agudo à prevenção secundária — Study-a-thon 2026", layout="wide")
PERGUNTA = ("Em adultos do SUS após a 1ª angioplastia ou revascularização coronária, qual é o risco de nova revascularização, reinternação "
            "cardiovascular e óbito hospitalar em 12 meses, quem tem mais risco (chegada tardia, multimorbidade), e quanto uma estratégia "
            "de prevenção secundária com monitoramento digital de adesão evitaria, a que custo?")
st.markdown(f"### Pergunta\n{PERGUNTA}")

cubo = pd.read_csv(S / "cubo_dashboard.csv")
ors = pd.read_csv(S / "modelos_or.csv")
par = json.load(open(S / "parametros_markov.json"))
OUTC = {"nova_rvm": "Nova revascularização (31–365 d)", "ev_cor": "Novo evento coronário (31–365 d)", "cv30": "Reinternação CV 30 d",
        "cv90": "Reinternação CV 90 d", "cv365": "Reinternação CV 365 d", "ic365": "Internação por IC 365 d", "ob365": "Óbito hospitalar 365 d"}
cubo["ator90"] = cubo.ator90.map({0: "Não", 1: "Sim"})

with st.sidebar:
    st.header("Filtros da coorte")
    filtros = {c: st.multiselect(r, sorted(cubo[c].dropna().unique())) for c, r in
               [("regiao", "Região"), ("idade2", "Idade"), ("sexo", "Sexo"), ("entrada", "Entrada"), ("multimorb", "Multimorbidade"),
                ("ator90", "Atorvastatina APAC em 90 d")]}
f = cubo.copy()
for c, v in filtros.items():
    if v: f = f[f[c].isin(v)]
n = int(f.pacientes.sum())

aba1, aba2, aba3, aba4 = st.tabs(["Trajetória em 12 meses", "Quem tem mais risco", "Modelos ajustados", "Simulador (Markov + Monte Carlo)"])
with aba1:
    if n < 10:
        st.warning("Menos de 10 pacientes no filtro: resultados suprimidos.")
    else:
        c = st.columns(4)
        c[0].metric("Pacientes (alta viva)", f"{n:,}".replace(",", "."))
        c[1].metric("Nova revascularização", f"{100 * f.nova_rvm.sum() / n:.1f}%")
        c[2].metric("Reinternação CV 365 d", f"{100 * f.cv365.sum() / n:.1f}%")
        c[3].metric("Óbito hospitalar 365 d", f"{100 * f.ob365.sum() / n:.1f}%")
        c = st.columns(2)
        c[0].metric("Custo de internação no ano seguinte (média)", f"R$ {f.custo365.sum() / n:,.0f}".replace(",", "."))
        c[1].metric("Dias de UTI no ano seguinte (média)", f"{f.uti365.sum() / n:.2f}")
        t = pd.DataFrame({"Desfecho": list(OUTC.values()), "%": [100 * f[k].sum() / n for k in OUTC]})
        st.plotly_chart(px.bar(t, x="%", y="Desfecho", orientation="h", text_auto=".1f"), width="stretch")

with aba2:
    por = st.radio("Comparar por", ["entrada", "multimorb", "regiao", "idade2", "sexo", "ator90"], horizontal=True)
    y = st.selectbox("Desfecho", list(OUTC), format_func=OUTC.get)
    g = f.groupby(por, as_index=False)[["pacientes", y]].sum()
    g = g[g.pacientes >= 10].assign(pct=lambda x: 100 * x[y] / x.pacientes)
    st.plotly_chart(px.bar(g, x=por, y="pct", text_auto=".1f", labels={"pct": f"{OUTC[y]} (%)"}), width="stretch")
    st.caption("Não ajustado. Grupos com menos de 10 pacientes são suprimidos.")

with aba3:
    st.markdown("Regressão logística ajustada por idade, sexo, região, diabetes, IC prévia, diálise prévia, internação em 12 meses e tipo de procedimento.")
    o = ors[ors.termo.str.contains("entrada|multimorb|imc_cat")].copy()
    o["termo"] = o.termo.str.extract(r"\[T\.(.*)\]")[0]
    o["desfecho"] = o.desfecho.str.replace("_modelo_imc", " (modelo com IMC)")
    st.dataframe(o[["desfecho", "termo", "OR", "ic_inf", "ic_sup", "p"]], hide_index=True, width="stretch")
    st.caption("Controle negativo: a internação não cardiovascular (nao_cv365) ajuda a separar risco clínico de viés de acesso.")

with aba4:
    st.markdown("Taxas de eventos, óbito hospitalar, custo por evento e UTI por evento vêm da Nexus (cuidado usual sem atorvastatina pela APAC). "
                "Os efeitos vêm do CTT (estatina) e do SECURE (polipílula). Os preços são premissas.")
    nome = st.selectbox("Cenário", list(CENARIOS))
    base = CENARIOS[nome]
    c = st.columns(5)
    adesao = c[0].slider("Adesão", 0.3, 1.0, base["adesao"], 0.05)
    custo_mes = c[1].number_input("Remédio (R$/mês)", 0, 300, base["custo_mes"])
    app = c[2].number_input("App (R$/paciente/ano)", 0, 1000, base["app_ano"])
    mult = c[3].slider("Efeito no mundo real (× ensaio)", 0.25, 1.0, 1.0, 0.05)
    h = c[4].radio("Horizonte (anos)", [1, 3, 5], index=2)
    r = simular(par, {**base, "adesao": adesao, "custo_mes": custo_mes, "app_ano": app}, S=2000, mult_efeito=mult)
    x = resumir(r, h)
    c = st.columns(4)
    c[0].metric("Eventos coronários evitados / 1.000", f"{x['eventos_evitados'][0]:.0f}", help=f"IC 95% {x['eventos_evitados'][1]:.0f}–{x['eventos_evitados'][2]:.0f}")
    c[1].metric("Óbitos hospitalares evitados / 1.000", f"{x['obitos_evitados'][0]:.1f}")
    c[2].metric("Dias de UTI poupados / 1.000", f"{x['uti_dias_poupados'][0]:.0f}")
    c[3].metric("Custo incremental / 1.000", f"R$ {x['custo_inc'][0]:,.0f}".replace(",", "."))
    st.write(f"Custo por evento evitado: **R$ {x['custo_por_evento_evitado']:,.0f}**. Probabilidade de economizar: **{100 * x['p_economiza']:.0f}%**.".replace(",", "."))
    alvo = par["coorte_anual"] * (1 - par["cobertura_ator_atual"])
    b = pd.DataFrame(impacto_orcamentario(r, alvo))
    st.plotly_chart(px.bar(b, x="ano", y="custo_inc", title=f"Impacto orçamentário: {alvo:,.0f} novos pacientes por ano sem atorvastatina pela APAC".replace(",", "."),
                           labels={"custo_inc": "R$ (negativo = economia)"}), width="stretch")

st.divider()
st.caption("Limitações: óbito só hospitalar; remédio só pela APAC (sem atenção básica nem Farmácia Popular); nova revascularização é proxy de "
           "reestenose ou progressão; sem LDL, fração de ejeção ou adesão real ao app. " + CITACAO)
