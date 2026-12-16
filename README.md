# Articles Orthéa

Fichier lu par l’app Orthéa (L’essentiel) : `orthea/articles.json`.
Articles d’information rédigés par Nuvia Capital. Ce n’est pas un conseil en investissement.

## Titres de l’AMF (automatique)

Chaque nuit vers 3 h (heure de Paris), `.github/workflows/amf.yml` lance `scripts/amf.py` :
il lit les flux RSS « Actualité » et « Alertes et mises en garde » de l’AMF, garde 5 titres
(toujours les 2 dernières alertes, puis les actualités les plus récentes) (rubrique `amf`) et republie `orthea/articles.json` s’ils ont changé.
Les articles rédigés à la main (les autres rubriques) ne sont jamais touchés.

Conditions de l’accord de l’AMF (16/12/2026, réf. E2615616) : titres repris sans modification,
source + date de mise à jour + « ©Autorité des marchés financiers – droits réservés » affichées,
récupération une fois par jour la nuit. Bouton « Run workflow » (onglet Actions) pour le lancer à la main.
