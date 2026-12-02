import random
import pandas as pd
from recombee_api_client.api_client import RecombeeClient, Region
from recombee_api_client.api_requests import (
    AddDetailView,
    Batch,
    RecommendItemsToUser,
)
from recombee_api_client.exceptions import APIException

# Configurare credentiale Recombee
DB_NAME = 'universitatea-nationala-de-stiinte-si-tehnologie-politeh-dev'
PRIVATE_TOKEN = '784IOGAPV9v4xweXdVrU5ujg8XbzRV5nK35b9Dh1wH1TRabfYNKjpSoEsDfOX5Wq'
REGION = Region.EU_WEST

client = RecombeeClient(DB_NAME, PRIVATE_TOKEN, region=REGION)

# Configurare dataset CSV
PATH_DATASET = 'best-selling-manga.csv'

# Configurare generator utilizatori si interactiuni
NUMAR_UTILIZATORI = 20
NUMAR_INTERACTIUNI = 150
DEMO_USER_ID = 'demo_user'
RANDOM_SEED = 42


def load_item_ids():
    """Genereaza ID-urile valide exact in formatul folosit la Lab 03 (manga_1 .. manga_187)."""
    df = pd.read_csv(PATH_DATASET)
    if df.empty:
        raise ValueError(f"Fisierul '{PATH_DATASET}' este gol.")

    item_ids = [f"manga_{index + 1}" for index in range(len(df))]
    print(f"S-au incarcat {len(item_ids)} item_id-uri valide din '{PATH_DATASET}' ({item_ids[0]} .. {item_ids[-1]}).")
    return item_ids


def generate_interactions(item_ids):
    """
    Genereaza o lista de tupluri (user_id, item_id) pentru AddDetailView.
    Include utilizatori sintetici + un utilizator demonstrativ cu cateva vizualizari initiale.
    """
    rng = random.Random(RANDOM_SEED)
    users = [f"user_{i:03d}" for i in range(1, NUMAR_UTILIZATORI + 1)]
    interactions = []

    # Cateva vizualizari initiale pentru utilizatorul demonstrativ (manga_1, manga_2, manga_3)
    seed_items = item_ids[: min(3, len(item_ids))]
    for item_id in seed_items:
        interactions.append((DEMO_USER_ID, item_id))

    # Generare interactiuni aleatorii pe utilizatori si item-uri existente
    for _ in range(NUMAR_INTERACTIUNI):
        user_id = rng.choice(users + [DEMO_USER_ID])
        item_id = rng.choice(item_ids)
        interactions.append((user_id, item_id))

    return interactions


def send_detail_views(interactions):
    """Trimite interactiunile AddDetailView catre Recombee in loturi (Batch) de cate 100."""
    print(f"Se trimit {len(interactions)} interactiuni AddDetailView in Recombee...")
    requests = []

    for user_id, item_id in interactions:
        # cascade_create=True creeaza automat utilizatorul daca nu exista deja
        requests.append(AddDetailView(user_id, item_id, cascade_create=True))

        if len(requests) == 100:
            client.send(Batch(requests))
            requests = []
            print("S-a trimis un lot de 100 interactiuni...")

    if requests:
        client.send(Batch(requests))
        print(f"S-a trimis ultimul lot de {len(requests)} interactiuni.")

    print("Toate interactiunile AddDetailView au fost trimise cu succes!")


def get_recommendations_for_user(user_id, count=5, scenario=None):
    """Apeleaza RecommendItemsToUser pentru un utilizator si afiseaza rezultatele."""
    print(f"\nSe cer {count} recomandari pentru utilizatorul '{user_id}'...")
    try:
        params = {
            "user_id": user_id,
            "count": count,
            "cascade_create": True,
            "return_properties": True,
        }
        if scenario:
            params["scenario"] = scenario

        response = client.send(RecommendItemsToUser(**params))
        recs = response.get("recomms", [])

        if not recs:
            print("Nu s-au returnat recomandari (verifica daca exista item-uri in baza).")
            return

        print(f"Recomandari pentru '{user_id}':")
        for idx, rec in enumerate(recs, start=1):
            item_id = rec.get("id")
            values = rec.get("values", {})
            title = values.get("title", "N/A")
            author = values.get("author", "N/A")
            demographic = values.get("demographic", "N/A")
            print(f"  {idx}. itemId={item_id} | {title} ({author}) [{demographic}] -> proprietati={values}")
    except APIException as e:
        print(f"Eroare API la obtinerea recomandarilor: {e}")


if __name__ == "__main__":
    valid_item_ids = load_item_ids()
    interactions = generate_interactions(valid_item_ids)
    send_detail_views(interactions)

    # Testare recomandari pentru utilizatorul demonstrativ
    get_recommendations_for_user(DEMO_USER_ID, count=5)