# Phase 2 — Structure du site et contenus

**Projet :** Expérimentation pédagogique sur les modes de scrutin, dans le contexte de l’élection présidentielle française de 2027  
**Langues :** français par défaut et anglais  
**Statut :** phase 2 validée — base de référence pour la phase 3

## 1. Objectifs du site

Le site poursuit trois objectifs :

- **Pédagogique :** expliquer différents modes de scrutin, leur fonctionnement et leurs limites.
- **Expérimental :** permettre aux participants d’exprimer leurs préférences selon plusieurs méthodes.
- **Comparatif :** observer comment les règles de dépouillement peuvent produire des résultats différents à partir des préférences exprimées.

Le site ne cherche pas à déterminer le meilleur candidat ni à établir quel mode de scrutin serait objectivement supérieur.

## 2. Structure générale

Le site public comprend cinq espaces :

1. **Accueil** — présentation du projet et de son objectif.
2. **Élection à deux tours** — premier tour, puis second tour lorsque celui-ci est ouvert.
3. **Autres modes de scrutin** — présentation et participation aux méthodes alternatives.
4. **Résultats** — résultats détaillés et comparaisons entre méthodes.
5. **À propos** — objectifs, méthodologie, limites et informations sur l'expérimentation.

La **politique de confidentialité** constitue une page distincte de la page « À propos », accessible facilement depuis la navigation et les informations du site.

Une interface d’administration privée complète le site.

Le français est la langue par défaut. L'ensemble des contenus et des interfaces doit également être disponible en anglais dès le lancement. Les traductions seront adaptées au vocabulaire électoral anglophone, plutôt que traduites littéralement.

## 3. Positionnement éditorial de la page d'accueil

Titre :

> Et si le mode de scrutin changeait le résultat ?

Sous-titre :

> Une même élection, plusieurs façons de voter, plusieurs résultats possibles.

Le texte introductif doit rester court et accessible.

Il présente le système français actuel à deux tours, puis introduit l'existence d'autres méthodes de vote.

La formulation retenue est :

> Il existe d'autres manières d'exprimer ses préférences.

Le texte doit également expliquer que :

> Le mode de scrutin n'est pas une simple règle technique. Il détermine comment les préférences individuelles sont transformées en un résultat collectif. Il n'est pas neutre ni exempt de biais.

Le site présente l'expérimentation comme une démarche pédagogique reposant sur une participation volontaire. Les résultats ne constituent ni un sondage représentatif ni une prévision de l'élection de 2027.

## 4. Présentation des modes de scrutin

Chaque méthode dispose d'une présentation concise, structurée de manière homogène :

- principe ;
- fonctionnement du vote ;
- règle de dépouillement ;
- principaux avantages ;
- principales limites ;
- interface de vote.

Les exemples illustratifs sont supprimés des descriptions des méthodes. L'objectif est de limiter le temps de lecture et de permettre aux visiteurs de passer rapidement à la participation.

Les textes doivent être courts, sans répétitions ni longues explications qui peuvent être réservées à des contenus pédagogiques complémentaires.

### 4.1. Vote uninominal majoritaire à un tour

Le participant choisit un seul candidat.

Le candidat qui obtient le plus de voix gagne, même s'il n'atteint pas 50 % des suffrages.

Un vote blanc explicite est possible.

### 4.2. Vote par approbation

Le participant peut approuver plusieurs candidats.

Chaque approbation rapporte un point au candidat concerné. Le candidat ayant le plus de points arrive en tête.

Le participant peut également n'approuver aucun candidat : cette situation correspond à un bulletin blanc explicitement exprimé.

### 4.3. Vote alternatif (IRV)

Le participant classe les candidats selon ses préférences. Il peut fournir un classement partiel.

Le dépouillement procède par éliminations successives et transfère les voix vers la préférence suivante encore en lice. Les bulletins épuisés sont exclus du dénominateur des suffrages actifs.

Une majorité stricte des suffrages actifs est nécessaire pour gagner, sauf lorsqu'il ne reste qu'un candidat.

Les ex æquo à la dernière place sont éliminés simultanément.

### 4.4. Vote par note

Le participant attribue une note à chaque candidat sur une échelle de 0 à 5.

Les notes non renseignées ne sont pas assimilées à zéro.

Le résultat repose sur la moyenne des notes valides reçues par chaque candidat, accompagnée du nombre de notes prises en compte.

### 4.5. Jugement majoritaire

Le participant évalue les candidats au moyen d'une échelle de mentions :

- Excellent
- Très bien
- Bien
- Assez bien
- Insuffisant
- À rejeter

Le classement repose sur la mention majoritaire et les départages successifs prévus par la méthode, et non sur une moyenne numérique.

La convention de calcul des médianes et les règles de départage devront être spécifiées et testées dans la phase technique.

## 5. Limites des méthodes

La présentation des limites doit commencer par le **vote stratégique** ou vote tactique.

Il s'agit d'expliquer que, selon la méthode, un participant peut être incité à exprimer autre chose que sa préférence sincère afin d'améliorer le résultat qu'il souhaite obtenir.

Les autres limites sont ensuite présentées de façon synthétique, en fonction de chaque méthode : difficulté d'expression, information demandée au participant, sensibilité aux évaluations, effets du classement ou de l'échelle utilisée, etc.

Le site doit éviter de présenter une méthode comme universellement supérieure aux autres.

## 6. Saisie des préférences et rapidité du parcours

Une note explicative sera ajoutée à la page de présentation des méthodes :

> Il n'est pas nécessaire de renseigner tous les candidats. Vous pouvez passer certains candidats et poursuivre rapidement votre vote.

Cette possibilité concerne notamment les méthodes par approbation, par note et par jugement majoritaire, ainsi que les classements partiels lorsque la méthode le permet.

Il faut distinguer clairement :
- un candidat volontairement non évalué ;
- un bulletin blanc explicitement exprimé ;
- un vote commencé mais non soumis ;
- une absence de participation.

Ces situations ne doivent pas être confondues dans le stockage ou les résultats.

## 7. Vote blanc

Le vote blanc est un résultat distinct, et non un candidat supplémentaire.

Il est explicitement proposé dans les méthodes alternatives concernées, conformément aux règles définies pour chacune d'elles.

Il ne doit pas être confondu avec une préférence non renseignée, une note manquante ou un bulletin incomplet.

Le système à deux tours ne propose pas de vote blanc, conformément au périmètre initial du projet.

Les règles détaillées de prise en compte du vote blanc doivent être appliquées de façon cohérente dans le moteur de dépouillement et dans l'affichage des résultats.

## 8. Parcours de participation

Le parcours commence par l'élection à deux tours, avant la découverte des méthodes alternatives.

Le second tour est proposé entre les deux candidats arrivés en tête au premier tour. Il nécessite un vote distinct : le vote du premier tour n'est jamais reporté automatiquement.

L'ouverture du second tour dépend d'un seuil de participation configurable et d'une décision d'ouverture par l'administration.

La participation aux méthodes alternatives reste facultative. L'ordre de présentation de ces méthodes est randomisé afin de limiter les effets d'ordre.

Les visiteurs peuvent interrompre leur parcours sans devoir compléter toutes les méthodes.

Après les votes, les questions démographiques éventuelles sont présentées. **Immédiatement après leur soumission, une action clairement visible permet d'encourager une autre personne à participer.**

Cette action ne doit pas être enfouie dans la page « À propos » ou dans un autre contenu secondaire.

## 9. Questions démographiques

Les questions démographiques sont placées après les votes et restent séparées des bulletins.

Les variables retenues sont :

- **Tranche d'âge :** facultative.
- **Région administrative française :** facultative.
- **Genre :** question proposée avec les choix « Homme », « Femme », « Non binaire » et « Je ne souhaite pas répondre ».

La variable « intention de voter à l'élection présidentielle de 2027 » est supprimée.

Aucun nom, adresse précise, âge exact, affiliation politique ou compte utilisateur ne sont demandés.

## 10. Résultats

La page des résultats présente d'abord les indicateurs généraux de participation, puis les résultats détaillés lorsque le seuil global de publication est atteint.

Les résultats sont organisés selon deux axes :

- **Par méthode :** résultats et classement produits par chaque mode de scrutin.
- **Par candidat :** comparaison de la position de chaque candidat selon les différentes méthodes.

Les résultats détaillés comprennent notamment :

- vote uninominal : nombre et pourcentage de voix ;
- approbation : nombre d'approbations et pourcentage ;
- vote alternatif : résultats de chaque tour d'élimination, transferts et bulletins épuisés ;
- vote par note : moyenne et nombre de notes ;
- jugement majoritaire : distribution des mentions, mention majoritaire et départages ;
- Condorcet : matrice des confrontations deux à deux, couverture des comparaisons et éventuels cycles ;
- système à deux tours : résultats des deux tours et évolution de la participation.

Les dénominateurs et les bulletins pris en compte doivent être indiqués. Les résultats de méthodes qui ne collectent pas le même type d'information ne doivent pas être présentés comme directement équivalents.

Le seuil de publication des résultats alternatifs est global et indépendant du seuil d'ouverture du second tour.

## 11. Méthodologie et limites de l'expérimentation

La page « À propos » explique notamment :

- pourquoi le projet utilise l'élection présidentielle de 2027 comme contexte ;
- comment les méthodes sont présentées et dépouillées ;
- pourquoi les mêmes participants peuvent voter selon plusieurs méthodes ;
- pourquoi l'ordre des méthodes est randomisé ;
- comment interpréter les différences de résultats ;
- les limites d'un échantillon volontaire en ligne.

Le site précise que les résultats sont influencés par le recrutement, l'auto-sélection, le nombre de participants, le moment de participation et les effets de présentation ou d'ordre.

Les méthodes ne recueillent pas toutes la même information : certaines demandent un choix, d'autres des approbations, un classement, des notes ou des mentions. Les différences de résultats reflètent donc à la fois les règles de dépouillement et la manière dont les participants expriment leurs préférences.

## 12. Confidentialité et données

La page de confidentialité est distincte de la page « À propos ».

Principes retenus :

- aucun compte utilisateur ;
- aucune restriction de vote fondée sur l'adresse IP ;
- pas de cookies de suivi ou de publicité ;
- gestion de session temporaire pour permettre la participation ;
- possibilité explicite de faire participer une autre personne sur le même appareil ;
- données démographiques séparées des bulletins ;
- adresse électronique facultative, utilisée uniquement pour une notification de publication des résultats.

L'adresse électronique est stockée séparément des votes, sans association avec les bulletins. Une seule notification est prévue. Après son envoi, l'adresse et l'enregistrement de notification sont automatiquement supprimés.

Aucune vérification de l'adresse électronique n'est prévue.

La formulation publique acceptée est :

> Votre adresse électronique sera utilisée exclusivement pour cette notification. Elle ne sera jamais associée à vos bulletins de vote ni utilisée à d'autres fins. Une fois la notification envoyée, votre adresse électronique et l'enregistrement associé seront automatiquement supprimés. Pas de newsletter, pas de publicité, aucun autre e-mail.

Le texte juridique définitif sera rédigé après les choix techniques relatifs à l'hébergement, au traitement et à la conservation des données.

## 13. Administration

L'interface d'administration permettra notamment :

- d'ajouter, modifier, désactiver et réactiver des candidats ;
- de gérer les périodes de vote et les versions de listes de candidats ;
- de préparer et publier une nouvelle période ;
- de configurer les méthodes, les seuils et les dates ;
- d'ouvrir et fermer les phases de vote ;
- de consulter les statistiques et les résultats ;
- d'exporter les données ;
- de consulter l'historique des modifications.

Les résultats historiques doivent rester liés à la version de la liste de candidats et aux règles utilisées au moment du vote. Une modification substantielle de la liste implique une nouvelle période de vote.

La sécurité de l'administration repose sur des identifiants robustes dès le départ, sans compte par défaut ni mot de passe faible prédéfini.

## 14. Principes techniques à préserver

L'architecture devra séparer :

1. la collecte, la validation et le stockage des bulletins ;
2. les algorithmes de dépouillement ;
3. la présentation des résultats.

Les bulletins originaux doivent être conservés de manière à permettre la reproduction des résultats. Les algorithmes doivent être déterministes, documentés et testés sur des cas de référence, des ex æquo, des bulletins incomplets et des situations limites.

Les règles propres à chaque période de vote doivent être conservées avec les données correspondantes.

## 15. Éléments reportés

La page pédagogique présentant un électorat fictif fixe, dépouillé selon plusieurs méthodes, est conservée comme idée pour une étape ultérieure.

La conception graphique détaillée est également reportée à la phase 4.

---

## Validation de la phase 2

La structure du site, le parcours général, les contenus pédagogiques de première version, les principes de confidentialité et les règles éditoriales sont définis.

La phase 3 peut maintenant porter sur les choix techniques : langages, frameworks, base de données, hébergement, architecture de l'application et mise en œuvre des algorithmes.

Ce document constitue la référence fonctionnelle et éditoriale de la phase 2. La spécification finale devra s'y référer, sans recopier l'ensemble de son contenu.
