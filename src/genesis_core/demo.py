"""Démo manuelle avec 3 requêtes utilisateur réalistes."""

from __future__ import annotations

from pprint import pprint

from genesis_core.llm_agent import DroneMissionExtractionAgent


EXAMPLES = [
    "Je veux un drone quadrirotor pour filmer de l'immobilier pendant 28 minutes avec une caméra de 1.2 kg, budget max 2200 euros et priorité stabilité au vent.",
    "Conçois un drone de livraison urbaine, charge utile 2 kg, autonomie cible 18 min, niveau sonore bas, coût de fabrication minimal.",
    "J'ai besoin d'un drone d'inspection industrielle en intérieur: très maniable, 15 minutes minimum, masse totale la plus faible possible, sécurité prioritaire.",
]


def main() -> None:
    agent = DroneMissionExtractionAgent()
    for index, prompt in enumerate(EXAMPLES, start=1):
        print(f"\n--- Requête {index} ---")
        print(prompt)
        spec = agent.parse(prompt)
        pprint(spec.model_dump())


if __name__ == "__main__":
    main()
