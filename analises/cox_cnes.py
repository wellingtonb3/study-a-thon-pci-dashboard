"""Sensibilidade do Cox de reinternação ao agrupamento pelo CNES índice.

Executar com DuckDB, pandas, NumPy e statsmodels. Os dados individuais
permanecem em memória. A saída contém somente estimativas agregadas.
"""
import argparse
from pathlib import Path
import sys

import duckdb
import numpy as np
import pandas as pd
from statsmodels.duration.hazard_regression import PHReg

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
from nexus.regras import INTERNACOES_SQL, REGIAO_SQL, faixa_etaria_sql

CODIGOS = ("0406030030", "0406030022", "0406010935", "0406030049", "0406030014",
           "0406010927", "0406010951", "0406010943", "0406010811")


def reconstruir(pasta):
    con = duckdb.connect()
    con.read_parquet(str(pasta / "eventos_*.parquet")).create_view("eventos")
    con.read_parquet(str(pasta / "pacientes.parquet")).create_view("cadastro")
    con.execute(INTERNACOES_SQL.replace("CREATE OR REPLACE VIEW", "CREATE TEMP TABLE"))
    con.execute("""
        CREATE TEMP TABLE candidatos AS
        SELECT atendimento_id, min(nullif(trim(coduni), '')) AS cnes,
               bool_or(proc_id LIKE '040601%') AS cirurgia,
               bool_or(proc_id = '0406030049') AS primaria
        FROM eventos WHERE base = 'sih_sp' AND proc_id IN (SELECT unnest(?))
        GROUP BY atendimento_id
    """, [list(CODIGOS)])
    con.execute("""
        CREATE TEMP TABLE indice AS
        WITH primeiro AS (
            SELECT i.*, c.* EXCLUDE (atendimento_id)
            FROM internacoes i JOIN candidatos c USING (atendimento_id)
            QUALIFY row_number() OVER (
                PARTITION BY patient_id ORDER BY dt_internacao, atendimento_id) = 1
        )
        SELECT primeiro.* FROM primeiro JOIN cadastro USING (patient_id)
        WHERE cadastro.idade_indice BETWEEN 18 AND 120 AND NOT obito
            AND dt_internacao BETWEEN DATE '2023-01-01' AND DATE '2024-09-30'
            AND dt_saida <= DATE '2024-09-30'
    """)
    frame = con.sql(f"""
        WITH historia AS (
            SELECT i.patient_id, count(DISTINCT e.grupo_cardiometabolico) AS grupos,
                bool_or(e.base IN ('sia_bi','sia_am','sia_aq') AND
                    e.dt_atend BETWEEN i.dt_internacao - 365 AND i.dt_internacao - 1) AS sia,
                bool_or(e.grupo_cardiometabolico = 'E10-E14') AS dm,
                bool_or(e.cidpri LIKE 'I50%' AND e.dt_atend < i.dt_internacao) AS ic,
                bool_or(e.base = 'sia_at' AND e.dt_atend < i.dt_internacao) AS dialise
            FROM indice i JOIN eventos e ON i.patient_id=e.patient_id AND e.dt_atend <= i.dt_saida
            GROUP BY i.patient_id
        ), trajetoria AS (
            SELECT i.patient_id,
                count(*) FILTER (WHERE h.dt_internacao BETWEEN i.dt_internacao-365 AND i.dt_internacao-1) > 0 AS int12,
                min(h.dt_internacao-i.dt_saida) FILTER (WHERE h.cidpri LIKE 'I%' AND h.dt_internacao>i.dt_saida) AS cv,
                min(least(365, h.dt_saida-i.dt_saida)) FILTER (WHERE h.obito AND
                    h.dt_internacao BETWEEN i.dt_saida+1 AND i.dt_saida+365 AND h.dt_saida IS NOT NULL) AS morte
            FROM indice i LEFT JOIN internacoes h ON i.patient_id=h.patient_id AND h.atendimento_id<>i.atendimento_id
            GROUP BY i.patient_id
        )
        SELECT i.cnes, t.cv, t.morte, t.int12,
            (c.n_datas_evento_cardiometabolico_antes_2022=0 AND NOT h.sia) AS sem_registro,
            h.grupos=2 AS dois_grupos, h.grupos>=3 AS tres_mais, coalesce(h.dm,false) AS dm, coalesce(h.ic,false) AS ic, h.dialise,
            {faixa_etaria_sql('c.idade_indice')} AS faixa, c.sexo,
            {REGIAO_SQL.format(c='c.uf_residencia')} AS regiao,
            CASE WHEN i.cirurgia THEN 'Cirurgia' WHEN i.primaria THEN 'Primária' ELSE 'Angioplastia' END AS procedimento
        FROM indice i JOIN cadastro c USING (patient_id)
            JOIN historia h USING (patient_id) JOIN trajetoria t USING (patient_id)
    """).df()
    con.close()
    return frame


def estimar(frame):
    cv = frame.pop("cv").fillna(366)
    morte = frame.pop("morte").fillna(366)
    tempo = np.minimum(cv, morte).clip(upper=365)
    evento = (cv <= 365) & (cv <= morte)
    totais = (len(frame), int(evento.sum()), int(frame.sem_registro.sum()),
              int(frame.dois_grupos.sum()), int(frame.tres_mais.sum()))
    if totais != (24933, 6570, 3270, 5318, 1123):
        raise ValueError(f"Reconstrução divergente da coorte oficial: {totais}")

    if int((morte < cv).where(morte <= 365, False).sum()) != 233:
        raise ValueError("Número de óbitos competitivos divergente da auditoria.")

    cnes = frame.pop("cnes")
    inclusao = cnes.notna()
    if frame.loc[inclusao].isna().any().any():
        raise ValueError("Covariáveis com dados ausentes no recorte com CNES.")
    x = pd.get_dummies(frame.loc[inclusao], columns=["faixa","sexo","regiao","procedimento"],
                       drop_first=True, dtype=float).astype(float)
    modelo = PHReg(tempo[inclusao].astype(float), x, status=evento[inclusao].astype(int), ties="breslow")
    fit = modelo.fit(groups=cnes[inclusao].to_numpy())
    ci_conv = np.exp(modelo.fit().conf_int())
    ci = np.exp(fit.conf_int())
    if not np.isfinite(ci).all():
        raise ValueError("Intervalos não finitos.")
    resultados = pd.DataFrame({"termo": x.columns, "HR": np.exp(fit.params),
                               "ic_inf": ci[:, 0], "ic_sup": ci[:, 1],
                               "ic_inf_conv": ci_conv[:, 0], "ic_sup_conv": ci_conv[:, 1]})
    resultados = resultados[resultados.termo.isin(["sem_registro","dois_grupos","tres_mais"])].copy()
    resultados["pacientes"] = inclusao.sum()
    resultados["eventos"] = evento[inclusao].sum()
    resultados["hospitais"] = cnes.nunique()
    return resultados


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dados", type=Path)
    parser.add_argument("--saida", type=Path)
    args = parser.parse_args()
    resultado = estimar(reconstruir(args.dados))
    print(resultado.to_string(index=False))
    if args.saida:
        resultado.to_csv(args.saida, index=False, float_format="%.6f")
