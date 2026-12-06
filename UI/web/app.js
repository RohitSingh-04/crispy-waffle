const state = {
    projects: [],
    selectedIds: new Set(),
    editingId: null,
    draggedId: null,
    ghCandidates: [],
    ghActiveIndex: null,
    confirmCallback: null,
};

const SVG = {
    github: `<svg class="icon" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M12 0C5.37 0 0 5.37 0 12c0 5.31 3.435 9.795 8.205 11.385.6.105.825-.255.825-.57 0-.285-.015-1.23-.015-2.235-3.015.555-3.795-.735-4.035-1.41-.135-.345-.72-1.41-1.23-1.695-.42-.225-1.02-.78-.015-.795.945-.015 1.62.87 1.845 1.23 1.08 1.815 2.805 1.305 3.495.99.105-.78.42-1.305.765-1.605-2.67-.3-5.46-1.335-5.46-5.925 0-1.305.465-2.385 1.23-3.225-.12-.3-.54-1.53.12-3.18 0 0 1.005-.315 3.3 1.23.96-.27 1.98-.405 3-.405s2.04.135 3 .405c2.295-1.56 3.3-1.23 3.3-1.23.66 1.65.24 2.88.12 3.18.765.84 1.23 1.905 1.23 3.225 0 4.605-2.805 5.625-5.475 5.925.435.375.81 1.095.81 2.22 0 1.605-.015 2.895-.015 3.3 0 .315.225.69.825.57A12.02 12.02 0 0 0 24 12c0-6.63-5.37-12-12-12z"/></svg>`,
    globe: `<svg class="icon icon-globe" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="10"></circle><line x1="2" y1="12" x2="22" y2="12"></line><path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"></path></svg>`,
    edit: `<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"></path><path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"></path></svg>`,
    trash: `<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polyline points="3 6 5 6 21 6"></polyline><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"></path></svg>`,
    lock: `<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="11" width="18" height="11" rx="2" ry="2"></rect><path d="M7 11V7a5 5 0 0 1 10 0v4"></path></svg>`,
    grip: `<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><circle cx="9" cy="5" r="1.8"></circle><circle cx="15" cy="5" r="1.8"></circle><circle cx="9" cy="12" r="1.8"></circle><circle cx="15" cy="12" r="1.8"></circle><circle cx="9" cy="19" r="1.8"></circle><circle cx="15" cy="19" r="1.8"></circle></svg>`,
    archive: `<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polyline points="21 8 21 21 3 21 3 8"></polyline><rect x="1" y="3" width="22" height="5"></rect><line x1="10" y1="12" x2="14" y2="12"></line></svg>`,
    unarchive: `<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polyline points="21 8 21 21 3 21 3 8"></polyline><rect x="1" y="3" width="22" height="5"></rect><polyline points="10 15 12 13 14 15"></polyline><line x1="12" y1="13" x2="12" y2="18"></line></svg>`,
};

function showToast(message, isError = false) {
    const container = document.getElementById("toast-container");
    const el = document.createElement("div");
    el.className = `toast${isError ? " error" : ""}`;
    el.textContent = message;
    container.appendChild(el);
    setTimeout(() => el.remove(), 3200);
}

async function apiRequest(url, options = {}) {
    const res = await fetch(url, {
        headers: { "Content-Type": "application/json", ...(options.headers || {}) },
        ...options,
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
        throw new Error(data.detail || `Request failed (${res.status})`);
    }
    return data;
}

function openModal(id) {
    document.getElementById(id).classList.remove("hidden");
}

function closeModal(id) {
    document.getElementById(id).classList.add("hidden");
}

function getFilteredProjects() {
    const query = document.getElementById("search-input").value.trim().toLowerCase();
    const filter = document.getElementById("filter-select").value;

    return state.projects.filter((p) => {
        if (filter === "active" && p.is_archived) return false;
        if (filter === "archived" && !p.is_archived) return false;
        if (filter === "on-git" && !p["on-git"]) return false;
        if (filter === "deployed" && !p.is_deployed) return false;
        if (query) {
            const hay = `${p["project-name"]} ${p.desc} ${p.git_url} ${p.deployement_url}`.toLowerCase();
            if (!hay.includes(query)) return false;
        }
        return true;
    });
}

function isReorderEnabled() {
    const query = document.getElementById("search-input").value.trim();
    const filter = document.getElementById("filter-select").value;
    return query === "" && filter === "all";
}

function updateToolbarState(filtered) {
    const total = state.projects.length;
    document.getElementById("project-count-pill").textContent =
        `${total} ${total === 1 ? "Project" : "Projects"}`;

    const selectedCount = state.selectedIds.size;
    document.getElementById("delete-selected-label").textContent = `Delete Selected (${selectedCount})`;
    document.getElementById("delete-selected-btn").disabled = selectedCount === 0;
    document.getElementById("delete-all-btn").disabled = total === 0;

    const selectAllEl = document.getElementById("select-all-checkbox");
    selectAllEl.checked =
        filtered.length > 0 && filtered.every((p) => state.selectedIds.has(p.id));

    const hintEl = document.getElementById("reorder-hint");
    if (hintEl) {
        hintEl.textContent = isReorderEnabled()
            ? "Drag cards to reorder"
            : "Clear search/filter to reorder";
    }
}

async function reorderProjectsByIds(draggedId, targetId) {
    if (draggedId === null || targetId === null || draggedId === targetId) return;

    const fromIdx = state.projects.findIndex((p) => p.id === draggedId);
    const toIdx = state.projects.findIndex((p) => p.id === targetId);
    if (fromIdx === -1 || toIdx === -1) return;

    const reordered = [...state.projects];
    const [moved] = reordered.splice(fromIdx, 1);
    reordered.splice(toIdx, 0, moved);

    const orderedIds = reordered.map((p) => p.id);
    const idMap = new Map(orderedIds.map((oldId, idx) => [oldId, idx + 1]));

    const nextSelected = new Set();
    for (const oldId of state.selectedIds) {
        if (idMap.has(oldId)) nextSelected.add(idMap.get(oldId));
    }

    // Optimistic local update
    state.projects = reordered.map((p, idx) => ({ ...p, id: idx + 1 }));
    state.selectedIds = nextSelected;
    renderCards();

    try {
        const res = await apiRequest("/api/projects/reorder", {
            method: "PUT",
            body: JSON.stringify({ ordered_ids: orderedIds }),
        });
        state.projects = res.projects || state.projects;
        renderCards();
        showToast("Project order saved");
    } catch (err) {
        showToast(err.message, true);
        await loadProjects();
    }
}

function renderCards() {
    const grid = document.getElementById("cards-grid");
    const filtered = getFilteredProjects();
    const canReorder = isReorderEnabled() && filtered.length > 1;
    grid.innerHTML = "";

    updateToolbarState(filtered);

    if (filtered.length === 0) {
        const empty = document.createElement("div");
        empty.className = "empty-state";
        empty.textContent =
            state.projects.length === 0
                ? "No projects yet. Click 'Add Project' or 'Import from GitHub' to get started."
                : "No projects match your search or filter.";
        grid.appendChild(empty);
        return;
    }

    for (const proj of filtered) {
        const isSelected = state.selectedIds.has(proj.id);
        const isArchived = Boolean(proj.is_archived);
        const card = document.createElement("article");
        card.className = `project-card${isSelected ? " selected" : ""}${isArchived ? " archived" : ""}`;
        card.draggable = canReorder;

        if (canReorder) {
            card.addEventListener("dragstart", (e) => {
                if (e.target.closest("button, a, input, label")) {
                    e.preventDefault();
                    return;
                }
                state.draggedId = proj.id;
                card.classList.add("dragging");
                e.dataTransfer.effectAllowed = "move";
                e.dataTransfer.setData("text/plain", String(proj.id));
            });

            card.addEventListener("dragend", () => {
                state.draggedId = null;
                card.classList.remove("dragging");
                document.querySelectorAll(".project-card.drag-over").forEach((el) => {
                    el.classList.remove("drag-over");
                });
            });

            card.addEventListener("dragover", (e) => {
                if (state.draggedId === null || state.draggedId === proj.id) return;
                e.preventDefault();
                e.dataTransfer.dropEffect = "move";
                card.classList.add("drag-over");
            });

            card.addEventListener("dragleave", (e) => {
                if (!card.contains(e.relatedTarget)) {
                    card.classList.remove("drag-over");
                }
            });

            card.addEventListener("drop", (e) => {
                e.preventDefault();
                card.classList.remove("drag-over");
                const draggedId = state.draggedId;
                state.draggedId = null;
                if (draggedId !== null && draggedId !== proj.id) {
                    reorderProjectsByIds(draggedId, proj.id);
                }
            });
        }

        // Top section (ID intentionally omitted on home cards)
        const topWrap = document.createElement("div");

        const topRow = document.createElement("div");
        topRow.className = "card-top";

        const titleWrap = document.createElement("div");
        titleWrap.className = "card-title-wrap";

        if (canReorder) {
            const grip = document.createElement("span");
            grip.className = "drag-handle";
            grip.title = "Drag to reorder";
            grip.innerHTML = SVG.grip;
            titleWrap.appendChild(grip);
        }

        const checkLabel = document.createElement("label");
        checkLabel.className = "checkbox-label";
        checkLabel.title = "Select for bulk delete";
        const cb = document.createElement("input");
        cb.type = "checkbox";
        cb.checked = isSelected;
        cb.addEventListener("change", () => {
            if (cb.checked) state.selectedIds.add(proj.id);
            else state.selectedIds.delete(proj.id);
            renderCards();
        });
        const box = document.createElement("span");
        box.className = "checkbox-box";
        checkLabel.append(cb, box);
        titleWrap.appendChild(checkLabel);

        if (proj.icon_url) {
            const img = document.createElement("img");
            img.className = "card-icon-img";
            img.src = proj.icon_url;
            img.alt = "";
            img.onerror = () => img.remove();
            titleWrap.appendChild(img);
        }

        const title = document.createElement("h3");
        title.className = "card-title";
        title.textContent = proj["project-name"];
        title.title = proj["project-name"];
        titleWrap.appendChild(title);

        const badges = document.createElement("div");
        badges.className = "card-badges";
        if (isArchived) {
            const b = document.createElement("span");
            b.className = "badge badge-archived";
            b.innerHTML = `${SVG.archive}<span>Archived</span>`;
            badges.appendChild(b);
        }
        if (proj["on-git"]) {
            const b = document.createElement("span");
            b.className = "badge badge-git";
            b.innerHTML = `${SVG.github}<span>GitHub</span>`;
            badges.appendChild(b);
        }
        if (proj.is_deployed) {
            const b = document.createElement("span");
            b.className = "badge badge-live";
            b.innerHTML = `${SVG.globe}<span>Live</span>`;
            badges.appendChild(b);
        }

        topRow.append(titleWrap, badges);
        topWrap.appendChild(topRow);

        const desc = document.createElement("p");
        desc.className = "card-desc";
        desc.style.marginTop = "10px";
        desc.textContent = proj.desc || "No description provided.";
        topWrap.appendChild(desc);

        // Footer
        const footer = document.createElement("div");
        footer.className = "card-footer";

        const links = document.createElement("div");
        links.className = "card-links";
        if (proj["on-git"] && proj.git_url) {
            const a = document.createElement("a");
            a.className = "btn btn-sm btn-secondary";
            a.href = proj.git_url;
            a.target = "_blank";
            a.rel = "noopener noreferrer";
            a.innerHTML = `${SVG.github}<span>Repo</span>`;
            links.appendChild(a);
        }
        if (proj.is_deployed && proj.deployement_url) {
            const a = document.createElement("a");
            a.className = "btn btn-sm btn-secondary";
            a.href = proj.deployement_url;
            a.target = "_blank";
            a.rel = "noopener noreferrer";
            a.innerHTML = `${SVG.globe}<span>Live</span>`;
            links.appendChild(a);
        }

        const actions = document.createElement("div");
        actions.className = "card-actions";

        const archiveBtn = document.createElement("button");
        archiveBtn.type = "button";
        archiveBtn.className = "btn btn-sm btn-secondary";
        archiveBtn.title = isArchived ? "Restore from archive" : "Archive project (hide from portfolio)";
        archiveBtn.innerHTML = isArchived
            ? `${SVG.unarchive}<span>Unarchive</span>`
            : `${SVG.archive}<span>Archive</span>`;
        archiveBtn.addEventListener("click", () => toggleArchiveProject(proj));

        const editBtn = document.createElement("button");
        editBtn.type = "button";
        editBtn.className = "btn btn-sm btn-secondary";
        editBtn.innerHTML = `${SVG.edit}<span>Edit</span>`;
        editBtn.addEventListener("click", () => openEditModal(proj));

        const delBtn = document.createElement("button");
        delBtn.type = "button";
        delBtn.className = "btn btn-sm btn-danger-soft";
        delBtn.innerHTML = `${SVG.trash}<span>Delete</span>`;
        delBtn.addEventListener("click", () => requestSingleDelete(proj));

        actions.append(archiveBtn, editBtn, delBtn);
        footer.append(links, actions);

        card.append(topWrap, footer);
        grid.appendChild(card);
    }
}

async function loadProjects() {
    try {
        const data = await apiRequest("/api/projects");
        state.projects = data.projects || [];
        document.getElementById("json-path-label").textContent = data.json_path || "";
        const validIds = new Set(state.projects.map((p) => p.id));
        for (const id of [...state.selectedIds]) {
            if (!validIds.has(id)) state.selectedIds.delete(id);
        }
        renderCards();
    } catch (err) {
        showToast(err.message, true);
    }
}

async function toggleArchiveProject(proj) {
    const nextArchived = !Boolean(proj.is_archived);
    try {
        const updated = await apiRequest(`/api/projects/${proj.id}/archive`, {
            method: "PATCH",
            body: JSON.stringify({ is_archived: nextArchived }),
        });
        const idx = state.projects.findIndex((p) => p.id === proj.id);
        if (idx !== -1) state.projects[idx] = updated;
        renderCards();
        showToast(
            nextArchived
                ? `Archived '${updated["project-name"]}'`
                : `Restored '${updated["project-name"]}' from archive`
        );
    } catch (err) {
        showToast(err.message, true);
    }
}

// Add & Edit Modal
function openAddModal() {
    state.editingId = null;
    document.getElementById("project-modal-title").textContent = "Add Project";
    document.getElementById("project-save-btn").textContent = "Save Project";
    document.getElementById("edit-id-badge").classList.add("hidden");
    document.getElementById("project-form-error").classList.add("hidden");

    document.getElementById("f-name").value = "";
    document.getElementById("f-desc").value = "";
    document.getElementById("f-on-git").checked = false;
    document.getElementById("f-git-url").value = "";
    document.getElementById("f-is-deployed").checked = false;
    document.getElementById("f-deploy-url").value = "";
    document.getElementById("f-icon-url").value = "";
    document.getElementById("f-is-archived").checked = false;

    openModal("project-modal");
    document.getElementById("f-name").focus();
}

function openEditModal(proj) {
    state.editingId = proj.id;
    document.getElementById("project-modal-title").textContent = "Edit Project";
    document.getElementById("project-save-btn").textContent = "Update Project";

    const idBadge = document.getElementById("edit-id-badge");
    idBadge.textContent = `ID #${proj.id}`;
    idBadge.classList.remove("hidden");

    document.getElementById("project-form-error").classList.add("hidden");
    document.getElementById("f-name").value = proj["project-name"] || "";
    document.getElementById("f-desc").value = proj.desc || "";
    document.getElementById("f-on-git").checked = Boolean(proj["on-git"]);
    document.getElementById("f-git-url").value = proj.git_url || "";
    document.getElementById("f-is-deployed").checked = Boolean(proj.is_deployed);
    document.getElementById("f-deploy-url").value = proj.deployement_url || "";
    document.getElementById("f-icon-url").value = proj.icon_url || "";
    document.getElementById("f-is-archived").checked = Boolean(proj.is_archived);

    openModal("project-modal");
    document.getElementById("f-name").focus();
}

async function handleProjectFormSubmit(event) {
    event.preventDefault();
    const errBox = document.getElementById("project-form-error");
    errBox.classList.add("hidden");

    const payload = {
        "project-name": document.getElementById("f-name").value.trim(),
        desc: document.getElementById("f-desc").value.trim(),
        "on-git": document.getElementById("f-on-git").checked,
        git_url: document.getElementById("f-git-url").value.trim(),
        is_deployed: document.getElementById("f-is-deployed").checked,
        deployement_url: document.getElementById("f-deploy-url").value.trim(),
        icon_url: document.getElementById("f-icon-url").value.trim(),
        is_archived: document.getElementById("f-is-archived").checked,
    };

    try {
        if (state.editingId === null) {
            const saved = await apiRequest("/api/projects", {
                method: "POST",
                body: JSON.stringify(payload),
            });
            showToast(`Added '${saved["project-name"]}'`);
        } else {
            const updated = await apiRequest(`/api/projects/${state.editingId}`, {
                method: "PUT",
                body: JSON.stringify(payload),
            });
            showToast(`Updated '${updated["project-name"]}'`);
        }
        closeModal("project-modal");
        await loadProjects();
    } catch (err) {
        errBox.textContent = err.message;
        errBox.classList.remove("hidden");
    }
}

// Confirmation & Delete flows
function openConfirmModal(title, message, proceedLabel, onProceed) {
    document.getElementById("confirm-title").textContent = title;
    document.getElementById("confirm-message").textContent = message;
    document.getElementById("confirm-proceed-btn").textContent = proceedLabel;
    state.confirmCallback = onProceed;
    openModal("confirm-modal");
}

function requestSingleDelete(proj) {
    openConfirmModal(
        "Delete Project",
        `Delete '${proj["project-name"]}' from projects.json?`,
        "Delete Project",
        async () => {
            await apiRequest(`/api/projects/${proj.id}`, { method: "DELETE" });
            state.selectedIds.delete(proj.id);
            showToast(`Deleted '${proj["project-name"]}'`);
            await loadProjects();
        }
    );
}

function requestBulkDelete() {
    const ids = [...state.selectedIds];
    if (ids.length === 0) return;

    const names = state.projects
        .filter((p) => state.selectedIds.has(p.id))
        .slice(0, 6)
        .map((p) => `• ${p["project-name"]}`);
    if (ids.length > 6) names.push(`...and ${ids.length - 6} more`);

    openConfirmModal(
        "Delete Selected Projects",
        `Delete ${ids.length} selected project(s) from projects.json?\n\n${names.join("\n")}`,
        `Delete ${ids.length} Project(s)`,
        async () => {
            const res = await apiRequest("/api/projects/bulk-delete", {
                method: "POST",
                body: JSON.stringify({ ids }),
            });
            state.selectedIds.clear();
            showToast(`Deleted ${res.deleted_count} project(s)`);
            await loadProjects();
        }
    );
}

function requestDeleteAll() {
    const total = state.projects.length;
    if (total === 0) return;

    openConfirmModal(
        "Delete All Projects",
        `Are you sure you want to delete ALL ${total} project(s) from projects.json?\nThis action cannot be undone.`,
        "Delete All",
        async () => {
            const res = await apiRequest("/api/projects", { method: "DELETE" });
            state.selectedIds.clear();
            showToast(`Deleted all ${res.deleted_count} project(s)`);
            await loadProjects();
        }
    );
}

// GitHub Import Modal
function openGitHubModal() {
    document.getElementById("gh-error-banner").classList.add("hidden");
    openModal("github-modal");
    document.getElementById("gh-target-input").focus();
}

function commitActiveGitHubEditor() {
    const idx = state.ghActiveIndex;
    if (idx === null || !state.ghCandidates[idx]) return;
    const cand = state.ghCandidates[idx];
    if (cand.already_exists) return;

    cand.project["project-name"] = document.getElementById("gh-f-name").value.trim();
    cand.project.desc = document.getElementById("gh-f-desc").value.trim();
    cand.project["on-git"] = document.getElementById("gh-f-on-git").checked;
    cand.project.git_url = document.getElementById("gh-f-git-url").value.trim();
    cand.project.is_deployed = document.getElementById("gh-f-is-deployed").checked;
    cand.project.deployement_url = document.getElementById("gh-f-deploy-url").value.trim();
    cand.project.icon_url = document.getElementById("gh-f-icon-url").value.trim();
}

function loadGitHubEditor(idx) {
    state.ghActiveIndex = idx;
    const cand = state.ghCandidates[idx];

    const keepCb = document.getElementById("gh-keep-active-checkbox");
    const lockedBanner = document.getElementById("gh-locked-banner");
    const fieldIds = [
        "gh-f-name",
        "gh-f-desc",
        "gh-f-on-git",
        "gh-f-git-url",
        "gh-f-is-deployed",
        "gh-f-deploy-url",
        "gh-f-icon-url",
    ];

    if (!cand) {
        keepCb.checked = false;
        keepCb.disabled = true;
        lockedBanner.classList.add("hidden");
        for (const id of fieldIds) {
            const el = document.getElementById(id);
            el.disabled = true;
            if (el.type === "checkbox") el.checked = false;
            else el.value = "";
        }
        return;
    }

    const locked = Boolean(cand.already_exists);
    keepCb.disabled = locked;
    keepCb.checked = locked ? false : Boolean(cand.keep);
    lockedBanner.classList.toggle("hidden", !locked);

    for (const id of fieldIds) {
        document.getElementById(id).disabled = locked;
    }

    document.getElementById("gh-f-name").value = cand.project["project-name"] || "";
    document.getElementById("gh-f-desc").value = cand.project.desc || "";
    document.getElementById("gh-f-on-git").checked = Boolean(cand.project["on-git"]);
    document.getElementById("gh-f-git-url").value = cand.project.git_url || "";
    document.getElementById("gh-f-is-deployed").checked = Boolean(cand.project.is_deployed);
    document.getElementById("gh-f-deploy-url").value = cand.project.deployement_url || "";
    document.getElementById("gh-f-icon-url").value = cand.project.icon_url || "";
}

function updateGitHubSummary() {
    const kept = state.ghCandidates.filter((c) => c.keep && !c.already_exists).length;
    document.getElementById("gh-keep-summary").textContent = `${kept} new project(s) marked to keep`;
    document.getElementById("gh-import-submit-btn").disabled = kept === 0;
}

function renderGitHubList() {
    const list = document.getElementById("gh-repo-list");
    const hideExisting = document.getElementById("gh-hide-existing-checkbox").checked;
    list.innerHTML = "";

    const visible = state.ghCandidates
        .map((cand, idx) => ({ cand, idx }))
        .filter(({ cand }) => !(hideExisting && cand.already_exists));

    if (visible.length === 0) {
        const empty = document.createElement("div");
        empty.className = "gh-empty";
        empty.textContent =
            state.ghCandidates.length === 0
                ? "No repositories loaded yet."
                : "All fetched repositories are already added.";
        list.appendChild(empty);
        updateGitHubSummary();
        return;
    }

    for (const { cand, idx } of visible) {
        const item = document.createElement("div");
        const isActive = state.ghActiveIndex === idx;
        item.className = `gh-repo-item${isActive ? " active" : ""}${cand.already_exists ? " locked" : ""}`;

        const checkLabel = document.createElement("label");
        checkLabel.className = "checkbox-label";
        checkLabel.addEventListener("click", (e) => e.stopPropagation());

        const cb = document.createElement("input");
        cb.type = "checkbox";
        cb.disabled = Boolean(cand.already_exists);
        cb.checked = cand.already_exists ? false : Boolean(cand.keep);
        cb.addEventListener("change", () => {
            if (cand.already_exists) return;
            cand.keep = cb.checked;
            if (state.ghActiveIndex === idx) {
                document.getElementById("gh-keep-active-checkbox").checked = cand.keep;
            }
            updateGitHubSummary();
        });

        const box = document.createElement("span");
        box.className = "checkbox-box";
        checkLabel.append(cb, box);

        const info = document.createElement("div");
        info.className = "gh-repo-info";

        const head = document.createElement("div");
        head.className = "gh-repo-head";

        const nameEl = document.createElement("span");
        nameEl.className = "gh-repo-name";
        nameEl.textContent = cand.project["project-name"];

        const statusBadge = document.createElement("span");
        if (cand.already_exists) {
            statusBadge.className = "badge badge-added";
            statusBadge.innerHTML = `${SVG.lock}<span>Already Added</span>`;
        } else {
            statusBadge.className = "badge badge-live";
            statusBadge.textContent = cand.is_fork ? "Fork (New)" : "New";
        }
        head.append(nameEl, statusBadge);

        const descEl = document.createElement("p");
        descEl.className = "gh-repo-desc";
        descEl.textContent = cand.project.desc || "(no description on GitHub)";

        const metaEl = document.createElement("div");
        metaEl.className = "gh-repo-meta";
        metaEl.textContent = `${cand.language || "Unknown"} · ★ ${cand.stars}${cand.updated_at ? ` · Updated ${cand.updated_at}` : ""}`;

        info.append(head, descEl, metaEl);
        item.append(checkLabel, info);

        item.addEventListener("click", () => {
            if (state.ghActiveIndex !== idx) {
                commitActiveGitHubEditor();
                loadGitHubEditor(idx);
                renderGitHubList();
            }
        });

        list.appendChild(item);
    }

    updateGitHubSummary();
}

async function handleGitHubFetch(event) {
    event.preventDefault();
    const errBox = document.getElementById("gh-error-banner");
    errBox.classList.add("hidden");

    const fetchBtn = document.getElementById("gh-fetch-btn");
    const statusLine = document.getElementById("gh-status-line");
    const target = document.getElementById("gh-target-input").value.trim();

    fetchBtn.disabled = true;
    fetchBtn.textContent = "Fetching...";
    statusLine.textContent = `Fetching repositories for '${target}'...`;

    try {
        const data = await apiRequest("/api/github/fetch", {
            method: "POST",
            body: JSON.stringify({
                target,
                token: document.getElementById("gh-token-input").value,
                include_forks: document.getElementById("gh-forks-checkbox").checked,
            }),
        });

        state.ghCandidates = (data.candidates || []).map((c) => ({ ...c, keep: false }));
        const newCount = state.ghCandidates.filter((c) => !c.already_exists).length;
        const existingCount = state.ghCandidates.length - newCount;

        statusLine.textContent = `Fetched ${state.ghCandidates.length} repo(s): ${newCount} new, ${existingCount} already added (locked).`;

        if (state.ghCandidates.length > 0) {
            loadGitHubEditor(0);
        } else {
            loadGitHubEditor(null);
        }
        renderGitHubList();
    } catch (err) {
        errBox.textContent = err.message;
        errBox.classList.remove("hidden");
        statusLine.textContent = "Fetch failed.";
    } finally {
        fetchBtn.disabled = false;
        fetchBtn.textContent = "Fetch Repos";
    }
}

async function handleGitHubImport() {
    commitActiveGitHubEditor();
    const errBox = document.getElementById("gh-error-banner");
    errBox.classList.add("hidden");

    const keptProjects = state.ghCandidates
        .filter((c) => c.keep && !c.already_exists)
        .map((c) => c.project);

    if (keptProjects.length === 0) return;

    const submitBtn = document.getElementById("gh-import-submit-btn");
    submitBtn.disabled = true;
    try {
        const res = await apiRequest("/api/github/import", {
            method: "POST",
            body: JSON.stringify({ projects: keptProjects }),
        });
        showToast(`Imported ${res.imported.length} project(s) from GitHub`);
        closeModal("github-modal");
        await loadProjects();
    } catch (err) {
        errBox.textContent = err.message;
        errBox.classList.remove("hidden");
    } finally {
        updateGitHubSummary();
    }
}

// Wire up events
document.addEventListener("DOMContentLoaded", () => {
    loadProjects();

    document.getElementById("add-project-btn").addEventListener("click", openAddModal);
    document.getElementById("open-github-btn").addEventListener("click", openGitHubModal);
    document.getElementById("delete-selected-btn").addEventListener("click", requestBulkDelete);
    document.getElementById("delete-all-btn").addEventListener("click", requestDeleteAll);
    document.getElementById("refresh-btn").addEventListener("click", loadProjects);

    document.getElementById("search-input").addEventListener("input", renderCards);
    document.getElementById("filter-select").addEventListener("change", renderCards);
    document.getElementById("select-all-checkbox").addEventListener("change", (e) => {
        const checked = e.target.checked;
        for (const p of getFilteredProjects()) {
            if (checked) state.selectedIds.add(p.id);
            else state.selectedIds.delete(p.id);
        }
        renderCards();
    });

    document.getElementById("project-form").addEventListener("submit", handleProjectFormSubmit);
    document.getElementById("gh-fetch-form").addEventListener("submit", handleGitHubFetch);
    document.getElementById("gh-hide-existing-checkbox").addEventListener("change", renderGitHubList);
    document.getElementById("gh-import-submit-btn").addEventListener("click", handleGitHubImport);

    document.getElementById("gh-keep-active-checkbox").addEventListener("change", (e) => {
        const idx = state.ghActiveIndex;
        if (idx === null || !state.ghCandidates[idx]) return;
        const cand = state.ghCandidates[idx];
        if (cand.already_exists) {
            e.target.checked = false;
            return;
        }
        cand.keep = e.target.checked;
        renderGitHubList();
    });

    document.getElementById("gh-keep-all-new-btn").addEventListener("click", () => {
        commitActiveGitHubEditor();
        for (const cand of state.ghCandidates) {
            if (!cand.already_exists) cand.keep = true;
        }
        if (state.ghActiveIndex !== null && state.ghCandidates[state.ghActiveIndex] && !state.ghCandidates[state.ghActiveIndex].already_exists) {
            document.getElementById("gh-keep-active-checkbox").checked = true;
        }
        renderGitHubList();
    });

    document.getElementById("gh-clear-all-btn").addEventListener("click", () => {
        commitActiveGitHubEditor();
        for (const cand of state.ghCandidates) cand.keep = false;
        document.getElementById("gh-keep-active-checkbox").checked = false;
        renderGitHubList();
    });

    document.getElementById("confirm-proceed-btn").addEventListener("click", async () => {
        if (!state.confirmCallback) return;
        const cb = state.confirmCallback;
        state.confirmCallback = null;
        closeModal("confirm-modal");
        try {
            await cb();
        } catch (err) {
            showToast(err.message, true);
        }
    });

    document.querySelectorAll("[data-close-modal]").forEach((btn) => {
        btn.addEventListener("click", () => closeModal(btn.dataset.closeModal));
    });

    document.querySelectorAll(".modal-backdrop").forEach((backdrop) => {
        backdrop.addEventListener("click", (e) => {
            if (e.target === backdrop) backdrop.classList.add("hidden");
        });
    });

    document.addEventListener("keydown", (e) => {
        if (e.key === "Escape") {
            document.querySelectorAll(".modal-backdrop").forEach((m) => m.classList.add("hidden"));
        }
    });
});
