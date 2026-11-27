# Guia para entender e explicar o código

## Integração Google adicionada

`google_calendar.py` obtém autorização OAuth com permissão calendar.events.readonly. A função `credentials` reutiliza e renova o token local sem incluí-lo no código. O comando `app.py --google-connect` abre o consentimento somente por ação explícita do usuário.

`fetch_events` usa sessão HTTPS autenticada, timeout, paginação e janela de oito dias (hoje e mais sete). `normalize` converte o JSON, respeita fuso horário e fim exclusivo de eventos de dia inteiro e divide eventos de vários dias em segmentos com chave estável.

Em `app.py`, `sync_google` baixa todos os dados antes da transação SQLite. A tabela google_events mapeia cada chave externa ao ID local. Isso permite atualizar sem duplicar e manter os checkboxes. Cancelados e removidos somem apenas da janela consultada. Falhas preservam a cópia anterior. O agendador chama a sincronização antes do fluxo de lembretes. A interface impede editar a cópia importada, orientando fazer a alteração na origem.

`test_google.py` verifica transformação, conversão de fuso, não duplicação, preservação de conclusões e falhas. São testes offline, não prova de autorização real. Veja GOOGLE_CALENDAR.md para configurar e demonstrar o acesso real.

Leia este guia com os arquivos abertos. Os comentários no código explicam cada responsabilidade principal; este documento explica o caminho entre elas.

## app.py: configuração

Os imports trazem módulos da biblioteca padrão. `Path(__file__)` localiza os arquivos ao lado do programa, independentemente da pasta de onde ele foi iniciado. O leitor de `.env` aceita pares simples `CHAVE=valor`; não interpreta aspas, expansões ou comentários no fim da linha. `os.environ.setdefault` preserva variáveis já definidas no Windows.

`DEMO` liga os serviços simulados. `TOKEN` autentica chamadas entre serviços e é aleatório por padrão. `SESSION` autentica alterações vindas da interface; é independente do token de integração. `DB` aponta para o SQLite. `LOCK` impede duas execuções simultâneas da automação.

## connection e initialize: persistência

SQLite guarda tudo em um arquivo, dispensando instalar um servidor de banco. `connection()` cria uma conexão por operação para evitar compartilhar conexões entre threads. O bloco `with` confirma a transação quando ela termina sem erro.

Tabelas: `tasks` guarda cadastros; `checks` guarda a combinação atividade/data; `sent` controla notificações já enviadas no dia; `logs` registra execuções; `settings` guarda opções. As chaves compostas impedem conclusões e notificações duplicadas na mesma data. A marca `seeded` evita recriar dados fictícios quando você apaga uma atividade.

Consultas usam `?` e parâmetros separados para não executar texto de usuário como SQL. A única interpolação de nomes de tabela usa uma lista fixa do próprio programa.

## log, occurs e state: regras e leitura

`log()` grava auditoria com data e status. `occurs()` decide se uma tarefa pertence a uma data: diária, data exata ou mesmo mês/dia de um aniversário. Um aniversário em 29/02 só ocorrerá em anos bissextos. `state()` reúne cadastros, conclusões, últimos 30 logs e configuração para a interface.

## request_json e automate: núcleo da automação

`request_json()` envia GET quando não recebe payload e POST quando recebe. O corpo é serializado com `json.dumps`; a resposta é lida com `json.load`. O cabeçalho Bearer transporta a credencial. O timeout impede espera indefinida.

`automate()` é o ponto principal para explicar ao professor:

1. Adquire o lock para impedir concorrência entre botão e agendador.
2. Consulta o serviço de agenda pela rede.
3. Verifica estrutura e tipos do JSON.
4. Filtra pela data atual e horário.
5. Consulta o banco para ignorar concluídos e já enviados.
6. Transforma o evento numa mensagem curta.
7. Faz POST no serviço de notificações e exige confirmação.
8. Registra envio e resumo no banco.
9. Em falhas de comunicação/validação, registra erro sem mostrar tokens.

`force=True` é usado só no botão demonstrativo e permite repetir envios e ignorar horários. Se um destino receber a mensagem, mas a resposta se perder, pode haver reenvio: entrega exatamente uma vez exigiria idempotência no destino. A implementação não promete isso.

## scheduler: execução autônoma

É um laço numa thread separada: chama `automate()` e espera 60 segundos. A interface continua respondendo nesse intervalo. Não é um agendamento permanente do Windows: só funciona enquanto o Python está aberto. A janela de envio é de até 15 minutos após o horário.

## Handler: servidor HTTP

`reply()` responde JSON e informa o tipo de conteúdo. `authorized()` compara o Bearer de forma segura. `do_GET()` distribui requisições de agenda, estado e arquivos estáticos. Os nomes dos arquivos permitidos são fixos, impedindo solicitar arquivos arbitrários do computador pela URL.

`do_POST()` verifica autenticação, tamanho e formato antes de alterar dados. As rotas de cadastro validam título, área, repetição, datas, horários e links. A conclusão é gravada para o dia atual. Exclusão remove também conclusões e controle de envio. Troca do almoço ajusta os quatro cadastros iniciais identificados pelos títulos; se você renomeá-los, essa troca não os encontrará. Isso é uma limitação conhecida do protótipo.

## main: inicialização

Cria banco, inicia três servidores locais no modo demo e uma thread de agendamento. No modo externo, inicia apenas o painel. Abre o navegador e mantém o processo ativo até Ctrl+C. Falha clara se uma porta estiver ocupada.

## static/index.html: estrutura

Contém navegação, cabeçalho, indicadores e área dinâmica. O `<dialog>` é o formulário de cadastro/edição. A chave de sessão é injetada pelo Python na página. IDs como `content` e `task-form` permitem que JavaScript encontre os elementos. HTML não contém regras de banco nem credenciais de integração.

## static/style.css: aparência

Define cores, menu lateral, cartões, checklist, formulário e indicadores. O bloco `@media` muda a disposição em telas menores. Classes `.done` e `.active` comunicam conclusão e área selecionada. `:focus-visible` torna a navegação por teclado visível.

## static/app.js: interação

- `state` recebe o JSON da API; `area` guarda a tela selecionada.
- `esc()` escapa textos antes de construir HTML, evitando interpretar títulos como código.
- `active()` replica a regra de recorrência para desenhar a tela; o servidor continua sendo responsável pela automação.
- `done()` procura a conclusão da atividade na data.
- `minutes()` calcula duração planejada, sem medir tempo real estudado.
- `api()` faz POST com a chave da sessão e transforma erros em mensagens visíveis.
- `load()` consulta o banco através da API e redesenha o painel.
- `taskCard()` monta cada cartão ou linha da checklist.
- `render()` escolhe o conteúdo da área e calcula os indicadores a partir das conclusões reais.
- Os listeners de `click` e `change` usam delegação para lidar com elementos recriados.
- `openEditor()` preenche o formulário no cadastro ou edição.
- O submit envia os campos, fecha o formulário e busca o estado atualizado.
