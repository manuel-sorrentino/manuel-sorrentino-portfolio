const lossesElement = document.querySelector("#losses");
const losses = lossesElement.dataset.values.split(",").map(Number);
const confidence = document.querySelector("#confidence");
const result = document.querySelector("#result");
const euros = new Intl.NumberFormat("it-IT", {
  style: "currency",
  currency: "EUR",
  maximumFractionDigits: 0,
});

function updateResult() {
  const rank = Math.ceil(Number(confidence.value) * losses.length / 100);
  const threshold = losses[rank - 1];
  const exceptions = losses.filter(loss => loss > threshold).length;
  const cases = exceptions === 1 ? "caso" : "casi";
  result.value = `VaR a un giorno: ${euros.format(threshold)}. Perdita strettamente superiore alla soglia in ${exceptions} ${cases} su ${losses.length}.`;
}

confidence.addEventListener("change", updateResult);
updateResult();
