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

document.addEventListener("DOMContentLoaded", () => {
  setupIngredientFilter();
  setupQuickAddIngredient();
});
