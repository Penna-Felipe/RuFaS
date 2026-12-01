"""Configuração das categorias animais suportadas pelo NRC."""

from RUFAS.biophysical.animal.data_types.animal_combination import (
    AnimalCombination,
)


SUPPORTED_CATEGORIES = (
    AnimalCombination.LAC_COW,
    AnimalCombination.GROWING,
    AnimalCombination.CLOSE_UP,
    AnimalCombination.GROWING_AND_CLOSE_UP,
)


def requires_lactation_constraints(
    animal_combination: AnimalCombination,
) -> bool:
    """Verifica se a categoria utiliza todas as restrições energéticas."""

    if animal_combination not in SUPPORTED_CATEGORIES:
        raise ValueError(
            f"Categoria animal não suportada: {animal_combination}"
        )

    return animal_combination is AnimalCombination.LAC_COW


def get_energy_cases(
    animal_combination: AnimalCombination,
) -> tuple[str, ...]:
    """Retorna os casos energéticos aplicáveis à categoria."""

    if requires_lactation_constraints(animal_combination):
        return ("maintenance", "lactation", "growth")

    return ("not_applicable",)