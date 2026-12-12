const list = document.getElementById("list");
const form = document.getElementById("add-form");
const title = document.getElementById("title");
const status = document.getElementById("status");

async function loadTodos() {
  status.textContent = "";
  try {
    const res = await fetch("/api/todos");
    if (!res.ok) throw new Error("HTTP " + res.status);
    const todos = await res.json();
    list.innerHTML = "";
    todos.forEach((t) => {
      const li = document.createElement("li");
      li.textContent = t.title;
      list.appendChild(li);
    });
  } catch (e) {
    status.textContent = "加载失败：" + e.message + "（请确认后端与数据库已就绪）";
  }
}

form.addEventListener("submit", async (ev) => {
  ev.preventDefault();
  const value = title.value.trim();
  if (!value) return;
  try {
    const res = await fetch("/api/todos", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ title: value }),
    });
    if (!res.ok) throw new Error("HTTP " + res.status);
    title.value = "";
    await loadTodos();
  } catch (e) {
    status.textContent = "添加失败：" + e.message;
  }
});

loadTodos();
