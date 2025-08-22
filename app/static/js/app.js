// Filtre en direct des ingrédients (sans requête serveur)
function setupIngredientFilter() {
  const filter = document.getElementById("ingredientFilter");
  const list = document.getElementById("ingredientsList");
  if (!filter || !list) return;

  filter.addEventListener("input", () => {
    const q = filter.value.toLowerCase();
    list.querySelectorAll(".ingredient-item").forEach(li => {
      const name = li.dataset.name.toLowerCase();
      li.style.display = name.includes(q) ? "" : "none";
    });
  });
}

// Gestion du modal "Nouvel ingrédient" côté recette
function setupQuickAddIngredient() {
  const form = document.getElementById("quickAddIngredientForm");
  const list = document.getElementById("ingredientsList");
  if (!form || !list) return;

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const btn = form.querySelector("button[type=submit]");
    btn.disabled = true;

    const data = new FormData(form);
    try {
      const res = await fetch("/ingredients/quick_add", {
        method: "POST",
        body: data
      });
      const json = await res.json();
      if (!json.ok) throw new Error(json.error || "Erreur");
      const ing = json.ingredient;

      // Créer un item checkbox et l'ajouter à la liste
      const li = document.createElement("div");
      li.className = "form-check ingredient-item";
      li.dataset.name = ing.name;
      li.innerHTML = `
        <input class="form-check-input" type="checkbox" value="${ing.id}" id="ing-${ing.id}" name="ingredients" checked>
        <label class="form-check-label d-flex align-items-center gap-2" for="ing-${ing.id}">
          <img src="${ing.image_url}" class="thumb" alt="">
          <span>${ing.name}</span>
        </label>
      `;
      list.prepend(li);

      // Réinitialiser le formulaire + fermer le modal
      form.reset();
      const modalEl = document.getElementById("quickAddIngredientModal");
      const modal = bootstrap.Modal.getInstance(modalEl);
      modal.hide();
    } catch (err) {
      alert(err.message || "Impossible d'ajouter l'ingrédient");
    } finally {
      btn.disabled = false;
    }
  });
}

function setupShoppingListToggle() {
  const container = document.getElementById("shoppingListItems");
  if (!container) return;

  container.addEventListener("change", async (e) => {
    const chk = e.target;
    if (chk && chk.classList.contains("js-toggle-item")) {
      const url = chk.dataset.toggleUrl;
      try {
        const res = await fetch(url, { method: "POST" });
        const json = await res.json();
        if (!json.ok) throw new Error(json.error || "Erreur toggle");
        // Optionnel: ajouter une classe visuelle
        const row = chk.closest(".list-group-item");
        if (row) {
          row.classList.toggle("opacity-50", json.checked);
          row.classList.toggle("text-decoration-line-through", json.checked);
        }
      } catch (err) {
        alert(err.message || "Impossible de mettre à jour l'item");
        chk.checked = !chk.checked; // revert
      }
    }
  });
}

function setupQuantityEnable() {
  document.querySelectorAll(".js-ingredient-check").forEach(chk => {
    const row = chk.closest(".ingredient-item");
    const qty = row?.querySelector(".js-qty");
    const toggle = () => { if (qty) qty.disabled = !chk.checked; };
    chk.addEventListener("change", toggle);
    toggle();
  });
}

document.addEventListener("DOMContentLoaded", () => {
  setupIngredientFilter();
  setupQuickAddIngredient();
  setupShoppingListToggle();
  setupQuantityEnable();
});


function debounce(fn, ms) {
  let t; return (...args) => { clearTimeout(t); t = setTimeout(() => fn(...args), ms); };
}

function escapeHtml(s) {
  return s.replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
}

// lit l'état actuel (id -> {checked, qty})
function readIngredientState() {
  const map = new Map();
  document.querySelectorAll('#ingredientsList .ingredient-item').forEach(row => {
    const chk = row.querySelector('.js-ingredient-check');
    const qty = row.querySelector('.js-qty');
    if (!chk) return;
    const id = parseInt(chk.value, 10);
    map.set(id, { checked: chk.checked, qty: qty && qty.value !== '' ? qty.value : '' });
  });
  return map;
}

function renderIngredientList(data, stateMap) {
  const container = document.getElementById('ingredientsList');
  if (!container) return;

  const rows = data.map(ing => {
    const s = stateMap.get(ing.id) || { checked: false, qty: '' };
    const checkedAttr = s.checked ? 'checked' : '';
    const disabledAttr = s.checked ? '' : 'disabled';
    const qtyVal = s.qty !== '' ? `value="${escapeHtml(String(s.qty))}"` : '';
    const unitBadge = ing.unit ? `<span class="badge badge-soft text-uppercase">${escapeHtml(ing.unit)}</span>` : '';
    const unitText = ing.unit ? escapeHtml(ing.unit) : '';

    return `
      <div class="form-check ingredient-item mb-2 d-flex align-items-center justify-content-between" data-name="${escapeHtml(ing.name)}">
        <div class="d-flex align-items-center gap-2">
          <input class="form-check-input me-2 js-ingredient-check" type="checkbox"
                 value="${ing.id}" id="ing-${ing.id}" name="ingredients" ${checkedAttr}>
          <label class="form-check-label d-flex align-items-center gap-2" for="ing-${ing.id}">
            <img src="${escapeHtml(ing.image_url)}" class="thumb" alt="">
            <span>${escapeHtml(ing.name)}</span>
            ${unitBadge}
          </label>
        </div>
        <div class="d-flex align-items-center ms-2" style="min-width: 170px;">
          <input type="number" step="0.01" min="0" class="form-control form-control-sm w-50 js-qty"
                 name="quantity_${ing.id}" placeholder="Qté" ${qtyVal} ${disabledAttr}>
          <span class="ms-2 small text-secondary text-uppercase">${unitText}</span>
        </div>
      </div>
    `;
  }).join('');

  container.innerHTML = rows || `<div class="text-secondary small">Aucun ingrédient trouvé.</div>`;

  // rebrancher les comportements
  setupQuantityEnable();
}

function setupIngredientSearchAjax() {
  const input = document.getElementById('ingredientSearch');
  if (!input) return;

  const doSearch = async () => {
    const q = input.value.trim();
    const state = readIngredientState(); // garde les choix actuels

    const url = '/api/ingredients' + (q ? ('?q=' + encodeURIComponent(q)) : '');
    try {
      const res = await fetch(url, { headers: { 'Accept': 'application/json' }});
      const data = await res.json();
      renderIngredientList(data, state);
    } catch (e) {
      console.error(e);
    }
  };

  input.addEventListener('input', debounce(doSearch, 250));
  // première passe pour normaliser les handlers
  setTimeout(() => {
    const state = readIngredientState();
    renderIngredientList(Array.from(document.querySelectorAll('#ingredientsList .ingredient-item')).map(row => {
      const chk = row.querySelector('.js-ingredient-check');
      const name = row.dataset.name || '';
      const img = row.querySelector('img.thumb')?.getAttribute('src') || '';
      const unit = row.querySelector('.badge-soft')?.textContent?.trim() || row.querySelector('.text-uppercase')?.textContent?.trim() || '';
      return { id: parseInt(chk.value, 10), name, image_url: img, unit };
    }), state);
  }, 0);
}

// déjà existant mais on s’assure que ça active/désactive la qté
function setupQuantityEnable() {
  document.querySelectorAll(".js-ingredient-check").forEach(chk => {
    const row = chk.closest(".ingredient-item");
    const qty = row?.querySelector(".js-qty");
    const toggle = () => { if (qty) qty.disabled = !chk.checked; };
    chk.addEventListener("change", toggle);
    toggle();
  });
}

// maj: après quick add, rafraîchir la liste avec la requête en cours
function setupQuickAddIngredient() {
  const form = document.getElementById("quickAddIngredientForm");
  if (!form) return;
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const btn = form.querySelector("button[type=submit]");
    btn.disabled = true;
    const data = new FormData(form);
    try {
      const res = await fetch("/ingredients/quick_add", { method: "POST", body: data });
      const json = await res.json();
      if (!json.ok) throw new Error(json.error || "Erreur");
      // fermer modal
      const modalEl = document.getElementById("quickAddIngredientModal");
      bootstrap.Modal.getInstance(modalEl).hide();
      form.reset();
      // relancer la recherche courante
      const search = document.getElementById('ingredientSearch');
      if (search) search.dispatchEvent(new Event('input'));
    } catch (err) {
      alert(err.message || "Impossible d'ajouter l'ingrédient");
    } finally {
      btn.disabled = false;
    }
  });
}

document.addEventListener("DOMContentLoaded", () => {
  setupIngredientSearchAjax();
  setupQuickAddIngredient();
  setupShoppingListToggle && setupShoppingListToggle(); // si présent
});
