"""Painel Study-a-thon 2026 — pós-angioplastia/revascularização no SUS, com Entrega A (Evidência) e Entrega B (Retrato).
Rodar: streamlit run dashboard/pci_painel.py. Só dados agregados; grupos com menos de 10 pacientes são suprimidos."""
import sys, json, base64
from pathlib import Path
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from nexus.markov_pci import CENARIOS, simular, resumir, impacto_orcamentario

LOGO = base64.b64encode((Path(__file__).resolve().parent / "assets/logo_syrya.png").read_bytes()).decode()
S = RAIZ / "saidas/pci"; K = S / "complementos"; V = S / "validacao"
NAVY, NAVY2, TEAL, TEAL2, VERMELHO, FUNDO = "#0b3040", "#0f5566", "#0e8a8f", "#7cc3c0", "#b23c1a", "#eaf1f2"
FONTE = ("Fonte: Precision Data, coorte Nexus Cardiometabólico (SIH/SUS e SIA/SUS, DATASUS), 2022–2025. "
         "Oliveira JCB et al. Pharmacoepidemiol Drug Saf. 2026;35(6):e70391.")
SEM_REG = "Sem registro prévio nas bases analisadas"
COM_REG = "Com algum registro prévio nas bases analisadas"
SEM_REG_LONGO = "ausência de registro de acompanhamento cardiometabólico prévio na Nexus/SUS"
PERGUNTA = ("Em adultos submetidos à primeira revascularização coronariana registrada no SIH/SUS, qual é a associação entre a "
            "ausência de registro de acompanhamento cardiometabólico prévio na Nexus/SUS e a multimorbidade com o risco de primeira "
            "reinternação cardiovascular em até 365 dias após a alta?")
OUTC = {"cv365": "Reinternação CV 365 d", "cv30": "Reinternação CV 30 d", "cv90": "Reinternação CV 90 d", "nova_rvm": "Nova revascularização",
        "ev_cor": "Novo evento coronário", "ic365": "Internação por IC 365 d", "ob365": "Óbito hospitalar 365 d"}
br = lambda x, k=0: f"{x:,.{k}f}".replace(",", "X").replace(".", ",").replace("X", ".")

st.set_page_config(page_title="Pós-angioplastia no SUS · Study-a-thon 2026", layout="wide", initial_sidebar_state="expanded")
st.markdown(f"""<style>
.stApp {{background:{FUNDO};}}
header[data-testid="stHeader"] {{background:transparent; height:2.4rem;}}
.block-container {{padding-top:2.8rem; padding-bottom:1rem; max-width:100%;}}
section[data-testid="stSidebar"] {{background:{NAVY};}}
section[data-testid="stSidebar"] * {{color:#fff !important;}}
section[data-testid="stSidebar"] [data-baseweb="select"] * {{color:{NAVY} !important;}}
section[data-testid="stSidebar"] [data-testid="stSelectbox"] div:has(> input) *, section[data-testid="stSidebar"] [data-testid="stSelectbox"] input {{color:{NAVY} !important; -webkit-text-fill-color:{NAVY} !important;}}
.nfilt {{background:{NAVY2}; border-left:4px solid {TEAL2}; border-radius:8px; padding:0.5rem 0.7rem; margin-top:0.6rem; font-size:0.95rem;}}
.nfilt b {{font-size:1.25rem;}}
.nfilt span {{font-size:0.8rem; opacity:.8;}}
section[data-testid="stSidebar"] [data-testid="stExpander"] details {{border-color:{TEAL2}55;}}
section[data-testid="stSidebar"] [data-testid="stMultiSelect"] span[data-tag] {{white-space:normal !important; height:auto !important; padding-top:3px; padding-bottom:3px;}}
section[data-testid="stSidebar"] [data-testid="stMultiSelect"] span[data-tag] > span {{white-space:normal !important; overflow:visible !important; text-overflow:clip !important; line-height:1.25;}}
.logo {{background:#fff; border-radius:10px; padding:0.5rem; margin-bottom:0.6rem;}}
.logo img {{width:100%;}}
section[data-testid="stSidebar"] [data-baseweb="tag"] {{background:{TEAL} !important;}}
section[data-testid="stSidebar"] [data-baseweb="tag"] * {{color:#fff !important;}}
h1.titulo {{color:{NAVY}; font-size:1.75rem; margin:0; padding:0.2rem 0;}}
.pergunta {{background:{NAVY}; border-left:8px solid {TEAL}; border-radius:10px; padding:0.8rem 1.2rem; margin:0.3rem 0 0.9rem; box-shadow:0 2px 6px rgba(11,48,64,.25);}}
.pergunta .rot {{color:{TEAL2} !important; font-size:0.78rem; font-weight:700; letter-spacing:.08em; text-transform:uppercase; display:block; margin-bottom:0.2rem;}}
.pergunta .txt {{color:#fff !important; font-size:1.02rem; font-weight:400; line-height:1.4;}}
.kpi {{background:{NAVY}; color:#fff; border-radius:10px; padding:0.55rem 0.7rem; height:100%; box-shadow:0 2px 4px rgba(0,0,0,.15);}}
.kpi .v {{font-size:1.55rem; font-weight:700; line-height:1.2;}}
.kpi .l {{font-size:0.78rem; opacity:.9;}}
.kpi .s {{font-size:0.7rem; color:{TEAL2};}}
[class*="st-key-p_"] {{background:#fff; border-radius:12px; padding:0.6rem 0.8rem 0.4rem; box-shadow:0 1px 3px rgba(0,0,0,.12);}}
.pt {{color:{NAVY}; font-weight:700; font-size:0.98rem; margin-bottom:0.2rem;}}
.nota {{color:#5a6b7d; font-size:0.74rem;}}
.aviso {{background:#fdf1ec; border-left:4px solid {VERMELHO}; border-radius:6px; padding:0.45rem 0.8rem; margin:0.1rem 0 0.6rem; color:{NAVY}; font-size:0.85rem;}}
.ins {{background:#fff; border-top:5px solid {TEAL}; border-radius:10px; padding:0.6rem 0.8rem; color:{NAVY}; font-size:0.86rem; height:100%;}}
.ins b {{font-size:0.95rem;}}
table.picot {{width:100%; border-collapse:collapse; font-size:0.85rem; color:{NAVY};}}
table.picot td {{border-bottom:1px solid #dde3ea; padding:0.35rem 0.4rem; vertical-align:top;}}
table.picot td.k {{background:{NAVY}; color:#fff; font-weight:700; width:2.4rem; text-align:center; border-radius:6px;}}
div.stButton > button {{border-radius:8px; font-weight:600;}}
div.stButton > button[kind="primary"] {{background:{NAVY}; border-color:{NAVY};}}
</style>""", unsafe_allow_html=True)


@st.cache_data
def dados():
    cubo = pd.read_csv(S / "cubo_dashboard.csv")
    cubo["ator90"] = cubo.ator90.map({0: "Não", 1: "Sim"})
    out = dict(cubo=cubo, desc=pd.read_csv(S / "descritivo.csv"), ors=pd.read_csv(S / "modelos_or.csv"),
                par=json.load(open(S / "parametros_markov.json")), res=json.load(open(S / "resumo.json")),
                mc=pd.read_csv(S / "montecarlo_cenarios.csv"), proc=pd.read_csv(K / "A_tipo_procedimento.csv"),
                hr=pd.read_csv(K / "B_sobrevida_hr.csv"), cif=pd.read_csv(K / "B_incidencia_acumulada.csv"),
                val=pd.read_csv(K / "C_validacao_temporal.csv"), fluxo=pd.read_csv(V / "fluxo_selecao.csv"))
    for k, v in out.items():
        if isinstance(v, pd.DataFrame):
            for c in v.select_dtypes("object"):
                v[c] = v[c].str.replace("Chegada tardia", SEM_REG, regex=False).str.replace("Seguimento prévio", COM_REG, regex=False)
    return out


@st.cache_data
def sim(nome, adesao, custo_mes, app, mult):
    D = dados(); base = CENARIOS[nome]
    r = simular(D["par"], {**base, "adesao": adesao, "custo_mes": custo_mes, "app_ano": app}, S=2000, mult_efeito=mult)
    alvo = D["par"]["coorte_anual"] * (1 - D["par"]["cobertura_ator_atual"])
    return {h: resumir(r, h) for h in (1, 3, 5)}, pd.DataFrame(impacto_orcamentario(r, alvo)), alvo


D = dados(); cubo, desc = D["cubo"], D["desc"]
g_ = lambda var, grp, col: float(desc[(desc.variavel == var) & (desc.grupo == grp)][col].iloc[0])
def or_(desf, chave):
    o = D["ors"][(D["ors"].desfecho == desf) & D["ors"].termo.str.contains(chave, regex=False)].iloc[0]
    return f"{br(o.OR, 2)} ({br(o.ic_inf, 2)}–{br(o.ic_sup, 2)})"
def hr_(modelo, termo):
    h = D["hr"][D["hr"].modelo.str.startswith(modelo) & (D["hr"].termo == termo)].iloc[0]
    return f"{br(h.HR, 2)} ({br(h.ic_inf, 2)}–{br(h.ic_sup, 2)})"


def kpi(col, valor, rotulo, sub=""):
    col.markdown(f'<div class="kpi"><div class="v">{valor}</div><div class="l">{rotulo}</div><div class="s">{sub}</div></div>', unsafe_allow_html=True)


def quebra(t, n=22):
    if len(t) <= n: return t
    i = t.rfind(" ", 0, len(t) // 2 + 6)
    return t[:i] + "<br>" + t[i + 1:] if i > 0 else t


def barras(df, x, y, fmt="{:.1f}%", h=250, destaque=True, ordenar=True):
    df = df.sort_values(x, ascending=True) if ordenar else df.iloc[::-1]
    cores = [VERMELHO if (destaque and v == df[x].max()) else NAVY for v in df[x]]
    fig = go.Figure(go.Bar(x=df[x], y=[quebra(v) for v in df[y].astype(str)], orientation="h", marker_color=cores,
                           text=[fmt.format(v).replace(".", ",") for v in df[x]], textposition="outside", cliponaxis=False))
    fig.update_layout(height=h, margin=dict(l=0, r=40, t=5, b=5), plot_bgcolor="#fff", paper_bgcolor="#fff",
                      xaxis=dict(visible=False, range=[0, df[x].max() * 1.22 if len(df) else 1]), yaxis=dict(tickfont=dict(size=11, color=NAVY)),
                      font=dict(color=NAVY))
    return fig


CFG = {"displayModeBar": False}
def painel(chave, titulo):
    c = st.container(border=False, key=f"p_{chave}")
    c.markdown(f'<div class="pt">{titulo}</div>', unsafe_allow_html=True)
    return c


if "entrega" not in st.session_state:
    st.session_state.entrega = "A"
def ir(x): st.session_state.entrega = x
for k in [k for k in st.session_state if str(k).startswith("f_")]:
    st.session_state[k] = st.session_state[k]

topo = st.columns([5.2, 1.4, 1.4], vertical_alignment="center")
topo[0].markdown('<h1 class="titulo">Trajetória assistencial e reinternação cardiovascular após revascularização coronariana no SUS</h1>', unsafe_allow_html=True)
topo[1].button("Entrega A · Evidência", on_click=ir, args=("A",), width="stretch", type="primary" if st.session_state.entrega == "A" else "secondary")
topo[2].button("Entrega B · Retrato", on_click=ir, args=("B",), width="stretch", type="primary" if st.session_state.entrega == "B" else "secondary")
st.markdown(f'<div class="pergunta"><span class="rot">Pergunta de pesquisa</span><span class="txt">{PERGUNTA}</span></div>', unsafe_allow_html=True)

R = D["res"]
with st.sidebar:
    st.markdown(f'<div class="logo"><img src="data:image/png;base64,{LOGO}" alt="Syrya"></div>', unsafe_allow_html=True)
    st.markdown("### Study-a-thon 2026\n**Pós-angioplastia / revascularização**")
    st.caption(f"Coorte oficial: {br(R['n_indice'])} pacientes, {br(R['n_alta'])} com alta viva (01/2023–09/2024)")
    st.divider()
    filtros, desf = {}, "cv365"
    if st.session_state.entrega == "B":
        st.markdown("**Filtros**")
        filtros = {c: st.multiselect(r, sorted(cubo[c].dropna().unique()), placeholder="Todos", key=f"f_{c}") for c, r in
                   [("regiao", "Região"), ("multimorb", "Multimorbidade"), ("entrada", "Registro prévio na Nexus/SUS")]}
        with st.expander("Mais filtros"):
            filtros.update({c: st.multiselect(r, sorted(cubo[c].dropna().unique()), placeholder="Todos", key=f"f_{c}") for c, r in
                            [("idade2", "Idade"), ("sexo", "Sexo"), ("ator90", "Atorvastatina APAC em 90 d")]})
        desf = st.selectbox("Desfecho dos gráficos", list(OUTC), format_func=OUTC.get, key="f_desf")
        n_f = int(cubo[np.logical_and.reduce([cubo[c].isin(v) if v else np.ones(len(cubo), bool) for c, v in filtros.items()])].pacientes.sum())
        st.markdown(f'<div class="nfilt"><b>{br(n_f)}</b> pacientes no filtro atual<br><span>de {br(R["n_alta"])} com alta viva</span></div>', unsafe_allow_html=True)
    else:
        st.markdown("**Entrega A** usa sempre a coorte oficial completa, sem filtros. Os filtros ficam na Entrega B.")
    st.divider()
    st.caption("Dados agregados. Grupos com menos de 10 pacientes são suprimidos.")

f = cubo.copy()
for c, v in filtros.items():
    if v: f = f[f[c].isin(v)]
n = int(f.pacientes.sum())
def por(dim):
    g = f.groupby(dim, as_index=False)[["pacientes", desf, "ator90_n"] if "ator90_n" in f else ["pacientes", desf]].sum()
    return g[g.pacientes >= 10].assign(pct=lambda x: 100 * x[desf] / x.pacientes)

# ---------------------------------------------------------------- ENTREGA B
if st.session_state.entrega == "B":
    if n < 10:
        st.warning("Menos de 10 pacientes no filtro: resultados suprimidos."); st.stop()
    c = st.columns(7)
    kpi(c[0], br(n), "Pacientes (alta viva)", "filtro atual" if any(filtros.values()) else "coorte oficial")
    for col, k in zip(c[1:6], ["cv365", "cv30", "nova_rvm", "ev_cor", "ob365"]):
        kpi(col, br(100 * f[k].sum() / n, 1) + "%", OUTC[k], "desfecho primário" if k == "cv365" else ("em 12 meses" if k in ("nova_rvm", "ev_cor") else ""))
    kpi(c[6], "R$ " + br(f.custo365.sum() / n), "Custo de internação", "por paciente em 12 meses")

    st.write("")
    c = st.columns(3)
    with c[0]:
        p = painel("mm", f"{OUTC[desf]} por multimorbidade"); g = por("multimorb")
        p.plotly_chart(barras(g, "pct", "multimorb", ordenar=False), config=CFG, key="g_mm")
    with c[1]:
        p = painel("en", f"{OUTC[desf]} por registro de acompanhamento prévio"); g = por("entrada")
        p.plotly_chart(barras(g, "pct", "entrada"), config=CFG, key="g_en")
        p.markdown('<div class="nota">Sem registro prévio nas bases analisadas = sem registro cardiometabólico na Nexus antes de 2022 e sem atendimento no SIA/SUS nos 12 meses anteriores. Ausência de registro não significa necessariamente ausência de acompanhamento.</div>', unsafe_allow_html=True)
    with c[2]:
        p = painel("rg", f"{OUTC[desf]} por região"); g = por("regiao")
        p.plotly_chart(barras(g, "pct", "regiao"), config=CFG, key="g_rg")

    c = st.columns(3)
    with c[0]:
        p = painel("cif", "Reinternação CV acumulada após a alta (coorte toda)")
        ci = D["cif"][D["cif"].desfecho == "Reinternação CV"]
        fig = px.line(ci, x="dia", y="cif_pct", color="multimorb", markers=True,
                      color_discrete_map={"1 grupo": TEAL2, "2 grupos": NAVY2, "3+ grupos": VERMELHO},
                      labels={"dia": "Dias após a alta", "cif_pct": "%", "multimorb": ""})
        fig.update_layout(height=250, margin=dict(l=0, r=10, t=5, b=5), plot_bgcolor="#fff", paper_bgcolor="#fff",
                          legend=dict(orientation="h", y=1.12, x=0), font=dict(color=NAVY))
        fig.update_xaxes(tickvals=[30, 90, 180, 365]); fig.update_yaxes(gridcolor="#e5e9ef")
        p.plotly_chart(fig, config=CFG, key="g_cif")
        p.markdown('<div class="nota">Incidência acumulada com óbito hospitalar como evento competitivo. Não muda com os filtros.</div>', unsafe_allow_html=True)
    with c[1]:
        p = painel("pr", "Por tipo de procedimento (coorte toda)")
        k = desf if desf in D["proc"] else "cv365"
        pr = D["proc"][~D["proc"].grupo_proc.str.contains("Outro CID")].copy()
        pr["grupo"] = pr.grupo_proc.str.replace("Angioplastia não primária – ", "Angioplastia ").str.replace("Revascularização cirúrgica – ", "Cirurgia ") \
            .str.replace(r" \(proxy de eletiva\)", " (eletiva)", regex=True).str.replace(r" \(urgência\)", "", regex=True)
        p.plotly_chart(barras(pr, k, "grupo"), config=CFG, key="g_pr")
        p.markdown(f'<div class="nota">{OUTC[k]}. Eletiva aproximada pelo CID de doença coronária estável. Não muda com os filtros.</div>', unsafe_allow_html=True)
    with c[2]:
        p = painel("at", "Lacuna: atorvastatina pela APAC em até 90 dias")
        a = f.assign(sim=(f.ator90 == "Sim") * f.pacientes).groupby("regiao", as_index=False)[["pacientes", "sim"]].sum()
        a = a[a.pacientes >= 10].assign(pct=lambda x: 100 * x.sim / x.pacientes)
        tot = 100 * a.sim.sum() / max(a.pacientes.sum(), 1)
        p.plotly_chart(barras(a, "pct", "regiao", h=215), config=CFG, key="g_at")
        p.markdown(f'<div class="nota"><b>{br(tot, 1)}%</b> no filtro atual. Registro mensal de dispensação da APAC; atenção básica e Farmácia Popular não aparecem.</div>', unsafe_allow_html=True)

    p = painel("sim", "Cenário exploratório (fora da pergunta principal): prevenção secundária por 1.000 pacientes (Markov + Monte Carlo, 2.000 simulações)")
    p.markdown('<div class="aviso"><b>Nota metodológica:</b> Cenário exploratório baseado em modelo de Markov e simulação de Monte Carlo (2.000 iterações). Os resultados são projeções, não efeitos observados na coorte Nexus. Dependem das premissas de eficácia, adesão, custos e transições entre estados. O modelo não demonstra a efetividade real de um aplicativo nem representa uma avaliação econômica definitiva. Consulte as fontes e premissas utilizadas.</div>', unsafe_allow_html=True)
    c = p.columns([1.6, 1, 1, 1, 1.3])
    nome = c[0].selectbox("Cenário", list(CENARIOS)); base = CENARIOS[nome]
    adesao = c[1].slider("Adesão", 0.3, 1.0, float(base["adesao"]), 0.05)
    custo_mes = c[2].number_input("Remédio (R$/mês)", 0, 300, int(base["custo_mes"]))
    app = c[3].number_input("App (R$/paciente/ano)", 0, 1000, int(base["app_ano"]))
    mult = c[4].slider("Efeito no mundo real (× ensaio)", 0.25, 1.0, 1.0, 0.05)
    res, bia, alvo = sim(nome, adesao, custo_mes, app, mult)
    h = p.radio("Horizonte", [1, 3, 5], index=2, horizontal=True, format_func=lambda x: f"{x} ano" + ("s" if x > 1 else ""))
    x = res[h]; c = p.columns([1, 1, 1, 1, 2.2])
    kpi(c[0], br(x["eventos_evitados"][0]), "Eventos coronários evitados", f"IC 95% {br(x['eventos_evitados'][1])}–{br(x['eventos_evitados'][2])}")
    kpi(c[1], br(x["obitos_evitados"][0], 1), "Óbitos hospitalares evitados")
    kpi(c[2], br(x["uti_dias_poupados"][0]), "Dias de UTI poupados")
    ci_ = x["custo_inc"][0]
    kpi(c[3], ("−" if ci_ < 0 else "+") + "R$ " + br(abs(ci_) / 1000) + " mil", "Custo incremental", "economia" if ci_ < 0 else "custo a mais")
    fig = go.Figure(go.Bar(x=[f"Ano {a}" for a in bia.ano], y=bia.custo_inc / 1e6, marker_color=[TEAL if v < 0 else VERMELHO for v in bia.custo_inc],
                           text=[br(v / 1e6, 1) for v in bia.custo_inc], textposition="outside", cliponaxis=False))
    fig.update_layout(height=170, margin=dict(l=0, r=0, t=22, b=0), plot_bgcolor="#fff", paper_bgcolor="#fff", font=dict(color=NAVY, size=11),
                      title=dict(text=f"Impacto orçamentário no SUS (R$ milhões; negativo = economia), {br(alvo)} novos pacientes/ano", font=dict(size=11)),
                      yaxis=dict(visible=False))
    c[4].plotly_chart(fig, config=CFG, key="g_bia")
    p.markdown(f'<div class="nota">Simulação, não efeito observado. Taxas, custos e UTI por evento vêm da Nexus (cuidado usual sem atorvastatina pela APAC). '
               f'Efeitos da literatura: CTT (estatina) e SECURE (polipílula; ensaio em idosos com infarto recente). Preços e efeito do app são premissas. '
               f'Probabilidade de economizar: {br(100 * x["p_economiza"])}%.</div>', unsafe_allow_html=True)

    st.write("")
    mc = D["mc"].set_index(["cenario", "horizonte"])
    app5 = mc.loc[("Atorvastatina + app de adesão (80%)", 5)]
    c = st.columns(4)
    ins = [("Desfecho primário", f"{br(g_('todos', 'Todos', 'cv365'), 1)}% tiveram reinternação CV em 365 dias; "
            f"{br(g_('todos', 'Todos', 'cv30'), 1)}% já nos primeiros 30 dias: a transição do cuidado é a janela de maior risco."),
           ("Multimorbidade", f"Reinternação CV de {br(g_('multimorb', '1 grupo', 'cv365'), 1)}% (1 grupo) a {br(g_('multimorb', '3+ grupos', 'cv365'), 1)}% (3+ grupos); "
            f"Fine-Gray aproximado HR {hr_('Fine-Gray', 'multimorb_3+ grupos')}, não conclusivo. Óbito hospitalar 3+ vs 1 grupo: HR {hr_('Cox – óbito', 'multimorb_3+ grupos')}."),
           (SEM_REG, f"Sem registro de acompanhamento cardiometabólico prévio na Nexus/SUS: HR {hr_('Cox causa', 'entrada_' + SEM_REG)} para reinternação CV "
            "(Cox). Ausência de registro não comprova ausência real de cuidado."),
           ("Transição do cuidado", f"Só {br(R['pct_ator90'], 1)}% têm dispensação de atorvastatina pela APAC em 90 dias. Oportunidade para reconciliação "
            "medicamentosa, orientação farmacêutica e seguimento precoce.")]
    for col, (t, txt) in zip(c, ins):
        col.markdown(f'<div class="ins"><b>{t}</b><br>{txt}</div>', unsafe_allow_html=True)

# ---------------------------------------------------------------- ENTREGA A
else:
    c = st.columns([1.25, 1])
    with c[0]:
        p = painel("picot", "Pergunta estruturada (PICOT)")
        picot = [("P", f"Adultos com primeira revascularização coronariana (angioplastia ou cirurgia) registrada no SIH/SUS desde 2022, realizada entre "
                       f"01/01/2023 e 30/09/2024: {br(R['n_indice'])} pacientes, {br(R['n_alta'])} altas vivas."),
                 ("E", f"Ausência de registro de acompanhamento cardiometabólico prévio na Nexus/SUS (sem registro cardiometabólico antes de 2022 e sem atendimento "
                       f"no SIA/SUS nos 12 meses anteriores; {br(R['pct_tardia'], 1)}%) e carga de multimorbidade (2 ou 3+ grupos de doenças)."),
                 ("C", "Com algum registro prévio nas bases analisadas; 1 grupo de doenças."),
                 ("O", "Primário: primeira reinternação cardiovascular (AIH com CID I00–I99) em até 365 dias após a alta. Secundários: novo evento coronariano, "
                       "nova revascularização, óbito hospitalar, dispensação de atorvastatina pela APAC e custos hospitalares."),
                 ("T", "365 dias após a alta (seguimento até 09/2025).")]
        p.markdown('<table class="picot">' + "".join(f'<tr><td class="k">{k}</td><td>{v}</td></tr>' for k, v in picot) + "</table>", unsafe_allow_html=True)
        p.markdown('<div class="nota">“Primeiro procedimento” significa primeiro registro identificado desde 2022, não primeiro procedimento da vida. A revascularização trata a obstrução, mas não substitui o cuidado longitudinal.</div>', unsafe_allow_html=True)
    with c[1]:
        p = painel("fluxo", "Fluxo de seleção da coorte")
        fl = D["fluxo"].copy()
        rot = ["Nexus Cardiometabólico", "Com AIH 2022–2025", "Com AIH de procedimento coronário", "1º procedimento 01/2023–09/2024",
               "Adultos (coorte índice)", "Alta viva (população de análise)"]
        fl["etapa_c"] = rot[:len(fl)]
        fig = go.Figure(go.Funnel(y=fl.etapa_c, x=fl.pacientes, marker_color=[NAVY] * (len(fl) - 1) + [TEAL],
                                  texttemplate=[br(v) for v in fl.pacientes], textposition=["inside"] + ["outside"] * (len(fl) - 1), textfont=dict(color=["#fff"] + [NAVY] * (len(fl) - 1)), connector=dict(fillcolor="#d5e6e6")))
        fig.update_layout(height=270, margin=dict(l=0, r=70, t=5, b=5), plot_bgcolor="#fff", paper_bgcolor="#fff", font=dict(color=NAVY, size=11))
        p.plotly_chart(fig, config=CFG, key="g_fluxo")
        p.markdown('<div class="nota">Exclusões: 1º procedimento em 2022 (12.677); após 09/2024, sem 12 meses de seguimento (15.099); óbito na internação índice (292); alta após 09/2024 (239). Sem duplicidade de paciente ou de AIH.</div>', unsafe_allow_html=True)

    c = st.columns([1, 1.25])
    with c[0]:
        p = painel("met", "Dados e métodos")
        p.markdown("""
- **Base:** coorte Nexus Cardiometabólico (Precision Data), 6 arquivos Parquet com SIH/SUS e SIA/SUS de 2022–2025; origem e qualidade auditadas (hash, duplicidades, outliers).
- **Índice:** 1ª AIH de angioplastia ou revascularização miocárdica (SIGTAP); 2022 como janela para excluir procedimento prévio.
- **Desfechos:** reinternação CV = AIH com CID I00–I99 após a alta; nova revascularização a partir do 31º dia; óbito só hospitalar.
- **Modelos:** regressão logística ajustada (idade, sexo, região, diabetes, IC, diálise, internação prévia, procedimento); Cox e Fine-Gray aproximado com óbito competitivo; validação temporal 2023 → 2024.
- **Cenário exploratório:** Markov anual com Monte Carlo; taxas e custos da Nexus, efeitos da literatura.
""")
    with c[1]:
        p = painel("hr", "Principais achados: risco ajustado")
        hr = D["hr"].copy()
        hr["mod"] = hr.modelo.str.extract(r"^(Cox causa específica|Fine-Gray|Cox – óbito)")[0].map(
            {"Cox causa específica": "Reinternação CV (Cox)", "Fine-Gray": "Reinternação CV (Fine-Gray aprox.)", "Cox – óbito": "Óbito hospitalar (Cox)"})
        hr["exp"] = hr.termo.str.replace("multimorb_", "").str.replace("entrada_", "")
        hr["rot"] = hr["mod"] + " · " + hr["exp"]
        hr = hr[~((hr["mod"] == "Reinternação CV (Fine-Gray aprox.)") & (hr["exp"] == SEM_REG))].iloc[::-1]
        fig = go.Figure(go.Scatter(x=hr.HR, y=hr.rot, mode="markers", marker=dict(color=[VERMELHO if l > 1 else NAVY for l in hr.ic_inf], size=10),
                                   error_x=dict(type="data", symmetric=False, array=hr.ic_sup - hr.HR, arrayminus=hr.HR - hr.ic_inf, color=NAVY2),
                                   text=[f"HR {br(a, 2)} ({br(b, 2)}–{br(cc, 2)})" for a, b, cc in zip(hr.HR, hr.ic_inf, hr.ic_sup)], hoverinfo="text"))
        fig.add_vline(x=1, line_dash="dash", line_color="#999")
        fig.update_layout(height=280, margin=dict(l=0, r=10, t=5, b=5), plot_bgcolor="#fff", paper_bgcolor="#fff", font=dict(color=NAVY, size=11),
                          xaxis=dict(type="log", title="HR (escala log)", gridcolor="#eef1f5"))
        p.plotly_chart(fig, config=CFG, key="g_hr")
        p.markdown(f'<div class="nota">Referência: 1 grupo de doenças; com algum registro prévio nas bases analisadas. Em vermelho, IC 95% acima de 1. OR (logística): sem registro prévio e nova revascularização {or_("nova_rvm", SEM_REG)}; '
                   f'3+ grupos e óbito hospitalar {or_("ob365", "3+ grupos")}. Fine-Gray aproximado: óbito competitivo mantido no risco até 365 d.</div>', unsafe_allow_html=True)

    c = st.columns([1.25, 1])
    with c[0]:
        p = painel("tab", "Trajetória em 12 meses (não ajustado)")
        t = desc[desc.variavel.isin(["todos", "entrada", "multimorb", "procedimento"])].copy()
        t = t[["grupo", "pacientes", "nova_rvm", "ev_cor", "cv30", "cv365", "ob365", "custo365"]]
        t.columns = ["Grupo", "Pacientes", "Nova revasc. %", "Evento coronário %", "Reint. CV 30 d %", "Reint. CV 365 d %", "Óbito hosp. %", "Custo 12 m (R$)"]
        p.dataframe(t, hide_index=True, width="stretch", column_config={"Custo 12 m (R$)": st.column_config.NumberColumn(format="%.0f")})
    with c[1]:
        p = painel("val", "Validação temporal (modelo de 2023 testado em 01–09/2024)")
        v = D["val"][D["val"].amostra.str.startswith("Validação")].copy()
        v["Desfecho"] = v.desfecho.map(OUTC)
        p.dataframe(v[["Desfecho", "pacientes", "observado_pct", "previsto_pct", "O_E", "AUC"]].rename(
            columns={"pacientes": "Pacientes", "observado_pct": "Observado %", "previsto_pct": "Previsto %", "O_E": "O/E"}), hide_index=True, width="stretch")
        p.markdown('<div class="nota">Calibração boa; discriminação modesta para eventos e melhor para óbito hospitalar.</div>', unsafe_allow_html=True)

    c = st.columns(3)
    blocos = [("Limitações", "Óbito só hospitalar (sem SIM); medicamento só pela APAC (sem atenção básica nem Farmácia Popular), e dispensação não é uso; "
               "procedimento antes de 2022 ou fora do SUS não é visto; possíveis transferências no dia seguinte à alta; sem LDL e sem fração de ejeção; a simulação depende de premissas externas."),
              ("Implicações para pacientes, serviços e SUS", "Priorizar os primeiros 90 dias após a alta, os pacientes com 3+ grupos de doença e os sem registro de acompanhamento cardiometabólico prévio na Nexus/SUS; "
               "garantir a dispensação e a renovação da APAC de estatina; usar a estratificação de risco para coordenar o cuidado entre hospital e atenção primária."),
              ("Próximos passos", "Linkage com o SIM (mortalidade total) e com a atenção básica; sensibilidade sem possíveis transferências e sem procedimento valvar associado; "
               "persistência de atorvastatina nesta coorte; validação externa; piloto do monitoramento digital de adesão.")]
    for col, (tt, txt) in zip(c, blocos):
        col.markdown(f'<div class="ins"><b>{tt}</b><br>{txt}</div>', unsafe_allow_html=True)

st.markdown(f'<div class="nota" style="margin-top:0.8rem">{FONTE} Resultados agregados; grupos com menos de 10 pacientes suprimidos.</div>', unsafe_allow_html=True)
