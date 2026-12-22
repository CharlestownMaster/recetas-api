import argparse
import os
import openpyxl
import requests
from dotenv import load_dotenv

load_dotenv()

API_URL = os.getenv("FASTAPI_BASE_URL").rstrip("/")
EXCEL_PATH = os.getenv("RECETAS_EXCEL_PATH", "plantilla_carga_recetas.xlsx")
API_EMAIL = os.getenv("RECETAS_API_EMAIL", "").strip()
API_PASSWORD = os.getenv("RECETAS_API_PASSWORD", "").strip()


def normalize_key(text: str | None) -> str:
    """Normalize whitespace and casing for case-insensitive matching."""
    if not text:
        return ""
    return " ".join(str(text).strip().lower().split())


def login_and_get_token(session: requests.Session, email: str, password: str) -> str:
    """Obtain a JWT from POST /users/login/."""
    resp = session.post(
        f"{API_URL}/users/login/",
        json={"email": email, "password_in": password},
        timeout=15,
    )
    resp.raise_for_status()
    token = (resp.json() or {}).get("access_token", "").strip()
    if not token:
        raise RuntimeError("API did not return an access_token.")
    return token


def load_catalogs(session: requests.Session) -> tuple[dict[str, int], dict[str, int]]:
    """
    Query GET /categories/ and GET /units/ from the API and build lookup maps:
    - categories_map: {"carnes y aves": 2, "horno": 9, ...}
    - units_map: {"gramo": 1, "gr": 1, "unidad": 8, "ud": 8, ...}
    """
    resp_cat = session.get(f"{API_URL}/categories/", timeout=10)
    resp_cat.raise_for_status()
    categories_map: dict[str, int] = {}
    for cat in resp_cat.json().get("categories", []):
        categories_map[normalize_key(cat["name"])] = cat["id"]
        categories_map[normalize_key(cat["slug"])] = cat["id"]

    resp_units = session.get(f"{API_URL}/units/", timeout=10)
    resp_units.raise_for_status()
    units_map: dict[str, int] = {}
    for u in resp_units.json().get("units", []):
        if u.get("name"):
            units_map[normalize_key(u["name"])] = u["id"]
        if u.get("abbreviation"):
            units_map[normalize_key(u["abbreviation"])] = u["id"]
    return categories_map, units_map


def parse_excel(
    excel_path: str,
    categories_map: dict[str, int],
    units_map: dict[str, int],
) -> list[dict]:
    """
    Read the 'Recetas' and 'Ingredientes' sheets and build payloads
    ready to send to POST /recipes/.
    """
    wb = openpyxl.load_workbook(excel_path, data_only=True)
    ws_recetas = wb["Recetas"]
    ws_ing = wb["Ingredientes"]

    # 1. Group ingredients by recipe_key
    ingredients_by_key: dict[str, list[dict]] = {}
    for row_idx, row in enumerate(ws_ing.iter_rows(min_row=2, values_only=True), start=2):
        recipe_key, name, quantity, unit_raw, notes = (list(row) + [None] * 5)[:5]
        if not recipe_key and not name:
            continue
        if not recipe_key or not name:
            print(f"[WARN Ingredients row {row_idx}] Missing recipe_key or name. Row skipped.")
            continue
        key = str(recipe_key).strip()
        unit_id = None
        if unit_raw:
            unit_id = units_map.get(normalize_key(str(unit_raw)))
            if unit_id is None:
                print(
                    f"[WARN Ingredients row {row_idx}] Unit '{unit_raw}' not recognized; "
                    "will be imported without unit."
                )
        qty_val = float(quantity) if quantity not in (None, "") else None
        ingredients_by_key.setdefault(key, []).append({
            "name": str(name).strip(),
            "quantity": qty_val,
            "unit_id": unit_id,
            "notes": str(notes).strip() if notes else None,
            "sort_order": len(ingredients_by_key.get(key, [])) + 1,
        })

    # 2. Read each recipe and attach its ingredients
    payloads: list[dict] = []
    for row_idx, row in enumerate(ws_recetas.iter_rows(min_row=2, values_only=True), start=2):
        recipe_key, title, description, instructions, prep_time, servings, categories_raw = (
            list(row) + [None] * 7
        )[:7]
        if not recipe_key and not title:
            continue
        if not recipe_key or not title or not instructions:
            print(
                f"[ERROR Recipes row {row_idx}] Missing required fields "
                "(recipe_key, title, or instructions)."
            )
            continue
        key = str(recipe_key).strip()

        category_ids: list[int] = []
        if categories_raw:
            for part in str(categories_raw).split(","):
                cat_id = categories_map.get(normalize_key(part))
                if cat_id and cat_id not in category_ids:
                    category_ids.append(cat_id)
                elif part.strip():
                    print(
                        f"[WARN Recipes row {row_idx}] Category '{part.strip()}' "
                        "not found in the API."
                    )

        payload = {
            "title": str(title).strip(),
            "description": str(description).strip() if description else None,
            "instructions": str(instructions).strip(),
            "prep_time": int(prep_time) if prep_time not in (None, "") else None,
            "servings": int(servings) if servings not in (None, "") else None,
            "category_ids": category_ids,
            "ingredients": ingredients_by_key.get(key, []),
        }
        payloads.append(payload)

    wb.close()
    return payloads


def upload_recipes(payloads: list[dict], session: requests.Session, token: str) -> None:
    """Send each recipe to POST /recipes/ using Bearer auth and print the result."""
    headers = {"Authorization": f"Bearer {token}"}
    ok_count = 0
    for item in payloads:
        resp = session.post(f"{API_URL}/recipes/", json=item, headers=headers, timeout=10)
        if resp.status_code == 401:
            raise RuntimeError("Token expired or invalid (401). Provide a new JWT.")
        if resp.status_code in (200, 201):
            created = resp.json()
            ok_count += 1
            print(f"[OK] Imported: '{created['title']}' (Assigned ID: {created['id']})")
        else:
            print(f"[FAILED] '{item['title']}' -> HTTP {resp.status_code}: {resp.text}")

    print(f"\nSummary: {ok_count} of {len(payloads)} recipes imported successfully.")


def resolve_token(session: requests.Session, cli_token: str, allow_login: bool) -> str:
    token = (cli_token or os.getenv("RECETAS_API_TOKEN", "")).strip()
    if token:
        return token
    if allow_login and API_EMAIL and API_PASSWORD:
        return login_and_get_token(session, API_EMAIL, API_PASSWORD)
    raise SystemExit(
        "Missing token: pass --token, set RECETAS_API_TOKEN, or use --login with credentials in .env."
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Import recipes from Excel into RecetasAPI.")
    parser.add_argument("--token", default="", help="Existing Bearer JWT")
    parser.add_argument("--file", default=EXCEL_PATH, help="Path to .xlsx file")
    parser.add_argument(
        "--login",
        action="store_true",
        help="Log in against /users/login/ if no token is provided",
    )
    args = parser.parse_args()

    with requests.Session() as session:
        token = resolve_token(session, args.token, args.login)
        cats, units = load_catalogs(session)
        recetas_listas = parse_excel(args.file, cats, units)
        upload_recipes(recetas_listas, session, token)