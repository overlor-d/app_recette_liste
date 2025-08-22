from flask import (
    Blueprint, render_template, request, redirect, url_for, flash, jsonify, send_from_directory, current_app
)
from .models import db, Ingredient, Recipe
from .utils import save_upload
import os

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
    ing = Ingredient(name=name, image_filename=filename)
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
    img = request.files.get("image")
    if not name:
        return jsonify({"ok": False, "error": "Le nom est requis"}), 400
    existing = Ingredient.query.filter_by(name=name).first()
    if existing:
        return jsonify({"ok": True, "exists": True, "ingredient": {
            "id": existing.id, "name": existing.name, "image_url": existing.image_url()
        }})
    filename = save_upload(img, "ingredients")
    ing = Ingredient(name=name, image_filename=filename)
    db.session.add(ing)
    db.session.commit()
    return jsonify({"ok": True, "ingredient": {
        "id": ing.id, "name": ing.name, "image_url": ing.image_url()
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
    return render_template("recipes/form.html", recipe=None, ingredients=ingredients)

@bp.post("/recipes")
def recipes_create():
    title = (request.form.get("title") or "").strip()
    instructions = (request.form.get("instructions") or "").strip()
    img = request.files.get("image")
    ingredient_ids = request.form.getlist("ingredients")

    if not title:
        flash("Le titre de la recette est requis.", "danger")
        return redirect(url_for("main.recipes_new"))

    filename = save_upload(img, "recipes")
    recipe = Recipe(title=title, instructions=instructions, image_filename=filename)

    # Lier ingrédients
    if ingredient_ids:
        selected = Ingredient.query.filter(Ingredient.id.in_(ingredient_ids)).all()
        recipe.ingredients = selected

    db.session.add(recipe)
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
    selected_ids = {i.id for i in recipe.ingredients}
    return render_template("recipes/form.html", recipe=recipe, ingredients=ingredients, selected_ids=selected_ids)

@bp.post("/recipes/<int:rid>")
def recipes_update(rid):
    recipe = Recipe.query.get_or_404(rid)
    title = (request.form.get("title") or "").strip()
    instructions = (request.form.get("instructions") or "").strip()
    img = request.files.get("image")
    ingredient_ids = request.form.getlist("ingredients")

    if not title:
        flash("Le titre est requis.", "danger")
        return redirect(url_for("main.recipes_edit", rid=rid))

    if img and img.filename:
        filename = save_upload(img, "recipes")
        if filename:
            recipe.image_filename = filename

    recipe.title = title
    recipe.instructions = instructions
    recipe.ingredients = []
    if ingredient_ids:
        selected = Ingredient.query.filter(Ingredient.id.in_(ingredient_ids)).all()
        recipe.ingredients = selected

    db.session.commit()
    flash("Recette mise à jour ✅", "success")
    return redirect(url_for("main.recipes_show", rid=recipe.id))
