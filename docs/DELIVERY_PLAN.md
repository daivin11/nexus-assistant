# Entrega para teste e demonstração

Implementar sessões por atividade no monitor existente, sem nova dependência:
- uma sessão por vez, nome/contexto, base inicial, amostras CPU/RAM a cada 2s;
- marcadores manuais, encerramento e comparação de execuções de mesmo nome;
- até 30 minutos, 100 eventos, 30 sessões locais; interrupções identificadas;
- relatório determinístico sem inferência causal; exportação JSON;
- retirar Gesture da apresentação e simplificar inicialização Windows;
- verificar API, fluxo completo no navegador, regressões e instruções de gravação.

Escolha técnica: reaproveitar coletor psutil e SQLite. O núcleo funciona sem modelo de IA.
O usuário já solicitou finalizar o diferencial discutido e a demonstração; sem expansão para instalador ou treinamento de IA.
