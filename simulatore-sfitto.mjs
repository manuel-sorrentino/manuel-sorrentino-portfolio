export function evaluateScenario(days, scenario) {
  const occupied = days - scenario.vacant;
  const contributionPerDay = (scenario.rent - scenario.occupiedCost) / 30;
  const revenue = occupied * scenario.rent / 30;
  return {
    occupied,
    occupancy: occupied / days,
    revenue,
    occupiedCosts: occupied * scenario.occupiedCost / 30,
    net: occupied * contributionPerDay - scenario.turnover,
    contributionPerDay,
  };
}

export function compareScenarios(days, baseline, alternative) {
  const a = evaluateScenario(days, baseline);
  const b = evaluateScenario(days, alternative);
  const delta = b.net - a.net;
  const breakEven = b.contributionPerDay > 0
    ? days - (a.net + alternative.turnover) / b.contributionPerDay
    : null;
  const boundary = breakEven === null ? null : Math.floor(breakEven + 1e-9);
  const maxVacancy = boundary === null || boundary < 0 ? null : Math.min(days, boundary);
  return { a, b, delta, breakEven, maxVacancy };
}

if (typeof document !== "undefined") {
  const form = document.querySelector("#vacancy-form");
  const daysInput = document.querySelector("#horizon");
  const vacancyInputs = [document.querySelector("#a-vacant"), document.querySelector("#b-vacant")];
  const status = document.querySelector("#form-status");
  const results = document.querySelector("#results");
  const money = new Intl.NumberFormat("it-IT", { style: "currency", currency: "EUR", useGrouping: "always" });
  const percent = new Intl.NumberFormat("it-IT", { style: "percent", maximumFractionDigits: 1 });
  const decimals = new Intl.NumberFormat("it-IT", { maximumFractionDigits: 2 });
  const signedMoney = value => (value > 0.000001 ? "+" : "") + money.format(Math.abs(value) < 0.000001 ? 0 : value);
  const setText = (id, value) => { document.getElementById(id).textContent = value; };

  function readScenario(prefix) {
    return {
      rent: document.querySelector(`#${prefix}-rent`).valueAsNumber,
      vacant: document.querySelector(`#${prefix}-vacant`).valueAsNumber,
      occupiedCost: document.querySelector(`#${prefix}-cost`).valueAsNumber,
      turnover: document.querySelector(`#${prefix}-turnover`).valueAsNumber,
    };
  }

  function renderMetrics(id, scenario, result) {
    setText(`${id}-net`, money.format(result.net));
    setText(`${id}-occupied`, result.occupied);
    setText(`${id}-occupancy`, percent.format(result.occupancy));
    setText(`${id}-revenue`, money.format(result.revenue));
    setText(`${id}-occupied-cost`, money.format(result.occupiedCosts));
    setText(`${id}-turnover-result`, money.format(scenario.turnover));
  }

  function renderSensitivity(days, alternative, comparison) {
    const body = document.querySelector("#sensitivity");
    const center = comparison.maxVacancy ?? alternative.vacant;
    const positions = [...new Set([0, alternative.vacant, days, ...[-2, -1, 0, 1, 2].map(n => center + n)])]
      .filter(n => n >= 0 && n <= days).sort((a, b) => a - b);
    const rows = positions.map(vacant => {
      const row = document.createElement("tr");
      const value = evaluateScenario(days, { ...alternative, vacant }).net;
      const labels = [vacant === alternative.vacant ? `${vacant} (scenario B)` : vacant,
        money.format(value), signedMoney(value - comparison.a.net)];
      labels.forEach((value, index) => {
        const cell = document.createElement(index === 0 ? "th" : "td");
        if (index === 0) cell.scope = "row";
        cell.textContent = value;
        row.append(cell);
      });
      if (vacant === alternative.vacant) row.classList.add("current-scenario");
      return row;
    });
    body.replaceChildren(...rows);
  }

  function update() {
    const days = daysInput.valueAsNumber;
    vacancyInputs.forEach(input => { input.max = Number.isInteger(days) && days > 0 ? days : 365; });
    if (!form.checkValidity()) {
      status.textContent = "Controlla i valori inseriti. I giorni di sfitto devono essere interi e compresi nell’orizzonte.";
      results.hidden = true;
      return;
    }

    const baseline = readScenario("a");
    const alternative = readScenario("b");
    const comparison = compareScenarios(days, baseline, alternative);
    status.textContent = "";
    results.hidden = false;
    renderMetrics("a", baseline, comparison.a);
    renderMetrics("b", alternative, comparison.b);
    setText("delta", signedMoney(comparison.delta));

    const tie = Math.abs(comparison.delta) < 0.000001;
    setText("preference", tie ? "I due scenari sono in pareggio."
      : comparison.delta > 0 ? "Lo scenario B ha un risultato superiore."
      : "Lo scenario A ha un risultato superiore.");

    const { breakEven, maxVacancy } = comparison;
    setText("limit", maxVacancy === null ? "—" : `${maxVacancy} giorni`);
    setText("limit-note", breakEven === null
      ? "La soglia massima si calcola quando il margine per giorno occupato di B è positivo."
      : maxVacancy === null
        ? "Con questi parametri B resta sotto A anche con zero giorni di sfitto."
        : breakEven >= days
          ? "B è almeno in pareggio con A per tutto l’orizzonte."
          : `Pareggio teorico a ${decimals.format(breakEven)} giorni. La soglia intera include eventuali pareggi.`);
    renderSensitivity(days, alternative, comparison);
  }

  form.addEventListener("input", update);
  form.addEventListener("submit", event => { event.preventDefault(); update(); });
  form.addEventListener("reset", () => requestAnimationFrame(update));
  update();
}
