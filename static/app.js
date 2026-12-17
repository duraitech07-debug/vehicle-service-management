const NEXT_STATUS = {
  "Pending": "In Progress",
  "In Progress": "Completed",
  "Completed": "Delivered",
};

let currentStatusFilter = "All";
let cachedVehicles = [];
let cachedServices = [];

function escapeHtml(value) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function showToast(message, isError = false) {
  const toast = document.getElementById("toast");
  toast.textContent = message;
  toast.className = isError ? "toast error" : "toast";
  setTimeout(() => {
    toast.classList.add("hidden");
  }, 3200);
}

async function apiRequest(url, options = {}) {
  const config = {
    headers: { "Content-Type": "application/json" },
    ...options,
  };
  const response = await fetch(url, config);
  const data = await response.json();
  if (!response.ok) {
    throw new Error(data.error || "Request failed");
  }
  return data;
}

function statusBadgeClass(status) {
  const map = {
    "Pending": "badge-pending",
    "In Progress": "badge-progress",
    "Completed": "badge-completed",
    "Delivered": "badge-delivered",
    "Overdue": "badge-overdue",
    "Due Soon": "badge-soon",
    "Scheduled": "badge-scheduled",
  };
  return map[status] || "badge-scheduled";
}

async function loadDashboard() {
  const data = await apiRequest("/api/dashboard");
  document.getElementById("stat-customers").textContent = data.total_customers;
  document.getElementById("stat-vehicles").textContent = data.total_vehicles;
  document.getElementById("stat-active").textContent = data.active_services;
  document.getElementById("stat-due").textContent = data.due_maintenance;
  document.getElementById("stat-revenue").textContent = `₹${Number(data.total_revenue).toLocaleString("en-IN")}`;

  const breakdown = data.status_breakdown || {};
  const totalJobs = Object.values(breakdown).reduce((sum, n) => sum + n, 0) || 1;
  const container = document.getElementById("status-breakdown");
  container.innerHTML = Object.entries(breakdown)
    .map(([status, count]) => {
      const pct = Math.round((count / totalJobs) * 100);
      return `
        <div class="pipeline-item">
          <div class="pipeline-item-top">
            <strong>${escapeHtml(status)}</strong>
            <span>${count} (${pct}%)</span>
          </div>
          <div class="progress-track">
            <div class="progress-fill" style="width: ${pct}%"></div>
          </div>
        </div>
      `;
    })
    .join("");
}

async function loadCustomersAndVehicles() {
  const [customers, vehicles] = await Promise.all([
    apiRequest("/api/customers"),
    apiRequest("/api/vehicles"),
  ]);
  cachedVehicles = vehicles;

  const customerOptions = customers
    .map((c) => `<option value="${c.id}">${escapeHtml(c.full_name)} (${escapeHtml(c.phone)})</option>`)
    .join("");
  document.getElementById("veh-customer").innerHTML = customerOptions || '<option value="">Add a customer first</option>';

  const vehicleOptions = vehicles
    .map((v) => `<option value="${v.id}">${escapeHtml(v.registration_number)} - ${escapeHtml(v.make)} ${escapeHtml(v.model)} (${escapeHtml(v.customer_name)})</option>`)
    .join("");
  document.getElementById("svc-vehicle").innerHTML = vehicleOptions || '<option value="">Register a vehicle first</option>';
  document.getElementById("maint-vehicle").innerHTML = vehicleOptions || '<option value="">Register a vehicle first</option>';

  const tbody = document.getElementById("vehicles-tbody");
  if (vehicles.length === 0) {
    tbody.innerHTML = '<tr><td colspan="5" class="muted">No vehicles registered yet.</td></tr>';
    return;
  }

  tbody.innerHTML = vehicles
    .map((v) => `
      <tr>
        <td><strong>${escapeHtml(v.registration_number)}</strong></td>
        <td>${escapeHtml(v.make)} ${escapeHtml(v.model)} ${v.year ? `(${v.year})` : ""}<br><span class="muted">${escapeHtml(v.vehicle_type)}</span></td>
        <td>${escapeHtml(v.customer_name)}<br><span class="muted">${escapeHtml(v.customer_phone)}</span></td>
        <td>
          <div class="actions-cell">
            <input type="number" id="km-${v.id}" value="${v.odometer_km}" min="0" style="width: 95px; padding: 4px 6px;">
            <button class="btn" onclick="updateOdometer(${v.id})">Save</button>
          </div>
        </td>
        <td>
          <button class="btn" onclick="openVehicleHistory(${v.id})">View History</button>
        </td>
      </tr>
    `)
    .join("");
}

async function loadServices() {
  const q = document.getElementById("service-search").value.trim();
  const params = new URLSearchParams();
  if (currentStatusFilter !== "All") params.set("status", currentStatusFilter);
  if (q) params.set("q", q);

  const services = await apiRequest(`/api/services?${params.toString()}`);
  cachedServices = services;
  const tbody = document.getElementById("services-tbody");

  if (services.length === 0) {
    tbody.innerHTML = '<tr><td colspan="7" class="muted">No matching service records found.</td></tr>';
    return;
  }

  tbody.innerHTML = services
    .map((s) => {
      const nextStatus = NEXT_STATUS[s.status];
      const nextBtn = nextStatus
        ? `<button class="btn btn-primary" onclick="advanceService(${s.id}, '${nextStatus}')">Mark ${escapeHtml(nextStatus)}</button>`
        : "";
      return `
        <tr>
          <td><strong>${escapeHtml(s.job_code)}</strong><br><span class="muted">${escapeHtml(s.intake_date)}</span></td>
          <td>
            <strong>${escapeHtml(s.registration_number)}</strong> (${escapeHtml(s.make)} ${escapeHtml(s.model)})<br>
            <span class="muted">${escapeHtml(s.customer_name)} &middot; ${escapeHtml(s.customer_phone)}</span>
          </td>
          <td><strong>${escapeHtml(s.service_type)}</strong><br><span class="muted">${escapeHtml(s.issue_description)}</span></td>
          <td>${escapeHtml(s.mechanic_name || "Unassigned")}</td>
          <td>Est: ₹${s.estimated_cost}<br><strong>Final: ₹${s.final_cost}</strong></td>
          <td><span class="badge ${statusBadgeClass(s.status)}">${escapeHtml(s.status)}</span></td>
          <td>
            <div class="actions-cell">
              ${nextBtn}
              <button class="btn" onclick="openEditService(${s.id})">Edit</button>
              <button class="btn" onclick="openReceipt(${s.id})">Receipt</button>
              <button class="btn btn-danger" onclick="deleteService(${s.id})">Delete</button>
            </div>
          </td>
        </tr>
      `;
    })
    .join("");
}

async function loadMaintenance() {
  const items = await apiRequest("/api/maintenance");
  const tbody = document.getElementById("maintenance-tbody");
  if (items.length === 0) {
    tbody.innerHTML = '<tr><td colspan="5" class="muted">No maintenance schedules added yet.</td></tr>';
    return;
  }

  tbody.innerHTML = items
    .map((m) => `
      <tr>
        <td><strong>${escapeHtml(m.registration_number)}</strong><br><span class="muted">${escapeHtml(m.make)} ${escapeHtml(m.model)} (${m.odometer_km} km)</span></td>
        <td><strong>${escapeHtml(m.task_name)}</strong><br><span class="muted">${escapeHtml(m.notes)}</span></td>
        <td>${escapeHtml(m.due_date)}<br><span class="muted">Target: ${m.due_km} km</span></td>
        <td><span class="badge ${statusBadgeClass(m.effective_status)}">${escapeHtml(m.effective_status)}</span></td>
        <td>
          <div class="actions-cell">
            ${m.effective_status !== "Completed" ? `<button class="btn btn-primary" onclick="markMaintenanceDone(${m.id})">Mark Done</button>` : `<span class="muted">Done ${escapeHtml(m.last_done_date)}</span>`}
            <button class="btn btn-danger" onclick="deleteMaintenance(${m.id})">Delete</button>
          </div>
        </td>
      </tr>
    `)
    .join("");
}

async function refreshAll() {
  await Promise.all([
    loadDashboard(),
    loadCustomersAndVehicles(),
    loadServices(),
    loadMaintenance(),
  ]);
}

async function advanceService(id, nextStatus) {
  try {
    const record = cachedServices.find((s) => s.id === id);
    const payload = { status: nextStatus };
    if (nextStatus === "Completed" && record && Number(record.final_cost) === 0) {
      payload.final_cost = record.estimated_cost;
    }
    await apiRequest(`/api/services/${id}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
    showToast(`Job moved to ${nextStatus}`);
    await refreshAll();
  } catch (err) {
    showToast(err.message, true);
  }
}

async function deleteService(id) {
  if (!confirm("Delete this service record?")) return;
  try {
    await apiRequest(`/api/services/${id}`, { method: "DELETE" });
    showToast("Service record deleted");
    await refreshAll();
  } catch (err) {
    showToast(err.message, true);
  }
}

async function updateOdometer(vehicleId) {
  const input = document.getElementById(`km-${vehicleId}`);
  try {
    await apiRequest(`/api/vehicles/${vehicleId}`, {
      method: "PATCH",
      body: JSON.stringify({ odometer_km: Number(input.value) }),
    });
    showToast("Odometer updated");
    await refreshAll();
  } catch (err) {
    showToast(err.message, true);
  }
}

async function markMaintenanceDone(id) {
  try {
    await apiRequest(`/api/maintenance/${id}`, {
      method: "PATCH",
      body: JSON.stringify({ status: "Completed" }),
    });
    showToast("Maintenance marked as completed");
    await refreshAll();
  } catch (err) {
    showToast(err.message, true);
  }
}

async function deleteMaintenance(id) {
  try {
    await apiRequest(`/api/maintenance/${id}`, { method: "DELETE" });
    showToast("Maintenance item removed");
    await refreshAll();
  } catch (err) {
    showToast(err.message, true);
  }
}

function showModal(title, html) {
  document.getElementById("modal-title").textContent = title;
  document.getElementById("modal-body").innerHTML = html;
  document.getElementById("service-modal").classList.remove("hidden");
}

function closeModal() {
  document.getElementById("service-modal").classList.add("hidden");
}

function openEditService(id) {
  const s = cachedServices.find((item) => item.id === id);
  if (!s) return;

  showModal(
    `Edit ${s.job_code}`,
    `
      <form id="edit-service-form" class="stack-form">
        <div class="form-group">
          <label>Status</label>
          <select id="edit-status">
            ${["Pending", "In Progress", "Completed", "Delivered"]
              .map((st) => `<option value="${st}" ${s.status === st ? "selected" : ""}>${st}</option>`)
              .join("")}
          </select>
        </div>
        <div class="form-group">
          <label>Mechanic Name</label>
          <input type="text" id="edit-mechanic" value="${escapeHtml(s.mechanic_name)}">
        </div>
        <div class="inline-two">
          <div class="form-group">
            <label>Estimated Cost (₹)</label>
            <input type="number" id="edit-est" min="0" value="${s.estimated_cost}">
          </div>
          <div class="form-group">
            <label>Final Cost (₹)</label>
            <input type="number" id="edit-final" min="0" value="${s.final_cost}">
          </div>
        </div>
        <div class="form-group">
          <label>Service Notes</label>
          <textarea id="edit-notes" rows="3">${escapeHtml(s.notes)}</textarea>
        </div>
        <button type="submit" class="btn btn-primary">Save Changes</button>
      </form>
    `
  );

  document.getElementById("edit-service-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      await apiRequest(`/api/services/${id}`, {
        method: "PATCH",
        body: JSON.stringify({
          status: document.getElementById("edit-status").value,
          mechanic_name: document.getElementById("edit-mechanic").value,
          estimated_cost: Number(document.getElementById("edit-est").value),
          final_cost: Number(document.getElementById("edit-final").value),
          notes: document.getElementById("edit-notes").value,
        }),
      });
      closeModal();
      showToast("Service record updated");
      await refreshAll();
    } catch (err) {
      showToast(err.message, true);
    }
  });
}

function openReceipt(id) {
  const s = cachedServices.find((item) => item.id === id);
  if (!s) return;

  showModal(
    `Service Receipt - ${s.job_code}`,
    `
      <div class="receipt-box">
        <div class="receipt-row"><span>Customer:</span><strong>${escapeHtml(s.customer_name)}</strong></div>
        <div class="receipt-row"><span>Phone:</span><span>${escapeHtml(s.customer_phone)}</span></div>
        <div class="receipt-row"><span>Vehicle:</span><strong>${escapeHtml(s.registration_number)} (${escapeHtml(s.make)} ${escapeHtml(s.model)})</strong></div>
        <div class="receipt-row"><span>Service Type:</span><span>${escapeHtml(s.service_type)}</span></div>
        <div class="receipt-row"><span>Intake Date:</span><span>${escapeHtml(s.intake_date)}</span></div>
        <div class="receipt-row"><span>Completed Date:</span><span>${escapeHtml(s.completed_date || "In Progress")}</span></div>
        <div class="receipt-row"><span>Status:</span><strong>${escapeHtml(s.status)}</strong></div>
        <hr>
        <p><strong>Issue:</strong> ${escapeHtml(s.issue_description)}</p>
        <p><strong>Notes:</strong> ${escapeHtml(s.notes || "None")}</p>
        <hr>
        <div class="receipt-row"><span>Estimated Cost:</span><span>₹${s.estimated_cost}</span></div>
        <div class="receipt-row"><strong>Final Amount:</strong><strong>₹${s.final_cost}</strong></div>
      </div>
      <div style="margin-top: 12px;" class="no-print">
        <button class="btn btn-primary" onclick="window.print()">Print Receipt</button>
      </div>
    `
  );
}

async function openVehicleHistory(vehicleId) {
  const vehicle = cachedVehicles.find((v) => v.id === vehicleId);
  const [services, maint] = await Promise.all([
    apiRequest(`/api/services?vehicle_id=${vehicleId}`),
    apiRequest(`/api/maintenance?vehicle_id=${vehicleId}`),
  ]);

  const serviceList = services.length
    ? services.map((s) => `<li><strong>${escapeHtml(s.job_code)}</strong> (${escapeHtml(s.status)}) - ${escapeHtml(s.service_type)} on ${escapeHtml(s.intake_date)} (₹${s.final_cost || s.estimated_cost})</li>`).join("")
    : "<li class='muted'>No service history yet.</li>";

  const maintList = maint.length
    ? maint.map((m) => `<li><strong>${escapeHtml(m.task_name)}</strong> (${escapeHtml(m.effective_status)}) - Due ${escapeHtml(m.due_date)} / ${m.due_km} km</li>`).join("")
    : "<li class='muted'>No maintenance records yet.</li>";

  showModal(
    `Vehicle History - ${vehicle ? vehicle.registration_number : ""}`,
    `
      <h4>Service History</h4>
      <ul>${serviceList}</ul>
      <h4>Maintenance Schedules</h4>
      <ul>${maintList}</ul>
    `
  );
}

document.addEventListener("DOMContentLoaded", () => {
  document.getElementById("close-modal").addEventListener("click", closeModal);
  document.getElementById("maint-date").value = new Date().toISOString().split("T")[0];

  document.querySelectorAll(".tab-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".tab-btn").forEach((b) => b.classList.remove("active"));
      document.querySelectorAll(".tab-content").forEach((tab) => tab.classList.remove("active"));
      btn.classList.add("active");
      document.getElementById(btn.dataset.tab).classList.add("active");
    });
  });

  document.querySelectorAll("#status-filters .pill").forEach((pill) => {
    pill.addEventListener("click", () => {
      document.querySelectorAll("#status-filters .pill").forEach((p) => p.classList.remove("active"));
      pill.classList.add("active");
      currentStatusFilter = pill.dataset.status;
      loadServices();
    });
  });

  document.getElementById("service-search").addEventListener("input", () => {
    loadServices();
  });

  document.getElementById("new-service-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      await apiRequest("/api/services", {
        method: "POST",
        body: JSON.stringify({
          vehicle_id: Number(document.getElementById("svc-vehicle").value),
          service_type: document.getElementById("svc-type").value,
          mechanic_name: document.getElementById("svc-mechanic").value,
          estimated_cost: Number(document.getElementById("svc-est-cost").value || 0),
          issue_description: document.getElementById("svc-issue").value,
          notes: document.getElementById("svc-notes").value,
        }),
      });
      e.target.reset();
      showToast("Service record created");
      await refreshAll();
      document.querySelector('[data-tab="services-tab"]').click();
    } catch (err) {
      showToast(err.message, true);
    }
  });

  document.getElementById("maintenance-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      await apiRequest("/api/maintenance", {
        method: "POST",
        body: JSON.stringify({
          vehicle_id: Number(document.getElementById("maint-vehicle").value),
          task_name: document.getElementById("maint-task").value,
          due_date: document.getElementById("maint-date").value,
          due_km: Number(document.getElementById("maint-km").value || 0),
          notes: document.getElementById("maint-notes").value,
        }),
      });
      e.target.reset();
      showToast("Maintenance schedule added");
      await refreshAll();
    } catch (err) {
      showToast(err.message, true);
    }
  });

  document.getElementById("customer-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      await apiRequest("/api/customers", {
        method: "POST",
        body: JSON.stringify({
          full_name: document.getElementById("cust-name").value,
          phone: document.getElementById("cust-phone").value,
          email: document.getElementById("cust-email").value,
          address: document.getElementById("cust-address").value,
        }),
      });
      e.target.reset();
      showToast("Customer added");
      await refreshAll();
    } catch (err) {
      showToast(err.message, true);
    }
  });

  document.getElementById("vehicle-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      await apiRequest("/api/vehicles", {
        method: "POST",
        body: JSON.stringify({
          customer_id: Number(document.getElementById("veh-customer").value),
          registration_number: document.getElementById("veh-reg").value,
          make: document.getElementById("veh-make").value,
          model: document.getElementById("veh-model").value,
          year: Number(document.getElementById("veh-year").value || 0),
          vehicle_type: document.getElementById("veh-type").value,
          odometer_km: Number(document.getElementById("veh-km").value || 0),
        }),
      });
      e.target.reset();
      showToast("Vehicle registered");
      await refreshAll();
    } catch (err) {
      showToast(err.message, true);
    }
  });

  refreshAll().catch((err) => showToast(err.message, true));
});
