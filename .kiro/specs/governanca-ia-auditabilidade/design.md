# Design — Contrato transversal de auditoria

## Objetivos

- Introduzir contrato comum sem substituir os artefatos existentes.
- Produzir evidência verificável offline.
- Separar integridade, literalidade, estrutura, concordância, semântica e curadoria.
- Permanecer independente de fornecedores.
- Não exigir banco, serviço, GPU ou dependência nova.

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

Os adaptadores leem os contratos atuais e produzem uma representação comum. Os geradores existentes continuam responsáveis pelos artefatos das verticais.

## Componentes

### ManifestBuilder

Responsabilidades:

- receber dados normalizados;
- validar campos obrigatórios;
- separar material e execução;
- produzir representação canônica;
- calcular `material_sha256`;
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

Enquanto não houver matching jurídico, registra `concordance.status = not_computed`.

## Schema `audit-manifest/v1`

```json
{
  "schema_version": "audit-manifest/v1",
  "manifest_id": "sha256:...",
  "material_sha256": "sha256:...",
  "material": {
    "project": "PANVIEIRA",
    "vertical": "humanidades|juridico",
    "process_profile": {
      "profile_id": "panvieira-process/v1",
      "status": "demonstrated|not_demonstrated",
      "checks": []
    },
    "sources": [],
    "annotation_runs": [],
    "manuals": [],
    "validators": [],
    "results": [],
    "outputs": [],
    "assessments": {
      "source_integrity": {},
      "literal_validity": {},
      "structural_validity": {},
      "semantic_validity": {},
      "concordance": {}
    },
    "curation": {
      "status": "...",
      "decisions": [],
      "consulted_opinions": []
    },
    "specialist_reviews": [],
    "limitations": [],
    "extensions": {}
  },
  "execution": {
    "run_id": "...",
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

## Separação entre material e execução

`material` contém fatos derivados das entradas e decisões versionadas. `execution` pode conter horários, duração, plataforma e runtime.

`material_sha256` é calculado apenas sobre `material`. O identificador recomendado para comparação de conteúdo é `material_sha256`, não um `run_id` volátil.

## Canonicalização

A representação canônica usa:

- JSON UTF-8;
- chaves ordenadas;
- separadores fixos;
- rejeição de NaN e Infinity;
- regra explícita de nova linha final.

Os hashes dos artefatos referenciados são calculados sobre seus bytes brutos. O canonicalizador não normaliza silenciosamente o conteúdo das fontes.

## Valores desconhecidos

Valores desconhecidos não são representados por string vazia ou por classificação substantiva padrão.

```json
{
  "status": "unknown",
  "reason": "provider revision was not recorded"
}
```

Estados comuns:

- `known`;
- `unknown`;
- `not_applicable`;
- `not_performed`;
- `not_measured`;
- `not_computed`;
- `abstained`;
- `failed`.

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

Nenhum fornecedor é obrigatório. O schema aceita quantidades variáveis para permanecer reutilizável, mas o validador do perfil `panvieira-process/v1` exige pelo menos dois anotadores de famílias diferentes e registro do cegamento. Se esses controles não forem demonstráveis, o perfil recebe `not_demonstrated`; o manifesto continua descritivo, mas não comprova a garantia da ADR-0001.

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

No MVP, autenticidade pode ser `not_verified`. Assinatura digital e timestamp externo ficam fora do escopo inicial.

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

- canonicalização e hash;
- adulteração de fonte e saída;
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
