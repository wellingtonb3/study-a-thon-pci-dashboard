"""Regras do guia da base (p. 35) traduzidas em views e funções reutilizáveis."""
import pandas as pd

MIN_CELULA = 10

# Uma linha por internação (AIH): o SIH ocupa várias linhas por atendimento_id.
INTERNACOES_SQL = """
CREATE OR REPLACE VIEW internacoes AS
SELECT
    atendimento_id,
    any_value(patient_id)                         AS patient_id,
    min(dt_atend)                                 AS dt_internacao,
    max(dt_saida_inter)                           AS dt_saida,
    arg_max(cidpri, val_tot_internacao)           AS cidpri,
    arg_max(nm_cidpri, val_tot_internacao)        AS nm_cidpri,
    arg_max(grupo_cardiometabolico, val_tot_internacao) AS grupo_cardiometabolico,
    arg_max(sp_procrea, val_tot_internacao)       AS proc_principal,
    arg_max(nm_sp_procrea, val_tot_internacao)    AS nm_proc_principal,
    arg_max(nm_grupo_sp_procrea, val_tot_internacao) AS nm_grupo_proc_principal,
    max(qt_diarias)                               AS qt_diarias,
    max(qt_diarias_uti)                           AS qt_diarias_uti,
    max(val_tot_internacao)                       AS valor,
    bool_or(morte IS NOT NULL AND morte <> 'Sem óbito') AS obito,
    any_value(nu_idade)                           AS idade,
    any_value(nm_sexo)                            AS sexo,
    any_value(uf_residencia)                      AS uf_residencia,
    any_value(nm_estado_instituicao)              AS estado_instituicao,
    any_value(nm_regiao_instituicao)              AS regiao_instituicao
FROM eventos
WHERE base = 'sih_sp'
GROUP BY atendimento_id
"""

# Peso/altura: texto com zeros, repetições e unidades trocadas.
# Régua do guia: peso 20–300 kg, altura 100–230 cm. Altura < 3 assume metros.
IMC_SQL = """
CREATE OR REPLACE VIEW imc AS
WITH bruto AS (
    SELECT patient_id, competencia,
           TRY_CAST(replace(trim(am_peso), ',', '.') AS DOUBLE)   AS peso,
           TRY_CAST(replace(trim(am_altura), ',', '.') AS DOUBLE) AS altura
    FROM peso_altura
), norm AS (
    SELECT patient_id, competencia, peso,
           CASE WHEN altura > 0 AND altura < 3 THEN altura * 100 ELSE altura END AS altura_cm
    FROM bruto
)
SELECT DISTINCT patient_id, competencia, peso, altura_cm,
       round(peso / pow(altura_cm / 100, 2), 1) AS imc
FROM norm
WHERE peso BETWEEN 20 AND 300 AND altura_cm BETWEEN 100 AND 230
  AND peso / pow(altura_cm / 100, 2) BETWEEN 10 AND 80
"""


def criar_views(con):
    con.execute(INTERNACOES_SQL)
    con.execute(IMC_SQL)


def meses_entre(col_ini: str, col_fim: str) -> str:
    """Intervalo em meses (SIA tem data mensal, sempre dia 1)."""
    return f"date_diff('month', {col_ini}, {col_fim})"


def suprimir(df: pd.DataFrame, cols_contagem, minimo: int = MIN_CELULA) -> pd.DataFrame:
    """Substitui contagens < minimo (e > 0) por '<10' para divulgação."""
    out = df.copy()
    if isinstance(cols_contagem, str):
        cols_contagem = [cols_contagem]
    for c in cols_contagem:
        pequeno = (out[c] > 0) & (out[c] < minimo)
        out[c] = out[c].map(lambda v: f"{int(v)}" if v == v else "").where(~pequeno, f"<{minimo}")
    return out


def checar_supressao(df: pd.DataFrame, cols_contagem, minimo: int = MIN_CELULA) -> None:
    """Falha se alguma célula publicável tiver entre 1 e minimo-1 pessoas."""
    if isinstance(cols_contagem, str):
        cols_contagem = [cols_contagem]
    for c in cols_contagem:
        num = pd.to_numeric(df[c], errors="coerce")
        n = int(((num > 0) & (num < minimo)).sum())
        if n:
            raise ValueError(f"{n} células com <{minimo} em '{c}': use suprimir() antes de publicar")


CITACAO = ("Fonte: Precision Data, coorte Nexus Cardiometabólico (SIH/SUS e SIA/SUS, DATASUS), 2022–2025. "
           "Oliveira JCB et al. Pharmacoepidemiol Drug Saf. 2026;35(6):e70391. doi:10.1002/pds.70391")


def reinternacao_sql(filtro_indice: str = "TRUE", janelas=(30, 90)) -> str:
    """Primeira internação índice por paciente (que satisfaz o filtro) e desfechos após a alta.
    Só conta como índice quem recebeu alta vivo e tem seguimento completo até 31/12/2025."""
    cols = ",\n    ".join(
        f"bool_or(p.dt_internacao > i.dt_saida AND p.dt_internacao <= i.dt_saida + INTERVAL {j} DAY) AS reint_{j}d"
        for j in janelas)
    obitos = ",\n    ".join(
        f"bool_or(p.obito AND p.dt_internacao > i.dt_saida AND p.dt_internacao <= i.dt_saida + INTERVAL {j} DAY) AS obito_hosp_{j}d"
        for j in janelas)
    return f"""
WITH ind AS (
    SELECT * FROM (
        SELECT *, row_number() OVER (PARTITION BY patient_id ORDER BY dt_internacao, atendimento_id) rn
        FROM internacoes WHERE {filtro_indice}
    ) WHERE rn = 1
)
SELECT i.*,
    {cols},
    {obitos}
FROM ind i
LEFT JOIN internacoes p ON p.patient_id = i.patient_id AND p.atendimento_id <> i.atendimento_id
WHERE NOT i.obito AND i.dt_saida <= DATE '2025-12-31' - INTERVAL {max(janelas)} DAY
GROUP BY ALL
"""


def faixa_etaria_sql(col: str = "idade") -> str:
    return (f"CASE WHEN {col} < 50 THEN '18–49' WHEN {col} < 65 THEN '50–64' "
            f"WHEN {col} < 80 THEN '65–79' WHEN {col} < 130 THEN '80+' END")


def publicar(df: pd.DataFrame, cols_n, cols_pct=(), minimo: int = MIN_CELULA) -> pd.DataFrame:
    """Suprime contagens < minimo e apaga percentuais/taxas da mesma linha."""
    cols_n = [cols_n] if isinstance(cols_n, str) else list(cols_n)
    pequeno = pd.Series(False, index=df.index)
    for c in cols_n:
        pequeno |= (df[c] > 0) & (df[c] < minimo)
    out = suprimir(df, cols_n, minimo)
    for c in cols_pct:
        out[c] = out[c].astype(object).where(~pequeno, None)
    return out


REGIAO_SQL = """CASE
  WHEN {c} IN ('AC','AM','AP','PA','RO','RR','TO') THEN 'Norte'
  WHEN {c} IN ('AL','BA','CE','MA','PB','PE','PI','RN','SE') THEN 'Nordeste'
  WHEN {c} IN ('DF','GO','MS','MT') THEN 'Centro-Oeste'
  WHEN {c} IN ('ES','MG','RJ','SP') THEN 'Sudeste'
  WHEN {c} IN ('PR','RS','SC') THEN 'Sul' END"""

GRUPOS_COLS = ["teve_e10_e14", "teve_e65_e68", "teve_k760", "teve_k758", "teve_e282", "teve_i00_i02",
               "teve_i05_i09", "teve_i10_i15", "teve_i20_i25", "teve_i30_i52", "teve_i60_i69", "teve_i70_i79",
               "teve_i80_i89", "teve_i95_i99"]


def criar_base_pacientes(con):
    """pac: pacientes com faixa etária, região e nº de grupos cardiometabólicos."""
    soma = " + ".join(f"{c}::INT" for c in GRUPOS_COLS)
    con.execute(f"""
    CREATE OR REPLACE TABLE pac AS
    SELECT patient_id, sexo, idade_indice, uf_residencia, {REGIAO_SQL.format(c='uf_residencia')} AS regiao,
           {faixa_etaria_sql('idade_indice')} AS faixa, {soma} AS n_grupos,
           n_grupos_cardiometabolicos_distintos_antes_2022 AS n_grupos_antes_2022,
           {', '.join(GRUPOS_COLS)}
    FROM pacientes WHERE idade_indice BETWEEN 18 AND 120""")


def poisson_rr(df: pd.DataFrame, desfecho: str, exposicao: str, ref, covars, tempo: str) -> pd.DataFrame:
    """Razão de taxas (Poisson com offset) em dados agregados; IC 95% robusto."""
    import numpy as np
    import statsmodels.formula.api as smf
    d = df[df[tempo] > 0].copy()
    termos = [f"C({exposicao}, Treatment(reference={ref!r}))"] + [f"C({c})" for c in covars]
    m = smf.glm(f"{desfecho} ~ " + " + ".join(termos), data=d, family=__import__("statsmodels.api").api.families.Poisson(),
                offset=np.log(d[tempo])).fit(cov_type="HC0")
    ci = m.conf_int()
    linhas = [i for i in m.params.index if i.startswith(f"C({exposicao}")]
    return pd.DataFrame({
        exposicao: [i.split("[T.")[1].rstrip("]") for i in linhas],
        "RR_ajustada": np.exp(m.params[linhas]).round(2).values,
        "IC95_inf": np.exp(ci.loc[linhas, 0]).round(2).values,
        "IC95_sup": np.exp(ci.loc[linhas, 1]).round(2).values,
    })
