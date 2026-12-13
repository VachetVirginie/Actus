# L’essentiel du jour

[Lire le journal en ligne](https://vachetvirginie.github.io/Actus/)

Un journal quotidien en fiches : politique française, géopolitique et tech. Python 3.12, JSON et HTML statique ; Gemini rédige uniquement les sujets sélectionnés par le script.

1. Créer un dépôt GitHub indépendant (public avec GitHub Free), y pousser ces fichiers sur la branche `main`.
2. Dans **Settings → Secrets and variables → Actions**, ajouter le seul secret `GEMINI_API_KEY`, obtenu sur [Google AI Studio](https://aistudio.google.com/). L’accès gratuit dépend du modèle, du pays et des quotas du compte ; sept secondes entre appels ne garantissent pas la disponibilité. La variable facultative `GEMINI_MODEL` impose un modèle. Sans cette variable, le script vérifie les modèles accessibles à la clé : il utilise `gemini-2.5-flash` si disponible, sinon le premier remplaçant accessible parmi `gemini-3.5-flash-lite`, `gemini-3.1-flash-lite` et `gemini-2.5-flash-lite`. La liste est déterministe et n’est jamais choisie par le LLM. Si un modèle reste listé mais renvoie 404 à la génération, le script essaie le prochain remplaçant accessible, sans retenter le modèle refusé. Cette vérification ne teste pas le quota de génération. Voir les [dépréciations Gemini](https://ai.google.dev/gemini-api/docs/deprecations).
3. Dans **Settings → Pages → Source**, choisir **GitHub Actions**. Le workflow publie le contenu de `docs/` et conserve `data/` et `docs/` sur `main`. Ce choix corrige une contrainte du cahier des charges : les [commits avec `GITHUB_TOKEN` ne déclenchent pas une publication depuis une branche](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site). Aucun deuxième secret n’est nécessaire.
4. Dans **Actions → Journal quotidien → Run workflow**, lancer sur `main`, puis consulter l’URL affichée dans le déploiement. Le journal est ensuite lancé à 17 h UTC (18 h à Paris en hiver, 19 h en été), avec les éventuels retards de GitHub. Si GitHub désactive les cron d’un dépôt public inactif, les [réactiver dans Actions](https://docs.github.com/en/actions/using-workflows/events-that-trigger-workflows#schedule).

Le score vaut `3 × nombre de médias distincts + nombre d’articles dans les cinq premières positions des flux`.
Un sujet doit être repris par au moins **deux médias distincts** (`MIN_MEDIA = 2`). Les formats explicitement repérés comme éditos, opinions, tribunes, bons plans, tests produits et recommandations personnelles sont exclus avant regroupement. Le tri utilise ensuite le nombre de médias, puis le score ; trois fiches par rubrique constituent un maximum, jamais un quota à remplir.
Modifier les quinze URL dans `sources.json` pour changer les flux ; `PER_RUBRIQUE = 3` dans `scripts/build.py` règle le nombre maximal de fiches par rubrique.

```python
# Le LLM ne participe pas à la sélection.
selection = [g for g in groupes_tries if g.sources_count >= MIN_MEDIA][:PER_RUBRIQUE]
```

Contrôle des sources à la livraison : quatorze flux sur quinze répondent avec du RSS valide. L’adresse politique Ouest-France configurée renvoie HTTP 404 et est ignorée ; la [page RSS officielle](https://www.ouest-france.fr/services/rss/) propose un flux Monde-France plus large, modifiable dans `sources.json` si souhaité. Les autres flux peuvent aussi devenir indisponibles avec le temps.

La méthode mesure la couverture médiatique, pas une importance universelle ni une vérité : les rédactions peuvent partager les mêmes dépêches. Le regroupement lexical ne traduit pas l’anglais et peut manquer des rapprochements ou en créer d’imparfaits. À données identiques et ordre de flux identique, la sélection est reproductible. Les exclusions par URL et intitulé sont des heuristiques explicites : elles ne détectent pas tous les formats éditoriaux ni tous les événements importants. Le nombre de médias et le score sont affichés pour rendre la sélection vérifiable ; ils mesurent la reprise observée, pas la valeur historique d’un sujet. Les médias connus sont normalisés par domaine ; pour un nouveau domaine, son nom d’hôte identifie la source.

Les titres visent 55 à 65 caractères. Si un titre dépasse 70 caractères, le script le raccourcit au dernier mot complet avec `…`, sans supprimer la fiche ni modifier son résumé. Un mot unique dépassant la limite est coupé à 69 caractères avec `…`.

Les fiches sont datées à Paris. Un jour déjà représenté dans `data/fiches.json` est seulement rendu à nouveau, sans réseau ni clé. En cas de succès partiel, ce comportement conserve l’édition partielle. Les fiches retirées restent dans la mémoire avec leur statut et leur motif ; leur URL explique le retrait et elles ne figurent plus dans les archives. Leurs identifiants ne sont pas réutilisés. Si aucune fiche ne peut être produite, le workflow échoue explicitement et conserve la mémoire.

Pour travailler localement :

```sh
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python scripts/build.py --render-only
python3 -m http.server 8000 --directory docs
```

`--render-only` fonctionne aussi sans installer feedparser. La génération complète nécessite `GEMINI_API_KEY` dans l’environnement. Ne jamais placer la clé dans un fichier versionné. Seuls les titres et résumés RSS sélectionnés sont transmis à Gemini ; la neutralité et l’exactitude ne peuvent pas être garanties par le seul prompt. Les liens permettent de vérifier chaque fiche.

Identité visuelle : **LE — L’Essentiel**, sigle géométrique SVG original, vert pétrole `#075b50`, ivoire et chartreuse. La grille d’accueil s’étend jusqu’à 1 200 px et la lecture des fiches reste limitée à 720 px ; les deux vues sont adaptées au mobile. CSS et SVG sont intégrés aux pages, sans requête vers une police ou une image externe. Le thème reste clair, y compris si le système utilise le mode sombre.

Choix d’accessibilité : HTML sémantique, titres hiérarchisés, langue française, lien d’évitement, focus visible, contrastes du thème clair et mise en page sans largeur minimale. Ces dispositions visent les critères [RGAA 3.2, 8.3, 8.6, 9.1, 10.4, 10.7, 10.11 et 12.7](https://accessibilite.numerique.gouv.fr/methode/criteres-et-tests/), sans constituer un audit de conformité. Les textes et les attributs sont échappés avec `html.escape` ; les URL doivent aussi utiliser HTTP(S).

Références : [Gemini generateContent](https://ai.google.dev/api/generate-content), [déploiement GitHub Pages par workflow](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages), [feedparser](https://pypi.org/project/feedparser/).

Sur chaque fiche, **Exporter pour TikTok** ouvre un aperçu de cinq PNG verticaux de 1080 × 1920 pixels : couverture, faits, contexte, suite, puis « À retenir » et sources. Téléchargez le ZIP ou les images à l’unité ; le partage natif est proposé si le navigateur le permet. Importez ensuite les fichiers 01 à 05 dans TikTok. Les images sont créées sur l’appareil, sans API supplémentaire, adresse du site ni pied de page. Le repère de slide apparaît uniquement en haut. Le texte est ajusté à l’espace disponible sans supprimer de phrase ; un texte trop long pour rester lisible bloque l’export avec une explication.

Le lien de marque utilise son texte visible pour son nom accessible, avec « accueil » ajouté hors affichage, conformément au [critère RGAA 6.1](https://accessibilite.numerique.gouv.fr/methode/criteres-et-tests/#6.1). La fenêtre d’export repose sur un dialogue HTML natif : fermeture par Échap, retour du focus au bouton et alternatives textuelles des images.
