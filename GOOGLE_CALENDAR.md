# Google Calendar real no RotinaFlow

## O que passa a ser automático

Com a conta autorizada, o programa consulta a API Google Calendar a cada 60 segundos enquanto estiver aberto. Importa hoje e os próximos sete dias, converte JSON em atividades no SQLite e mostra tudo em **Lembretes e atividades** e, na data correspondente, **Meu dia**. Atualizações substituem a cópia anterior sem duplicar atividades ou perder o checkbox. Cancelamentos/remoções na janela consultada removem as cópias locais correspondentes. Tarefas manuais ficam preservadas.

É uma sincronização somente de leitura. Faça alterações dos compromissos no Google Calendar. Marcar uma conclusão no RotinaFlow não altera o evento Google. Eventos de vários dias viram segmentos diários. Eventos de dia inteiro usam 00:00–23:59 na interface.

## Configuração única no Google Cloud

1. Entre em https://console.cloud.google.com/ com sua conta e crie ou selecione um projeto para o RotinaFlow.
2. Em **APIs e serviços**, habilite a **Google Calendar API**.
3. Configure a **Google Auth platform**: nome do aplicativo RotinaFlow, e-mail de suporte e contato solicitado. Para conta pessoal, configure público externo e mantenha em teste.
4. Em **Audience / Público**, adicione seu próprio e-mail como usuário de teste.
5. Em **Data Access / Acesso a dados**, use somente o escopo `https://www.googleapis.com/auth/calendar.events.readonly`.
6. Em **Clients / Clientes**, crie um cliente OAuth do tipo **Desktop app / Aplicativo para computador**.
7. Baixe o JSON desse cliente e salve como `credentials.json` na mesma pasta de `app.py`.

Não use conta de serviço, chave de API ou cliente de aplicativo web para este fluxo. Não envie o JSON ou token por chat e não os publique no GitHub.

Referência oficial: https://developers.google.com/workspace/calendar/api/quickstart/python

## Instalação e autorização no computador

Com Python 3.10+ instalado, abra um terminal na pasta do projeto:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py --google-connect
```

O navegador abre a autorização oficial do Google. Entre na conta adicionada como usuário de teste, confira a permissão de leitura e autorize se estiver de acordo. O programa aguarda até três minutos. O token de renovação ficará em `data/google_token.json`, ignorado pelo Git. Em modo de teste externo, o Google pode exigir nova autorização após expirar a concessão.

Inicie o aplicativo com:

```powershell
.\.venv\Scripts\python.exe app.py
```

Ou use `Iniciar.bat`, que prioriza a `.venv` quando ela existe. Se o painel já estiver aberto em outra execução, encerre o terminal anterior com Ctrl+C antes de iniciar a versão atualizada.

## Demonstração real para o professor

1. No Google Calendar, crie um evento de teste para hoje, por exemplo “Estudar automação”.
2. Abra Progresso e clique em **Sincronizar Google Calendar**.
3. Confira `GOOGLE OK` no histórico e o compromisso em Lembretes e atividades / Meu dia.
4. Mude o horário no Google e aguarde o próximo ciclo ou sincronize novamente.
5. Mostre que a tarefa atualiza em vez de duplicar e que marcar o checkbox persiste após recarregar.

O painel atualiza ao navegar ou recarregar. A sincronização de fundo independe de recarregar a página, mas exige o programa aberto.

## O que ainda é simulado

As notificações do modo demo continuam locais. Esta alteração entrega **uma integração externa real**, o Google Calendar. Ela não implementa Telegram nem transforma o destino local de notificações em serviço externo. Para uma avaliação que exija duas integrações externas, ainda falta configurar a segunda.

## Solução de problemas

- `GOOGLE ERRO`: confira dependências, API habilitada, usuário de teste e autorização. A última cópia local fica preservada.
- Token revogado/expirado: execute novamente `app.py --google-connect`. Se a renovação falhar, renomeie `data/google_token.json` e repita a autorização.
- Agenda secundária: copie `.env.example` para `.env` e preencha `GOOGLE_CALENDAR_ID` com o ID da agenda à qual a conta tem acesso.
- O escopo de leitura não permite criar nem alterar eventos pela aplicação.
- Para desconectar, encerre o programa, remova a autorização na sua Conta Google e remova o token local.

Contrato de consulta: https://developers.google.com/workspace/calendar/api/v3/reference/events/list
