# L’essentiel du jour

[Lire le journal en ligne](https://vachetvirginie.github.io/Actus/)

Une mémoire de notre époque en cinq rubriques : politique française, géopolitique, tech, écologie et politique européenne. Python 3.12, JSON et HTML statique ; Gemini rédige uniquement les sujets sélectionnés par le script.

1. Créer un dépôt GitHub indépendant (public avec GitHub Free), y pousser ces fichiers sur la branche `main`.
2. Dans **Settings → Secrets and variables → Actions**, ajouter le seul secret `GEMINI_API_KEY`, obtenu sur [Google AI Studio](https://aistudio.google.com/). L’accès gratuit dépend du modèle, du pays et des quotas du compte ; sept secondes entre appels ne garantissent pas la disponibilité. La variable facultative `GEMINI_MODEL` impose un modèle. Sans cette variable, le script vérifie les modèles accessibles à la clé : il utilise `gemini-2.5-flash` si disponible, sinon le premier remplaçant accessible parmi `gemini-3.5-flash-lite`, `gemini-3.1-flash-lite` et `gemini-2.5-flash-lite`. La liste est déterministe et n’est jamais choisie par le LLM. Si un modèle reste listé mais renvoie 404 à la génération, le script essaie le prochain remplaçant accessible, sans retenter le modèle refusé. Cette vérification ne teste pas le quota de génération. Voir les [dépréciations Gemini](https://ai.google.dev/gemini-api/docs/deprecations).
3. Dans **Settings → Pages → Source**, choisir **GitHub Actions**. Le workflow publie le contenu de `docs/` et conserve `data/` et `docs/` sur `main`. Ce choix corrige une contrainte du cahier des charges : les [commits avec `GITHUB_TOKEN` ne déclenchent pas une publication depuis une branche](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site). Aucun deuxième secret n’est nécessaire.
4. Dans **Actions → Journal quotidien → Run workflow**, lancer sur `main`, puis consulter l’URL affichée dans le déploiement. Le journal est ensuite lancé à **8 h et 18 h, heure de Paris**, avec adaptation automatique à l’heure d’été et les éventuels retards de GitHub. Un lancement manuel recherche aussi de nouveaux sujets ; cocher `render_only` régénère uniquement le site sans réseau ni Gemini. Si GitHub désactive les cron d’un dépôt public inactif, les [réactiver dans Actions](https://docs.github.com/en/actions/using-workflows/events-that-trigger-workflows#schedule).

Le score vaut `3 × nombre de médias distincts + nombre d’articles observés dans les cinq premières positions des flux`. Les reprises sont dédoublonnées par URL canonique ; un article présent dans plusieurs flux ne compte qu’une fois et un même média ne crée jamais plusieurs voix.
Un sujet doit être repris par au moins **deux médias distincts** (`MIN_MEDIA = 2`). Les formats explicitement repérés comme éditos, opinions, tribunes, bons plans, tests produits et recommandations personnelles sont exclus avant regroupement. Le tri utilise ensuite le nombre de médias, puis le score ; les trois groupes les plus repris par rubrique et par passage constituent la sélection maximale, jamais un quota à remplir. Les groupes déjà publiés ne sont pas remplacés par des sujets moins bien classés pour remplir les places.
Modifier les **37 URL** de `sources.json` pour changer les flux ; `PER_RUBRIQUE = 3` dans `scripts/build.py` règle la sélection maximale par rubrique et par passage. Les cinq rubriques restent visibles même si aucune fiche n’a été retenue.

```python
# Le LLM ne participe pas à la sélection.
selection = [g for g in groupes_tries if g.sources_count >= MIN_MEDIA][:PER_RUBRIQUE]
```

Les flux ajoutés et testés incluent France 24, RFI, 20 Minutes, Al Jazeera, Courrier international, Frandroid, 01net, ZDNet, Ars Technica, BBC Tech, Reporterre, Vert, Politico et Euronews. Le flux Ouest-France politique qui renvoyait 404 a été remplacé. Les URL restent modifiables ; un flux devenu inaccessible est ignoré avec un log. Les liens externes repris par Hacker News sont attribués à leur média d’origine pour ne pas fabriquer une seconde voix.

La méthode mesure la couverture médiatique, pas une importance universelle ni une vérité : les rédactions peuvent partager les mêmes dépêches. Le regroupement lexical ne traduit pas l’anglais et peut manquer des rapprochements ou en créer d’imparfaits. À données identiques et ordre de flux identique, la sélection est reproductible. Les exclusions par URL et intitulé sont des heuristiques explicites : elles ne détectent pas tous les formats éditoriaux ni tous les événements importants. Le nombre de médias et le score sont affichés pour rendre la sélection vérifiable ; ils mesurent la reprise observée, pas la valeur historique d’un sujet. Les médias connus sont normalisés par domaine ; pour un nouveau domaine, son nom d’hôte identifie la source.

Les titres visent 55 à 65 caractères. Si un titre dépasse 70 caractères, le script le raccourcit au dernier mot complet avec `…`, sans supprimer la fiche ni modifier son résumé. Un mot unique dépassant la limite est coupé à 69 caractères avec `…`.

Chaque passage collecte les trente dernières heures. Le matin et le soir alimentent **le même journal** : les nouvelles fiches s’ajoutent aux précédentes. Un sujet déjà publié au cours des sept derniers jours est reconnu par ses liens, ou par une similarité lexicale d’au moins 0,5 avec deux mots communs. Les nouvelles reprises complètent ses preuves et son score **sans appel à Gemini** et sans réécrire son texte ; un sujet différent retenu reçoit une nouvelle fiche. Les textes restent des instantanés datés : une évolution du même événement peut être rapprochée du sujet existant plutôt que rédigée à nouveau. Ce rapprochement peut fusionner ou séparer des sujets imparfaitement, surtout entre langues différentes. Les rubriques spécialisées Écologie et Politique européenne sont examinées en premier pour éviter de les absorber systématiquement dans Géopolitique. Un sujet commun n’est publié qu’une fois.

La date et le passage (matin ou soir) sont enregistrés pour les nouvelles fiches. Une relance avec les mêmes articles ne produit ni doublon ni nouvelle rédaction. Les articles déjà observés ne gonflent pas le score au passage suivant. Les fiches retirées restent dans la mémoire avec leur statut et leur motif ; leur URL explique le retrait et elles ne figurent plus dans les archives. Leurs identifiants ne sont pas réutilisés.

La collecte, le regroupement, le score, les rubriques et les exports ne consomment pas Gemini. Avec cinq rubriques, deux passages et trois groupes maximum, le plafond est de **30 nouvelles fiches par jour hors lancements manuels** ; les doublons et les filtres réduisent le nombre réel. Une rédaction utilise au plus huit titres et résumés ; les tentatives après erreurs peuvent augmenter le nombre de requêtes. Les journaux Actions indiquent les jetons d’entrée, de réponse et de raisonnement lorsque Gemini fournit ces compteurs. Le [palier gratuit](https://aistudio.google.com/docs/models/gemini-3.5-flash-lite#pricing) et les [quotas réels du projet](https://aistudio.google.com/docs/rate-limits) dépendent du modèle et du compte.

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

Références : [Gemini generateContent](https://ai.google.dev/api/generate-content), [horaires GitHub Actions et fuseaux](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax#onschedule), [déploiement GitHub Pages par workflow](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages), [feedparser](https://pypi.org/project/feedparser/).

Sur chaque fiche, **Exporter pour TikTok** ouvre un aperçu de cinq PNG verticaux de 1080 × 1920 pixels : couverture, faits, contexte, suite, puis « À retenir » et sources. Téléchargez le ZIP ou les images à l’unité ; le partage natif est proposé si le navigateur le permet. Importez ensuite les fichiers 01 à 05 dans TikTok. Les images sont créées sur l’appareil, sans API supplémentaire, adresse du site ni pied de page. Le repère de slide apparaît uniquement en haut. Le texte est ajusté à l’espace disponible sans supprimer de phrase ; un texte trop long pour rester lisible bloque l’export avec une explication.

Le lien de marque utilise son texte visible pour son nom accessible, avec « accueil » ajouté hors affichage, conformément au [critère RGAA 6.1](https://accessibilite.numerique.gouv.fr/methode/criteres-et-tests/#6.1). La fenêtre d’export repose sur un dialogue HTML natif : fermeture par Échap, retour du focus au bouton et alternatives textuelles des images.
