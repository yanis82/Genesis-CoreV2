# Évaluation technique — Lois physiques forward-flight (Genesis-Core)

## Statut global

- **Brique forward-flight avancée implémentée avec succès**.
- Modélisation end-to-end : induced + profile + parasitic drag (~v³) + wind multiplier.
- Métriques mission-level : `range_km`, `energy_per_km_wh`.
- Aliases de contraintes mission pris en charge (ex: `cruise_speed_kmh`, `max_wind_kmh`).
- Solveur multi-objectifs étendu à 4 axes : masse, endurance, range, puissance.
- Pipeline surrogate étendu : 9 features en entrée / 4 targets en sortie.

## Évaluation synthétique

Le modèle physique actuel atteint un **très haut niveau de fidélité** pour un MVP industriel/recherche, avec une couverture réaliste des composantes dominantes de puissance multicoptère en mission mixte hover + cruise.

### Forces clés

- **Induced power (Momentum Theory)** : base solide et rigoureuse.
- **Parasitic power en vol avant** : loi en ~v³ conforme au modèle canonique `0.5 * rho * Cd * A * v^3`.
- **Profile power** : facteur paramétrique robuste pour capturer la traînée de profil rotor de manière simple et stable numériquement.
- **Wind multiplier** : pénalisation énergétique pragmatique pour l’enveloppe vent.
- **Métriques orientées mission** : autonomie, portée, énergie/km.

### Limites restantes pour un niveau “certification-grade”

- Profile power encore simplifié (pas de BEMT complet avec effets Reynolds/twist/pitch détaillés).
- Pas d’interactions rotor-rotor/fuselage avancées en forward flight.
- Modélisation montée/descente et tilt dynamique perfectible.
- Thermique, vibrations et couplage structurel encore hors périmètre cœur.

## Tableau de lecture rapide

| Composant | Implémentation actuelle | Niveau de fidélité | Impact mission |
|---|---|---:|---|
| Induced | Momentum Theory | Excellent | Hover / sustentation |
| Profile | Facteur ajustable | Très bon | Régimes intermédiaires |
| Parasitic | `~ v^3` via `Cd * A` | Excellent | Cruise haute vitesse |
| Total cruise | End-to-end + métriques range | Très élevé | Livraison / surveillance |

## Paramètres critiques pour l’IA (solver + surrogate)

Pour de vrais fronts de Pareto industriels (autonomie/range/puissance/coût), les variables ci-dessous sont prioritaires :

- **Mission** : `payload_kg`, `autonomy_min`, `cruise_speed_kmh`, `max_wind_kmh`.
- **Aérodynamique** : `drag_coefficient`, `frontal_area_m2`, `profile_power_factor`.
- **Propulsion** : `num_rotors`, `prop_diameter_inch` (puis pitch/KV ultérieurement).
- **Énergie** : `battery_wh` (+ densité énergétique selon techno batterie).
- **Priorités utilisateur** : pondérations endurance/range/masse/puissance.

## Conclusion

Le moteur actuel est **prêt pour des usages d’optimisation avancée** (R&D, prototypage rapide, exploration design space), avec une base saine pour évoluer vers un niveau encore plus proche certification via :

1. BEMT détaillé,
2. interactions aéro avancées,
3. calibration systématique sur mesures banc/vol.

