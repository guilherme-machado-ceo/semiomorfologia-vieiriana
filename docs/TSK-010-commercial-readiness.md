# TSK-010 + Commercial Readiness v1.2

## Base, escopo e limites

- Base: `dcde6e49f0f068179401a4983d6a885cbf89eb61` (PR #22 integrado).
- Escopo: correção editorial pública, gerador jurídico, dados regenerados, documentação, SEO e posicionamento B2B.
- Fora de escopo: núcleo científico, matching jurídico, manifestos, verificador independente, infraestrutura, dependências e redesign.
- ADR-0001: aceita. ADR-0002: proposta; somente as regras editoriais REV-05 são aplicadas aqui.

## Matriz dos claims auditados

| ID | Prioridade | Local | Evidência e limite | Redação/disposição | Teste/evidência |
|---|---:|---|---|---|---|
| CLM-01 | P1 | Interface Humanidades | Ocorrências carregadas; falha oculta o indicador | `Anotação dupla por modelos · N propostas`; corrigido | `test_claims_interface.py` |
| CLM-02 | P1 | Interface Humanidades | Manual e registros existentes; literalidade não interpreta | Processo descrito sem validação independente; corrigido | Claims T-01/T-07 |
| CLM-03 | P0 | Interface Governança | Humanidades não tem curadoria registrada | Limite explícito por vertical; corrigido | Claims T-14 |
| CLM-04 | P1 | Detalhe Humanidades | Campo legado preservado | `Decisão de curadoria: sem registro nesta vertical`; corrigido | Claims T-11/T-14 |
| CLM-05 | P2 | Dados e CSV | Contratos legados preservados | Não usados como aprovação; preservado | `test_obrigacoes.py` |
| CLM-06 | P1 | Governança | Sem referência independente | Concordância não é acurácia; corrigido | Claims T-13 |
| CLM-07 | P2 | Governança | Métricas existentes sem recálculo | Rótulos F1 e alertas qualificados; corrigido | Claims T-13 |
| CLM-08 | P2 | Método | SHA identifica bytes registrados | Não afirma autenticidade; corrigido | Claims T-03–T-05 |
| CLM-09 | P2 | Corpus | Edição-fonte parcialmente pendente | Wikisource e edição quando conferida; corrigido | Documentação |
| CLM-10 | P2 | Filtro Humanidades | Estados de matching existentes | `Sem concordância`; corrigido | Interface |
| CLM-11 | P1 | Método | Registros de modelos e manual | `Dois anotadores`, sem cegamento; corrigido | Claims T-01 |
| CLM-12 | P1 | corpus/README.md | Curadoria Jurídica registrada | Futuro em sermões e registro Jurídico; corrigido | Documentação |
| CLM-13 | P1 | corpus/README.md | Anotadores distintos; manual reutiliza material | Sem independência estatística; corrigido | Documentação |
| CLM-14 | P2 | Jurídico | Aviso e dados existentes | Aviso e texto oficial preservados; preservado | Claims T-12 |
| CLM-15 | P0 | `#selo-jur` | Dados carregados e decisões registradas | Indicador descritivo, oculto em falha; corrigido | Claims T-06 |
| CLM-16 | P0 | Contador Jurídico | `J.obrigacoes.length` | Propostas reais, sem número fixo; corrigido | Claims T-02 |
| CLM-17 | P1 | Interface Jurídico | Dados são propostas | Títulos e contadores qualificados; corrigido | Claims T-02 |
| CLM-18 | P1 | Interface Jurídico | Fonte registrada | Sem alegação de cegamento; corrigido | Claims T-01 |
| CLM-19 | P1 | Interface Jurídico | Conferência literal existente | Literalidade ≠ interpretação; corrigido | Claims T-07 |
| CLM-20 | P1 | Interface Jurídico | Decisões de curadoria existentes | Escopo delimitado, sem resolução integral; corrigido | Claims T-08 |
| CLM-21 | P1 | UI, gerador e docs | Aviso canônico | Sem revisão jurídica alegada; corrigido | Claims T-12 |
| CLM-22 | P1 | Trilha Jurídica | Pareceres listados, arquivos ausentes | Modelos; convergência qualificada; corrigido | Claims T-08 |
| CLM-23 | P1 | Gerador e UI | Mapa de classe por dispositivo | `classe_origem`; corrigido | Claims T-09 |
| CLM-24 | P2 | Interface Jurídico | Campo de autoconfiança | Não mede acerto; corrigido | Claims T-13 |
| CLM-25 | P1 | Gerador e trilha | Metadado `coletado_em_origem` | Data e hash qualificados; corrigido | Claims T-10 |
| CLM-26 | P2 | Trilha Jurídica | Auditoria existente | Contagens históricas, sem selo; corrigido | Claims T-02/T-07 |
| CLM-27 | P1 | HTML Jurídico | Atributos `data-claim` | Seis elementos identificáveis; corrigido | Claims T-12 |
| CLM-28 | P1 | UI e landing | Registros locais e arquitetura proposta | Sem auditabilidade integral; corrigido | Claims T-01 |
| CLM-29 | P1 | Landing | Bloco é visual | Pseudocódigo conceitual identificado; corrigido | Claims T-01 |
| CLM-30 | P1 | Landing e corpus | Referência Haddad existente | Atribuição literal pendente; corrigido | Documentação |
| CLM-31 | P2 | Humanidades | Estado de resposta existente | `Resposta parcial dos modelos`; corrigido | Interface |
| CLM-32 | P2 | Landing | Fonte não comprovada | Citação removida; corrigido | Claims T-01 |
| CLM-33 | P2 | README | `pyproject.toml` exige 3.10+ | Contadores removidos; corrigido | Claims T-18 |
| CLM-34 | P2 | README | Catálogos, APIs e backends explícitos | Sem determinismo universal/superioridade; corrigido | Documentação |
| CLM-35 | P2 | README e Jurídico README | Limites documentados | Verticais e ADRs incluídas; corrigido | Claims T-12 |
| CLM-36 | P2 | Interface Analogias | Gate existente | Trava preservada e fora da oferta; preservado | Claims T-15 |

## Matriz comercial de claims

| ID | Local | Texto/capacidade | Evidência e limite | Estado | Publicação |
|---|---|---|---|---|---|
| COM-01 | Hero | Inteligência documental com rastreabilidade estrutural | Estrutura, fontes e registros disponíveis; experimental | known | Implementado no PR — publicação pendente |
| COM-02 | Hero | Tecnologia experimental da Hubstry | Demonstração pública existente | known | Implementado no PR — publicação pendente |
| COM-03 | Hero | Explorar a demonstração | URL pública autorizada | known | Implementado no PR — publicação pendente |
| COM-04 | Hero | Conversar sobre projeto-piloto | Perfil LinkedIn autorizado; não abre conversa direta | known | Implementado no PR — publicação pendente |
| COM-05 | Oferta | POCs de escopo delimitado | Sem resultados, SLA ou integração prometidos | known | Implementado no PR — publicação pendente |
| COM-06 | Corpus | Regulatory Intelligence experimental | Recorte LGPD 37–51; sem parecer ou conformidade | known | Implementado no PR — publicação pendente |
| COM-07 | Arquitetura | AI Governance em desenvolvimento aplicado | Manifestos/verificador futuros | not_evaluated | Implementado com ressalvas — publicação pendente |
| COM-08 | Corpus | Research Intelligence experimental | Corpus vieiriano; sem validação independente | known | Implementado no PR — publicação pendente |
| COM-09 | Quântica | Q/H-PANVIEIRA, investigação científica | Sem vantagem demonstrada | not_evaluated | Implementado com ressalvas — publicação pendente |

## Decisões D1–D13

D1–D13 foram aplicadas: um único PR; adaptador restrito de `sha256_confere`; indicadores não aprovadores; sem alegação de cegamento; nomenclatura de propostas; ausência de validação jurídica especializada; pareceres qualificados; Humanidades sem curadoria alegada; compatibilidade preservada; auditabilidade delimitada; `classe_origem`; `data-claim`; documentação atualizada.

## Regeneração e rollback

O comando executado foi `python scripts/gerar_obrigacoes.py` (duas vezes, sob as mesmas entradas). SHA-256 anterior: `45715d2df0344986e623e871ede011f250187ff0cc4e92cd35dd6d9f750f604c` (28.460 bytes). SHA-256 posterior: `b15d258d36a722d959387e3e045d5a4ebc2ae06e0ae47b1a57dc28b4a9fbdfe6` (30.054 bytes). As duas gerações produziram o mesmo SHA posterior. A comparação estrutural preservou os 34 IDs, as chaves legadas e as classificações substantivas; introduziu somente `classe_origem` nos registros e `coletado_em_origem` em `fonte`. Rollback: reverter o único commit de cada frente ou o PR inteiro antes do merge; não há migração, infraestrutura ou dado-fonte alterado.

### Cobertura detalhada da matriz comercial

| ID | Localização | Claim publicado | Evidência, limite e estado |
|---|---|---|---|
| COM-10 | Hero, título | Inteligência documental com rastreabilidade estrutural | Registros de fontes e estrutura; não afirma auditabilidade integral (`known`). |
| COM-11 | Hero, subtítulo | Pesquisa, organização documental, inteligência regulatória e governança de IA | Linhas de aplicação experimentais; não promete produto consolidado (`known`). |
| COM-12 | Hero, descrição | Tecnologia experimental da Hubstry Deep Tech | Demonstração e repositório públicos; sem maturidade empresarial alegada (`known`). |
| COM-13 | Hero, CTA | Explorar a demonstração | URL canônica `https://panvieira.hubstry.dev/` (`known`). |
| COM-14 | Hero e interface, CTA | Conversar sobre um projeto-piloto | Perfil LinkedIn autorizado; não afirma conversa direta (`known`). |
| COM-15 | Hero, CTA | Conhecer a pesquisa | DOI Zenodo versionado (`known`). |
| COM-16 | Tese | Distinção entre propostas geradas por IA e evidências verificadas | Limites REV-05; evidência independente futura (`known`). |
| COM-17 | Oferta | Projetos-piloto e POCs de escopo delimitado | Copy condicional, sem preço, SLA, resultado ou integração prometidos (`known`). |
| COM-18 | Corpus | Aplicação experimental em Humanidades | Corpus vieiriano disponível; sem validação científica independente concluída (`known`). |
| COM-19 | Corpus | PANVIEIRA Regulatory Intelligence | Recorte LGPD 37–51 e propostas associadas a fontes; sem parecer, inventário completo ou conformidade (`known`). |
| COM-20 | Arquitetura | PANVIEIRA AI Governance | Frente de desenvolvimento aplicado; manifestos, verificador e evidence packs futuros (`not_evaluated`). |
| COM-21 | Arquitetura | G/S/C, EXPAND, CONTRACT, fontes, propostas e curadoria registrada | Capacidades e registros existentes; não garante ausência universal de falhas (`known`). |
| COM-22 | Pseudocódigo | Ilustração conceitual | Bloco identificado como não executado (`known`). |
| COM-23 | Quântica | Q-PANVIEIRA e H-PANVIEIRA como investigação científica | Sem vantagem quântica ou produto empresarial validado (`not_evaluated`). |
| COM-24 | Interface | Demonstração experimental de inteligência documental | Interface e dados públicos; estados e limitações visíveis (`known`). |
| COM-25 | Interface Jurídico | Ferramenta de apoio à leitura | Aviso canônico; não constitui aconselhamento jurídico (`known`). |
| COM-26 | SEO institucional | Title, description, canonical e Open Graph autorizados | URLs absolutas e imagem institucional existente; card não inspecionado no provedor (`known`, inspeção visual bloqueada). |
| COM-27 | SEO interface | Title, description, canonical e Open Graph autorizados | URLs absolutas e imagem existente; card não inspecionado no provedor (`known`, inspeção visual bloqueada). |
| COM-28 | Navegação recíproca | Landing → interface e interface → landing | Links estáticos testados; produção pós-merge pendente (`known`). |
| COM-29 | Analogias | Exclusão da oferta comercial | Gate científico preservado (`known`). |

## Estado real da publicação

- O PR #23 permanece **draft** e aguarda auditoria final e merge manual.
- As mudanças estão implementadas no PR; a produção ainda não foi verificada após merge.
- A inspeção visual desktop e mobile não foi demonstrada no ambiente remoto. Portanto, **AC-C16 está parcialmente demonstrado**, não aprovado integralmente.
- **AC-C20 permanece pendente**: os dois ativos públicos só poderão ser verificados após merge e deploy de produção.
- A imagem Open Graph referenciada não teve sua acessibilidade pública confirmada pelo ambiente remoto. Ela não foi alterada porque não há evidência de defeito no recurso versionado.
