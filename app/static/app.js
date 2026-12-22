const form = document.querySelector("#order-form");
const message = document.querySelector("#message");

async function request(path, options) {
  const response = await fetch(path, options);
  if (!response.ok) throw new Error(`Request failed (${response.status})`);
  return response.json();
}

async function showOrders() {
  const orders = await request("/orders");
  const rows = orders.map((order) => {
    const row = document.createElement("tr");
    const created = new Date(order.created_at).toLocaleString();
    for (const value of [order.item, order.quantity, created]) {
      row.insertCell().textContent = value;
    }
    return row;
  });
  document.querySelector("#orders").replaceChildren(...rows);
  message.textContent = orders.length ? "" : "No orders yet.";
}

async function showVersion() {
  const { commit, environment } = await request("/version");
  document.querySelector("#version").textContent = `${environment} · ${commit.slice(0, 7)}`;
}

function showError(error) {
  message.textContent = error.message;
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const data = new FormData(form);
  try {
    await request("/orders", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ item: data.get("item"), quantity: Number(data.get("quantity")) }),
    });
    form.reset();
    await showOrders();
  } catch (error) {
    showError(error);
  }
});

showVersion().catch(showError);
showOrders().catch(showError);
