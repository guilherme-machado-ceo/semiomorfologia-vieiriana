# PANV-CORE-SPEC v1.0 — Especificação normativa do núcleo textual PANVIEIRA

| Campo | Valor |
|---|---|
| Versão | 1.0 (baseline da PR #26) |
| Estado | Normativa para os testes desta release |
| Escopo | Instanciação textual dos operadores ABSTRACT, EXPAND, SERIALIZE, CONTRACT (textual e segmentado), composição e circularidade; contratos experimentais de TAP-PAN, CSI e FAME |
| Implementação | `src/semiomorfologia/motor/{tipos_operadores,identificacao,operadores,contract_segmentado,circularidade}.py`; motores `hylomorphism.py`, `mapreduce_engine.py`; `similaridade/{tap_pan,csi,validacao_vetorial}.py`; `avaliacao/fame.py` |
| Fontes teóricas | Preprint PANVIEIRA (DOI 10.5281/zenodo.20367826; §3.3–3.6, §4.1–4.3, §7.3) e `docs/TEORIA.md` §2.1 |
| Governança | Alterações seguem `docs/assurance/PANV-ENGINEERING-GOVERNANCE.md` |

As palavras **DEVE**, **NÃO DEVE** e **PODE** são normativas. Esta especificação não altera o preprint. Onde uma proposição geral não é sustentada pela instanciação textual, ela **delimita o contrato operacional** e remete a questão ao backlog científico (`docs/research/PANV-SCIENTIFIC-BACKLOG.md`).

## 1. Modelo

- **Σ:** cadeias de tokens; um token é uma subcadeia maximal sem espaço (`str.split()`).
- **⊗:** concatenação de sequências de tokens (Def. 4). `compor(S, G, C)` padrão = `f"{S} {G} {C}"`.
- **Fator:** subsequência contígua de tokens. Uma **ocorrência interna** de f em e começa na posição p, com 0 < p e p + |f| < |e|.
- **Chave de comparação:** depende da normalização (§3.4).

## 2. Estados, erros e políticas

### 2.1 Estados de identificação (REQ-CORE-002)

| Estado | Significado | `G` |
|---|---|---|
| `identificado` | exatamente um candidato (ou desempate declarado) | cadeia |
| `ambiguo` | mais de um candidato maximal; nenhum é escolhido | `None` |
| `sem_invariante` | nenhum fator elegível, ou condição de domínio dos dados não satisfeita | `None` |
| `nao_identificavel` | n < 2, instâncias idênticas (Prop. 3) ou G elidido em todas (segmentado) | `None` |

`G is not None` ⇔ `estado == identificado`. Todo resultado DEVE trazer `motivo`. CONTRACT segmentado DEVE trazer `modo = reducao_segmentada`; o textual, `modo = inferencia_textual`.

### 2.2 Entradas inválidas (REQ-CORE-001)

Entradas fora do domínio **DEVEM** lançar `ErroOperador` (subclasse de `ValueError`), sem coerção silenciosa:
- cadeia isolada onde se exige sequência de cadeias;
- elemento não `str`;
- G vazio;
- par que não seja tupla de duas cadeias não vazias;
- índice de permutação não inteiro (inclusive `bool` e `float`);
- normalização, critério ou `exigir_variacao_S` inválidos;
- restrição de 𝒫 não chamável ou que não devolva `bool`;
- `max_iter` não inteiro ou < 1.

Os motores (`MapReduceEngine`, `HylomorphismEngine`) e os componentes experimentais lançam `ValueError` para pares ou sequências malformados. Retorno não `str` de `compor` lança `TypeError`.

### 2.3 Política (`Politica`)

| Campo | Valores | Padrão | Requisito |
|---|---|---|---|
| `normalizacao` | `exata`, `casefold` | `exata` | REQ-CORE-009 |
| `criterio` | `None`, `medial` | `None` | REQ-CORE-006 |
| `exigir_variacao_S` | `True` (Def. 2 estrita), `False` (só Prop. 3) | `True` | REQ-CORE-008 |

A leitura estrita da Def. 2 é **provisória** (decisão D-01 do backlog).

## 3. Identificação de G (CONTRACT textual)

### 3.1 Elegibilidade

Dadas as chaves e₁..eₙ, um fator f é **elegível** se:
- (E1) f tem ocorrência interna em toda instância (Def. 4: Sᵢ e Cᵢ não vazios);
- (E2) sob `exigir_variacao_S`, os prefixos induzidos não são todos iguais (Def. 2). Se alguma instância tem mais de uma ocorrência interna, E2 é considerada satisfeita.

### 3.2 Candidatos e decisão

- **Candidatos:** elegíveis maximais, isto é, nenhum elegível estritamente mais longo os contém (Def. 1, "abstração máxima").
- **Decisão:** um candidato → `identificado`; mais de um → `ambiguo` (com `criterio="medial"`, desempate pelo menor afastamento médio do centro, sobre todas as instâncias; empate → `ambiguo`); nenhum → `sem_invariante`.
- **Pré-condições** (avaliadas antes): n < 2 → `nao_identificavel`; instância sem tokens → `sem_invariante`; todas idênticas → `nao_identificavel` (Prop. 3).

### 3.3 Garantias

- **G-3.3a (universal, REQ-CORE-004):** o resultado é função do multiconjunto de instâncias. *Fundamento:* E1 e E2 são quantificadas universalmente sobre as instâncias (prova do modelo abstrato: `formal/lean/Panvieira.lean`, `quantificador_invariante`). Os fatores enumerados a partir da instância mais curta incluem todos os fatores comuns. Os candidatos são ordenados lexicograficamente.
- **G-3.3b (universal, REQ-CORE-005):** se identificado, G é elegível e é o único candidato.
- **G-3.3c (universal, REQ-CORE-003):** determinismo.
- **Limite:** G identificado é o invariante *definido por E1–E2 e maximalidade*. Não há garantia de coincidência com uma anotação humana ou de modelo; variação morfológica não é reconhecida.

### 3.4 Normalização (REQ-CORE-009)

- `exata`: a chave é o token.
- `casefold`: a chave é `token.strip(pontuação).casefold()`; tokens que ficam vazios são descartados.

Com `casefold`, `G` é devolvido como chave normalizada, e as realizações de superfície ficam em `decomposicoes`. Nenhuma operação aplica normalização implicitamente.

### 3.5 Diferenciadores (REQ-CORE-010)

Se identificado, cada instância recebe uma `Decomposicao`: `unica` (S, G, C de superfície), `multipla` ou `ausente`. `diferenciadores` só existe quando todas são `unica` (preprint §3.3: "preservando os diferenciadores como metadados").

### 3.6 Contrato legado

`extrair_invariante` devolve G, `""` quando não identificado, e lança `InvarianteAmbiguo` quando ambíguo (REQ-CORE-019).

## 4. Operadores

### 4.1 EXPAND (REQ-CORE-012)

| | |
|---|---|
| Domínio | G: cadeia não vazia; pares: sequência não vazia de tuplas (S, C) de cadeias não vazias (Defs. 1, 4) |
| Contradomínio | `ConjuntoExpandido(G, segmentadas, superficies)` |
| Pós-condições | \|superficies\| = \|pares\|; `superficies[i] = compor(Sᵢ, G, Cᵢ)`; `segmentadas[i] = (Sᵢ, G, Cᵢ)`; repetições preservadas |
| Inválidas | `ErroOperador`; retorno não `str` de `compor` → `TypeError` |
| Não promete | distinção das instâncias (Prop. 3) nem recuperabilidade de G: são condições de CONTRACT e de §5 |

Os motores legados (`unfold`, `map_expand`) aceitam S/C vazios por compatibilidade. Seus resultados trazem `diagnostico["S_ou_C_vazio"]` e `garantia_exata = False`.

### 4.2 SERIALIZE (REQ-CORE-013)

| | |
|---|---|
| Domínio | `ConjuntoExpandido` ou sequência de cadeias; `ordem`: `None`, permutação de inteiros ou chave chamável |
| Contradomínio | `Serie(instancias, permutacao, criterio, segmentadas)` |
| Pós-condições | `instancias[k] = origem[permutacao[k]]`; multiconjunto preservado; `restaurar()` = origem; `ordem=None` → identidade (`serializar=list`, preprint §4.3) |
| Invariantes | bijeção (provado no modelo abstrato; verificado exaustivamente para n ≤ 5 e com Z3 para n ≤ 6) |
| Inválidas | índice não inteiro, repetido ou fora do intervalo → `ErroOperador` (sem coerção) |
| Limite | π não realiza elisão de superfície (decisão D-02) |

### 4.3 CONTRACT textual (REQ-CORE-004/005/006/007/008/010)

`contract(serie, politica)` e `contract_texto(instancias, normalizacao, criterio, exigir_variacao_S)` aplicam §3 apenas às superfícies. G nunca é fornecido ao operador.

### 4.4 CONTRACT segmentado (REQ-CORE-011)

| | |
|---|---|
| Domínio | sequência de `InstanciaSegmentada(S, G \| None, C)` |
| Condições | as mesmas do textual: n ≥ 2 e pares (S, C) não todos idênticos (Prop. 3); S e C não vazios (Def. 4); S não constantes sob `exigir_variacao_S` (Def. 2) |
| Decisão | Gs explícitos (chaves) iguais → `identificado`; divergentes → `sem_invariante`; todos elididos → `nao_identificavel` |
| Natureza | **redução**: G é fornecido pela segmentação (`modo = reducao_segmentada`) e NÃO DEVE ser apresentado como descoberta independente |

### 4.5 ABSTRACT (REQ-CORE-014)

| | |
|---|---|
| Domínio | sequência de cadeias; 𝒫: sequência de chamáveis `str → bool`; `Politica` |
| Saída | `ResultadoAbstract(invariante, aceitas, rejeitadas, abstracoes, equivalencia_generica)` |
| Pós-condições | rejeitada ⇔ alguma ρ ∈ 𝒫 devolve `False`; `invariante` = §3 sobre as aceitas; `abstracoes[i]` = realização de G na i-ésima aceita (ou `None`); `equivalencia_generica` ⇔ identificado e todas as realizações têm a mesma chave (Prop. 2) |
| Distinção de CONTRACT | domínio (expressões arbitrárias × série), filtragem por 𝒫 e saída por instância |
| Proibido | substituir G por instância central ou por agrupamento; K-Means é rotulado como *candidato* (preprint §7.3) |

## 5. Composição e circularidade (REQ-CORE-015/016/017)

### 5.1 Definições operacionais (REV-11)

- **Recuperação em um ciclo:** R(G) = CONTRACT(SERIALIZE(EXPAND(G))), classificada como `recuperacao_exata` (R = G em tokens), `recuperacao_distinta` ou `falha_de_identificacao`.
- **Circularidade iterativa:** Gₖ₊₁ = R(Gₖ) até `max_iter`. O desfecho é `ponto_fixo_em_G`, `ponto_fixo_distinto`, `nao_convergiu` ou `falha_de_identificacao`.
- **Terminação:** no máximo `max_iter` ciclos (universal).

### 5.2 Lemas (condições necessárias)

- **Lema 1:** se os Sᵢ não são todos iguais e têm sufixo comum próprio x ≠ ∅, então x⊗G é elegível e contém G. Logo R(G) ≠ G.
- **Lema 2:** análogo para um prefixo comum próprio y dos Cᵢ.

Provas: `docs/math-correction-01.md`. Núcleo combinatório no Lean (`lema1_*`, `lema2_*`); verificação Z3 limitada; testes exaustivos e de propriedades.

### 5.3 Condição suficiente A (Proposição auxiliar A)

Se n ≥ 2; G, Sᵢ e Cᵢ são não vazios; cada token de Sᵢ ∪ Cᵢ ocorre só na instância i; e nenhum ocorre em G, então R(G) = G, e G é ponto fixo.

**Garantia condicionada:** `garantia_exata = True` ⇔ A vale. Fora de A, a recuperação é apenas observada, nunca prometida (REV-08).

### 5.4 Limites

- A Prop. 8 (`CONTRACT(SERIALIZE(EXPAND(G))) = G`) **não vale incondicionalmente** na instanciação textual. Contraexemplo de divergência: S = {a x, c x}, C = {y b, y d} ⇒ Gₖ₊₁ = x⊗Gₖ⊗y (provado no Lean: `sem_ponto_fixo`).
- Uma condição necessária e suficiente geral não é conhecida.
- A revisão do enunciado é a decisão D-04.

## 6. Componentes estatísticos experimentais (REQ-EXP-001/002/003)

**Estado:** EXPERIMENTAL. Os resultados NÃO DEVEM ser publicados como evidência de aderência, significância ou qualidade. Não bloqueiam a baseline textual desde que estes contratos se mantenham.

### 6.1 TAP-PAN (REQ-EXP-001)

- **Entradas:** sequências de cadeias com o mesmo comprimento; `embeddings`, se fornecido, matriz n×d finita com d ≥ 1. Caso contrário, `ValueError`.
- **Etapas e estados:** cada etapa ∈ {`satisfeita`, `nao_satisfeita`, `evidencia_insuficiente`}. Global: `aderente` ⇔ as 4 satisfeitas; `nao_aderente` ⇔ alguma não satisfeita; senão `evidencia_insuficiente`.
- **Etapa 2:** qui-quadrado só sob a regra de Cochran. `satisfeita` significa *não rejeição* (`etapa2_interpretacao = "nao_rejeicao"`), não evidência positiva de independência (REV-12).
- **Etapa 3:** Gₖ por ABSTRACT; reconstrução êₖ = Sₖ⊗Gₖ⊗Cₖ; ∀k εₖ < ε₂.
- **Etapa 4:** modelo gaussiano isotrópico sobre N = n·d coordenadas (REV-03), −2 log L = N log(RSS/N) + c. Exige AIC **e** BIC menores que **todos** os nulos testados. N ≤ k+1 ou RSS = 0 → insuficiente. AICc é reportado como diagnóstico.
- **Limites:** ε₁ não discrimina controles negativos (REV-02); os nulos previstos no preprint não estão implementados; a adequação do modelo gaussiano é questão aberta (REV-03).

### 6.2 CSI (REQ-EXP-002)

- **φ:** fixa (`hash_bow`, com a proveniência do R-14) ou fornecida pelo chamador, com dimensão compatível.
- **Validação:** cardinalidade, dimensionalidade, formato, finitude; espaços incompatíveis → `ValueError`.
- **Insuficiência:** n < 2, vetor nulo, centróide degenerado ou φ ausente → `evidencia_insuficiente` com `significativo = None` e `categoria = "evidencia_insuficiente"`. Nunca há classificação negativa nesses casos.
- **Limiar e diagnóstico:** τ = p75 das listas nulas (mesmo tamanho em tokens por instância). Critério: `CSI > τ`. Nível nominal 0,25 (REV-05); `p_monte_carlo` como diagnóstico.

### 6.3 FAME (REQ-EXP-003)

- Só são avaliadas as dimensões informadas.
- A média harmônica só existe com as seis, calculada sobre os valores originais sem arredondamento (REV-09); zero → 0.
- Nenhuma dimensão é derivada de outra pontuação.

## 7. Integridade (REQ-CORE-020) e qualidade (REQ-QA-001/002)

- **Integridade:** corpus, anotações e `web/dados` DEVEM permanecer idênticos ao manifesto `docs/assurance/baseline-dados-sha256.txt`, gerado do commit base `5217b58`.
- **Rastreabilidade:** todo requisito desta especificação DEVE ter evidência na matriz de rastreabilidade, e `scripts/verificar_rastreabilidade.py` DEVE passar.
- **Medição do corpus:** é executada no CI e publicada como artifact. As categorias de comparação são disjuntas: `igual_literal`, `igual_normalizado`, `contido_literal`, `contido_normalizado`, `sem_contencao` ou estado (REV-10).

## 8. Requisitos

| ID | Requisito | Critério de aceitação |
|---|---|---|
| REQ-CORE-001 | Rejeição de entradas inválidas (§2.2) | Todos os casos de §2.2 lançam a exceção especificada |
| REQ-CORE-002 | Fechamento e estados explícitos (§2.1) | estado ∈ ESTADOS; G ≠ None ⇔ identificado; ambíguo ⇒ ≥ 2 candidatos |
| REQ-CORE-003 | Determinismo | Chamadas repetidas produzem resultados iguais |
| REQ-CORE-004 | Invariância a permutações (G-3.3a) | Resultado igual para qualquer permutação; exaustivo n = 2 sobre {a,b,c}≤4 |
| REQ-CORE-005 | Correção da identificação (G-3.3b) | G identificado é elegível, interno e único candidato |
| REQ-CORE-006 | Ambiguidade explícita e desempate declarado | Sem escolha arbitrária; `medial` só quando declarado e independente da ordem |
| REQ-CORE-007 | Proposição 3 | n < 2 ou instâncias idênticas → `nao_identificavel` |
| REQ-CORE-008 | Def. 2 estrita por padrão, alternativa parametrizada | S constantes → `sem_invariante` com motivo; `exigir_variacao_S=False` identifica |
| REQ-CORE-009 | Normalização explícita | `exata` por padrão; `casefold` só quando pedida; desconhecida → erro |
| REQ-CORE-010 | Preservação dos diferenciadores | `diferenciadores` = pares originais sob A |
| REQ-CORE-011 | CONTRACT segmentado harmonizado | Mesmas condições (Defs. 2, 4; Prop. 3); `modo = reducao_segmentada` |
| REQ-CORE-012 | EXPAND | Domínio Def. 4; fechamento; repetições preservadas |
| REQ-CORE-013 | SERIALIZE | Bijeção reversível; padrão por geração; índices estritamente inteiros |
| REQ-CORE-014 | ABSTRACT | Filtragem por 𝒫; realização por instância; Prop. 2; sem substituto semântico |
| REQ-CORE-015 | Recuperação exata sob A | Sob A: `recuperacao_exata`, `ponto_fixo_em_G`, `garantia_exata` |
| REQ-CORE-016 | Lemas 1–2 | Obstrução diagnosticada e recuperação exata impossível |
| REQ-CORE-017 | Circularidade separada e com terminação | Estados de §5.1; ≤ `max_iter` ciclos; idempotência sob A; contraexemplo de divergência |
| REQ-CORE-018 | Consistência entre motores, sem fallback | Hylomorphism = MapReduce; falhas de EXPAND iguais; sem backend semântico em CONTRACT |
| REQ-CORE-019 | Contrato legado `extrair_invariante` | `""` / G / `InvarianteAmbiguo` |
| REQ-CORE-020 | Preservação dos dados | `sha256sum -c` do manifesto passa no CI |
| REQ-EXP-001 | TAP-PAN experimental (§6.1) | Estados trivalentes; validação; ∀ nulos AIC e BIC; N = n·d; insuficiência |
| REQ-EXP-002 | CSI experimental (§6.2) | Validação; φ fixa; nulos por tamanho; `> τ`; insuficiência sem classificação negativa |
| REQ-EXP-003 | FAME experimental (§6.3) | Sem dimensões fabricadas; média harmônica exata com as seis |
| REQ-QA-001 | Rastreabilidade verificada | `verificar_rastreabilidade.py` passa no CI |
| REQ-QA-002 | Medição do corpus reprodutível | Artifact `baseline-medicao` publicado sem erros |
