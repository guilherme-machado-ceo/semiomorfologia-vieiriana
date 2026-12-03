# Vertical Jurídico — LGPD

Esta vertical é uma demonstração experimental de inteligência documental para o recorte dos artigos 37 a 51 da Lei nº 13.709/2018 (LGPD). Ela organiza **propostas de obrigações** produzidas por modelos de linguagem e as associa aos dispositivos e trechos registrados.

## Fonte e escopo

- Texto compilado registrado em `lgpd-arts-37-51.txt`.
- Metadados de fonte, coleta e SHA-256 em `fonte.json`.
- Recorte: artigos 37 a 51, incluindo dispositivos derivados presentes no arquivo-fonte.
- Anotações ativas em `anotacoes/*.json`; versões históricas ficam fora do processamento ativo.
- Decisões de curadoria registradas em `curadoria/curadoria.json`.

O SHA-256 identifica os bytes do texto extraído registrado. Ele não comprova autenticidade da origem. A data de coleta e sua origem são apresentadas apenas conforme os metadados disponíveis.

## Procedimento e limites

O gerador `scripts/gerar_obrigacoes.py` confere se os trechos G, S e C existem literalmente no dispositivo indicado e se os papéis estão contidos nos trechos. Registros que falham são descartados. A conferência literal mostra que o trecho existe no dispositivo; não comprova que a interpretação está correta.

A tabela é ferramenta de apoio à leitura. As propostas não são obrigações juridicamente validadas, não afirmam cumprimento ou descumprimento da lei e não constituem aconselhamento jurídico. Na dúvida, prevalece o texto oficial. Não há registro de validação jurídica especializada neste conjunto.

As decisões registradas são decisões de curadoria do projeto sobre classificações de determinados dispositivos. Elas não equivalem a revisão jurídica especializada e não representam uma adjudicação individual de cada proposta. A classificação pode ter origem em uma decisão de curadoria ou na regra padrão do gerador, sem alteração do valor substantivo da classe.

## Compatibilidade histórica

Os campos legados `validacao`, `validacao_humana` e `validadas_por_humano`, quando presentes, são preservados para compatibilidade. Eles não constituem fundamento para selos, badges ou contadores de aprovação.

A [ADR-0001](../../docs/ADR-0001-garantia-por-processo.md) está aceita. A [ADR-0002](../../docs/ADR-0002-governanca-ia-auditabilidade.md) permanece proposta. Manifestos, verificador independente e evidence packs são etapas futuras e não integram esta vertical.

## Aviso jurídico canônico

Ferramenta de apoio à leitura. As propostas de obrigações vêm de modelos de linguagem e são submetidas ao procedimento de conferência literal contra o dispositivo. A conferência literal não comprova que a interpretação está correta. A classificação de determinados dispositivos foi decidida pela curadoria do projeto, que não equivale a revisão jurídica especializada. A tabela não é uma lista de obrigações juridicamente validadas, não afirma cumprimento ou descumprimento da lei e não constitui aconselhamento jurídico. Na dúvida, prevalece o texto oficial. Não há registro de validação jurídica especializada neste conjunto.
