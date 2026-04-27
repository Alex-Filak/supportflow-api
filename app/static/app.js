const tokenKey = "supportflow_token";

const elements = {
  authStatus: document.querySelector("#authStatus"),
  currentUserInfo: document.querySelector("#currentUserInfo"),
  authMessage: document.querySelector("#authMessage"),
  globalOutput: document.querySelector("#globalOutput"),
  profileOutput: document.querySelector("#profileOutput"),
  ticketsBody: document.querySelector("#ticketsBody"),
  categoriesBody: document.querySelector("#categoriesBody"),
  skillsBody: document.querySelector("#skillsBody"),
  commentsBody: document.querySelector("#commentsBody")
};

function getToken() {
  return localStorage.getItem(tokenKey);
}

function setToken(token) {
  localStorage.setItem(tokenKey, token);
  updateAuthStatus();
}

function clearToken() {
  localStorage.removeItem(tokenKey);
  updateAuthStatus();
}

function renderJson(element, data) {
  element.textContent = JSON.stringify(data ?? {}, null, 2);
}

function showMessage(type, text, element = elements.authMessage) {
  element.className = `message ${type}`;
  element.textContent = text;
}

function readNumber(id) {
  const value = document.querySelector(id).value;
  return value === "" ? null : Number(value);
}

function cleanObject(data) {
  return Object.fromEntries(
    Object.entries(data).filter(([, value]) => value !== "" && value !== null && value !== undefined)
  );
}

function formatError(status, data) {
  const detail = data && data.detail ? data.detail : data;
  if (Array.isArray(detail)) {
    return detail.map((item) => item.msg || JSON.stringify(item)).join("; ");
  }
  if (typeof detail === "string") {
    return detail;
  }
  return JSON.stringify(detail || { error: "Request failed" });
}

async function apiRequest(method, path, body = null, options = {}) {
  const headers = { ...(options.headers || {}) };
  const request = { method, headers };

  if (getToken() && !options.skipAuth) {
    headers.Authorization = `Bearer ${getToken()}`;
  }
  if (body instanceof URLSearchParams) {
    headers["Content-Type"] = "application/x-www-form-urlencoded";
    request.body = body;
  } else if (body !== null && body !== undefined) {
    headers["Content-Type"] = "application/json";
    request.body = JSON.stringify(body);
  }

  const response = await fetch(path, request);
  const text = await response.text();
  let data = null;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    data = text;
  }
  if (!response.ok) {
    const error = new Error(formatError(response.status, data));
    error.status = response.status;
    error.data = data;
    throw error;
  }
  renderJson(elements.globalOutput, data);
  return data;
}

function updateAuthStatus(user = null) {
  const hasToken = Boolean(getToken());
  elements.authStatus.textContent = hasToken ? "Token stored" : "No token";
  elements.authStatus.className = hasToken ? "status-pill status-on" : "status-pill status-off";
  if (user) {
    elements.currentUserInfo.textContent = `${user.email} · ${user.role}`;
    renderJson(elements.profileOutput, user);
    document.querySelector("#telegramChatId").value = user.telegram_chat_id || "";
  } else if (!hasToken) {
    elements.currentUserInfo.textContent = "Not logged in";
    renderJson(elements.profileOutput, {});
  }
}

async function runAction(messageElement, successText, callback) {
  try {
    const data = await callback();
    showMessage("success", successText, messageElement);
    return data;
  } catch (error) {
    renderJson(elements.globalOutput, error.data || { error: error.message });
    showMessage("error", `HTTP ${error.status || "error"}: ${error.message}`, messageElement);
    return null;
  }
}

async function login(email, password) {
  const form = new URLSearchParams();
  form.append("username", email);
  form.append("password", password);

  const data = await apiRequest("POST", "/auth/login", form, { skipAuth: true });
  setToken(data.access_token);
  return loadCurrentUser();
}

async function loadCurrentUser() {
  const user = await apiRequest("GET", "/users/me");
  updateAuthStatus(user);
  return user;
}

function renderRows(tbody, rows, columns) {
  if (!rows.length) {
    tbody.innerHTML = `<tr><td colspan="${columns.length}" class="empty">No data loaded.</td></tr>`;
    return;
  }
  tbody.innerHTML = rows
    .map((row) => `<tr>${columns.map((column) => `<td>${column(row) ?? ""}</td>`).join("")}</tr>`)
    .join("");
}

function ticketActions(ticket) {
  return `
    <div class="action-row">
      <button class="secondary" data-ticket-action="view" data-ticket-id="${ticket.id}">View details</button>
      <button data-ticket-action="assign" data-ticket-id="${ticket.id}">Auto Assign</button>
      <button class="secondary" data-ticket-action="progress" data-ticket-id="${ticket.id}">Mark In Progress</button>
      <button class="secondary" data-ticket-action="resolved" data-ticket-id="${ticket.id}">Mark Resolved</button>
      <button class="danger" data-ticket-action="delete" data-ticket-id="${ticket.id}">Delete</button>
    </div>
  `;
}

async function loadTickets() {
  const params = new URLSearchParams();
  const filters = {
    status: document.querySelector("#filterStatus").value,
    priority: document.querySelector("#filterPriority").value,
    category_id: document.querySelector("#filterCategory").value,
    assigned_agent_id: document.querySelector("#filterAgent").value
  };
  Object.entries(filters).forEach(([key, value]) => {
    if (value) {
      params.append(key, value);
    }
  });
  const path = params.toString() ? `/tickets?${params}` : "/tickets";
  const tickets = await apiRequest("GET", path);
  renderRows(elements.ticketsBody, tickets, [
    (ticket) => ticket.id,
    (ticket) => ticket.title,
    (ticket) => ticket.priority,
    (ticket) => ticket.complexity,
    (ticket) => ticket.status,
    (ticket) => ticket.category_id,
    (ticket) => ticket.client_id,
    (ticket) => ticket.assigned_agent_id,
    (ticket) => ticket.created_at,
    ticketActions
  ]);
  return tickets;
}

async function handleTicketAction(event) {
  const button = event.target.closest("[data-ticket-action]");
  if (!button) {
    return;
  }
  const ticketId = button.dataset.ticketId;
  const action = button.dataset.ticketAction;
  const message = document.querySelector("#ticketMessage");
  await runAction(message, "Ticket action completed.", async () => {
    if (action === "view") {
      return apiRequest("GET", `/tickets/${ticketId}`);
    }
    if (action === "assign") {
      const data = await apiRequest("POST", `/tickets/${ticketId}/auto-assign`);
      renderJson(document.querySelector("#assignmentOutput"), data);
      document.querySelector("#assignTicketId").value = ticketId;
      await loadTickets();
      return data;
    }
    if (action === "progress") {
      const data = await apiRequest("PATCH", `/tickets/${ticketId}`, { status: "in_progress" });
      await loadTickets();
      return data;
    }
    if (action === "resolved") {
      const data = await apiRequest("PATCH", `/tickets/${ticketId}`, { status: "resolved" });
      await loadTickets();
      return data;
    }
    const data = await apiRequest("DELETE", `/tickets/${ticketId}`);
    await loadTickets();
    return data;
  });
}

async function loadCategories() {
  const categories = await apiRequest("GET", "/categories");
  renderRows(elements.categoriesBody, categories, [
    (category) => category.id,
    (category) => category.name,
    (category) => category.description
  ]);
  return categories;
}

async function loadSkills() {
  const agentId = document.querySelector("#skillAgentId").value;
  const skills = await apiRequest("GET", `/agents/${agentId}/skills`);
  renderRows(elements.skillsBody, skills, [
    (skill) => skill.id,
    (skill) => skill.agent_id,
    (skill) => skill.category_id,
    (skill) => skill.skill_level
  ]);
  return skills;
}

async function loadComments() {
  const ticketId = document.querySelector("#commentTicketId").value;
  const comments = await apiRequest("GET", `/tickets/${ticketId}/comments`);
  renderRows(elements.commentsBody, comments, [
    (comment) => comment.id,
    (comment) => comment.author_id,
    (comment) => comment.text,
    (comment) => comment.created_at
  ]);
  return comments;
}

document.querySelector("#loginBtn").addEventListener("click", () => {
  runAction(elements.authMessage, "Logged in.", () =>
    login(document.querySelector("#loginEmail").value, document.querySelector("#loginPassword").value)
  );
});

document.querySelectorAll("[data-demo-email]").forEach((button) => {
  button.addEventListener("click", () => {
    document.querySelector("#loginEmail").value = button.dataset.demoEmail;
    document.querySelector("#loginPassword").value = button.dataset.demoPassword;
    runAction(elements.authMessage, `Logged in as ${button.dataset.demoEmail}.`, () =>
      login(button.dataset.demoEmail, button.dataset.demoPassword)
    );
  });
});

document.querySelector("#logoutBtn").addEventListener("click", () => {
  clearToken();
  renderJson(elements.globalOutput, {});
  showMessage("info", "Logged out.", elements.authMessage);
});

document.querySelector("#loadMeBtn").addEventListener("click", () => {
  runAction(elements.authMessage, "Current user loaded.", loadCurrentUser);
});

document.querySelector("#healthBtn").addEventListener("click", () => {
  runAction(document.querySelector("#healthMessage"), "API health check succeeded.", async () => {
    const data = await apiRequest("GET", "/health", null, { skipAuth: true });
    renderJson(document.querySelector("#healthOutput"), data);
    return data;
  });
});

document.querySelector("#createTicketBtn").addEventListener("click", () => {
  runAction(document.querySelector("#ticketMessage"), "Ticket created.", async () => {
    const data = await apiRequest("POST", "/tickets", {
      title: document.querySelector("#ticketTitle").value,
      description: document.querySelector("#ticketDescription").value,
      category_id: readNumber("#ticketCategory"),
      priority: document.querySelector("#ticketPriority").value,
      complexity: readNumber("#ticketComplexity")
    });
    await loadTickets();
    return data;
  });
});

document.querySelector("#loadTicketsBtn").addEventListener("click", () => {
  runAction(document.querySelector("#ticketMessage"), "Tickets loaded.", loadTickets);
});

document.querySelector("#clearTicketFiltersBtn").addEventListener("click", () => {
  ["#filterStatus", "#filterPriority", "#filterCategory", "#filterAgent"].forEach((selector) => {
    document.querySelector(selector).value = "";
  });
});

elements.ticketsBody.addEventListener("click", handleTicketAction);

document.querySelector("#loadCategoriesBtn").addEventListener("click", () => {
  runAction(document.querySelector("#categoryMessage"), "Categories loaded.", loadCategories);
});

document.querySelector("#createCategoryBtn").addEventListener("click", () => {
  runAction(document.querySelector("#categoryMessage"), "Category created.", async () => {
    const data = await apiRequest("POST", "/categories", {
      name: document.querySelector("#categoryName").value,
      description: document.querySelector("#categoryDescription").value
    });
    await loadCategories();
    return data;
  });
});

document.querySelector("#updateCategoryBtn").addEventListener("click", () => {
  runAction(document.querySelector("#categoryMessage"), "Category updated.", async () => {
    const categoryId = document.querySelector("#updateCategoryId").value;
    const data = await apiRequest("PATCH", `/categories/${categoryId}`, cleanObject({
      name: document.querySelector("#updateCategoryName").value,
      description: document.querySelector("#updateCategoryDescription").value
    }));
    await loadCategories();
    return data;
  });
});

document.querySelector("#deleteCategoryBtn").addEventListener("click", () => {
  runAction(document.querySelector("#categoryMessage"), "Category deleted.", async () => {
    const categoryId = document.querySelector("#deleteCategoryId").value;
    const data = await apiRequest("DELETE", `/categories/${categoryId}`);
    await loadCategories();
    return data;
  });
});

document.querySelector("#createSkillBtn").addEventListener("click", () => {
  runAction(document.querySelector("#skillMessage"), "Skill created.", async () => {
    const agentId = document.querySelector("#skillAgentId").value;
    const data = await apiRequest("POST", `/agents/${agentId}/skills`, {
      category_id: readNumber("#skillCategoryId"),
      skill_level: readNumber("#skillLevel")
    });
    await loadSkills();
    return data;
  });
});

document.querySelector("#loadSkillsBtn").addEventListener("click", () => {
  runAction(document.querySelector("#skillMessage"), "Skills loaded.", loadSkills);
});

document.querySelector("#updateSkillBtn").addEventListener("click", () => {
  runAction(document.querySelector("#skillMessage"), "Skill updated.", async () => {
    const skillId = document.querySelector("#updateSkillId").value;
    const data = await apiRequest("PATCH", `/skills/${skillId}`, {
      skill_level: readNumber("#updateSkillLevel")
    });
    await loadSkills();
    return data;
  });
});

document.querySelector("#deleteSkillBtn").addEventListener("click", () => {
  runAction(document.querySelector("#skillMessage"), "Skill deleted.", async () => {
    const skillId = document.querySelector("#deleteSkillId").value;
    const data = await apiRequest("DELETE", `/skills/${skillId}`);
    await loadSkills();
    return data;
  });
});

document.querySelector("#addCommentBtn").addEventListener("click", () => {
  runAction(document.querySelector("#commentMessage"), "Comment added.", async () => {
    const ticketId = document.querySelector("#commentTicketId").value;
    const data = await apiRequest("POST", `/tickets/${ticketId}/comments`, {
      text: document.querySelector("#commentText").value
    });
    await loadComments();
    return data;
  });
});

document.querySelector("#loadCommentsBtn").addEventListener("click", () => {
  runAction(document.querySelector("#commentMessage"), "Comments loaded.", loadComments);
});

document.querySelector("#deleteCommentBtn").addEventListener("click", () => {
  runAction(document.querySelector("#commentMessage"), "Comment deleted.", async () => {
    const commentId = document.querySelector("#deleteCommentId").value;
    const data = await apiRequest("DELETE", `/comments/${commentId}`);
    await loadComments();
    return data;
  });
});

document.querySelector("#autoAssignBtn").addEventListener("click", () => {
  runAction(document.querySelector("#assignmentMessage"), "Ticket auto-assigned.", async () => {
    const ticketId = document.querySelector("#assignTicketId").value;
    const data = await apiRequest("POST", `/tickets/${ticketId}/auto-assign`);
    renderJson(document.querySelector("#assignmentOutput"), data);
    await loadTickets();
    return data;
  });
});

document.querySelector("#updateTelegramBtn").addEventListener("click", () => {
  runAction(document.querySelector("#telegramMessage"), "Telegram chat ID updated.", async () => {
    const data = await apiRequest("PATCH", "/users/me", {
      telegram_chat_id: document.querySelector("#telegramChatId").value || null
    });
    updateAuthStatus(data);
    return data;
  });
});

updateAuthStatus();
if (getToken()) {
  loadCurrentUser().catch(() => {
    showMessage("error", "Stored token is invalid or expired.", elements.authMessage);
  });
}
