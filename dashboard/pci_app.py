"""Painel Study-a-thon 2026 — pós-angioplastia/revascularização no SUS, com Entrega A (Evidência) e Entrega B (Retrato).
Rodar: streamlit run dashboard/pci_app.py. Só dados agregados; grupos com menos de 10 pacientes são suprimidos."""
import sys, json, base64
from html import escape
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
NAVY, NAVY2, TEAL, VERMELHO = "#0b3040", "#0f5566", "#0e8a8f", "#b23c1a"
FONTE = ("Fonte: Precision Data, coorte Nexus Cardiometabólico (SIH/SUS e SIA/SUS, DATASUS), 2022–2025. "
         "Oliveira JCB et al. Pharmacoepidemiol Drug Saf. 2026;35(6):e70391.")
SEM_REG = "Sem registro prévio nas bases analisadas"
COM_REG = "Com algum registro prévio nas bases analisadas"
DEFINICAO_REGISTRO = ("Sem registro cardiometabólico na Nexus antes de 2022 e sem registro no SIA/SUS "
                     "(BI, AM e AQ) nos 365 dias anteriores à internação índice.")
PERGUNTA = ("Entre adultos da coorte Nexus com alta viva após a primeira revascularização coronariana registrada no SIH/SUS "
            "desde 2022, como a ausência de registro prévio nas bases analisadas e a carga de multimorbidade se associam "
            "à primeira reinternação cardiovascular registrada até 365 dias após a alta?")
OUTC = {"cv365": "Reinternação CV registrada · 365 d", "cv30": "Reinternação CV registrada · 30 d",
        "cv90": "Reinternação CV registrada · 90 d", "nova_rvm": "Nova revascularização",
        "ev_cor": "Novo evento coronário", "ic365": "Internação por IC 365 d", "ob365": "Óbito hospitalar registrado"}
br = lambda x, k=0: f"{x:,.{k}f}".replace(",", "X").replace(".", ",").replace("X", ".")

st.set_page_config(page_title="Pós-angioplastia no SUS · Study-a-thon 2026",
                   layout="wide", initial_sidebar_state="auto")
st.html(Path(__file__).parent / "assets/dashboard.css")


@st.cache_data
def dados():
    cubo = pd.read_csv(S / "cubo_dashboard.csv")
    cubo["ator90"] = cubo.ator90.map({0: "Não", 1: "Sim"})
    out = dict(cubo=cubo, desc=pd.read_csv(S / "descritivo.csv"),
                par=json.load(open(S / "parametros_markov.json")), res=json.load(open(S / "resumo.json")),
               proc=pd.read_csv(K / "A_tipo_procedimento.csv"),
                hr=pd.read_csv(K / "B_sobrevida_hr.csv"), cif=pd.read_csv(K / "B_incidencia_acumulada.csv"),
                val=pd.read_csv(K / "C_validacao_temporal.csv"), fluxo=pd.read_csv(V / "fluxo_selecao.csv"))
    for k, v in out.items():
        if isinstance(v, pd.DataFrame):
            for c in v.select_dtypes(include=["object", "str"]):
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
def hr_(modelo, termo):
    h = D["hr"][D["hr"].modelo.str.startswith(modelo) & (D["hr"].termo == termo)].iloc[0]
    return f"{br(h.HR, 2)} ({br(h.ic_inf, 2)}–{br(h.ic_sup, 2)})"


def indicadores(destino, itens, variante="secondary"):
    cards = []
    for valor, rotulo, nota in itens:
        detalhe = f'<div class="s">{escape(nota)}</div>' if nota else ""
        cards.append(f'<div class="kpi"><div class="v">{escape(valor)}</div>'
                     f'<div class="l">{escape(rotulo)}</div>{detalhe}</div>')
    destino.html(f'<div class="metric-grid metric-grid--{variante}">{"".join(cards)}</div>')


def destaques(itens):
    cards = "".join(f'<article class="ins"><b>{escape(titulo)}</b>{escape(texto)}</article>'
                    for titulo, texto in itens)
    st.html(f'<div class="insight-grid">{cards}</div>')


def barras(destino, df, valor, rotulo, ordenar=True):
    if df.empty:
        destino.caption("Sem grupos suficientes neste recorte.")
        return
    if ordenar:
        df = df.sort_values(valor, ascending=False)
    escala = df[valor].max() or 1
    linhas = "".join(
        f'<li><div class="rotulo-valor"><span>{escape(str(nome))}</span><strong>{br(taxa, 1)}%</strong></div>'
        f'<div class="trilho" aria-hidden="true"><span style="width:{100 * taxa / escala:.2f}%"></span></div></li>'
        for nome, taxa in df[[rotulo, valor]].itertuples(index=False, name=None)
    )
    destino.html(f'<ul class="comparacao" role="list">{linhas}</ul>')


def tabela(destino, quadro, rotulo, tipo):
    html = quadro.to_html(index=False, border=0, classes=f"tabela-{tipo}", escape=True)
    destino.html(f'<p class="orientacao-tabela orientacao-tabela--{tipo}">Deslize para ver todas as colunas.</p>'
                 f'<div class="tabela-scroll" role="region" tabindex="0" aria-label="{escape(rotulo)}">{html}</div>')


def colunas(chave, largura, destino=st):
    return destino.container(key=f"layout_{chave}").columns(largura, gap="medium")


CFG = {"displayModeBar": False}
def painel(chave, titulo):
    c = st.container(border=False, key=f"p_{chave}")
    c.html(f'<h2 class="pt">{escape(titulo)}</h2>')
    return c


if "entrega" not in st.session_state:
    st.session_state.entrega = "A"
def ir(x): st.session_state.entrega = x
for k in [k for k in st.session_state if str(k).startswith("f_")]:
    st.session_state[k] = st.session_state[k]

st.html('<h1 class="titulo">Trajetória assistencial e reinternação cardiovascular após revascularização coronariana no SUS</h1>')
nav = st.container(key="navegacao", width=440).columns(2)
nav[0].button("Entrega A · Evidência", on_click=ir, args=("A",), width="stretch", type="primary" if st.session_state.entrega == "A" else "secondary")
nav[1].button("Entrega B · Retrato", on_click=ir, args=("B",), width="stretch", type="primary" if st.session_state.entrega == "B" else "secondary")
st.markdown(f'<div class="pergunta"><span class="rot">Pergunta de pesquisa</span><span class="txt">{PERGUNTA}</span></div>', unsafe_allow_html=True)

R = D["res"]
with st.sidebar:
    st.markdown(f'<div class="logo"><img src="data:image/png;base64,{LOGO}" alt="Syrya"></div>', unsafe_allow_html=True)
    st.markdown("### Study-a-thon 2026\n**Pós-angioplastia / revascularização**")
    st.caption(f"Coorte original Nexus Cardiometabólico · {br(R['n_indice'])} pacientes na internação índice · "
               f"{br(R['n_alta'])} altas vivas na análise · janeiro de 2023 a setembro de 2024")
    st.divider()
    filtros, desf = {}, "cv365"
    if st.session_state.entrega == "B":
        st.markdown("**Filtros**")
        filtros = {c: st.multiselect(r, sorted(cubo[c].dropna().unique()), placeholder="Todos", key=f"f_{c}") for c, r in
                            [("regiao", "Região"), ("multimorb", "Multimorbidade"), ("entrada", "Registro prévio nas bases analisadas")]}
        with st.expander("Mais filtros"):
            filtros.update({c: st.multiselect(r, sorted(cubo[c].dropna().unique()), placeholder="Todos", key=f"f_{c}") for c, r in
                            [("idade2", "Idade"), ("sexo", "Sexo"), ("ator90", "Atorvastatina APAC em 90 d")]})
        rotulos_filtro = {"cv30": "Reinternação CV em 30 d", "cv90": "Reinternação CV em 90 d",
                          "cv365": "Reinternação CV em 365 d", "ob365": "Óbito hospitalar"}
        desf = st.selectbox("Desfecho dos gráficos", list(OUTC),
                           format_func=lambda chave: rotulos_filtro.get(chave, OUTC[chave]), key="f_desf")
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
    principais = [(br(n), "Pacientes com alta viva", "Filtro atual" if any(filtros.values()) else "Coorte original")]
    secundarios = []
    for k in ("cv30", "cv365", "nova_rvm", "ev_cor", "ob365"):
        eventos = int(f[k].sum())
        subtitulo = f"{br(eventos)} de {br(n)} pacientes"
        if k in ("nova_rvm", "ev_cor"):
            subtitulo += " · dias 31 a 365"
        if k == "ob365":
            subtitulo += " · pela admissão em até 365 dias"
        grupo = principais if k in ("cv30", "cv365") else secundarios
        grupo.append((br(100 * eventos / n, 1) + "%", OUTC[k], subtitulo))
    secundarios.append(("R$ " + br(f.custo365.sum() / n), "Valor das AIHs por todas as causas",
                        "Por paciente em 12 meses"))
    indicadores(st, principais, "primary")

    p = painel("cif", "Reinternação cardiovascular registrada após a alta")
    ci = D["cif"][D["cif"].desfecho == "Reinternação CV"]
    cores_grupo = {"1 grupo": TEAL, "2 grupos": NAVY2, "3+ grupos": VERMELHO}
    fig = px.line(ci, x="dia", y="cif_pct", color="multimorb", markers=True,
                  color_discrete_map=cores_grupo,
                  labels={"dia": "Dias após a alta", "cif_pct": "Incidência acumulada", "multimorb": "Grupos de doenças"})
    fig.update_layout(height=305, margin=dict(l=8, r=16, t=45, b=14), plot_bgcolor="#fff", paper_bgcolor="#fff",
                      legend=dict(title=None, orientation="h", yanchor="bottom", y=1, x=0, font=dict(size=11)),
                      font=dict(color=NAVY), hovermode="x unified")
    fig.update_traces(hovertemplate="%{y:.1f}%")
    fig.update_xaxes(tickvals=[30, 90, 180, 365], automargin=True)
    fig.update_yaxes(title=None, gridcolor="#e5e9ef", ticksuffix="%", rangemode="tozero", automargin=True)
    p.plotly_chart(fig, config=CFG, key="g_cif")
    p.caption(f"Coorte original completa · {br(R['n_alta'])} altas vivas · sem filtros. A incidência acumulada "
              "considera o óbito hospitalar registrado como evento competitivo, conforme a análise da equipe.")
    indicadores(st, secundarios)

    c = colunas("comparacoes", 3)
    with c[0]:
        p = painel("mm", "Por multimorbidade")
        p.caption(OUTC[desf])
        barras(p, por("multimorb"), "pct", "multimorb", ordenar=False)
    with c[1]:
        p = painel("en", "Por registro prévio")
        p.caption(OUTC[desf])
        barras(p, por("entrada"), "pct", "entrada")
        p.caption(DEFINICAO_REGISTRO + " A atenção básica e outros canais de cuidado têm cobertura limitada nessas bases.")
    with c[2]:
        p = painel("rg", "Por região")
        p.caption(OUTC[desf])
        barras(p, por("regiao"), "pct", "regiao")

    c = colunas("procedimento_apac", 2)
    with c[0]:
        p = painel("pr", "Por tipo de procedimento (coorte toda)")
        k = desf if desf in D["proc"] else "cv365"
        pr = D["proc"][~D["proc"].grupo_proc.str.contains("Outro CID")].copy()
        pr["grupo"] = pr.grupo_proc.str.replace("Angioplastia não primária – ", "Angioplastia ").str.replace("Revascularização cirúrgica – ", "Cirurgia ") \
            .str.replace(r" \(proxy de eletiva\)", " (eletiva)", regex=True).str.replace(r" \(urgência\)", "", regex=True)
        barras(p, pr, k, "grupo")
        p.markdown(f'<div class="nota">{OUTC[k]}. Eletiva aproximada pelo CID de doença coronária estável. Não muda com os filtros.</div>', unsafe_allow_html=True)
    with c[1]:
        p = painel("at", "Registro de dispensação de atorvastatina pela APAC")
        a = f.assign(sim=(f.ator90 == "Sim") * f.pacientes).groupby("regiao", as_index=False)[["pacientes", "sim"]].sum()
        a = a[a.pacientes >= 10].assign(pct=lambda x: 100 * x.sim / x.pacientes)
        tot = 100 * a.sim.sum() / max(a.pacientes.sum(), 1)
        barras(p, a, "pct", "regiao")
        p.caption(f"{br(tot, 1)}% no recorte exibido. A janela pós-alta usada na análise é de até 90 dias, "
                  "com registros mensais por competência. Outros canais de dispensação e o uso efetivo ficam fora do indicador.")

    p = painel("sim", "Cenário exploratório de prevenção secundária")
    p.html('<div class="aviso">Projeção por 1.000 pacientes baseada em modelo de Markov e 2.000 simulações de Monte Carlo. '
           'Os resultados dependem das premissas de eficácia, adesão, custos e transições entre estados.</div>')
    nome = p.selectbox("Cenário", list(CENARIOS)); base = CENARIOS[nome]
    c = colunas("simulacao_controles", 2, p)
    adesao = c[0].slider("Adesão", 0.3, 1.0, float(base["adesao"]), 0.05)
    mult = c[0].slider("Efeito no mundo real (× ensaio)", 0.25, 1.0, 1.0, 0.05)
    custo_mes = c[1].number_input("Remédio (R$/mês)", 0, 300, int(base["custo_mes"]))
    app = c[1].number_input("App (R$/paciente/ano)", 0, 1000, int(base["app_ano"]))
    res, bia, alvo = sim(nome, adesao, custo_mes, app, mult)
    h = p.radio("Horizonte", [1, 3, 5], index=2, horizontal=True, format_func=lambda x: f"{x} ano" + ("s" if x > 1 else ""))
    x = res[h]
    ci_ = x["custo_inc"][0]
    indicadores(p, [
        (br(x["eventos_evitados"][0]), "Eventos coronários evitados",
         f"Intervalo de simulação de 95%: {br(x['eventos_evitados'][1])}–{br(x['eventos_evitados'][2])}"),
        (br(x["obitos_evitados"][0], 1), "Óbitos hospitalares evitados", ""),
        (br(x["uti_dias_poupados"][0]), "Dias de UTI poupados", ""),
        (("−" if ci_ < 0 else "+") + "R$ " + br(abs(ci_) / 1000) + " mil",
         "Custo incremental", "Economia" if ci_ < 0 else "Custo adicional"),
    ])
    p.markdown("**Impacto orçamentário no SUS**")
    p.caption(f"R$ milhões · valores negativos indicam economia · {br(alvo)} novos pacientes por ano.")
    fig = go.Figure(go.Bar(x=[f"Ano {a}" for a in bia.ano], y=bia.custo_inc / 1e6,
                           marker_color=[TEAL if v < 0 else VERMELHO for v in bia.custo_inc],
                           text=[br(v / 1e6, 1) for v in bia.custo_inc], textposition="outside"))
    minimo, maximo = min(0, bia.custo_inc.min() / 1e6), max(0, bia.custo_inc.max() / 1e6)
    margem = max((maximo - minimo) * 0.22, 0.1)
    fig.update_layout(height=215, margin=dict(l=10, r=10, t=8, b=10), plot_bgcolor="#fff", paper_bgcolor="#fff",
                      font=dict(color=NAVY, size=11), yaxis=dict(visible=False, range=[minimo - margem, maximo + margem]),
                      xaxis=dict(automargin=True))
    p.plotly_chart(fig, config=CFG, key="g_bia")
    p.markdown(f'<div class="nota">Projeção sob as premissas do cenário. O comparador da Nexus reúne pacientes sem registro de atorvastatina pela APAC; '
               f'o tratamento obtido por outros canais é desconhecido. Taxas, valores de AIH e dias de UTI por evento vêm da Nexus. '
               f'Efeitos da literatura: CTT (estatina) e SECURE (polipílula; ensaio em idosos com infarto recente). Preços e efeito do app são premissas. '
               f'Probabilidade de economizar: {br(100 * x["p_economiza"])}%.</div>', unsafe_allow_html=True)

    st.caption(f"Achados da coorte original completa · {br(R['n_alta'])} altas vivas")
    ins = [("Desfecho primário", f"{br(g_('todos', 'Todos', 'cv365'), 1)}% tiveram reinternação cardiovascular registrada "
            f"em 365 dias. Nos primeiros 30 dias, foram {br(g_('todos', 'Todos', 'cv30'), 1)}%."),
           ("Multimorbidade", f"Reinternação CV de {br(g_('multimorb', '1 grupo', 'cv365'), 1)}% (1 grupo) a {br(g_('multimorb', '3+ grupos', 'cv365'), 1)}% (3+ grupos); "
            f"A razão de subdistribuição ajustada foi {hr_('Fine-Gray', 'multimorb_3+ grupos')} (IC 95%), com resultado inconclusivo."),
           (SEM_REG, f"Para reinternação registrada, HR ajustado {hr_('Cox causa', 'entrada_' + SEM_REG)} (IC 95%). "
            "Entre os já elegíveis à Nexus na alta, o HR foi 0,94 (0,78–1,14)."),
           ("Transição do cuidado", f"{br(R['pct_ator90'], 1)}% tinham registro mensal de dispensação de atorvastatina pela APAC "
            "na janela pós-alta. Oportunidade para reconciliação "
            "medicamentosa, orientação farmacêutica e seguimento precoce.")]
    destaques(ins)

# ---------------------------------------------------------------- ENTREGA A
else:
    c = colunas("pergunta_fluxo", [1.2, 1])
    with c[0]:
        p = painel("picot", "Pergunta estruturada (PICOT)")
        picot = [("P", f"Adultos da Nexus com primeira AIH de angioplastia ou cirurgia de revascularização identificada desde 2022 "
                       f"e admissão índice de 01/01/2023 a 30/09/2024. Foram {br(R['n_indice'])} internações índice e "
                       f"{br(R['n_alta'])} altas vivas elegíveis."),
                 ("E", f"Ausência de registro prévio nas bases analisadas ({br(R['pct_tardia'], 1)}%) e 2 ou 3+ grupos "
                       f"cardiometabólicos registrados até a alta. {DEFINICAO_REGISTRO}"),
                 ("C", "Algum registro prévio nas bases analisadas e 1 grupo de doenças, respectivamente."),
                 ("O", "Primeira reinternação cardiovascular registrada, definida por nova AIH com CID-10 principal I00–I99. "
                       "Óbito hospitalar registrado foi analisado como evento competitivo."),
                 ("T", "365 dias após a alta (seguimento até 09/2025).")]
        p.markdown('<table class="picot">' + "".join(f'<tr><td class="k">{k}</td><td>{v}</td></tr>' for k, v in picot) + "</table>", unsafe_allow_html=True)
        p.caption("A coorte original inclui alguns procedimentos valvares combinados. A janela observável de procedimentos começa em 2022.")
    with c[1]:
        p = painel("fluxo", "Fluxo de seleção da coorte")
        fl = D["fluxo"].copy()
        rot = ["Nexus Cardiometabólico", "Com AIH 2022–2025", "Com AIH de procedimento coronário", "1º procedimento 01/2023–09/2024",
               "Adultos (coorte índice)", "Alta viva (população de análise)"]
        total = fl.pacientes.max()
        etapas = "".join(
            f'<li><div class="rotulo-valor"><span>{escape(etapa)}</span><strong>{br(pacientes)}</strong></div>'
            f'<div class="trilho" aria-hidden="true"><span style="width:{100 * pacientes / total:.2f}%"></span></div></li>'
            for etapa, pacientes in zip(rot, fl.pacientes)
        )
        p.html(f'<ol class="fluxo" role="list">{etapas}</ol>')
        p.markdown('<div class="nota">Exclusões: 1º procedimento em 2022 (12.677); após 09/2024, sem 12 meses de seguimento (15.099); óbito na internação índice (292); alta após 09/2024 (239). Sem duplicidade de paciente ou de AIH.</div>', unsafe_allow_html=True)

    c = colunas("metodos_associacoes", [1, 1.2])
    with c[0]:
        p = painel("met", "Dados e métodos")
        p.markdown("""
- **Base:** coorte Nexus Cardiometabólico (Precision Data), 6 arquivos Parquet com SIH/SUS e SIA/SUS de 2022–2025; origem e qualidade auditadas (hash, duplicidades, outliers).
- **Índice** · A primeira AIH elegível foi selecionada por nove códigos SIGTAP em qualquer linha da AIH. Empates de data foram resolvidos pelo menor identificador de AIH.
- **Desfecho primário** · Primeira nova AIH com CID-10 principal I00–I99, a partir do dia seguinte à alta e até o dia 365.
- **Modelos** · Cox de causa específica e análise da subdistribuição com óbito hospitalar registrado como evento competitivo. As exposições foram ajustadas entre si e por idade, sexo, região, tipo de procedimento, diabetes, insuficiência cardíaca, diálise e internação prévia.
- **Óbito no indicador descritivo** · AIH com registro de óbito iniciada após a alta índice e dentro de 365 dias. A convenção exata do tempo de óbito nos modelos requer o script de origem dos agregados.
""")
    with c[1]:
        p = painel("hr", "Associações ajustadas")
        modelos = {"Cox · reinternação": ("Cox causa específica", "HR"),
                   "Fine-Gray · reinternação": ("Fine-Gray", "Razão de subdistribuição"),
                   "Cox · óbito hospitalar": ("Cox – óbito", "HR")}
        modelo = p.radio("Modelo", list(modelos), horizontal=True, key="modelo_associacao")
        prefixo, medida = modelos[modelo]
        hr = D["hr"][D["hr"].modelo.str.startswith(prefixo)].copy()
        if prefixo == "Fine-Gray":
            hr = hr[hr["termo"] != "entrada_" + SEM_REG]
        hr["exposicao"] = hr.termo.str.removeprefix("multimorb_").str.removeprefix("entrada_")
        hr["eixo"] = hr.exposicao.replace({SEM_REG: "Sem registro<br>prévio"})
        fig = go.Figure(go.Scatter(
            x=hr.HR, y=hr.eixo, mode="markers",
            marker=dict(color=[VERMELHO if limite > 1 else NAVY for limite in hr.ic_inf], size=10),
            error_x=dict(type="data", symmetric=False, array=hr.ic_sup - hr.HR,
                         arrayminus=hr.HR - hr.ic_inf, color=NAVY2),
            text=[f"{escape(exposicao)}<br>{medida} {br(hr_val, 2)} (IC 95% {br(inf, 2)}–{br(sup, 2)})"
                  for exposicao, hr_val, inf, sup in zip(hr.exposicao, hr.HR, hr.ic_inf, hr.ic_sup)],
            hoverinfo="text",
        ))
        fig.add_vline(x=1, line_dash="dash", line_color="#999")
        fig.update_layout(height=195, margin=dict(l=10, r=20, t=10, b=12), plot_bgcolor="#fff",
                          paper_bgcolor="#fff", font=dict(color=NAVY, size=12))
        fig.update_xaxes(type="log", range=[np.log10(0.5), np.log10(4.5)], tickvals=[0.5, 1, 2, 4],
                         gridcolor="#eef1f5", automargin=True)
        fig.update_yaxes(autorange="reversed", automargin=True)
        p.caption(f"{medida} ajustada · escala logarítmica" if medida != "HR" else "HR ajustado · escala logarítmica")
        p.plotly_chart(fig, config=CFG, key="g_hr")
        estimativas = hr.assign(
            estimativa=hr.HR.map(lambda valor: br(valor, 2)),
            intervalo=[f"{br(inf, 2)}–{br(sup, 2)}" for inf, sup in zip(hr.ic_inf, hr.ic_sup)],
        )
        tabela(p, estimativas[["exposicao", "estimativa", "intervalo"]].set_axis(
            ["Exposição", medida, "IC 95%"], axis=1), f"Estimativas ajustadas · {prefixo}", "estimativas")
        p.caption("Referências: 1 grupo de doenças e algum registro prévio nas bases analisadas. O teste de riscos "
                  "proporcionais indicou variação no tempo para multimorbidade e reinternação. O HR de Cox resume o período.")
        p.caption("Fine-Gray estima a razão de subdistribuição. Para 3+ grupos, o IC 95% da estimativa de reinternação inclui 1.")

    p = painel("tab", "Trajetória em 12 meses · resultados brutos")
    t = desc[desc.variavel.isin(["todos", "entrada", "multimorb", "procedimento"])].copy()
    t = t[["grupo", "pacientes", "nova_rvm", "ev_cor", "cv30", "cv365", "ob365", "custo365"]]
    for coluna in ["nova_rvm", "ev_cor", "cv30", "cv365", "ob365"]:
        t[coluna] = t[coluna].map(lambda valor: br(valor, 1) + "%")
    t["pacientes"] = t.pacientes.map(br)
    t["custo365"] = t.custo365.map(br)
    t.columns = ["Grupo", "Pacientes", "Nova revasc.", "Evento coronário", "Reint. CV em 30 d", "Reint. CV em 365 d",
                 "Óbito hospitalar", "Valor das AIHs (R$)"]
    tabela(p, t, "Trajetória em 12 meses", "densa")
    p.caption("O valor médio das AIHs por paciente inclui internações por todas as causas.")

    p = painel("val", "Validação temporal dos modelos")
    p.caption("Modelos ajustados em 2023 e testados de janeiro a setembro de 2024.")
    v = D["val"][D["val"].amostra.str.startswith("Validação")].copy()
    v["Desfecho"] = v.desfecho.map(OUTC)
    v["pacientes"] = v.pacientes.map(br)
    for coluna in ["observado_pct", "previsto_pct"]:
        v[coluna] = v[coluna].map(lambda valor: br(valor, 2) + "%")
    for coluna in ["O_E", "AUC"]:
        v[coluna] = v[coluna].map(lambda valor: br(valor, 2))
    tabela(p, v[["Desfecho", "pacientes", "observado_pct", "previsto_pct", "O_E", "AUC"]].set_axis(
        ["Desfecho", "Pacientes", "Observado", "Previsto", "O/E", "AUC"], axis=1), "Validação temporal", "validacao")
    p.caption("Calibração boa. Discriminação modesta para eventos e melhor para óbito hospitalar.")

    with st.expander("Metodologia e checagens da coorte original"):
        st.markdown("**Registro prévio**")
        st.caption(DEFINICAO_REGISTRO + " A data do SIA representa o primeiro dia da competência mensal, "
                   "e a regra oficial pode incluir o mês da internação índice.")
        tabela(st, pd.DataFrame([
            ("Sem registro", "3.270", "14.702"),
            ("Com registro", "916", "6.045"),
        ], columns=["Histórico cardiometabólico antes de 2022", "Sem SIA BI/AM/AQ", "Com SIA BI/AM/AQ"]),
               "Registro prévio", "auditoria")
        st.caption("Pela regra oficial, 3.270 de 24.933 eram classificados sem registro prévio. Com 12 competências "
                   "completas anteriores ao mês índice, foram 5.664 com BI/AM/AQ e 4.682 com todas as sub-bases SIA.")
        st.markdown("**Primeira reinternação cardiovascular registrada**")
        tabela(st, pd.DataFrame([
            ("A partir do dia seguinte à alta", "2.355 / 24.933 (9,4%)", "6.570 / 24.933 (26,4%)"),
            ("A partir de dois dias após a alta", "1.734 / 24.933 (7,0%)", "6.076 / 24.933 (24,4%)"),
            ("Regra oficial, excluindo dia seguinte em outro CNES", "2.335 / 24.933 (9,4%)", "6.555 / 24.933 (26,3%)"),
        ], columns=["Regra", "Até 30 dias", "Até 365 dias"]), "Primeira reinternação cardiovascular", "auditoria")
        st.markdown("**Elegibilidade à Nexus na alta**")
        st.caption("Na sensibilidade com dois dias de registro separados por pelo menos 90 dias, 10.551 de 24.933 "
                   "já preenchiam o critério na alta. Nesse subconjunto, o HR ajustado da ausência de registro prévio "
                   "foi 0,94 (IC 95% 0,78–1,14). A regra de 90 dias é a convenção dessa análise de sensibilidade.")
        st.caption("O guia da Nexus descreve três meses. Adicionar três meses à primeira data dá 10.523 elegíveis. "
                   "Contar três mudanças de mês dá 10.604. O algoritmo de seleção da organizadora ainda precisa ser confirmado.")
        st.caption("Fonte das sensibilidades ajustadas: double check da equipe. As contagens de registro prévio e "
                   "de reinternação apresentadas aqui foram conferidas nos Parquet.")

    with st.expander("Abstract da Entrega A"):
        st.markdown((RAIZ / "docs" / "abstract.md").read_text(encoding="utf-8"))

    blocos = [("Limitações", "Óbito só hospitalar (sem SIM); medicamento só pela APAC (sem atenção básica nem Farmácia Popular), e dispensação não é uso; "
               "procedimentos fora da janela observada, possíveis transferências e critérios de inclusão da Nexus que podem utilizar registros posteriores à alta."),
              ("Implicações para pacientes, serviços e SUS", "A frequência de reinternação no primeiro mês sustenta avaliar uma estratégia de contato precoce "
               "e coordenação entre hospital e atenção primária. O benefício de uma intervenção pós-alta ainda precisa ser avaliado."),
              ("Próximos passos", "Linkage com o SIM (mortalidade total) e com a atenção básica; sensibilidade sem possíveis transferências e sem procedimento valvar associado; "
               "persistência de atorvastatina nesta coorte; validação externa; piloto do monitoramento digital de adesão.")]
    destaques(blocos)

st.markdown(f'<div class="nota" style="margin-top:0.8rem">{FONTE} Resultados agregados; grupos com menos de 10 pacientes suprimidos.</div>', unsafe_allow_html=True)
