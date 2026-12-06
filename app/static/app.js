/* CheckOS — SPA frontend (vanilla JS). Consome a API FastAPI. */
"use strict";

const API = "";
let TOKEN = localStorage.getItem("checkos_token") || "";
let ME = JSON.parse(localStorage.getItem("checkos_me") || "null");

/* ---------------- HTTP helpers ---------------- */
async function api(path, opts = {}) {
  const headers = Object.assign({ "Content-Type": "application/json" }, opts.headers || {});
  if (TOKEN) headers["Authorization"] = "Bearer " + TOKEN;
  const res = await fetch(API + path, Object.assign({}, opts, { headers }));
  if (res.status === 401 && path !== "/auth/login") {
    logout();
    throw new Error("Sessão expirada");
  }
  const text = await res.text();
  const data = text ? JSON.parse(text) : null;
  if (!res.ok) throw new Error((data && data.detail) || "Erro " + res.status);
  return data;
}

/* ---------------- Utilities ---------------- */
const $ = (sel, root = document) => root.querySelector(sel);
const el = (tag, attrs = {}, children = []) => {
  const n = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (k === "class") n.className = v;
    else if (k === "html") n.innerHTML = v;
    else if (k.startsWith("on") && typeof v === "function") n.addEventListener(k.slice(2), v);
    else if (v !== null && v !== undefined) n.setAttribute(k, v);
  }
  (Array.isArray(children) ? children : [children]).forEach((c) => {
    if (c == null || c === false) return;
    n.appendChild(typeof c === "string" ? document.createTextNode(c) : c);
  });
  return n;
};
const money = (v) => "R$ " + (Number(v || 0)).toLocaleString("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const escapeHtml = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const badge = (status) => el("span", { class: "badge " + (status || "").replace(/\s/g, "_") }, status || "—");
const fmtDate = (d) => (d ? new Date(d).toLocaleDateString("pt-BR") : "—");
const fmtDateTime = (d) => (d ? new Date(d).toLocaleString("pt-BR") : "—");

/* ---------------- Modal ---------------- */
function openModal(title, bodyNode, onSubmit, submitLabel = "Salvar") {
  const root = $("#modal-root");
  root.innerHTML = "";
  const backdrop = el("div", { class: "modal-backdrop" });
  const modal = el("div", { class: "modal" });
  modal.appendChild(el("h2", {}, title));
  modal.appendChild(bodyNode);
  const actions = el("div", { class: "modal-actions" });
  actions.appendChild(el("button", { class: "btn secondary", onclick: closeModal }, "Cancelar"));
  const submit = el("button", { class: "btn" }, submitLabel);
  submit.addEventListener("click", async () => {
    try { await onSubmit(submit); closeModal(); }
    catch (e) { alert(e.message); }
  });
  actions.appendChild(submit);
  modal.appendChild(actions);
  backdrop.appendChild(modal);
  backdrop.addEventListener("click", (e) => { if (e.target === backdrop) closeModal(); });
  root.appendChild(backdrop);
}
function closeModal() { $("#modal-root").innerHTML = ""; }

/* ---------------- Form builder ---------------- */
function field(labelText, input) {
  return el("div", {}, [el("label", {}, labelText), input]);
}
function input(name, value = "", type = "text", placeholder = "") {
  return el("input", { name, type, value, placeholder });
}
function select(name, options, value = "") {
  const s = el("select", { name });
  options.forEach((o) => {
    const opt = el("option", { value: o.value }, o.label);
    if (String(o.value) === String(value)) opt.selected = true;
    s.appendChild(opt);
  });
  return s;
}

/* ---------------- Router ---------------- */
const routes = {};
function route(name, fn) { routes[name] = fn; }
function go(name) { window.location.hash = "#/" + name; }
function render() {
  const name = (window.location.hash || "#/dashboard").replace("#/", "") || "dashboard";
  const app = $("#app");
  app.innerHTML = "";
  if (!ME) { renderLogin(); return; }
  renderShell(name);
  const fn = routes[name] || routes.dashboard;
  Promise.resolve(fn($("#content"))).catch((e) => {
    $("#content").innerHTML = `<div class="card empty">Erro: ${escapeHtml(e.message)}</div>`;
  });
}

function renderLogin() {
  const app = $("#app");
  app.innerHTML = "";
  const card = el("div", { class: "login-card" });
  card.appendChild(el("h1", {}, "CheckOS"));
  card.appendChild(el("div", { class: "sub" }, "Sistema de gestão para oficinas mecânicas"));
  const errBox = el("div", { class: "login-error" });
  const username = input("username", "", "text", "admin");
  const password = input("password", "", "password", "admin123");
  const form = el("div", {}, [
    field("Usuário", username),
    field("Senha", password),
    errBox,
    el("button", { class: "btn", onclick: doLogin }, "Entrar"),
    el("div", { class: "hint" }, "Usuário padrão: admin / admin123"),
  ]);
  card.appendChild(form);
  app.appendChild(el("div", { class: "login-wrap" }, card));
}

async function doLogin() {
  const username = $("input[name=username]").value.trim();
  const password = $("input[name=password]").value;
  try {
    const data = await api("/auth/login", { method: "POST", body: JSON.stringify({ username, password }) });
    TOKEN = data.access_token; ME = data.user;
    localStorage.setItem("checkos_token", TOKEN);
    localStorage.setItem("checkos_me", JSON.stringify(ME));
    go("dashboard");
  } catch (e) {
    const box = $(".login-error");
    if (box) box.textContent = e.message;
  }
}

function logout() {
  TOKEN = ""; ME = null;
  localStorage.removeItem("checkos_token");
  localStorage.removeItem("checkos_me");
  renderLogin();
}

function renderShell(active) {
  const app = $("#app");
  const navItems = [
    ["dashboard", "📊 Dashboard"],
    ["clients", "👤 Clientes"],
    ["vehicles", "🚗 Veículos"],
    ["quotes", "📄 Orçamentos"],
    ["appointments", "📅 Agenda"],
    ["work-orders", "🛠 Ordem de Serviço"],
    ["catalog", "📋 Catálogo"],
    ["inventory", "📦 Estoque"],
    ["finance", "💰 Financeiro"],
    ["users", "👥 Usuários"],
  ];
  const sidebar = el("div", { class: "sidebar" });
  sidebar.appendChild(el("div", { class: "brand" }, ["CheckOS", el("small", {}, "Gestão de Oficinas")]));
  navItems.forEach(([key, label]) => {
    sidebar.appendChild(el("a", {
      class: "nav-item" + (key === active ? " active" : ""),
      href: "#/" + key,
    }, label));
  });
  sidebar.appendChild(el("a", { class: "nav-item", href: "#", onclick: (e) => { e.preventDefault(); logout(); } }, "🚪 Sair"));

  const topbar = el("div", { class: "topbar" }, [
    el("h1", {}, navItems.find((n) => n[0] === active)?.[1] || "CheckOS"),
    el("div", { class: "user" }, ["Usuário: ", el("b", {}, ME.name), " (" + ME.role + ")"]),
  ]);
  const content = el("div", { class: "main" });
  content.appendChild(topbar);
  const contentBox = el("div", { id: "content" });
  content.appendChild(contentBox);
  app.appendChild(el("div", { class: "layout" }, [sidebar, content]));
}

/* ---------------- Dashboard ---------------- */
route("dashboard", async (c) => {
  const kpis = await api("/reports/kpis");
  const grid = el("div", { class: "grid cols-4" });
  const cards = [
    ["Faturamento do mês", money(kpis.faturamento_mes), kpis.os_mes + " OS entregues"],
    ["Ticket médio", money(kpis.ticket_medio), "por OS"],
    ["Conversao orçamento", kpis.conversao_orcamento_pct + "%", `${kpis.orcamentos_aprovados}/${kpis.orcamentos_total}`],
    ["OS abertas", kpis.os_abertas, "em andamento"],
    ["Receber aberto", money(kpis.receber_aberto), "conta a receber"],
    ["Receber atrasado", money(kpis.receber_atrasado), "em atraso"],
    ["Pagar atrasado", money(kpis.pagar_atrasado), "contas a pagar"],
    ["Saldo caixa", money(kpis.saldo_caixa), "entradas"],
  ];
  cards.forEach(([label, value, sub]) => {
    grid.appendChild(el("div", { class: "kpi" }, [el("div", { class: "label" }, label), el("div", { class: "value" }, value), el("div", { class: "sub" }, sub)]));
  });
  c.appendChild(grid);

  const top = await api("/reports/top-servicos?limit=8");
  const card = el("div", { class: "card" });
  card.appendChild(el("h2", { style: "font-size:16px;margin-bottom:12px" }, "Serviços mais realizados"));
  const wrap = el("div", { class: "table-wrap" });
  wrap.appendChild(el("table", {}, [
    el("thead", {}, el("tr", {}, [el("th", {}, "Serviço"), el("th", {}, "Quantidade"), el("th", {}, "Total")])),
    el("tbody", {}, top.length ? top.map((t) => el("tr", {}, [el("td", {}, t.descricao), el("td", {}, String(t.qtd)), el("td", {}, money(t.total))])) : [el("tr", {}, el("td", { colspan: "3", class: "empty" }, "Nenhum serviço realizado"))]),
  ]));
  card.appendChild(wrap);
  c.appendChild(card);
});

/* ---------------- Clientes ---------------- */
route("clients", async (c) => {
  const clients = await api("/clients");
  const toolbar = el("div", { class: "toolbar" });
  const search = el("input", { class: "search", placeholder: "Buscar cliente..." });
  search.addEventListener("input", () => filter());
  const newBtn = el("button", { class: "btn", onclick: () => clientModal() }, "+ Novo cliente");
  toolbar.appendChild(search); toolbar.appendChild(el("div", { class: "right" }, newBtn));
  c.appendChild(toolbar);

  const tableWrap = el("div", { class: "table-wrap card" });
  c.appendChild(tableWrap);
  function renderTable(list) {
    tableWrap.innerHTML = "";
    if (!list.length) { tableWrap.appendChild(el("div", { class: "empty" }, "Nenhum cliente.")); return; }
    const tbody = el("tbody", {});
    list.forEach((cl) => {
      tbody.appendChild(el("tr", {}, [
        el("td", {}, cl.name),
        el("td", {}, cl.document || "—"),
        el("td", {}, cl.phone || "—"),
        el("td", {}, badge(cl.classification)),
        el("td", {}, el("button", { class: "btn small secondary", onclick: () => clientModal(cl) }, "Editar")),
      ]));
    });
    tableWrap.appendChild(el("table", {}, [
      el("thead", {}, el("tr", {}, [el("th", {}, "Nome"), el("th", {}, "Documento"), el("th", {}, "Telefone"), el("th", {}, "Classificação"), el("th", {}, "Ações")])),
      tbody,
    ]));
  }
  function filter() {
    const q = search.value.toLowerCase();
    renderTable(clients.filter((cl) => cl.name.toLowerCase().includes(q)));
  }
  renderTable(clients);
});

async function clientModal(cl) {
  const f = el("div", { class: "form-row" });
  const name = input("name", cl?.name || "");
  const document = input("document", cl?.document || "");
  const kind = select("kind", [{ value: "PF", label: "Pessoa Física" }, { value: "PJ", label: "Pessoa Jurídica" }], cl?.kind || "PF");
  const classification = select("classification", [
    { value: "particular", label: "Particular" }, { value: "frota", label: "Frota" },
    { value: "convenio", label: "Convênio" }, { value: "corporativo", label: "Corporativo" }, { value: "público", label: "Público" },
  ], cl?.classification || "particular");
  const phone = input("phone", cl?.phone || "");
  const whatsapp = input("whatsapp", cl?.whatsapp || "");
  const email = input("email", cl?.email || "");
  const address = input("address", cl?.address || "");
  const notes = el("textarea", { name: "notes", rows: 2 }, cl?.notes || "");
  f.appendChild(field("Nome / Razão social", name));
  f.appendChild(field("CPF / CNPJ", document));
  f.appendChild(field("Tipo", kind));
  f.appendChild(field("Classificação", classification));
  f.appendChild(field("Telefone", phone));
  f.appendChild(field("WhatsApp", whatsapp));
  f.appendChild(field("E-mail", email));
  f.appendChild(field("Endereço", address));
  f.appendChild(el("div", { class: "form-row full" }, field("Observações", notes)));
  openModal(cl ? "Editar cliente" : "Novo cliente", f, async () => {
    const body = {
      name: name.value, document: document.value, kind: kind.value,
      classification: classification.value, phone: phone.value, whatsapp: whatsapp.value,
      email: email.value, address: address.value, notes: notes.value,
    };
    if (cl) await api("/clients/" + cl.id, { method: "PUT", body: JSON.stringify(body) });
    else await api("/clients", { method: "POST", body: JSON.stringify(body) });
    go("clients");
  });
}

/* ---------------- Veículos ---------------- */
route("vehicles", async (c) => {
  const vehicles = await api("/vehicles");
  const clients = await api("/clients");
  const toolbar = el("div", { class: "toolbar" });
  const newBtn = el("button", { class: "btn", onclick: () => vehicleModal(clients) }, "+ Novo veículo");
  toolbar.appendChild(el("div", { class: "right" }, newBtn));
  c.appendChild(toolbar);
  const tableWrap = el("div", { class: "table-wrap card" });
  c.appendChild(tableWrap);
  if (!vehicles.length) tableWrap.appendChild(el("div", { class: "empty" }, "Nenhum veículo cadastrado."));
  else {
    const tbody = el("tbody", {});
    vehicles.forEach((v) => {
      tbody.appendChild(el("tr", {}, [
        el("td", {}, v.plate || "—"),
        el("td", {}, [v.brand || "", v.model || "", v.year_model || ""] .filter(Boolean).join(" ")),
        el("td", {}, clients.find((cl) => cl.id === v.client_id)?.name || "—"),
        el("td", {}, fmtDate(v.next_revision_date)),
        el("td", {}, el("button", { class: "btn small secondary", onclick: () => vehicleModal(clients, v) }, "Editar")),
      ]));
    });
    tableWrap.appendChild(el("table", {}, [
      el("thead", {}, el("tr", {}, [el("th", {}, "Placa"), el("th", {}, "Veículo"), el("th", {}, "Proprietário"), el("th", {}, "Próxima revisão"), el("th", {}, "Ações")])),
      tbody,
    ]));
  }
});

async function vehicleModal(clients, v) {
  const clientSel = select("client_id", clients.map((cl) => ({ value: cl.id, label: cl.name })), v?.client_id || clients[0]?.id);
  const plate = input("plate", v?.plate || "");
  const brand = input("brand", v?.brand || "");
  const model = input("model", v?.model || "");
  const year_model = input("year_model", v?.year_model || "");
  const chassi = input("chassi", v?.chassi || "");
  const renavam = input("renavam", v?.renavam || "");
  const cor = input("cor", v?.cor || "");
  const fuel = input("fuel", v?.fuel || "");
  const odometer = input("odometer", v?.odometer || "", "number");
  const vehicle_type = select("vehicle_type", [{ value: "carro", label: "Carro" }, { value: "moto", label: "Moto" }, { value: "caminhão", label: "Caminhão" }, { value: "outro", label: "Outro" }], v?.vehicle_type || "carro");
  const next_revision_date = input("next_revision_date", v?.next_revision_date || "", "date");
  const warranty_until = input("warranty_until", v?.warranty_until || "", "date");
  const f = el("div", { class: "form-row" });
  f.appendChild(field("Proprietário", clientSel));
  f.appendChild(field("Placa", plate));
  f.appendChild(field("Marca", brand));
  f.appendChild(field("Modelo", model));
  f.appendChild(field("Ano/Modelo", year_model));
  f.appendChild(field("Chassi", chassi));
  f.appendChild(field("Renavam", renavam));
  f.appendChild(field("Cor", cor));
  f.appendChild(field("Combustível", fuel));
  f.appendChild(field("Tipo", vehicle_type));
  f.appendChild(field("Km atual", odometer));
  f.appendChild(field("Próxima revisão", next_revision_date));
  f.appendChild(field("Garantia até", warranty_until));
  openModal(v ? "Editar veículo" : "Novo veículo", f, async () => {
    const body = {
      client_id: Number(clientSel.value), plate: plate.value, brand: brand.value, model: model.value,
      year_model: year_model.value, chassi: chassi.value, renavam: renavam.value, cor: cor.value,
      fuel: fuel.value, vehicle_type: vehicle_type.value,
      odometer: odometer.value ? Number(odometer.value) : null,
      next_revision_date: next_revision_date.value || null,
      warranty_until: warranty_until.value || null,
    };
    if (v) await api("/vehicles/" + v.id, { method: "PUT", body: JSON.stringify(body) });
    else await api("/vehicles", { method: "POST", body: JSON.stringify(body) });
    go("vehicles");
  });
}

/* ---------------- Orçamentos ---------------- */
route("quotes", async (c) => {
  const quotes = await api("/quotes");
  const clients = await api("/clients");
  const toolbar = el("div", { class: "toolbar" });
  const newBtn = el("button", { class: "btn", onclick: () => quoteModal(clients, []) }, "+ Novo orçamento");
  toolbar.appendChild(el("div", { class: "right" }, newBtn));
  c.appendChild(toolbar);
  const tableWrap = el("div", { class: "table-wrap card" });
  c.appendChild(tableWrap);
  if (!quotes.length) tableWrap.appendChild(el("div", { class: "empty" }, "Nenhum orçamento."));
  else {
    const tbody = el("tbody", {});
    quotes.forEach((q) => {
      const tr = el("tr", {}, [
        el("td", {}, q.number),
        el("td", {}, q.client_name),
        el("td", {}, q.vehicle_label || "—"),
        el("td", {}, money(q.total)),
        el("td", {}, badge(q.status)),
        el("td", {}, el("button", { class: "btn small secondary", onclick: () => quoteModal(clients, [q]) }, "Detalhes")),
      ]);
      tbody.appendChild(tr);
    });
    tableWrap.appendChild(el("table", {}, [
      el("thead", {}, el("tr", {}, [el("th", {}, "Nº"), el("th", {}, "Cliente"), el("th", {}, "Veículo"), el("th", {}, "Total"), el("th", {}, "Status"), el("th", {}, "Ações")])),
      tbody,
    ]));
  }
});

async function quoteModal(clients, quotes) {
  const q = quotes[0];
  const clientSel = select("client_id", clients.map((cl) => ({ value: cl.id, label: cl.name })), q?.client_id || clients[0]?.id);
  const valid = input("valid_until", q?.valid_until || "", "date");
  const obs = el("textarea", { name: "observations", rows: 2 }, q?.observations || "");
  const discount = input("discount", q?.discount || "0", "number");
  const f = el("div", { class: "form-row" });
  f.appendChild(field("Cliente", clientSel));
  f.appendChild(field("Validade", valid));
  f.appendChild(field("Desconto", discount));
  f.appendChild(el("div", { class: "form-row full" }, field("Observações", obs)));
  const itemsBox = el("div", { class: "card", style: "margin-top:12px" });
  itemsBox.appendChild(el("div", { class: "flex between" }, [el("b", {}, "Itens (serviços/peças)"),
    el("button", { class: "btn small secondary", onclick: () => addQuoteItem(itemsBox) }, "+ Adicionar")]));
  (q?.items || []).forEach((it) => addQuoteItem(itemsBox, it));
  itemsBox.appendChild(el("div", { id: "quote-total", class: "muted", style: "margin-top:10px" }, "Total: R$ 0,00"));
  openModal(q ? "Orçamento " + q.number : "Novo orçamento", f, async () => {
    const items = [...itemsBox.querySelectorAll(".item-row")].map((r) => ({
      kind: r.querySelector("[name=kind]").value,
      description: r.querySelector("[name=description]").value,
      quantity: Number(r.querySelector("[name=quantity]").value) || 1,
      unit_price: Number(r.querySelector("[name=unit_price]").value) || 0,
    }));
    const body = {
      client_id: Number(clientSel.value),
      valid_until: valid.value || null,
      observations: obs.value,
      discount: Number(discount.value) || 0,
      items,
    };
    if (q) {
      await api("/quotes/" + q.id, { method: "PUT", body: JSON.stringify(body) });
    } else {
      await api("/quotes", { method: "POST", body: JSON.stringify(body) });
    }
    go("quotes");
  }, q ? "Salvar" : "Criar");

  function addQuoteItem(box, it) {
    const row = el("div", { class: "item-row flex flex-wrap", style: "margin-top:8px;align-items:flex-end" });
    const kind = select("kind", [{ value: "service", label: "Serviço" }, { value: "part", label: "Peça" }, { value: "fee", label: "Taxa" }], it?.kind || "service");
    const desc = input("description", it?.description || "");
    const qty = input("quantity", it?.quantity ?? 1, "number");
    const price = input("unit_price", it?.unit_price ?? 0, "number");
    row.appendChild(el("div", {}, [el("label", {}, "Tipo"), kind]));
    row.appendChild(el("div", { style: "flex:2" }, [el("label", {}, "Descrição"), desc]));
    row.appendChild(el("div", { style: "width:70px" }, [el("label", {}, "Qtd"), qty]));
    row.appendChild(el("div", { style: "width:110px" }, [el("label", {}, "Preço unit."), price]));
    row.appendChild(el("button", { class: "btn small danger", onclick: () => row.remove() }, "✕"));
    const recalc = () => {
      const total = (Number(qty.value) || 0) * (Number(price.value) || 0);
      row.querySelector(".item-total") || row.appendChild(el("div", { class: "item-total muted", style: "width:90px" }, money(total)));
      row.querySelector(".item-total").textContent = money(total);
      updateTotal();
    };
    qty.addEventListener("input", recalc); price.addEventListener("input", recalc);
    const wrap = el("div", { style: "width:100%" });
    wrap.appendChild(row);
    box.appendChild(wrap);
    if (it) recalc();
  }
  function updateTotal() {
    let total = 0;
    itemsBox.querySelectorAll(".item-row").forEach((r) => {
      const q = Number(r.querySelector("[name=quantity]").value) || 0;
      const p = Number(r.querySelector("[name=unit_price]").value) || 0;
      total += q * p;
    });
    $("#quote-total", itemsBox).textContent = "Total: " + money(total);
  }
}

/* ---------------- Agendamento ---------------- */
route("appointments", async (c) => {
  const list = await api("/appointments");
  const clients = await api("/clients");
  const mechanics = await api("/mechanics");
  const boxes = await api("/boxes");
  const toolbar = el("div", { class: "toolbar" });
  const newBtn = el("button", { class: "btn", onclick: () => apptModal(clients, mechanics, boxes) }, "+ Novo agendamento");
  toolbar.appendChild(el("div", { class: "right" }, newBtn));
  c.appendChild(toolbar);
  const card = el("div", { class: "table-wrap card" });
  c.appendChild(card);
  if (!list.length) card.appendChild(el("div", { class: "empty" }, "Nenhum agendamento."));
  else {
    const tbody = el("tbody", {});
    list.forEach((a) => {
      tbody.appendChild(el("tr", {}, [
        el("td", {}, fmtDateTime(a.start_at)),
        el("td", {}, clients.find((cl) => cl.id === a.client_id)?.name || "—"),
        el("td", {}, a.service_desc),
        el("td", {}, mechanics.find((m) => m.id === a.mechanic_id)?.name || "—"),
        el("td", {}, badge(a.status)),
      ]));
    });
    card.appendChild(el("table", {}, [
      el("thead", {}, el("tr", {}, [el("th", {}, "Data/Hora"), el("th", {}, "Cliente"), el("th", {}, "Serviço"), el("th", {}, "Mecânico"), el("th", {}, "Status")])),
      tbody,
    ]));
  }
});

async function apptModal(clients, mechanics, boxes) {
  const clientSel = select("client_id", clients.map((cl) => ({ value: cl.id, label: cl.name })), clients[0]?.id);
  const mechanicSel = select("mechanic_id", [{ value: "", label: "—" }, ...mechanics.map((m) => ({ value: m.id, label: m.name }))]);
  const boxSel = select("box_id", [{ value: "", label: "—" }, ...boxes.map((b) => ({ value: b.id, label: b.name }))]);
  const service = input("service_desc", "");
  const start = input("start_at", "", "datetime-local");
  const notes = el("textarea", { name: "notes", rows: 2 });
  const f = el("div", { class: "form-row" });
  f.appendChild(field("Cliente", clientSel));
  f.appendChild(field("Serviço", service));
  f.appendChild(field("Mecânico", mechanicSel));
  f.appendChild(field("Box/Elevador", boxSel));
  f.appendChild(field("Data/Hora", start));
  f.appendChild(el("div", { class: "form-row full" }, field("Observações", notes)));
  openModal("Novo agendamento", f, async () => {
    const body = {
      client_id: Number(clientSel.value),
      service_desc: service.value,
      mechanic_id: mechanicSel.value ? Number(mechanicSel.value) : null,
      box_id: boxSel.value ? Number(boxSel.value) : null,
      start_at: start.value,
      notes: notes.value,
    };
    await api("/appointments", { method: "POST", body: JSON.stringify(body) });
    go("appointments");
  });
}

/* ---------------- Ordem de Serviço ---------------- */
route("work-orders", async (c) => {
  const list = await api("/work-orders");
  const toolbar = el("div", { class: "toolbar" });
  const newBtn = el("button", { class: "btn", onclick: () => osModal() }, "+ Nova OS");
  toolbar.appendChild(el("div", { class: "right" }, newBtn));
  c.appendChild(toolbar);
  const card = el("div", { class: "table-wrap card" });
  c.appendChild(card);
  if (!list.length) card.appendChild(el("div", { class: "empty" }, "Nenhuma Ordem de Serviço."));
  else {
    const tbody = el("tbody", {});
    list.forEach((o) => {
      tbody.appendChild(el("tr", {}, [
        el("td", {}, o.number),
        el("td", {}, o.client_name),
        el("td", {}, o.vehicle_label || "—"),
        el("td", {}, money(o.total)),
        el("td", {}, badge(o.status)),
        el("td", {}, el("button", { class: "btn small secondary", onclick: () => osDetail(o) }, "Abrir")),
      ]));
    });
    card.appendChild(el("table", {}, [
      el("thead", {}, el("tr", {}, [el("th", {}, "Nº"), el("th", {}, "Cliente"), el("th", {}, "Veículo"), el("th", {}, "Total"), el("th", {}, "Status"), el("th", {}, "Ações")])),
      tbody,
    ]));
  }
});

async function osModal() {
  const clients = await api("/clients");
  const clientSel = select("client_id", clients.map((cl) => ({ value: cl.id, label: cl.name })), clients[0]?.id);
  const obs = el("textarea", { name: "observations", rows: 2 });
  const notes = el("textarea", { name: "notes_internal", rows: 2 });
  const f = el("div", { class: "form-row" });
  f.appendChild(field("Cliente", clientSel));
  f.appendChild(field("Observações (cliente)", obs));
  f.appendChild(el("div", { class: "form-row full" }, field("Observações internas", notes)));
  openModal("Nova Ordem de Serviço", f, async () => {
    await api("/work-orders", { method: "POST", body: JSON.stringify({ client_id: Number(clientSel.value), observations: obs.value, notes_internal: notes.value }) });
    go("work-orders");
  });
}

async function osDetail(o) {
  const os = await api("/work-orders/" + o.id);
  const card = el("div", { class: "card" });
  card.appendChild(el("h2", { style: "font-size:18px" }, "OS " + os.number));
  const meta = el("div", { class: "grid cols-4", style: "margin-bottom:14px" });
  [["Cliente", os.client_name], ["Veículo", os.vehicle_label || "—"], ["Placa", os.vehicle_plate || "—"], ["Km", os.vehicle_odometer || "—"]].forEach(([k, v]) => {
    meta.appendChild(el("div", { class: "kpi" }, [el("div", { class: "label" }, k), el("div", { class: "value", style: "font-size:14px" }, v)]));
  });
  card.appendChild(meta);
  card.appendChild(el("div", { class: "flex" }, [badge(os.status), el("span", { class: "muted" }, "Status atual")]));

  // Itens
  const itemsCard = el("div", { class: "card", style: "margin-top:14px" });
  itemsCard.appendChild(el("b", {}, "Itens"));
  const tbody = el("tbody", {});
  os.items.forEach((it) => tbody.appendChild(el("tr", {}, [el("td", {}, it.description), el("td", {}, String(it.quantity)), el("td", {}, money(it.unit_price)), el("td", {}, money(it.total))])));
  tbody.appendChild(el("tr", { class: "total-row" }, [el("td", { colspan: "3" }, "Total"), el("td", {}, money(os.total))]));
  itemsCard.appendChild(el("div", { class: "table-wrap" }, el("table", {}, [
    el("thead", {}, el("tr", {}, [el("th", {}, "Item"), el("th", {}, "Qtd"), el("th", {}, "Preço"), el("th", {}, "Total")])),
    tbody,
  ])));
  card.appendChild(itemsCard);

  // Ações de status
  const statusCard = el("div", { class: "card", style: "margin-top:14px" });
  statusCard.appendChild(el("b", {}, "Controle de status"));
  const statuses = ["aberta", "em_andamento", "aguardando_peça", "aguardando_aprovação", "concluída", "entregue", "cancelada"];
  const row = el("div", { class: "flex flex-wrap", style: "margin-top:10px" });
  statuses.forEach((s) => {
    row.appendChild(el("button", { class: "btn small " + (s === os.status ? "" : "secondary"), onclick: () => changeStatus(os.id, s) }, s));
  });
  statusCard.appendChild(row);
  card.appendChild(statusCard);

  // PDF
  card.appendChild(el("div", { class: "flex", style: "margin-top:14px" }, [
    el("button", { class: "btn secondary", onclick: async () => { const r = await api("/work-orders/" + os.id + "/pdf", { method: "POST" }); window.open(r.path, "_blank"); } }, "📄 Gerar PDF"),
    el("span", { class: "muted" }, "Assinatura: " + (os.signature_out_path ? "registrada" : "aguardando")),
  ]));

  const close = el("button", { class: "btn secondary", onclick: closeModal }, "Fechar");
  openModal("OS " + os.number, card, () => {}, "Fechar");
}

async function changeStatus(id, status) {
  const fd = new FormData();
  fd.append("status", status);
  await api("/work-orders/" + id + "/status", { method: "POST", body: fd });
  go("work-orders");
}

/* ---------------- Catálogo ---------------- */
route("catalog", async (c) => {
  const services = await api("/service-items");
  const mechanics = await api("/mechanics");
  const boxes = await api("/boxes");
  const tabs = el("div", { class: "flex", style: "margin-bottom:16px" });
  const panes = el("div", { id: "catalog-panes" });
  const makeTab = (label, fn) => {
    const b = el("button", { class: "btn secondary small" }, label);
    b.addEventListener("click", () => {
      tabs.querySelectorAll("button").forEach((x) => x.classList.add("secondary"));
      b.classList.remove("secondary");
      panes.innerHTML = "";
      panes.appendChild(fn());
    });
    tabs.appendChild(b);
  };
  makeTab("Serviços", () => serviceTable(services));
  makeTab("Mecânicos", () => mechanicTable(mechanics));
  makeTab("Boxes", () => boxTable(boxes));
  tabs.firstChild.click();
  c.appendChild(tabs);
  c.appendChild(panes);
});

function serviceTable(services) {
  const card = el("div", { class: "table-wrap card" });
  card.appendChild(el("div", { class: "flex between" }, [el("b", {}, "Catálogo de serviços"), el("button", { class: "btn small", onclick: () => serviceModal() }, "+ Novo serviço")]));
  const tbody = el("tbody", {});
  services.forEach((s) => tbody.appendChild(el("tr", {}, [el("td", {}, s.description), el("td", {}, s.category || "—"), el("td", {}, String(s.estimated_minutes || "") + " min"), el("td", {}, money(s.labor_price))])));
  card.appendChild(el("table", {}, [el("thead", {}, el("tr", {}, [el("th", {}, "Serviço"), el("th", {}, "Categoria"), el("th", {}, "Tempo"), el("th", {}, "Mão de obra")])), tbody]));
  return card;
}
async function serviceModal() {
  const desc = input("description", "");
  const minutes = input("estimated_minutes", "0", "number");
  const price = input("labor_price", "0", "number");
  const category = input("category", "");
  const f = el("div", { class: "form-row" });
  f.appendChild(field("Descrição", desc)); f.appendChild(field("Categoria", category));
  f.appendChild(field("Tempo (min)", minutes)); f.appendChild(field("Valor mão de obra", price));
  openModal("Novo serviço", f, async () => {
    await api("/service-items", { method: "POST", body: JSON.stringify({ description: desc.value, estimated_minutes: Number(minutes.value) || 0, labor_price: Number(price.value) || 0, category: category.value }) });
    go("catalog");
  });
}

function mechanicTable(mechanics) {
  const card = el("div", { class: "table-wrap card" });
  card.appendChild(el("div", { class: "flex between" }, [el("b", {}, "Mecânicos / Técnicos"), el("button", { class: "btn small", onclick: () => mechanicModal() }, "+ Novo mecânico")]));
  const tbody = el("tbody", {});
  mechanics.forEach((m) => tbody.appendChild(el("tr", {}, [el("td", {}, m.name), el("td", {}, (m.specialties || []).join(", ") || "—"), el("td", {}, m.commission_mode), el("td", {}, String(m.commission_percent) + "%")])));
  card.appendChild(el("table", {}, [el("thead", {}, el("tr", {}, [el("th", {}, "Nome"), el("th", {}, "Especialidades"), el("th", {}, "Comissão"), el("th", {}, "Percentual")])), tbody]));
  return card;
}
async function mechanicModal() {
  const name = input("name", "");
  const phone = input("phone", "");
  const specs = input("specialties", "");
  const mode = select("commission_mode", [{ value: "percent_labor", label: "% sobre mão de obra" }, { value: "percent_parts", label: "% sobre peças" }, { value: "fixed", label: "Valor fixo" }, { value: "none", label: "Sem comissão" }]);
  const percent = input("commission_percent", "0", "number");
  const f = el("div", { class: "form-row" });
  f.appendChild(field("Nome", name)); f.appendChild(field("Telefone", phone));
  f.appendChild(field("Especialidades (separadas por ,)", specs)); f.appendChild(field("Regra de comissão", mode));
  f.appendChild(field("Percentual", percent));
  openModal("Novo mecânico", f, async () => {
    await api("/mechanics", { method: "POST", body: JSON.stringify({ name: name.value, phone: phone.value, specialties: specs.value.split(",").map((s) => s.trim()).filter(Boolean), commission_mode: mode.value, commission_percent: Number(percent.value) || 0 }) });
    go("catalog");
  });
}

function boxTable(boxes) {
  const card = el("div", { class: "table-wrap card" });
  card.appendChild(el("div", { class: "flex between" }, [el("b", {}, "Boxes / Elevadores"), el("button", { class: "btn small", onclick: boxModal }, "+ Novo box")]));
  const tbody = el("tbody", {});
  boxes.forEach((b) => tbody.appendChild(el("tr", {}, [el("td", {}, b.name), el("td", {}, b.kind), el("td", {}, String(b.capacity))])));
  card.appendChild(el("table", {}, [el("thead", {}, el("tr", {}, [el("th", {}, "Nome"), el("th", {}, "Tipo"), el("th", {}, "Capacidade")])), tbody]));
  return card;
}
function boxModal() {
  const name = input("name", "");
  const kind = select("kind", [{ value: "box", label: "Box" }, { value: "elevado", label: "Elevador" }]);
  const cap = input("capacity", "1", "number");
  const f = el("div", { class: "form-row" });
  f.appendChild(field("Nome", name)); f.appendChild(field("Tipo", kind));
  f.appendChild(field("Capacidade", cap));
  openModal("Novo box", f, async () => {
    await api("/boxes", { method: "POST", body: JSON.stringify({ name: name.value, kind: kind.value, capacity: Number(cap.value) || 1 }) });
    go("catalog");
  });
}

/* ---------------- Estoque ---------------- */
route("inventory", async (c) => {
  const products = await api("/inventory/products");
  const toolbar = el("div", { class: "toolbar" });
  const search = el("input", { class: "search", placeholder: "Buscar produto..." });
  const low = el("label", { style: "font-weight:600;color:var(--muted)" }, [el("input", { type: "checkbox", id: "low-stock", style: "width:auto" }), " Estoque baixo"]);
  search.addEventListener("input", () => filter());
  low.querySelector("input").addEventListener("change", filter());
  const newBtn = el("button", { class: "btn", onclick: () => productModal() }, "+ Novo produto");
  toolbar.appendChild(search); toolbar.appendChild(low); toolbar.appendChild(el("div", { class: "right" }, newBtn));
  c.appendChild(toolbar);
  const tableWrap = el("div", { class: "table-wrap card" });
  c.appendChild(tableWrap);
  function render(list) {
    tableWrap.innerHTML = "";
    if (!list.length) { tableWrap.appendChild(el("div", { class: "empty" }, "Nenhum produto.")); return; }
    const tbody = el("tbody", {});
    list.forEach((p) => {
      const low = Number(p.stock) <= Number(p.stock_min);
      tbody.appendChild(el("tr", {}, [
        el("td", {}, p.code),
        el("td", {}, p.description),
        el("td", {}, String(p.stock) + " " + p.unit),
        el("td", {}, money(p.sale_price || 0)),
        el("td", {}, low ? el("span", { class: "badge overdue" }, "BAIXO") : "—"),
        el("td", {}, el("button", { class: "btn small secondary", onclick: () => productModal(p) }, "Editar")),
      ]));
    });
    tableWrap.appendChild(el("table", {}, [el("thead", {}, el("tr", {}, [el("th", {}, "Código"), el("th", {}, "Descrição"), el("th", {}, "Estoque"), el("th", {}, "Preço"), el("th", {}, "Alerta"), el("th", {}, "Ações")])), tbody]));
  }
  function filter() {
    const q = search.value.toLowerCase();
    const lo = $("#low-stock").checked;
    render(products.filter((p) => p.description.toLowerCase().includes(q) && (lo ? Number(p.stock) <= Number(p.stock_min) : true)));
  }
  render(products);
});

async function productModal(p) {
  const code = input("code", p?.code || "");
  const desc = input("description", p?.description || "");
  const orig = input("original_code", p?.original_code || "");
  const unit = input("unit", p?.unit || "un");
  const stock = input("stock", p?.stock ?? 0, "number");
  const stock_min = input("stock_min", p?.stock_min ?? 0, "number");
  const cost = input("cost_price", p?.cost_price ?? 0, "number");
  const sale = input("sale_price", p?.sale_price ?? 0, "number");
  const app = input("application", p?.application || "");
  const f = el("div", { class: "form-row" });
  f.appendChild(field("Código interno", code)); f.appendChild(field("Código original", orig));
  f.appendChild(field("Descrição", desc)); f.appendChild(field("Aplicação", app));
  f.appendChild(field("Unidade", unit)); f.appendChild(field("Estoque", stock));
  f.appendChild(field("Estoque mínimo", stock_min)); f.appendChild(field("Custo", cost));
  f.appendChild(field("Preço de venda", sale));
  openModal(p ? "Editar produto" : "Novo produto", f, async () => {
    const body = { code: code.value, description: desc.value, original_code: orig.value, unit: unit.value, application: app.value, stock_min: Number(stock_min.value) || 0, cost_price: Number(cost.value) || 0, sale_price: Number(sale.value) || 0 };
    if (p) {
      await api("/inventory/products/" + p.id, { method: "PUT", body: JSON.stringify(body) });
    } else {
      body.stock = Number(stock.value) || 0;
      await api("/inventory/products", { method: "POST", body: JSON.stringify(body) });
    }
    go("inventory");
  });
}

/* ---------------- Financeiro ---------------- */
route("finance", async (c) => {
  const tabs = el("div", { class: "flex", style: "margin-bottom:16px" });
  const panes = el("div", { id: "fin-panes" });
  const makeTab = (label, fn) => {
    const b = el("button", { class: "btn secondary small" }, label);
    b.addEventListener("click", async () => {
      tabs.querySelectorAll("button").forEach((x) => x.classList.add("secondary"));
      b.classList.remove("secondary");
      panes.innerHTML = "";
      panes.appendChild(await fn());
    });
    tabs.appendChild(b);
  };
  makeTab("Contas a receber", receivablesView);
  makeTab("Contas a pagar", payablesView);
  makeTab("Caixa / Bancos", accountsView);
  tabs.firstChild.click();
  c.appendChild(tabs);
  c.appendChild(panes);
});

async function receivablesView() {
  const list = await api("/finance/receivables");
  const card = el("div", { class: "card" });
  card.appendChild(el("div", { class: "flex between" }, [el("b", {}, "Contas a receber"), el("button", { class: "btn small", onclick: () => receivableModal() }, "+ Conta")]));
  const tbody = el("tbody", {});
  list.forEach((r) => tbody.appendChild(el("tr", {}, [el("td", {}, r.description), el("td", {}, money(r.amount)), el("td", {}, money(r.paid_amount)), el("td", {}, badge(r.status)), el("td", {}, fmtDate(r.due_date))])));
  card.appendChild(el("div", { class: "table-wrap" }, el("table", {}, [el("thead", {}, el("tr", {}, [el("th", {}, "Descrição"), el("th", {}, "Valor"), el("th", {}, "Pago"), el("th", {}, "Status"), el("th", {}, "Vencimento")])), tbody])));
  return card;
}
async function receivableModal() {
  const clients = await api("/clients");
  const clientSel = select("client_id", clients.map((cl) => ({ value: cl.id, label: cl.name })), clients[0]?.id);
  const amount = input("amount", "0", "number");
  const due = input("due_date", "", "date");
  const f = el("div", { class: "form-row" });
  f.appendChild(field("Cliente", clientSel)); f.appendChild(field("Valor", amount));
  f.appendChild(field("Vencimento", due));
  openModal("Nova conta a receber", f, async () => {
    await api("/finance/receivables", { method: "POST", body: JSON.stringify({ client_id: Number(clientSel.value), amount: Number(amount.value) || 0, due_date: due.value || null }) });
    go("finance");
  });
}

async function payablesView() {
  const list = await api("/finance/payables");
  const card = el("div", { class: "card" });
  card.appendChild(el("div", { class: "flex between" }, [el("b", {}, "Contas a pagar"), el("button", { class: "btn small", onclick: payableModal }, "+ Conta")]));
  const tbody = el("tbody", {});
  list.forEach((p) => tbody.appendChild(el("tr", {}, [el("td", {}, p.description), el("td", {}, money(p.amount)), el("td", {}, money(p.paid_amount)), el("td", {}, badge(p.status)), el("td", {}, fmtDate(p.due_date))])));
  card.appendChild(el("div", { class: "table-wrap" }, el("table", {}, [el("thead", {}, el("tr", {}, [el("th", {}, "Descrição"), el("th", {}, "Valor"), el("th", {}, "Pago"), el("th", {}, "Status"), el("th", {}, "Vencimento")])), tbody])));
  return card;
}
function payableModal() {
  const desc = input("description", "");
  const amount = input("amount", "0", "number");
  const due = input("due_date", "", "date");
  const f = el("div", { class: "form-row" });
  f.appendChild(field("Descrição", desc)); f.appendChild(field("Valor", amount));
  f.appendChild(field("Vencimento", due));
  openModal("Nova conta a pagar", f, async () => {
    await api("/finance/payables", { method: "POST", body: JSON.stringify({ description: desc.value, amount: Number(amount.value) || 0, due_date: due.value || null }) });
    go("finance");
  });
}

async function accountsView() {
  const list = await api("/finance/accounts");
  const card = el("div", { class: "card" });
  card.appendChild(el("div", { class: "flex between" }, [el("b", {}, "Caixa / Bancos"), el("button", { class: "btn small", onclick: accountModal }, "+ Conta")]));
  const tbody = el("tbody", {});
  list.forEach((a) => tbody.appendChild(el("tr", {}, [el("td", {}, a.name), el("td", {}, a.kind), el("td", {}, money(a.current_balance))])));
  card.appendChild(el("div", { class: "table-wrap" }, el("table", {}, [el("thead", {}, el("tr", {}, [el("th", {}, "Nome"), el("th", {}, "Tipo"), el("th", {}, "Saldo")])), tbody])));
  return card;
}
function accountModal() {
  const name = input("name", "");
  const kind = select("kind", [{ value: "banco", label: "Banco" }, { value: "caixa", label: "Caixa" }, { value: "carteira", label: "Carteira" }]);
  const bal = input("initial_balance", "0", "number");
  const f = el("div", { class: "form-row" });
  f.appendChild(field("Nome", name)); f.appendChild(field("Tipo", kind));
  f.appendChild(field("Saldo inicial", bal));
  openModal("Nova conta", f, async () => {
    await api("/finance/accounts", { method: "POST", body: JSON.stringify({ name: name.value, kind: kind.value, initial_balance: Number(bal.value) || 0 }) });
    go("finance");
  });
}

/* ---------------- Usuários ---------------- */
route("users", async (c) => {
  const users = await api("/users");
  const toolbar = el("div", { class: "toolbar" });
  const newBtn = el("button", { class: "btn", onclick: () => userModal() }, "+ Novo usuário");
  toolbar.appendChild(el("div", { class: "right" }, newBtn));
  c.appendChild(toolbar);
  const card = el("div", { class: "table-wrap card" });
  c.appendChild(card);
  const tbody = el("tbody", {});
  users.forEach((u) => tbody.appendChild(el("tr", {}, [el("td", {}, u.name), el("td", {}, u.username), el("td", {}, badge(u.role)), el("td", {}, u.is_active ? "Ativo" : "Inativo")])));
  card.appendChild(el("table", {}, [el("thead", {}, el("tr", {}, [el("th", {}, "Nome"), el("th", {}, "Usuário"), el("th", {}, "Função"), el("th", {}, "Status")])), tbody]));
});

async function userModal() {
  const name = input("name", "");
  const username = input("username", "");
  const password = input("password", "", "password");
  const role = select("role", [{ value: "administrador", label: "Administrador" }, { value: "gerente", label: "Gerente" }, { value: "recepcionista", label: "Recepcionista" }, { value: "mecânico", label: "Mecânico" }, { value: "financeiro", label: "Financeiro" }, { value: "estoque", label: "Estoque" }]);
  const f = el("div", { class: "form-row" });
  f.appendChild(field("Nome", name)); f.appendChild(field("Usuário", username));
  f.appendChild(field("Senha", password)); f.appendChild(field("Função", role));
  openModal("Novo usuário", f, async () => {
    await api("/users", { method: "POST", body: JSON.stringify({ name: name.value, username: username.value, password: password.value, role: role.value }) });
    go("users");
  });
}

/* ---------------- Boot ---------------- */
window.addEventListener("hashchange", render);
render();
