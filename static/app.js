const taskForm = document.getElementById("task-form");
const taskTitleInput = document.getElementById("task-title");
const taskPrioritySelect = document.getElementById("task-priority");
const taskList = document.getElementById("task-list");
const emptyState = document.getElementById("empty-state");
const taskCounter = document.getElementById("task-counter");
const errorBanner = document.getElementById("error-banner");
const filterButtons = document.querySelectorAll(".filter-btn");

let currentFilter = "all";

function showError(message) {
  errorBanner.textContent = message;
  errorBanner.hidden = false;
}

function clearError() {
  errorBanner.textContent = "";
  errorBanner.hidden = true;
}

async function apiRequest(url, options = {}) {
  const response = await fetch(url, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const data = await response.json();
  if (!response.ok) {
    throw new Error(data.error || "Request failed.");
  }
  return data;
}

function renderTasks(tasks, activeCount) {
  taskList.innerHTML = "";
  taskCounter.textContent = `${activeCount} active`;
  emptyState.hidden = tasks.length > 0;

  for (const task of tasks) {
    const item = document.createElement("li");
    item.className = `task-item${task.completed ? " completed" : ""}`;

    const left = document.createElement("label");
    left.className = "task-left";

    const checkbox = document.createElement("input");
    checkbox.type = "checkbox";
    checkbox.className = "task-checkbox";
    checkbox.checked = task.completed;
    checkbox.addEventListener("change", () => toggleTask(task.id, checkbox.checked));

    const title = document.createElement("span");
    title.className = "task-title";
    title.textContent = task.title;

    left.append(checkbox, title);

    const actions = document.createElement("div");
    actions.className = "task-actions";

    const badge = document.createElement("span");
    badge.className = `badge badge-${task.priority}`;
    badge.textContent = task.priority;

    const deleteBtn = document.createElement("button");
    deleteBtn.type = "button";
    deleteBtn.className = "delete-btn";
    deleteBtn.textContent = "Delete";
    deleteBtn.addEventListener("click", () => deleteTask(task.id));

    actions.append(badge, deleteBtn);
    item.append(left, actions);
    taskList.appendChild(item);
  }
}

async function loadTasks() {
  try {
    clearError();
    const [filteredData, allData] = await Promise.all([
      apiRequest(`/api/tasks?status=${encodeURIComponent(currentFilter)}`),
      apiRequest("/api/tasks?status=all"),
    ]);
    const activeCount = allData.tasks.filter((task) => !task.completed).length;
    renderTasks(filteredData.tasks, activeCount);
  } catch (error) {
    showError(error.message);
  }
}

async function toggleTask(taskId, completed) {
  try {
    clearError();
    await apiRequest(`/api/tasks/${taskId}`, {
      method: "PATCH",
      body: JSON.stringify({ completed }),
    });
    await loadTasks();
  } catch (error) {
    showError(error.message);
  }
}

async function deleteTask(taskId) {
  try {
    clearError();
    await apiRequest(`/api/tasks/${taskId}`, {
      method: "DELETE",
    });
    await loadTasks();
  } catch (error) {
    showError(error.message);
  }
}

taskForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const title = taskTitleInput.value.trim();
  if (!title) {
    showError("Please enter a task title.");
    return;
  }

  try {
    clearError();
    await apiRequest("/api/tasks", {
      method: "POST",
      body: JSON.stringify({
        title,
        priority: taskPrioritySelect.value,
      }),
    });
    taskTitleInput.value = "";
    taskTitleInput.focus();
    await loadTasks();
  } catch (error) {
    showError(error.message);
  }
});

for (const button of filterButtons) {
  button.addEventListener("click", async () => {
    currentFilter = button.dataset.filter;
    for (const btn of filterButtons) {
      btn.classList.toggle("active", btn === button);
    }
    await loadTasks();
  });
}

loadTasks();
