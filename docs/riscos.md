# Riscos e pendências (05/11/2026)

Lista para avaliar depois, do MIRA (`mira-mvp`) e do portal (`mira-portal`). Nada aqui foi corrigido. Cada correção que muda o comportamento passa pela Fase 1.

## Alta

1. **[MIRA] Vídeo marcado acima de 50 MB trava a fila de envio.**
   - **O que acontece:** o portal recusa arquivo acima de 50 MB, que é o limite do bucket `videos` e do plano gratuito. Se a recusa vier como erro 4xx, o envio para e tenta de novo a cada abertura, sempre recusado. Se o envio estourar o tempo, ele tenta de novo a cada 30 s.
   - **Efeito:** em qualquer um dos dois casos, os registros que vêm depois ficam presos atrás do vídeo, inclusive os das câmeras.
   - **Já aconteceu:** em 04/11, com o vídeo do drone, o item foi tirado da fila à mão.
   - **Caminho:** não mandar vídeo acima do limite, ou tirar da fila o item recusado.
2. **[MIRA] O vídeo marcado sai na resolução do original.**
   - **O que acontece:** um minuto de vídeo do drone em 4K deu 1,8 GB. Vídeo de drone nunca fica disponível no **Baixar vídeo**, e cai no item 1.
   - **Caminho:** gravar o vídeo marcado reduzido, por exemplo em 1280x720.
3. **[MIRA] Licenças para venda.**
   - **O que acontece:** o YOLO/Ultralytics é AGPL-3.0, e uso comercial exige licença. O modelo de luvas e óculos (`mira_maos.pt`) foi treinado com o SH17, que é CC BY-NC-SA, de uso não comercial.
   - **Caminho:** resolver as duas licenças antes de entregar o MIRA a um cliente.
4. **[MIRA + Portal] LGPD no reconhecimento de pessoas** (05/11/2026).
   - **O que acontece:** as fotos em `rostos/` e as assinaturas calculadas delas são dado pessoal sensível (biometria, LGPD art. 5º, II e art. 11). O nome de quem estava sem EPI fica guardado no portal.
   - **Efeito:** para a demonstração com o Ricardo não há problema. Com funcionários de cliente, sem base legal, o cliente fica exposto.
   - **Caminho:** antes de cadastrar funcionários, definir a base legal (consentimento ou a obrigação de fiscalizar EPI da NR-6), avisar os funcionários e decidir quanto tempo os nomes ficam no portal.

## Média

5. **[MIRA] Não há como rodar sem mandar ao portal.** Com o `portal.json` na pasta, tudo vai para o portal. Hoje, a única forma de rodar só no notebook é tirar o arquivo da pasta.
6. **[MIRA] A janela de abertura em tela cheia não cabe em tela pequena** (trabalho em andamento).
   - **O que acontece:** o bloco tem 840 px de altura. Num notebook de 1366x768, o botão Fechar e a dica de teclas ficam para fora.
   - **Para decidir:** (a) logo menor e linhas mais juntas em tela baixa; (b) deixar como está.
7. **[MIRA] O vídeo pode abrir atrás da janela de abertura em tela cheia.** O teste não foi conclusivo, porque outra janela ficou na frente. Se acontecer, minimizar a janela de abertura ao clicar Iniciar.
8. **[MIRA] Codec em outro computador.** Neste notebook aparece o aviso `Failed to load OpenH264 library`, mesmo assim o vídeo sai em H.264. Em outro computador, o MIRA pode cair no `mp4v`, que toca no VLC e no player do Windows, mas talvez não no navegador.
9. **[Portal] Plano gratuito do Supabase.**
   - O projeto pausa depois de 7 dias sem uso.
   - O Storage tem 1 GB e não apaga nada sozinho.
   - Cada arquivo pode ter no máximo 50 MB.
10. **[Portal] Chave vazada.**
   - **O que acontece:** quem tiver a chave de uma câmera, ou a chave de vídeo, consegue mandar registros falsos para aquela câmera ou empresa. As chaves ficam em texto no `portal.json` do notebook.
   - **Caminho:** gerar a chave de novo (`nova_chave_camera` ou `nova_chave_video`), que invalida a antiga.
11. **[MIRA] Relógio do notebook.** O registro vai com a hora do notebook. Com o relógio errado, ele cai no dia errado do portal.

## Baixa

12. **[MIRA] Ícone branco sem fundo.** Fica fraco em fundo claro, como a barra de título da janela e a barra de tarefas no tema claro. O atalho da área de trabalho pode demorar a trocar de ícone (cache do Windows).
13. **[MIRA] Tela cheia em mais de um monitor.** Vale só para o monitor em que a janela abre.
14. **[MIRA] Marca MIRA dentro do vídeo marcado.** A faixa "MIRA | Verificacao de EPI" e o símbolo continuam no vídeo que o cliente baixa, mesmo com o portal white label.
15. **[Portal] Logo da empresa.**
   - Precisa ser a versão clara e sem fundo, senão some no menu azul.
   - Para trocar, suba a logo com outro nome de arquivo, porque com o mesmo nome o navegador pode mostrar a antiga.
16. **[Portal] Momento no vídeo um pouco atrasado.** O status só é confirmado depois de ~1,5 s (45 quadros), e o momento mostrado é o da confirmação.
17. **[Portal] O mesmo vídeo analisado duas vezes vira duas linhas** na seção Vídeos.
18. **[Portal] Upload teórico por um usuário da própria empresa.**
   - **O que acontece:** um usuário logado da empresa consegue ler o `id_local` dos vídeos dela. Com ele, poderia subir um arquivo num vídeo que ainda não tem arquivo.
   - **Limite:** não afeta outras empresas e não troca um arquivo que já existe.
19. **[Portal] Erro no log do servidor de desenvolvimento.**
   - **O que aparece:** `Date.now()` durante a pré-renderização, apontando para o `MarcaEmpresa` em `app/(portal)/layout.tsx`, e `ERR_STREAM_DESTROYED`.
   - **Situação:** o `next build` passa (conferido em 05/11). Ainda não foi investigado.

## Pendências

- **Janela de abertura em tela cheia (Fase 2 parada):**
  - decidir o item 6 e testar o item 7;
  - escrever a documentação: README seção 4.1, `CLAUDE.md` item 3 e `marca/CLAUDE.md`, que ainda diz que a `mira-logo.png` tem 280 px quando agora ela tem 420.
- **Login com cantos de 4 px:** o plano está em `mira-portal/.claude/plans/login-arredondado.md`, esperando "Fase 1 aprovada". Hoje o login está com 12 px.
- **Registros de teste no portal:** a seção Vídeos da empresa MIRA tem as duas análises do vídeo do drone de 04/11. Decidir se apaga.
- **Diagrama:** reexportar o `docs/arquitetura.png` a partir do `docs/arquitetura.excalidraw`.
- **Planos antigos:**
  - Reconexão automática (`.claude/plans/reconexao-automatica.md`): adiado, e o PR #3 do Vitor já cobre parte.
  - Bota de segurança (`.claude/plans/botas.md`): Fase 1 escrita, sem aprovação, nada implementado.
