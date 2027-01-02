#!/usr/bin/env python3
"""Améliore scripts/build.py (v1). Tout est appliqué, ou rien."""
import sys

CHEMIN = "scripts/build.py"
s = open(CHEMIN, encoding="utf-8").read()


def rep(avant, apres):
    global s
    if s.count(avant) != 1:
        sys.exit(f"Rien n'a été modifié. Repère introuvable : {avant!r}")
    s = s.replace(avant, apres)


rep('TITLE_MAX = 70\n', '''TITLE_MAX = 70
MEDIA_MAJEUR = 4  # Un sujet aussi repris passe même au-delà de PER_RUBRIQUE.
SPECIALISTES = {"frenchbreaches", "itsocial"}  # Publiables avec un seul média.
MAX_SPECIALISTES = 2  # Par passage.
SUITE_APRES_HEURES = 12
''')
rep('    "theverge.com": ("verge", "The Verge"),', '''    "frenchbreaches.com": ("frenchbreaches", "FrenchBreaches"),
    "itsocial.fr": ("itsocial", "IT Social"),
    "theverge.com": ("verge", "The Verge"),''')
# Un flux avec un défaut mineur mais des articles n'est plus rejeté.
rep('if feed.bozo or not feed.entries:', 'if not feed.entries:')
rep('selected = [group for group in groups if group.sources_count >= MIN_MEDIA]\n',
    'selected = [group for group in groups if group.sources_count >= MIN_MEDIA or is_specialist(group)]\n')
rep('def select_groups(', '''def is_specialist(group):
    return any(a.media in SPECIALISTES for a in group.articles)


def is_follow_up(group, fiche, now):
    """Nouvelle vague d'articles, très reprise, sur un sujet publié depuis un moment."""
    if group.sources_count < MEDIA_MAJEUR or not fiche.get("publie_le"):
        return False
    known = {canonical_url(s["url"]) for s in fiche["sources"] + fiche.get("reprises", [])}
    if known & {canonical_url(a.lien) for a in group.articles}:
        return False
    age = now - datetime.fromisoformat(fiche["publie_le"])
    return age >= timedelta(hours=SUITE_APRES_HEURES)


def select_groups(''')
rep('    fatal = False\n', '    fatal = False\n    specialists = 0\n')
rep('''            if previous:
                updates''', '''            if previous and not is_follow_up(group, previous, now):
                updates''')
rep('''            if rank >= PER_RUBRIQUE:
                continue
''', '''            solo = group.sources_count < MIN_MEDIA
            if solo:
                if specialists >= MAX_SPECIALISTES:
                    continue
            elif rank >= PER_RUBRIQUE and group.sources_count < MEDIA_MAJEUR:
                continue
''')
rep('            fiches.append({"id": next_id,',
    '            specialists += solo\n            fiches.append({"id": next_id,')
rep('label = f"{count} médias"\n    else',
    'label = f"{count} média" + ("s" if count > 1 else "")\n    else')
rep('Les sujets sont repris par au moins deux médias et classés',
    'Les sujets sont repris par au moins deux médias, sauf quelques alertes spécialisées, et classés')

compile(s, CHEMIN, "exec")
open(CHEMIN, "w", encoding="utf-8").write(s)
print("build.py amélioré.")
