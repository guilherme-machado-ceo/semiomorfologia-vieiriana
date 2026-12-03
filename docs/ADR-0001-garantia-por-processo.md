# ADR-0001: Garantia por processo, não por revisor externo

- **Status:** aceito
- **Data:** 2026-12-02
- **Decisor:** Guilherme Gonçalves Machado (curador do projeto)

## Contexto

O PANVIEIRA é um produto nativo de inteligência artificial (IA). Até aqui, o desenho tratava a validação por especialista humano como etapa pendente para o produto estar completo: selos "não validado por humanos", a etapa "decisão humana" no Método e o convite a revisores voluntários.

Essa dependência não é sustentável num MVP (produto mínimo viável) de startup. As questões são complexas e exigem estudo; especialistas não fazem esse trabalho de forma voluntária, e pedir isso a conhecidos é inconveniente. Um produto que depende dessa etapa fica permanentemente inacabado.

## Decisão

1. **A garantia vem do processo.** O produto se sustenta em mecanismos verificáveis: fonte registrada com SHA-256; manual de anotação versionado; dois anotadores de famílias diferentes, às cegas; conferência literal automática; laudo de concordância público.
2. **A curadoria do projeto é a instância decisória.** Divergências entre anotadores são decididas pelo curador, com fundamento registrado e pareceres de modelos de famílias diferentes. A decisão aparece na trilha de cada vertical.
3. **Revisão especializada é camada opcional e contratável.** Quando um cliente precisar, contrata-se consultoria no domínio (por exemplo, jurídica) como camada adicional à análise por IA. Não é pré-condição de publicação.
4. **Os textos descrevem o que o processo é**, não o que ele não é. Permanecem os limites que protegem o usuário: na vertical Jurídica, "não constitui aconselhamento jurídico"; em todas, a conferência literal prova que o trecho existe, não que a leitura está certa.
5. **Nenhum texto afirma validação que não houve.** Não se declara revisão por especialista sem que ela tenha ocorrido.

## Consequências

- Selos passam a descrever o processo ("anotação dupla às cegas"; "dois modelos · prova literal · curadoria").
- A etapa "Decisão humana" do Método passa a "Curadoria".
- A métrica "propostas validadas por humanos" sai do painel de governança.
- A vertical Analogias mantém sua trava: só entra em operação após teste cego contra um modelo usado sem o método, com juízes automáticos; a trava não depende de revisor humano.
- Se um cliente contratar consultoria, o resultado entra como nova camada registrada na trilha, sem substituir o laudo dos modelos.
