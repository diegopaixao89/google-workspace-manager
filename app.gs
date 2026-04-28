/**
 * Gerenciador de Usuários Google Workspace
 * Aplicação única: todo o código em um único arquivo.
 * Uso: Google Apps Script vinculado a uma planilha; ative Admin SDK (Directory API).
 */

/************ CONFIG ************/
const CFG = {
  TZ: "America/Sao_Paulo",
  CUSTOMER_ID: "my_customer",
  SENHAS: { PADRAO: "Raiz@2026", ALUNO: "ead@2026" },
  SHEETS: {
    CONSULTA: "Consulta",
    CR_ACESSO: "Criação Acesso Usuários",
    DESAT: "Desativação de E-mail",
    RESET: "Reset de Senha",
    GRUPOS: "grupos de e-mail",
    LISTAS: "Listas",
    LOGS: "Logs"
  },
  HEADERS: {
    CONSULTA: [
      "Nome Completo", "E-mail", "Status", "Nova Senha", "Resultado", "Último Login", "Data de Criação", "Criado por"
    ],
    CRIACAO_ACESSO: [
      "Nome", "Senha", "Alterar Senha", "OU", "Dominio", "E-mail Gerado", "Status"
    ],
    DESAT: ["Email", "Status"],
    RESET: ["E-mail", "Senha Aplicada", "Alterar no 1º acesso", "Status"],
    GRUPOS: ["Ação (Criar/Adicionar/Remover)", "E-mail do usuário(s)", "Grupo", "Resultado"],
    LOGS: ["Data/Hora", "Ação", "Usuário", "Detalhe"]
  },
  DOC_FLAGS: { SETUP_DONE: "SETUP_DONE_V23_EMAIL_RULE" }
};

/************ BOOT ************/
function onInstall() {
  onOpen();
  try { Infra.setupInicial(true); } catch (e) { Logger.log(e); }
}

function onOpen() {
  const ui = SpreadsheetApp.getUi();

  ui.createMenu("Gerenciar Usuários")
    .addSubMenu(
      ui.createMenu("Consulta")
        .addItem("Buscar por NOME", "Consulta.buscarUsuariosPorNome")
        .addItem("Buscar por E-MAIL", "Consulta.buscarUsuariosPorEmail")
        .addItem("Reativar contas suspensas", "Consulta.reativarContasSuspensas")
    )
    .addSubMenu(
      ui.createMenu("Criação (Acesso)")
        .addItem("Atualizar listas (OUs + Domínios)", "CriacaoAcesso.atualizarListas")
        .addItem("Gerar e-mails", "CriacaoAcesso.gerarEmails")
        .addItem("Criar usuários", "CriacaoAcesso.criarUsuarios")
    )
    .addSubMenu(
      ui.createMenu("Reset de Senha")
        .addItem("Resetar senhas", "Senha.resetarSenhas")
    )
    .addSubMenu(
      ui.createMenu("Grupos de e-mail")
        .addItem("Atualizar lista de grupos", "Grupos.atualizarListaGrupos")
        .addItem("Processar (Criar/Adicionar/Remover)", "Grupos.processar")
        .addItem("Criar grupo de e-mail", "Grupos.criarGrupo")
    )
    .addSubMenu(
      ui.createMenu("Desativar e Reativar")
        .addItem("Desativar", "Desativacao.desativarUsuarios")
        .addItem("Reativar", "Desativacao.reativarUsuarios")
    )
    .addSubMenu(
      ui.createMenu("Utilitários")
        .addItem("Abrir painel (tudo em um lugar)", "UI.abrirPainel")
        .addItem("Aplicar layout", "Layout.aplicarTudo")
        .addItem("Preparar estrutura", "Infra.setupInicial")
        .addItem("Limpar campos (entradas manuais)", "Limpeza.limparCampos")
        .addItem("Remover abas de criação antigas", "Infra.removerAbasCriacao")
        .addItem("Diagnóstico de permissões/APIs", "Diagnostico.executar")
    )
    .addToUi();

  ui.createMenu("Consulta Exclusão")
    .addItem("Consultar e-mails excluídos", "consultarEmailsExcluidos")
    .addItem("Restaurar usuários listados", "restaurarUsuariosExcluidos")
    .addToUi();

  const p = PropertiesService.getDocumentProperties();
  if (p.getProperty(CFG.DOC_FLAGS.SETUP_DONE) !== "1") Infra.setupInicial(true);
}

/************ INFRA ************/
const Infra = {
  setupInicial(force) {
    if (typeof force === "undefined") force = false;
    const props = PropertiesService.getDocumentProperties();
    if (props.getProperty(CFG.DOC_FLAGS.SETUP_DONE) === "1" && !force) return;

    this._ensureSheetWithHeaders(CFG.SHEETS.CONSULTA, CFG.HEADERS.CONSULTA);
    this._ensureSheetWithHeaders(CFG.SHEETS.CR_ACESSO, CFG.HEADERS.CRIACAO_ACESSO);
    this._ensureSheetWithHeaders(CFG.SHEETS.DESAT, CFG.HEADERS.DESAT);
    this._ensureSheetWithHeaders(CFG.SHEETS.RESET, CFG.HEADERS.RESET);
    this._ensureSheetWithHeaders(CFG.SHEETS.GRUPOS, CFG.HEADERS.GRUPOS);
    this._ensureSheetWithHeaders("Consulta Exclusão", ["E-mail", "Data Exclusão", "Excluído por", "Status", "Ação", "ID"]);

    const listas = this._ensureSheetWithHeaders(CFG.SHEETS.LISTAS, []);
    this._ensureSheetWithHeaders(CFG.SHEETS.LOGS, CFG.HEADERS.LOGS);

    this._aplicarValidacoesReset();
    this._aplicarValidacoesCriacaoAcesso();

    CriacaoAcesso.atualizarListas();
    Grupos.atualizarListaGrupos();

    try { listas.hideSheet(); } catch (e) {}

    Layout.aplicarTudo();
    SpreadsheetApp.flush();

    props.setProperty(CFG.DOC_FLAGS.SETUP_DONE, "1");
    this.logger("Setup inicial", "-", "OK");
  },

  removerAbasCriacao() {
    const ss = SpreadsheetApp.getActive();
    const nomes = ["Criação Usuários Alunos", "Criação Usuários Normais"];
    let removidas = 0;
    nomes.forEach(function (n) {
      const sh = ss.getSheetByName(n);
      if (!sh) return;
      try {
        if (ss.getSheets().length === 1) ss.insertSheet("Temp");
        ss.deleteSheet(sh);
        removidas++;
        Infra.logger("Remover abas criação", n, "OK");
      } catch (e) {
        Infra.logger("Remover abas criação", n, "ERRO", e.message);
      }
    });
    SpreadsheetApp.getActive().toast(removidas ? "Abas removidas: " + removidas : "Nenhuma aba de criação encontrada.", "Remoção de abas", 4);
  },

  _ensureSheetWithHeaders(name, headers) {
    const ss = SpreadsheetApp.getActiveSpreadsheet();
    const sh = ss.getSheetByName(name) || ss.insertSheet(name);
    if (headers && headers.length) {
      sh.getRange(1, 1, 1, headers.length).setValues([headers]);
    }
    return sh;
  },

  _aplicarValidacoesCriacaoAcesso() {
    const s = SpreadsheetApp.getActive().getSheetByName(CFG.SHEETS.CR_ACESSO);
    if (!s) return;

    const rows = Math.max(1, s.getMaxRows() - 1);
    const ruleYN = SpreadsheetApp.newDataValidation()
      .requireValueInList(["Sim", "Não"], true)
      .setAllowInvalid(false)
      .build();
    s.getRange(2, 3, rows, 3).setDataValidation(ruleYN);

    const listas = SpreadsheetApp.getActive().getSheetByName(CFG.SHEETS.LISTAS) || SpreadsheetApp.getActive().insertSheet(CFG.SHEETS.LISTAS);
    const lastOU = listas.getRange("A:A").getValues().filter(function (r) { return r[0]; }).length || 1;
    const lastDom = listas.getRange("B:B").getValues().filter(function (r) { return r[0]; }).length || 1;

    const rOU = listas.getRange(1, 1, lastOU, 1);
    const rDom = listas.getRange(1, 2, lastDom, 2);

    const ruleOU = SpreadsheetApp.newDataValidation().requireValueInRange(rOU, true).setAllowInvalid(false).build();
    const ruleDom = SpreadsheetApp.newDataValidation().requireValueInRange(rDom, true).setAllowInvalid(false).build();

    s.getRange(2, 4, rows, 4).setDataValidation(ruleOU);
    s.getRange(2, 5, rows, 5).setDataValidation(ruleDom);
  },

  _aplicarValidacoesReset() {
    const s = SpreadsheetApp.getActive().getSheetByName(CFG.SHEETS.RESET);
    if (!s) return;

    const rows = Math.max(1, s.getMaxRows() - 1);
    const ruleSenha = SpreadsheetApp.newDataValidation()
      .requireValueInList([CFG.SENHAS.PADRAO, CFG.SENHAS.ALUNO], true)
      .setAllowInvalid(false)
      .build();
    const ruleYN = SpreadsheetApp.newDataValidation()
      .requireValueInList(["Sim", "Não"], true)
      .setAllowInvalid(false)
      .build();

    s.getRange(2, 2, rows, 2).setDataValidation(ruleSenha);
    s.getRange(2, 3, rows, 3).setDataValidation(ruleYN);
  },

  logger() {
    try {
      let args = Array.prototype.slice.call(arguments);
      let acao = args[0], usuario = args[1], detalhe = args[2], extra = args[3];
      if (!acao) acao = "-";

      const s = SpreadsheetApp.getActive().getSheetByName(CFG.SHEETS.LOGS) || SpreadsheetApp.getActive().insertSheet(CFG.SHEETS.LOGS);
      if (s.getLastRow() === 0) s.appendRow(CFG.HEADERS.LOGS);

      let det = "";
      if (extra !== undefined && detalhe !== undefined) det = String(detalhe) + (extra ? " | " + extra : "");
      else if (detalhe !== undefined) det = String(detalhe);

      s.appendRow([new Date(), acao, usuario || "-", det]);
    } catch (e) { Logger.log("logger: " + e); }
  }
};

/************ LAYOUT ************/
const Layout = {
  aplicarTudo() {
    try {
      this._formatConsulta();
      this._formatCriacaoAcesso();
      this._formatDesat();
      this._formatReset();
      this._formatGrupos();

      SpreadsheetApp.getActive().toast("Layout aplicado nas abas.", "Layout", 4);
      Infra.logger("Layout", "-", "Aplicado");
    } catch (e) {
      Infra.logger("Layout", "-", "ERRO", e.message);
      throw e;
    }
  },

  _applyHeader(sheet, cols) {
    sheet.setFrozenRows(1);
    sheet.getRange(1, 1, 1, cols).setFontWeight("bold").setBackground("#f1f3f4");
  },

  _autoSize(sheet) { try { sheet.autoResizeColumns(1, sheet.getMaxColumns()); } catch (e) {} },

  _formatConsulta() {
    const s = SpreadsheetApp.getActive().getSheetByName(CFG.SHEETS.CONSULTA);
    if (!s) return;
    this._applyHeader(s, CFG.HEADERS.CONSULTA.length);
    s.setColumnWidths(1, 1, 240); s.setColumnWidths(2, 1, 280); s.setColumnWidths(3, 1, 90);
    s.setColumnWidths(4, 1, 140); s.setColumnWidths(5, 1, 280); s.setColumnWidths(6, 1, 150);
    s.setColumnWidths(7, 1, 160); s.setColumnWidths(8, 1, 220);
    this._autoSize(s);
  },

  _formatCriacaoAcesso() {
    const s = SpreadsheetApp.getActive().getSheetByName(CFG.SHEETS.CR_ACESSO);
    if (!s) return;
    this._applyHeader(s, CFG.HEADERS.CRIACAO_ACESSO.length);
    s.setColumnWidths(1, 1, 280); s.setColumnWidths(2, 1, 140);
    s.setColumnWidths(3, 1, 130); s.setColumnWidths(4, 1, 260);
    s.setColumnWidths(5, 1, 220); s.setColumnWidths(6, 1, 300);
    s.setColumnWidths(7, 1, 320);
    this._autoSize(s);
  },

  _formatDesat() {
    const s = SpreadsheetApp.getActive().getSheetByName(CFG.SHEETS.DESAT);
    if (!s) return;
    this._applyHeader(s, 2);
    s.setColumnWidths(1, 1, 340); s.setColumnWidths(2, 1, 360);
    this._autoSize(s);
  },

  _formatReset() {
    const s = SpreadsheetApp.getActive().getSheetByName(CFG.SHEETS.RESET);
    if (!s) return;
    this._applyHeader(s, 4);
    s.setColumnWidths(1, 1, 320); s.setColumnWidths(2, 1, 160);
    s.setColumnWidths(3, 1, 180); s.setColumnWidths(4, 1, 260);
    this._autoSize(s);
  },

  _formatGrupos() {
    const s = SpreadsheetApp.getActive().getSheetByName(CFG.SHEETS.GRUPOS);
    if (!s) return;
    this._applyHeader(s, 4);
    s.setColumnWidths(1, 1, 200); s.setColumnWidths(2, 1, 300);
    s.setColumnWidths(3, 1, 300); s.setColumnWidths(4, 1, 240);
    this._autoSize(s);
  }
};

/************ HELPERS ************/
function _fmt(dt) { return Utilities.formatDate(dt, CFG.TZ, "dd/MM/yyyy HH:mm"); }
function _norm(s) { return String(s || "").trim(); }
function _stripAccents(s) { return String(s || "").normalize("NFD").replace(/[\u0300-\u036f]/g, ""); }
function _onlyLettersSpaces(s) { return _stripAccents(String(s || "")).replace(/[^a-zA-Z\s]/g, ""); }

function mapUsuario(u) {
  const fullName = (u.name && (u.name.fullName || ((u.name.givenName || "") + " " + (u.name.familyName || "")).trim())) || "";
  const lastLogin = (!u.lastLoginTime || u.lastLoginTime === "1970-01-01T00:00:00.000Z") ? "Nunca fez login" : _fmt(new Date(u.lastLoginTime));
  const createdAt = u.creationTime ? _fmt(new Date(u.creationTime)) : "";
  const creationIso = u.creationTime || "";
  return { fullName: fullName, email: u.primaryEmail, status: u.suspended ? "Suspenso" : "Ativo", lastLogin: lastLogin, createdAt: createdAt, creationIso: creationIso, orgUnitPath: u.orgUnitPath || "/" };
}

function getUserByEmail(email) {
  const clean = _norm(email);
  if (!clean) return null;
  try {
    return mapUsuario(AdminDirectory.Users.get(clean));
  } catch (e) {
    if (/resource not found|notFound/i.test(String(e.message || ""))) return null;
    throw e;
  }
}

function _tokenizeName(q) {
  const stop = ["de", "da", "do", "das", "dos", "e"];
  return _stripAccents(String(q || "").toLowerCase())
    .split(/\s+/)
    .filter(Boolean)
    .filter(function (t) { return stop.indexOf(t) === -1; });
}

function _tokensAllInFullName(tokens, fullName) {
  const name = " " + _stripAccents(String(fullName || "").toLowerCase()) + " ";
  return tokens.every(function (t) { return name.indexOf(" " + t + " ") !== -1 || name.indexOf(t) !== -1; });
}

function buscarUsuariosPorNomeFlexivel(nomeBusca) {
  const tokens = _tokenizeName(nomeBusca);
  if (tokens.length < 2) return [];

  const seed = tokens[0];
  let pageToken;
  const candidatos = [];

  do {
    const resp = AdminDirectory.Users.list({
      customer: CFG.CUSTOMER_ID,
      maxResults: 200,
      pageToken: pageToken,
      query: "name:'" + seed + "'"
    });

    (resp.users || []).forEach(function (u) { candidatos.push(mapUsuario(u)); });
    pageToken = resp.nextPageToken;
  } while (pageToken);

  const matches = candidatos.filter(function (u) { return _tokensAllInFullName(tokens, u.fullName); });
  return matches;
}

function getUserByName(name) {
  const matches = buscarUsuariosPorNomeFlexivel(name);
  if (matches.length === 1) return matches[0];
  return null;
}

/************ CONSULTA ************/
const Consulta = {
  _preencherLinha(s, row, data) {
    if (!data) {
      s.getRange(row, 2, row, 8).setValues([["Não encontrado", "—", "", "Usuário não encontrado", "—", "—", "—"]]);
    } else {
      const criadoPor = "—";
      s.getRange(row, 2, row, 8).setValues([[data.email, data.status, "", "", data.lastLogin, (data.createdAt || "—"), criadoPor]]);
    }
  },

  buscarUsuariosPorNome() {
    const s = SpreadsheetApp.getActive().getSheetByName(CFG.SHEETS.CONSULTA);
    const last = s.getLastRow();
    if (last < 2) return;

    const vals = s.getRange(2, 1, last, 1).getValues();
    for (let i = 0; i < vals.length; i++) {
      const nome = _norm(vals[i][0]);
      if (!nome) continue;

      try {
        const matches = buscarUsuariosPorNomeFlexivel(nome);

        if (matches.length === 0) {
          this._preencherLinha(s, i + 2, null);
          s.getRange(i + 2, 5).setValue("Usuário não encontrado");
          Infra.logger("Consulta por nome", nome, "Não encontrado");
          continue;
        }

        if (matches.length > 1) {
          this._preencherLinha(s, i + 2, null);
          s.getRange(i + 2, 5).setValue("⚠️ Mais de um usuário encontrado – refine a busca (inclua mais sobrenomes)");
          Infra.logger("Consulta por nome", nome, "Ambíguo (" + matches.length + ")");
          continue;
        }

        const u = matches[0];
        s.getRange(i + 2, 1).setValue(u.fullName || nome);
        this._preencherLinha(s, i + 2, u);
        s.getRange(i + 2, 5).setValue("OK");
        Infra.logger("Consulta por nome", nome, "OK");
      } catch (e) {
        this._preencherLinha(s, i + 2, null);
        s.getRange(i + 2, 5).setValue("Erro: " + String(e && e.message ? e.message : e));
        Infra.logger("Consulta por nome", nome, "ERRO", String(e && e.message ? e.message : e));
      }
    }

    SpreadsheetApp.flush();
  },

  buscarUsuariosPorEmail() {
    const s = SpreadsheetApp.getActive().getSheetByName(CFG.SHEETS.CONSULTA);
    const last = s.getLastRow();
    if (last < 2) return;

    const vals = s.getRange(2, 2, last, 2).getValues();
    for (let i = 0; i < vals.length; i++) {
      const email = _norm(vals[i][0]);
      if (!email) continue;
      try {
        const u = getUserByEmail(email);
        if (u) {
          s.getRange(i + 2, 1).setValue(u.fullName || "—");
          this._preencherLinha(s, i + 2, u);
          s.getRange(i + 2, 5).setValue("OK");
          Infra.logger("Consulta por e-mail", email, "OK");
        } else {
          this._preencherLinha(s, i + 2, null);
          s.getRange(i + 2, 5).setValue("Usuário não encontrado");
          Infra.logger("Consulta por e-mail", email, "Não encontrado");
        }
      } catch (e) {
        this._preencherLinha(s, i + 2, null);
        s.getRange(i + 2, 5).setValue("Erro: " + String(e && e.message ? e.message : e));
        Infra.logger("Consulta por e-mail", email, "ERRO", String(e && e.message ? e.message : e));
      }
    }

    SpreadsheetApp.flush();
  },

  reativarContasSuspensas() {
    const s = SpreadsheetApp.getActive().getSheetByName(CFG.SHEETS.CONSULTA);
    const last = s.getLastRow();
    if (last < 2) return;

    const vals = s.getRange(2, 1, last, 6).getValues();
    for (let i = 0; i < vals.length; i++) {
      const email = _norm(vals[i][1]);
      const status = _norm(vals[i][2]);
      const nova = _norm(vals[i][3]);
      if (!email || !status) continue;

      if (status === "Suspenso") {
        if (!nova) {
          s.getRange(i + 2, 5).setValue("Senha não fornecida");
          Infra.logger("Reativar conta", email, "FALHA: Sem senha");
          continue;
        }
        try {
          AdminDirectory.Users.patch({ suspended: false, password: nova, changePasswordAtNextLogin: true }, email);
          s.getRange(i + 2, 5).setValue("Reativado e senha redefinida");
          Infra.logger("Reativar conta", email, "OK");
        } catch (e) {
          if (/resource not found|notFound/i.test(String(e.message || ""))) {
            s.getRange(i + 2, 5).setValue("Usuário não encontrado");
            Infra.logger("Reativar conta", email, "Não encontrado");
          } else {
            s.getRange(i + 2, 5).setValue("Erro: " + e.message);
            Infra.logger("Reativar conta", email, "ERRO", e.message);
          }
        }
      } else {
        s.getRange(i + 2, 5).setValue("Usuário já está ativo");
        Infra.logger("Reativar conta", email, "Ignorado: Já ativo");
      }
    }

    SpreadsheetApp.flush();
  }
};

/************ DESATIVAÇÃO ************/
const Desativacao = {
  desativarUsuarios() {
    const sheet = SpreadsheetApp.getActive().getSheetByName(CFG.SHEETS.DESAT);
    const last = sheet.getLastRow();
    if (last < 2) return;

    const data = sheet.getRange(2, 1, last, 1).getValues();
    for (let i = 0; i < data.length; i++) {
      const email = _norm(data[i][0]);
      if (!email) continue;

      try {
        const usuario = AdminDirectory.Users.get(email);
        if (usuario.suspended) {
          sheet.getRange(i + 2, 2).setValue("⚠️ Já está desativado");
          Infra.logger("Suspender", email, "Já estava desativado");
        } else {
          AdminDirectory.Users.update({ suspended: true }, email);
          sheet.getRange(i + 2, 2).setValue("✅ Desativado em " + _fmt(new Date()));
          Infra.logger("Suspender", email, "OK");
        }
      } catch (e) {
        if (/resource not found|notFound/i.test(String(e.message || ""))) {
          sheet.getRange(i + 2, 2).setValue("❌ Usuário não encontrado");
          Infra.logger("Suspender", email, "Não encontrado");
        } else {
          const msg = e && e.message ? e.message : String(e);
          sheet.getRange(i + 2, 2).setValue("❌ Erro: " + msg);
          Infra.logger("Suspender", email, "ERRO", msg);
        }
      }
    }
    SpreadsheetApp.flush();
  },

  reativarUsuarios() {
    const sheet = SpreadsheetApp.getActive().getSheetByName(CFG.SHEETS.DESAT);
    const last = sheet.getLastRow();
    if (last < 2) return;

    const data = sheet.getRange(2, 1, last, 1).getValues();
    for (let i = 0; i < data.length; i++) {
      const email = _norm(data[i][0]);
      if (!email) continue;

      try {
        const usuario = AdminDirectory.Users.get(email);
        if (!usuario.suspended) {
          sheet.getRange(i + 2, 2).setValue("ℹ️ Já está ativo");
          Infra.logger("Reativar", email, "Já ativo");
        } else {
          AdminDirectory.Users.update({ suspended: false }, email);
          sheet.getRange(i + 2, 2).setValue("✅ Reativado em " + _fmt(new Date()));
          Infra.logger("Reativar", email, "OK");
        }
      } catch (e) {
        if (/resource not found|notFound/i.test(String(e.message || ""))) {
          sheet.getRange(i + 2, 2).setValue("❌ Usuário não encontrado");
          Infra.logger("Reativar", email, "Não encontrado");
        } else {
          const msg = e && e.message ? e.message : String(e);
          sheet.getRange(i + 2, 2).setValue("❌ Erro: " + msg);
          Infra.logger("Reativar", email, "ERRO", msg);
        }
      }
    }
    SpreadsheetApp.flush();
  }
};

/************ RESET DE SENHA ************/
const Senha = {
  resetarSenhas() {
    const s = SpreadsheetApp.getActive().getSheetByName(CFG.SHEETS.RESET);
    const last = s.getLastRow();
    if (last < 2) return;

    const vals = s.getRange(2, 1, last, 3).getValues();

    const ruleSenha = SpreadsheetApp.newDataValidation()
      .requireValueInList([CFG.SENHAS.PADRAO, CFG.SENHAS.ALUNO], true)
      .setAllowInvalid(false)
      .build();

    const ruleYN = SpreadsheetApp.newDataValidation()
      .requireValueInList(["Sim", "Não"], true)
      .setAllowInvalid(false)
      .build();

    for (let i = 0; i < vals.length; i++) {
      const email = _norm(vals[i][0]);
      if (!email) continue;
      let senha = _norm(vals[i][1]);
      const alterar = String(_norm(vals[i][2]) || "Sim").toLowerCase() === "sim";

      try {
        const u = AdminDirectory.Users.get(email);
        if (!senha) {
          const ou = (u.orgUnitPath || "").toLowerCase();
          senha = ou.indexOf("aluno") !== -1 ? CFG.SENHAS.ALUNO : CFG.SENHAS.PADRAO;
          s.getRange(i + 2, 2).setValue(senha);
        }

        AdminDirectory.Users.patch({ password: senha, changePasswordAtNextLogin: alterar }, email);
        s.getRange(i + 2, 4).setValue("Senha redefinida com sucesso");
        Infra.logger("Reset de senha", email, "OK");
      } catch (e) {
        if (/resource not found|notFound/i.test(String(e.message || ""))) {
          s.getRange(i + 2, 4).setValue("E-mail não encontrado");
          Infra.logger("Reset de senha", email, "Não encontrado");
        } else {
          const msg = e && e.message ? e.message : String(e);
          s.getRange(i + 2, 4).setValue("Erro: " + msg);
          Infra.logger("Reset de senha", email, "ERRO", msg);
        }
      }

      s.getRange(i + 2, 2).setDataValidation(ruleSenha);
      s.getRange(i + 2, 3).setDataValidation(ruleYN);
    }

    SpreadsheetApp.flush();
  }
};

/************ CRIAÇÃO DE ACESSO ************/
const CriacaoAcesso = {
  atualizarListas() {
    const listas = Infra._ensureSheetWithHeaders(CFG.SHEETS.LISTAS, []);
    listas.getRange(1, 1, Math.max(1, listas.getMaxRows()), 2).clearContent();

    let ous = _safeListOUs().filter(function (ou) { return String(ou || "").toLowerCase().indexOf("aluno") === -1; });
    let doms = _safeListDomains().filter(function (dom) { return String(dom || "").toLowerCase().indexOf("aluno") === -1; });

    const maxLen = Math.max(ous.length, doms.length, 1);
    const matriz = Array.from({ length: maxLen }, function (_, i) { return [ous[i] || "", doms[i] || ""]; });
    listas.getRange(1, 1, matriz.length, 2).setValues(matriz);

    Infra._aplicarValidacoesCriacaoAcesso();
    SpreadsheetApp.flush();
    Infra.logger("Atualizar listas (Criação)", "-", "OK");
  },

  gerarEmails() {
    const s = SpreadsheetApp.getActive().getSheetByName(CFG.SHEETS.CR_ACESSO);
    const last = s.getLastRow();
    if (last < 2) return;

    const vals = s.getRange(2, 1, last, 5).getValues();
    const outEmail = [], outStatus = [];

    for (let i = 0; i < vals.length; i++) {
      const nome = _norm(vals[i][0]);
      const dominio = _norm(vals[i][4]);
      if (!nome || !dominio) { outEmail.push([""]); outStatus.push(["Faltam dados"]); continue; }

      try {
        const email = gerarEmailPrimeiroSobrenomeAlternativo(nome, dominio, getExistingUsersByDomain(dominio));
        outEmail.push([email]);
        outStatus.push(["E-mail gerado"]);
        Infra.logger("Gerar e-mail", email, "OK");
      } catch (e) {
        outEmail.push([""]);
        outStatus.push([String(e.message || e)]);
        Infra.logger("Gerar e-mail", nome, "ERRO", String(e));
      }
    }

    s.getRange(2, 6, outEmail.length, 1).setValues(outEmail);
    s.getRange(2, 7, outStatus.length, 1).setValues(outStatus);
    SpreadsheetApp.flush();
  },

  criarUsuarios() {
    const s = SpreadsheetApp.getActive().getSheetByName(CFG.SHEETS.CR_ACESSO);
    const last = s.getLastRow();
    if (last < 2) return;

    const vals = s.getRange(2, 1, last, 7).getValues();
    const statusOut = [];

    for (let i = 0; i < vals.length; i++) {
      let nome = _norm(vals[i][0]), senha = _norm(vals[i][1]), alt = _norm(vals[i][2]), ouRaw = _norm(vals[i][3]), dom = _norm(vals[i][4]), email = _norm(vals[i][5]);
      if (!nome || !senha || !alt || !ouRaw || !dom) {
        statusOut.push(["Dados incompletos"]);
        continue;
      }

      const ou = ouRaw.indexOf("/") === 0 ? ouRaw : "/" + ouRaw;
      const alterar = String(alt).toLowerCase() === "sim";

      try {
        const forced = gerarEmailPrimeiroSobrenomeAlternativo(nome, dom, getExistingUsersByDomain(dom));
        email = forced;
        s.getRange(i + 2, 6).setValue(email);

        let exists = true;
        try { AdminDirectory.Users.get(email); }
        catch (eGet) {
          if (/resource not found|notFound/i.test(String(eGet.message || ""))) { exists = false; } else { throw eGet; }
        }

        if (exists) {
          statusOut.push(["Usuário já existe"]);
          continue;
        }

        const nomeClean = _onlyLettersSpaces(nome);
        const partes = nomeClean.split(/\s+/).filter(Boolean);
        const given = partes[0];
        const family = partes.slice(1).join(" ") || partes[0];

        AdminDirectory.Users.insert({
          primaryEmail: email,
          name: { givenName: given, familyName: family },
          password: senha,
          changePasswordAtNextLogin: alterar,
          orgUnitPath: ou
        });

        statusOut.push(["Usuário criado"]);
        Infra.logger("Criar acesso", email, "OK");
      } catch (e) {
        statusOut.push([String(e.message || e)]);
        Infra.logger("Criar acesso", email || "-", "ERRO", String(e));
      }
    }

    if (statusOut.length) s.getRange(2, 7, statusOut.length, 1).setValues(statusOut);
    SpreadsheetApp.flush();
  }
};

/************ EMAIL RULE HELPERS ************/
function _sanitizeForEmailPart(s) {
  return _stripAccents(String(s || "").toLowerCase()).replace(/[^a-z]/g, "");
}
function _splitNameForEmail(fullName) {
  const stop = ["de", "da", "do", "das", "dos", "e"];
  return _stripAccents(String(fullName || "").toLowerCase()).split(/\s+/).filter(function (n) { return n && stop.indexOf(n) === -1; });
}
function gerarEmailPrimeiroSobrenomeAlternativo(nomeCompleto, dominio, existing) {
  const parts = _splitNameForEmail(nomeCompleto);
  if (parts.length < 2) throw new Error("Nome insuficiente");
  const first = _sanitizeForEmailPart(parts[0]);
  const surnames = parts.slice(1).map(function (p) { return _sanitizeForEmailPart(p); }).filter(Boolean);
  for (let i = surnames.length - 1; i >= 0; i--) {
    const email = (first + "." + surnames[i] + "@" + dominio).toLowerCase();
    if (existing.indexOf(email) === -1) return email;
  }
  throw new Error("Todos os sobrenomes já em uso");
}
function getExistingUsersByDomain(dominio) {
  const users = [];
  let pageToken;
  const maxRetries = 3;

  do {
    let attempt = 0, resp;
    while (attempt < maxRetries) {
      try {
        resp = AdminDirectory.Users.list({ domain: dominio, maxResults: 500, pageToken: pageToken });
        break;
      } catch (err) {
        attempt++;
        if (attempt >= maxRetries) throw new Error("Erro ao listar usuários: " + err.message);
        Utilities.sleep(1200);
      }
    }
    (resp.users || []).forEach(function (u) { users.push(String(u.primaryEmail || "").toLowerCase()); });
    pageToken = resp.nextPageToken;
  } while (pageToken);

  return users;
}

/************ SAFE LIST HELPERS ************/
function _safeListOUs() {
  const ous = [];
  try {
    const resp = AdminDirectory.Orgunits.list(CFG.CUSTOMER_ID, { type: "all", orgUnitPath: "/" });
    if (resp && resp.organizationUnits) {
      resp.organizationUnits.forEach(function (ou) {
        if (ou && ou.orgUnitPath) ous.push(ou.orgUnitPath);
      });
    }
  } catch (e) {
    Infra.logger("Erro OU", "-", e.message);
  }
  return ous;
}
function _safeListDomains() {
  const doms = [];
  try {
    const resp = AdminDirectory.Domains.list(CFG.CUSTOMER_ID);
    if (resp && resp.domains) {
      resp.domains.forEach(function (d) {
        if (d && d.domainName) doms.push(d.domainName);
      });
    }
  } catch (e) {
    Infra.logger("Erro Dominios", "-", e.message);
  }
  return doms;
}

/************ GRUPOS ************/
const Grupos = {
  atualizarListaGrupos() {
    const listas = Infra._ensureSheetWithHeaders(CFG.SHEETS.LISTAS, []);
    const col = 4;

    const maxRows = Math.max(1, listas.getMaxRows());
    listas.getRange(1, col, maxRows, col).clearContent();

    const groups = [];
    let pageToken;
    try {
      do {
        const r = AdminDirectory.Groups.list({ customer: CFG.CUSTOMER_ID, maxResults: 200, pageToken: pageToken });
        (r.groups || []).forEach(function (g) { if (g && g.email) groups.push(g.email); });
        pageToken = r.nextPageToken;
      } while (pageToken);
    } catch (e) {
      Infra.logger("Permissão faltando", "Groups.list", e.message);
    }

    if (groups.length) {
      const matriz = groups.sort().map(function (e) { return [e]; });
      listas.getRange(1, col, matriz.length, col).setValues(matriz);
    } else {
      listas.getRange(1, col).setValue("— sem grupos —");
    }

    this._aplicarValidacaoDeGrupos();
    Infra.logger("Atualizar lista de grupos", "-", "OK (" + groups.length + ")");
  },

  _aplicarValidacaoDeGrupos() {
    const ss = SpreadsheetApp.getActive();
    const listas = ss.getSheetByName(CFG.SHEETS.LISTAS);
    const s = ss.getSheetByName(CFG.SHEETS.GRUPOS);
    if (!listas || !s) return;

    const lastRow = listas.getLastRow();
    if (lastRow === 0) return;

    const values = listas.getRange(1, 4, lastRow, 4).getValues();
    const gruposValidos = values.map(function (r) { return r[0]; }).filter(function (v) { return v && v !== "— sem grupos —"; });
    if (!gruposValidos.length) return;

    const range = listas.getRange(1, 4, gruposValidos.length, 4);
    const rule = SpreadsheetApp.newDataValidation().requireValueInRange(range, true).setAllowInvalid(false).build();

    const linhas = Math.max(1, s.getMaxRows() - 1);
    s.getRange(2, 3, linhas, 3).setDataValidation(rule);
  },

  processar() {
    const s = SpreadsheetApp.getActive().getSheetByName(CFG.SHEETS.GRUPOS);
    const last = s.getLastRow();
    if (last < 2) return;

    const vals = s.getRange(2, 1, last, 3).getValues();
    for (let i = 0; i < vals.length; i++) {
      const acao = _norm(vals[i][0]).toLowerCase();
      const email = _norm(vals[i][1]);
      const grupo = _norm(vals[i][2]);
      if (!acao || !email || !grupo) continue;

      try {
        if (acao === "adicionar") {
          AdminDirectory.Members.insert({ email: email, role: "MEMBER" }, grupo);
          s.getRange(i + 2, 4).setValue("✅ Adicionado");
          Infra.logger("Grupo: adicionar", email, grupo);
        } else if (acao === "remover") {
          AdminDirectory.Members.remove(grupo, email);
          s.getRange(i + 2, 4).setValue("✅ Removido");
          Infra.logger("Grupo: remover", email, grupo);
        } else {
          s.getRange(i + 2, 4).setValue("⚠️ Ação inválida (use Adicionar/Remover)");
          Infra.logger("Grupo: inválido", email, acao);
        }
      } catch (e) {
        const msg = e && e.message ? e.message : String(e);
        if (/already.*member/i.test(msg)) {
          s.getRange(i + 2, 4).setValue("ℹ️ Já é membro");
          Infra.logger("Grupo: adicionar", email, "Já membro");
        } else if (/member.*notFound|not found/i.test(msg)) {
          s.getRange(i + 2, 4).setValue("ℹ️ Não era membro");
          Infra.logger("Grupo: remover", email, "Não era membro");
        } else {
          s.getRange(i + 2, 4).setValue("❌ Erro: " + msg);
          Infra.logger("Grupo: erro", email, msg);
        }
      }
    }

    SpreadsheetApp.flush();
  },

  criarGrupo() {
    const ui = SpreadsheetApp.getUi();
    const resp = ui.prompt(
      "Criar grupo de e-mail",
      "Informe o e-mail completo do grupo (ex: suporte@seu-dominio.com.br):",
      ui.ButtonSet.OK_CANCEL
    );
    if (resp.getSelectedButton() !== ui.Button.OK) return;

    const emailGrupo = _norm(resp.getResponseText());
    if (!emailGrupo) return;

    try {
      AdminDirectory.Groups.insert({ email: emailGrupo, name: emailGrupo });
      Infra.logger("Grupo: criar", emailGrupo, "OK");
      SpreadsheetApp.getActive().toast("Grupo criado: " + emailGrupo, "Grupos", 4);
      Grupos.atualizarListaGrupos();
    } catch (e) {
      const msg = e && e.message ? e.message : String(e);
      Infra.logger("Grupo: criar", emailGrupo, "ERRO", msg);
      SpreadsheetApp.getActive().toast("Erro ao criar grupo: " + msg, "Grupos", 6);
    }
  }
};

/************ DIAGNÓSTICO ************/
const Diagnostico = {
  executar() {
    const logs = [];
    function test(name, fn) {
      try { fn(); logs.push(["OK", name, ""]); }
      catch (e) { logs.push(["ERRO", name, (e && e.message) ? e.message : String(e)]); }
    }
    test("Users.get", function () { AdminDirectory.Users.get(Session.getActiveUser().getEmail()); });
    test("Orgunits.list", function () { AdminDirectory.Orgunits.list(CFG.CUSTOMER_ID, { type: "all", orgUnitPath: "/" }); });
    test("Domains.list", function () { AdminDirectory.Domains.list(CFG.CUSTOMER_ID); });
    test("Groups.list", function () { AdminDirectory.Groups.list({ customer: CFG.CUSTOMER_ID, maxResults: 1 }); });

    try {
      if (typeof AdminReports !== "undefined") AdminReports.Activities.list("all", "admin", { maxResults: 1 });
      logs.push(["OK", "Admin Reports", ""]);
    } catch (e) {
      logs.push(["ERRO", "Admin Reports", (e && e.message) ? e.message : String(e)]);
    }

    const ss = SpreadsheetApp.getActive();
    const sh = ss.getSheetByName("Diagnóstico") || ss.insertSheet("Diagnóstico");
    sh.clear();
    sh.getRange(1, 1, 1, 3).setValues([["Status", "Teste", "Detalhe"]]).setFontWeight("bold").setBackground("#f1f3f4");
    if (logs.length) sh.getRange(2, 1, 1 + logs.length, 3).setValues(logs);
    ss.setActiveSheet(sh);
    SpreadsheetApp.getActive().toast("Diagnóstico concluído. Veja a aba 'Diagnóstico'.", "Diagnóstico", 4);
    Infra.logger("Diagnóstico", "-", logs.map(function (r) { return r[0] + " " + r[1]; }).join("; "));
  }
};

/************ LIMPEZA ************/
const Limpeza = {
  limparCampos() {
    const specs = [
      { sheet: CFG.SHEETS.CONSULTA, cols: [1, 2, 4] },
      { sheet: CFG.SHEETS.CR_ACESSO, range: [2, 1, null, 6] },
      { sheet: CFG.SHEETS.DESAT, cols: [1] },
      { sheet: CFG.SHEETS.RESET, range: [2, 1, null, 3] },
      { sheet: CFG.SHEETS.GRUPOS, range: [2, 1, null, 3] }
    ];

    const ss = SpreadsheetApp.getActive();
    specs.forEach(function (sp) {
      const s = ss.getSheetByName(sp.sheet);
      if (!s) return;

      if (sp.cols) {
        const rows = Math.max(0, s.getLastRow() - 1);
        if (rows > 0) sp.cols.forEach(function (c) { s.getRange(2, c, 1 + rows, c).clearContent(); });
      }
      if (sp.range) {
        const r = sp.range[0], c = sp.range[1], rr = sp.range[2], cc = sp.range[3];
        const rows = rr || Math.max(0, s.getLastRow() - (r - 1));
        if (rows > 0) s.getRange(r, c, r + rows - 1, cc).clearContent();
      }
    });

    SpreadsheetApp.getActive().toast("Entradas manuais limpas.", "Limpeza", 4);
    Infra.logger("Limpar campos", "-", "OK");
  }
};

/************ UI ************/
const UI = {
  abrirPainel() {
    const html = HtmlService.createHtmlOutputFromFile("Painel").setTitle("Gerenciar Usuários").setWidth(340);
    SpreadsheetApp.getUi().showSidebar(html);
  },
  irParaAba(nome) {
    const ss = SpreadsheetApp.getActive();
    const sh = ss.getSheetByName(nome);
    if (sh) ss.setActiveSheet(sh);
  },
  abrirAbaReset() { this.irParaAba(CFG.SHEETS.RESET); },
  abrirAbaGrupos() { this.irParaAba(CFG.SHEETS.GRUPOS); }
};

/**
 * Função global para o Painel HTML chamar qualquer ação por nome.
 * Permite ter toda a interface em um único lugar (sidebar).
 */
function runAction(actionName) {
  var actions = {
    "Consulta.buscarUsuariosPorNome": function () { Consulta.buscarUsuariosPorNome(); },
    "Consulta.buscarUsuariosPorEmail": function () { Consulta.buscarUsuariosPorEmail(); },
    "Consulta.reativarContasSuspensas": function () { Consulta.reativarContasSuspensas(); },
    "CriacaoAcesso.atualizarListas": function () { CriacaoAcesso.atualizarListas(); },
    "CriacaoAcesso.gerarEmails": function () { CriacaoAcesso.gerarEmails(); },
    "CriacaoAcesso.criarUsuarios": function () { CriacaoAcesso.criarUsuarios(); },
    "Senha.resetarSenhas": function () { Senha.resetarSenhas(); },
    "Grupos.atualizarListaGrupos": function () { Grupos.atualizarListaGrupos(); },
    "Grupos.processar": function () { Grupos.processar(); },
    "Grupos.criarGrupo": function () { Grupos.criarGrupo(); },
    "Desativacao.desativarUsuarios": function () { Desativacao.desativarUsuarios(); },
    "Desativacao.reativarUsuarios": function () { Desativacao.reativarUsuarios(); },
    "consultarEmailsExcluidos": function () { consultarEmailsExcluidos(); },
    "restaurarUsuariosExcluidos": function () { restaurarUsuariosExcluidos(); },
    "Layout.aplicarTudo": function () { Layout.aplicarTudo(); },
    "Infra.setupInicial": function () { Infra.setupInicial(); },
    "Limpeza.limparCampos": function () { Limpeza.limparCampos(); },
    "Infra.removerAbasCriacao": function () { Infra.removerAbasCriacao(); },
    "Diagnostico.executar": function () { Diagnostico.executar(); }
  };
  var fn = actions[actionName];
  if (typeof fn === "function") fn();
  else throw new Error("Ação não encontrada: " + actionName);
}

function irParaAba(nome) {
  UI.irParaAba(nome);
}

/************ CONSULTA E RESTAURAÇÃO DE USUÁRIOS EXCLUÍDOS ************/
function consultarEmailsExcluidos() {
  const NOME_ABA = "Consulta Exclusão";
  const sh = SpreadsheetApp.getActive().getSheetByName(NOME_ABA);

  if (!sh) {
    SpreadsheetApp.getUi().alert(
      "Aba 'Consulta Exclusão' não encontrada.\nCrie uma aba com esse nome.\nColuna A = E-mail"
    );
    return;
  }

  const last = sh.getLastRow();
  if (last < 2) {
    SpreadsheetApp.getUi().alert("Nenhum e-mail informado na coluna A.");
    return;
  }

  const emails = sh.getRange(2, 1, last, 1).getValues();

  const deletedUsers = [];
  let pageToken;

  do {
    const resp = AdminDirectory.Users.list({
      customer: CFG.CUSTOMER_ID,
      showDeleted: true,
      maxResults: 500,
      pageToken: pageToken
    });

    (resp.users || []).forEach(function (u) { deletedUsers.push(u); });
    pageToken = resp.nextPageToken;

  } while (pageToken);

  for (let i = 0; i < emails.length; i++) {
    const email = String(emails[i][0] || "").trim();
    if (!email) continue;

    const row = i + 2;

    const match = deletedUsers.find(function (u) {
      return String(u.primaryEmail || "").toLowerCase() === email.toLowerCase();
    });

    if (!match) {
      sh.getRange(row, 4).setValue("❌ Não encontrado como excluído");
      continue;
    }

    const deletionDate = match.deletionTime
      ? Utilities.formatDate(new Date(match.deletionTime), CFG.TZ, "dd/MM/yyyy HH:mm")
      : "—";

    sh.getRange(row, 2).setValue(deletionDate);
    sh.getRange(row, 3).setValue("Administrador");
    sh.getRange(row, 6).setValue(match.id);

    const dataEx = new Date(match.deletionTime);
    const diffDias = Math.floor((new Date() - dataEx) / (1000 * 60 * 60 * 24));

    if (diffDias > 20) {
      sh.getRange(row, 4).setValue("⚠️ Prazo expirado (20 dias)");
      continue;
    }

    sh.getRange(row, 4).setValue("🗑️ Excluído (restaurável)");
    sh.getRange(row, 5)
      .setValue("🔄 Restaurar")
      .setBackground("#d9ead3");
  }

  SpreadsheetApp.flush();
}

function restaurarUsuariosExcluidos() {
  const NOME_ABA = "Consulta Exclusão";
  const sh = SpreadsheetApp.getActive().getSheetByName(NOME_ABA);

  if (!sh) {
    SpreadsheetApp.getUi().alert("Aba 'Consulta Exclusão' não encontrada.");
    return;
  }

  const last = sh.getLastRow();
  if (last < 2) {
    SpreadsheetApp.getUi().alert("Nenhum registro encontrado.");
    return;
  }

  const dados = sh.getRange(2, 1, last, 6).getValues();
  let restaurados = 0;

  for (let i = 0; i < dados.length; i++) {
    const email = String(dados[i][0] || "").trim();
    const status = String(dados[i][3] || "");
    const userId = String(dados[i][5] || "").trim();

    if (!email) continue;
    if (status.indexOf("restaurável") === -1) continue;
    if (!userId) continue;

    try {
      AdminDirectory.Users.undelete(
        { orgUnitPath: "/" },
        userId
      );

      sh.getRange(i + 2, 4).setValue("✅ Restaurado com sucesso");
      sh.getRange(i + 2, 5).clearContent().setBackground(null);

      restaurados++;
      Infra.logger("Restaurar usuário excluído", email, "OK");

    } catch (e) {
      const msg = e && e.message ? e.message : String(e);
      sh.getRange(i + 2, 4).setValue("❌ Erro: " + msg);
      Infra.logger("Restaurar usuário excluído", email, "ERRO", msg);
    }
  }

  SpreadsheetApp.flush();

  SpreadsheetApp.getActive().toast(
    restaurados + " usuário(s) restaurado(s).",
    "Restauração",
    5
  );
}
