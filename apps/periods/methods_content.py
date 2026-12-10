"""Structured, homogeneous content for the method-explanation pages.

Each method carries the same five-part structure required by the editorial
brief (``content.md`` §4): principe, fonctionnement du vote, règle de
dépouillement, principaux avantages, principales limites. The texts are
short and deliberately avoid illustrative examples (content.md §4). The
limits always open with strategic ("tactical") voting (content.md §5), and
no method is presented as universally superior.

Strings are lazy so they are picked up by the gettext extractor via
``{% trans %}``/``{% blocktrans %}`` in the template.
"""

from django.utils.translation import gettext_lazy as _

# Order used by the public "modes de scrutin" navigation list.
METHOD_ORDER = (
    "plurality",
    "approval",
    "irv",
    "score",
    "majority_judgment",
    "two_round",
)

# Keys that every method explanation must carry, in display order.
SECTIONS = (
    ("principle", _("Principe")),
    ("functioning", _("Fonctionnement du vote")),
    ("counting_rule", _("Règle de dépouillement")),
    ("advantages", _("Principaux avantages")),
    ("limits", _("Principales limites")),
)

# True for the methods where partial completion is allowed (content.md §6).
PARTIAL_COMPLETION_ALLOWED = {
    "approval",
    "score",
    "majority_judgment",
    "irv",
}

METHODS = {
    "plurality": {
        "label": _("Vote uninominal majoritaire à un tour"),
        "principle": _(
            "Le participant choisit un seul candidat."
        ),
        "functioning": _(
            "Chaque participant sélectionne le candidat de son choix. "
            "Un vote blanc explicite est possible."
        ),
        "counting_rule": _(
            "Le candidat qui obtient le plus de voix gagne, même s'il "
            "n'atteint pas 50 % des suffrages."
        ),
        "advantages": [
            _("Simple et rapide à exprimer."),
            _("Facile à comprendre et à dépouiller."),
        ],
        "limits": [
            _("Encourage le vote stratégique : exprimer autre chose que sa "
              "préférence sincère lorsque le candidat préféré est jugé "
              "inéligible."),
            _("Le vainqueur peut ne recueillir qu'une minorité des voix."),
        ],
    },
    "approval": {
        "label": _("Vote par approbation"),
        "principle": _(
            "Le participant peut approuver plusieurs candidats."
        ),
        "functioning": _(
            "Le participant approuve tous les candidats qu'il juge "
            "acceptables. Il peut n'en approuver aucun (bulletin blanc "
            "explicite)."
        ),
        "counting_rule": _(
            "Chaque approbation rapporte un point au candidat concerné. "
            "Le candidat ayant le plus de points arrive en tête."
        ),
        "advantages": [
            _("Permet d'exprimer un éventail de préférences, pas seulement "
              "un choix unique."),
            _("Simple à formuler."),
        ],
        "limits": [
            _("Pousse au vote stratégique : approuver ou non un candidat "
              "intermédiaire pour favoriser le résultat souhaité."),
            _("Ne distingue pas le degré de préférence entre les candidats "
              "approuvés."),
        ],
    },
    "irv": {
        "label": _("Vote alternatif (IRV)"),
        "principle": _(
            "Le participant classe les candidats selon ses préférences."
        ),
        "functioning": _(
            "Le participant classe les candidats de son préféré (rang 1) vers "
            "les autres. Un classement partiel est possible."
        ),
        "counting_rule": _(
            "Le dépouillement procède par éliminations successives et "
            "transfère les voix vers la préférence suivante encore en lice. "
            "Une majorité stricte des suffrages actifs est nécessaire pour "
            "gagner. Les bulletins épuisés sont exclus du dénominateur des "
            "suffrages actifs, et les ex æquo à la dernière place sont "
            "éliminés simultanément."
        ),
        "advantages": [
            _("Le candidat élu dispose généralement d'une majorité après "
              "redistribution des voix."),
            _("Tient compte d'une partie des préférences de second choix."),
        ],
        "limits": [
            _("Le dépouillement peut être sensible au vote stratégique : le "
              "classement peut influer au-delà du premier choix."),
            _("Exige plus d'effort de la part du participant."),
            _("L'ordre du classement peut influencer le résultat plus que "
              "ne le suggère le premier choix."),
        ],
    },
    "score": {
        "label": _("Vote par note"),
        "principle": _(
            "Le participant attribue une note à chaque candidat."
        ),
        "functioning": _(
            "Le participant attribue une note sur une échelle de 0 à 5 à "
            "chaque candidat. Les notes non renseignées ne sont pas "
            "assimilées à zéro."
        ),
        "counting_rule": _(
            "Le résultat repose sur la moyenne des notes valides reçues par "
            "chaque candidat, accompagnée du nombre de notes prises en "
            "compte."
        ),
        "advantages": [
            _("Permet d'exprimer une intensité de préférence."),
            _("Facile à comprendre pour le participant."),
        ],
        "limits": [
            _("Le vote stratégique consiste à exagérer ou à réduire ses "
              "notes pour peser davantage sur le résultat."),
            _("Sensible à l'échelle de notation utilisée et à la façon dont "
              "elle est présentée."),
            _("Les notes non renseignées ne sont pas prises en compte, ce "
              "qui limite la comparaison directe entre candidats."),
        ],
    },
    "majority_judgment": {
        "label": _("Jugement majoritaire"),
        "principle": _(
            "Le participant évalue chaque candidat au moyen d'une échelle "
            "de mentions."
        ),
        "functioning": _(
            "Le participant attribue une mention à chaque candidat : "
            "Excellent, Très bien, Bien, Assez bien, Insuffisant ou "
            "À rejeter."
        ),
        "counting_rule": _(
            "Le classement repose sur la mention majoritaire de chaque "
            "candidat et sur les départages successifs prévus par la "
            "méthode, et non sur une moyenne numérique."
        ),
        "advantages": [
            _("Le résultat est exprimé dans un langage commun et "
              "compréhensible (les mentions)."),
            _("Encourage une évaluation absolue plutôt que comparative."),
        ],
        "limits": [
            _("Peut inciter à voter stratégiquement en ajustant sa mention "
              "pour affecter la médiane du candidat."),
            _("La construction des mentions et de la médiane peut paraître "
              "technique."),
            _("Sensible à la formulation de l'échelle de mentions."),
        ],
    },
    "two_round": {
        "label": _("Élection à deux tours"),
        "principle": _(
            "Le participant choisit un candidat à chacun des tours."
        ),
        "functioning": _(
            "Au premier tour, le participant choisit un seul candidat "
            "(il n'y a pas de vote blanc). Le second tour oppose les deux "
            "candidats arrivés en tête, si aucun n'a obtenu la majorité "
            "absolue au premier tour."
        ),
        "counting_rule": _(
            "Si un candidat obtient la majorité absolue au premier tour, il "
            "est élu sans second tour. Sinon, le candidat qui obtient le "
            "plus de voix au second tour gagne."
        ),
        "advantages": [
            _("Le vainqueur recueille souvent une majorité relative claire."),
            _("Familler pour de nombreux électeurs."),
        ],
        "limits": [
            _("Le vote du premier tour n'est jamais reporté : participer au "
              "second tour requiert un choix distinct."),
            _("Le candidat éliminé au premier tour peut inciter à voter "
              "stratégiquement pour l'un des deux finalistes qui le "
              "concurrence."),
            _("Une égalité au second tour peut ne produire aucun vainqueur."),
        ],
    },
}

METHOD_LABELS = {code: data["label"] for code, data in METHODS.items()}
