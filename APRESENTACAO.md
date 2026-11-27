# Roteiro de apresentação — até 5 minutos

## Google Calendar: demonstração adicional

Depois de configurar e autorizar conforme GOOGLE_CALENDAR.md, crie um evento no Google Calendar, sincronize pelo painel e mostre o cadastro local. Explique OAuth somente de leitura, consulta HTTPS, conversão JSON e atualização sem duplicatas. Antes da autorização real, apresente como implementação pendente de configuração. O destino de notificações continua simulado.


## Antes de apresentar

- Inicie o programa e confira as três portas disponíveis.
- Abra o painel no navegador e o código no editor.
- Deixe tarefas pendentes para demonstrar as notificações.
- Faça capturas reais de Meu dia e Progresso para o README.
- Leia o guia e pratique uma alteração pequena no código.

## Problema — 1 minuto

“Quero organizar minha rotina de trabalho, faculdade, cursos e exercícios. Criei o RotinaFlow para reunir atividades e registrar o que concluí. Esta versão usa dados fictícios e integrações locais simuladas. Os cadastros e conclusões são persistidos de verdade no SQLite.”

## Arquitetura — 1 minuto

“O navegador acessa um servidor Python. Um agendador consulta uma agenda HTTP autenticada, recebe JSON, filtra por data, horário e conclusão e envia uma mensagem para outro serviço HTTP. Os resultados ficam no banco. Não é apenas repasse de dados: há validação, transformação e controle de duplicidade.”

Mostre o diagrama no README e a função `automate()`.

## Demonstração — 2 minutos

1. Mostre Meu dia e alterne o almoço.
2. Marque uma atividade como concluída e recarregue para mostrar persistência.
3. Cadastre um estudo ou exercício com descrição e link.
4. Abra Progresso e mostre os indicadores.
5. Clique em Demonstrar integrações e mostre os registros de notificações.
6. Explique que o botão ignora o horário para a demo; o polling autônomo segue o horário.

## Perguntas — 1 minuto

**Por que Python?** Biblioteca padrão suficiente e código concentrado para facilitar o estudo.

**Onde ficam os tokens?** Em memória por padrão ou em variável de ambiente. `.env` está ignorado pelo Git.

**E se a rede falhar?** Timeout, registro de erro e nova tentativa no ciclo seguinte dentro da janela de horário.

**São integrações reais com Google/Telegram?** Não. São dois serviços locais simulados, com comunicação HTTP real. Adaptadores externos são melhoria futura e precisam ser concluídos caso a simulação não seja aceita.

**O que falta para produção?** Integrações externas, políticas de acesso, backup e fila de entrega mais robusta. O servidor atual é para uso local.

**Como provar o agendamento?** Cadastre uma tarefa para o próximo minuto e atualize o histórico após o ciclo de polling.

**Qual foi o uso de IA?** Auxílio na estrutura, implementação e documentação. Explique o código com suas palavras e não alegue domínio sem estudar.
