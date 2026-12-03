# R-13 — Integridade, determinismo e falhas de MapReduce

## Decisões implementadas

`MapReduceEngine.map_expand()` preserva o tipo de retorno `list[str]` no caminho de sucesso. Quando qualquer expansão falha, ele agora lança `ErroExpansao`, uma `RuntimeError` de domínio. A exceção disponibiliza:

- `falhas`: tupla ordenada pelo índice do par de entrada. Cada `FalhaExpansao` é uma dataclass `frozen=True` com índice, `S`, `C`, tipo, mensagem e a exceção original.
- `parciais`: tupla alinhada aos pares de entrada, com as strings válidas e `None` nas posições com falha.

A causa de `ErroExpansao` é a primeira falha na ordem de entrada, usando encadeamento explícito. A estrutura dos registros e as coleções expostas são imutáveis; exceções originais permanecem objetos externos e não são declaradas profundamente imutáveis.

## Mudanças comportamentais

Antes desta correção, o caminho sequencial propagava exceções, enquanto o paralelo convertia cada exceção em uma string iniciada por `ERRO:`. Essas strings podiam seguir para `CONTRACT` como evidência linguística e a ordem das instâncias paralelas dependia da conclusão das threads.

Agora, os dois caminhos avaliam todos os pares e coletam todas as exceções ordinárias (`Exception`) antes de lançar `ErroExpansao`. Nenhuma redução é executada se houver falha em `EXPAND`. Instâncias válidas conservam a ordem original da entrada, inclusive quando threads terminam fora dessa ordem. Strings legítimas, inclusive as que começam com `ERRO:`, continuam válidas quando forem retornadas normalmente pela composição.

A coleta também tolera uma implementação defeituosa de `__str__` na exceção original: registra `"<mensagem indisponível>"`, preserva a exceção no registro e continua a coleta dos demais pares. Esse tratamento captura somente `Exception` durante a obtenção da mensagem.

Resultados de composição que não são strings tornam-se falhas estruturais, registradas com uma `TypeError` original. Strings vazias não receberam política nova nesta sprint.

`KeyboardInterrupt`, `SystemExit` e outras subclasses de `BaseException` não são convertidas em registros de falha. No caminho paralelo, o `ThreadPoolExecutor` não promete cancelamento imediato de tarefas que já começaram; antes de propagar a interrupção, o encerramento do executor pode aguardar essas tarefas.

A redução semântica não suprime mais exceções operacionais. Uma falha real de backend ou vetorização é propagada ao chamador. A seleção do backend semântico e seus fallbacks não foram alterados.

## Contratos de coleções vazias

- `map_expand(g, [])` permanece um auxiliar válido e retorna `[]`.
- `reduce_contract([])` permanece um auxiliar válido e retorna `{'G': '', 'n': 0, 'metadados': []}`.
- `mapreduce(g, [])` agora lança `ValueError`, pois o pipeline completo não pode concluir sem instâncias.

## Compatibilidade e riscos

Assinaturas e retornos válidos existentes foram preservados. Consumidores externos que dependiam de strings sintéticas de erro no caminho paralelo precisam tratar `ErroExpansao`. Não há consumidores internos de produção encontrados para essa classe além dos testes. A preservação da ordem de entrada no caminho paralelo também substitui a antiga ordem acidental de conclusão.

A alteração não modifica a definição de `G`, `S` ou `C`, o desempate matemático de `G`, o backend semântico, corpus, interface, ADRs, dependências ou infraestrutura. A ADR-0002 permaneceu com status documental `PROPOSED` e não foi alterada.
