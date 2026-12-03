# R-14 — Backends semânticos offline e integridade vetorial

## Mudança de comportamento

`MotorSemantico()` agora usa explicitamente `backend="hash_bow"`. Esse backend lexical local utiliza feature hashing MD5 estável em 512 buckets e normalização L2. MD5 é usado somente para indexar features, não como garantia criptográfica. Colisões entre buckets permanecem uma limitação inerente da representação.

O motor não detecta nem seleciona automaticamente `sentence-transformers`. A presença do pacote não altera o comportamento padrão e o backend lexical não o importa. O modo lexical é registrado como `lexical_hash`; ele não é cientificamente equivalente a embeddings densos.

O backend denso exige solicitação explícita: `MotorSemantico(caminho_local, backend="embedding_denso")`. Ele aceita somente um diretório local com componentes esperados, exige API que suporte `local_files_only=True` e `trust_remote_code=False`, e rejeita identificadores remotos. Não há download de modelo, fallback lexical ou mudança de backend após falha de carregamento ou encode. `BackendIndisponivel` informa `pacote_ausente`, `modelo_local_ausente`, `falha_carregamento` ou `contrato_offline_nao_demonstrado`; causas operacionais são preservadas.

Consumidores que antes obtinham embeddings densos por detecção automática passam a precisar fornecer explicitamente um artefato denso local. O pacote base já declara `sentence-transformers` como extra opcional `embeddings`; esta sprint não adiciona dependências nem altera o empacotamento.

## Espaços e comparação

`EspacoVetorial` identifica modalidade, modelo, revisão, fingerprint de artefato, dimensão, normalização, tokenizador, algoritmo de hash, versão de representação e parâmetros canonicamente imutáveis. Para artefatos densos, o fingerprint é SHA-256 incremental dos caminhos relativos e conteúdos, sem depender de nome ou localização do diretório. A revisão permanece `None` quando não foi fornecida.

`vetorizar_identificado()` retorna `VetorIdentificado`, que vincula valores imutáveis ao espaço declarado pelo produtor. `comparar_vetores()` aceita apenas esses vetores. Listas externas sem identidade, dimensões divergentes e espaços distintos são recusados. A identidade declarada não prova criptograficamente a origem dos valores nem autentica vetores externos.

`similaridade_detalhada()` retorna valor opcional, estado, motivo e espaços envolvidos. Os estados seguem a taxonomia da ADR-0002: `known`, `unknown`, `not_applicable` e `failed` nos caminhos existentes. Apenas `known` contém escore. O método legado `similaridade()` preserva o retorno `float` em comparações válidas e lança `ValueError` para condições matematicamente inválidas.

A comparação valida tipo, finitude, dimensão, identidade e norma antes de calcular cosseno. Ela evita overflow e underflow por escalonamento máximo, aceita apenas correção de arredondamento dentro de `1e-9` e não usa `SequenceMatcher` como substituto vetorial. Embeddings densos são solicitados com normalização L2; o motor também verifica que o artefato não mudou entre o fingerprint inicial e a conclusão do carregamento.

## Cache e proveniência

O cache é local ao motor, limitado a 256 entradas por padrão e indexado por `(EspacoVetorial, texto)`. Ele armazena tuplas internas e devolve cópias defensivas no contrato legado. Falhas não são cacheadas como resultados válidos.

`proveniencia()` devolve um dicionário JSON estrito do backend ativo, incluindo a identidade do espaço e `fallback_used: false`. Esta preparação não implementa manifestos, hashes de proveniência, evidence packs ou verificadores independentes.

## Limitações e backlog preservado

Testes de backend denso usam stubs e artefatos sintéticos locais. Eles verificam contrato offline e não demonstram inferência densa real. R-11, R-24 e R-25 continuam fora do escopo. TAP-PAN e os demais vetorizadores do projeto não foram alterados nem são declarados corrigidos por esta sprint.

## Complemento definitivo R-14

A configuração operacional do motor é privada e imutável pela API pública: `backend`, `modelo_nome` e `modelo` são propriedades somente leitura. Isso impede substituição acidental pela interface pública e mantém backend, modelo, espaço e cache coerentes durante a vida do motor. Python não impede manipulação deliberada de atributos privados nem mutação interna de um objeto de modelo já obtido por leitura legada; esses limites não são tratados como garantia de segurança.

Os parâmetros de `EspacoVetorial` usam uma árvore canônica marcada por tipo. O domínio aceito é `None`, `bool`, `int`, `float` finito, `str`, `dict` com chaves string, `list` e `tuple`. Mapas, listas e tuplas mantêm etiquetas distintas; conjuntos, chaves não string, NaN, infinitos e tipos não suportados são recusados. `proveniencia()` converte essa árvore para estruturas JSON sem perder a distinção externa documentada.

O formato denso suportado por este adaptador requer uma raiz local regular, `modules.json` e `config.json` JSON válidos, sem referências URL, e sem links simbólicos na raiz ou nos metadados exigidos. Isso é uma verificação de contrato para os caminhos simulados, não uma lista universal de todos os formatos Sentence Transformers nem prova universal de ausência de rede em bibliotecas transitivas. Os testes usam tripwires de socket/urllib e stubs locais; não avaliam inferência densa real.

`requirements.txt` não instala mais `sentence-transformers`. O backend denso permanece disponível somente pelo extra `embeddings` do pacote, que exige `sentence-transformers>=6.3.0` por expor o contrato offline inspecionado. Docker, CI e o pacote base já operavam no modo leve; usuários que precisem de embeddings densos devem instalar o extra explicitamente e fornecer artefato local compatível.
