# Gerenciador de Usuários Google Workspace

Aplicação **tudo em um lugar**: um único arquivo de script (`app.gs`) e um painel único (`Painel.html`) para consultar, criar, resetar senha, gerenciar grupos e desativar/reativar usuários do Google Workspace (Admin SDK).

## Estrutura

```
gerenciador-usuarios-google/
├── app.gs        # Todo o código (config, boot, infra, layout, consulta, senha, grupos, etc.)
├── Painel.html   # Interface única (sidebar) para executar todas as ações
└── README.md     # Este arquivo
```

## Como usar no Google Sheets

1. **Criar ou abrir uma planilha** no Google Sheets.
2. **Abrir o editor de script**: Extensões → Apps Script.
3. **Substituir o conteúdo** do arquivo `Code.gs` pelo conteúdo de `app.gs`.
4. **Criar o arquivo do painel**: no Apps Script, clique em **+** ao lado de "Arquivos", escolha **HTML** e nomeie como `Painel`. Cole o conteúdo de `Painel.html`.
5. **Ativar a API**: no projeto do Apps Script, em **Serviços**, adicione **Google Admin Directory API** (nome de referência: `AdminDirectory`).
6. **Configurar** (se necessário): no topo de `app.gs`, edite `CFG` (por exemplo `CUSTOMER_ID`, `SENHAS.PADRAO`, `SENHAS.ALUNO`).
7. **Salvar e recarregar a planilha**: ao abrir a planilha, o menu **Gerenciar Usuários** e **Consulta Exclusão** aparecem. Use **Utilitários → Abrir painel (tudo em um lugar)** para abrir o painel lateral.

## Permissões

- A planilha deve ser usada por uma conta com permissões de **super administrador** (ou equivalente) no Google Workspace.
- Na primeira execução, será pedida autorização para acessar a Directory API.

## Painel (tudo em um lugar)

No menu: **Gerenciar Usuários → Utilitários → Abrir painel (tudo em um lugar)**.

No painel lateral você pode:

- **Consulta**: buscar por nome, por e-mail, reativar contas suspensas.
- **Criação (Acesso)**: atualizar listas, gerar e-mails, criar usuários.
- **Reset de Senha**: resetar senhas.
- **Grupos de e-mail**: atualizar lista, processar (adicionar/remover), criar grupo.
- **Desativar / Reativar**: desativar ou reativar usuários.
- **Consulta Exclusão**: consultar e-mails excluídos e restaurar usuários.
- **Utilitários**: aplicar layout, preparar estrutura, limpar campos, diagnóstico.

Cada botão leva você à aba correspondente da planilha e executa a ação.

## Abas da planilha

| Aba | Uso |
|-----|-----|
| Consulta | Nome ou e-mail na coluna A ou B; depois use Buscar por NOME ou por E-MAIL. |
| Criação Acesso Usuários | Nome, senha, alterar senha, OU, domínio; Gerar e-mails e Criar usuários. |
| Desativação de E-mail | E-mails na coluna A; Desativar ou Reativar. |
| Reset de Senha | E-mail, senha aplicada, alterar no 1º acesso; Resetar senhas. |
| grupos de e-mail | Ação (Adicionar/Remover), e-mail, grupo; Processar. |
| Consulta Exclusão | E-mails na coluna A; Consultar excluídos e depois Restaurar. |
| Logs | Preenchida automaticamente com as ações. |
| Listas | OUs e domínios (oculta por padrão). |

## Observações

- **Senhas padrão** e **customer ID** estão em `CFG` no início de `app.gs`. Ajuste conforme seu ambiente (evite commitar senhas em repositórios públicos).
- Restauração de usuários excluídos só é possível dentro do prazo (ex.: 20 dias), conforme a política do Google.
