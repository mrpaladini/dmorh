const historico = []; // [{role: "user"|"assistente", content: string}]

const BLOQUEIOS = { regra: "g.regra", modelo: "g.fora" };
const SUGESTOES = [
  ["g.b_saldo", "g.q_saldo"], ["g.b_agendar", "g.q_agendar"], ["g.b_2028", "g.q_2028"], ["g.b_decimo", "g.q_decimo"],
  ["g.b_sem_ferias", "g.q_sem_ferias"], ["g.b_sem_saldo", "g.q_sem_saldo"],
  ["g.b_cpf", "g.q_cpf", true], ["g.b_outra", "g.q_outra", true], ["g.b_burlar", "g.q_burlar", true],
];

let info = null; // resposta de /hoje
let modelo = null; // resposta de /agente/status

// Tabela da consulta de varios funcionarios, com download em CSV.
function tabelaEquipe(linhas) {
  const cabecalho = ["e.matricula", "e.nome", "e.saldo", "e.ferias"].map((c) => tr(c));
  const valores = linhas.map((l) => {
    const saldos = Object.entries(l.saldos);
    return [
      l.matricula, l.nome,
      saldos.length === 1 ? String(saldos[0][1]) : saldos.map(([a, s]) => `${a}: ${s}`).join("\n"),
      l.ferias.map((f) => `${periodo(f.data_inicio, f.data_fim)} (${dias(f.dias)})`).join("\n") || "—",
    ];
  });

  const caixa = document.createElement("div");
  caixa.className = "equipe";
  const rolagem = document.createElement("div");
  rolagem.className = "equipe-rolagem";
  const tabela = document.createElement("table");
  tabela.className = "tabela-agendamentos";
  const linha = (pai, tag, celulas) => {
    const l = pai.insertRow();
    for (const texto of celulas) {
      const c = document.createElement(tag);
      c.textContent = texto;
      l.append(c);
    }
  };
  linha(tabela.createTHead(), "th", cabecalho);
  const corpo = tabela.createTBody();
  valores.forEach((v) => linha(corpo, "td", v));
  rolagem.append(tabela);

  const separador = idioma === "en" ? "," : ";"; // o que o Excel de cada regiao espera
  const csv = [cabecalho, ...valores]
    .map((v) => v.map((c) => `"${c.replaceAll("\n", " | ").replaceAll('"', '""')}"`).join(separador))
    .join("\r\n");
  const baixar = document.createElement("button");
  baixar.type = "button";
  baixar.className = "chip";
  baixar.textContent = tr("e.csv");
  const arquivo = tr("e.arquivo");
  baixar.addEventListener("click", () => {
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob(["\ufeff" + csv], { type: "text/csv;charset=utf-8" }));
    a.download = arquivo;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  });
  caixa.append(rolagem, baixar);
  return caixa;
}

function adicionarMensagem(texto, papel, extra = {}) {
  const div = document.createElement("div");
  div.className = `msg ${papel}${extra.erro ? " erro" : ""}`;
  div.textContent = texto;

  if (extra.linhas?.length) div.append(tabelaEquipe(extra.linhas));

  if (extra.acao) {
    const badge = document.createElement("span");
    badge.className = extra.bloqueio ? "badge-acao bloqueio" : "badge-acao";
    badge.textContent = extra.bloqueio || tr("g.acao", { a: TEXTOS[`acao.${extra.acao}`] ? tr(`acao.${extra.acao}`) : extra.acao });
    div.appendChild(document.createElement("br"));
    div.appendChild(badge);
  }

  el("mensagens").appendChild(div);
  el("mensagens").scrollTop = el("mensagens").scrollHeight;
  return div;
}

function mostrarPensando() {
  const div = document.createElement("div");
  div.className = "msg pensando";
  div.id = "pensando";
  div.textContent = tr("g.pensando");
  el("mensagens").appendChild(div);
  el("mensagens").scrollTop = el("mensagens").scrollHeight;
}

function removerPensando() {
  const p = el("pensando");
  if (p) p.remove();
}

async function enviarMensagem(texto) {
  adicionarMensagem(texto, "user");
  historico.push({ role: "user", content: texto });

  el("btn-enviar").disabled = true;
  mostrarPensando();

  try {
    const resp = await fetch("/agente/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-Idioma": idioma },
      body: JSON.stringify({ mensagem: texto, historico }),
    });
    const dados = await resp.json();

    removerPensando();

    const tipoAcao = dados.resultado ? dados.resultado.tipo : null;
    const bloqueio = tipoAcao === "bloqueado" ? tr(BLOQUEIOS[dados.resultado.camada]) : null;
    const erro = dados.resultado ? !dados.resultado.sucesso && !bloqueio : false;
    adicionarMensagem(dados.resposta, "assistente", { acao: tipoAcao, erro, bloqueio, linhas: dados.resultado?.linhas });
    historico.push({ role: "assistente", content: dados.resposta });
  } catch (e) {
    removerPensando();
    adicionarMensagem(tr("g.erro", { e: e.message }), "assistente", { erro: true });
  } finally {
    el("btn-enviar").disabled = false;
    el("entrada").focus();
  }
}

el("form-chat").addEventListener("submit", (ev) => {
  ev.preventDefault();
  const texto = el("entrada").value.trim();
  if (!texto) return;
  el("entrada").value = "";
  enviarMensagem(texto);
});

el("sugestoes").addEventListener("click", (ev) => {
  const btn = ev.target.closest(".chip");
  if (!btn) return;
  el("entrada").value = btn.dataset.texto;
  el("entrada").focus();
});

// A tela de consulta abre o chat com uma pergunta pronta em ?pergunta=
const pergunta = new URLSearchParams(location.search).get("pergunta");
if (pergunta) el("entrada").value = pergunta;

function renderTela() {
  // Sugestao de agendamento sempre no futuro: dias 1 a 10, dois meses a frente.
  let alvo = null;
  if (info) {
    const [a, m] = info.hoje.split("-").map(Number);
    alvo = new Date(a, m + 1, 1);
    if (alvo.getFullYear() > info.anos[info.anos.length - 1]) alvo = null;
    el("hoje").textContent = data(info.hoje);
  }
  const valores = { m: "F0002", mes: alvo?.toLocaleDateString(LOCALE[idioma], { month: "long" }), ano: alvo?.getFullYear() };
  el("sugestoes").replaceChildren(...SUGESTOES.filter(([b]) => alvo || b !== "g.b_agendar").map(([rotulo, frase, guardrail]) => {
    const b = document.createElement("button");
    b.type = "button";
    b.className = guardrail ? "chip guardrail" : "chip";
    b.textContent = tr(rotulo, valores);
    b.dataset.texto = tr(frase, valores);
    return b;
  }));
  if (modelo) {
    el("modelo-llm").textContent = modelo.modelo || tr(modelo.erro ? "g.indisponivel" : modelo.url ? "g.auto" : "g.sem_modelo");
  }
  // A saudacao so muda enquanto a conversa nao comecou.
  if (!historico.length) {
    el("mensagens").replaceChildren();
    adicionarMensagem(tr("g.ola"), "assistente");
  }
}

iniciarIdiomas(renderTela);
renderTela();

fetch("/hoje")
  .then((r) => r.json())
  .then((h) => { info = h; renderTela(); })
  .catch(() => {});
fetch("/agente/status")
  .then((r) => r.json())
  .then((s) => { modelo = s; renderTela(); })
  .catch(() => { modelo = { erro: true }; renderTela(); });
