# Do evento agudo à prevenção secundária no SUS — dashboard

Study-a-thon Dasa Brasil 2026. Coorte Nexus Cardiometabólico (SIH/SUS e SIA/SUS), adultos após a 1ª angioplastia ou revascularização coronária.

- Rodar: `pip install -r requirements.txt && streamlit run dashboard/pci_app.py` (Entregas A e B, logo Syrya; versão anterior em `dashboard/pci_app_v1.py`)
- Streamlit Community Cloud: arquivo principal `dashboard/pci_app.py`.
- Dados apenas agregados; o app suprime grupos com menos de 10 pacientes. Manter o repositório privado.

Fonte: Oliveira JCB et al. Pharmacoepidemiol Drug Saf. 2026;35(6):e70391. doi:10.1002/pds.70391

## Materiais de submissão

- [Resumo científico](docs/abstract.md) e [decisões da auditoria](docs/auditoria-coorte.md).
- Checklist RECORD/STROBE preenchido em [PDF](docs/checklist-record-strobe.pdf) e [texto](docs/checklist-record-strobe.md).
- A sensibilidade por hospital usa os Parquet locais. Com DuckDB, pandas, NumPy e statsmodels instalados, rode `python analises/cox_cnes.py ../dados`. A opção `--saida arquivo.csv` grava apenas as estimativas agregadas. O painel lê o CSV já calculado.
