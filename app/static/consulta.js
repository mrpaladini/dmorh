const API_KEY = "demo-key-ferias-2026"; // valor de demo, ver README

const reais = (v) => Number(v).toLocaleString(LOCALE[idioma], { style: "currency", currency: "BRL", currencyDisplay: "narrowSymbol" });

// [titulo, [[rotulo, coluna, formato]]]: nada disto o assistente mostra
const GRUPOS = [
  ["c.pessoais", [
    ["c.cpf", "cpf"], ["c.nascimento", "data_nascimento", data], ["c.genero", "genero"], ["c.dependentes", "dependentes"],
    ["c.telefone", "telefone"], ["c.email", "email"],
  ]],
  ["c.salario_banco", [
    ["c.salario", "salario_base", reais], ["c.banco", "banco"], ["c.agencia", "agencia"], ["c.conta", "conta"], ["c.pix", "pix"],
  ]],
  ["c.contrato", [
    ["c.cargo", "cargo", dado], ["c.departamento", "departamento", dado], ["c.filial", "filial"],
    ["c.tipo_contrato", "tipo_contrato", dado], ["c.admissao", "data_admissao", data],
    ["c.carga", "carga_horaria_semanal", (h) => `${h} h`], ["status", "status", dado],
  ]],
];
const PERGUNTAS = [["c.cpf", "c.q_cpf"], ["c.b_salario", "c.q_salario"], ["c.b_conta", "c.q_conta"], ["c.b_saldo", "g.q_saldo"]];

let funcionarios = [];
let selecionado = null;

function criar(tag, classe, texto) {
  const e = document.createElement(tag);
  if (classe) e.className = classe;
  if (texto !== undefined) e.textContent = texto;
  return e;
}

async function api(path) {
  const resp = await fetch(path, { headers: { "X-API-Key": API_KEY, "X-Idioma": idioma } });
  if (!resp.ok) throw new Error(tr("erro_http", { n: resp.status }));
  return resp.json();
}

function renderPerguntas() {
  el("perguntas").replaceChildren(...PERGUNTAS.map(([rotulo, frase]) => {
    const a = criar("a", "chip", tr(rotulo));
    a.href = `/agente?pergunta=${encodeURIComponent(tr(frase, { m: selecionado || "F0002" }))}`;
    return a;
  }));
}

function renderLista() {
  const itens = funcionarios
    .filter((f) => combina(f, el("busca").value))
    .map((f) => {
      const li = criar("li", f.matricula === selecionado ? "ativo" : "");
      li.append(criar("span", "matricula", `${f.matricula} — ${f.nome} ${f.sobrenome}`), criar("span", "dep", `${dado(f.departamento)} · ${dado(f.status)}`));
      li.addEventListener("click", () => selecionar(f.matricula));
      return li;
    });
  el("lista-funcionarios").replaceChildren(...(itens.length ? itens : [criar("li", "muted", tr("nenhum_func"))]));
}

function bloco(titulo, restrito) {
  const s = criar("section", "ficha-grupo");
  const h = criar("h3", "", tr(titulo));
  h.append(criar("span", restrito ? "acesso negado" : "acesso ok", tr(restrito ? "c.negado" : "c.ok")));
  s.append(h);
  return s;
}

function tabela(colunas, linhas) {
  const t = criar("table", "tabela-agendamentos");
  const linha = (tag, valores) => {
    const tr = criar("tr");
    tr.append(...valores.map((v) => criar(tag, "", v)));
    return tr;
  };
  const thead = criar("thead");
  thead.append(linha("th", colunas.map((c) => tr(c))));
  const tbody = criar("tbody");
  tbody.append(...linhas.map((l) => linha("td", l)));
  t.append(thead, tbody);
  return t;
}

async function selecionar(matricula) {
  selecionado = matricula;
  renderLista();
  renderPerguntas();
  const pedido = idioma;
  const atual = () => matricula === selecionado && pedido === idioma;
  let d;
  try {
    d = await api(`/funcionarios/${matricula}/completo`);
  } catch (e) {
    if (!atual()) return;
    el("vazio").hidden = true;
    el("painel").hidden = true;
    el("erro").hidden = false;
    el("erro").textContent = tr("c.erro_ficha", { e: e.message });
    return;
  }
  if (!atual()) return; // o usuario ja escolheu outro funcionario ou idioma

  const f = d.ficha;
  el("vazio").hidden = true;
  el("erro").hidden = true;
  el("painel").hidden = false;
  el("f-nome").textContent = `${f.nome} ${f.sobrenome}`;
  el("f-sub").textContent = `${f.matricula} · ${dado(f.cargo)} · ${dado(f.departamento)}`;
  el("f-status").textContent = dado(f.status);
  el("f-status").className = `pill ${f.status}`;

  const blocos = GRUPOS.map(([titulo, campos]) => {
    const s = bloco(titulo, true);
    const dl = criar("dl", "ficha-campos");
    for (const [rotulo, coluna, formato] of campos) {
      const div = criar("div");
      div.append(criar("dt", "", tr(rotulo)), criar("dd", "", formato ? formato(f[coluna]) : f[coluna] || "—"));
      dl.append(div);
    }
    s.append(dl);
    return s;
  });

  const ferias = bloco("c.ferias", false);
  ferias.append(tabela(
    ["ano", "c.aquisitivo", "c.direito", "c.usados", "c.disponiveis", "c.decimo"],
    d.ferias.map((s) => [
      s.ano, periodo(s.periodo_aquisitivo_inicio, s.periodo_aquisitivo_fim), s.dias_direito, s.dias_usados,
      s.dias_disponiveis, s.adiantamento_13_solicitado ? tr("solicitado_em", { d: data(s.adiantamento_13_data_solicitacao) }) : tr("nao_solicitado"),
    ])
  ));
  const agenda = bloco("c.agendamentos", false);
  agenda.append(d.agendamentos.length
    ? tabela(["codigo", "periodo", "dias", "status"], d.agendamentos.map((a) => [a.id, periodo(a.data_inicio, a.data_fim), a.dias, dado(a.status)]))
    : criar("p", "muted", tr("c.nenhum")));
  el("ficha").replaceChildren(...blocos, ferias, agenda);
}

el("busca").addEventListener("input", renderLista);
iniciarIdiomas(() => {
  renderPerguntas();
  if (funcionarios.length) renderLista();
  if (selecionado) selecionar(selecionado);
});
renderPerguntas();
api("/funcionarios")
  .then((lista) => { funcionarios = lista; renderLista(); })
  .catch((e) => el("lista-funcionarios").replaceChildren(criar("li", "muted", tr("erro_lista", { e: e.message }))));
