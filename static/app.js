const NEXT_STATUS = {
  "Pending": "In Progress",
  "In Progress": "Completed",
  "Completed": "Delivered",
};

const WARRANTY_PLANS = {
  extended: [
    { title: "Till 7th Year", desc: "Unlimited Km Protection" },
    { title: "100% Genuine", desc: "OEM Spare Parts Covered" },
    { title: "Transferable", desc: "Boosts Vehicle Resale Value" },
  ],
  anytime: [
    { title: "Up to 10 Years", desc: "Flexible 1-Year Renewable Plan" },
    { title: "1,25,000 Km", desc: "Covers Pre-Owned Vehicles Too" },
    { title: "Quick Inspection", desc: "Issued After Multi-Point Check" },
  ],
};

const MAINT_GUIDES = {
  replacement: [
    { name: "Engine Oil & Filter", detail: "Every 10,000 km or 12 months for smooth engine life." },
    { name: "Air Filter Element", detail: "Cleaned at 10,000 km and replaced at 20,000 km." },
    { name: "Spark Plugs", detail: "Inspect gap regularly; replace every 20,000–40,000 km." },
    { name: "Brake Fluid & Pads", detail: "Replace fluid every 2 years; inspect pads each visit." },
    { name: "Engine Coolant", detail: "Prevents overheating; flush at recommended intervals." },
    { name: "Cabin AC Filter", detail: "Keeps airflow clean and improves AC cooling efficiency." },
  ],
  inspection: [
    { name: "25-Point Brake Check", detail: "Pad thickness, rotor wear, and caliper movement." },
    { name: "Battery & Charging", detail: "Load test, terminal cleaning, and alternator output." },
    { name: "Suspension & Steering", detail: "Shock absorbers, tie rods, and wheel alignment." },
    { name: "Tyres & Tread Depth", detail: "Rotation, balancing, and valve pressure check." },
    { name: "Lights & Wipers", detail: "Headlamps, indicators, horn, and wiper blades." },
    { name: "Underbody & Exhaust", detail: "Inspect fluid leaks, mounting bolts, and rust coating." },
  ],
};

const CARE_SLIDES = [
  {
    title: "Interior Enrichment",
    desc: "Deep leather, fabric, and dashboard conditioning to restore cabin freshness and prevent UV cracking.",
    price: 950,
  },
  {
    title: "AC Evaporator Cleaning",
    desc: "Removes dust, mold, and odor buildup inside the cooling coil for fresher cabin airflow.",
    price: 850,
  },
  {
    title: "Paint Protection",
    desc: "High-gloss protective sealant that shields exterior clear coat from sun fade and minor swirls.",
    price: 1800,
  },
  {
    title: "Silencer Coating",
    desc: "Heat-resistant anti-corrosion coating for exhaust and silencer pipes during monsoon driving.",
    price: 650,
  },
  {
    title: "Rodent Repellent",
    desc: "Protective bay treatment for engine wiring harnesses and hoses to prevent rodent damage.",
    price: 750,
  },
];

let careIndex = 0;
let currentStatusFilter = "All";
let cachedVehicles = [];
let cachedServices = [];
let lastEstimate = null;

function escapeHtml(value) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function showToast(message, isError = false) {
  const toast = document.getElementById("toast");
  if (!toast) return;
  toast.textContent = message;
  toast.className = isError ? "toast error" : "toast";
  setTimeout(() => {
    toast.classList.add("hidden");
  }, 3400);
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

function showModal(title, html) {
  document.getElementById("modal-title").textContent = title;
  document.getElementById("modal-body").innerHTML = html;
  document.getElementById("service-modal").classList.remove("hidden");
}

function closeModal() {
  document.getElementById("service-modal").classList.add("hidden");
}

// --- Shared Dashboard Stats (Home & Workshop pages) ---

async function loadDashboardStats() {
  if (!document.getElementById("stat-customers")) return;
  const data = await apiRequest("/api/dashboard");
  document.getElementById("stat-customers").textContent = data.total_customers;
  document.getElementById("stat-vehicles").textContent = data.total_vehicles;
  document.getElementById("stat-active").textContent = data.active_services;
  document.getElementById("stat-due").textContent = data.due_maintenance;
  document.getElementById("stat-revenue").textContent = `₹${Number(data.total_revenue).toLocaleString("en-IN")}`;

  const breakdownEl = document.getElementById("status-breakdown");
  if (breakdownEl) {
    const order = ["Pending", "In Progress", "Completed", "Delivered"];
    const breakdown = data.status_breakdown || {};
    const totalJobs = order.reduce((sum, key) => sum + (breakdown[key] || 0), 0) || 1;
    breakdownEl.innerHTML = order
      .map((status) => {
        const count = breakdown[status] || 0;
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
}

// --- Products Page (/products) ---

function initProductsPage() {
  const warrantyGrid = document.getElementById("warranty-cards");
  if (!warrantyGrid) return;

  function renderWarrantyTab(key) {
    const items = WARRANTY_PLANS[key] || WARRANTY_PLANS.extended;
    warrantyGrid.innerHTML = items
      .map(
        (item) => `
        <div class="medallion">
          <strong>${escapeHtml(item.title)}</strong>
          <span>${escapeHtml(item.desc)}</span>
        </div>
      `
      )
      .join("");
  }

  function renderCareSlide() {
    const slide = CARE_SLIDES[careIndex];
    document.getElementById("care-counter").textContent = `${careIndex + 1} of ${CARE_SLIDES.length}`;
    document.getElementById("care-title").textContent = slide.title;
    document.getElementById("care-desc").textContent = slide.desc;
    document.getElementById("care-price").textContent = `Starts at ₹${slide.price.toLocaleString("en-IN")}`;
  }

  renderWarrantyTab("extended");
  renderCareSlide();

  document.querySelectorAll("[data-warranty]").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll("[data-warranty]").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      renderWarrantyTab(btn.dataset.warranty);
    });
  });

  document.getElementById("care-prev").addEventListener("click", () => {
    careIndex = (careIndex - 1 + CARE_SLIDES.length) % CARE_SLIDES.length;
    renderCareSlide();
  });

  document.getElementById("care-next").addEventListener("click", () => {
    careIndex = (careIndex + 1) % CARE_SLIDES.length;
    renderCareSlide();
  });

  document.getElementById("care-add-btn").addEventListener("click", () => {
    const addon = encodeURIComponent(CARE_SLIDES[careIndex].title);
    window.location.href = `/calculator?addon=${addon}`;
  });
}

// --- Cost Calculator Page (/calculator) ---

function initCalculatorPage() {
  const form = document.getElementById("estimate-form");
  if (!form) return;

  function renderMaintGuide(key) {
    const items = MAINT_GUIDES[key] || MAINT_GUIDES.replacement;
    document.getElementById("maint-guide-grid").innerHTML = items
      .map(
        (item) => `
        <div class="guide-item">
          <strong>${escapeHtml(item.name)}</strong>
          <span>${escapeHtml(item.detail)}</span>
        </div>
      `
      )
      .join("");
  }

  renderMaintGuide("replacement");

  document.querySelectorAll("[data-maint-guide]").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll("[data-maint-guide]").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      renderMaintGuide(btn.dataset.maintGuide);
    });
  });

  // Pre-select addon if redirected from /products
  const params = new URLSearchParams(window.location.search);
  const preAddon = params.get("addon");
  if (preAddon) {
    document.querySelectorAll(".est-addon").forEach((cb) => {
      if (cb.value === preAddon) cb.checked = true;
    });
  }

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const addons = Array.from(document.querySelectorAll(".est-addon:checked")).map((cb) => cb.value);
      const res = await apiRequest("/api/estimate", {
        method: "POST",
        body: JSON.stringify({
          vehicle_type: document.getElementById("est-vehicle-type").value,
          fuel_type: document.getElementById("est-fuel-type").value,
          service_type: document.getElementById("est-service-type").value,
          addons,
        }),
      });
      lastEstimate = { ...res, addons };

      document.getElementById("res-parts").textContent = `₹${res.parts_cost.toLocaleString("en-IN")}`;
      document.getElementById("res-labor").textContent = `₹${res.labor_cost.toLocaleString("en-IN")}`;
      document.getElementById("res-addons").textContent = `₹${res.addon_total.toLocaleString("en-IN")}`;
      document.getElementById("res-total").textContent = `₹${res.total_estimate.toLocaleString("en-IN")}`;
      document.getElementById("res-checklist").textContent = `Includes: ${res.included_items.join(", ")}`;
      document.getElementById("estimate-result").classList.remove("hidden");
    } catch (err) {
      showToast(err.message, true);
    }
  });

  document.getElementById("apply-estimate-btn").addEventListener("click", () => {
    if (!lastEstimate) return;
    const query = new URLSearchParams({
      vehicle_type: lastEstimate.vehicle_type,
      service_type: lastEstimate.service_type,
      estimate: String(lastEstimate.total_estimate),
      addons: (lastEstimate.addons || []).join(","),
    });
    window.location.href = `/book?${query.toString()}`;
  });
}

// --- Book A Service Page (/book) ---

function initBookingPage() {
  const form = document.getElementById("book-service-form");
  if (!form) return;

  const todayStr = new Date().toISOString().split("T")[0];
  document.getElementById("book-date").value = todayStr;

  const params = new URLSearchParams(window.location.search);
  if (params.get("vehicle_type")) {
    document.getElementById("book-vtype").value = params.get("vehicle_type");
  }
  if (params.get("service_type")) {
    document.getElementById("book-service-type").value = params.get("service_type");
  }
  if (params.get("estimate")) {
    document.getElementById("book-est").value = params.get("estimate");
  }
  const addonParam = params.get("addons");
  const preAddons = addonParam ? addonParam.split(",").filter(Boolean) : [];
  if (preAddons.length > 0) {
    document.getElementById("book-issue").value = `Includes: ${preAddons.join(", ")}`;
  }

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const created = await apiRequest("/api/book-service", {
        method: "POST",
        body: JSON.stringify({
          customer_name: document.getElementById("book-name").value,
          phone: document.getElementById("book-phone").value,
          email: document.getElementById("book-email").value,
          city: document.getElementById("book-city").value,
          make: document.getElementById("book-make").value,
          model: document.getElementById("book-model").value,
          registration_number: document.getElementById("book-reg").value,
          vehicle_type: document.getElementById("book-vtype").value,
          service_type: document.getElementById("book-service-type").value,
          preferred_date: document.getElementById("book-date").value,
          odometer_km: Number(document.getElementById("book-km").value || 0),
          estimated_cost: Number(document.getElementById("book-est").value || 0),
          issue_description: document.getElementById("book-issue").value,
          addons: preAddons,
        }),
      });
      form.reset();
      document.getElementById("book-make").value = "Honda";
      document.getElementById("book-date").value = todayStr;

      const banner = document.getElementById("booking-confirmation");
      document.getElementById("booking-confirm-title").textContent = `Booking Confirmed — ${created.job_code}`;
      document.getElementById("booking-confirm-text").textContent =
        `${created.registration_number} (${created.make} ${created.model}) scheduled for ${created.service_type} on ${created.intake_date}.`;
      banner.classList.remove("hidden");
      showToast(`Service booked! Job ID: ${created.job_code}`);
    } catch (err) {
      showToast(err.message, true);
    }
  });
}

// --- Workshop Service Records Page (/workshop) ---

async function loadServicesTable() {
  const tbody = document.getElementById("services-tbody");
  if (!tbody) return;

  const q = document.getElementById("service-search").value.trim();
  const params = new URLSearchParams();
  if (currentStatusFilter !== "All") params.set("status", currentStatusFilter);
  if (q) params.set("q", q);

  const services = await apiRequest(`/api/services?${params.toString()}`);
  cachedServices = services;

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
          <td>${escapeHtml(s.mechanic_name || "Service Advisor")}</td>
          <td>Est: &#8377;${s.estimated_cost}<br><strong>Final: &#8377;${s.final_cost}</strong></td>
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
    await Promise.all([loadDashboardStats(), loadServicesTable()]);
  } catch (err) {
    showToast(err.message, true);
  }
}

async function deleteService(id) {
  if (!confirm("Delete this service record?")) return;
  try {
    await apiRequest(`/api/services/${id}`, { method: "DELETE" });
    showToast("Service record deleted");
    await Promise.all([loadDashboardStats(), loadServicesTable()]);
  } catch (err) {
    showToast(err.message, true);
  }
}

function openEditService(id) {
  const s = cachedServices.find((item) => item.id === id);
  if (!s) return;

  showModal(
    `Edit ${s.job_code}`,
    `
      <form id="edit-service-form" class="stack-form">
        <div class="line-field">
          <label>Status</label>
          <select id="edit-status">
            ${["Pending", "In Progress", "Completed", "Delivered"]
              .map((st) => `<option value="${st}" ${s.status === st ? "selected" : ""}>${st}</option>`)
              .join("")}
          </select>
        </div>
        <div class="line-field">
          <label>Mechanic Name</label>
          <input type="text" id="edit-mechanic" value="${escapeHtml(s.mechanic_name)}">
        </div>
        <div class="inline-two">
          <div class="line-field">
            <label>Estimated Cost (₹)</label>
            <input type="number" id="edit-est" min="0" value="${s.estimated_cost}">
          </div>
          <div class="line-field">
            <label>Final Cost (₹)</label>
            <input type="number" id="edit-final" min="0" value="${s.final_cost}">
          </div>
        </div>
        <div class="line-field">
          <label>Service Notes</label>
          <textarea id="edit-notes" rows="3">${escapeHtml(s.notes)}</textarea>
        </div>
        <button type="submit" class="btn-pill-red">SAVE CHANGES</button>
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
      await Promise.all([loadDashboardStats(), loadServicesTable()]);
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
        <button class="btn-pill-red" onclick="window.print()">PRINT RECEIPT</button>
      </div>
    `
  );
}

function initWorkshopPage() {
  if (!document.getElementById("workshop-page")) return;

  document.querySelectorAll("#status-filters .pill").forEach((pill) => {
    pill.addEventListener("click", () => {
      document.querySelectorAll("#status-filters .pill").forEach((p) => p.classList.remove("active"));
      pill.classList.add("active");
      currentStatusFilter = pill.dataset.status;
      loadServicesTable();
    });
  });

  document.getElementById("service-search").addEventListener("input", () => {
    loadServicesTable();
  });

  Promise.all([loadDashboardStats(), loadServicesTable()]).catch((err) => showToast(err.message, true));
}

// --- Maintenance Tracking Page (/maintenance) ---

async function loadMaintenanceTable() {
  const tbody = document.getElementById("maintenance-tbody");
  if (!tbody) return;

  const [items, vehicles] = await Promise.all([
    apiRequest("/api/maintenance"),
    apiRequest("/api/vehicles"),
  ]);

  document.getElementById("maint-vehicle").innerHTML =
    vehicles
      .map((v) => `<option value="${v.id}">${escapeHtml(v.registration_number)} - ${escapeHtml(v.make)} ${escapeHtml(v.model)}</option>`)
      .join("") || '<option value="">Register a vehicle first</option>';

  if (items.length === 0) {
    tbody.innerHTML = '<tr><td colspan="5" class="muted">No maintenance schedules added yet.</td></tr>';
    return;
  }

  tbody.innerHTML = items
    .map(
      (m) => `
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
    `
    )
    .join("");
}

async function markMaintenanceDone(id) {
  try {
    await apiRequest(`/api/maintenance/${id}`, {
      method: "PATCH",
      body: JSON.stringify({ status: "Completed" }),
    });
    showToast("Maintenance marked as completed");
    await loadMaintenanceTable();
  } catch (err) {
    showToast(err.message, true);
  }
}

async function deleteMaintenance(id) {
  try {
    await apiRequest(`/api/maintenance/${id}`, { method: "DELETE" });
    showToast("Maintenance item removed");
    await loadMaintenanceTable();
  } catch (err) {
    showToast(err.message, true);
  }
}

function initMaintenancePage() {
  if (!document.getElementById("maintenance-page")) return;

  const todayStr = new Date().toISOString().split("T")[0];
  document.getElementById("maint-date").value = todayStr;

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
      document.getElementById("maint-date").value = todayStr;
      showToast("Maintenance schedule added");
      await loadMaintenanceTable();
    } catch (err) {
      showToast(err.message, true);
    }
  });

  loadMaintenanceTable().catch((err) => showToast(err.message, true));
}

// --- Customers & Vehicles Page (/customers) ---

async function loadCustomersPageData() {
  const tbody = document.getElementById("vehicles-tbody");
  if (!tbody) return;

  const [customers, vehicles] = await Promise.all([
    apiRequest("/api/customers"),
    apiRequest("/api/vehicles"),
  ]);
  cachedVehicles = vehicles;

  document.getElementById("veh-customer").innerHTML =
    customers
      .map((c) => `<option value="${c.id}">${escapeHtml(c.full_name)} (${escapeHtml(c.phone)})</option>`)
      .join("") || '<option value="">Add a customer first</option>';

  if (vehicles.length === 0) {
    tbody.innerHTML = '<tr><td colspan="5" class="muted">No vehicles registered yet.</td></tr>';
    return;
  }

  tbody.innerHTML = vehicles
    .map(
      (v) => `
      <tr>
        <td><strong>${escapeHtml(v.registration_number)}</strong></td>
        <td>${escapeHtml(v.make)} ${escapeHtml(v.model)} ${v.year ? `(${v.year})` : ""}<br><span class="muted">${escapeHtml(v.vehicle_type)}</span></td>
        <td>${escapeHtml(v.customer_name)}<br><span class="muted">${escapeHtml(v.customer_phone)}</span></td>
        <td>
          <div class="actions-cell">
            <input type="number" id="km-${v.id}" value="${v.odometer_km}" min="0" style="width: 90px; padding: 4px 6px;">
            <button class="btn" onclick="updateOdometer(${v.id})">Save</button>
          </div>
        </td>
        <td><button class="btn" onclick="openVehicleHistory(${v.id})">View History</button></td>
      </tr>
    `
    )
    .join("");
}

async function updateOdometer(vehicleId) {
  const input = document.getElementById(`km-${vehicleId}`);
  try {
    await apiRequest(`/api/vehicles/${vehicleId}`, {
      method: "PATCH",
      body: JSON.stringify({ odometer_km: Number(input.value) }),
    });
    showToast("Odometer updated");
    await loadCustomersPageData();
  } catch (err) {
    showToast(err.message, true);
  }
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

function initCustomersPage() {
  if (!document.getElementById("customers-page")) return;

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
      await loadCustomersPageData();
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
      await loadCustomersPageData();
    } catch (err) {
      showToast(err.message, true);
    }
  });

  loadCustomersPageData().catch((err) => showToast(err.message, true));
}

function initThemeToggle() {
  const toggleBtn = document.getElementById("theme-toggle");
  if (!toggleBtn) return;

  function applyTheme(theme) {
    document.documentElement.setAttribute("data-theme", theme);
    localStorage.setItem("vsms_theme", theme);
    toggleBtn.textContent = theme === "dark" ? "Light Mode" : "Dark Mode";
  }

  const current = document.documentElement.getAttribute("data-theme") || localStorage.getItem("vsms_theme") || "light";
  applyTheme(current);

  toggleBtn.addEventListener("click", () => {
    const active = document.documentElement.getAttribute("data-theme") === "dark" ? "dark" : "light";
    applyTheme(active === "dark" ? "light" : "dark");
  });
}

function initMobileMenu() {
  const menuBtn = document.getElementById("menu-toggle");
  const navLinks = document.getElementById("primary-nav");
  if (!menuBtn || !navLinks) return;

  function setMenuOpen(isOpen) {
    navLinks.classList.toggle("open", isOpen);
    menuBtn.classList.toggle("open", isOpen);
    menuBtn.setAttribute("aria-expanded", isOpen ? "true" : "false");
  }

  menuBtn.addEventListener("click", (e) => {
    e.stopPropagation();
    setMenuOpen(!navLinks.classList.contains("open"));
  });

  navLinks.querySelectorAll("a").forEach((link) => {
    link.addEventListener("click", () => setMenuOpen(false));
  });

  document.addEventListener("click", (e) => {
    if (!navLinks.contains(e.target) && !menuBtn.contains(e.target)) {
      setMenuOpen(false);
    }
  });

  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") setMenuOpen(false);
  });

  window.addEventListener("resize", () => {
    if (window.innerWidth > 1024) setMenuOpen(false);
  });
}

document.addEventListener("DOMContentLoaded", () => {
  initThemeToggle();
  initMobileMenu();

  const closeBtn = document.getElementById("close-modal");
  if (closeBtn) closeBtn.addEventListener("click", closeModal);

  if (document.getElementById("home-summary")) {
    loadDashboardStats().catch((err) => showToast(err.message, true));
  }
  initProductsPage();
  initCalculatorPage();
  initBookingPage();
  initWorkshopPage();
  initMaintenancePage();
  initCustomersPage();
});
