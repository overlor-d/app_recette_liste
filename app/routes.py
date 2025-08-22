from flask import (
    Blueprint, render_template, request, redirect, url_for, flash, jsonify, send_from_directory, current_app
)
from .models import db, Ingredient, Recipe, RecipeIngredient, ShoppingList, ShoppingListItem, ShoppingListRecipe
from .utils import save_upload
import os
from sqlalchemy import select

bp = Blueprint("main", __name__)

# --------- Static uploads serving ----------
@bp.get("/uploads/<path:sub>/<path:filename>")
def uploaded_file(sub, filename):
    base = current_app.config["UPLOAD_FOLDER"]
    directory = os.path.join(base, sub)
    return send_from_directory(directory, filename)

# --------- Home ----------
@bp.get("/")
def home():
    return redirect(url_for("main.recipes_index"))

# --------- Ingredients ----------
@bp.get("/ingredients")
def ingredients_index():
    q = request.args.get("q", "").strip()
    if q:
        items = Ingredient.query.filter(Ingredient.name.ilike(f"%{q}%")).order_by(Ingredient.name.asc()).all()
    else:
        items = Ingredient.query.order_by(Ingredient.name.asc()).all()
    return render_template("ingredients/index.html", items=items, q=q)

@bp.get("/ingredients/new")
def ingredients_new():
    return render_template("ingredients/form.html", ingredient=None)

@bp.post("/ingredients")
def ingredients_create():
    name = (request.form.get("name") or "").strip()
    img = request.files.get("image")

    if not name:
        flash("Le nom de l'ingrédient est requis.", "danger")
        return redirect(url_for("main.ingredients_new"))

    if Ingredient.query.filter_by(name=name).first():
        flash("Cet ingrédient existe déjà.", "warning")
        return redirect(url_for("main.ingredients_index"))

    filename = save_upload(img, "ingredients")
    unit = (request.form.get("unit") or "piece").strip()
    if unit not in ("kg", "piece"): unit = "piece"
    ing = Ingredient(name=name, image_filename=filename, unit=unit)
    db.session.add(ing)
    db.session.commit()
    flash("Ingrédient ajouté ✅", "success")
    return redirect(url_for("main.ingredients_index"))

@bp.get("/ingredients/<int:ing_id>/edit")
def ingredients_edit(ing_id):
    ing = Ingredient.query.get_or_404(ing_id)
    return render_template("ingredients/form.html", ingredient=ing)

@bp.post("/ingredients/<int:ing_id>")
def ingredients_update(ing_id):
    ing = Ingredient.query.get_or_404(ing_id)
    name = (request.form.get("name") or "").strip()
    img = request.files.get("image")

    if not name:
        flash("Le nom est requis.", "danger")
        return redirect(url_for("main.ingredients_edit", ing_id=ing_id))

    unit = (request.form.get("unit") or "piece").strip()
    if unit not in ("kg", "piece"): unit = "piece"
    ing.unit = unit
    
    # vérifier unicité si modifié
    exist = Ingredient.query.filter(Ingredient.id != ing_id, Ingredient.name == name).first()
    if exist:
        flash("Un autre ingrédient porte déjà ce nom.", "warning")
        return redirect(url_for("main.ingredients_edit", ing_id=ing_id))

    if img and img.filename:
        filename = save_upload(img, "ingredients")
        if filename:
            ing.image_filename = filename
    ing.name = name
    db.session.commit()
    flash("Ingrédient mis à jour ✏️", "success")
    return redirect(url_for("main.ingredients_index"))

# AJAX: quick add depuis les recettes
@bp.post("/ingredients/quick_add")
def ingredients_quick_add():
    name = (request.form.get("name") or "").strip()
    unit = (request.form.get("unit") or "piece").strip()
    img = request.files.get("image")
    if not name:
        return jsonify({"ok": False, "error": "Le nom est requis"}), 400
    if unit not in ("kg", "piece"):
        unit = "piece"

    existing = Ingredient.query.filter_by(name=name).first()
    if existing:
        return jsonify({"ok": True, "exists": True, "ingredient": {
            "id": existing.id, "name": existing.name, "unit": getattr(existing, "unit", None), "image_url": existing.image_url()
        }})
    filename = save_upload(img, "ingredients")
    ing = Ingredient(name=name, unit=unit, image_filename=filename)
    db.session.add(ing)
    db.session.commit()
    return jsonify({"ok": True, "ingredient": {
        "id": ing.id, "name": ing.name, "unit": ing.unit, "image_url": ing.image_url()
    }})


# --------- Recipes ----------
@bp.get("/recipes")
def recipes_index():
    q = request.args.get("q", "").strip()
    query = Recipe.query
    if q:
        query = query.filter(Recipe.title.ilike(f"%{q}%"))
    recipes = query.order_by(Recipe.created_at.desc()).all()
    return render_template("recipes/index.html", recipes=recipes, q=q)

@bp.get("/recipes/new")
def recipes_new():
    ingredients = Ingredient.query.order_by(Ingredient.name.asc()).all()
    return render_template("recipes/form.html", recipe=None, ingredients=ingredients, selected_ids=set())

@bp.post("/recipes")
def recipes_create():
    title = (request.form.get("title") or "").strip()
    instructions = (request.form.get("instructions") or "").strip()
    img = request.files.get("image")

    if not title:
        flash("Le titre de la recette est requis.", "danger")
        return redirect(url_for("main.recipes_new"))

    filename = save_upload(img, "recipes")

    recipe = Recipe(title=title, instructions=instructions, image_filename=filename)
    db.session.add(recipe)
    db.session.flush()

    for ing_id in request.form.getlist("ingredients"):
        try:
            iid = int(ing_id)
        except ValueError:
            continue

        qty_raw = request.form.get(f"quantity_{iid}", "").strip()
        qty = float(qty_raw) if qty_raw else None
        if qty is not None and qty < 0:
            qty = None

        db.session.add(RecipeIngredient(recipe_id=recipe.id, ingredient_id=iid, quantity=qty))

    db.session.commit()
    flash("Recette créée 🍽️", "success")
    return redirect(url_for("main.recipes_index"))


@bp.get("/recipes/<int:rid>")
def recipes_show(rid):
    recipe = Recipe.query.get_or_404(rid)
    return render_template("recipes/show.html", recipe=recipe)

@bp.get("/recipes/<int:rid>/edit")
def recipes_edit(rid):
    recipe = Recipe.query.get_or_404(rid)
    ingredients = Ingredient.query.order_by(Ingredient.name.asc()).all()
    selected_ids = {ri.ingredient_id for ri in getattr(recipe, "recipe_ingredients", [])} or {i.id for i in recipe.ingredients}
    return render_template("recipes/form.html", recipe=recipe, ingredients=ingredients, selected_ids=selected_ids)

@bp.post("/recipes/<int:rid>")
def recipes_update(rid):
    recipe = Recipe.query.get_or_404(rid)

    title = (request.form.get("title") or "").strip()
    instructions = (request.form.get("instructions") or "").strip()
    img = request.files.get("image")

    if not title:
        flash("Le titre est requis.", "danger")
        return redirect(url_for("main.recipes_edit", rid=rid))

    if img and img.filename:
        filename = save_upload(img, "recipes")
        if filename:
            recipe.image_filename = filename

    recipe.title = title
    recipe.instructions = instructions

    RecipeIngredient.query.filter_by(recipe_id=recipe.id).delete()

    for ing_id in request.form.getlist("ingredients"):
        try:
            iid = int(ing_id)
        except ValueError:
            continue

        qty_raw = (request.form.get(f"quantity_{iid}") or "").strip()
        try:
            qty = float(qty_raw) if qty_raw != "" else None
        except ValueError:
            qty = None
        if qty is not None and qty < 0:
            qty = None

        db.session.add(RecipeIngredient(recipe_id=recipe.id, ingredient_id=iid, quantity=qty))

    db.session.commit()
    flash("Recette mise à jour ✅", "success")
    return redirect(url_for("main.recipes_show", rid=recipe.id))

# --------- Shopping Lists ----------
@bp.get("/shopping-lists")
def shopping_lists_index():
    lists = ShoppingList.query.order_by(ShoppingList.created_at.desc()).all()
    return render_template("shopping_lists/index.html", lists=lists)

@bp.get("/shopping-lists/new")
def shopping_lists_new():
    recipes = Recipe.query.order_by(Recipe.title.asc()).all()
    return render_template("shopping_lists/form.html", recipes=recipes)

@bp.post("/shopping-lists")
def shopping_lists_create():
    title = (request.form.get("title") or "").strip()
    recipe_ids = request.form.getlist("recipes")

    if not title:
        flash("Le titre de la liste est requis.", "danger")
        return redirect(url_for("main.shopping_lists_new"))
    if not recipe_ids:
        flash("Sélectionne au moins une recette.", "warning")
        return redirect(url_for("main.shopping_lists_new"))

    sl = ShoppingList(title=title)
    db.session.add(sl)
    db.session.flush()

    recs = Recipe.query.filter(Recipe.id.in_(recipe_ids)).all()
    for r in recs:
        db.session.add(ShoppingListRecipe(shopping_list_id=sl.id, recipe_id=r.id))

    totals = {}
    unknown = set()

    for r in recs:
        for ri in r.recipe_ingredients:
            iid = ri.ingredient_id
            if ri.quantity is None:
                unknown.add(iid)
                totals.pop(iid, None)
            else:
                if iid not in unknown:
                    totals[iid] = totals.get(iid, 0.0) + float(ri.quantity)

    all_iids = sorted(set(totals.keys()) | unknown)
    for iid in all_iids:
        qty = None if iid in unknown else round(totals[iid], 3)
        db.session.add(ShoppingListItem(shopping_list_id=sl.id, ingredient_id=iid, quantity=qty, checked=False))

    db.session.commit()
    flash("Liste de courses créée 🛒", "success")
    return redirect(url_for("main.shopping_lists_show", sid=sl.id))


@bp.get("/shopping-lists/<int:sid>")
def shopping_lists_show(sid):
    sl = ShoppingList.query.get_or_404(sid)
    items = sorted(sl.items, key=lambda it: it.ingredient.name.lower())
    return render_template("shopping_lists/show.html", sl=sl, items=items)

@bp.post("/shopping-lists/<int:sid>/toggle/<int:item_id>")
def shopping_lists_toggle_item(sid, item_id):
    sl = ShoppingList.query.get_or_404(sid)
    item = ShoppingListItem.query.get_or_404(item_id)
    if item.shopping_list_id != sl.id:
        return jsonify({"ok": False, "error": "Item hors de la liste"}), 400
    item.checked = not item.checked
    db.session.commit()
    return jsonify({"ok": True, "checked": item.checked})

@bp.post("/shopping-lists/<int:sid>/regenerate")
def shopping_lists_regenerate(sid):
    sl = ShoppingList.query.get_or_404(sid)

    links = sl.recipes
    recs = [lnk.recipe for lnk in links]

    totals = {}
    unknown = set()

    for r in recs:
        for ri in r.recipe_ingredients:
            iid = ri.ingredient_id
            if ri.quantity is None:
                unknown.add(iid)
                totals.pop(iid, None)
            else:
                if iid not in unknown:
                    totals[iid] = totals.get(iid, 0.0) + float(ri.quantity)

    ShoppingListItem.query.filter_by(shopping_list_id=sl.id).delete()
    all_iids = sorted(set(totals.keys()) | unknown)
    for iid in all_iids:
        qty = None if iid in unknown else round(totals[iid], 3)
        db.session.add(ShoppingListItem(shopping_list_id=sl.id, ingredient_id=iid, quantity=qty, checked=False))

    db.session.commit()
    flash("Liste régénérée à partir des recettes liées.", "success")
    return redirect(url_for("main.shopping_lists_show", sid=sl.id))

@bp.get("/api/ingredients")
def api_ingredients():
    q = (request.args.get("q") or "").strip()
    query = Ingredient.query
    if q:
        query = query.filter(Ingredient.name.ilike(f"%{q}%"))
    items = query.order_by(Ingredient.name.asc()).limit(100).all()
    return jsonify([
        {"id": ing.id, "name": ing.name, "unit": getattr(ing, "unit", None), "image_url": ing.image_url()}
        for ing in items
    ])
