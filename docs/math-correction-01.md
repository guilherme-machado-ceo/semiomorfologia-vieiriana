# PANV-MATH-CORRECTION-01 — Correção matemático-algorítmica do núcleo

- **Base:** `5217b58ab6445bb373ce624ae6d7bb7f18652f0b`
- **Fontes teóricas:** preprint PANVIEIRA (Zenodo, DOI 10.5281/zenodo.20367826; PDF SHA-256 `fc7eeda3a539761359a909242b5d7ca199e0a5f94666b3ea371b2e837f599a3d`, §3.3–3.6, §4.1–4.3, §7.3) e `docs/TEORIA.md` §2.1. Nenhuma definição ou proposição foi alterada.
- **Escopo:** `motor/` (CONTRACT, EXPAND, SERIALIZE, ABSTRACT, circularidade, Hylomorphism, MapReduce, K-Means), `similaridade/tap_pan.py`, `similaridade/csi.py`, `avaliacao/fame.py`. Corpus, anotações, dados públicos, interface, API de produção e infraestrutura não foram alterados.

## Operadores (`motor/operadores.py`, `motor/contract_segmentado.py`, `motor/circularidade.py`)

> Contratos normativos consolidados em `docs/specifications/PANV-CORE-SPEC-v1.0.md` (PANV-ENGINEERING-BASELINE-01). Em caso de divergência, prevalece a especificação.

| Operador | Domínio → contradomínio | Fundamento |
|---|---|---|
| `expand(G, pares, compor)` | G × [(Sᵢ, Cᵢ)] → `ConjuntoExpandido` (papéis + superfícies) | Def. 4; preprint §3.3 |
| `serialize(conjunto, ordem)` | conjunto → `Serie` (sequência + permutação) | π, preprint §3.3; padrão `serializar=list` (§4.3) |
| `contract(serie)` / `contract_texto` | série de cadeias → `ResultadoInvariante` (G, estado, candidatos, diferenciadores) | Def. 1, Prop. 1; "preservando os diferenciadores como metadados" (§3.3) |
| `contract_segmentado` | [(Sᵢ, Gᵢ \| elidido, Cᵢ)] → `ResultadoInvariante` | projeção sobre G com papéis conhecidos |
| `abstract(expressoes, P)` | expressões arbitrárias → `ResultadoAbstract` (G, realização de G por instância, rejeitadas por 𝒫) | Def. 5, Prop. 2; pseudocódigo §4.1 |
| `circularidade(G, pares, ConfigCircularidade(...))` | G → recuperação em um ciclo e desfecho iterativo de CONTRACT∘SERIALIZE∘EXPAND | Prop. 8 |

### Identificação de G em texto não segmentado

Um fator comum f é elegível como G quando, em toda instância, há uma ocorrência de f com prefixo e sufixo não vazios (Def. 4: Sᵢ e Cᵢ são elementos) e os prefixos induzidos não são todos iguais (Def. 2). Os candidatos são os elegíveis maximais (Def. 1, "abstração máxima"). Há quatro desfechos:
- um candidato: `identificado`;
- mais de um: `ambiguo` (Def. 1 exige G único; nenhum candidato é escolhido);
- nenhum: `sem_invariante`;
- menos de duas instâncias ou instâncias idênticas (Prop. 3): `nao_identificavel`.

O conjunto de candidatos não depende da ordem das instâncias. O desempate posicional anterior, calculado sobre a primeira instância, tornou-se o critério opcional `criterio="medial"`: calculado sobre todas as instâncias e registrado no resultado.

**Lema 1.** Se os Sᵢ não são todos iguais e têm sufixo comum próprio x ≠ ∅, então x⊗G é elegível e contém G. Logo CONTRACT(SERIALIZE(EXPAND(G))) ≠ G.
*Prova:* em cada eᵢ = Sᵢ'·x·G·Cᵢ, a ocorrência de x·G tem prefixo Sᵢ' ≠ ∅ (x é próprio) e sufixo Cᵢ ≠ ∅. Os prefixos Sᵢ' não são todos iguais porque os Sᵢ não o são. x·G é elegível e estritamente mais longo que G, que portanto não é maximal. ∎

**Lema 2.** Análogo para um prefixo comum próprio y dos Cᵢ (G⊗y).

**Proposição auxiliar A (condição suficiente).** Se cada token de Sᵢ e Cᵢ ocorre apenas na instância i e nenhum ocorre em G, então CONTRACT(SERIALIZE(EXPAND(G))) = G.
*Prova:* todo fator comum a todas as instâncias é fator de G. G é elegível: ocorre internamente em cada eᵢ, e os Sᵢ são distintos por terem tokens exclusivos. Todo outro fator comum está contido em G, logo G é o único maximal. ∎

## Correções

| Missão | Defeito | Correção |
|---|---|---|
| MATH-01 | Maior fator comum podia ser material de S/C (prefixos e invariantes secundários); empates resolvidos pela primeira instância (CONTRACT não era invariante a permutações) | Identificação por Defs. 1, 2 e 4; ambiguidade explícita; `InvarianteAmbiguo` no contrato legado |
| MATH-01 | Instância única devolvia a própria instância; instâncias idênticas devolviam a cadeia inteira | `nao_identificavel` (Prop. 3) |
| MATH-01 | `unfold` sem validação de tipo e com política de falhas diferente do MapReduce; G vazio aceito | Mesma coleta de falhas (`ErroExpansao`) nos dois motores; G vazio rejeitado (Def. 1) |
| MATH-01 | CONTRACT do MapReduce não preservava (Sᵢ, Cᵢ) | Campo `diferenciadores` |
| MATH-02 | `HylomorphismEngine.abstract` com `except Exception: pass` e substituição de G pela instância mais central; MapReduce com o mesmo fallback | Removidos; falhas tipadas (`InvarianteNaoIdentificado`); ABSTRACT formal com 𝒫 e realização por instância |
| MATH-02 | K-Means rotulado como ABSTRACT | Rotulado como candidato (preprint §7.3) |
| MATH-03 | SERIALIZE inexistente | `serialize` com permutação registrada e inversa |
| MATH-04 | Circularidade sem diagnóstico; iteração sem detecção de ponto fixo | `circularidade` com estados, Lemas 1–2 e terminação garantida |
| MATH-05 | `e4_ok` sobrescrito por modelo nulo; só AIC | ∀ nulos, AIC **e** BIC (preprint §3.5) |
| MATH-06 | Etapa 3 media distância ao centróide, sem re-estimar G nem reconstruir a instância | Reconstrução estrutural êₖ = Sₖ⊗Gₖ⊗Cₖ com Gₖ por ABSTRACT (preprint §3.5) |
| MATH-06 | Qui-quadrado com suavização +0,5 e p = 1,0 para categoria única | Sem suavização; regra de Cochran; `evidencia_insuficiente` |
| MATH-06 | AIC/BIC com n ≤ k + 1 | `evidencia_insuficiente`; estatística preservada |
| MATH-06 | TF-IDF reajustado a cada amostra (φ não fixa; IDF suprime G); listas nulas da CSI com tamanho em caracteres; limiar `≥` | φ fixa (`hash_bow`, proveniência R-14); tamanho em tokens por instância; `CSI > τ` |
| MATH-06 | FAME derivava seis dimensões de múltiplos fixos de um escore e descartava zeros na média harmônica | Só dimensões informadas; demais não avaliadas; média harmônica apenas com as seis; zero preservado |

## Corpus (128 ocorrências; `scripts/medir_nucleo_corpus.py`)

| Medição | Antes | Depois |
|---|---|---|
| Circularidade: igual | 45 | 46 |
| Circularidade: contido sem igualdade | 63 | 45 (43 explicadas pelos Lemas 1–2) |
| Circularidade: sem contenção | 20 | 0 |
| Circularidade: ambíguo / sem invariante | — | 34 / 3 |
| CONTRACT literal (denominador 86; 42 com elisão, não aplicável): igual | 21 | 18 |
| CONTRACT literal: contido sem igualdade | 25 | 19 |
| CONTRACT literal: sem contenção | 37 | 11 |
| CONTRACT literal: ambíguo / sem invariante (inclui "vazio") | — / 3 | 31 / 7 |

As anotações são propostas de modelos e não constituem referência. A queda de igualdades no modo literal corresponde a casos em que o operador anterior escolhia arbitrariamente entre candidatos.

## Decisões reservadas ao fundador

1. Def. 2 (Sᵢ não constantes, padrão) × leitura apenas da Prop. 3 (`exigir_variacao_S=False`).
2. Adoção do critério posicional `medial` como restrição de 𝒫.
3. Inclusão da elisão na projeção de superfície π (SERIALIZE).
4. Etapa 1 do TAP-PAN: `Var(proj_G(eᵢ)) < ε₁` (preprint) × cosseno ≥ 0,85 entre abstrações (`TEORIA.md`); ε₁ = 0,15 não discrimina os controles negativos sintéticos.
5. Modelos nulos da etapa 4 previstos no preprint (Markov, LDA, autômato finito) e ainda não implementados.
6. Vocabulário da distribuição nula da CSI: tipos (implementado) × tokens com frequência; fronteira 0,75τ da categoria "parcial", não definida no preprint; divergência com `TEORIA.md` ("permutações dos componentes").
7. Definição operacional das dimensões FAME, ausente das fontes teóricas.
