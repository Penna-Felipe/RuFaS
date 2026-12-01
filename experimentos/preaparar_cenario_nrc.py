import csv
import json
from pathlib import Path


# Localiza a raiz do projeto RuFaS.
ROOT = Path(__file__).resolve().parents[1]

FEED_DIR = ROOT / "input/data/feed"

# Carrega a configuração original de alimentação.
with open(
    FEED_DIR / "example_Midwest_feed.json",
    encoding="utf-8",
) as file:
    feed_config = json.load(file)


# Carrega os identificadores disponíveis na biblioteca NRC.
with open(
    FEED_DIR / "NRC_comp.csv",
    encoding="utf-8-sig",
) as file:
    nrc_ids = {
        int(row["rufas_id"])
        for row in csv.DictReader(file)
    }


# Remove ingredientes que não serão utilizados.
removed_ids = {23, 301, 302}

feed_config["feeds"] = [
    feed
    for feed in feed_config["feeds"]
    if feed["feed_type"] not in removed_ids
]


# Define os preços dos novos ingredientes.
new_feeds = {
    18: 0.80,
    167: 2.60,
    230: 1.50,
    231: 4.00,
}


# Adiciona os ingredientes seguindo a estrutura original.
for feed_id, price in new_feeds.items():

    feed_config["feeds"].append({
        "feed_type": feed_id,
        "purchased_feed_cost": price,
        "buffer": 0.15,
        "runtime_purchase_allowance": 1000.0,
        "advance_purchase_allowance": 1000000.0,
        "planning_cycle_allowance": 1000.0,
    })


# Ordena os ingredientes pelo identificador.
feed_config["feeds"].sort(
    key=lambda feed: feed["feed_type"]
)

# Define os ingredientes disponíveis para cada categoria.
#
# Os percentuais são valores iniciais ilustrativos.
# No modo automático, o otimizador determina as quantidades.

ration_compositions = {

    "calf": {
        202: 50.0,
        216: 50.0,
    },

    "growing": {
        44: 10.0,
        50: 45.0,
        95: 10.0,
        104: 10.0,
        110: 10.0,
        167: 13.0,
        230: 1.0,
        231: 1.0,
    },

    "close_up": {
        44: 5.0,
        50: 40.0,
        95: 15.0,
        104: 10.0,
        110: 15.0,
        167: 13.0,
        230: 1.0,
        231: 1.0,
    },

    "lac_cow": {
        18: 10.0,
        44: 25.0,
        50: 45.0,
        167: 18.0,
        230: 1.0,
        231: 1.0,
    },
}


# Atualiza os ingredientes de cada categoria animal.
for ration in feed_config["rations"]:

    animal_combination = ration["animal_combination"]

    composition = ration_compositions[animal_combination]

    ration["feeds"] = [
        {
            "feed_type": feed_id,
            "ration_percentage": percentage,
        }
        for feed_id, percentage in sorted(
            composition.items()
        )
    ]

# Identificadores cadastrados na configuração.
configured_ids = {
    feed["feed_type"]
    for feed in feed_config["feeds"]
}


# Verifica se todos os ingredientes existem no NRC.
missing_ids = configured_ids - nrc_ids

if missing_ids:
    raise ValueError(
        f"Ingredientes ausentes no NRC: "
        f"{sorted(missing_ids)}"
    )


# Valida os ingredientes de cada categoria animal.
for ration in feed_config["rations"]:

    animal_combination = ration["animal_combination"]

    ration_ids = {
        feed["feed_type"]
        for feed in ration["feeds"]
    }

    missing_ration_ids = ration_ids - configured_ids

    if missing_ration_ids:
        raise ValueError(
            f"Ingredientes não cadastrados para "
            f"{animal_combination}: "
            f"{sorted(missing_ration_ids)}"
        )

    total_percentage = sum(
        feed["ration_percentage"]
        for feed in ration["feeds"]
    )

    if abs(total_percentage - 100.0) > 1e-6:
        raise ValueError(
            f"Percentuais inválidos para "
            f"{animal_combination}: "
            f"{total_percentage}"
        )

    print(
        f"{animal_combination}: "
        f"{len(ration_ids)} ingredientes | "
        f"{total_percentage:.2f}%"
    )

# Define o caminho do arquivo experimental.
output_path = FEED_DIR / "experiment_nrc_feed.json"


# Salva a configuração sem modificar o exemplo original.
with open(
    output_path,
    "w",
    encoding="utf-8",
) as file:
    json.dump(
        feed_config,
        file,
        indent=4,
        ensure_ascii=False,
    )


print("\n--- CONFIGURAÇÃO NRC ---")
print(f"Ingredientes cadastrados: {len(configured_ids)}")
print(f"Ingredientes ausentes: {len(missing_ids)}")
print(f"Arquivo gerado: {output_path}")