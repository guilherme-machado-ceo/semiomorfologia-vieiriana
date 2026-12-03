# Design — Contrato transversal de auditoria

## Objetivos

- Introduzir contrato comum sem substituir os artefatos existentes.
- Produzir evidência verificável offline.
- Separar integridade, literalidade, estrutura, concordância, semântica e curadoria.
- Permanecer independente de fornecedores.
- Não exigir banco, serviço, GPU ou dependência nova.
- Executar engenharia em contexto remote-first autorizado, mantendo o produto offline-first e sem processamento pesado no notebook do fundador.

## Arquitetura proposta

```text
scripts existentes
    │
    ├── adaptador Humanidades
    └── adaptador Jurídico
             │
             ▼
       ManifestBuilder
             │
       audit-manifest/v1
             │
             ▼
       OfflineVerifier
             │
      verification-report.json
```

Os adaptadores e o verificador são componentes locais e offline-first do produto. Desenvolvimento, revisão documental e CI podem executar remotamente como contexto de engenharia; esse contexto não altera os hashes materiais nem se torna uma dependência do produto.

## Componentes

### ManifestBuilder

Responsabilidades:

- receber dados normalizados;
- validar campos obrigatórios;
- separar material e execução;
- produzir representação canônica;
- calcular `material_sha256`, `provenance_sha256` e `manifest_id`;
- gravar sidecar.

Não executa rede e não conhece a lógica científica de G, S ou C.

### OfflineVerifier

Responsabilidades:

- validar `schema_version`;
- localizar arquivos relativos a uma raiz autorizada;
- impedir escape de diretório;
- recalcular hashes;
- verificar referências;
- produzir relatório local;
- retornar códigos de saída previsíveis.

Códigos propostos:

- `0`: íntegro;
- `1`: divergência de integridade;
- `2`: manifesto inválido ou incompatível;
- `3`: artefato ausente;
- `4`: erro operacional.

### Adaptador Humanidades

Extrai dos contratos existentes:

- corpus e revisões;
- manual v3;
- anotadores;
- hashes das entradas;
- auditoria de descartes e alertas;
- matching e métricas de concordância;
- estado de validade semântica.

O adaptador não recalcula matching e não transforma concordância em acurácia.

### Adaptador Jurídico

Extrai:

- corpus LGPD e `fonte.json`;
- anotadores individuais;
- validação literal;
- tipos originais;
- classes e decisões de curadoria;
- ausência atual de matching;
- avisos e limitações jurídicas.

Enquanto não houver matching jurídico, registra `concordance.evidence_status = not_evaluated` e uma razão.

## Schema `audit-manifest/v1`

```json
{
  "schema_version": "audit-manifest/v1",
  "manifest_id": "sha256:<envelope-hash>",
  "material_sha256": "sha256:<material-hash>",
  "provenance_sha256": "sha256:<provenance-hash>",
  "provenance": {
    "sources": [],
    "manuals": [],
    "annotation_origins": [],
    "transformations": [],
    "code_commit": "...",
    "worktree_dirty": false,
    "executed_code_sha256": { "evidence_status": "not_applicable" },
    "rules": [],
    "prompts": [],
    "models_backends_parameters": [],
    "python_major_minor": "3.12",
    "algorithmic_dependencies": []
  },
  "material": {
    "project": "PANVIEIRA",
    "vertical": "humanidades|juridico",
    "process_profile": {
      "profile_id": "panvieira-process/v1",
      "guarantee_status": "demonstrated|not_demonstrated",
      "checks": []
    },
    "annotation_runs": [],
    "validators": [],
    "results": [],
    "outputs": [],
    "assessments": {
      "source_integrity": { "evidence_status": "known" },
      "literal_validity": { "evidence_status": "not_evaluated" },
      "structural_validity": { "evidence_status": "not_evaluated" },
      "semantic_validity": { "evidence_status": "not_evaluated" },
      "concordance": { "evidence_status": "not_evaluated" }
    },
    "curation": {
      "evidence_status": "not_evaluated",
      "decisions": [],
      "consulted_opinions": []
    },
    "specialist_reviews": [],
    "limitations": [],
    "extensions": {}
  },
  "execution": {
    "run_id": "<opaque-individual-run-id>",
    "started_at": "...",
    "finished_at": "...",
    "code": {
      "commit": "...",
      "dirty": false
    },
    "runtime": {
      "python": "...",
      "platform": "...",
      "dependencies": []
    }
  }
}
```

## Identificadores, conteúdo e proveniência

| Campo | Semântica e derivação | Inclui | Exclui |
|---|---|---|---|
| `material_sha256` | `sha256:` seguido do SHA-256 da serialização canônica de `material`. | `project`, `vertical`, `process_profile`, anotações, validadores, resultados, saídas, avaliações, curadoria, revisões especializadas, limitações e extensões versionadas. | `material_sha256`, `provenance_sha256`, `manifest_id`, todo `execution`, bytes de artefatos externos e valores voláteis. |
| `provenance_sha256` | `sha256:` seguido do SHA-256 da serialização canônica de `provenance`. | Identidades e referências de fontes, hashes de bytes processados, manuais, origens de anotação, transformações versionadas, `code_commit`, `worktree_dirty`, `executed_code_sha256`, regras, prompts, modelos/backends/parâmetros, Python major.minor e dependências algorítmicas relevantes. | Os três identificadores, todo `execution`, credenciais, horários de execução e qualquer valor volátil. |
| `run_id` | Identificador opaco único de uma execução individual, gerado no início da execução. | Apenas `execution.run_id`. | Não integra hashes determinísticos e não é usado para deduplicação ou igualdade de conteúdo. |
| `manifest_id` | `sha256:` seguido do SHA-256 do envelope canônico `{schema_version, material_sha256, provenance_sha256}`. | Somente a versão do schema e os dois hashes determinísticos. | O próprio `manifest_id`, `run_id`, `material`, `provenance` e todo `execution`; não é SHA de commit. |

A separação evita autorreferência: nenhum hash inclui seu próprio campo e `manifest_id` inclui somente hashes já calculados. Os hashes de arquivos referenciados cobrem os bytes brutos desses arquivos, não a sua representação JSON.

## Canonicalização

A serialização canônica de `material`, `provenance` e do envelope de `manifest_id` usa JSON UTF-8 sem BOM, chaves ordenadas recursivamente, separadores fixos `,` e `:`, e exatamente um newline final (`\n`). Ela rejeita NaN e Infinity. Metadados de `execution`, inclusive `run_id`, horários, host/SO, patch exato do Python e dependências auxiliares sem impacto algorítmico, não participam dos hashes determinísticos. O commit, estado clean/dirty, Python major.minor e versões das dependências algorítmicas declaradas relevantes pertencem a `provenance`; cópias em `execution`, se mantidas, devem ser coerentes. Para worktree sujo, registrar hash canônico dos caminhos e hashes dos bytes do código relevante efetivamente executado, inclusive arquivos não versionados relevantes, ou `unknown` com razão e limitação explícita de reprodutibilidade. A lista de dependências relevantes deve ser declarada e ordenada por identificador; regras, prompts, manuais, modelos, backends e parâmetros determinísticos integram a proveniência. Não duplicar esses metadados em `material` como identidade de execução; referências materiais estáveis continuam permitidas. Preservar ordem de listas semanticamente ordenadas.

## Estados de evidência

`known` indica disponibilidade, não aprovação. Para validação literal, registrar resultado separado (`passed` ou `failed` quando determinado); somente `evidence_status = known` e `result = passed` autorizam o claim positivo. Ausência de resultado não equivale a aprovação.

Cada campo de evidência usa `evidence_status` com exatamente um destes valores:

- `known`;
- `unknown`;
- `not_applicable`;
- `not_evaluated`;
- `abstained`;
- `failed`.

`not_verified` é um qualificador exclusivo de `origin_authenticity`. `not_demonstrated` é um qualificador exclusivo de `process_profile.guarantee_status`. Nenhum dos dois é valor de `evidence_status`.

Valores desconhecidos não são representados por string vazia ou por classificação substantiva padrão.

```json
{
  "evidence_status": "unknown",
  "reason": "provider revision was not recorded"
}
```

## Modelos e anotadores

`annotation_runs` é uma lista e não um mapa fixo de fornecedores.

Cada entrada pode conter:

- `annotator_id`;
- `family`;
- `provider`;
- `model_id`;
- `model_revision`;
- `artifact`;
- `prompt_ref`;
- `manual_ref`;
- `parameters`;
- `backend`;
- `limitations`.

Nenhum fornecedor é obrigatório. O schema aceita quantidades variáveis para permanecer reutilizável, mas o validador do perfil `panvieira-process/v1` exige pelo menos dois anotadores de famílias diferentes e registro do cegamento. Se esses controles não forem demonstráveis, `process_profile.guarantee_status` recebe `not_demonstrated`; esse qualificador não é um estado de evidência e o manifesto continua descritivo, sem comprovar a garantia da ADR-0001.

## Backend semântico

Quando aplicável:

```json
{
  "backend": {
    "type": "sentence_transformer|hash_bow|tfidf|external|none",
    "model_id": "...",
    "revision": "...",
    "fallback_used": false
  }
}
```

Fallbacks não podem ser silenciosos. O manifesto registra qual backend produziu o resultado.

## Decisões de curadoria

Cada decisão deve possuir:

- `decision_id`;
- `decision_type`;
- `actor_role`;
- `actor_id`, quando publicável;
- `occurred_at`;
- `question`;
- `outcome`;
- `rationale`;
- `affected_result_ids`;
- `affected_source_units`;
- `evidence_refs`;
- `supersedes`.

Uma decisão substituída permanece no histórico. Pareceres de modelos consultados pela curadoria são referências de evidência separadas da decisão; ausência do artefato correspondente é registrada como limitação.

## Revisão especializada opcional

Quando ocorrer, uma revisão especializada é registrada em `specialist_reviews` com:

- `review_id`;
- especialista ou papel publicável;
- escopo revisado;
- conclusão e fundamento;
- referências de evidência;
- limitações;
- decisões e resultados relacionados.

A revisão é uma camada adicional e não substitui anotações, laudos ou curadoria anteriores.

## Eventos e logs

Eventos de execução podem registrar:

- `event_id`;
- `event_type`;
- `status`;
- `occurred_at`;
- `component`;
- `message`;
- `artifact_refs`.

Esses registros não são descritos como imutáveis. Hashes detectam divergência em relação a uma referência, mas não comprovam autenticidade sem âncora externa.

## Integridade e autenticidade

O contrato distingue:

- `integrity`: correspondência entre bytes e hash;
- `origin_authenticity`: existência de evidência de que a fonte veio da origem declarada.

No MVP, `origin_authenticity` pode receber o qualificador `not_verified`, separado de `evidence_status`. Assinatura digital e timestamp externo ficam fora do escopo inicial.

## Segurança e prompt injection

Corpus, documentos, anotações e campos de curadoria são dados não confiáveis.

A implementação:

- não usa `eval`;
- não executa comandos presentes nos documentos;
- não interpola conteúdo em shell;
- não promove instruções do corpus a configuração;
- restringe caminhos à raiz autorizada;
- publica somente campos permitidos.

## Falhas

Devem produzir falha explícita:

- schema desconhecido;
- campo obrigatório ausente;
- hash divergente;
- arquivo ausente;
- referência fora da raiz;
- decisão apontando para ID inexistente;
- classe não definida;
- perfil PANVIEIRA declarado como demonstrado sem dois anotadores de famílias diferentes ou sem registro de cegamento;
- valor secreto em campo público.

Na primeira adoção, a geração de sidecar pode operar em modo `shadow`. A falha do sidecar não altera o artefato legado, mas deve falhar o teste específico da governança. Transformar o manifesto em bloqueio de publicação depende de decisão posterior do fundador.

## Compatibilidade retroativa

- `concordancia.json` e `obrigacoes.json` permanecem inalterados na primeira implementação.
- O manifesto é sidecar.
- Adaptadores leem contratos públicos existentes.
- Campos novos não são injetados nos JSON legados.
- Históricos continuam fora dos globs ativos.

## Evolução de schema

- Mudança incompatível cria `audit-manifest/v2`.
- Campos aditivos opcionais podem permanecer em v1.
- O verificador rejeita versão maior desconhecida.
- Extensões usam namespaces, como `extensions.juridico`.
- Campos desconhecidos podem ser preservados, mas não interpretados.

## Segurança e privacidade

Manifestos públicos usam allowlist.

É proibido registrar:

- tokens;
- chaves;
- cookies;
- cabeçalhos de autenticação;
- dumps de ambiente;
- dados pessoais sem necessidade.

Classificações previstas:

- `public`;
- `internal`;
- `restricted`;
- `personal`;
- `sensitive`.

## Estratégia de testes

- canonicalização, os três hashes determinísticos e a ausência de autorreferência;
- adulteração de fonte e saída;
- mudança apenas de metadados de execução, inclusive `run_id`, host, patch do Python e dependências auxiliares, sem mudança dos hashes determinísticos;
- mesmo material com alteração de commit, código sujo relevante, regra, modelo/backend, parâmetro, Python major.minor ou dependência algorítmica: hash material igual, proveniência e manifest ID diferentes;
- evidência literal `known` com resultado negativo ou ausente não autoriza claim positivo;
- manifesto inválido;
- path traversal;
- múltiplos anotadores;
- valores desconhecidos;
- curadoria com referência inválida;
- execução com rede bloqueada;
- igualdade byte a byte dos artefatos legados;
- adaptadores Humanidades e Jurídico.

## Fora de escopo

- alterações no núcleo matemático;
- matching jurídico novo;
- benchmark semântico;
- assinatura digital;
- banco de dados;
- serviço remoto;
- novas verticais;
- infraestrutura de segurança separada.
