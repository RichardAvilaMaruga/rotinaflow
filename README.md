# RotinaFlow

 RotinaFlow

## Atualização: Google Calendar

A versão atual inclui um adaptador real, somente de leitura, para Google Calendar. Com OAuth autorizado, sincroniza hoje e os próximos sete dias automaticamente a cada 60 segundos, preservando conclusões e evitando duplicatas. Veja **[GOOGLE_CALENDAR.md](GOOGLE_CALENDAR.md)** para configurar API, cliente desktop e autorização. O botão **Progresso → Sincronizar Google Calendar** permite disparo imediato.

**Estado da conexão:** código implementado e testado offline. A conta do usuário ainda precisa configurar o Google Cloud e autorizar o acesso para validar a sincronização real. Notificações continuam simuladas no modo demo. A descrição dos mocks abaixo continua aplicável ao modo sem autorização Google. A integração Google exige instalar requirements.txt.

Assistente pessoal local para reunir faculdade, cursos, exercícios e compromissos em uma rotina com checklist. Projeto demonstrativo de Automação e Programabilidade em Redes.

## 1. Problema resolvido

Atividades espalhadas dificultam reservar tempo para estudar e manter uma rotina. O painel reúne os compromissos do dia, registra conclusões e automatiza lembretes. Os cadastros iniciais são fictícios; os registros feitos na interface são reais e persistidos localmente. Não são alegados ganhos medidos de produtividade ou saúde.

## 2. Arquitetura e funcionamento

```mermaid
flowchart LR
    A[Agendador Python: 60 segundos] --> B[Agenda HTTP :8766]
    B --> C[JSON: validação e filtro de data e horário]
    C --> D[Consulta de conclusões e deduplicação SQLite]
    D --> E[Webhook de notificações HTTP :8767]
    E --> F[Histórico verificável no painel]
    G[Interface web :8765] --> H[API Python]
    H --> D
```

As duas integrações são serviços HTTP locais simulados, em portas distintas, iniciados pelo mesmo programa. Não são Google Calendar nem Telegram e não há integração com Udemy: os cursos são cadastrados manualmente. Os mocks usam dados reais do cadastro local e autenticação Bearer. O arquivo `.env` permite substituir os dois endereços por serviços HTTP que cumpram o contrato descrito abaixo.

O gatilho automático verifica a agenda a cada minuto. Envia atividades com início entre agora e 15 minutos atrás, ainda não concluídas nem notificadas naquele dia. Falhas ficam no histórico e são tentadas no próximo ciclo enquanto estiverem nessa janela. Não há recuperação de lembretes antigos após fechar o aplicativo.

O botão **Progresso → Demonstrar integrações** ignora o horário e a deduplicação para uma demonstração repetível; continua filtrando a data e as conclusões. Isso é um disparo de demonstração, separado do gatilho autônomo.

## 3. Tecnologias e requisitos atendidos

| Requisito | Implementação |
|---|---|
| Python | Servidor, agendador e regras em `app.py` |
| Duas integrações em rede | Agenda HTTP e receptor HTTP de notificações, ambos simulados |
| Dados estruturados | JSON validado, filtrado e transformado em mensagem |
| Autenticação | Bearer gerado em memória ou configurado no ambiente |
| Gatilho e saída | Polling de 60 s; mensagens e auditoria no SQLite |
| Resiliência | Timeout de 8 s, tratamento de falhas e registro explícito |

Biblioteca padrão: `http.server`, `urllib`, `sqlite3`, `threading`, `datetime`, `json`, `secrets`. Interface em HTML, CSS e JavaScript sem dependências externas.

**Limite acadêmico:** o enunciado pede utilidade real/em produção. Esta versão é um protótipo funcional com integrações simuladas, conforme o escopo solicitado. O professor precisa aceitar a simulação ou será necessário configurar duas integrações reais antes da avaliação. Não apresente o protótipo como se já estivesse integrado a serviços externos.

## 4. Pré-requisitos e execução

1. Instale Python 3.10 ou superior, disponível no PATH.
2. Extraia a pasta do projeto.
3. Abra um terminal nessa pasta e execute `python app.py` (ou `py -3 app.py`). Também pode tentar `Iniciar.bat`.
4. Acesse **http://127.0.0.1:8765**. O navegador deve abrir automaticamente.
5. Mantenha o terminal aberto. Use Ctrl+C para encerrar.

O modo demo dispensa instalação. Para Google Calendar, instale requirements.txt. As portas 8765, 8766 e 8767 precisam estar disponíveis. O programa só escuta em `127.0.0.1`, para uso no próprio computador; não foi projetado para publicação na internet.

O banco será criado em `data/rotina.db`. Fechar o navegador não encerra o programa. Fechar o programa interrompe os lembretes. Os exemplos são criados uma única vez. Para começar do zero, encerre o aplicativo e renomeie a pasta `data` para preservá-la como backup.

### Configuração opcional

Copie `.env.example` para `.env`. Não publique `.env` nem `data/` no GitHub. Valores vazios de token geram uma credencial aleatória por execução. Os mocks a compartilham em memória. Integrações remotas devem usar HTTPS e um token configurado; este protótipo usa o mesmo token nos dois destinos, por simplicidade.

**Contrato da agenda:** GET na `AGENDA_URL`, cabeçalho `Authorization: Bearer <token>`, resposta:

```json
{"events":[{"id":1,"title":"Estudar Python","start":"12:40","day":"2026-11-27"}]}
```

**Contrato de notificações:** POST na `NOTIFY_URL`, mesmo cabeçalho, corpo:

```json
{"text":"12:40 · Estudar Python","event_id":1,"day":"2026-11-27"}
```

Resposta esperada: `{"ok":true}`. IDs da agenda devem corresponder aos IDs locais para acompanhar conclusões. APIs de Telegram/Google não implementam necessariamente esse contrato: precisam de adaptadores. O adaptador Google foi adicionado, consulte GOOGLE_CALENDAR.md.

### Recursos da interface

- Meu dia: checklist por data, horários e modelos de almoço às 12h ou 13h.
- Faculdade e Estudos: título, descrição, link, horários e recorrência.
- Exercícios: cadastro de referências em vídeo por URL, orientações e horários. Links abrem em outra aba; não há upload nem player embutido.
- Progresso: conclusão do dia, minutos planejados de itens concluídos e contagens dos últimos 7 dias.
- Lembretes e atividades: eventos únicos, diários e anuais (aniversários).
- Cadastro, edição e exclusão em todas as áreas. A rotina diária se repete inclusive em fins de semana; selecionar dias da semana fica no roadmap.

## 5. Demonstração e resultados

1. Abra Meu dia e marque uma tarefa: a quantidade concluída muda.
2. Recarregue a página: o checkbox permanece salvo.
3. Cadastre uma atividade em Estudos, diária, com horário e link.
4. Confira que ela também aparece no Meu dia.
5. Abra Progresso e clique em Demonstrar integrações.
6. Confira registros `NOTIFICAÇÃO DEMO` e o total enviado. A tarefa concluída é ignorada.
7. Execute os testes: `python -m unittest -v test_app.py`.

Para evidenciar o gatilho autônomo, cadastre uma atividade começando no próximo minuto e mantenha o programa aberto. Após o horário, atualize Progresso para ver o registro. O histórico não se atualiza sozinho na tela.

Inclua no repositório capturas reais de Meu dia e da central de automação, feitas durante sua execução. Não publique dados pessoais nos prints.

## 6. Melhorias futuras

1. Notificações reais pelo Telegram, com credenciais separadas por serviço.
2. Seleção de dias da semana, reagendamento e tratamento de conflitos.
3. Fila persistente de notificações, exportação e backup dos dados.

## Autoria e uso de IA

Projeto desenvolvido com auxílio de IA. Onde tive que estudar as decisões, executar os testes e conseguir alterar o programa.
