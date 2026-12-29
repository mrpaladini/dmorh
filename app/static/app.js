const API_KEY = "demo-key-ferias-2026"; // valor de demo, ver README
let ano = 2026; // escolhido no seletor do painel; comeca no ano atual

let hojeIso = "";
let funcionarios = [];
let selecionado = null;

async function api(path, options = {}) {
  const resp = await fetch(path, {
    ...options,
    headers: { "X-API-Key": API_KEY, "X-Idioma": idioma, "Content-Type": "application/json" },
  });
  const isJson = resp.headers.get("content-type")?.includes("application/json");
  const body = isJson ? await resp.json() : null;
  if (!resp.ok) throw new Error(typeof body?.detail === "string" ? body.detail : tr("erro_http", { n: resp.status }));
  return body;
}

function mostrarMensagem(texto, tipo) {
  const msg = el("msg");
  msg.textContent = texto;
  msg.className = `mensagem ${tipo}`;
  msg.hidden = false;
}

function limparMensagem() {
  el("msg").hidden = true;
  el("msg").textContent = "";
}

function renderLista() {
  const somenteAtivos = el("filtro-ativos").checked;
  const filtrados = funcionarios.filter((f) => (!somenteAtivos || f.status === "Ativo") && combina(f, el("busca").value));

  const lista = el("lista-funcionarios");
  lista.innerHTML = "";

  if (filtrados.length === 0) {
    const li = document.createElement("li");
    li.className = "muted";
    li.textContent = tr("nenhum_func");
    lista.appendChild(li);
    return;
  }

  for (const f of filtrados) {
    const li = document.createElement("li");
    li.className = selecionado === f.matricula ? "ativo" : "";
    li.innerHTML = `<span class="matricula">${f.matricula} — ${f.nome} ${f.sobrenome}</span>
      <span class="dep">${dado(f.departamento)} · ${dado(f.status)}</span>`;
    li.addEventListener("click", () => selecionarFuncionario(f.matricula));
    lista.appendChild(li);
  }
}

function carregarFerias() {
  traduzirTela(); // os titulos mostram o ano escolhido
  return Promise.all([carregarSituacao(selecionado), carregarAgendamentos(selecionado)]);
}

async function selecionarFuncionario(matricula) {
  selecionado = matricula;
  limparMensagem();
  renderLista();

  el("vazio").hidden = true;
  el("painel").hidden = false;

  const func = funcionarios.find((f) => f.matricula === matricula);
  el("f-nome").textContent = `${func.nome} ${func.sobrenome}`;
  el("f-sub").textContent = [matricula, dado(func.cargo), dado(func.departamento), tr("p.admitido", { d: data(func.data_admissao) })].join(" · ");
  el("f-status").textContent = dado(func.status);
  el("f-status").className = `pill ${func.status}`;

  await carregarFerias();
}

// Diz se o usuario ja trocou de funcionario, ano ou idioma enquanto a resposta vinha.
function pedidoAtual(matricula) {
  const pedido = [matricula, ano, idioma].join();
  return () => pedido === [selecionado, ano, idioma].join();
}

async function carregarSituacao(matricula) {
  const atual = pedidoAtual(matricula);
  try {
    const s = await api(`/funcionarios/${matricula}/ferias/situacao?ano=${ano}`);
    if (!atual()) return;
    el("c-saldo").textContent = dias(s.dias_disponiveis);
    el("c-periodo").textContent = tr("p.periodo", {
      p: periodo(s.periodo_aquisitivo_inicio, s.periodo_aquisitivo_fim), d: s.dias_direito, u: s.dias_usados,
    });

    const pedido = s.adiantamento_13_solicitado;
    el("c-13").textContent = tr(pedido ? "solicitado" : "nao_solicitado");
    el("c-13-data").textContent = pedido ? tr("solicitado_em", { d: data(s.adiantamento_13_data_solicitacao) }) : "";

    el("c-elegivel").textContent = tr(s.elegivel_para_agendar ? "sim" : "nao");
    el("c-motivo").textContent = s.motivo_inelegibilidade || "";

    el("btn-agendar").disabled = false;
    el("btn-adiantar-13").disabled = pedido;
    el("btn-adiantar-13").textContent = tr(pedido ? "p.decimo_ja" : "p.so_decimo");
  } catch (e) {
    if (atual()) mostrarMensagem(tr("p.erro_situacao", { e: e.message }), "erro");
  }
}

function linhaUnica(texto) {
  el("tbody-agendamentos").innerHTML = `<tr><td colspan="5" class="muted"></td></tr>`;
  el("tbody-agendamentos").querySelector("td").textContent = texto;
}

async function carregarAgendamentos(matricula) {
  const tbody = el("tbody-agendamentos");
  const atual = pedidoAtual(matricula);
  try {
    const lista = await api(`/ferias/agendamentos?matricula=${matricula}&ano=${ano}`);
    if (!atual()) return;
    if (lista.length === 0) return linhaUnica(tr("p.nenhum"));
    tbody.innerHTML = "";
    for (const ag of lista) {
      const linha = document.createElement("tr");
      linha.innerHTML = `
        <td>${periodo(ag.data_inicio, ag.data_fim)}</td>
        <td>${ag.dias}</td>
        <td>${tr(ag.incluir_adiantamento_13 ? "sim" : "nao")}</td>
        <td class="status-${ag.status}">${dado(ag.status)}</td>
        <td>${ag.status !== "cancelada" ? `<button class="link-cancelar" data-id="${ag.id}">${tr("p.cancelar")}</button>` : ""}</td>
      `;
      tbody.appendChild(linha);
    }
    tbody.querySelectorAll(".link-cancelar").forEach((btn) => {
      btn.addEventListener("click", () => cancelarAgendamento(btn.dataset.id));
    });
  } catch (e) {
    if (atual()) linhaUnica(tr("p.erro_agendamentos", { e: e.message }));
  }
}

async function cancelarAgendamento(id) {
  if (!selecionado) return;
  try {
    await api(`/ferias/agendamentos/${id}/cancelar`, { method: "POST" });
    mostrarMensagem(tr("p.ok_cancelado"), "sucesso");
    await carregarFerias();
  } catch (e) {
    mostrarMensagem(tr("p.erro_cancelar", { e: e.message }), "erro");
  }
}

el("form-agendar").addEventListener("submit", async (ev) => {
  ev.preventDefault();
  if (!selecionado) return;
  limparMensagem();

  const data_inicio = el("data-inicio").value;
  const data_fim = el("data-fim").value;
  const incluir_adiantamento_13 = el("incluir-13").checked;

  if (!data_inicio || !data_fim) {
    mostrarMensagem(tr("p.faltam_datas"), "erro");
    return;
  }

  try {
    const ag = await api("/ferias/agendar", {
      method: "POST",
      body: JSON.stringify({ matricula: selecionado, data_inicio, data_fim, incluir_adiantamento_13 }),
    });
    mostrarMensagem(tr("p.ok_agendado", { p: periodo(ag.data_inicio, ag.data_fim), d: dias(ag.dias) }), "sucesso");
    el("form-agendar").reset();
    ano = ag.ano; // mostra o ano em que as ferias foram agendadas
    el("ano").value = ano;
    await carregarFerias();
  } catch (e) {
    mostrarMensagem(tr("p.erro_agendar", { e: e.message }), "erro");
  }
});

el("btn-adiantar-13").addEventListener("click", async () => {
  if (!selecionado) return;
  limparMensagem();
  try {
    await api(`/funcionarios/${selecionado}/decimo-terceiro/adiantamento`, {
      method: "POST",
      body: JSON.stringify({ ano }),
    });
    mostrarMensagem(tr("p.ok_decimo"), "sucesso");
    await carregarSituacao(selecionado);
  } catch (e) {
    mostrarMensagem(tr("p.erro_decimo", { e: e.message }), "erro");
  }
});

el("ano").addEventListener("change", async () => {
  ano = Number(el("ano").value);
  limparMensagem();
  if (selecionado) await carregarFerias();
});

el("busca").addEventListener("input", renderLista);
el("filtro-ativos").addEventListener("change", renderLista);

async function iniciar() {
  const h = await api("/hoje");
  hojeIso = h.hoje;
  el("hoje").textContent = data(hojeIso);
  ano = h.ano;
  el("ano").value = ano;
  funcionarios = await api("/funcionarios");
  renderLista();
}

iniciarIdiomas(() => {
  if (hojeIso) el("hoje").textContent = data(hojeIso);
  if (!funcionarios.length) return;
  if (selecionado) selecionarFuncionario(selecionado);
  else renderLista();
});
iniciar().catch((e) => {
  el("lista-funcionarios").innerHTML = `<li class="muted"></li>`;
  el("lista-funcionarios").firstChild.textContent = tr("erro_lista", { e: e.message });
});
