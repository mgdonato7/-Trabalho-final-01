# Alunos do Ensino Médio em Cursos Técnicos

## Como rodar
    pip install -r requirements.txt
    streamlit run app.py

## Organização
- `app.py`: interface (classe `Aplicacao`)
- `educacao/`: classes de domínio, leitores de arquivo, modelos e visualização
- `dados/`: CSVs, mapa e `fontes.csv`
- `exemplos/`: arquivos para testar o envio
- `diagrama_classes.png` (código em `diagrama_classes.mmd`)

## Dados
| Dado | Ano | Fonte |
|---|---|---|
| % em curso técnico (rede pública) | 2024 | [Inep, Censo Escolar](https://www.gov.br/inep/pt-br/centrais-de-conteudo/noticias/censo-escolar/ensino-medio-matriculas-em-educacao-profissional-e-tecnologica-avancam) |
| Ideb do ensino médio (rede estadual) | 2023 | Inep, lista publicada pelo [Terra](https://www.terra.com.br/noticias/educacao/ideb-onde-estao-as-melhores-escolas-publicas-de-ensino-medio,5c8094595ab2ad761a1cbd9be3e378fdwgp77goa.html) |
| Renda domiciliar per capita | 2024 | IBGE (PNAD Contínua), tabela publicada pelo [Movimento Econômico](https://movimentoeconomico.com.br/?p=86442) |
| Malha dos estados | - | [Click That Hood](https://github.com/codeforamerica/click_that_hood), simplificada |

## Modelos
Correlação de Pearson e Spearman; regressão linear múltipla (scikit-learn) com validação leave-one-out.

## Limitações
26 estados (sem DF na base original); anos e redes diferentes entre indicadores; médias regionais simples.
Correlação não indica causa.
